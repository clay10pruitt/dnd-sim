"""
Bonus-action variants.

All subclass BonusAction, which enforces the bonus_action_used guard and
sets the flag after resolution.  Each subtype carries its own data fields
and implements _apply().
"""
from __future__ import annotations

from abc import abstractmethod
from dataclasses import dataclass, field

from engine import events
from engine.actions.base import Action, ActionContext
from engine.combat_damage import apply_damage
from engine.combat_helpers import apply_damage_modifiers, format_damage_modifier_note


class BonusAction(Action):
    """
    Base for all bonus actions.  Enforces the one-bonus-action-per-turn rule:
    sets bonus_action_used = True after the first BonusAction executes; any
    subsequent BonusAction in the same turn is a no-op.
    """

    def execute(self, ctx: ActionContext) -> None:
        if ctx.actor.bonus_action_used:
            return
        self._apply(ctx)
        ctx.actor.bonus_action_used = True

    @abstractmethod
    def _apply(self, ctx: ActionContext) -> None: ...

    @classmethod
    def from_dict(cls, d: dict) -> BonusAction:
        """Factory — dispatch on subtype string."""
        subtype = d.get("subtype", "")
        if subtype == "off_hand_attack":
            return OffHandAttackAction(
                target_id=d["target_id"],
                weapon=d.get("weapon", {}),
            )
        if subtype == "disengage_ba":
            return DisengageBAAction(action=d.get("action", {}))
        if subtype == "cunning_action":
            return CunningAction(
                choice=d.get("choice", "hide"),
                target_id=d.get("target_id"),
            )
        if subtype == "martial_arts_strike":
            return MartialArtsAction(target_id=d.get("target_id"))
        if subtype == "second_wind":
            return SecondWindAction()
        if subtype == "flurry_of_blows":
            return FlurryOfBlowsAction(target_id=d.get("target_id"))
        if subtype == "step_of_the_wind":
            return StepOfTheWindAction()
        if subtype == "patient_defense":
            return PatientDefenseAction()
        if subtype == "hunters_mark":
            return HuntersMarkAction(target_id=d.get("target_id"))
        if subtype == "lay_on_hands":
            return LayOnHandsAction(
                target_id=d.get("target_id"),
                amount=d.get("amount", 5),
            )
        # Generic bonus action
        return GenericBonusAction(
            action=d.get("action", {}),
            target_id=d.get("target_id"),
        )


# ---------------------------------------------------------------------------
# Off-hand attack (Two-Weapon Fighting)
# ---------------------------------------------------------------------------

@dataclass
class OffHandAttackAction(BonusAction):
    """TWF off-hand attack; no ability modifier to damage unless TWF style."""

    target_id: int = 0
    weapon: dict = field(default_factory=dict)

    def _apply(self, ctx: ActionContext) -> None:
        actor = ctx.actor
        runner = ctx.runner
        state = ctx.state
        run = ctx.run
        round_num = ctx.round_num
        turn_pos = ctx.turn_pos

        target = state.get_by_id(self.target_id)
        if target is None or target.is_dead:
            return
        if not state.grid.adjacent(actor.position, target.position):
            return

        weapon = self.weapon
        props = weapon.get("properties") or []
        if "finesse" in props:
            mod = max(actor.str_mod, actor.dex_mod)
        else:
            mod = actor.str_mod
        attack_bonus = mod + actor.raw.proficiency_bonus
        damage_dice = weapon.get("damage_dice", "1d4")
        damage_type = weapon.get("damage_type", "slashing")
        weapon_name = weapon.get("name", "off-hand weapon")

        has_twf_style = any(
            "two-weapon fighting" in (f.get("name", "").lower())
            for f in (actor.raw.class_features or [])
            if f.get("action_type") == "passive"
        )
        damage_mod = mod if has_twf_style else 0

        roll = runner.roller.roll(20)
        total = roll + attack_bonus
        crit = roll == 20
        fumble = roll == 1
        hit = crit or (not fumble and total >= target.ac)

        damage = 0
        mod_note: str | None = None
        if hit:
            dice_count, dice_sides = runner._parse_dice(damage_dice)
            roll_count = dice_count * 2 if crit else dice_count
            rolls = runner.roller.roll_dice(roll_count, dice_sides)
            damage = max(1, sum(rolls) + damage_mod)
            pre_mod = damage
            damage = apply_damage_modifiers(target, damage, damage_type)
            mod_note = format_damage_modifier_note(pre_mod, damage)
            hp_details = apply_damage(runner, state, actor, target, damage, is_crit=crit)
            note = "CRIT! " if crit else ""
            dmg_text = f"for {damage} {damage_type} damage"
            if mod_note:
                dmg_text += f" ({mod_note})"
            desc = (
                f"{note}{actor.name} off-hand {weapon_name} hits {target.name} "
                f"{dmg_text} "
                f"(roll {roll}+{attack_bonus}={total} vs AC {target.ac})."
            )
            if hp_details.get(events.SUBJECT_DEAD):
                desc += f" {target.name} is dead!"
        else:
            fumble_note = "FUMBLE! " if fumble else ""
            desc = (
                f"{fumble_note}{actor.name} off-hand {weapon_name} misses {target.name} "
                f"(roll {roll}+{attack_bonus}={total} vs AC {target.ac})."
            )

        off_hand_event: dict = {
            "subject_id": target.id, "roll": roll, "total": total,
            "hit": hit, "crit": crit, "fumble": fumble,
            "damage": damage, "damage_type": damage_type,
            "subject_hp": target.current_hp, "subject_dead": target.is_dead,
        }
        if mod_note:
            off_hand_event["damage_breakdown"] = mod_note
        if hit:
            off_hand_event.update(hp_details)
        runner._log_event(
            run, round_num, turn_pos, actor.id, actor.name,
            "off_hand_attack", desc, off_hand_event,
        )

        if hit and target.is_dead:
            runner._log_event(
                run, round_num, turn_pos, actor.id, actor.name,
                "death", f"{target.name} has died.",
                events.death_details(target),
            )


# ---------------------------------------------------------------------------
# Disengage bonus action (Nimble Escape / Cunning Action disengage_ba)
# ---------------------------------------------------------------------------

@dataclass
class DisengageBAAction(BonusAction):
    """Bonus-action disengage (Nimble Escape or Cunning Action path)."""

    action: dict = field(default_factory=dict)

    def _apply(self, ctx: ActionContext) -> None:
        actor = ctx.actor
        ba_name = self.action.get("name", "Disengage")
        actor.disengaged = True
        ctx.log(
            "bonus_action",
            f"{actor.name} uses {ba_name}: Disengage. No opportunity attacks.",
            {"bonus_action": ba_name, "effect": "disengage"},
        )


# ---------------------------------------------------------------------------
# Cunning Action (Rogue)
# ---------------------------------------------------------------------------

@dataclass
class CunningAction(BonusAction):
    """Rogue Cunning Action: dash, disengage, or hide."""

    choice: str = "hide"
    target_id: int | None = None

    def _apply(self, ctx: ActionContext) -> None:
        actor = ctx.actor
        runner = ctx.runner
        state = ctx.state
        run = ctx.run
        round_num = ctx.round_num
        turn_pos = ctx.turn_pos

        if self.choice == "dash":
            extra = actor.speed
            actor.movement_remaining += extra
            runner._log_event(
                run, round_num, turn_pos, actor.id, actor.name,
                "bonus_action",
                f"{actor.name} uses Cunning Action: Dash, gaining {extra * 5}ft extra movement.",
                {"bonus_action": "Cunning Action: Dash"},
            )
        elif self.choice == "disengage":
            actor.disengaged = True
            runner._log_event(
                run, round_num, turn_pos, actor.id, actor.name,
                "bonus_action",
                f"{actor.name} uses Cunning Action: Disengage. No opportunity attacks.",
                {"bonus_action": "Cunning Action: Disengage"},
            )
        elif self.choice == "hide":
            stealth_mod = actor.dex_mod
            skill_profs = getattr(actor.raw, "skill_proficiencies", {}) or {}
            if "stealth" in skill_profs:
                stealth_mod += actor.raw.proficiency_bonus
            d20_roll = runner.roller.roll(20)
            stealth_roll = d20_roll + stealth_mod
            spotted_by = []
            for enemy in state.enemies_of(actor):
                passive_perc = 10 + enemy.wis_mod
                e_profs = getattr(enemy.raw, "skill_proficiencies", {}) or {}
                if "perception" in e_profs:
                    passive_perc += enemy.raw.proficiency_bonus
                if stealth_roll <= passive_perc:
                    spotted_by.append(enemy.name)
            if not spotted_by:
                if "hidden" not in actor.conditions:
                    actor.conditions.append("hidden")
                desc = f"{actor.name} uses Cunning Action: Hide (Stealth {stealth_roll}). Hidden!"
            else:
                desc = (
                    f"{actor.name} uses Cunning Action: Hide (Stealth {stealth_roll}) "
                    f"but is spotted by {', '.join(spotted_by)}."
                )
            runner._log_event(
                run, round_num, turn_pos, actor.id, actor.name,
                "bonus_action", desc,
                {
                    "bonus_action": "Cunning Action: Hide",
                    "stealth_roll": stealth_roll,
                    "roll": d20_roll,
                    "skill_modifier": stealth_mod,
                    "total": stealth_roll,
                    "skill": "stealth",
                },
            )


# ---------------------------------------------------------------------------
# Martial Arts bonus unarmed strike (Monk)
# ---------------------------------------------------------------------------

@dataclass
class MartialArtsAction(BonusAction):
    """Monk Martial Arts bonus unarmed strike after an attack action."""

    target_id: int | None = None

    def _apply(self, ctx: ActionContext) -> None:
        actor = ctx.actor
        runner = ctx.runner
        state = ctx.state
        run = ctx.run
        round_num = ctx.round_num
        turn_pos = ctx.turn_pos

        target = state.get_by_id(self.target_id) if self.target_id else None
        if not target or target.is_dead or not state.grid.adjacent(actor.position, target.position):
            return

        unarmed = {"source": "unarmed"}
        attack_bonus, damage_dice, damage_type = runner._resolve_attack_stats(actor, unarmed)
        damage_mod = actor.str_mod
        roll = runner.roller.roll(20)
        total = roll + attack_bonus
        hit_ma = (roll == 20) or (roll != 1 and total >= target.ac)

        if hit_ma:
            crit_ma = roll == 20
            dc, ds = runner._parse_dice(damage_dice)
            rolls_ma = runner.roller.roll_dice(dc * 2 if crit_ma else dc, ds)
            dmg_ma = max(1, sum(rolls_ma) + damage_mod)
            pre_mod = dmg_ma
            dmg_ma = apply_damage_modifiers(target, dmg_ma, damage_type)
            mod_note = format_damage_modifier_note(pre_mod, dmg_ma)
            hp_details = apply_damage(runner, state, actor, target, dmg_ma, is_crit=crit_ma)
            dmg_text = f"for {dmg_ma} {damage_type} damage"
            if mod_note:
                dmg_text += f" ({mod_note})"
            desc = (
                f"{actor.name} Martial Arts bonus unarmed strike hits {target.name} "
                f"{dmg_text} "
                f"(roll {roll}+{attack_bonus}={total} vs AC {target.ac})."
            )
            if hp_details.get(events.SUBJECT_DEAD):
                desc += f" {target.name} is dead!"
        else:
            desc = (
                f"{actor.name} Martial Arts bonus unarmed strike misses {target.name} "
                f"(roll {roll}+{attack_bonus}={total} vs AC {target.ac})."
            )

        ma_event: dict = {
            "bonus_action": "Martial Arts",
            "subject_id": self.target_id,
            "roll": roll, "total": total, "hit": hit_ma,
        }
        if hit_ma:
            ma_event["damage"] = dmg_ma
            ma_event["damage_type"] = damage_type
            if mod_note:
                ma_event["damage_breakdown"] = mod_note
            ma_event.update(hp_details)
        runner._log_event(
            run, round_num, turn_pos, actor.id, actor.name,
            "bonus_action", desc, ma_event,
        )
        if hit_ma and target.is_dead:
            runner._log_event(
                run, round_num, turn_pos, actor.id, actor.name,
                "death", f"{target.name} has died.",
                events.death_details(target),
            )


# ---------------------------------------------------------------------------
# Generic bonus action (raw creature BA dict with optional attack)
# ---------------------------------------------------------------------------

@dataclass
class GenericBonusAction(BonusAction):
    """Catch-all for raw bonus_action dicts with optional damage_dice."""

    action: dict = field(default_factory=dict)
    target_id: int | None = None

    def _apply(self, ctx: ActionContext) -> None:
        actor = ctx.actor
        runner = ctx.runner
        state = ctx.state
        run = ctx.run
        round_num = ctx.round_num
        turn_pos = ctx.turn_pos

        ba = self.action
        ba_name = ba.get("name", "bonus action")
        target = state.get_by_id(self.target_id) if self.target_id else None

        damage_dice = ba.get("damage_dice")
        hit = False
        dmg = 0
        mod_note: str | None = None
        damage_type = ba.get("damage_type", "bludgeoning")
        if damage_dice and target and not target.is_dead:
            attack_bonus = ba.get(
                "attack_bonus", actor.str_mod + actor.raw.proficiency_bonus
            )
            roll = runner.roller.roll(20)
            total = roll + attack_bonus
            if total >= target.ac or roll == 20:
                hit = True
                dmg = runner.roller.parse_and_roll(damage_dice)
                pre_mod = dmg
                dmg = apply_damage_modifiers(target, dmg, damage_type)
                mod_note = format_damage_modifier_note(pre_mod, dmg)
                hp_details = apply_damage(runner, state, actor, target, dmg)
                dmg_text = f"for {dmg} damage"
                if mod_note:
                    dmg_text += f" ({mod_note})"
                desc = (
                    f"{actor.name} uses bonus action {ba_name} and hits "
                    f"{target.name} {dmg_text}."
                )
            else:
                hp_details = {}
                desc = f"{actor.name} uses bonus action {ba_name} and misses {target.name}."
        else:
            hp_details = {}
            desc = f"{actor.name} uses bonus action: {ba_name}."

        bonus_details: dict = {"bonus_action": ba_name, "subject_id": self.target_id}
        if hit and target:
            bonus_details.update(hp_details)
            bonus_details["subject_hp"] = target.current_hp
            bonus_details["damage"] = dmg
            bonus_details["damage_type"] = damage_type
            if mod_note:
                bonus_details["damage_breakdown"] = mod_note
        runner._log_event(
            run, round_num, turn_pos, actor.id, actor.name,
            "bonus_action", desc, bonus_details,
        )


# ---------------------------------------------------------------------------
# Resource-pool bonus actions
# ---------------------------------------------------------------------------

@dataclass
class SecondWindAction(BonusAction):
    """Fighter Second Wind: heal 1d10 + level."""

    @classmethod
    def max_uses(cls, level: int) -> int:
        if level >= 16:
            return 4
        if level >= 10:
            return 3
        if level >= 4:
            return 2
        return 1

    @staticmethod
    def heal_flat(level: int) -> int:
        return max(1, level)

    def _apply(self, ctx: ActionContext) -> None:
        from engine.features.scaling import pc_level

        actor = ctx.actor
        level = pc_level(actor)

        uses = actor.class_feature_uses if actor.class_feature_uses is not None else {}
        max_uses = self.max_uses(level)
        if uses.get("Second Wind", 0) >= max_uses:
            return

        uses["Second Wind"] = uses.get("Second Wind", 0) + 1
        actor.class_feature_uses = uses

        heal_roll = ctx.runner.roller.roll(10)
        heal = heal_roll + self.heal_flat(level)
        old_hp = actor.current_hp
        actor.current_hp = min(actor.max_hp, actor.current_hp + heal)
        actual = actor.current_hp - old_hp

        ctx.log(
            "bonus_action",
            f"{actor.name} uses Second Wind: heals {actual} HP (1d10[{heal_roll}] + {level}).",
            {
                "bonus_action": "Second Wind",
                "heal": actual,
                "actor_hp": actor.current_hp,
                "resource_delta": {"class_feature_uses": {"Second Wind": 1}},
            },
        )


@dataclass
class LayOnHandsAction(BonusAction):
    """Paladin Lay on Hands: spend HP pool to heal."""

    target_id: int = 0
    amount: int = 5

    @staticmethod
    def pool_max(level: int) -> int:
        return 5 * max(1, level)

    @classmethod
    def init_pools(cls, actor) -> None:
        from engine.features.scaling import pc_level

        actor.hp_pools["Lay on Hands"] = cls.pool_max(pc_level(actor))

    def _apply(self, ctx: ActionContext) -> None:
        actor = ctx.actor
        state = ctx.state
        pool = actor.hp_pools.get("Lay on Hands", 0)
        if pool <= 0:
            return

        target = state.get_by_id(self.target_id) or actor
        if target.is_dead:
            return

        spend = min(self.amount, pool, target.max_hp - target.current_hp)
        if spend <= 0:
            return

        actor.hp_pools["Lay on Hands"] = pool - spend
        target.current_hp += spend

        ctx.log(
            "bonus_action",
            f"{actor.name} uses Lay on Hands on {target.name}: +{spend} HP.",
            {
                "bonus_action": "Lay on Hands",
                "subject_id": target.id,
                "heal": spend,
                "subject_hp": target.current_hp,
                "resource_delta": {"hp_pools": {"Lay on Hands": -spend}},
            },
        )


def _spend_ki(actor, cost: int) -> bool:
    pool = actor.point_pools.get("Ki", 0)
    if pool < cost:
        return False
    actor.point_pools["Ki"] = pool - cost
    return True


@dataclass
class FlurryOfBlowsAction(BonusAction):
    """Monk: spend 1 Ki for two unarmed strikes."""

    target_id: int = 0

    def _apply(self, ctx: ActionContext) -> None:
        if not _spend_ki(ctx.actor, 1):
            return
        MartialArtsAction(target_id=self.target_id)._apply(ctx)
        MartialArtsAction(target_id=self.target_id)._apply(ctx)
        ctx.log(
            "bonus_action",
            f"{ctx.actor.name} uses Flurry of Blows (1 Ki).",
            {"bonus_action": "Flurry of Blows", "resource_delta": {"point_pools": {"Ki": -1}}},
        )


@dataclass
class StepOfTheWindAction(BonusAction):
    """Monk: spend 1 Ki to Dash as bonus action."""

    def _apply(self, ctx: ActionContext) -> None:
        actor = ctx.actor
        if not _spend_ki(actor, 1):
            return
        actor.movement_remaining += actor.speed
        ctx.log(
            "bonus_action",
            f"{ctx.actor.name} uses Step of the Wind: +{actor.speed * 5}ft movement (1 Ki).",
            {"bonus_action": "Step of the Wind", "resource_delta": {"point_pools": {"Ki": -1}}},
        )


@dataclass
class PatientDefenseAction(BonusAction):
    """Monk: spend 1 Ki to Dodge as bonus action."""

    def _apply(self, ctx: ActionContext) -> None:
        from engine.roll_modifiers import sync_condition_roll_modifiers

        actor = ctx.actor
        if not _spend_ki(actor, 1):
            return
        actor.conditions.append("dodging")
        sync_condition_roll_modifiers(actor, "dodging", True)
        ctx.log(
            "bonus_action",
            f"{actor.name} uses Patient Defense: Dodge (1 Ki).",
            {"bonus_action": "Patient Defense", "resource_delta": {"point_pools": {"Ki": -1}}},
        )


@dataclass
class HuntersMarkAction(BonusAction):
    """Ranger Hunter's Mark: concentration mark on target."""

    target_id: int = 0

    def _apply(self, ctx: ActionContext) -> None:
        actor = ctx.actor
        state = ctx.state
        target = state.get_by_id(self.target_id)
        if target is None or target.is_dead:
            return

        actor.is_concentrating = True
        actor.concentrating_spell_id = None
        ctx.runner._add_concentrating_condition(actor)
        target.active_effects.append({
            "type": "hunters_mark",
            "source_actor_id": actor.id,
            "label": "Hunter's Mark",
            "duration_rounds": 10,
            "concentration": True,
        })
        target.active_effects.append({
            "type": "grant_advantage_attacks_against",
            "source_actor_id": actor.id,
            "label": "Hunter's Mark",
            "duration_rounds": 10,
        })

        ctx.log(
            "bonus_action",
            f"{actor.name} casts Hunter's Mark on {target.name}.",
            {
                "bonus_action": "Hunter's Mark",
                "subject_id": target.id,
                "actor_conditions_added": ["concentrating"],
            },
        )
