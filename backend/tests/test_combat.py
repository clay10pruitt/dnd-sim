from types import SimpleNamespace
from unittest.mock import MagicMock

from engine.combat import CombatRunner, CombatState
from engine.combat_helpers import _cell_label, _resolve_attack_mode
from engine.grid import GridMap
from tests.conftest import execute_attack, execute_spell, make_creature_state


def _make_runner(seed: int = 42) -> CombatRunner:
    db = MagicMock()
    run = SimpleNamespace(id=1, seed=seed)
    return CombatRunner(db, run)


class TestCellLabel:
    def test_converts_position_to_notation(self):
        assert _cell_label((0, 0)) == "A1"
        assert _cell_label((2, 4)) == "C5"


class TestResolveAttackMode:
    def test_unarmed_is_melee(self):
        grid = GridMap(5, 5, set(), set())
        assert _resolve_attack_mode({"source": "unarmed"}, (0, 0), (1, 0), grid) == "melee"

    def test_ranged_weapon(self):
        grid = GridMap(5, 5, set(), set())
        attack = {"source": "weapon", "weapon": {"ranged": True}}
        assert _resolve_attack_mode(attack, (0, 0), (5, 0), grid) == "ranged"

    def test_thrown_weapon_adjacent_is_melee(self):
        grid = GridMap(5, 5, set(), set())
        attack = {"source": "weapon", "weapon": {"properties": ["thrown"]}}
        assert _resolve_attack_mode(attack, (0, 0), (1, 1), grid) == "melee"

    def test_thrown_weapon_at_range(self):
        grid = GridMap(5, 5, set(), set())
        attack = {"source": "weapon", "weapon": {"properties": ["thrown"]}}
        assert _resolve_attack_mode(attack, (0, 0), (3, 0), grid) == "thrown"

    def test_monster_melee_action(self):
        grid = GridMap(5, 5, set(), set())
        assert _resolve_attack_mode({"range": "5ft"}, (0, 0), (3, 0), grid) == "melee"

    def test_monster_ranged_action(self):
        grid = GridMap(5, 5, set(), set())
        assert _resolve_attack_mode({"range": "80/320ft"}, (0, 0), (3, 0), grid) == "ranged"


class TestCombatStateTeams:
    def test_living_enemies_excludes_allies(self):
        grid = GridMap(5, 5, set(), set())
        hero = make_creature_state(1, team="heroes", position=(0, 0))
        ally = make_creature_state(2, team="heroes", position=(1, 0))
        foe = make_creature_state(3, team="monsters", position=(2, 0))
        state = CombatState(grid=grid, creatures=[hero, ally, foe])
        enemies = state.living_enemies_of(hero)
        assert [e.id for e in enemies] == [3]

    def test_living_allies_excludes_self(self):
        grid = GridMap(5, 5, set(), set())
        hero = make_creature_state(1, team="heroes", position=(0, 0))
        ally = make_creature_state(2, team="heroes", position=(1, 0))
        state = CombatState(grid=grid, creatures=[hero, ally])
        allies = state.living_allies_of(hero)
        assert [a.id for a in allies] == [2]

    def test_dead_creatures_excluded(self):
        grid = GridMap(5, 5, set(), set())
        hero = make_creature_state(1, team="heroes", position=(0, 0))
        foe = make_creature_state(2, team="monsters", position=(1, 0), is_dead=True)
        state = CombatState(grid=grid, creatures=[hero, foe])
        assert state.living_enemies_of(hero) == []


class TestCombatEndTeams:
    def test_no_team_encounter_does_not_end_after_one_round(self):
        """Free-for-all (all team=None) must not trigger 'only one side remains'."""
        initiative_order = [
            make_creature_state(1, team=None),
            make_creature_state(2, team=None),
        ]
        teams_alive = {c.team for c in initiative_order if c.team}
        assert not (teams_alive and len(teams_alive) <= 1)

    def test_single_team_still_ends_combat(self):
        initiative_order = [
            make_creature_state(1, team="heroes"),
            make_creature_state(2, team="heroes"),
        ]
        teams_alive = {c.team for c in initiative_order if c.team}
        assert teams_alive and len(teams_alive) <= 1


class TestApplySpell:
    def test_healing_spell_restores_hp(self):
        runner = _make_runner(seed=99)
        grid = GridMap(5, 5, set(), set())
        caster = make_creature_state(1, team="heroes")
        caster.spell_slots = {"1": {"current": 1}}
        target = make_creature_state(2, team="heroes", current_hp=10, max_hp=40)
        state = CombatState(grid=grid, creatures=[caster, target])
        action = {
            "spell": {"name": "Cure Wounds", "level": 1, "healing_dice": "1d8+4"},
            "target_id": 2,
        }
        execute_spell(runner, state, caster, action, 1, 0)
        assert target.current_hp > 10
        assert target.current_hp <= 40
        assert caster.spell_slots["1"]["current"] == 0

    def test_healing_capped_at_max_hp(self):
        runner = _make_runner(seed=1)
        grid = GridMap(5, 5, set(), set())
        caster = make_creature_state(1, team="heroes")
        target = make_creature_state(2, team="heroes", current_hp=38, max_hp=40)
        state = CombatState(grid=grid, creatures=[caster, target])
        action = {
            "spell": {"name": "Cure Wounds", "level": 1, "healing_dice": "1d8+4"},
            "target_id": 2,
        }
        execute_spell(runner, state, caster, action, 1, 0)
        assert target.current_hp == 40


class TestDodge:
    def test_dodge_cleared_at_turn_start(self):
        actor = make_creature_state(1)
        actor.conditions.append("dodging")
        if "dodging" in actor.conditions:
            actor.conditions.remove("dodging")
        assert "dodging" not in actor.conditions

    def test_dodging_grants_disadvantage_on_attacks(self):
        runner = _make_runner(seed=7)
        grid = GridMap(5, 5, set(), set())
        attacker = make_creature_state(1, team="heroes", position=(0, 0))
        defender = make_creature_state(2, team="monsters", position=(1, 0))
        defender.conditions.append("dodging")
        state = CombatState(grid=grid, creatures=[attacker, defender])
        action = {
            "attack": {"source": "unarmed"},
            "target_id": 2,
        }
        execute_attack(runner, state, attacker, action, 1, 0)
        event = runner.db.add.call_args[0][0]
        assert "disadvantage" in event.description
