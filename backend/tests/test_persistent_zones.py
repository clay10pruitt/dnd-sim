"""Tests for persistent AoE zone geometry, enter/start damage, and zone events."""
from __future__ import annotations

from types import SimpleNamespace

from engine.combat import CombatRunner, CombatState
from engine.grid import GridMap
from seed import SPELL_CATALOGUE
from tests.conftest import execute_move, execute_spell
from tests.spell_test_helpers import catalogue_to_spell, make_caster, make_runner, make_target


def _wall_of_fire_spell() -> SimpleNamespace:
    for i, data in enumerate(SPELL_CATALOGUE, start=1):
        if data["name"] == "Wall of Fire":
            return catalogue_to_spell(i, data)
    raise AssertionError("Wall of Fire not in catalogue")


def _logged_events(runner: CombatRunner) -> list:
    return [call.args[0] for call in runner.db.add.call_args_list]


def _cast_wall(
    runner: CombatRunner,
    state: CombatState,
    caster,
    spell,
    *,
    origin: tuple[int, int] = (3, 0),
    direction: tuple[int, int] = (1, 0),
    seed: int = 1,
) -> None:
    from engine.dice import SeededRoller
    runner.roller = SeededRoller(seed)
    action = {
        "type": "cast_spell",
        "spell_id": spell.id,
        "aoe_origin": list(origin),
        "aoe_direction": list(direction),
    }
    execute_spell(runner, state, caster, action, round_num=1, turn_pos=0)


class TestWallOfFireZones:
    def test_stored_cells_match_line_geometry(self):
        spell = _wall_of_fire_spell()
        caster = make_caster(position=(0, 0))
        victim = make_target(position=(5, 0), save_ability="dexterity")
        state = CombatState(
            grid=GridMap(20, 20, set(), set()),
            creatures=[caster, victim],
            spells={spell.id: spell},
        )
        runner = make_runner()
        _cast_wall(runner, state, caster, spell, origin=(3, 0), direction=(1, 0))

        geff = next(g for g in state.global_effects if g["spell_id"] == spell.id)
        assert geff["aoe_type"] == "line"
        assert geff["aoe_direction"] == [1, 0]
        assert geff.get("zone_id") is not None
        stored = {tuple(c) for c in geff["cells"]}
        expected = state.grid.cells_in_line((3, 0), (1, 0), spell.aoe_size_ft // 5)
        assert stored == expected
        assert (5, 0) in stored
        assert (5, 5) not in stored

        zone_events = [e for e in _logged_events(runner) if e.event_type == "zone_created"]
        assert len(zone_events) == 1
        assert zone_events[0].details["zone_id"] == geff["zone_id"]

    def test_turn_start_damage_only_inside_line(self):
        spell = _wall_of_fire_spell()
        caster = make_caster(position=(0, 0))
        inside = make_target(creature_id=2, position=(5, 0), save_ability="dexterity")
        outside = make_target(creature_id=3, position=(5, 5), save_ability="dexterity")
        state = CombatState(
            grid=GridMap(20, 20, set(), set()),
            creatures=[caster, inside, outside],
            spells={spell.id: spell},
        )
        runner = make_runner()
        _cast_wall(runner, state, caster, spell, origin=(3, 0), direction=(1, 0))

        inside_hp = inside.current_hp
        outside_hp = outside.current_hp
        runner._tick_active_effects(runner.run, state, inside, round_num=2, turn_pos=0)
        runner._tick_active_effects(runner.run, state, outside, round_num=2, turn_pos=1)

        assert inside.current_hp < inside_hp
        assert outside.current_hp == outside_hp

        save_events = [e for e in _logged_events(runner) if e.event_type == "saving_throw"]
        zone_saves = [e for e in save_events if e.details.get("source") == "zone"]
        assert len(zone_saves) >= 1
        assert zone_saves[0].actor_id == inside.id

    def test_enter_on_move_damages_once_per_turn(self):
        spell = _wall_of_fire_spell()
        caster = make_caster(position=(0, 0))
        victim = make_target(position=(3, 5), save_ability="dexterity")
        state = CombatState(
            grid=GridMap(20, 20, set(), set()),
            creatures=[caster, victim],
            spells={spell.id: spell},
        )
        runner = make_runner()
        _cast_wall(runner, state, caster, spell, origin=(3, 0), direction=(1, 0))

        victim.movement_remaining = float(victim.speed)
        victim.zone_damage_this_turn = set()
        before = victim.current_hp
        execute_move(
            runner, state, victim,
            {"destination": [5, 0], "cost": 2.0},
            round_num=2, turn_pos=0,
        )
        after_first = victim.current_hp
        assert after_first < before

        victim.movement_remaining = float(victim.speed)
        execute_move(
            runner, state, victim,
            {"destination": [3, 5], "cost": 2.0},
            round_num=2, turn_pos=0,
        )
        victim.movement_remaining = float(victim.speed)
        execute_move(
            runner, state, victim,
            {"destination": [5, 0], "cost": 2.0},
            round_num=2, turn_pos=0,
        )
        assert victim.current_hp == after_first

    def test_concentration_break_removes_zone(self):
        spell = _wall_of_fire_spell()
        caster = make_caster(position=(0, 0))
        victim = make_target(position=(5, 0), save_ability="dexterity")
        state = CombatState(
            grid=GridMap(20, 20, set(), set()),
            creatures=[caster, victim],
            spells={spell.id: spell},
        )
        runner = make_runner()
        _cast_wall(runner, state, caster, spell, origin=(3, 0), direction=(1, 0))
        geff = next(g for g in state.global_effects if g["spell_id"] == spell.id)
        zone_id = geff["zone_id"]

        runner._break_concentration(state, caster, runner.run, round_num=2, turn_pos=0)
        assert not any(g.get("zone_id") == zone_id for g in state.global_effects)

        removed = [
            e for e in _logged_events(runner)
            if e.event_type == "zone_removed" and e.details.get("zone_id") == zone_id
        ]
        assert len(removed) == 1
        assert removed[0].details["reason"] == "concentration"


class TestZoneLogOrder:
    def test_spell_cast_logged_before_zone_created_for_aura(self):
        for i, data in enumerate(SPELL_CATALOGUE, start=1):
            if data["name"] == "Spirit Guardians":
                spell = catalogue_to_spell(i, data)
                break
        else:
            raise AssertionError("Spirit Guardians not in catalogue")

        caster = make_caster(pc_class="Cleric", position=(5, 5))
        enemy = make_target(creature_id=2, position=(6, 5), save_ability="wisdom")
        state = CombatState(
            grid=GridMap(20, 20, set(), set()),
            creatures=[caster, enemy],
            spells={spell.id: spell},
        )
        runner = make_runner(seed=42)
        from engine.dice import SeededRoller
        runner.roller = SeededRoller(42)
        execute_spell(
            runner, state, caster,
            {"type": "cast_spell", "spell_id": spell.id},
            round_num=1, turn_pos=0,
        )

        events = _logged_events(runner)
        cast_idx = next(i for i, e in enumerate(events) if e.event_type == "spell_cast")
        zone_idx = next(i for i, e in enumerate(events) if e.event_type == "zone_created")
        assert cast_idx < zone_idx
        assert "casts Spirit Guardians" in events[cast_idx].description
        assert "appears on the battlefield" in events[zone_idx].description

    def test_concentration_break_logged_before_zone_removed(self):
        spell = _wall_of_fire_spell()
        caster = make_caster(position=(0, 0))
        victim = make_target(position=(5, 0), save_ability="dexterity")
        state = CombatState(
            grid=GridMap(20, 20, set(), set()),
            creatures=[caster, victim],
            spells={spell.id: spell},
        )
        runner = make_runner()
        _cast_wall(runner, state, caster, spell, origin=(3, 0), direction=(1, 0))
        geff = next(g for g in state.global_effects if g["spell_id"] == spell.id)
        zone_id = geff["zone_id"]

        # Force concentration break via CON save failure path
        caster.raw.constitution = 6
        conc = runner._try_concentration_break(
            state, caster, damage=30, run=runner.run, round_num=2, turn_pos=0,
        )
        assert conc is not None
        runner._log_concentration_break(runner.run, 2, 0, conc)

        events = _logged_events(runner)
        conc_idx = next(i for i, e in enumerate(events) if e.event_type == "concentration_break")
        zone_idx = next(
            i for i, e in enumerate(events)
            if e.event_type == "zone_removed" and e.details.get("zone_id") == zone_id
        )
        assert conc_idx < zone_idx, (
            "concentration_break must precede zone_removed (cause before effect)"
        )


class TestSavingThrowEvents:
    def test_multi_target_save_logs_separate_events(self):
        spell = catalogue_to_spell(1, {
            "name": "Fireball",
            "level": 3,
            "save_ability": "dexterity",
            "damage_dice": "8d6",
            "damage_type": "fire",
            "damage_on_save_half": True,
            "aoe_type": "sphere",
            "aoe_size_ft": 20,
            "aoe_affects_allies": True,
            "aoe_affects_enemies": True,
        })
        spell.id = 99
        caster = make_caster(position=(0, 0))
        enemy1 = make_target(creature_id=2, position=(3, 0), save_ability="dexterity")
        enemy2 = make_target(creature_id=3, position=(3, 1), save_ability="dexterity")
        state = CombatState(
            grid=GridMap(20, 20, set(), set()),
            creatures=[caster, enemy1, enemy2],
            spells={spell.id: spell},
        )
        runner = make_runner(seed=1)
        from engine.dice import SeededRoller
        runner.roller = SeededRoller(1)
        action = {"type": "cast_spell", "spell_id": spell.id, "target_id": 2}
        execute_spell(runner, state, caster, action, 1, 0)

        cast_events = [e for e in _logged_events(runner) if e.event_type == "spell_cast"]
        save_events = [e for e in _logged_events(runner) if e.event_type == "saving_throw"]
        assert len(cast_events) == 1
        assert ";" not in cast_events[0].description
        assert len(save_events) == 3  # caster + two enemies in fireball blast
        assert all(e.details.get("source") == "spell_cast" for e in save_events)

    def test_single_target_save_logs_cast_and_save(self):
        spell = catalogue_to_spell(1, {
            "name": "Sacred Flame",
            "level": 0,
            "save_ability": "dexterity",
            "damage_dice": "1d8",
            "damage_type": "radiant",
            "damage_on_save_half": False,
            "target_type": "enemy",
        })
        spell.id = 100
        caster = make_caster(pc_class="Cleric", position=(0, 0))
        target = make_target(position=(3, 0), save_ability="dexterity")
        state = CombatState(
            grid=GridMap(20, 20, set(), set()),
            creatures=[caster, target],
            spells={spell.id: spell},
        )
        runner = make_runner(seed=4)
        from engine.dice import SeededRoller
        runner.roller = SeededRoller(4)
        action = {"type": "cast_spell", "spell_id": spell.id, "target_id": target.id}
        execute_spell(runner, state, caster, action, 1, 0)

        save_events = [e for e in _logged_events(runner) if e.event_type == "saving_throw"]
        assert len(save_events) == 1
        assert save_events[0].actor_id == target.id
        assert save_events[0].details["save_roll"] is not None
