"""
Seeded dice roller.

All rolls in a CombatRun go through one SeededRoller instance so that
providing the same seed reproduces the exact same sequence of outcomes.
"""
from __future__ import annotations

import random


def parse_dice_components(dice_str: str) -> tuple[int, int, int]:
    """Parse '8d6', '3d4+3', '1d8-1', or '5' into (count, sides, modifier)."""
    dice_str = dice_str.strip().lower()
    if not dice_str:
        return 1, 4, 0
    if "d" not in dice_str:
        return 1, 1, int(dice_str)

    modifier = 0
    if "+" in dice_str:
        base, mod = dice_str.split("+", 1)
        modifier = int(mod)
        dice_str = base
    elif "-" in dice_str:
        idx = dice_str.index("-")
        modifier = -int(dice_str[idx + 1 :])
        dice_str = dice_str[:idx]

    count_str, sides_str = dice_str.split("d", 1)
    count = int(count_str) if count_str else 1
    sides = int(sides_str)
    return count, sides, modifier


def format_damage_breakdown(
    dice_str: str,
    rolls: list[int],
    extra_modifier: int = 0,
    *,
    crit: bool = False,
    total: int | None = None,
) -> str:
    """Format damage as NdS+mod=total (crit doubles dice count in the expression)."""
    count, sides, dice_mod = parse_dice_components(dice_str)
    if crit and sides > 1:
        count *= 2
    modifier = dice_mod + extra_modifier
    if sides <= 1:
        computed = modifier if not rolls else sum(rolls) + modifier
    else:
        computed = sum(rolls) + modifier
    if total is None:
        total = computed

    if sides <= 1:
        expr = str(abs(modifier)) if modifier else "0"
        if modifier > 0:
            return f"{expr}={total}"
        return f"{expr}={total}"

    dice_part = f"{count}d{sides}"
    if modifier > 0:
        return f"{dice_part}+{modifier}={total}"
    if modifier < 0:
        return f"{dice_part}{modifier}={total}"
    return f"{dice_part}={total}"


class SeededRoller:
    def __init__(self, seed: int | None = None):
        self._seed = seed
        self._rng = random.Random(seed)

    @property
    def seed(self) -> int | None:
        return self._seed

    def roll(self, sides: int) -> int:
        """Roll a single die with `sides` faces (e.g. sides=20 → d20)."""
        return self._rng.randint(1, sides)

    def roll_dice(self, count: int, sides: int) -> list[int]:
        """Roll `count` dice each with `sides` faces; return individual results."""
        return [self.roll(sides) for _ in range(count)]

    def roll_sum(self, count: int, sides: int, modifier: int = 0) -> int:
        """Roll NdS+modifier and return the total."""
        return sum(self.roll_dice(count, sides)) + modifier

    def roll_advantage(self, sides: int = 20) -> tuple[int, int, int]:
        """Roll with advantage: two dice, take the higher. Returns (die1, die2, result)."""
        a, b = self.roll(sides), self.roll(sides)
        return a, b, max(a, b)

    def roll_disadvantage(self, sides: int = 20) -> tuple[int, int, int]:
        """Roll with disadvantage: two dice, take the lower. Returns (die1, die2, result)."""
        a, b = self.roll(sides), self.roll(sides)
        return a, b, min(a, b)

    def ability_modifier(self, score: int) -> int:
        return (score - 10) // 2

    def parse_and_roll(self, dice_str: str) -> int:
        """Parse and roll a dice expression like "2d6+3" or "1d8-1" or "5"."""
        total, _rolls = self.parse_and_roll_detailed(dice_str)
        return total

    def parse_and_roll_detailed(self, dice_str: str) -> tuple[int, list[int]]:
        """Roll a dice expression and return (total, individual_die_results)."""
        count, sides, modifier = parse_dice_components(dice_str)
        if sides <= 1:
            return modifier, []
        rolls = self.roll_dice(count, sides)
        return sum(rolls) + modifier, rolls
