"""Seed template scaling matches class_scaling lookups."""
from __future__ import annotations

import pytest

from engine.class_scaling import extra_attacks, indomitable_uses, second_wind_uses
from seed import _build_party


@pytest.mark.parametrize("level,uses", [(1, 1), (5, 2), (9, 2), (13, 3)])
def test_fighter_second_wind_in_seed(level, uses):
    party = _build_party(level, spell_id=lambda n: 1)
    fighter = party["fighter"]
    sw = next(f for f in fighter.class_features if f["name"] == "Second Wind")
    assert sw["uses_per_rest"] == second_wind_uses(level)


@pytest.mark.parametrize("level,extra", [(1, 0), (5, 1), (9, 1), (13, 2)])
def test_fighter_extra_attack_in_seed(level, extra):
    party = _build_party(level, spell_id=lambda n: 1)
    fighter = party["fighter"]
    ea_feat = next((f for f in fighter.class_features if f["name"] == "Extra Attack"), None)
    if extra == 0:
        assert ea_feat is None
    else:
        assert ea_feat["extra_attacks"] == extra_attacks(level, "Fighter")


def test_indomitable_in_seed_at_level_9():
    party = _build_party(9, spell_id=lambda n: 1)
    fighter = party["fighter"]
    ind = next(f for f in fighter.class_features if f["name"] == "Indomitable")
    assert ind["uses_per_rest"] == indomitable_uses(9)
