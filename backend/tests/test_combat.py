from engine.combat import CombatState, _cell_label, _resolve_attack_mode
from engine.grid import GridMap
from tests.conftest import make_creature_state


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
