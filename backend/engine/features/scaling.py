"""Thin helpers for PC level and ability modifiers — no breakpoint tables."""
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engine.combat import CreatureState


def pc_level(actor: CreatureState) -> int:
    return max(1, getattr(actor.raw, "level", None) or 1)


def pc_level_from_raw(raw) -> int:
    return max(1, getattr(raw, "level", None) or 1)
