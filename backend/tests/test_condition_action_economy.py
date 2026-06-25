"""Integration tests for step-2 condition action economy."""
from __future__ import annotations

from unittest.mock import MagicMock, patch

from engine import conditions
from engine.actions.standard import SkipAction
from engine.combat import CombatRunner, CombatState
from engine.grid import GridMap
from tests.conftest import make_creature_raw, make_creature_state


def _runner() -> CombatRunner:
    run = MagicMock()
    run.id = 1
    run.seed = 42
    run.difficulty = 2
    runner = CombatRunner(db=MagicMock(), run=run)
    runner.db.add = MagicMock()
    return runner


def _grid_state(*creatures) -> CombatState:
    grid = GridMap(width=10, height=10, blocked=set(), difficult=set())
    return CombatState(grid=grid, creatures=list(creatures))


class TestConditionActionEconomy:
    def test_dominated_puppet_temporarily_joins_caster_team(self):
        runner = _runner()
        charmed = make_creature_state(1, team="heroes", position=(0, 0))
        caster = make_creature_state(2, team="monsters", position=(1, 0))
        ally = make_creature_state(3, team="heroes", position=(2, 0))
        conditions.add_condition(
            charmed, "charmed", source_actor_id=2, concentration=True, duration_rounds=-1,
        )
        state = _grid_state(charmed, caster, ally)
        teams_seen: list[str | None] = []

        def _capture_team(actor, _state):
            teams_seen.append(actor.team)
            return [SkipAction()]

        with patch("engine.ai.simple.SimpleAI.decide_turn", side_effect=_capture_team):
            runner._execute_turn(runner.run, state, charmed, 1, 0)

        assert teams_seen == ["monsters"]
        assert charmed.team == "heroes"

    def test_hold_person_paralyzed_cannot_take_turn(self):
        target = make_creature_state(1)
        target.conditions.append("paralyzed")
        assert conditions.can_take_turn(target) is False

    def test_web_restrained_has_zero_effective_speed(self):
        target = make_creature_state(1)
        target.speed = 30
        target.conditions.append("restrained")
        assert conditions.effective_speed(target) == 0
