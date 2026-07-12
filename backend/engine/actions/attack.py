from __future__ import annotations

from dataclasses import dataclass, field

from engine import conditions, events
from engine.actions.base import Action, ActionContext
from engine.combat_damage import apply_damage
from engine.combat_helpers import (
    _cell_label,
    _extra_attack_count,
    _resolve_attack_mode,
    apply_damage_modifiers,
    format_damage_modifier_note,
)
from engine.dice import format_damage_breakdown
from engine.roll_modifiers import (
    add_reckless_attack_modifiers,
    format_roll_note,
    resolve_attack_roll,
)
from engine.transformations import get_rage_damage_bonus


@dataclass
class AttackAction(Action):
    """
    Resolve a weapon/unarmed/monster attack action.

    Handles the full pipeline: advantage/disadvantage, Bless/Bane dice,
    Shield reaction, hit/miss, Sneak Attack, Divine Smite, Uncanny Dodge,
    Deflect Attack, concentration break, Extra Attack budget, threat ledger.
    """

    target_id: int
    attack_info: dict = field(default_factory=dict)
    reckless: bool = False

    def execute(self, ctx: ActionContext) -> None:  # noqa: C901 (complexity OK — mirrors old _apply_attack)
        actor = ctx.actor
        if actor.action_used:
            return

        state = ctx.state
        runner = ctx.runner
        run = ctx.run
        round_num = ctx.round_num
        turn_pos = ctx.turn_pos

        target = state.get_by_id(self.target_id)
        if target is None or target.is_dead:
            return

        if conditions.charm_blocks_attack(actor, target):
            ctx.log(
                "skip",
                f"{actor.name} cannot attack {target.name} while charmed.",
                {"reason": "charmed"},
            )
            return

        attack_info = self.attack_info
        attack_mode = _resolve_attack_mode(attack_info, actor.position, target.position, state.grid)

        if attack_mode == "melee" and not state.grid.adjacent(actor.position, target.position):
            ctx.log(
                "skip",
                f"{actor.name} cannot reach {target.name} "
                f"({_cell_label(actor.position)} → {_cell_label(target.position)}).",
                {"reason": "out_of_melee_range"},
            )
            return

        if attack_mode in ("ranged", "thrown") and not state.grid.has_line_of_sight(
            actor.position, target.position
        ):
            ctx.log(
                "skip",
                f"{actor.name}'s {attack_mode} attack at {target.name} is blocked by terrain.",
                {"reason": "no_line_of_sight"},
            )
            return

        attack_bonus, damage_dice, damage_type = runner._resolve_attack_stats(actor, attack_info)
        damage_mod = runner._resolve_damage_modifier(actor, attack_info)
        weapon_name = runner._attack_name(attack_info)
        mode_label = attack_mode

        if self.reckless:
            add_reckless_attack_modifiers(actor)

        roll_result = resolve_attack_roll(actor, target, attack_mode, runner.roller)
        roll = roll_result.roll_kept
        roll_note = format_roll_note(roll_result)
        has_advantage_clean = roll_result.mode == "advantage"

        fumble = roll == 1
        force_crit = conditions.melee_auto_crit(target, attack_mode)
        crit = (roll == 20) or force_crit
        total_attack = roll + attack_bonus

        for eff in actor.active_effects:
            if eff.get("type") == "bless_die":
                total_attack += runner.roller.roll(eff.get("sides", 4))
            elif eff.get("type") == "bane_die":
                total_attack -= runner.roller.roll(eff.get("sides", 4))

        if not fumble and not crit and not target.reaction_used:
            runner._try_shield_reaction(run, state, target, total_attack, round_num, turn_pos)

        effective_ac = target.ac + target.shield_ac_bonus
        hit = crit or (not fumble and total_attack >= effective_ac)

        damage = 0
        damage_rolls_list: list[int] = []
        pending_reaction_log: tuple[str, str, dict] | None = None

        if hit:
            dice_count, dice_sides = runner._parse_dice(damage_dice)
            roll_count = dice_count * 2 if crit else dice_count
            damage_rolls_list = runner.roller.roll_dice(roll_count, dice_sides)

            sneak_rolls: list[int] = []
            sneak_expr = ""
            if not actor.sneak_attack_used:
                sneak_count = runner._get_sneak_attack_dice(
                    actor, attack_info, has_advantage_clean, roll_result.mode == "disadvantage",
                    state, target,
                )
                if sneak_count > 0:
                    sneak_roll_count = sneak_count * 2 if crit else sneak_count
                    sneak_rolls = runner.roller.roll_dice(sneak_roll_count, 6)
                    sneak_expr = f"{sneak_count}d6"
                    actor.sneak_attack_used = True

            damage = max(1, sum(damage_rolls_list) + sum(sneak_rolls) + damage_mod)
            rage_bonus = 0
            if (
                attack_mode == "melee"
                and attack_info.get("source") != "spell"
            ):
                rage_bonus = get_rage_damage_bonus(actor)
                if rage_bonus > 0:
                    damage += rage_bonus

            note = "CRITICAL HIT! " if crit else ""
            dmg_breakdown = format_damage_breakdown(
                damage_dice,
                damage_rolls_list,
                damage_mod,
                crit=crit,
                total=sum(damage_rolls_list) + damage_mod,
            )
            if sneak_rolls:
                sneak_total = sum(sneak_rolls)
                dmg_breakdown += (
                    f" + Sneak Attack {sneak_expr} "
                    f"[{', '.join(str(r) for r in sneak_rolls)}]={sneak_total}"
                )
            if rage_bonus > 0:
                dmg_breakdown += f" + Rage +{rage_bonus}"

            hm_bonus = runner._hunters_mark_bonus(actor, target)
            if hm_bonus > 0:
                damage += hm_bonus
                dmg_breakdown += f" + Hunter's Mark +{hm_bonus}"

            if (
                attack_mode in ("melee", "thrown")
                and not actor.sneak_attack_used
                and runner._can_divine_smite(actor)
            ):
                smite_extra, smite_log = runner._apply_divine_smite(
                    run, state, actor, target, crit, round_num, turn_pos
                )
                if smite_extra > 0:
                    damage += smite_extra
                    dmg_breakdown += smite_log

            if not target.reaction_used and runner._has_uncanny_dodge(target):
                damage = max(1, damage // 2)
                dmg_breakdown += ", halved (Uncanny Dodge)"
                target.reaction_used = True
                pending_reaction_log = (
                    "reaction",
                    f"{target.name} uses Uncanny Dodge — damage halved to {damage}!",
                    {"feature": "Uncanny Dodge"},
                )
            elif (
                not target.reaction_used
                and attack_mode == "melee"
                and runner._has_deflect_attack(target)
            ):
                reduce_roll = runner.roller.roll(10)
                level = getattr(target.raw, "level", 1) or 1
                reduction = reduce_roll + target.dex_mod + level
                old_damage = damage
                damage = max(0, damage - reduction)
                target.reaction_used = True
                pending_reaction_log = (
                    "reaction",
                    (
                        f"{target.name} uses Deflect Attack — reduces damage by "
                        f"{reduction} (1d10[{reduce_roll}]+DEX+lvl): {old_damage}→{damage}."
                    ),
                    {"feature": "Deflect Attack", "reduction": reduction},
                )

            pre_mod = damage
            damage = apply_damage_modifiers(target, damage, damage_type)
            mod_note = format_damage_modifier_note(pre_mod, damage)
            if mod_note:
                dmg_breakdown += f", {mod_note}"
            hp_details = apply_damage(
                runner, state, actor, target, damage, is_crit=crit,
            )
            result = (
                f"{note}{actor.name} hits {target.name} with {mode_label} {weapon_name} "
                f"for {damage} {damage_type} damage ({dmg_breakdown}) "
                f"(roll {roll}{roll_note}+{attack_bonus}={total_attack} vs AC {effective_ac})."
            )
            if hp_details.get(events.SUBJECT_DEAD):
                result += f" {target.name} is dead!"

            conc_pending = None
            if target.is_concentrating:
                conc_pending = runner._try_concentration_break(
                    state, target, damage, run, round_num, turn_pos
                )
        else:
            fumble_note = "FUMBLE! " if fumble else ""
            result = (
                f"{fumble_note}{actor.name} misses {target.name} with {mode_label} {weapon_name} "
                f"(roll {roll}{roll_note}+{attack_bonus}={total_attack} vs AC {effective_ac})."
            )
            conc_pending = None

        attack_details: dict = {
                "subject_id": target.id,
                "attack_mode": attack_mode,
                "attack_bonus": attack_bonus,
                "roll": roll,
                "total": total_attack,
                "hit": hit,
                "crit": crit,
                "fumble": fumble,
                "damage": damage,
                "damage_type": damage_type,
                "damage_dice": damage_dice,
                "damage_rolls": damage_rolls_list,
                "damage_modifier": damage_mod,
                "subject_hp": target.current_hp,
                "subject_dead": target.is_dead,
                "roll_mode": roll_result.mode,
                "roll_syntax": roll_result.syntax,
                "d20_rolls": roll_result.d20_rolls,
                "roll_kept": roll_result.roll_kept,
                "advantage_sources": roll_result.advantage_sources,
                "disadvantage_sources": roll_result.disadvantage_sources,
            }
        if hit:
            attack_details["damage_breakdown"] = dmg_breakdown
            attack_details.update(hp_details)
        ctx.log(
            "attack",
            result,
            attack_details,
        )

        if conc_pending:
            runner._log_concentration_break(run, round_num, turn_pos, conc_pending)

        if pending_reaction_log is not None:
            event_type, description, details = pending_reaction_log
            ctx.log(event_type, description, details, actor_id=target.id, actor_name=target.name)

        if hit:
            target.last_attacker_id = actor.id
        if hit and target.is_dead:
            ctx.log(
                "death",
                f"{target.name} has died.",
                events.death_details(target),
            )

        actor.attacks_this_action += 1
        if actor.attacks_this_action > _extra_attack_count(actor):
            actor.action_used = True

    @classmethod
    def from_dict(cls, d: dict) -> AttackAction:
        return cls(
            target_id=d["target_id"],
            attack_info=d.get("attack", {}),
            reckless=d.get("reckless", False),
        )
