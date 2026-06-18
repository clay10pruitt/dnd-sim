"""
Simple AI: move toward the nearest enemy and attack with a basic attack.
Prioritizes the lowest-HP enemy when multiple are equally close.
Uses a bonus action if one is available and applicable.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from engine.ai.base import BaseAI

if TYPE_CHECKING:
    from engine.combat import CombatState, CreatureState


class SimpleAI(BaseAI):
    def decide_turn(
        self,
        actor: "CreatureState",
        state: "CombatState",
    ) -> list[dict[str, Any]]:
        actions: list[dict[str, Any]] = []
        enemies = state.living_enemies_of(actor)

        if not enemies:
            return [{"type": "skip"}]

        # Pick target: closest, break ties by lowest HP
        grid = state.grid
        target = min(
            enemies,
            key=lambda e: (grid.distance(actor.position, e.position), e.current_hp),
        )

        # Move toward target if not already adjacent
        if not grid.adjacent(actor.position, target.position):
            occupied = {c.position for c in state.all_living() if c.id != actor.id}
            reachable = grid.reachable_cells(
                actor.position,
                actor.movement_remaining,
                occupied=occupied,
            )
            # Find the cell adjacent to the target that we can reach and is closest
            best_dest = None
            best_cost = float("inf")
            for nx, ny, _ in grid.neighbors(*target.position):
                cell = (nx, ny)
                if cell in reachable and reachable[cell] < best_cost:
                    best_dest = cell
                    best_cost = reachable[cell]

            if best_dest:
                actions.append({
                    "type": "move",
                    "destination": best_dest,
                    "cost": best_cost,
                })

        # Attack the target
        attack = _choose_attack(actor)
        if attack:
            actions.append({
                "type": "attack",
                "target_id": target.id,
                "attack": attack,
            })

        # Use a bonus action if available
        ba = _choose_bonus_action(actor)
        if ba:
            actions.append({
                "type": "bonus_action",
                "action": ba,
                "target_id": target.id,
            })

        return actions


def _choose_attack(actor: "CreatureState") -> dict[str, Any] | None:
    """Return the best available attack for this creature."""
    # Monster: pick first action that has an attack_bonus
    if actor.creature_type == "monster" and actor.raw.actions:
        for action in actor.raw.actions:
            if action.get("attack_bonus") is not None or action.get("damage_dice"):
                return action
        return actor.raw.actions[0] if actor.raw.actions else None

    # PC: pick the equipped weapon with the highest attack bonus
    if actor.creature_type == "pc" and actor.raw.equipment:
        weapons = [
            item for item in actor.raw.equipment
            if item.get("type") == "weapon" and item.get("equipped")
        ]
        if weapons:
            return {"source": "weapon", "weapon": weapons[0]}

    # Unarmed strike fallback
    return {"source": "unarmed"}


def _choose_bonus_action(actor: "CreatureState") -> dict[str, Any] | None:
    """Return a usable bonus action, if any."""
    bonus_actions = actor.raw.bonus_actions or []
    for ba in bonus_actions:
        if _action_available(ba, actor):
            return ba
    return None


def _action_available(action: dict[str, Any], actor: "CreatureState") -> bool:
    uses_per_rest = action.get("uses_per_rest")
    current_uses = action.get("current_uses", 0)
    if uses_per_rest is None:
        return True
    return current_uses < uses_per_rest
