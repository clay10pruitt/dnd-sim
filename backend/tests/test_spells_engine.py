"""
Engine-level spell resolution tests.
Tests CastSpellAction with the Spell-object-based engine (spell_id format),
and spell mechanic helpers (save DC, spellcasting mod, AoE geometry).
"""
from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock

from engine.combat import (
    SPELLCASTING_STATS,
    CombatRunner,
    CombatState,
)
from engine.grid import GridMap
from tests.conftest import execute_attack, execute_spell, make_creature_raw, make_creature_state

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_runner(seed: int = 42) -> CombatRunner:
    run = MagicMock()
    run.id = 1
    run.seed = seed
    run.difficulty = 2
    runner = CombatRunner(db=MagicMock(), run=run)
    runner.db.add = MagicMock()
    return runner


def _spell(
    id: int = 99,
    name: str = "Test Spell",
    level: int = 1,
    school: str = "evocation",
    casting_time: str = "action",
    range_type: str = "ranged",
    range_ft: int = 120,
    target_type: str = "enemy",
    attack_type: str | None = None,
    save_ability: str | None = None,
    damage_dice: str | None = None,
    damage_type: str | None = None,
    damage_on_save_half: bool = False,
    add_spellcasting_mod_to_damage: bool = False,
    secondary_damage_dice: str | None = None,
    secondary_damage_type: str | None = None,
    healing_dice: str | None = None,
    add_spellcasting_mod_to_heal: bool = True,
    heal_aoe: bool = False,
    aoe_type: str | None = None,
    aoe_size_ft: int | None = None,
    aoe_affects_allies: bool = True,
    aoe_affects_enemies: bool = True,
    duration_rounds: int = 0,
    concentration: bool = False,
    conditions: list | None = None,
    effects: list | None = None,
    classes: list | None = None,
    tags: list | None = None,
) -> SimpleNamespace:
    return SimpleNamespace(
        id=id, name=name, level=level, school=school, casting_time=casting_time,
        range_type=range_type, range_ft=range_ft, target_type=target_type,
        attack_type=attack_type, save_ability=save_ability,
        damage_dice=damage_dice, damage_type=damage_type,
        damage_on_save_half=damage_on_save_half,
        add_spellcasting_mod_to_damage=add_spellcasting_mod_to_damage,
        secondary_damage_dice=secondary_damage_dice,
        secondary_damage_type=secondary_damage_type,
        healing_dice=healing_dice, add_spellcasting_mod_to_heal=add_spellcasting_mod_to_heal,
        heal_aoe=heal_aoe, aoe_type=aoe_type, aoe_size_ft=aoe_size_ft,
        aoe_affects_allies=aoe_affects_allies, aoe_affects_enemies=aoe_affects_enemies,
        duration_rounds=duration_rounds, concentration=concentration,
        conditions=conditions, effects=effects, classes=classes, tags=tags,
    )


def _state_with_spell(sp, actor, *extras):
    grid = GridMap(10, 10, set(), set())
    creatures = [actor] + list(extras)
    return CombatState(grid=grid, creatures=creatures, spells={sp.id: sp})


# ---------------------------------------------------------------------------
# SPELLCASTING_STATS
# ---------------------------------------------------------------------------

class TestSpellcastingStats:
    def test_wizard_uses_intelligence(self):
        assert SPELLCASTING_STATS["wizard"] == "intelligence"

    def test_cleric_uses_wisdom(self):
        assert SPELLCASTING_STATS["cleric"] == "wisdom"

    def test_warlock_uses_charisma(self):
        assert SPELLCASTING_STATS["warlock"] == "charisma"


# ---------------------------------------------------------------------------
# Save DC and spellcasting mod helpers
# ---------------------------------------------------------------------------

class TestSpellcastingMod:
    def test_wizard_int_mod(self):
        # Intelligence 18 → modifier +4; prof_bonus 3 → DC 8+3+4=15
        raw = make_creature_raw(intelligence=18, proficiency_bonus=3)
        raw.pc_class = "Wizard"
        actor = make_creature_state(1, raw=raw)
        runner = _make_runner()
        dc = runner._spell_save_dc(actor)
        assert dc == 15

    def test_cleric_wis_mod(self):
        # Wisdom 16 → +3; prof 3 → DC 14
        raw = make_creature_raw(wisdom=16, proficiency_bonus=3)
        raw.pc_class = "Cleric"
        actor = make_creature_state(1, raw=raw)
        runner = _make_runner()
        dc = runner._spell_save_dc(actor)
        assert dc == 14

    def test_spell_attack_bonus(self):
        raw = make_creature_raw(intelligence=18, proficiency_bonus=3)
        raw.pc_class = "Wizard"
        actor = make_creature_state(1, raw=raw)
        runner = _make_runner()
        assert runner._spell_attack_bonus(actor) == 7  # 4 + 3


# ---------------------------------------------------------------------------
# _parse_spell_dice
# ---------------------------------------------------------------------------

class TestParseSpellDice:
    def test_simple_dice(self):
        assert CombatRunner._parse_spell_dice("8d6") == (8, 6, 0)

    def test_dice_with_positive_mod(self):
        assert CombatRunner._parse_spell_dice("3d4+3") == (3, 4, 3)

    def test_dice_with_negative_mod(self):
        assert CombatRunner._parse_spell_dice("1d6-1") == (1, 6, -1)

    def test_plain_number(self):
        assert CombatRunner._parse_spell_dice("70") == (1, 1, 70)

    def test_large_fixed(self):
        count, sides, mod = CombatRunner._parse_spell_dice("10d6+40")
        assert (count, sides, mod) == (10, 6, 40)


# ---------------------------------------------------------------------------
# Healing spell (spell_id path)
# ---------------------------------------------------------------------------

class TestHealingSpellEngine:
    def test_healing_restores_hp(self):
        sp = _spell(id=5, name="Cure Wounds", healing_dice="1d8",
                    target_type="ally", range_type="touch")
        raw = make_creature_raw(wisdom=18, proficiency_bonus=3)
        raw.pc_class = "Cleric"
        caster = make_creature_state(1, raw=raw, team="heroes")
        caster.spell_slots = {"1": {"current": 1}}
        target = make_creature_state(2, team="heroes", current_hp=10, max_hp=40)
        state = _state_with_spell(sp, caster, target)
        runner = _make_runner(seed=10)
        action = {"type": "cast_spell", "spell_id": 5, "target_id": 2}
        execute_spell(runner, state, caster, action, 1, 0)
        assert target.current_hp > 10
        assert target.current_hp <= 40

    def test_healing_capped_at_max(self):
        sp = _spell(id=5, name="Cure Wounds", healing_dice="1d8",
                    target_type="ally", add_spellcasting_mod_to_heal=False)
        caster = make_creature_state(1, team="heroes")
        caster.spell_slots = {"1": {"current": 1}}
        target = make_creature_state(2, team="heroes", current_hp=39, max_hp=40)
        state = _state_with_spell(sp, caster, target)
        runner = _make_runner(seed=99)
        action = {"type": "cast_spell", "spell_id": 5, "target_id": 2}
        execute_spell(runner, state, caster, action, 1, 0)
        assert target.current_hp == 40

    def test_healing_skipped_at_full_hp(self):
        sp = _spell(id=5, name="Cure Wounds", healing_dice="1d8",
                    target_type="ally", add_spellcasting_mod_to_heal=False)
        caster = make_creature_state(1, team="heroes")
        caster.spell_slots = {"1": {"current": 1}}
        target = make_creature_state(2, team="heroes", current_hp=40, max_hp=40)
        state = _state_with_spell(sp, caster, target)
        runner = _make_runner(seed=99)
        action = {"type": "cast_spell", "spell_id": 5, "target_id": 2}
        execute_spell(runner, state, caster, action, 1, 0)
        assert target.current_hp == 40
        spell_events = [
            call.args[0]
            for call in runner.db.add.call_args_list
            if call.args[0].event_type == "spell_cast"
        ]
        assert spell_events
        assert spell_events[-1].details.get("healing", 0) == 0

    def test_healing_ally_target(self):
        sp = _spell(id=20, name="Healing Word", healing_dice="1d4",
                    target_type="ally", casting_time="bonus_action", level=1,
                    range_type="ranged", range_ft=60)
        caster = make_creature_state(1, team="heroes", position=(0, 0))
        ally = make_creature_state(2, team="heroes", position=(3, 0), current_hp=10, max_hp=40)
        caster.spell_slots = {"1": {"current": 1}}
        state = _state_with_spell(sp, caster, ally)
        runner = _make_runner(seed=3)
        action = {"type": "cast_spell", "spell_id": 20, "target_id": 2, "is_bonus_action": True}
        execute_spell(runner, state, caster, action, 1, 0)
        assert ally.current_hp > 10

    def test_healing_rejects_enemy_target(self):
        sp = _spell(id=20, name="Healing Word", healing_dice="1d4",
                    target_type="ally", casting_time="bonus_action", level=1,
                    range_type="ranged", range_ft=60)
        caster = make_creature_state(1, team="heroes", position=(0, 0))
        enemy = make_creature_state(2, team="monsters", position=(3, 0), current_hp=10, max_hp=40)
        caster.spell_slots = {"1": {"current": 1}}
        state = _state_with_spell(sp, caster, enemy)
        runner = _make_runner(seed=3)
        action = {"type": "cast_spell", "spell_id": 20, "target_id": 2, "is_bonus_action": True}
        execute_spell(runner, state, caster, action, 1, 0)
        assert enemy.current_hp == 10

    def test_spell_slot_consumed(self):
        sp = _spell(id=5, name="Cure Wounds", healing_dice="1d8", level=1)
        caster = make_creature_state(1, team="heroes")
        caster.spell_slots = {"1": {"current": 2}}
        target = make_creature_state(2, team="heroes", current_hp=10, max_hp=40)
        state = _state_with_spell(sp, caster, target)
        runner = _make_runner()
        action = {"type": "cast_spell", "spell_id": 5, "target_id": 2}
        execute_spell(runner, state, caster, action, 1, 0)
        assert caster.spell_slots["1"]["current"] == 1
        spell_evt = next(
            call.args[0]
            for call in reversed(runner.db.add.call_args_list)
            if call.args[0].event_type == "spell_cast"
        )
        assert spell_evt.details["resource_delta"] == {"spell_slots": {"1": {"current": 1}}}


# ---------------------------------------------------------------------------
# Attack roll spells
# ---------------------------------------------------------------------------

class TestAttackRollSpells:
    def test_fire_bolt_can_hit_or_miss(self):
        sp = _spell(id=1, name="Fire Bolt", attack_type="ranged_spell",
                    damage_dice="2d10", damage_type="fire")
        raw = make_creature_raw(intelligence=18, proficiency_bonus=3)
        raw.pc_class = "Wizard"
        caster = make_creature_state(1, raw=raw, team="heroes")
        target = make_creature_state(2, team="monsters", position=(3, 0))
        target.ac = 15  # override after creation
        state = _state_with_spell(sp, caster, target)
        runner = _make_runner(seed=5)
        action = {"type": "cast_spell", "spell_id": 1, "target_id": 2}
        initial_hp = target.current_hp
        execute_spell(runner, state, caster, action, 1, 0)
        # Either hit or miss — HP should be same or lower, never higher
        assert target.current_hp <= initial_hp
        spell_evt = next(
            call.args[0]
            for call in reversed(runner.db.add.call_args_list)
            if call.args[0].event_type == "spell_cast"
        )
        assert spell_evt.details["spell_kind"] == "attack"
        assert "roll" in spell_evt.details
        assert "total" in spell_evt.details
        assert "attack_bonus" in spell_evt.details
        if spell_evt.details.get("hit") and spell_evt.details.get("damage"):
            assert "damage_rolls" in spell_evt.details
            assert "damage_breakdown" in spell_evt.details
            assert "d" in spell_evt.details["damage_breakdown"]

    def test_weapon_attack_log_includes_damage_breakdown(self):
        raw = make_creature_raw(strength=16, proficiency_bonus=2, equipment=[
            {"name": "Sword", "type": "weapon", "equipped": True, "damage_dice": "1d8"},
        ])
        actor = make_creature_state(1, raw=raw, team="heroes", position=(0, 0))
        target = make_creature_state(2, team="monsters", position=(1, 0))
        target.ac = 5
        grid = GridMap(10, 10, set(), set())
        state = CombatState(grid=grid, creatures=[actor, target])
        runner = _make_runner(seed=1)
        action = {
            "type": "attack",
            "target_id": 2,
            "attack": {"source": "weapon", "weapon": actor.raw.equipment[0]},
        }
        execute_attack(runner, state, actor, action, 1, 0)
        attack_evt = next(
            call.args[0]
            for call in reversed(runner.db.add.call_args_list)
            if call.args[0].event_type == "attack"
        )
        assert "d8" in attack_evt.description
        assert attack_evt.details.get("damage_rolls")

    def test_paralyzed_in_melee_is_auto_crit(self):
        sp = _spell(id=2, name="Vampiric Touch", attack_type="melee_spell",
                    damage_dice="3d6", damage_type="necrotic",
                    range_type="touch", concentration=True, duration_rounds=-1)
        raw = make_creature_raw(intelligence=18, proficiency_bonus=3)
        raw.pc_class = "Wizard"
        # Run 10 attempts; all must hit (auto-crit bypasses any AC for paralyzed)
        hits = 0
        for seed in range(1, 11):
            caster = make_creature_state(1, raw=raw, team="heroes", position=(0, 0))
            t = make_creature_state(2, team="monsters", position=(1, 0))
            t.ac = 30  # Impossibly high AC to prove auto-crit
            t.conditions.append("paralyzed")
            s = _state_with_spell(sp, caster, t)
            r = _make_runner(seed=seed)
            action = {"type": "cast_spell", "spell_id": 2, "target_id": 2}
            execute_spell(r, s, caster, action, 1, 0)
            if t.current_hp < t.max_hp:
                hits += 1
        assert hits == 10  # Paralyzed in melee = always crit (auto-hit)


# ---------------------------------------------------------------------------
# Saving throw spells
# ---------------------------------------------------------------------------

class TestSaveSpells:
    def test_save_spell_deals_damage(self):
        sp = _spell(id=3, name="Fireball", save_ability="dexterity",
                    damage_dice="8d6", damage_type="fire",
                    damage_on_save_half=True, aoe_type="sphere", aoe_size_ft=20)
        raw = make_creature_raw(intelligence=18, proficiency_bonus=3)
        raw.pc_class = "Wizard"
        caster = make_creature_state(1, raw=raw, team="heroes", position=(0, 0))
        target = make_creature_state(2, team="monsters", position=(3, 0))
        state = _state_with_spell(sp, caster, target)
        runner = _make_runner(seed=1)
        action = {"type": "cast_spell", "spell_id": 3, "target_id": 2}
        initial_hp = target.current_hp
        execute_spell(runner, state, caster, action, 1, 0)
        # Should always deal some damage (either full or half)
        assert target.current_hp < initial_hp

    def test_save_spell_logs_save_details(self):
        sp = _spell(id=30, name="Sacred Flame", save_ability="dexterity",
                    damage_dice="1d8", damage_type="radiant",
                    damage_on_save_half=False, target_type="enemy")
        raw = make_creature_raw(wisdom=18, proficiency_bonus=3)
        raw.pc_class = "Cleric"
        caster = make_creature_state(1, raw=raw, team="heroes", position=(0, 0))
        target = make_creature_state(2, team="monsters", position=(3, 0))
        state = _state_with_spell(sp, caster, target)
        runner = _make_runner(seed=4)
        action = {"type": "cast_spell", "spell_id": 30, "target_id": 2}
        execute_spell(runner, state, caster, action, 1, 0)
        save_evt = next(
            call.args[0]
            for call in reversed(runner.db.add.call_args_list)
            if call.args[0].event_type == "saving_throw"
        )
        assert save_evt.actor_id == 2
        assert save_evt.details["save_roll"] is not None
        assert save_evt.details["dc"] is not None
        assert "saved" in save_evt.details
        assert "DEX save" in save_evt.description or "dex" in save_evt.description.lower()

    def test_condition_applied_on_failed_save(self):
        # Low dexterity target (dex 6 → -2 mod) vs high DC wizard
        sp = _spell(id=4, name="Hold Person", save_ability="wisdom",
                    concentration=True, duration_rounds=-1, conditions=["paralyzed"])
        raw = make_creature_raw(intelligence=18, proficiency_bonus=3)
        raw.pc_class = "Wizard"
        # Target with very low WIS save
        target_raw = make_creature_raw(wisdom=6, proficiency_bonus=0)
        target_raw.saving_throw_proficiencies = []
        # Run multiple times to ensure we get at least one failure
        found_condition = False
        for seed in range(1, 50):
            t = make_creature_state(2, raw=target_raw, team="monsters")
            s = _state_with_spell(sp, make_creature_state(1, raw=raw, team="heroes"), t)
            s.creatures[0].spell_slots = {"2": {"current": 1}}
            r = _make_runner(seed=seed)
            action = {"type": "cast_spell", "spell_id": 4, "target_id": 2}
            execute_spell(r, s, s.creatures[0], action, 1, 0)
            if "paralyzed" in t.conditions:
                found_condition = True
                break
        assert found_condition, "Expected paralyzed to be applied on at least one failed save"


# ---------------------------------------------------------------------------
# AoE spells
# ---------------------------------------------------------------------------

class TestAoESpells:
    def test_aoe_hits_multiple_enemies(self):
        sp = _spell(id=5, name="Fireball", save_ability="dexterity",
                    damage_dice="8d6", damage_type="fire",
                    damage_on_save_half=True, aoe_type="sphere", aoe_size_ft=20,
                    aoe_affects_allies=True, aoe_affects_enemies=True)
        raw = make_creature_raw(intelligence=18, proficiency_bonus=3)
        raw.pc_class = "Wizard"
        caster = make_creature_state(1, raw=raw, team="heroes", position=(0, 0))
        enemy1 = make_creature_state(2, team="monsters", position=(3, 0))
        enemy2 = make_creature_state(3, team="monsters", position=(3, 1))
        enemy3 = make_creature_state(4, team="monsters", position=(10, 0))  # out of range
        state = CombatState(
            grid=GridMap(20, 20, set(), set()),
            creatures=[caster, enemy1, enemy2, enemy3],
            spells={sp.id: sp},
        )
        runner = _make_runner(seed=1)
        action = {"type": "cast_spell", "spell_id": 5, "target_id": 2}
        execute_spell(runner, state, caster, action, 1, 0)
        # enemy1 and enemy2 should take damage (within 4 cells of anchor at pos 3,0)
        assert enemy1.current_hp < enemy1.max_hp
        assert enemy2.current_hp < enemy2.max_hp
        # enemy3 at distance 10 should be unaffected (radius=4 cells)
        assert enemy3.current_hp == enemy3.max_hp

    def test_fireball_damages_caster_in_blast(self):
        """Point-origin AoE (Fireball) includes the caster when they are in the radius."""
        sp = _spell(id=5, name="Fireball", save_ability="dexterity",
                    damage_dice="8d6", damage_type="fire",
                    damage_on_save_half=True, aoe_type="sphere", aoe_size_ft=20,
                    range_type="ranged", range_ft=150,
                    aoe_affects_allies=True, aoe_affects_enemies=True)
        raw = make_creature_raw(intelligence=18, proficiency_bonus=3)
        raw.pc_class = "Wizard"
        caster = make_creature_state(1, raw=raw, team="heroes", position=(0, 0))
        enemy = make_creature_state(2, team="monsters", position=(2, 0))
        state = CombatState(
            grid=GridMap(20, 20, set(), set()),
            creatures=[caster, enemy],
            spells={sp.id: sp},
        )
        runner = _make_runner(seed=1)
        action = {
            "type": "cast_spell",
            "spell_id": 5,
            "target_id": 2,
            "aoe_origin": [0, 0],
        }
        execute_spell(runner, state, caster, action, 1, 0)
        assert caster.current_hp < caster.max_hp
        assert enemy.current_hp < enemy.max_hp

    def test_aoe_ally_exclusion(self):
        """Spirit Guardians (aoe_affects_allies=False) should not hit allies."""
        sp = _spell(id=6, name="Spirit Guardians", save_ability="wisdom",
                    damage_dice="3d8", damage_type="radiant",
                    damage_on_save_half=True, aoe_type="sphere", aoe_size_ft=15,
                    aoe_affects_allies=False, aoe_affects_enemies=True,
                    range_type="self", concentration=True, duration_rounds=-1)
        raw = make_creature_raw(wisdom=18, proficiency_bonus=3)
        raw.pc_class = "Cleric"
        caster = make_creature_state(1, raw=raw, team="heroes", position=(0, 0))
        ally = make_creature_state(2, team="heroes", position=(1, 0))
        enemy = make_creature_state(3, team="monsters", position=(2, 0))
        state = CombatState(
            grid=GridMap(10, 10, set(), set()),
            creatures=[caster, ally, enemy],
            spells={sp.id: sp},
        )
        runner = _make_runner(seed=1)
        action = {"type": "cast_spell", "spell_id": 6, "target_id": None}
        execute_spell(runner, state, caster, action, 1, 0)
        assert ally.current_hp == ally.max_hp  # Ally untouched

    def test_self_origin_aoe_does_not_hit_caster(self):
        """Thunderwave-style self-origin AoE should not damage the caster."""
        sp = _spell(
            id=7, name="Thunderwave", save_ability="constitution",
            damage_dice="2d8", damage_type="thunder",
            damage_on_save_half=True, aoe_type="cube", aoe_size_ft=15,
            range_type="self", aoe_affects_allies=True, aoe_affects_enemies=True,
        )
        raw = make_creature_raw(intelligence=18, proficiency_bonus=3)
        raw.pc_class = "Wizard"
        caster = make_creature_state(1, raw=raw, team="heroes", position=(0, 0))
        caster.current_hp = 5
        enemy = make_creature_state(2, team="monsters", position=(1, 0))
        state = CombatState(
            grid=GridMap(10, 10, set(), set()),
            creatures=[caster, enemy],
            spells={sp.id: sp},
        )
        runner = _make_runner(seed=1)
        action = {"type": "cast_spell", "spell_id": 7, "target_id": 2}
        execute_spell(runner, state, caster, action, 1, 0)
        assert caster.current_hp == 5
        assert enemy.current_hp < enemy.max_hp

    def test_multi_target_save_includes_per_target_rolls_in_log(self):
        sp = _spell(
            id=8, name="Fireball", save_ability="dexterity",
            damage_dice="8d6", damage_type="fire",
            damage_on_save_half=True, aoe_type="sphere", aoe_size_ft=20,
            aoe_affects_allies=True, aoe_affects_enemies=True,
        )
        raw = make_creature_raw(intelligence=18, proficiency_bonus=3)
        raw.pc_class = "Wizard"
        caster = make_creature_state(1, raw=raw, team="heroes", position=(0, 0))
        enemy1 = make_creature_state(2, team="monsters", position=(3, 0))
        enemy2 = make_creature_state(3, team="monsters", position=(3, 1))
        state = CombatState(
            grid=GridMap(20, 20, set(), set()),
            creatures=[caster, enemy1, enemy2],
            spells={sp.id: sp},
        )
        runner = _make_runner(seed=1)
        action = {"type": "cast_spell", "spell_id": 8, "target_id": 2}
        execute_spell(runner, state, caster, action, 1, 0)
        spell_events = [
            c.args[0] for c in runner.db.add.call_args_list
            if getattr(c.args[0], "event_type", None) == "spell_cast"
        ]
        save_events = [
            c.args[0] for c in runner.db.add.call_args_list
            if getattr(c.args[0], "event_type", None) == "saving_throw"
        ]
        assert spell_events, "expected a spell_cast event"
        assert ";" not in spell_events[-1].description
        assert len(save_events) == 3  # caster + two enemies in fireball blast
        assert all(e.details.get("save_roll") is not None for e in save_events)

    def test_aoe_occluded_by_blocking_object(self):
        """Fireball should not damage creatures behind a wall from the detonation point."""
        sp = _spell(
            id=9, name="Fireball", save_ability="dexterity",
            damage_dice="8d6", damage_type="fire",
            damage_on_save_half=True, aoe_type="sphere", aoe_size_ft=20,
            range_type="ranged", range_ft=150,
            aoe_affects_allies=True, aoe_affects_enemies=True,
        )
        raw = make_creature_raw(intelligence=18, proficiency_bonus=3)
        raw.pc_class = "Wizard"
        caster = make_creature_state(1, raw=raw, team="heroes", position=(0, 0))
        visible = make_creature_state(2, team="monsters", position=(2, 0))
        behind_wall = make_creature_state(3, team="monsters", position=(6, 0))
        state = CombatState(
            grid=GridMap(10, 10, {(4, 0)}, set()),
            creatures=[caster, visible, behind_wall],
            spells={sp.id: sp},
        )
        runner = _make_runner(seed=1)
        action = {
            "type": "cast_spell",
            "spell_id": 9,
            "target_id": 2,
            "aoe_origin": [2, 0],
        }
        execute_spell(runner, state, caster, action, 1, 2)
        assert visible.current_hp < visible.max_hp
        assert behind_wall.current_hp == behind_wall.max_hp


# ---------------------------------------------------------------------------
# Concentration
# ---------------------------------------------------------------------------

class TestConcentration:
    def test_casting_concentration_spell_sets_flag(self):
        sp = _spell(id=10, name="Hold Person", save_ability="wisdom",
                    concentration=True, duration_rounds=-1, conditions=["paralyzed"])
        raw = make_creature_raw(wisdom=18, proficiency_bonus=3)
        raw.pc_class = "Cleric"
        caster = make_creature_state(1, raw=raw, team="heroes")
        caster.spell_slots = {"2": {"current": 1}}
        target = make_creature_state(2, team="monsters")
        state = _state_with_spell(sp, caster, target)
        runner = _make_runner(seed=1)
        execute_spell(runner, state, caster, {"type": "cast_spell", "spell_id": 10, "target_id": 2}, round_num=1, turn_pos=0)
        assert caster.is_concentrating is True
        assert caster.concentrating_spell_id == 10
        assert "concentrating" in caster.conditions
        events = [c.args[0] for c in runner.db.add.call_args_list]
        spell_events = [e for e in events if e.event_type == "spell_cast"]
        assert spell_events[0].details.get("actor_conditions_added") == ["concentrating"]

    def test_break_concentration_clears_conditions(self):
        sp = _spell(id=10, name="Hold Person", concentration=True, duration_rounds=-1)
        caster = make_creature_state(1, team="heroes")
        caster.is_concentrating = True
        caster.concentrating_spell_id = 10
        caster.conditions.append("concentrating")
        target = make_creature_state(2, team="monsters")
        target.conditions.append("paralyzed")
        target.active_effects.append({
            "type": "condition",
            "condition": "paralyzed",
            "source_actor_id": 1,
            "spell_id": 10,
            "duration_rounds": -1,
            "concentration": True,
        })
        state = _state_with_spell(sp, caster, target)
        runner = _make_runner()
        runner._break_concentration(state, caster)
        assert not caster.is_concentrating
        assert "concentrating" not in caster.conditions
        assert "paralyzed" not in target.conditions

    def test_concentration_break_removes_concentrating_condition(self):
        runner = _make_runner()
        runner._log_concentration_break(
            runner.run,
            round_num=1,
            turn_pos=0,
            info={"subject_id": 1, "subject_name": "Wizard", "dc": 10, "roll": 5},
        )
        events = [c.args[0] for c in runner.db.add.call_args_list]
        conc = next(e for e in events if e.event_type == "concentration_break")
        assert conc.details.get("actor_conditions_removed") == ["concentrating"]

    def test_concentration_break_logged_after_spell_cast(self):
        sp = _spell(
            id=11, name="Fire Bolt", attack_type="ranged", range_type="ranged",
            range_ft=120, damage_dice="1d10", damage_type="fire",
        )
        raw = make_creature_raw(intelligence=18, proficiency_bonus=3, constitution=6)
        raw.pc_class = "Wizard"
        caster = make_creature_state(1, raw=raw, team="heroes", position=(0, 0))
        target = make_creature_state(2, team="monsters", position=(3, 0))
        target.is_concentrating = True
        target.raw.constitution = 6
        state = _state_with_spell(sp, caster, target)
        runner = _make_runner(seed=99)
        execute_spell(
            runner, state, caster,
            {"type": "cast_spell", "spell_id": 11, "target_id": 2},
            round_num=1, turn_pos=3,
        )
        events = [c.args[0] for c in runner.db.add.call_args_list]
        spell_events = [e for e in events if e.event_type == "spell_cast"]
        conc_events = [e for e in events if e.event_type == "concentration_break"]
        assert spell_events, "expected spell_cast"
        if conc_events:
            spell_idx = events.index(spell_events[0])
            conc_idx = events.index(conc_events[0])
            assert spell_idx < conc_idx
            assert conc_events[0].turn_order == 3


# ---------------------------------------------------------------------------
# Bonus-action spells
# ---------------------------------------------------------------------------

class TestBonusActionSpells:
    def test_bonus_action_spell_uses_bonus_action(self):
        sp = _spell(id=20, name="Healing Word", healing_dice="1d4",
                    target_type="ally", casting_time="bonus_action", level=1)
        raw = make_creature_raw(wisdom=16, proficiency_bonus=3)
        raw.pc_class = "Cleric"
        caster = make_creature_state(1, raw=raw, team="heroes")
        caster.action_used = False
        caster.bonus_action_used = False
        caster.spell_slots = {"1": {"current": 1}}
        target = make_creature_state(2, team="heroes", current_hp=10, max_hp=40)
        state = _state_with_spell(sp, caster, target)
        runner = _make_runner(seed=1)
        action = {"type": "cast_spell", "spell_id": 20, "target_id": 2, "is_bonus_action": True}
        execute_spell(runner, state, caster, action, 1, 0)
        assert caster.bonus_action_used is True
        assert caster.action_used is False  # regular action NOT consumed
        assert target.current_hp > 10

    def test_bonus_action_blocked_if_already_used(self):
        sp = _spell(id=20, name="Healing Word", healing_dice="1d4",
                    target_type="ally", casting_time="bonus_action", level=1)
        caster = make_creature_state(1, team="heroes")
        caster.bonus_action_used = True
        caster.spell_slots = {"1": {"current": 1}}
        target = make_creature_state(2, team="heroes", current_hp=10, max_hp=40)
        state = _state_with_spell(sp, caster, target)
        runner = _make_runner()
        action = {"type": "cast_spell", "spell_id": 20, "target_id": 2, "is_bonus_action": True}
        execute_spell(runner, state, caster, action, 1, 0)
        assert target.current_hp == 10  # No healing applied


# ---------------------------------------------------------------------------
# AoE geometry helpers (grid)
# ---------------------------------------------------------------------------

class TestGridAoEHelpers:
    def test_cells_in_sphere(self):
        grid = GridMap(10, 10, set(), set())
        cells = grid.cells_in_sphere((5, 5), 2)
        assert (5, 5) in cells  # origin
        assert (7, 7) in cells  # corner at distance 2
        assert (5, 3) in cells  # directly above at distance 2
        # Distance 3 from origin should not be in radius 2
        assert (5, 8) not in cells

    def test_cells_in_sphere_edge(self):
        grid = GridMap(10, 10, set(), set())
        cells = grid.cells_in_sphere((0, 0), 2)
        # Should not include out-of-bounds
        assert all(0 <= x < 10 and 0 <= y < 10 for x, y in cells)

    def test_cells_in_line_direction(self):
        grid = GridMap(20, 20, set(), set())
        cells = grid.cells_in_line((0, 5), (1, 0), 4)  # rightward line
        assert (2, 5) in cells  # along the line
        assert (4, 5) in cells

    def test_cells_in_cone_forward(self):
        grid = GridMap(20, 20, set(), set())
        cells = grid.cells_in_cone((5, 5), (1, 0), 3)  # rightward cone
        assert (7, 5) in cells   # straight ahead
        assert (6, 4) in cells   # diagonal in cone
        # Cells behind the caster should not be in cone
        assert (4, 5) not in cells
