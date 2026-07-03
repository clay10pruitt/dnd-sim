"""Typed builders for the state-mutation portion of combat-event ``details``.

Every combat event carries a free-form ``details`` dict. The part of it that
mutates creature state during replay follows a strict two-channel convention so
the frontend never has to guess *which* creature a change applies to:

* ``actor_*``   — self-effects on the event's ``actor_id`` (the acting creature):
  ``actor_hp``, ``actor_conditions_added``, ``actor_conditions_removed``.
* ``subject_*`` — effects on the creature acted upon (formerly the inconsistent
  ``target_*`` / ``victim_*`` prefixes): ``subject_id``, ``subject_name``,
  ``subject_hp``, ``subject_dead``, ``subject_conditions_added``,
  ``subject_conditions_removed``.

A single event may carry *both* channels (e.g. a damaging concentration spell:
the caster gains ``concentrating`` via ``actor_*`` while the target takes damage
via ``subject_*``). AoE spells carry one ``subject_*`` block per target inside
``results``.

Producers should build these fragments through the helpers here rather than
writing raw string keys — that is what prevents the "conditions logged on the
attacker instead of the target" class of bug.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from engine.combat import CreatureState

# Canonical subject-channel keys (the creature acted upon).
SUBJECT_ID = "subject_id"
SUBJECT_NAME = "subject_name"
SUBJECT_HP = "subject_hp"
SUBJECT_DEAD = "subject_dead"
SUBJECT_CONDITIONS_ADDED = "subject_conditions_added"
SUBJECT_CONDITIONS_REMOVED = "subject_conditions_removed"

# Canonical actor-channel keys (the acting creature's self-effects).
ACTOR_HP = "actor_hp"
ACTOR_CONDITIONS_ADDED = "actor_conditions_added"
ACTOR_CONDITIONS_REMOVED = "actor_conditions_removed"


def subject_state(
    subject_id: int,
    *,
    name: str | None = None,
    hp: int | None = None,
    dead: bool | None = None,
    conditions_added: list[str] | None = None,
    conditions_removed: list[str] | None = None,
) -> dict[str, Any]:
    """State-change fragment for the creature acted upon."""
    d: dict[str, Any] = {SUBJECT_ID: subject_id}
    if name is not None:
        d[SUBJECT_NAME] = name
    if hp is not None:
        d[SUBJECT_HP] = hp
    if dead is not None:
        d[SUBJECT_DEAD] = dead
    if conditions_added:
        d[SUBJECT_CONDITIONS_ADDED] = conditions_added
    if conditions_removed:
        d[SUBJECT_CONDITIONS_REMOVED] = conditions_removed
    return d


def actor_state(
    *,
    hp: int | None = None,
    conditions_added: list[str] | None = None,
    conditions_removed: list[str] | None = None,
) -> dict[str, Any]:
    """State-change fragment for the acting creature affecting itself."""
    d: dict[str, Any] = {}
    if hp is not None:
        d[ACTOR_HP] = hp
    if conditions_added:
        d[ACTOR_CONDITIONS_ADDED] = conditions_added
    if conditions_removed:
        d[ACTOR_CONDITIONS_REMOVED] = conditions_removed
    return d


def death_details(subject: CreatureState) -> dict[str, Any]:
    """Details payload for a ``death`` event."""
    return {SUBJECT_ID: subject.id, SUBJECT_NAME: subject.name}
