"""Tests for transformation lifecycle and rage benefits."""
from __future__ import annotations

from engine.combat_helpers import apply_damage_modifiers
from engine.transformations import (
    get_damage_resistances,
    get_rage_damage_bonus,
    start_transformation,
    tick_transformations,
)
from tests.conftest import make_creature_raw, make_creature_state


def test_rage_transformation_resistance():
    raw = make_creature_raw(damage_resistances=[])
    creature = make_creature_state(1, raw=raw)
    start_transformation(creature, {
        "name": "Rage",
        "condition": "raging",
        "rounds_remaining": 2,
        "benefits": {
            "damage_resistances": ["bludgeoning", "piercing", "slashing"],
            "bonus_damage_flat": 3,
            "melee_str_advantage": True,
        },
    })
    assert "raging" in creature.conditions
    assert "bludgeoning" in get_damage_resistances(creature)
    assert get_rage_damage_bonus(creature) == 3
    reduced = apply_damage_modifiers(creature, 10, "slashing")
    assert reduced == 5


def test_transformation_ticks_down():
    creature = make_creature_state(1)
    start_transformation(creature, {
        "name": "Rage",
        "condition": "raging",
        "rounds_remaining": 1,
        "benefits": {},
    })
    ended = tick_transformations(creature)
    assert ended == ["Rage"]
    assert not creature.active_transformations
    assert "raging" not in creature.conditions
