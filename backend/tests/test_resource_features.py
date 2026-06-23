"""Integration tests for resource-pool class features."""
from __future__ import annotations

from unittest.mock import MagicMock

from engine.actions.bonus import SecondWindAction
from engine.class_scaling import second_wind_heal_flat, second_wind_uses
from engine.combat import CombatState
from engine.grid import GridMap
from tests.conftest import make_action_ctx, make_creature_raw, make_creature_state


def _runner(seed: int = 42):
    run = MagicMock()
    run.id = 1
    run.seed = seed
    runner = MagicMock()
    runner.run = run
    runner.roller.roll = MagicMock(return_value=5)
    runner.db = MagicMock()
    return runner


class TestSecondWind:
    def test_heal_scales_with_level(self):
        grid = GridMap(width=10, height=10, blocked=set(), difficult=set())
        for level in (5, 13):
            raw = make_creature_raw(
                level=level,
                class_features=[{
                    "name": "Second Wind",
                    "uses_per_rest": second_wind_uses(level),
                    "current_uses": 0,
                }],
            )
            actor = make_creature_state(1, raw=raw, max_hp=100, current_hp=20)
            actor.class_feature_uses = {"Second Wind": 0}
            state = CombatState(grid=grid, creatures=[actor])
            runner = _runner()
            SecondWindAction().execute(make_action_ctx(runner, state, actor))
            assert actor.current_hp == 20 + 5 + second_wind_heal_flat(level)

    def test_use_count_respected(self):
        grid = GridMap(width=10, height=10, blocked=set(), difficult=set())
        raw = make_creature_raw(
            level=4,
            class_features=[{"name": "Second Wind", "uses_per_rest": 2, "current_uses": 0}],
        )
        actor = make_creature_state(1, raw=raw, max_hp=100, current_hp=10)
        actor.class_feature_uses = {"Second Wind": 0}
        state = CombatState(grid=grid, creatures=[actor])
        runner = _runner()
        ctx = make_action_ctx(runner, state, actor)
        SecondWindAction().execute(ctx)
        assert actor.class_feature_uses["Second Wind"] == 1
        actor.bonus_action_used = False
        SecondWindAction().execute(ctx)
        assert actor.class_feature_uses["Second Wind"] == 2
        actor.bonus_action_used = False
        before = actor.current_hp
        SecondWindAction().execute(ctx)
        assert actor.class_feature_uses["Second Wind"] == 2
        assert actor.current_hp == before
