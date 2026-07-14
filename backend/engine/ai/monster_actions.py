"""Monster action discovery and viability for AI (save actions, multiattack)."""
from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any

from engine.combat_helpers import _attack_viable, _resolve_attack_mode

if TYPE_CHECKING:
    from engine.actions.base import Action
    from engine.combat import CombatState, CreatureState


def is_save_action(action: dict[str, Any]) -> bool:
    """True when the action dict is a pure save action (save_dc is the classifier)."""
    return action.get("save_dc") is not None


def parse_action_range_cells(action: dict[str, Any]) -> int:
    """Convert an action range string to grid cells (5 ft per cell)."""
    rng = str(action.get("range", "5ft"))
    if rng.startswith("5"):
        return 1
    match = re.match(r"(\d+)", rng)
    if not match:
        return 1
    return int(match.group(1)) // 5


def save_action_viable(
    action_info: dict[str, Any],
    actor: CreatureState,
    from_pos: tuple[int, int],
    target_pos: tuple[int, int],
    state: CombatState,
) -> bool:
    """True when a save action could legally resolve from from_pos."""
    if not is_save_action(action_info):
        return False
    grid = state.grid
    range_cells = parse_action_range_cells(action_info)
    if range_cells <= 1:
        return grid.adjacent(from_pos, target_pos)
    if grid.distance(from_pos, target_pos) > range_cells:
        return False
    return grid.has_line_of_sight(from_pos, target_pos)


def _target_blocks_save(action_info: dict[str, Any], target: CreatureState) -> bool:
    conds = action_info.get("conditions") or []
    if any(c in target.conditions for c in conds):
        return True
    immunities = getattr(target.raw, "condition_immunities", None) or []
    return any(c in immunities for c in conds)


def choose_save_action(
    actor: CreatureState,
    target: CreatureState,
    state: CombatState,
    from_pos: tuple[int, int] | None = None,
) -> dict[str, Any] | None:
    """Return the first viable save action for this target, or None."""
    if actor.creature_type != "monster" or not actor.raw.actions:
        return None
    pos = from_pos if from_pos is not None else actor.position
    for action in actor.raw.actions:
        if not is_save_action(action):
            continue
        if _target_blocks_save(action, target):
            continue
        if save_action_viable(action, actor, pos, target.position, state):
            return action
    return None


def save_action_score(action: dict[str, Any]) -> float:
    """Tactical planner score for a save action."""
    if action.get("conditions"):
        return 2.3
    if action.get("damage_dice"):
        return 3.0
    return 2.5


def multiattack_save_action(actor: CreatureState) -> dict[str, Any] | None:
    """Save action referenced by name in a Multiattack trait description."""
    if actor.creature_type != "monster":
        return None
    traits = actor.raw.traits or []
    multi = next(
        (t for t in traits if "multiattack" in (t.get("name") or "").lower()),
        None,
    )
    if not multi:
        return None
    desc = (multi.get("description") or "").lower()
    for action in actor.raw.actions or []:
        if not is_save_action(action):
            continue
        name = (action.get("name") or "").lower()
        if name and name in desc:
            return action
    return None


def build_multiattack_with_save(
    actor: CreatureState,
    target: CreatureState,
    state: CombatState,
    from_pos: tuple[int, int],
) -> list[Action]:
    """One weapon attack plus a save action when Multiattack trait names the save."""
    from engine.actions.attack import AttackAction
    from engine.actions.monster_save import MonsterSaveAction
    from engine.ai.simple import _choose_attack

    save_action = multiattack_save_action(actor)
    if save_action is None:
        return []

    grid = state.grid
    is_adjacent = grid.adjacent(from_pos, target.position)
    attack = _choose_attack(actor, adjacent=is_adjacent)
    actions: list[Action] = []
    if attack and _attack_viable(attack, from_pos, target.position, grid):
        mode = _resolve_attack_mode(attack, from_pos, target.position, grid)
        if mode != "melee" or is_adjacent:
            actions.append(AttackAction(target_id=target.id, attack_info=attack))
    if (
        not _target_blocks_save(save_action, target)
        and save_action_viable(save_action, actor, from_pos, target.position, state)
    ):
        actions.append(
            MonsterSaveAction(
                target_id=target.id,
                action_info=save_action,
                consume_action=len(actions) == 0,
            )
        )
    return actions


def build_monster_turn_actions(
    actor: CreatureState,
    target: CreatureState,
    state: CombatState,
    from_pos: tuple[int, int],
) -> list[Action] | None:
    """
    Build monster actions when save/multiattack rules apply.

    Returns None to fall through to the default attack loop.
    """
    if actor.creature_type != "monster":
        return None

    if multiattack_save_action(actor) is not None:
        actions = build_multiattack_with_save(actor, target, state, from_pos)
        return actions or None

    save = choose_save_action(actor, target, state, from_pos)
    if save is None:
        return None

    from engine.actions.monster_save import MonsterSaveAction
    from engine.ai.simple import _choose_attack
    from engine.combat_helpers import _attack_viable

    grid = state.grid
    if grid.adjacent(from_pos, target.position):
        attack = _choose_attack(actor, adjacent=True)
        if attack and _attack_viable(attack, from_pos, target.position, grid):
            return None

    return [MonsterSaveAction(target_id=target.id, action_info=save)]
