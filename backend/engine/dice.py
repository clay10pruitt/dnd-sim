"""
Seeded dice roller.

All rolls in a CombatRun go through one SeededRoller instance so that
providing the same seed reproduces the exact same sequence of outcomes.
"""
from __future__ import annotations

import random
from typing import Optional


class SeededRoller:
    def __init__(self, seed: Optional[int] = None):
        self._seed = seed
        self._rng = random.Random(seed)

    @property
    def seed(self) -> Optional[int]:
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
        """
        Parse and roll a dice expression like "2d6+3" or "1d8-1" or "5".
        Returns the numeric result.
        """
        dice_str = dice_str.strip().lower()
        if "d" not in dice_str:
            return int(dice_str)

        modifier = 0
        if "+" in dice_str:
            parts = dice_str.split("+", 1)
            modifier = int(parts[1])
            dice_str = parts[0]
        elif "-" in dice_str:
            idx = dice_str.index("-")
            modifier = -int(dice_str[idx + 1:])
            dice_str = dice_str[:idx]

        count_str, sides_str = dice_str.split("d")
        count = int(count_str) if count_str else 1
        sides = int(sides_str)
        return self.roll_sum(count, sides, modifier)
