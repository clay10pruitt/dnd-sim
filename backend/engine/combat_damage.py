"""Centralized HP damage, healing, and death-save resolution."""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from engine import conditions, events

if TYPE_CHECKING:
    from engine.combat import CombatRunner, CombatState, CreatureState

DEATH_SAVE_SUCCESS_LIMIT = 3
DEATH_SAVE_FAILURE_LIMIT = 3


def is_making_death_saves(creature: CreatureState) -> bool:
    """True when a PC is unconscious at 0 HP and rolling death saves."""
    return (
        creature.creature_type == "pc"
        and not creature.is_dead
        and not creature.is_stable
        and creature.current_hp <= 0
        and "unconscious" in creature.conditions
    )


def apply_damage(
    runner: CombatRunner,
    state: CombatState,
    actor: CreatureState | None,
    target: CreatureState,
    amount: int,
    *,
    is_crit: bool = False,
) -> dict[str, Any]:
    """
    Apply positive damage to target.

    Returns a subject-channel detail fragment (subject_id/subject_hp/
    subject_dead/subject_conditions_added, plus death_save_failures).
    """
    if amount <= 0:
        return events.subject_state(target.id, hp=target.current_hp, dead=target.is_dead)

    if actor is not None:
        state.threat.record_damage(actor.id, target.id, amount)

    # Damage to a downed PC translates into death-save failures.
    if is_making_death_saves(target):
        target.death_save_failures += 2 if is_crit else 1
        if target.death_save_failures >= DEATH_SAVE_FAILURE_LIMIT:
            _mark_dead(state, actor, target)
        details = events.subject_state(target.id, hp=target.current_hp, dead=target.is_dead)
        details["death_save_failures"] = target.death_save_failures
        return details

    target.current_hp = max(0, target.current_hp - amount)

    conditions_added: list[str] | None = None
    if target.current_hp == 0 and not target.is_dead:
        if target.creature_type == "pc":
            conditions_added = conditions.apply_unconscious_on_zero(target)
        else:
            _mark_dead(state, actor, target)

    return events.subject_state(
        target.id,
        hp=target.current_hp,
        dead=target.is_dead,
        conditions_added=conditions_added,
    )


def apply_healing(
    runner: CombatRunner,
    state: CombatState,
    healer: CreatureState | None,
    target: CreatureState,
    amount: int,
) -> dict[str, Any]:
    """
    Apply positive healing to target, waking an unconscious PC if healed above 0.

    Returns a subject-channel detail fragment (subject_id/subject_hp/
    subject_dead/subject_conditions_removed).
    """
    if amount <= 0:
        return events.subject_state(target.id, hp=target.current_hp, dead=target.is_dead)

    conditions_removed: list[str] | None = None
    if target.current_hp == 0 and "unconscious" in target.conditions:
        removed = conditions.wake_from_unconscious(target)
        if removed:
            conditions_removed = removed

    target.current_hp = min(target.max_hp, target.current_hp + amount)
    return events.subject_state(
        target.id,
        hp=target.current_hp,
        dead=target.is_dead,
        conditions_removed=conditions_removed,
    )


def _mark_dead(
    state: CombatState,
    actor: CreatureState | None,
    target: CreatureState,
) -> None:
    """Single place that flips a creature to dead and records the kill."""
    target.is_dead = True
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

    if outcome != "critical_success" and actor.death_save_successes >= DEATH_SAVE_SUCCESS_LIMIT:
        outcome = "stable"
        actor.is_stable = True
        conditions_removed = conditions.wake_from_unconscious(actor)

    died = False
    if actor.death_save_failures >= DEATH_SAVE_FAILURE_LIMIT and not actor.is_dead:
        outcome = "died"
        died = True
        _mark_dead(state, None, actor)

    failures_added = actor.death_save_failures - failures_before
    successes_added = actor.death_save_successes - successes_before
    desc = (
        f"{actor.name} death save: {roll} "
        f"({outcome}; "
        f"+{successes_added} success, +{failures_added} failure; "
        f"successes {actor.death_save_successes}/3, "
        f"failures {actor.death_save_failures}/3)."
    )
    ds_details = {
        "roll": roll,
        "successes": actor.death_save_successes,
        "failures": actor.death_save_failures,
        "successes_added": successes_added,
        "failures_added": failures_added,
        "outcome": outcome,
        **events.subject_state(
            actor.id, hp=actor.current_hp, conditions_removed=conditions_removed or None,
        ),
    }
    runner._log_event(
        runner.run, round_num, turn_pos, actor.id, actor.name,
        "death_save",
        desc,
        ds_details,
    )

    # Emit the death event only after the death_save event so replay never
    # shows the effect (death) before its cause (the failed save).
    if died:
        runner._log_event(
            runner.run, round_num, turn_pos, actor.id, actor.name,
            "death",
            f"{actor.name} has died.",
            events.death_details(actor),
        )
