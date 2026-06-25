"""Tests for engine/conditions.py attack-roll registry."""
from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from engine.conditions import (
    attack_roll_contributions,
    melee_auto_crit,
    normalize_attack_mode,
    reveal_attacker_on_attack,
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
        from engine.grid import GridMap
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
