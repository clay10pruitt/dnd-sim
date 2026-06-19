"""
Simple AI: move toward the nearest enemy and attack with a basic attack.
Prioritizes the lowest-HP enemy when multiple are equally close.
Uses a bonus action if one is available and applicable.

When random_targets=True (difficulty 1) the target is chosen at random —
simulating mindless or panicked creatures with no tactical awareness.
"""
from __future__ import annotations

import random
from typing import TYPE_CHECKING, Any

from engine.ai.base import BaseAI

if TYPE_CHECKING:
    from engine.combat import CombatState, CreatureState


class SimpleAI(BaseAI):
    def __init__(self, random_targets: bool = False) -> None:
        self.random_targets = random_targets

    def _pick_target(
        self,
        actor: "CreatureState",
        state: "CombatState",
    ) -> "CreatureState":
        enemies = state.living_enemies_of(actor)
        if self.random_targets:
            return random.choice(enemies)
        return super()._pick_target(actor, state)

    def decide_turn(
        self,
        actor: "CreatureState",
        state: "CombatState",
    ) -> list[dict[str, Any]]:
        actions: list[dict[str, Any]] = []

        if not state.living_enemies_of(actor):
            return [{"type": "skip"}]

        target = self._refresh_target(actor, state)
        if target is None:
            return [{"type": "skip"}]

        grid = state.grid

        # Move toward target if not already adjacent
        if not grid.adjacent(actor.position, target.position):
            move = self._choose_move(actor, target, state)
            if move:
                actions.append(move)

        # Attack the target — prefer ranged if we couldn't reach melee range.
        is_adjacent = grid.adjacent(actor.position, target.position)
        has_los = grid.has_line_of_sight(actor.position, target.position)
        if is_adjacent or has_los:
            attack = _choose_attack(actor, adjacent=is_adjacent)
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


def _choose_attack(actor: "CreatureState", adjacent: bool = True) -> dict[str, Any] | None:
    """Return the best available attack for this creature.

    When adjacent=False (target is out of melee reach), ranged weapons are
    preferred over melee weapons so the actor can still contribute damage
    while closing the gap next turn.
    """
    # Monster: pick the first action that deals damage, respecting range if possible
    if actor.creature_type == "monster" and actor.raw.actions:
        valid = [a for a in actor.raw.actions
                 if a.get("attack_bonus") is not None or a.get("damage_dice")]
        if not valid:
            return actor.raw.actions[0] if actor.raw.actions else None
        if not adjacent:
            ranged = [a for a in valid if a.get("range", "5ft") != "5ft"]
            if ranged:
                return ranged[0]
        else:
            melee = [a for a in valid if a.get("range", "5ft") == "5ft"]
            if melee:
                return melee[0]
        return valid[0]

    # PC: prefer ranged when not adjacent, melee when adjacent
    if actor.creature_type == "pc" and actor.raw.equipment:
        weapons = [
            item for item in actor.raw.equipment
            if item.get("type") == "weapon" and item.get("equipped")
        ]
        if weapons:
            if not adjacent:
                ranged = [w for w in weapons if w.get("ranged")]
                if ranged:
                    return {"source": "weapon", "weapon": ranged[0]}
            else:
                melee = [w for w in weapons if not w.get("ranged")]
                if melee:
                    return {"source": "weapon", "weapon": melee[0]}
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
