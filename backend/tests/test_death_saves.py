"""Tests for PC death saves and centralized HP-at-zero handling."""
from __future__ import annotations

from unittest.mock import MagicMock

from engine.combat import CombatRunner, CombatState
from engine.combat_damage import (
    apply_damage,
    apply_healing,
    is_making_death_saves,
    resolve_death_save,
)
from engine.grid import GridMap
from tests.conftest import make_creature_state


def _runner(seed: int = 42) -> CombatRunner:
    run = MagicMock()
    run.id = 1
    run.seed = seed
    run.difficulty = 2
    runner = CombatRunner(db=MagicMock(), run=run)
    runner.db.add = MagicMock()
    runner._log_event = MagicMock()
    return runner


def _state(*creatures) -> CombatState:
    grid = GridMap(width=10, height=10, blocked=set(), difficult=set())
    return CombatState(grid=grid, creatures=list(creatures))


class TestIsMakingDeathSaves:
    def test_unconscious_pc_at_zero(self):
        pc = make_creature_state(1, team="heroes", max_hp=20, current_hp=0)
        pc.conditions.append("unconscious")
        assert is_making_death_saves(pc) is True

    def test_stable_pc_excluded(self):
        pc = make_creature_state(1, team="heroes", max_hp=20, current_hp=0)
        pc.conditions.append("unconscious")
        pc.is_stable = True
        assert is_making_death_saves(pc) is False

    def test_dead_monster_excluded(self):
        monster = make_creature_state(2, team="monsters", creature_type="monster", current_hp=0)
        monster.is_dead = True
        assert is_making_death_saves(monster) is False


class TestAttackableEnemies:
    def test_excludes_dying_pc(self):
        attacker = make_creature_state(1, team="monsters", creature_type="monster")
        dying_pc = make_creature_state(2, team="heroes", creature_type="pc", current_hp=0)
        dying_pc.conditions.append("unconscious")
        standing_pc = make_creature_state(3, team="heroes", creature_type="pc")
        state = _state(attacker, dying_pc, standing_pc)
        assert dying_pc in state.enemies_of(attacker, include_downed=True)
        assert dying_pc not in state.enemies_of(attacker)
        assert standing_pc in state.enemies_of(attacker)


class TestApplyDamageAndHealing:
    def test_pc_drops_to_unconscious_not_dead(self):
        runner = _runner()
        actor = make_creature_state(1, team="monsters", creature_type="monster")
        pc = make_creature_state(2, team="heroes", max_hp=20, current_hp=10)
        state = _state(actor, pc)
        details = apply_damage(runner, state, actor, pc, 10)
        assert pc.current_hp == 0
        assert pc.is_dead is False
        assert "unconscious" in pc.conditions
        assert details["subject_dead"] is False
        assert "unconscious" in details.get("subject_conditions_added", [])

    def test_monster_drops_to_dead(self):
        runner = _runner()
        actor = make_creature_state(1, team="heroes")
        monster = make_creature_state(2, team="monsters", creature_type="monster", max_hp=10, current_hp=5)
        state = _state(actor, monster)
        details = apply_damage(runner, state, actor, monster, 5)
        assert monster.current_hp == 0
        assert monster.is_dead is True
        assert details["subject_dead"] is True

    def test_damage_while_unconscious_adds_failure(self):
        runner = _runner()
        actor = make_creature_state(1, team="monsters", creature_type="monster")
        pc = make_creature_state(2, team="heroes", max_hp=20, current_hp=0)
        pc.conditions.extend(["unconscious", "prone"])
        state = _state(actor, pc)
        apply_damage(runner, state, actor, pc, 5)
        assert pc.death_save_failures == 1
        assert pc.is_dead is False

    def test_crit_damage_while_unconscious_adds_two_failures(self):
        runner = _runner()
        actor = make_creature_state(1, team="monsters", creature_type="monster")
        pc = make_creature_state(2, team="heroes", max_hp=20, current_hp=0)
        pc.conditions.append("unconscious")
        state = _state(actor, pc)
        apply_damage(runner, state, actor, pc, 5, is_crit=True)
        assert pc.death_save_failures == 2

    def test_three_failures_from_damage_marks_dead(self):
        runner = _runner()
        actor = make_creature_state(1, team="monsters", creature_type="monster")
        pc = make_creature_state(2, team="heroes", max_hp=20, current_hp=0)
        pc.conditions.append("unconscious")
        pc.death_save_failures = 2
        state = _state(actor, pc)
        details = apply_damage(runner, state, actor, pc, 5)
        assert pc.is_dead is True
        assert details["subject_dead"] is True

    def test_healing_wakes_unconscious_pc(self):
        runner = _runner()
        pc = make_creature_state(1, team="heroes", max_hp=20, current_hp=0)
        pc.conditions.append("unconscious")
        state = _state(pc)
        details = apply_healing(runner, state, None, pc, 5)
        assert pc.current_hp == 5
        assert "unconscious" not in pc.conditions
        assert "unconscious" in details.get("subject_conditions_removed", [])


class TestResolveDeathSave:
    def test_nat_20_restores_hp(self):
        runner = _runner()
        runner.roller.roll = MagicMock(return_value=20)
        pc = make_creature_state(1, team="heroes", max_hp=20, current_hp=0)
        pc.conditions.append("unconscious")
        state = _state(pc)
        resolve_death_save(runner, state, pc, 1, 0)
        assert pc.current_hp == 1
        assert "unconscious" not in pc.conditions
        logged = runner._log_event.call_args_list[-1]
        assert logged.args[5] == "death_save"
        assert logged.args[7]["outcome"] == "critical_success"

    def test_roll_3_adds_one_failure(self):
        runner = _runner()
        runner.roller.roll = MagicMock(return_value=3)
        pc = make_creature_state(1, team="heroes", max_hp=20, current_hp=0)
        pc.conditions.append("unconscious")
        state = _state(pc)
        resolve_death_save(runner, state, pc, 1, 0)
        assert pc.death_save_failures == 1
        details = runner._log_event.call_args_list[-1].args[7]
        assert details["failures_added"] == 1
        assert details["outcome"] == "failure"

    def test_three_failures_kills_pc(self):
        runner = _runner()
        runner.roller.roll = MagicMock(return_value=5)
        pc = make_creature_state(1, team="heroes", max_hp=20, current_hp=0)
        pc.conditions.append("unconscious")
        pc.death_save_failures = 2
        state = _state(pc)
        resolve_death_save(runner, state, pc, 1, 0)
        assert pc.is_dead is True
        logged = runner._log_event.call_args_list
        # death_save event is emitted before the death event (cause before effect)
        assert logged[-2].args[5] == "death_save"
        assert logged[-2].args[7]["outcome"] == "died"
        assert logged[-1].args[5] == "death"
