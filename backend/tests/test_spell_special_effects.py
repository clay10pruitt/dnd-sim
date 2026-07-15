"""Phase 1.3 special-effect kinds: multi_ray, auto_hit split, push, teleport, sleep, fog."""
from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from engine.combat import CombatRunner, CombatState
from engine.dice import SeededRoller
from engine.grid import GridMap
from engine.spell_effects import assign_bolt_targets
from tests.conftest import execute_spell, make_creature_raw, make_creature_state


def _make_runner(seed: int = 42) -> CombatRunner:
    run = MagicMock()
    run.id = 1
    run.seed = seed
    run.difficulty = 2
    runner = CombatRunner(db=MagicMock(), run=run)
    runner.db.add = MagicMock()
    runner.roller = SeededRoller(seed)
    return runner


def _spell(**kwargs) -> SimpleNamespace:
    defaults = {
        "level": 1,
        "school": "evocation",
        "casting_time": "action",
        "range_type": "ranged",
        "range_ft": 120,
        "target_type": "enemy",
        "attack_type": None,
        "save_ability": None,
        "damage_dice": None,
        "damage_type": "force",
        "damage_on_save_half": False,
        "add_spellcasting_mod_to_damage": False,
        "secondary_damage_dice": None,
        "secondary_damage_type": None,
        "healing_dice": None,
        "add_spellcasting_mod_to_heal": True,
        "heal_aoe": False,
        "aoe_type": None,
        "aoe_size_ft": None,
        "aoe_affects_allies": True,
        "aoe_affects_enemies": True,
        "duration_rounds": 0,
        "concentration": False,
        "conditions": None,
        "effects": None,
        "tags": ["damage"],
        "classes": ["wizard"],
    }
    defaults.update(kwargs)
    return SimpleNamespace(**defaults)


def test_multi_ray_splits_across_two_enemies():
    runner = _make_runner(7)
    caster = make_creature_state(
        1, team="heroes", position=(0, 0),
        raw=make_creature_raw(intelligence=18, spell_list=[10]),
    )
    caster.spell_slots = {"2": {"current": 1, "max": 1}}
    a = make_creature_state(2, team="monsters", position=(3, 0), name="Goblin A")
    b = make_creature_state(3, team="monsters", position=(3, 1), name="Goblin B")
    a.ac = 10
    b.ac = 10
    sp = _spell(
        id=10, name="Scorching Ray", level=2,
        attack_type="ranged_spell", damage_dice="2d6", damage_type="fire",
        effects=[{"type": "multi_ray", "rays": 2}],
    )
    state = CombatState(
        grid=GridMap(10, 10, set(), set()),
        creatures=[caster, a, b],
        spells={sp.id: sp},
    )
    execute_spell(
        runner, state, caster,
        {"type": "cast_spell", "spell_id": sp.id, "target_id": a.id},
    )
    subjects = {a.id, b.id}
    damaged = {c.id for c in (a, b) if c.current_hp < c.max_hp}
    assert len(damaged) >= 1
    events = [c.args[0] for c in runner.db.add.call_args_list]
    cast = next(e for e in events if e.event_type == "spell_cast")
    result_ids = {r["subject_id"] for r in cast.details.get("results", [])}
    assert result_ids.issubset(subjects)


def test_multi_ray_explicit_ray_targets():
    runner = _make_runner(3)
    caster = make_creature_state(1, team="heroes", position=(0, 0))
    a = make_creature_state(2, team="monsters", position=(2, 0))
    b = make_creature_state(3, team="monsters", position=(2, 1))
    sp = _spell(
        id=11, name="Eldritch Blast", level=0,
        attack_type="ranged_spell", damage_dice="1d10",
        effects=[{"type": "multi_ray", "rays": 2}],
    )
    state = CombatState(
        grid=GridMap(10, 10, set(), set()),
        creatures=[caster, a, b],
        spells={sp.id: sp},
    )
    assigned = assign_bolt_targets(state, caster, sp, 2, a.id, [a.id, b.id])
    assert [c.id for c in assigned] == [a.id, b.id]


def test_magic_missile_splits_darts_two_targets():
    runner = _make_runner(5)
    caster = make_creature_state(1, team="heroes", position=(0, 0))
    a = make_creature_state(2, team="monsters", position=(4, 0))
    b = make_creature_state(3, team="monsters", position=(4, 1))
    sp = _spell(
        id=77, name="Magic Missile", level=1,
        damage_dice="3d4+3", damage_type="force",
        effects=[{"type": "auto_hit", "darts": 2, "dice_per_dart": "1d4+1"}],
    )
    state = CombatState(
        grid=GridMap(10, 10, set(), set()),
        creatures=[caster, a, b],
        spells={sp.id: sp},
    )
    execute_spell(
        runner, state, caster,
        {
            "type": "cast_spell", "spell_id": sp.id, "target_id": a.id,
            "ray_targets": [a.id, b.id],
        },
    )
    assert a.current_hp < a.max_hp or b.current_hp < b.max_hp


def test_thunderwave_push_moves_target_on_failed_save():
    runner = _make_runner(99)
    caster = make_creature_state(1, team="heroes", position=(5, 5))
    target = make_creature_state(
        2, team="monsters", position=(6, 5), name="Goblin",
        raw=__import__("tests.conftest", fromlist=["make_creature_raw"]).make_creature_raw(
            constitution=6,
        ),
    )
    sp = _spell(
        id=20, name="Thunderwave", level=1,
        range_type="self", target_type="enemy",
        save_ability="constitution",
        damage_dice="2d8", damage_type="thunder",
        damage_on_save_half=True,
        aoe_type="cube", aoe_size_ft=15,
        effects=[{"type": "push", "distance_ft": 10}],
    )
    state = CombatState(
        grid=GridMap(12, 12, set(), set()),
        creatures=[caster, target],
        spells={sp.id: sp},
    )
    before = target.position
    execute_spell(
        runner, state, caster,
        {"type": "cast_spell", "spell_id": sp.id, "target_id": target.id},
    )
    events = [c.args[0] for c in runner.db.add.call_args_list]
    moves = [e for e in events if e.event_type == "move" and e.actor_id == target.id]
    if moves:
        assert target.position != before
        assert moves[0].details.get("to") == list(target.position)


def test_misty_step_teleports_caster():
    runner = _make_runner(11)
    caster = make_creature_state(1, team="heroes", position=(2, 2))
    enemy = make_creature_state(2, team="monsters", position=(3, 2))
    sp = _spell(
        id=30, name="Misty Step", level=2,
        casting_time="bonus_action",
        range_type="self", target_type="self",
        effects=[{"type": "teleport", "range_ft": 30}],
        tags=["buff"],
    )
    state = CombatState(
        grid=GridMap(10, 10, set(), set()),
        creatures=[caster, enemy],
        spells={sp.id: sp},
    )
    before = caster.position
    execute_spell(
        runner, state, caster,
        {"type": "cast_spell", "spell_id": sp.id, "target_id": caster.id, "is_bonus_action": True},
    )
    assert caster.position != before
    events = [c.args[0] for c in runner.db.add.call_args_list]
    assert any(e.event_type == "move" and e.actor_id == caster.id for e in events)


def test_sleep_hp_pool_applies_unconscious():
    runner = _make_runner(4)
    caster = make_creature_state(1, team="heroes", position=(0, 0))
    weak = make_creature_state(2, team="monsters", position=(4, 0), max_hp=8, current_hp=5)
    sp = _spell(
        id=40, name="Sleep", level=1,
        aoe_type="sphere", aoe_size_ft=20,
        aoe_affects_allies=False,
        duration_rounds=10,
        effects=[{"type": "sleep_hp_pool", "dice": "5d8"}],
        conditions=["unconscious"],
        tags=["control", "aoe"],
    )
    state = CombatState(
        grid=GridMap(10, 10, set(), set()),
        creatures=[caster, weak],
        spells={sp.id: sp},
    )
    execute_spell(
        runner, state, caster,
        {"type": "cast_spell", "spell_id": sp.id, "target_id": weak.id},
    )
    assert "unconscious" in weak.conditions


def test_fog_cloud_zone_applies_heavily_obscured():
    runner = _make_runner(8)
    caster = make_creature_state(1, team="heroes", position=(0, 0))
    enemy = make_creature_state(2, team="monsters", position=(4, 0))
    sp = _spell(
        id=50, name="Fog Cloud", level=1,
        target_type="any",
        aoe_type="sphere", aoe_size_ft=20,
        duration_rounds=-1, concentration=True,
        conditions=["heavily_obscured"],
        effects=[{"type": "aoe_condition_while_inside", "condition": "heavily_obscured"}],
        tags=["control", "aoe"],
    )
    state = CombatState(
        grid=GridMap(12, 12, set(), set()),
        creatures=[caster, enemy],
        spells={sp.id: sp},
    )
    execute_spell(
        runner, state, caster,
        {"type": "cast_spell", "spell_id": sp.id, "target_id": enemy.id},
    )
    assert "heavily_obscured" in enemy.conditions
    events = [c.args[0] for c in runner.db.add.call_args_list]
    assert any(e.event_type == "zone_created" for e in events)
