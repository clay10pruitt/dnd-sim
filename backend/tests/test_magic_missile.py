"""Magic Missile auto_hit deals force damage without an attack roll."""
from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock

from engine.combat import CombatRunner, CombatState
from engine.dice import SeededRoller
from engine.grid import GridMap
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


def _magic_missile() -> SimpleNamespace:
    return SimpleNamespace(
        id=77,
        name="Magic Missile",
        level=1,
        school="evocation",
        casting_time="action",
        range_type="ranged",
        range_ft=120,
        target_type="enemy",
        attack_type=None,
        save_ability=None,
        damage_dice="3d4+3",
        damage_type="force",
        damage_on_save_half=False,
        add_spellcasting_mod_to_damage=False,
        secondary_damage_dice=None,
        secondary_damage_type=None,
        healing_dice=None,
        add_spellcasting_mod_to_heal=True,
        heal_aoe=False,
        aoe_type=None,
        aoe_size_ft=None,
        aoe_affects_allies=True,
        aoe_affects_enemies=True,
        duration_rounds=0,
        concentration=False,
        conditions=None,
        effects=[{"type": "auto_hit", "darts": 3, "dice_per_dart": "1d4+1"}],
        classes=["wizard"],
        tags=["damage"],
    )


def test_magic_missile_auto_deals_force_damage():
    runner = _make_runner(1)
    caster = make_creature_state(1, team="heroes", position=(0, 0))
    target = make_creature_state(2, team="monsters", position=(5, 0), max_hp=40)
    sp = _magic_missile()
    state = CombatState(
        grid=GridMap(10, 10, set(), set()),
        creatures=[caster, target],
        spells={sp.id: sp},
    )
    before = target.current_hp
    execute_spell(
        runner, state, caster,
        {"type": "cast_spell", "spell_id": sp.id, "target_id": target.id},
    )
    lost = before - target.current_hp
    assert lost > 0
    # 3×(1d4+1) → between 6 and 15
    assert 6 <= lost <= 15
    events = [c.args[0] for c in runner.db.add.call_args_list]
    cast = next(e for e in events if e.event_type == "spell_cast")
    assert cast.details["hit"] is True
    assert cast.details["auto_hit"] is True
    assert cast.details["damage"] == lost
    assert "auto-hit" in cast.description
    assert "force" in cast.description


def test_magic_missile_respects_force_immunity():
    runner = _make_runner(1)
    caster = make_creature_state(1, team="heroes", position=(0, 0))
    target = make_creature_state(
        2,
        team="monsters",
        position=(5, 0),
        max_hp=40,
        raw=make_creature_raw(damage_immunities=["force"]),
    )
    sp = _magic_missile()
    state = CombatState(
        grid=GridMap(10, 10, set(), set()),
        creatures=[caster, target],
        spells={sp.id: sp},
    )
    before = target.current_hp
    execute_spell(
        runner, state, caster,
        {"type": "cast_spell", "spell_id": sp.id, "target_id": target.id},
    )
    assert target.current_hp == before
    events = [c.args[0] for c in runner.db.add.call_args_list]
    cast = next(e for e in events if e.event_type == "spell_cast")
    assert cast.details["damage"] == 0
    assert "immune" in (cast.details.get("damage_breakdown") or "")
    assert "immune" in cast.description
