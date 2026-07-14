"""Tests for Phase 1.2 monster save actions."""
from __future__ import annotations

from unittest.mock import MagicMock

from engine.actions.monster_save import MonsterSaveAction, resolve_monster_save
from engine.ai.monster_actions import (
    build_multiattack_with_save,
    choose_save_action,
    is_save_action,
    multiattack_save_action,
)
from engine.ai.simple import SimpleAI, _choose_attack
from engine.combat import CombatRunner, CombatState
from engine.grid import GridMap
from tests.conftest import make_action_ctx, make_creature_raw, make_creature_state


def _make_runner(seed: int = 42) -> CombatRunner:
    run = MagicMock()
    run.id = 1
    run.seed = seed
    run.difficulty = 2
    runner = CombatRunner(db=MagicMock(), run=run)
    runner.db.add = MagicMock()
    return runner


def _events(runner: CombatRunner) -> list[str]:
    return [call.args[0].event_type for call in runner.db.add.call_args_list]


def _event_details(runner: CombatRunner) -> list[dict]:
    return [call.args[0].details for call in runner.db.add.call_args_list]


CHARM_ACTION = {
    "name": "Captain's Charm",
    "save_dc": 14,
    "save_ability": "wisdom",
    "range": "30ft",
    "conditions": ["charmed"],
    "expires": "source_turn_start",
}

GLARE_ACTION = {
    "name": "Dreadful Glare",
    "save_dc": 17,
    "save_ability": "wisdom",
    "damage_dice": "6d6+4",
    "damage_type": "psychic",
    "range": "60ft",
    "conditions": ["paralyzed"],
    "expires": "source_turn_start",
}


class TestMonsterSaveResolution:
    def test_charm_applies_on_failed_save(self):
        runner = _make_runner(seed=1)
        grid = GridMap(20, 20, set(), set())
        captain_raw = make_creature_raw(
            creature_type="monster",
            actions=[CHARM_ACTION],
            traits=[],
        )
        captain = make_creature_state(
            1, name="Captain", team="monsters", position=(0, 0),
            creature_type="monster", raw=captain_raw,
        )
        target_raw = make_creature_raw(wisdom=1)
        target = make_creature_state(
            2, name="Fighter", team="heroes", position=(3, 0),
            raw=target_raw,
        )
        state = CombatState(grid=grid, creatures=[captain, target])
        ctx = make_action_ctx(runner, state, captain)

        ok = resolve_monster_save(ctx, CHARM_ACTION, target)
        assert ok
        assert "charmed" in target.conditions
        assert _events(runner) == ["use_feature", "saving_throw"]
        details = _event_details(runner)[1]
        assert details["saved"] is False
        assert details["dc"] == 14
        assert details.get("subject_conditions_added") == ["charmed"]

    def test_charm_no_effect_on_success(self):
        runner = _make_runner(seed=99)
        grid = GridMap(20, 20, set(), set())
        captain_raw = make_creature_raw(creature_type="monster", actions=[CHARM_ACTION])
        captain = make_creature_state(
            1, name="Captain", team="monsters", position=(0, 0),
            creature_type="monster", raw=captain_raw,
        )
        target_raw = make_creature_raw(
            wisdom=20,
            saving_throw_proficiencies=["wisdom"],
            proficiency_bonus=6,
        )
        target = make_creature_state(
            2, name="Fighter", team="heroes", position=(3, 0),
            raw=target_raw, max_hp=80,
        )
        state = CombatState(grid=grid, creatures=[captain, target])
        ctx = make_action_ctx(runner, state, captain)

        resolve_monster_save(ctx, CHARM_ACTION, target)
        assert "charmed" not in target.conditions
        details = _event_details(runner)[1]
        assert details["saved"] is True
        assert details.get("damage", 0) == 0

    def test_glare_damage_and_paralyzed_on_fail(self):
        runner = _make_runner(seed=2)
        grid = GridMap(20, 20, set(), set())
        mummy_raw = make_creature_raw(creature_type="monster", actions=[GLARE_ACTION])
        mummy = make_creature_state(
            1, name="Mummy", team="monsters", position=(0, 0),
            creature_type="monster", raw=mummy_raw, max_hp=200,
        )
        target_raw = make_creature_raw(wisdom=1)
        target = make_creature_state(
            2, name="Hero", team="heroes", position=(6, 0), max_hp=100,
            raw=target_raw,
        )
        state = CombatState(grid=grid, creatures=[mummy, target])
        ctx = make_action_ctx(runner, state, mummy)
        hp_before = target.current_hp

        resolve_monster_save(ctx, GLARE_ACTION, target)
        assert target.current_hp < hp_before
        assert "paralyzed" in target.conditions
        details = _event_details(runner)[1]
        assert details["damage_type"] == "psychic"
        assert details["saved"] is False

    def test_glare_no_damage_on_success(self):
        runner = _make_runner(seed=100)
        grid = GridMap(20, 20, set(), set())
        mummy_raw = make_creature_raw(creature_type="monster", actions=[GLARE_ACTION])
        mummy = make_creature_state(
            1, name="Mummy", team="monsters", position=(0, 0),
            creature_type="monster", raw=mummy_raw,
        )
        target = make_creature_state(
            2, name="Hero", team="heroes", position=(6, 0), max_hp=100,
            raw=make_creature_raw(wisdom=10),
        )
        state = CombatState(grid=grid, creatures=[mummy, target])
        ctx = make_action_ctx(runner, state, mummy)

        runner._roll_save = lambda _target, _ability: 99  # type: ignore[method-assign]
        resolve_monster_save(ctx, GLARE_ACTION, target)
        assert target.current_hp == 100
        assert "paralyzed" not in target.conditions
        assert _event_details(runner)[1]["saved"] is True

    def test_monster_save_action_sets_action_used(self):
        runner = _make_runner()
        grid = GridMap(20, 20, set(), set())
        actor_raw = make_creature_raw(creature_type="monster", actions=[CHARM_ACTION])
        actor = make_creature_state(
            1, team="monsters", position=(0, 0), creature_type="monster", raw=actor_raw,
        )
        target = make_creature_state(
            2, team="heroes", position=(3, 0),
            raw=make_creature_raw(wisdom=1),
        )
        state = CombatState(grid=grid, creatures=[actor, target])
        MonsterSaveAction(target_id=2, action_info=CHARM_ACTION).execute(
            make_action_ctx(runner, state, actor),
        )
        assert actor.action_used


class TestAttackPickerExcludesSaves:
    def test_choose_attack_excludes_pure_save(self):
        raw = make_creature_raw(
            creature_type="monster",
            actions=[
                CHARM_ACTION,
                {"name": "Dagger", "attack_bonus": 5, "damage_dice": "1d4+3", "range": "5ft"},
            ],
        )
        actor = make_creature_state(1, creature_type="monster", raw=raw)
        attack = _choose_attack(actor, adjacent=True)
        assert attack is not None
        assert attack["name"] == "Dagger"
        assert not is_save_action(attack)

    def test_choose_attack_excludes_glare(self):
        raw = make_creature_raw(
            creature_type="monster",
            actions=[
                GLARE_ACTION,
                {"name": "Rotting Fist", "attack_bonus": 9, "damage_dice": "2d10+4", "range": "5ft"},
            ],
        )
        actor = make_creature_state(1, creature_type="monster", raw=raw)
        attack = _choose_attack(actor, adjacent=False)
        assert attack["name"] == "Rotting Fist"


class TestMonsterSaveAI:
    def test_simple_ai_selects_charm_in_range(self):
        grid = GridMap(20, 20, set(), set())
        pirate_raw = make_creature_raw(
            creature_type="monster",
            actions=[
                CHARM_ACTION,
                {"name": "Dagger", "attack_bonus": 5, "damage_dice": "1d4+3", "range": "5ft"},
            ],
            traits=[{"name": "Multiattack", "description": "Two dagger attacks."}],
        )
        pirate = make_creature_state(
            1, name="Pirate", team="monsters", position=(0, 0),
            creature_type="monster", raw=pirate_raw,
        )
        hero = make_creature_state(2, name="Hero", team="heroes", position=(3, 0))
        state = CombatState(grid=grid, creatures=[pirate, hero])
        actions = SimpleAI().decide_turn(pirate, state)
        assert any(isinstance(a, MonsterSaveAction) for a in actions)

    def test_simple_ai_prefers_weapon_in_melee(self):
        grid = GridMap(20, 20, set(), set())
        pirate_raw = make_creature_raw(
            creature_type="monster",
            actions=[
                CHARM_ACTION,
                {"name": "Rapier", "attack_bonus": 7, "damage_dice": "2d8+4", "range": "5ft"},
            ],
        )
        pirate = make_creature_state(
            1, name="Pirate", team="monsters", position=(0, 0),
            creature_type="monster", raw=pirate_raw,
        )
        hero = make_creature_state(2, name="Hero", team="heroes", position=(1, 0))
        state = CombatState(grid=grid, creatures=[pirate, hero])
        from engine.actions.attack import AttackAction

        actions = SimpleAI().decide_turn(pirate, state)
        assert any(isinstance(a, AttackAction) for a in actions)
        assert not any(isinstance(a, MonsterSaveAction) for a in actions)

    def test_planner_prefers_adjacent_attack_over_charm(self):
        grid = GridMap(20, 20, set(), set())
        raw = make_creature_raw(
            creature_type="monster",
            actions=[
                CHARM_ACTION,
                {"name": "Rapier", "attack_bonus": 7, "damage_dice": "2d8+4", "range": "5ft"},
            ],
        )
        captain = make_creature_state(
            1, name="Captain", team="monsters", position=(0, 0),
            creature_type="monster", raw=raw,
        )
        hero = make_creature_state(2, name="Hero", team="heroes", position=(1, 0))
        state = CombatState(grid=grid, creatures=[captain, hero])
        from engine.actions.attack import AttackAction
        from engine.ai.planner import ActionPlanner
        from engine.ai.tactical import TacticalAI

        plan = ActionPlanner(TacticalAI()).pick_best(
            captain, hero, state, survivability=1.0, prefer_ranged=False,
        )
        assert plan is not None
        assert any(isinstance(a, AttackAction) for a in plan.actions)
        assert not any(isinstance(a, MonsterSaveAction) for a in plan.actions)

    def test_choose_save_action_skips_immune_target(self):
        grid = GridMap(20, 20, set(), set())
        mummy_raw = make_creature_raw(creature_type="monster", actions=[GLARE_ACTION])
        mummy = make_creature_state(
            1, team="monsters", position=(0, 0), creature_type="monster", raw=mummy_raw,
        )
        target_raw = make_creature_raw(condition_immunities=["paralyzed"])
        target = make_creature_state(
            2, team="heroes", position=(6, 0), raw=target_raw,
        )
        state = CombatState(grid=grid, creatures=[mummy, target])
        assert choose_save_action(mummy, target, state) is None


class TestMultiattackWithSave:
    def test_multiattack_trait_finds_glare(self):
        raw = make_creature_raw(
            creature_type="monster",
            actions=[
                GLARE_ACTION,
                {"name": "Rotting Fist", "attack_bonus": 9, "damage_dice": "2d10+4", "range": "5ft"},
            ],
            traits=[
                {
                    "name": "Multiattack",
                    "description": (
                        "The mummy makes one Rotting Fist attack and uses Dreadful Glare."
                    ),
                },
            ],
        )
        actor = make_creature_state(1, creature_type="monster", raw=raw)
        save = multiattack_save_action(actor)
        assert save is not None
        assert save["name"] == "Dreadful Glare"

    def test_build_multiattack_includes_attack_and_glare(self):
        grid = GridMap(20, 20, set(), set())
        raw = make_creature_raw(
            creature_type="monster",
            actions=[
                GLARE_ACTION,
                {"name": "Rotting Fist", "attack_bonus": 9, "damage_dice": "2d10+4", "range": "5ft"},
            ],
            traits=[
                {
                    "name": "Multiattack",
                    "description": (
                        "The mummy makes one Rotting Fist attack and uses Dreadful Glare."
                    ),
                },
            ],
        )
        mummy = make_creature_state(
            1, name="Mummy", team="monsters", position=(0, 0),
            creature_type="monster", raw=raw,
        )
        target = make_creature_state(2, name="Hero", team="heroes", position=(1, 0))
        state = CombatState(grid=grid, creatures=[mummy, target])
        actions = build_multiattack_with_save(mummy, target, state, mummy.position)
        from engine.actions.attack import AttackAction

        assert len(actions) == 2
        assert isinstance(actions[0], AttackAction)
        assert isinstance(actions[1], MonsterSaveAction)
        assert actions[1].consume_action is False

    def test_multiattack_save_resolves_after_attack(self):
        grid = GridMap(20, 20, set(), set())
        raw = make_creature_raw(
            creature_type="monster",
            actions=[
                GLARE_ACTION,
                {"name": "Rotting Fist", "attack_bonus": 9, "damage_dice": "2d10+4", "range": "5ft"},
            ],
            traits=[
                {
                    "name": "Multiattack",
                    "description": (
                        "The mummy makes one Rotting Fist attack and uses Dreadful Glare."
                    ),
                },
            ],
        )
        mummy = make_creature_state(
            1, name="Mummy", team="monsters", position=(0, 0),
            creature_type="monster", raw=raw,
        )
        hero = make_creature_state(
            2, name="Hero", team="heroes", position=(1, 0),
            raw=make_creature_raw(wisdom=1),
        )
        state = CombatState(grid=grid, creatures=[mummy, hero])
        runner = _make_runner(seed=1)
        actions = build_multiattack_with_save(mummy, target=hero, state=state, from_pos=mummy.position)
        ctx = make_action_ctx(runner, state, mummy)
        for action in actions:
            action.execute(ctx)
        assert "attack" in _events(runner)
        assert "use_feature" in _events(runner)
        assert "saving_throw" in _events(runner)

    def test_tactical_ai_mummy_turn_includes_glare(self):
        grid = GridMap(20, 20, set(), set())
        raw = make_creature_raw(
            creature_type="monster",
            actions=[
                GLARE_ACTION,
                {"name": "Rotting Fist", "attack_bonus": 9, "damage_dice": "2d10+4", "range": "5ft"},
            ],
            traits=[
                {
                    "name": "Multiattack",
                    "description": (
                        "The mummy makes one Rotting Fist attack and uses Dreadful Glare."
                    ),
                },
            ],
        )
        mummy = make_creature_state(
            1, name="Mummy", team="monsters", position=(0, 0),
            creature_type="monster", raw=raw,
        )
        hero = make_creature_state(2, name="Hero", team="heroes", position=(1, 0))
        state = CombatState(grid=grid, creatures=[mummy, hero])
        from engine.ai.tactical import TacticalAI

        actions = TacticalAI().decide_turn(mummy, state)
        assert any(isinstance(a, MonsterSaveAction) for a in actions)

    def test_tactical_planner_selects_charm_without_grid_attr_error(self):
        """Regression: save_action_viable must receive CombatState, not GridMap."""
        grid = GridMap(20, 20, set(), set())
        raw = make_creature_raw(
            creature_type="monster",
            actions=[
                CHARM_ACTION,
                {"name": "Rapier", "attack_bonus": 7, "damage_dice": "2d8+4", "range": "5ft"},
            ],
            traits=[],
        )
        captain = make_creature_state(
            1, name="Captain", team="monsters", position=(0, 0),
            creature_type="monster", raw=raw,
        )
        hero = make_creature_state(2, name="Hero", team="heroes", position=(4, 0))
        state = CombatState(grid=grid, creatures=[captain, hero])
        from engine.ai.tactical import TacticalAI

        actions = TacticalAI().decide_turn(captain, state)
        assert any(isinstance(a, MonsterSaveAction) for a in actions)
