"""Centralized HP damage, healing, and death-save resolution."""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from engine import conditions

if TYPE_CHECKING:
    from engine.combat import CombatRunner, CombatState, CreatureState


def is_making_death_saves(creature: CreatureState) -> bool:
    """True when a PC is unconscious at 0 HP and rolling death saves."""
    return (
        creature.creature_type == "pc"
        and not creature.is_dead
        and not creature.is_stable
        and creature.current_hp <= 0
        and "unconscious" in creature.conditions
    )


def apply_hp_change(
    runner: CombatRunner,
    state: CombatState,
    actor: CreatureState | None,
    target: CreatureState,
    amount: int,
    *,
    is_crit: bool = False,
) -> dict[str, Any]:
    """
    Apply positive damage or negative healing to target.

    Returns detail fragments for combat events (target_hp, target_dead, conditions_*).
    """
    details: dict[str, Any] = {
        "target_hp": target.current_hp,
        "target_dead": target.is_dead,
    }

    if amount < 0:
        heal = -amount
        removed = []
        if target.current_hp == 0 and "unconscious" in target.conditions:
            removed = conditions.wake_from_unconscious(target)
        target.current_hp = min(target.max_hp, target.current_hp + heal)
        if removed:
            details["target_conditions_removed"] = removed
        details["target_hp"] = target.current_hp
        details["target_dead"] = target.is_dead
        return details

    if amount <= 0:
        return details

    if actor is not None:
        state.threat.record_damage(actor.id, target.id, amount)

    # Damage to unconscious PC at 0 HP → death save failures
    if (
        target.creature_type == "pc"
        and target.current_hp == 0
        and "unconscious" in target.conditions
        and not target.is_dead
    ):
        target.death_save_failures += 2 if is_crit else 1
        if target.death_save_failures >= 3:
            _mark_dead(runner, state, actor, target, details)
        details["target_hp"] = target.current_hp
        details["target_dead"] = target.is_dead
        details["death_save_failures"] = target.death_save_failures
        return details

    target.current_hp = max(0, target.current_hp - amount)

    if target.current_hp == 0 and not target.is_dead:
        if target.creature_type == "pc":
            added = conditions.apply_unconscious_on_zero(target)
            details["target_conditions_added"] = added
            details["target_dead"] = False
        else:
            _mark_dead(runner, state, actor, target, details)

    details["target_hp"] = target.current_hp
    details["target_dead"] = target.is_dead
    return details


def _mark_dead(
    runner: CombatRunner,
    state: CombatState,
    actor: CreatureState | None,
    target: CreatureState,
    details: dict[str, Any],
) -> None:
    target.is_dead = True
    details["target_dead"] = True
    if actor is not None:
        state.threat.record_kill(actor.id, target.id, target.team, state.round_number)


def resolve_death_save(
    runner: CombatRunner,
    state: CombatState,
    actor: CreatureState,
    round_num: int,
    turn_pos: int,
) -> None:
    """Roll a death save at the start of an unconscious PC's turn."""
    if actor.creature_type != "pc" or actor.is_dead:
        return
    if actor.is_stable or actor.current_hp > 0:
        return
    if "unconscious" not in actor.conditions:
        return

    roll = runner.roller.roll(20)
    conditions_removed: list[str] = []
    outcome: str
    failures_before = actor.death_save_failures
    successes_before = actor.death_save_successes

    if roll == 20:
        outcome = "critical_success"
        actor.current_hp = 1
        conditions_removed = conditions.wake_from_unconscious(actor)
    elif roll == 1:
        outcome = "critical_failure"
        actor.death_save_failures += 2
    elif roll >= 10:
        outcome = "success"
        actor.death_save_successes += 1
    else:
        outcome = "failure"
        actor.death_save_failures += 1

    if outcome != "critical_success" and actor.death_save_successes >= 3:
        outcome = "stable"
        actor.is_stable = True
        conditions_removed = conditions.wake_from_unconscious(actor)

    if actor.death_save_failures >= 3 and not actor.is_dead:
        outcome = "died"
        actor.is_dead = True
        runner._log_event(
            runner.run, round_num, turn_pos, actor.id, actor.name,
            "death",
            f"{actor.name} has died.",
            {"victim_id": actor.id, "victim_name": actor.name},
        )

    failures_added = actor.death_save_failures - failures_before
    successes_added = actor.death_save_successes - successes_before
    desc = (
        f"{actor.name} death save: {roll} "
        f"({outcome}; "
        f"+{successes_added} success, +{failures_added} failure; "
        f"successes {actor.death_save_successes}/3, "
        f"failures {actor.death_save_failures}/3)."
    )
    runner._log_event(
        runner.run, round_num, turn_pos, actor.id, actor.name,
        "death_save",
        desc,
        {
            "roll": roll,
            "successes": actor.death_save_successes,
            "failures": actor.death_save_failures,
            "successes_added": successes_added,
            "failures_added": failures_added,
            "outcome": outcome,
            "target_hp": actor.current_hp,
            "conditions_removed": conditions_removed,
        },
    )
