"""Guards for the typed combat-event details contract (engine/events.py).

The frontend replay reducer relies on a strict two-channel convention for
state mutations logged on combat events:

* ``actor_*``   — self-effects on the event's ``actor_id``.
* ``subject_*`` — effects on the creature acted upon.

These tests exercise the builder helpers and statically forbid the legacy
``target_*`` / ``victim_*`` / bare ``conditions_*`` detail keys from creeping
back into event producers.
"""
from __future__ import annotations

from pathlib import Path

from engine import events

ENGINE_DIR = Path(__file__).resolve().parent.parent / "engine"

# Quoted string literals that must never appear in engine event producers.
# (``target_id`` / ``victim_id`` are intentionally allowed: they remain valid
# as action-payload keys and as ``ThreatLedger`` keyword arguments.)
FORBIDDEN_DETAIL_LITERALS = (
    '"target_hp"', "'target_hp'",
    '"target_dead"', "'target_dead'",
    '"target_name"', "'target_name'",
    '"target_ac"', "'target_ac'",
    '"target_conditions_added"', "'target_conditions_added'",
    '"target_conditions_removed"', "'target_conditions_removed'",
    '"victim_name"', "'victim_name'",
    '"conditions_added"', "'conditions_added'",
    '"conditions_removed"', "'conditions_removed'",
)


class TestSubjectStateBuilder:
    def test_minimal(self):
        assert events.subject_state(7) == {"subject_id": 7}

    def test_full(self):
        d = events.subject_state(
            7, name="Goblin", hp=3, dead=False,
            conditions_added=["unconscious"], conditions_removed=["prone"],
        )
        assert d == {
            "subject_id": 7,
            "subject_name": "Goblin",
            "subject_hp": 3,
            "subject_dead": False,
            "subject_conditions_added": ["unconscious"],
            "subject_conditions_removed": ["prone"],
        }

    def test_omits_empty_optionals(self):
        d = events.subject_state(1, hp=5, conditions_added=[], conditions_removed=None)
        assert d == {"subject_id": 1, "subject_hp": 5}


class TestActorStateBuilder:
    def test_hp_only(self):
        assert events.actor_state(hp=12) == {"actor_hp": 12}

    def test_conditions(self):
        assert events.actor_state(conditions_added=["concentrating"]) == {
            "actor_conditions_added": ["concentrating"],
        }

    def test_empty(self):
        assert events.actor_state() == {}


class TestNoLegacyDetailKeys:
    def test_engine_producers_use_subject_actor_convention(self):
        offenders: list[str] = []
        for path in ENGINE_DIR.rglob("*.py"):
            if path.name == "events.py":
                continue
            text = path.read_text(encoding="utf-8")
            for literal in FORBIDDEN_DETAIL_LITERALS:
                if literal in text:
                    offenders.append(f"{path.relative_to(ENGINE_DIR)}: {literal}")
        assert not offenders, (
            "Legacy event-detail keys found; use engine.events builders / the "
            "subject_*/actor_* convention instead:\n" + "\n".join(offenders)
        )
