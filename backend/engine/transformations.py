"""
Multi-round buff transformations (Rage, Innate Sorcery, Sacred Weapon, etc.).
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from engine.roll_modifiers import (
    RollModifierSource,
    add_roll_modifier,
    remove_roll_modifier,
)

if TYPE_CHECKING:
    from engine.combat import CreatureState


def start_transformation(creature: CreatureState, spec: dict[str, Any]) -> None:
    """Begin a transformation; mirror condition on creature.conditions."""
    creature.active_transformations = [
        t for t in creature.active_transformations
        if t.get("name") != spec.get("name")
    ]
    creature.active_transformations.append(dict(spec))
    cond = spec.get("condition")
    if cond and cond not in creature.conditions:
        creature.conditions.append(cond)
    _register_transformation_modifiers(creature, spec)


def end_transformation(creature: CreatureState, name: str) -> None:
    ended = [t for t in creature.active_transformations if t.get("name") == name]
    creature.active_transformations = [
        t for t in creature.active_transformations if t.get("name") != name
    ]
    for t in ended:
        cond = t.get("condition")
        if cond and cond in creature.conditions:
            creature.conditions.remove(cond)
    remove_roll_modifier(creature, f"transformation:{name}")


def _register_transformation_modifiers(creature: CreatureState, spec: dict[str, Any]) -> None:
    benefits = spec.get("benefits") or {}
    name = spec.get("name", "Transformation")
    if benefits.get("melee_str_advantage"):
        add_roll_modifier(creature, RollModifierSource(
            id=f"transformation:{name}",
            label=name,
            kind="advantage",
            scope="attack_roll",
            attack_mode="melee",
            expires="manual",
        ))


def tick_transformations(creature: CreatureState) -> list[str]:
    """Decrement durations at turn start; return names of ended transformations."""
    ended: list[str] = []
    remaining: list[dict] = []
    for t in creature.active_transformations:
        rounds = t.get("rounds_remaining", -1)
        if rounds == 0:
            ended.append(t.get("name", ""))
            cond = t.get("condition")
            if cond and cond in creature.conditions:
                creature.conditions.remove(cond)
            remove_roll_modifier(creature, f"transformation:{t.get('name', '')}")
            continue
        if rounds > 0:
            t = dict(t)
            t["rounds_remaining"] = rounds - 1
            if t["rounds_remaining"] <= 0:
                ended.append(t.get("name", ""))
                cond = t.get("condition")
                if cond and cond in creature.conditions:
                    creature.conditions.remove(cond)
                remove_roll_modifier(creature, f"transformation:{t.get('name', '')}")
                continue
        remaining.append(t)
    creature.active_transformations = remaining
    return [n for n in ended if n]


def clear_transformations(creature: CreatureState) -> None:
    for t in creature.active_transformations:
        cond = t.get("condition")
        if cond and cond in creature.conditions:
            creature.conditions.remove(cond)
        remove_roll_modifier(creature, f"transformation:{t.get('name', '')}")
    creature.active_transformations = []


def get_rage_damage_bonus(creature: CreatureState) -> int:
    for t in creature.active_transformations:
        if t.get("name") == "Rage":
            benefits = t.get("benefits") or {}
            return int(benefits.get("bonus_damage_flat", 0))
    return 0


def get_damage_resistances(creature: CreatureState) -> list[str]:
    res: list[str] = list(getattr(creature.raw, "damage_resistances", None) or [])
    for t in creature.active_transformations:
        benefits = t.get("benefits") or {}
        for r in benefits.get("damage_resistances") or []:
            if r not in res:
                res.append(r)
    return res
