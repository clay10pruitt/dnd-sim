"""Tests for source_turn_start effect expiry and monster save log honesty."""
from __future__ import annotations

from unittest.mock import MagicMock

from engine import conditions
from engine.actions.attack import AttackAction
from engine.actions.monster_save import resolve_monster_save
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


def _descriptions(runner: CombatRunner) -> list[str]:
    return [call.args[0].description for call in runner.db.add.call_args_list]


def _event_types(runner: CombatRunner) -> list[str]:
    return [call.args[0].event_type for call in runner.db.add.call_args_list]


CHARM_ACTION = {
    "name": "Enthralling Panache",
    "save_dc": 12,
    "save_ability": "wisdom",
    "range": "30ft",
    "conditions": ["charmed"],
    "expires": "source_turn_start",
}


class TestSourceTurnStartExpiry:
    def test_charm_persists_until_caster_turn_start(self):
        grid = GridMap(10, 10, set(), set())
        pirate = make_creature_state(
            1, name="Pirate", team="monsters", position=(0, 0),
            creature_type="monster",
            raw=make_creature_raw(creature_type="monster"),
        )
        hero = make_creature_state(
            2, name="Hero", team="heroes", position=(3, 0),
            raw=make_creature_raw(wisdom=1),
        )
        state = CombatState(grid=grid, creatures=[pirate, hero])
        conditions.add_condition(
            hero, "charmed",
            source_actor_id=pirate.id,
            expires=conditions.SOURCE_TURN_START,
        )
        assert "charmed" in hero.conditions

        # Hero's turn — charm should remain
        removed = conditions.expire_source_turn_start_effects(state, hero.id)
        assert removed == []
        assert "charmed" in hero.conditions

        # Pirate's next turn start — charm clears
        removed = conditions.expire_source_turn_start_effects(state, pirate.id)
        assert removed == [(hero, "charmed")]
        assert "charmed" not in hero.conditions

    def test_tick_active_effects_expires_on_caster_turn(self):
        runner = _make_runner()
        grid = GridMap(10, 10, set(), set())
        pirate = make_creature_state(
            1, name="Pirate", team="monsters", position=(0, 0),
            creature_type="monster",
            raw=make_creature_raw(creature_type="monster"),
        )
        hero = make_creature_state(
            2, name="Hero", team="heroes", position=(3, 0),
            raw=make_creature_raw(wisdom=1),
        )
        state = CombatState(grid=grid, creatures=[pirate, hero])
        conditions.add_condition(
            hero, "charmed",
            source_actor_id=pirate.id,
            expires=conditions.SOURCE_TURN_START,
        )

        runner._tick_active_effects(runner.run, state, hero, round_num=1, turn_pos=1)
        assert "charmed" in hero.conditions

        runner._tick_active_effects(runner.run, state, pirate, round_num=1, turn_pos=2)
        assert "charmed" not in hero.conditions
        assert "condition_expired" in _event_types(runner)
        expiry_details = runner.db.add.call_args_list[-1].args[0].details
        assert expiry_details["subject_id"] == hero.id
        assert expiry_details["subject_conditions_removed"] == ["charmed"]


class TestMonsterSaveHonesty:
    def test_failed_charm_logs_caster_announce_and_conditions(self):
        runner = _make_runner(seed=1)
        grid = GridMap(20, 20, set(), set())
        pirate_raw = make_creature_raw(creature_type="monster", actions=[CHARM_ACTION])
        pirate = make_creature_state(
            1, name="Pirate", team="monsters", position=(0, 0),
            creature_type="monster", raw=pirate_raw,
        )
        target = make_creature_state(
            2, name="Hero", team="heroes", position=(3, 0),
            raw=make_creature_raw(wisdom=1),
        )
        state = CombatState(grid=grid, creatures=[pirate, target])
        ctx = make_action_ctx(runner, state, pirate)

        resolve_monster_save(ctx, CHARM_ACTION, target)

        assert _event_types(runner) == ["use_feature", "saving_throw"]
        save_details = runner.db.add.call_args_list[1].args[0].details
        assert save_details["subject_conditions_added"] == ["charmed"]
        assert "charmed" in save_details.get("subject_conditions_added", [])
        assert "and is charmed" in _descriptions(runner)[1].lower()

    def test_charm_uses_source_turn_start_metadata(self):
        grid = GridMap(10, 10, set(), set())
        pirate = make_creature_state(
            1, team="monsters", position=(0, 0), creature_type="monster",
            raw=make_creature_raw(creature_type="monster", actions=[CHARM_ACTION]),
        )
        hero = make_creature_state(
            2, team="heroes", position=(3, 0),
            raw=make_creature_raw(wisdom=1),
        )
        state = CombatState(grid=grid, creatures=[pirate, hero])
        runner = _make_runner(seed=1)
        resolve_monster_save(
            make_action_ctx(runner, state, pirate), CHARM_ACTION, hero,
        )
        eff = next(
            e for e in hero.active_effects
            if e.get("type") == "condition" and e.get("condition") == "charmed"
        )
        assert eff.get("expires") == conditions.SOURCE_TURN_START
        assert eff.get("source_actor_id") == pirate.id
        assert eff.get("duration_rounds", 0) == 0


class TestAttackRollDisplay:
    def test_attack_log_does_not_glue_roll_face_to_d20_syntax(self):
        runner = _make_runner(seed=5)
        grid = GridMap(10, 10, set(), set())
        attacker_raw = make_creature_raw(
            strength=16, proficiency_bonus=2,
            actions=[{
                "name": "Bite",
                "attack_bonus": 8,
                "damage_dice": "1d6",
                "damage_type": "piercing",
                "range": "5ft",
            }],
        )
        attacker = make_creature_state(
            1, team="monsters", position=(0, 0), creature_type="monster",
            raw=attacker_raw,
        )
        target = make_creature_state(2, team="heroes", position=(1, 0))
        target.ac = 10
        state = CombatState(grid=grid, creatures=[attacker, target])
        AttackAction(
            target_id=2,
            attack_info=attacker_raw.actions[0],
        ).execute(make_action_ctx(runner, state, attacker))

        attack_desc = next(d for d in _descriptions(runner) if "roll" in d)
        assert "111d20" not in attack_desc
        assert "1d20" in attack_desc
