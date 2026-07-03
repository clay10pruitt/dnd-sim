"""Tests for engine/conditions.py attack-roll registry."""
from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from engine.combat import CombatState
from engine.conditions import (
    add_condition,
    attack_roll_contributions,
    can_take_reactions,
    can_take_turn,
    charm_blocks_attack,
    effective_speed,
    melee_auto_crit,
    movement_allowed,
    normalize_attack_mode,
    remove_condition,
    reveal_attacker_on_attack,
    save_is_auto_fail,
    save_roll_modifiers,
)
from tests.conftest import make_creature_state


def _pair() -> tuple:
    attacker = make_creature_state(1, team="heroes", position=(0, 0))
    target = make_creature_state(2, team="monsters", position=(1, 0))
    return attacker, target


class TestNormalizeAttackMode:
    @pytest.mark.parametrize(
        "mode,expected",
        [
            ("melee", "melee"),
            ("melee_spell", "melee"),
            ("ranged", "ranged"),
            ("thrown", "ranged"),
            ("ranged_spell", "ranged"),
        ],
    )
    def test_modes(self, mode, expected):
        assert normalize_attack_mode(mode) == expected


class TestAttackRollContributions:
    def test_blinded_attacker_disadvantage(self):
        attacker, target = _pair()
        attacker.conditions.append("blinded")
        _, dis = attack_roll_contributions(attacker, target, "melee")
        assert "Blinded" in dis

    def test_blinded_target_advantage(self):
        attacker, target = _pair()
        target.conditions.append("blinded")
        adv, _ = attack_roll_contributions(attacker, target, "melee")
        assert "Target Blinded" in adv

    def test_poisoned_attacker_disadvantage(self):
        attacker, target = _pair()
        attacker.conditions.append("poisoned")
        _, dis = attack_roll_contributions(attacker, target, "melee")
        assert "Poisoned" in dis

    def test_frightened_attacker_disadvantage(self):
        attacker, target = _pair()
        attacker.conditions.append("frightened")
        _, dis = attack_roll_contributions(attacker, target, "ranged_spell")
        assert "Frightened" in dis

    def test_hidden_attacker_advantage(self):
        attacker, target = _pair()
        attacker.conditions.append("hidden")
        adv, _ = attack_roll_contributions(attacker, target, "melee")
        assert "Hidden" in adv

    def test_paralyzed_target_advantage(self):
        attacker, target = _pair()
        target.conditions.append("paralyzed")
        adv, _ = attack_roll_contributions(attacker, target, "ranged")
        assert "Target Paralyzed" in adv

    def test_restrained_target_advantage(self):
        attacker, target = _pair()
        target.conditions.append("restrained")
        adv, _ = attack_roll_contributions(attacker, target, "melee")
        assert "Target Restrained" in adv

    def test_dodging_target_disadvantage(self):
        attacker, target = _pair()
        target.conditions.append("dodging")
        _, dis = attack_roll_contributions(attacker, target, "melee")
        assert "Dodge" in dis

    def test_reckless_attacking_target_advantage(self):
        attacker, target = _pair()
        target.conditions.append("reckless_attacking")
        adv, _ = attack_roll_contributions(attacker, target, "melee")
        assert "Reckless Attack" in adv

    def test_prone_attacker_disadvantage(self):
        attacker, target = _pair()
        attacker.conditions.append("prone")
        _, dis = attack_roll_contributions(attacker, target, "melee")
        assert "Prone" in dis

    def test_prone_target_melee_advantage(self):
        attacker, target = _pair()
        target.conditions.append("prone")
        adv, dis = attack_roll_contributions(attacker, target, "melee")
        assert "Target Prone" in adv
        assert not dis

    def test_prone_target_ranged_disadvantage(self):
        attacker, target = _pair()
        target.conditions.append("prone")
        adv, dis = attack_roll_contributions(attacker, target, "ranged")
        assert not adv
        assert "Target Prone (ranged)" in dis

    def test_prone_target_melee_spell_advantage(self):
        attacker, target = _pair()
        target.conditions.append("prone")
        adv, _ = attack_roll_contributions(attacker, target, "melee_spell")
        assert "Target Prone" in adv


class TestMeleeAutoCrit:
    def test_paralyzed_melee_weapon(self):
        _, target = _pair()
        target.conditions.append("paralyzed")
        assert melee_auto_crit(target, "melee") is True

    def test_paralyzed_melee_spell(self):
        _, target = _pair()
        target.conditions.append("paralyzed")
        assert melee_auto_crit(target, "melee_spell") is True

    def test_paralyzed_ranged_no_auto_crit(self):
        _, target = _pair()
        target.conditions.append("paralyzed")
        assert melee_auto_crit(target, "ranged") is False
        assert melee_auto_crit(target, "ranged_spell") is False


class TestRevealAttackerOnAttack:
    def test_hidden_removed_after_attack(self):
        attacker, _ = _pair()
        attacker.conditions.append("hidden")
        reveal_attacker_on_attack(attacker, "normal")
        assert "hidden" not in attacker.conditions

    def test_hidden_not_removed_on_disadvantage(self):
        attacker, _ = _pair()
        attacker.conditions.append("hidden")
        reveal_attacker_on_attack(attacker, "disadvantage")
        assert "hidden" in attacker.conditions


class TestConditionAttackRollIntegration:
    """Weapon, spell, and OA paths share resolve_attack_roll via conditions registry."""

    def test_spell_attack_prone_target_uses_advantage(self):
        from tests.conftest import execute_spell, make_creature_raw, make_creature_state
        from tests.test_spells_engine import _make_runner, _spell, _state_with_spell

        sp = _spell(
            id=2, name="Vampiric Touch", attack_type="melee_spell",
            damage_dice="3d6", damage_type="necrotic",
            range_type="touch",
        )
        raw = make_creature_raw(intelligence=18, proficiency_bonus=3)
        raw.pc_class = "Wizard"
        caster = make_creature_state(1, raw=raw, team="heroes", position=(0, 0))
        target = make_creature_state(2, team="monsters", position=(1, 0))
        target.conditions.append("prone")
        state = _state_with_spell(sp, caster, target)
        runner = _make_runner(seed=1)
        runner.roller.roll_advantage = MagicMock(return_value=(18, 12, 18))
        runner.roller.roll = MagicMock(return_value=18)
        execute_spell(
            runner, state, caster,
            {"type": "cast_spell", "spell_id": 2, "target_id": 2},
        )
        runner.roller.roll_advantage.assert_called()

    def test_frightened_caster_spell_attack_uses_disadvantage(self):
        from tests.conftest import execute_spell, make_creature_raw, make_creature_state
        from tests.test_spells_engine import _make_runner, _spell, _state_with_spell

        sp = _spell(
            id=1, name="Fire Bolt", attack_type="ranged_spell",
            damage_dice="1d10", damage_type="fire",
        )
        raw = make_creature_raw(intelligence=18, proficiency_bonus=3)
        raw.pc_class = "Wizard"
        caster = make_creature_state(1, raw=raw, team="heroes", position=(0, 0))
        caster.conditions.append("frightened")
        target = make_creature_state(2, team="monsters", position=(3, 0))
        state = _state_with_spell(sp, caster, target)
        runner = _make_runner(seed=1)
        runner.roller.roll_disadvantage = MagicMock(return_value=(6, 4, 4))
        runner.roller.roll = MagicMock(return_value=6)
        execute_spell(
            runner, state, caster,
            {"type": "cast_spell", "spell_id": 1, "target_id": 2},
        )
        runner.roller.roll_disadvantage.assert_called()

    def test_oa_against_dodging_target_uses_disadvantage(self):
        from engine.combat import CombatRunner, CombatState
        from tests.conftest import make_creature_raw, make_creature_state
        from tests.test_action_economy import _open_grid

        grid = _open_grid()
        attacker_raw = make_creature_raw(
            strength=14, proficiency_bonus=2,
            equipment=[{"name": "Sword", "type": "weapon", "equipped": True,
                        "damage_dice": "1d8", "damage_type": "slashing"}],
        )
        attacker = make_creature_state(1, raw=attacker_raw, team="monsters", position=(1, 0))
        mover = make_creature_state(2, team="heroes", position=(0, 0))
        mover.conditions.append("dodging")
        state = CombatState(grid=grid, creatures=[attacker, mover])
        run = MagicMock()
        run.id = 1
        run.seed = 1
        run.difficulty = 2
        runner = CombatRunner(db=MagicMock(), run=run)
        runner.db.add = MagicMock()
        runner.roller.roll_disadvantage = MagicMock(return_value=(5, 3, 3))
        runner.roller.roll = MagicMock(return_value=5)
        runner._check_opportunity_attacks(run, state, mover, (0, 0), (3, 0), 1, 0)
        runner.roller.roll_disadvantage.assert_called()


class TestStep2ConditionAPIs:
    def test_stunned_skips_turn(self):
        actor = make_creature_state(1)
        actor.conditions.append("stunned")
        assert can_take_turn(actor) is False

    def test_incapacitated_blocks_reactions(self):
        actor = make_creature_state(1)
        actor.conditions.append("incapacitated")
        assert can_take_reactions(actor) is False

    def test_grappled_half_speed(self):
        actor = make_creature_state(1)
        actor.speed = 30
        actor.conditions.append("grappled")
        assert effective_speed(actor) == 15

    def test_restrained_zero_speed(self):
        actor = make_creature_state(1)
        actor.speed = 30
        actor.conditions.append("restrained")
        assert effective_speed(actor) == 0

    def test_unconscious_auto_fail_str_save(self):
        actor = make_creature_state(1)
        actor.conditions.append("unconscious")
        assert save_is_auto_fail(actor, "strength") is True
        mods = save_roll_modifiers(actor, "strength")
        assert mods.auto_fail is True
        assert mods.disadvantage is True
        assert any("auto-fail" in label.lower() for label in mods.labels)

    def test_restrained_dex_save_disadvantage(self):
        actor = make_creature_state(1)
        actor.conditions.append("restrained")
        mods = save_roll_modifiers(actor, "dexterity")
        assert mods.auto_fail is False
        assert mods.disadvantage is True
        assert "Restrained" in mods.labels

    def test_frightened_blocks_moving_closer(self):
        from engine.grid import GridMap

        grid = GridMap(width=10, height=10, blocked=set(), difficult=set())
        mover = make_creature_state(1, position=(5, 5))
        source = make_creature_state(2, team="monsters", position=(5, 7))
        add_condition(mover, "frightened", source_actor_id=2)
        state = CombatState(grid=grid, creatures=[mover, source])
        assert movement_allowed(mover, (5, 6), state) is False
        assert movement_allowed(mover, (5, 4), state) is True

    def test_charm_blocks_attacking_controller(self):
        attacker = make_creature_state(1)
        charmer = make_creature_state(2, team="monsters")
        add_condition(attacker, "charmed", source_actor_id=2)
        assert charm_blocks_attack(attacker, charmer) is True

    def test_add_remove_condition(self):
        actor = make_creature_state(1)
        assert add_condition(actor, "poisoned", duration_rounds=3) is True
        assert "poisoned" in actor.conditions
        assert any(e.get("condition") == "poisoned" for e in actor.active_effects)
        remove_condition(actor, "poisoned")
        assert "poisoned" not in actor.conditions
        assert not actor.active_effects
