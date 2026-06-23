"""Tests for class_scaling level breakpoints."""
from __future__ import annotations

import pytest

from engine.class_scaling import (
    bardic_inspiration_die,
    extra_attacks,
    indomitable_uses,
    ki_points,
    lay_on_hands_pool,
    rage_damage_bonus,
    rage_uses,
    second_wind_heal_flat,
    second_wind_uses,
    sneak_attack_count,
)


@pytest.mark.parametrize("level,uses", [(1, 1), (4, 2), (10, 3), (16, 4)])
def test_second_wind_uses(level, uses):
    assert second_wind_uses(level) == uses


@pytest.mark.parametrize("level,bonus", [(1, 1), (5, 5), (13, 13)])
def test_second_wind_heal_flat(level, bonus):
    assert second_wind_heal_flat(level) == bonus


@pytest.mark.parametrize("level,extra", [(4, 0), (5, 1), (11, 2), (20, 3)])
def test_fighter_extra_attacks(level, extra):
    assert extra_attacks(level, "Fighter") == extra


@pytest.mark.parametrize("level,bonus", [(1, 2), (9, 3), (16, 4)])
def test_rage_damage_bonus(level, bonus):
    assert rage_damage_bonus(level) == bonus


@pytest.mark.parametrize("level,uses", [(1, 2), (6, 3), (12, 4), (17, 5), (20, 6)])
def test_rage_uses(level, uses):
    assert rage_uses(level) == uses


@pytest.mark.parametrize("level,die", [(1, "d6"), (5, "d8"), (10, "d10"), (15, "d12")])
def test_bardic_inspiration_die(level, die):
    assert bardic_inspiration_die(level) == die


@pytest.mark.parametrize("level,ki", [(1, 0), (2, 2), (9, 9)])
def test_ki_points(level, ki):
    assert ki_points(level) == ki


@pytest.mark.parametrize("level,pool", [(1, 5), (5, 25), (13, 65)])
def test_lay_on_hands_pool(level, pool):
    assert lay_on_hands_pool(level) == pool


@pytest.mark.parametrize("level,uses", [(8, 0), (9, 1), (13, 2), (17, 3)])
def test_indomitable_uses(level, uses):
    assert indomitable_uses(level) == uses


@pytest.mark.parametrize("level,count", [(1, 1), (5, 3), (9, 5), (13, 7)])
def test_sneak_attack_count(level, count):
    assert sneak_attack_count(level) == count
