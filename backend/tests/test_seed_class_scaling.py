"""Seed template scaling matches feature class methods."""
from __future__ import annotations

import pytest

from engine.actions.bonus import SecondWindAction
from engine.actions.feature import IndomitableAction
from engine.features.passives import FighterExtraAttack
from seed import _build_party


@pytest.mark.parametrize("level", [1, 5, 9, 13])
def test_fighter_seed_scaling(level):
    party = _build_party(level, lambda n: 0)
    fighter = party["fighter"]
    features = {f["name"]: f for f in fighter.class_features}

    assert features["Second Wind"]["uses_per_rest"] == SecondWindAction.max_uses(level)
    if level >= 5:
        ea_feat = features["Extra Attack"]
        assert ea_feat["extra_attacks"] == FighterExtraAttack.extra_attacks(level)
    indomitable_max = IndomitableAction.max_uses(level)
    if indomitable_max:
        assert features["Indomitable"]["uses_per_rest"] == indomitable_max
    else:
        assert "Indomitable" not in features
