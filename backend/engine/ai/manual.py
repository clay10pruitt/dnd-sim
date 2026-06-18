"""
Manual AI: the engine pauses and waits for the user to supply an action
via the API (PATCH /runs/{id} with pending_action).
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from engine.ai.base import BaseAI

if TYPE_CHECKING:
    from engine.combat import CombatState, CreatureState


class ManualAI(BaseAI):
    def decide_turn(
        self,
        actor: "CreatureState",
        state: "CombatState",
    ) -> list[dict[str, Any]]:
        # If the run already has a pending_action loaded into state, consume it
        if state.pending_action and state.pending_action.get("actor_id") == actor.id:
            action = state.pending_action
            state.pending_action = None
            return [action]

        # Signal the engine to pause and wait
        return [{"type": "waiting_for_input", "actor_id": actor.id}]
