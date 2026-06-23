"""
Shared, pure helper functions used by both combat.py and the actions package.

Extracted here to break the circular import that would arise if action modules
imported directly from combat.py while combat.py imports from engine.actions.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

from engine.grid import GridMap

if TYPE_CHECKING:
    from engine.combat import CreatureState


def _cell_label(pos: tuple[int, int]) -> str:
    """Convert a (col, row) grid position to chess-style notation, e.g. (2, 4) → 'C5'."""
    x, y = pos
    col = chr(ord("A") + x)
    return f"{col}{y + 1}"


def _resolve_attack_mode(
    attack_info: dict,
    actor_pos: tuple[int, int],
    target_pos: tuple[int, int],
    grid: GridMap,
) -> str:
    """Return 'melee', 'ranged', or 'thrown'."""
    is_adjacent = grid.adjacent(actor_pos, target_pos)
    source = attack_info.get("source", "")

    if source == "unarmed":
        return "melee"

    if source == "weapon":
        weapon = attack_info.get("weapon", {})
        props = weapon.get("properties", [])
        if weapon.get("ranged", False):
            return "ranged"
        if "thrown" in props:
            return "melee" if is_adjacent else "thrown"
        return "melee"

    action_range = attack_info.get("range", "5ft")
    return "melee" if action_range.startswith("5") else "ranged"


def _attack_viable(
    attack_info: dict,
    actor_pos: tuple[int, int],
    target_pos: tuple[int, int],
    grid: GridMap,
) -> bool:
    """True when the attack could legally resolve from actor_pos."""
    mode = _resolve_attack_mode(attack_info, actor_pos, target_pos, grid)
    if mode == "melee":
        return grid.adjacent(actor_pos, target_pos)
    if mode in ("ranged", "thrown"):
        return grid.has_line_of_sight(actor_pos, target_pos)
    return False


def _extra_attack_count(actor: CreatureState) -> int:
    """Return the number of EXTRA attacks per Attack action (0 = 1 total, 1 = 2 total, …).

    PCs:      read ``extra_attacks`` from the highest "Extra Attack" passive class feature.
    Monsters: parse the Multiattack trait description for attack count words.
    """
    if actor.creature_type == "pc":
        best = 0
        for f in (actor.raw.class_features or []):
            if (
                f.get("action_type") == "passive"
                and "extra attack" in f.get("name", "").lower()
            ):
                best = max(best, int(f.get("extra_attacks", 1)))
        return best
    for trait in (actor.raw.traits or []):
        if "multiattack" in trait.get("name", "").lower():
            desc = trait.get("description", "").lower()
            for word, n in [("four", 4), ("three", 3), ("twice", 2), ("two", 2)]:
                if word in desc:
                    return n - 1
    return 0


def _pick_twf_offhand(actor: CreatureState) -> dict | None:
    """Return the off-hand light melee weapon if Two-Weapon Fighting is possible."""
    if actor.creature_type != "pc":
        return None
    weapons = [
        item
        for item in (actor.raw.equipment or [])
        if (
            item.get("type") == "weapon"
            and item.get("equipped")
            and not item.get("ranged")
            and "light" in (item.get("properties") or [])
        )
    ]
    return weapons[1] if len(weapons) >= 2 else None


def _apply_unarmored_defense(cs: CreatureState) -> None:
    """Apply Monk Unarmored Defense passive AC override if applicable."""
    if cs.creature_type != "pc":
        return
    features = cs.raw.class_features or []
    if not any(
        f.get("action_type") == "passive"
        and "unarmored defense" in f.get("name", "").lower()
        and "monk" in f.get("name", "").lower()
        for f in features
    ):
        return
    wearing_armor = any(
        item.get("type") == "armor" and item.get("equipped")
        for item in (cs.raw.equipment or [])
    )
    if not wearing_armor:
        cs.ac = 10 + cs.dex_mod + cs.wis_mod


def apply_damage_modifiers(
    target: CreatureState,
    damage: int,
    damage_type: str,
) -> int:
    """Apply resistance/immunity from template and active transformations."""
    from engine.transformations import get_damage_resistances

    immunities = getattr(target.raw, "damage_immunities", None) or []
    if damage_type in immunities:
        return 0
    resistances = get_damage_resistances(target)
    vulnerabilities = getattr(target.raw, "damage_vulnerabilities", None) or []
    if damage_type in vulnerabilities:
        return damage * 2
    if damage_type in resistances:
        return max(1, damage // 2)
    return damage


def init_creature_resources(cs: CreatureState) -> None:
    """Initialize pool fields from class template and level."""
    from engine.class_scaling import (
        bardic_inspiration_die,
        bardic_inspiration_uses,
        ki_points,
        lay_on_hands_pool,
    )

    raw = cs.raw
    level = getattr(raw, "level", 1) or 1
    pc_class = (getattr(raw, "pc_class", "") or "").lower()

    cs.hp_pools = {}
    cs.point_pools = {}
    cs.inspiration_pool = None
    cs.active_transformations = []
    cs.roll_modifiers = []

    if pc_class == "paladin":
        cs.hp_pools["Lay on Hands"] = lay_on_hands_pool(level)
    if pc_class == "monk":
        cs.point_pools["Ki"] = ki_points(level)
    if pc_class == "bard":
        cha_mod = (getattr(raw, "charisma", 10) - 10) // 2
        cs.inspiration_pool = {
            "remaining": bardic_inspiration_uses(cha_mod),
            "die": bardic_inspiration_die(level),
        }
