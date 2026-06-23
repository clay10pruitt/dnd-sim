"""
PHB 2024 level breakpoints for class features.

Single source of truth for seed builders, action implementations, and tests.
"""
from __future__ import annotations


def second_wind_uses(level: int) -> int:
    if level >= 16:
        return 4
    if level >= 10:
        return 3
    if level >= 4:
        return 2
    return 1


def second_wind_heal_flat(level: int) -> int:
    return max(1, level)


def extra_attacks(level: int, pc_class: str) -> int:
    if pc_class.lower() != "fighter":
        return 0
    if level >= 20:
        return 3
    if level >= 11:
        return 2
    if level >= 5:
        return 1
    return 0


def indomitable_uses(level: int) -> int:
    if level >= 17:
        return 3
    if level >= 13:
        return 2
    if level >= 9:
        return 1
    return 0


def rage_uses(level: int) -> int:
    if level >= 20:
        return 6
    if level >= 17:
        return 5
    if level >= 12:
        return 4
    if level >= 6:
        return 3
    return 2


def rage_damage_bonus(level: int) -> int:
    if level >= 16:
        return 4
    if level >= 9:
        return 3
    return 2


def bardic_inspiration_die(level: int) -> str:
    if level >= 15:
        return "d12"
    if level >= 10:
        return "d10"
    if level >= 5:
        return "d8"
    return "d6"


def bardic_inspiration_uses(cha_mod: int) -> int:
    return max(1, cha_mod)


def ki_points(level: int) -> int:
    return level if level >= 2 else 0


def lay_on_hands_pool(level: int) -> int:
    return 5 * max(1, level)


def channel_divinity_uses(level: int) -> int:
    return 2 if level >= 5 else 0


def sneak_attack_dice(level: int) -> str:
    if level >= 13:
        return "7d6"
    if level >= 9:
        return "5d6"
    if level >= 5:
        return "3d6"
    return "1d6"


def sneak_attack_count(level: int) -> int:
    if level >= 13:
        return 7
    if level >= 9:
        return 5
    if level >= 5:
        return 3
    return 1
