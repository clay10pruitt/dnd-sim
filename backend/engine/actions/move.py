from __future__ import annotations

from dataclasses import dataclass

from engine import conditions
from engine.actions.base import Action, ActionContext
from engine.combat_helpers import _cell_label


@dataclass
class MoveAction(Action):
    """Move the actor to *destination*, spending *cost* movement cells."""

    destination: tuple[int, int]
    cost: float = 1.0

    def execute(self, ctx: ActionContext) -> None:
        dest = tuple(self.destination)
        cost = self.cost
        actor = ctx.actor
        state = ctx.state
        runner = ctx.runner
        run = ctx.run
        round_num = ctx.round_num
        turn_pos = ctx.turn_pos

        if cost > actor.movement_remaining:
            return

        if not conditions.movement_allowed(actor, dest, state):
            return

        if conditions.effective_speed(actor) <= 0 and dest != actor.position:
            return

        old_pos = actor.position
        occupied = {c.position for c in state.all_living() if c.id != actor.id}
        path = state.grid.find_path(old_pos, dest, occupied=occupied)
        if not path:
            walk_path = [old_pos, dest]
            log_path = walk_path
        else:
            # Walk the full A* path for OA checks. smooth_path can skip cells
            # within enemy reach, causing missed opportunity attacks.
            walk_path = path
            log_path = state.grid.smooth_path(path)

        prev = old_pos
        for step in walk_path[1:]:
            runner._check_opportunity_attacks(run, state, actor, prev, step, round_num, turn_pos)
            prev = step
            if actor.is_dead:
                actor.movement_remaining -= cost
                return

        actor.position = dest
        actor.movement_remaining -= cost
        ctx.log(
            "move",
            f"{actor.name} moves from {_cell_label(old_pos)} to {_cell_label(dest)} ({int(cost * 5)}ft).",
            {
                "from": list(old_pos),
                "to": list(dest),
                "cost_cells": cost,
                "path": [list(p) for p in log_path],
                "walk_path": [list(p) for p in walk_path],
            },
        )
        runner._check_zone_enter_on_move(run, state, actor, old_pos, dest, round_num, turn_pos)

    @classmethod
    def from_dict(cls, d: dict) -> MoveAction:
        return cls(
            destination=tuple(d["destination"]),
            cost=d.get("cost", 1.0),
        )
