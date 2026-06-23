"""
Action protocol: Action ABC and ActionContext.

Every combat action the engine can resolve is a subclass of Action.
ActionContext is the single argument passed to execute(), carrying all
the runtime state and services an action needs.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engine.combat import CombatRun, CombatRunner, CombatState, CreatureState


@dataclass
class ActionContext:
    """
    Carries everything an action needs to execute: the run record, full
    combat state, the acting creature, round/turn metadata, and a reference
    to the runner for shared services (dice roller, logging, damage helpers).
    """

    run: "CombatRun"
    state: "CombatState"
    actor: "CreatureState"
    round_num: int
    turn_pos: int
    runner: "CombatRunner"

    def log(
        self,
        event_type: str,
        description: str,
        details: dict,
        *,
        actor_id: int | None = None,
        actor_name: str | None = None,
    ) -> None:
        """Convenience wrapper around runner._log_event, defaulting to the acting creature."""
        self.runner._log_event(
            self.run,
            self.round_num,
            self.turn_pos,
            actor_id if actor_id is not None else self.actor.id,
            actor_name if actor_name is not None else self.actor.name,
            event_type,
            description,
            details,
        )


class Action(ABC):
    """
    Abstract base for all combat actions.

    Subclasses carry their own data (target id, weapon, etc.) as dataclass
    fields and implement execute() with the full resolution logic.  This
    replaces the _apply_* methods on CombatRunner and the string-keyed action
    dicts returned by the AI layer.
    """

    @abstractmethod
    def execute(self, ctx: ActionContext) -> None:
        """Resolve this action against the current combat state."""
        ...

    @classmethod
    def from_dict(cls, d: dict) -> "Action":
        """
        Backward-compat factory.  Each concrete subclass overrides this to
        reconstruct itself from the old dict representation used by tests and
        the legacy AI layer.  Raises NotImplementedError by default so missing
        implementations surface immediately.
        """
        raise NotImplementedError(f"{cls.__name__} does not implement from_dict")
