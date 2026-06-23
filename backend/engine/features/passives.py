"""Passive class features — scaling owned by each passive class."""
from __future__ import annotations

from typing import TYPE_CHECKING

from engine.features.scaling import pc_level

if TYPE_CHECKING:
    from engine.combat import CreatureState


class FighterExtraAttack:
    @staticmethod
    def extra_attacks(level: int) -> int:
        if level >= 20:
            return 3
        if level >= 11:
            return 2
        if level >= 5:
            return 1
        return 0


class BarbarianExtraAttack:
    @staticmethod
    def extra_attacks(level: int) -> int:
        return 1 if level >= 5 else 0


class SneakAttack:
    @staticmethod
    def dice_count(level: int) -> int:
        """PHB 2024: 1d6 at level 1, +1d6 every two rogue levels (10d6 at 20)."""
        return max(1, (level + 1) // 2)

    @staticmethod
    def dice_string(level: int) -> str:
        n = SneakAttack.dice_count(level)
        return f"{n}d6"


class ChannelDivinity:
    @staticmethod
    def max_uses(level: int) -> int:
        return 2 if level >= 5 else 0


class KiPool:
    @staticmethod
    def pool_max(level: int) -> int:
        return level if level >= 2 else 0

    @staticmethod
    def init_pools(actor: CreatureState) -> None:
        actor.point_pools["Ki"] = KiPool.pool_max(pc_level(actor))
