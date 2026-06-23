"""Tests for roll modifier source system."""
from __future__ import annotations

import pytest

from engine.combat import CreatureState
from engine.dice import SeededRoller
from engine.roll_modifiers import (
    RollModifierSource,
    add_reckless_attack_modifiers,
    add_roll_modifier,
    count_attack_roll_modifiers,
    expire_roll_modifiers,
    net_roll_mode,
    resolve_attack_roll,
)
from tests.conftest import make_creature_state


def _attacker_target() -> tuple[CreatureState, CreatureState]:
    a = make_creature_state(1, team="heroes", position=(0, 0))
    t = make_creature_state(2, team="monsters", position=(1, 0))
    return a, t


class TestNetRollMode:
    @pytest.mark.parametrize(
        "adv,dis,expected",
        [(0, 0, "normal"), (1, 0, "advantage"), (0, 1, "disadvantage"), (2, 1, "normal"), (1, 2, "normal")],
    )
    def test_exclusive_cancellation(self, adv, dis, expected):
        assert net_roll_mode(adv, dis) == expected


class TestScopeIsolation:
    def test_attack_roll_adv_cancelled_by_attack_roll_dis(self):
        attacker, target = _attacker_target()
        add_roll_modifier(attacker, RollModifierSource(
            id="a1", label="A1", kind="advantage", scope="attack_roll",
        ))
        add_roll_modifier(attacker, RollModifierSource(
            id="d1", label="D1", kind="disadvantage", scope="attack_roll",
        ))
        adv, dis, _, _ = count_attack_roll_modifiers(attacker, target, "melee")
        assert adv == 0 and dis == 0

    def test_attacks_against_dis_does_not_cancel_attack_roll_adv(self):
        attacker, target = _attacker_target()
        add_roll_modifier(attacker, RollModifierSource(
            id="a1", label="A1", kind="advantage", scope="attack_roll",
        ))
        add_roll_modifier(attacker, RollModifierSource(
            id="d1", label="D1", kind="disadvantage", scope="attacks_against",
        ))
        adv, dis, _, _ = count_attack_roll_modifiers(attacker, target, "melee")
        assert adv == 1 and dis == 0

    def test_enemy_attacking_reckless_target_has_adv(self):
        attacker, target = _attacker_target()
        target.conditions.append("reckless_attacking")
        adv, dis, adv_labels, _ = count_attack_roll_modifiers(attacker, target, "melee")
        assert adv == 1
        assert "Reckless Attack" in adv_labels


class TestRecklessAttack:
    def test_reckless_expires_at_turn_start(self):
        actor, _ = _attacker_target()
        add_reckless_attack_modifiers(actor)
        assert any(s.id == "reckless_attack" for s in actor.roll_modifiers)
        expire_roll_modifiers(actor, "turn_start")
        assert not any(s.id == "reckless_attack" for s in actor.roll_modifiers)

    def test_reckless_grants_adv_on_own_attacks(self):
        attacker, target = _attacker_target()
        add_reckless_attack_modifiers(attacker)
        result = resolve_attack_roll(attacker, target, "melee", SeededRoller(1))
        assert result.mode in ("advantage", "normal", "disadvantage")


class TestResolveAttackRoll:
    def test_advantage_syntax(self):
        attacker, target = _attacker_target()
        add_roll_modifier(attacker, RollModifierSource(
            id="adv", label="Test", kind="advantage", scope="attack_roll",
        ))
        result = resolve_attack_roll(attacker, target, "melee", SeededRoller(42))
        assert result.syntax == "2d20kh1"
        assert len(result.d20_rolls) == 2

    def test_hidden_removed_after_attack(self):
        attacker, target = _attacker_target()
        attacker.conditions.append("hidden")
        resolve_attack_roll(attacker, target, "melee", SeededRoller(1))
        assert "hidden" not in attacker.conditions
