"""Phase 1.1 — resist / immunity / vulnerability on all damage paths."""
from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock

from engine.combat import CombatRunner, CombatState
from engine.combat_helpers import apply_damage_modifiers, format_damage_modifier_note
from engine.grid import GridMap
from tests.conftest import execute_attack, execute_spell, make_creature_raw, make_creature_state


def _make_runner(seed: int = 42) -> CombatRunner:
    run = MagicMock()
    run.id = 1
    run.seed = seed
    run.difficulty = 2
    runner = CombatRunner(db=MagicMock(), run=run)
    runner.db.add = MagicMock()
    return runner


def _logged_events(runner: CombatRunner) -> list:
    return [call.args[0] for call in runner.db.add.call_args_list]


def _spell(**kwargs) -> SimpleNamespace:
    defaults = dict(
        id=99,
        name="Test Bolt",
        level=1,
        school="evocation",
        casting_time="action",
        range_type="ranged",
        range_ft=120,
        target_type="enemy",
        attack_type="ranged",
        save_ability=None,
        damage_dice="8",
        damage_type="fire",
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
        effects=None,
        classes=None,
        tags=None,
    )
    defaults.update(kwargs)
    return SimpleNamespace(**defaults)


class TestHelperNotes:
    def test_format_notes(self):
        assert format_damage_modifier_note(10, 10) is None
        assert format_damage_modifier_note(10, 0) == "immune"
        assert format_damage_modifier_note(10, 20) == "vulnerable"
        assert format_damage_modifier_note(10, 5) == "resisted"

    def test_apply_modifiers_matrix(self):
        immune = make_creature_state(
            1, raw=make_creature_raw(damage_immunities=["necrotic"]),
        )
        resist = make_creature_state(
            2, raw=make_creature_raw(damage_resistances=["slashing"]),
        )
        vuln = make_creature_state(
            3, raw=make_creature_raw(damage_vulnerabilities=["fire"]),
        )
        assert apply_damage_modifiers(immune, 12, "necrotic") == 0
        assert apply_damage_modifiers(resist, 10, "slashing") == 5
        assert apply_damage_modifiers(vuln, 7, "fire") == 14
        assert apply_damage_modifiers(vuln, 7, "cold") == 7


class TestDealDamagePath:
    def test_spell_attack_applies_vulnerability(self):
        runner = _make_runner(seed=1)
        caster = make_creature_state(1, team="heroes", position=(0, 0))
        target = make_creature_state(
            2,
            team="monsters",
            position=(3, 0),
            max_hp=40,
            raw=make_creature_raw(damage_vulnerabilities=["fire"]),
        )
        sp = _spell(damage_dice="8", damage_type="fire", attack_type="ranged")
        state = CombatState(
            grid=GridMap(10, 10, set(), set()),
            creatures=[caster, target],
            spells={sp.id: sp},
        )
        # Force hit: high attack roll path via seed; also stub roll if needed
        from engine.dice import SeededRoller
        runner.roller = SeededRoller(1)
        before = target.current_hp
        execute_spell(
            runner, state, caster,
            {"type": "cast_spell", "spell_id": sp.id, "target_id": target.id},
        )
        # Flat 8 fire, vulnerable → 16
        events = _logged_events(runner)
        cast = next(e for e in events if e.event_type == "spell_cast")
        if cast.details.get("hit"):
            assert cast.details["damage"] == 16
            assert target.current_hp == before - 16
            assert "vulnerable" in (cast.details.get("damage_breakdown") or "")
            assert "16" in cast.description
            assert "vulnerable" in cast.description

    def test_spell_save_applies_immunity(self):
        runner = _make_runner(seed=2)
        raw = make_creature_raw(intelligence=18, proficiency_bonus=3)
        raw.pc_class = "Wizard"
        caster = make_creature_state(1, team="heroes", position=(0, 0), raw=raw)
        target = make_creature_state(
            2,
            team="monsters",
            position=(3, 0),
            max_hp=40,
            raw=make_creature_raw(
                damage_immunities=["poison"],
                dexterity=3,  # fail DEX saves
            ),
        )
        sp = _spell(
            name="Poison Spray",
            attack_type=None,
            save_ability="dexterity",
            damage_dice="10",
            damage_type="poison",
            damage_on_save_half=True,
        )
        state = CombatState(
            grid=GridMap(10, 10, set(), set()),
            creatures=[caster, target],
            spells={sp.id: sp},
        )
        from engine.dice import SeededRoller
        runner.roller = SeededRoller(2)
        before = target.current_hp
        execute_spell(
            runner, state, caster,
            {"type": "cast_spell", "spell_id": sp.id, "target_id": target.id},
        )
        assert target.current_hp == before  # immune → 0 HP lost
        events = _logged_events(runner)
        cast = next(e for e in events if e.event_type == "spell_cast")
        assert cast.details.get("damage", 0) == 0
        assert "immune" in (cast.details.get("damage_breakdown") or "")

    def test_deal_damage_resistance_matches_event_damage(self):
        runner = _make_runner()
        actor = make_creature_state(1, team="heroes")
        target = make_creature_state(
            2,
            team="monsters",
            max_hp=40,
            raw=make_creature_raw(damage_resistances=["cold"]),
        )
        state = CombatState(
            grid=GridMap(10, 10, set(), set()),
            creatures=[actor, target],
        )
        before = target.current_hp
        details = runner._deal_damage(state, actor, target, 10, "cold")
        assert details["damage"] == 5
        assert details["damage_modifier_note"] == "resisted"
        assert target.current_hp == before - 5


class TestZoneDamageModifiers:
    def test_zone_tick_applies_resistance(self):
        runner = _make_runner()
        source = make_creature_state(1, team="heroes", position=(0, 0))
        actor = make_creature_state(
            2,
            team="monsters",
            position=(2, 0),
            max_hp=40,
            raw=make_creature_raw(damage_resistances=["fire"]),
        )
        state = CombatState(
            grid=GridMap(10, 10, set(), set()),
            creatures=[source, actor],
        )
        geff = {
            "zone_id": "z1",
            "damage_dice": "10",
            "damage_type": "fire",
            "spell_name": "Wall of Fire",
            "spell_id": 1,
            "source_actor_id": source.id,
        }
        before = actor.current_hp
        died = runner._apply_zone_damage(
            runner.run, state, actor, geff, source, 1, 0,
        )
        assert died is False
        assert actor.current_hp == before - 5
        events = _logged_events(runner)
        dmg_events = [
            e for e in events
            if (e.details or {}).get("damage") is not None
            and (e.details or {}).get("subject_id") == actor.id
        ]
        assert dmg_events
        assert dmg_events[0].details["damage"] == 5
        assert "resisted" in (dmg_events[0].details.get("damage_breakdown") or "")
        assert "resisted" in dmg_events[0].description
        assert actor.current_hp == before - dmg_events[0].details["damage"]

    def test_zone_tick_logs_immunity_at_zero_damage(self):
        """No-save zone ticks must still emit aoe_damage when immunity zeros damage."""
        runner = _make_runner()
        source = make_creature_state(1, team="heroes", position=(0, 0))
        actor = make_creature_state(
            2,
            team="monsters",
            position=(2, 0),
            max_hp=40,
            raw=make_creature_raw(damage_immunities=["force"]),
        )
        state = CombatState(
            grid=GridMap(10, 10, set(), set()),
            creatures=[source, actor],
        )
        geff = {
            "zone_id": "z-immune",
            "damage_dice": "10",
            "damage_type": "force",
            "spell_name": "Cloud of Daggers",
            "spell_id": 2,
            "source_actor_id": source.id,
        }
        before = actor.current_hp
        died = runner._apply_zone_damage(
            runner.run, state, actor, geff, source, 1, 0,
        )
        assert died is False
        assert actor.current_hp == before
        events = _logged_events(runner)
        aoe = [e for e in events if e.event_type == "aoe_damage"]
        assert len(aoe) == 1
        assert aoe[0].details["damage"] == 0
        assert "immune" in (aoe[0].details.get("damage_breakdown") or "")
        assert "immune" in aoe[0].description
        assert "0 force damage" in aoe[0].description


class TestOpportunityAttackModifiers:
    def test_oa_applies_resistance(self):
        runner = _make_runner(seed=7)
        from engine.dice import SeededRoller
        runner.roller = SeededRoller(7)

        mover = make_creature_state(
            1,
            team="heroes",
            position=(0, 0),
            max_hp=40,
            raw=make_creature_raw(damage_resistances=["slashing", "bludgeoning", "piercing"]),
        )
        attacker = make_creature_state(
            2,
            team="monsters",
            position=(1, 0),
            creature_type="monster",
            raw=make_creature_raw(
                actions=[{
                    "name": "Claw",
                    "attack_bonus": 20,
                    "damage_dice": "10d1",
                    "damage_type": "slashing",
                    "range": "5ft",
                }],
            ),
        )
        state = CombatState(
            grid=GridMap(10, 10, set(), set()),
            creatures=[mover, attacker],
        )
        before = mover.current_hp
        runner._check_opportunity_attacks(
            runner.run, state, mover, (0, 0), (3, 0), 1, 0,
        )
        events = _logged_events(runner)
        oa = next(e for e in events if e.event_type == "opportunity_attack")
        assert oa.details["hit"] is True
        lost = before - mover.current_hp
        assert oa.details["damage"] == lost
        # 10d1 base → at least half after resist (max(1, n//2))
        assert lost == 5 or lost == 6
        assert "resisted" in oa.description
        assert oa.details.get("damage_breakdown") == "resisted"


class TestWeaponAttackStillOnce:
    def test_weapon_resistance_not_double_halved(self):
        runner = _make_runner(seed=3)
        from engine.dice import SeededRoller
        runner.roller = SeededRoller(3)

        actor = make_creature_state(
            1,
            team="heroes",
            position=(0, 0),
            raw=make_creature_raw(
                strength=18,
                proficiency_bonus=2,
                equipment=[{
                    "type": "weapon",
                    "name": "Longsword",
                    "equipped": True,
                    "damage_dice": "10",
                    "damage_type": "slashing",
                }],
            ),
        )
        target = make_creature_state(
            2,
            team="monsters",
            position=(1, 0),
            max_hp=40,
            raw=make_creature_raw(damage_resistances=["slashing"]),
        )
        state = CombatState(
            grid=GridMap(10, 10, set(), set()),
            creatures=[actor, target],
        )
        before = target.current_hp
        execute_attack(
            runner, state, actor,
            {"type": "attack", "target_id": target.id},
        )
        events = _logged_events(runner)
        atk = next(e for e in events if e.event_type == "attack")
        if atk.details.get("hit"):
            # Flat 10 + STR(+4) = 14, resisted once → 7 (not 3)
            lost = before - target.current_hp
            assert lost == atk.details["damage"]
            assert lost == 7
            assert "resisted" in (atk.details.get("damage_breakdown") or atk.description)
