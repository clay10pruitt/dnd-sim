"""Abstract AI interface. All AI strategies implement decide_turn()."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from engine.combat import CombatState, CreatureState


class BaseAI(ABC):
    @abstractmethod
    def decide_turn(
        self,
        actor: "CreatureState",
        state: "CombatState",
    ) -> list[dict[str, Any]]:
        """
        Given the current actor and full combat state, return an ordered list
        of action dicts to execute this turn.

        Each action dict has at minimum:
            {"type": "<action_type>", ...extra fields...}

        Action types: "move", "attack", "cast_spell", "bonus_action",
                      "use_feature", "dodge", "disengage", "dash", "skip"

        Returning an empty list means the creature passes its turn.
        """
        ...
