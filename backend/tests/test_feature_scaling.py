"""Tests for feature-owned scaling on action and passive classes."""
from __future__ import annotations

import pytest

from engine.actions.bonus import LayOnHandsAction, SecondWindAction
from engine.actions.feature import (
    BardicInspirationAction,
    IndomitableAction,
    RageAction,
)
from engine.features.passives import (
    BarbarianExtraAttack,
    ChannelDivinity,
    FighterExtraAttack,
    KiPool,
    SneakAttack,
)


@pytest.mark.parametrize("level,uses", [(1, 1), (4, 2), (10, 3), (16, 4)])
def test_second_wind_uses(level, uses):
    assert SecondWindAction.max_uses(level) == uses


@pytest.mark.parametrize("level,bonus", [(1, 1), (5, 5), (13, 13)])
def test_second_wind_heal_flat(level, bonus):
    assert SecondWindAction.heal_flat(level) == bonus


@pytest.mark.parametrize("level,extra", [(4, 0), (5, 1), (11, 2), (20, 3)])
def test_fighter_extra_attacks(level, extra):
    assert FighterExtraAttack.extra_attacks(level) == extra


@pytest.mark.parametrize("level,extra", [(4, 0), (5, 1), (13, 1)])
def test_barbarian_extra_attacks(level, extra):
    assert BarbarianExtraAttack.extra_attacks(level) == extra


@pytest.mark.parametrize("level,bonus", [(1, 2), (9, 3), (16, 4)])
def test_rage_damage_bonus(level, bonus):
    assert RageAction.damage_bonus(level) == bonus


@pytest.mark.parametrize("level,uses", [(1, 2), (6, 3), (12, 4), (17, 5), (20, 6)])
def test_rage_uses(level, uses):
    assert RageAction.max_uses(level) == uses


@pytest.mark.parametrize("level,die", [(1, "d6"), (5, "d8"), (10, "d10"), (15, "d12")])
def test_bardic_inspiration_die(level, die):
    assert BardicInspirationAction.inspiration_die(level) == die


@pytest.mark.parametrize("level,ki", [(1, 0), (2, 2), (9, 9)])
def test_ki_points(level, ki):
    assert KiPool.pool_max(level) == ki


@pytest.mark.parametrize("level,pool", [(1, 5), (5, 25), (13, 65)])
def test_lay_on_hands_pool(level, pool):
    assert LayOnHandsAction.pool_max(level) == pool


@pytest.mark.parametrize("level,uses", [(8, None), (9, 1), (13, 2), (17, 3)])
def test_indomitable_uses(level, uses):
    assert IndomitableAction.max_uses(level) == uses


@pytest.mark.parametrize("level,uses", [(4, 0), (5, 2), (9, 2)])
def test_channel_divinity_uses(level, uses):
    assert ChannelDivinity.max_uses(level) == uses


@pytest.mark.parametrize(
    "level,count",
    [(1, 1), (2, 1), (3, 2), (4, 2), (5, 3), (7, 4), (9, 5), (11, 6), (13, 7), (20, 10)],
)
def test_sneak_attack_count(level, count):
    assert SneakAttack.dice_count(level) == count
