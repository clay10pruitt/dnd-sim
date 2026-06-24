"""
Standard non-attack actions: Dodge, Dash, Disengage, Grapple, Shove,
Hide, Search, and Skip.

Each class carries only the data it needs, implements execute(), and
provides a from_dict() classmethod for backward-compat with test code
that still passes raw action dicts.
"""
from __future__ import annotations

from dataclasses import dataclass

from engine.actions.base import Action, ActionContext
from engine.combat_helpers import _cell_label
from engine.roll_modifiers import sync_condition_roll_modifiers


@dataclass
class RecklessAttackAction(Action):
    """Barbarian Reckless Attack: advantage on attacks, enemies have adv against you."""

    def execute(self, ctx: ActionContext) -> None:
        from engine.roll_modifiers import add_reckless_attack_modifiers

        add_reckless_attack_modifiers(ctx.actor)
        ctx.log(
            "reckless_attack",
            f"{ctx.actor.name} attacks recklessly (advantage on attacks; attacks against have advantage).",
            {},
        )

    @classmethod
    def from_dict(cls, d: dict) -> RecklessAttackAction:
        return cls()


@dataclass
class DodgeAction(Action):
    """Take the Dodge action: appends 'dodging' condition, sets action_used."""

    def execute(self, ctx: ActionContext) -> None:
        actor = ctx.actor
        if actor.action_used:
            return
        ctx.log(
            "dodge",
            f"{actor.name} uses the Dodge action.",
            {},
        )
        actor.action_used = True
        actor.conditions.append("dodging")
        sync_condition_roll_modifiers(actor, "dodging", True)

    @classmethod
    def from_dict(cls, d: dict) -> DodgeAction:
        return cls()


@dataclass
class DashAction(Action):
    """Take the Dash action: adds actor.speed cells of movement."""

    def execute(self, ctx: ActionContext) -> None:
        actor = ctx.actor
        if actor.action_used:
            return
        extra = actor.speed
        actor.movement_remaining += extra
        ctx.log(
            "dash",
            f"{actor.name} Dashes, gaining {extra * 5}ft extra movement.",
            {},
        )
        actor.action_used = True

    @classmethod
    def from_dict(cls, d: dict) -> DashAction:
        return cls()


@dataclass
class DisengageAction(Action):
    """Take the Disengage action: sets disengaged = True, sets action_used."""

    def execute(self, ctx: ActionContext) -> None:
        actor = ctx.actor
        if actor.action_used:
            return
        actor.disengaged = True
        ctx.log(
            "disengage",
            f"{actor.name} uses the Disengage action. No opportunity attacks.",
            {},
        )
        actor.action_used = True

    @classmethod
    def from_dict(cls, d: dict) -> DisengageAction:
        return cls()


@dataclass
class GrappleAction(Action):
    """STR(Athletics) vs target's Athletics or Acrobatics. Success → 'grappled'."""

    target_id: int = 0
    shove_type: str | None = None  # unused for grapple; included for symmetry with Shove

    def execute(self, ctx: ActionContext) -> None:
        actor = ctx.actor
        if actor.action_used:
            return

        state = ctx.state
        runner = ctx.runner

        target = state.get_by_id(self.target_id)
        if target is None or target.is_dead:
            return
        if not state.grid.adjacent(actor.position, target.position):
            return

        atk_roll = runner.roller.roll(20) + actor.str_mod + actor.raw.proficiency_bonus
        def_athletics = runner.roller.roll(20) + target.str_mod + target.raw.proficiency_bonus
        def_acrobatics = runner.roller.roll(20) + target.dex_mod + target.raw.proficiency_bonus
        def_roll = max(def_athletics, def_acrobatics)
        success = atk_roll > def_roll

        if success:
            if "grappled" not in target.conditions:
                target.conditions.append("grappled")
            if target.id not in actor.grappling:
                actor.grappling.append(target.id)
            desc = (
                f"{actor.name} grapples {target.name}! "
                f"(Athletics {atk_roll} vs {def_roll}) — {target.name} is grappled."
            )
        else:
            desc = (
                f"{actor.name} attempts to grapple {target.name} but fails "
                f"(Athletics {atk_roll} vs {def_roll})."
            )

        ctx.log(
            "grapple", desc,
            {"target_id": target.id, "success": success,
             "attacker_roll": atk_roll, "defender_roll": def_roll},
        )
        actor.action_used = True

    @classmethod
    def from_dict(cls, d: dict) -> GrappleAction:
        return cls(target_id=d.get("target_id", 0))


@dataclass
class ShoveAction(Action):
    """STR(Athletics) contest. Success → prone or 5-ft push."""

    target_id: int = 0
    shove_type: str = "prone"

    def execute(self, ctx: ActionContext) -> None:
        actor = ctx.actor
        if actor.action_used:
            return

        state = ctx.state
        runner = ctx.runner

        target = state.get_by_id(self.target_id)
        if target is None or target.is_dead:
            return
        if not state.grid.adjacent(actor.position, target.position):
            return

        atk_roll = runner.roller.roll(20) + actor.str_mod + actor.raw.proficiency_bonus
        def_athletics = runner.roller.roll(20) + target.str_mod + target.raw.proficiency_bonus
        def_acrobatics = runner.roller.roll(20) + target.dex_mod + target.raw.proficiency_bonus
        def_roll = max(def_athletics, def_acrobatics)
        success = atk_roll > def_roll
        shove_type = self.shove_type

        if success:
            if shove_type == "prone":
                if "prone" not in target.conditions:
                    target.conditions.append("prone")
                desc = (
                    f"{actor.name} shoves {target.name} prone! "
                    f"(Athletics {atk_roll} vs {def_roll})"
                )
            else:
                ax, ay = actor.position
                tx, ty = target.position
                dx = 0 if tx == ax else (tx - ax) // abs(tx - ax)
                dy = 0 if ty == ay else (ty - ay) // abs(ty - ay)
                new_pos = (tx + dx, ty + dy)
                occupied = {c.position for c in state.all_living() if c.id != target.id}
                if (
                    state.grid.in_bounds(*new_pos)
                    and state.grid.is_passable(*new_pos)
                    and new_pos not in occupied
                ):
                    target.position = new_pos
                    desc = (
                        f"{actor.name} shoves {target.name} back to {_cell_label(new_pos)}! "
                        f"(Athletics {atk_roll} vs {def_roll})"
                    )
                else:
                    desc = (
                        f"{actor.name} shoves {target.name} — nowhere to push! "
                        f"(Athletics {atk_roll} vs {def_roll})"
                    )
        else:
            desc = (
                f"{actor.name} attempts to shove {target.name} but fails "
                f"(Athletics {atk_roll} vs {def_roll})."
            )

        ctx.log(
            "shove", desc,
            {
                "target_id": target.id, "success": success,
                "shove_type": shove_type,
                "attacker_roll": atk_roll, "defender_roll": def_roll,
            },
        )
        actor.action_used = True

    @classmethod
    def from_dict(cls, d: dict) -> ShoveAction:
        return cls(
            target_id=d.get("target_id", 0),
            shove_type=d.get("shove_type", "prone"),
        )


@dataclass
class HideAction(Action):
    """DEX(Stealth) vs enemies' Passive Perception. Success → 'hidden' condition."""

    def execute(self, ctx: ActionContext) -> None:
        actor = ctx.actor
        if actor.action_used:
            return

        runner = ctx.runner
        state = ctx.state

        stealth_mod = actor.dex_mod
        skill_profs = getattr(actor.raw, "skill_proficiencies", {}) or {}
        if "stealth" in skill_profs:
            stealth_mod += actor.raw.proficiency_bonus
        d20_roll = runner.roller.roll(20)
        stealth_roll = d20_roll + stealth_mod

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
            desc = f"{actor.name} hides successfully (Stealth {stealth_roll}). Enemies are unaware!"
        else:
            desc = (
                f"{actor.name} attempts to hide (Stealth {stealth_roll}) "
                f"but is spotted by {', '.join(spotted_by)}."
            )

        ctx.log(
            "hide", desc,
            {
                "stealth_roll": stealth_roll,
                "roll": d20_roll,
                "skill_modifier": stealth_mod,
                "total": stealth_roll,
                "skill": "stealth",
                "hidden": not bool(spotted_by),
            },
        )
        actor.action_used = True

    @classmethod
    def from_dict(cls, d: dict) -> HideAction:
        return cls()


@dataclass
class SearchAction(Action):
    """WIS(Perception) check to reveal hidden enemies."""

    def execute(self, ctx: ActionContext) -> None:
        actor = ctx.actor
        if actor.action_used:
            return

        runner = ctx.runner
        state = ctx.state

        perc_mod = actor.wis_mod
        skill_profs = getattr(actor.raw, "skill_proficiencies", {}) or {}
        if "perception" in skill_profs:
            perc_mod += actor.raw.proficiency_bonus
        perc_roll = runner.roller.roll(20) + perc_mod

        found = []
        for enemy in state.living_enemies_of(actor):
            if "hidden" not in enemy.conditions:
                continue
            passive_stealth = 10 + enemy.dex_mod
            e_profs = getattr(enemy.raw, "skill_proficiencies", {}) or {}
            if "stealth" in e_profs:
                passive_stealth += enemy.raw.proficiency_bonus
            if perc_roll >= passive_stealth:
                enemy.conditions.remove("hidden")
                found.append(enemy.name)

        if found:
            desc = f"{actor.name} searches and spots {', '.join(found)} (Perception {perc_roll})!"
        else:
            desc = f"{actor.name} searches but finds nothing new (Perception {perc_roll})."

        ctx.log(
            "search", desc,
            {"perception_roll": perc_roll, "found": found},
        )
        actor.action_used = True

    @classmethod
    def from_dict(cls, d: dict) -> SearchAction:
        return cls()


@dataclass
class SkipAction(Action):
    """Pass the turn. Logs a skip event and mutates no state."""

    def execute(self, ctx: ActionContext) -> None:
        ctx.log("skip", f"{ctx.actor.name} takes no action.", {})

    @classmethod
    def from_dict(cls, d: dict) -> SkipAction:
        return cls()
