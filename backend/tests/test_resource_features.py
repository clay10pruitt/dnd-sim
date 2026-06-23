"""Integration tests for resource-pool class features."""
from __future__ import annotations

from unittest.mock import MagicMock

from engine.actions.bonus import SecondWindAction
from engine.actions.feature import IndomitableAction, RageAction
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
                    "uses_per_rest": SecondWindAction.max_uses(level),
                    "current_uses": 0,
                }],
            )
            actor = make_creature_state(1, raw=raw, max_hp=100, current_hp=20)
            actor.class_feature_uses = {"Second Wind": 0}
            state = CombatState(grid=grid, creatures=[actor])
            runner = _runner()
            SecondWindAction().execute(make_action_ctx(runner, state, actor))
            assert actor.current_hp == 20 + 5 + SecondWindAction.heal_flat(level)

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


class TestFeaturePoolEnforcement:
    def test_rage_rejects_when_pool_exhausted(self):
        grid = GridMap(width=10, height=10, blocked=set(), difficult=set())
        raw = make_creature_raw(
            level=5,
            class_features=[{"name": "Rage", "grants": "rage", "uses_per_rest": 2}],
        )
        actor = make_creature_state(1, raw=raw)
        actor.class_feature_uses = {"Rage": 2}
        state = CombatState(grid=grid, creatures=[actor])
        runner = _runner()
        from engine.actions.feature import RageAction

        RageAction(feature={"name": "Rage"}).execute(make_action_ctx(runner, state, actor))
        assert actor.class_feature_uses["Rage"] == 2
        assert not actor.active_transformations

    def test_indomitable_rejects_when_pool_exhausted(self):
        grid = GridMap(width=10, height=10, blocked=set(), difficult=set())
        raw = make_creature_raw(
            level=9,
            class_features=[{"name": "Indomitable", "grants": "indomitable"}],
        )
        actor = make_creature_state(1, raw=raw)
        actor.class_feature_uses = {"Indomitable": 1}
        state = CombatState(grid=grid, creatures=[actor])
        runner = _runner()

        IndomitableAction(feature={"name": "Indomitable"}).execute(
            make_action_ctx(runner, state, actor),
        )
        assert "indomitable_ready" not in actor.conditions

    def test_indomitable_uses_level_scaling(self):
        assert RageAction.max_uses(9) == 3
        assert IndomitableAction.max_uses(9) == 1
