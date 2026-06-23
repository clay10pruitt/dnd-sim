"""
Bonus-action variants.

All subclass BonusAction, which enforces the bonus_action_used guard and
sets the flag after resolution.  Each subtype carries its own data fields
and implements _apply().
"""
from __future__ import annotations

from abc import abstractmethod
from dataclasses import dataclass, field

from engine.actions.base import Action, ActionContext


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
    def from_dict(cls, d: dict) -> "BonusAction":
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
        if hit:
            dice_count, dice_sides = runner._parse_dice(damage_dice)
            roll_count = dice_count * 2 if crit else dice_count
            rolls = runner.roller.roll_dice(roll_count, dice_sides)
            damage = max(1, sum(rolls) + damage_mod)
            target.current_hp = max(0, target.current_hp - damage)
            if target.current_hp == 0:
                target.is_dead = True
            state.threat.record_damage(actor.id, target.id, damage)
            if target.is_dead:
                state.threat.record_kill(actor.id, target.id, target.team, round_num)
            note = "CRIT! " if crit else ""
            desc = (
                f"{note}{actor.name} off-hand {weapon_name} hits {target.name} "
                f"for {damage} {damage_type} damage "
                f"(roll {roll}+{attack_bonus}={total} vs AC {target.ac})."
            )
            if target.is_dead:
                desc += f" {target.name} is dead!"
        else:
            fumble_note = "FUMBLE! " if fumble else ""
            desc = (
                f"{fumble_note}{actor.name} off-hand {weapon_name} misses {target.name} "
                f"(roll {roll}+{attack_bonus}={total} vs AC {target.ac})."
            )

        runner._log_event(
            run, round_num, turn_pos, actor.id, actor.name,
            "off_hand_attack", desc,
            {
                "target_id": target.id, "roll": roll, "total": total,
                "hit": hit, "crit": crit, "fumble": fumble,
                "damage": damage, "damage_type": damage_type,
                "target_hp": target.current_hp, "target_dead": target.is_dead,
            },
        )

        if hit and target.is_dead:
            runner._log_event(
                run, round_num, turn_pos, actor.id, actor.name,
                "death", f"{target.name} has died.",
                {"victim_id": target.id, "victim_name": target.name},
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
            stealth_roll = runner.roller.roll(20) + stealth_mod
            spotted_by = []
            for enemy in state.living_enemies_of(actor):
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
                {"bonus_action": "Cunning Action: Hide", "stealth_roll": stealth_roll},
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
            target.current_hp = max(0, target.current_hp - dmg_ma)
            if target.current_hp == 0:
                target.is_dead = True
            state.threat.record_damage(actor.id, target.id, dmg_ma)
            if target.is_dead:
                state.threat.record_kill(actor.id, target.id, target.team, round_num)
            desc = (
                f"{actor.name} Martial Arts bonus unarmed strike hits {target.name} "
                f"for {dmg_ma} {damage_type} damage "
                f"(roll {roll}+{attack_bonus}={total} vs AC {target.ac})."
            )
            if target.is_dead:
                desc += f" {target.name} is dead!"
        else:
            desc = (
                f"{actor.name} Martial Arts bonus unarmed strike misses {target.name} "
                f"(roll {roll}+{attack_bonus}={total} vs AC {target.ac})."
            )

        runner._log_event(
            run, round_num, turn_pos, actor.id, actor.name,
            "bonus_action", desc,
            {
                "bonus_action": "Martial Arts",
                "target_id": self.target_id,
                "roll": roll, "total": total, "hit": hit_ma,
            },
        )
        if hit_ma and target.is_dead:
            runner._log_event(
                run, round_num, turn_pos, actor.id, actor.name,
                "death", f"{target.name} has died.",
                {"victim_id": target.id, "victim_name": target.name},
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
        if damage_dice and target and not target.is_dead:
            attack_bonus = ba.get(
                "attack_bonus", actor.str_mod + actor.raw.proficiency_bonus
            )
            roll = runner.roller.roll(20)
            total = roll + attack_bonus
            if total >= target.ac or roll == 20:
                hit = True
                dmg = runner.roller.parse_and_roll(damage_dice)
                target.current_hp = max(0, target.current_hp - dmg)
                if target.current_hp == 0:
                    target.is_dead = True
                state.threat.record_damage(actor.id, target.id, dmg)
                if target.is_dead:
                    state.threat.record_kill(actor.id, target.id, target.team, round_num)
                desc = f"{actor.name} uses bonus action {ba_name} and hits {target.name} for {dmg} damage."
            else:
                desc = f"{actor.name} uses bonus action {ba_name} and misses {target.name}."
        else:
            desc = f"{actor.name} uses bonus action: {ba_name}."

        bonus_details: dict = {"bonus_action": ba_name, "target_id": self.target_id}
        if hit and target:
            bonus_details["target_hp"] = target.current_hp
        runner._log_event(
            run, round_num, turn_pos, actor.id, actor.name,
            "bonus_action", desc, bonus_details,
        )
