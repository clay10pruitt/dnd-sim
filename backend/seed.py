"""
Seed script: inserts default encounters into the database.

Run from the backend/ directory with the venv active:
    python seed.py
    python seed.py --reset   # drop all tables and re-seed

Creates:
  - ~75 PHB 2024 Spells (levels 0-6, combat-meaningful)
  - 4 tiered parties (same heroes at levels 1, 5, 9, 13)
  - Monster templates: Goblins, Pirates, Giant Crocodile, Cultists, Mummy Lord
  - Damage Modifiers Lab templates (Lab Caster + Ember/Ashen dummies)
  - 5 Maps (Open Field, Dungeon Corridors, Castle Gate, Chaotic Cavern, Lab Floor)
  - Encounters: Tier I–IV, Class Roster Test, Damage Modifiers Lab
"""
import argparse
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))

from database import Base, SessionLocal, engine
from models.creature import Creature
from models.encounter import Encounter, EncounterCreature
from models.map import Map, MapObject, TerrainCell
from models.spell import Spell

Base.metadata.create_all(bind=engine)

# ---------------------------------------------------------------------------
# Spell catalogue — 2024 PHB (combat-meaningful spells only, levels 0-6)
# ---------------------------------------------------------------------------

SPELL_CATALOGUE: list[dict] = [
    # ── Cantrips ────────────────────────────────────────────────────────────
    {
        "name": "Fire Bolt",
        "level": 0, "school": "evocation", "casting_time": "action",
        "range_type": "ranged", "range_ft": 120, "target_type": "enemy",
        "attack_type": "ranged_spell",
        "damage_dice": "2d10", "damage_type": "fire",
        "classes": ["wizard", "sorcerer", "artificer"],
        "tags": ["damage"],
        "description": "Hurl a mote of fire at a creature or object. On a hit, 2d10 fire damage.",
    },
    {
        "name": "Eldritch Blast",
        "level": 0, "school": "evocation", "casting_time": "action",
        "range_type": "ranged", "range_ft": 120, "target_type": "enemy",
        "attack_type": "ranged_spell",
        "damage_dice": "1d10", "damage_type": "force",
        "effects": [{"type": "multi_ray", "rays": 2}],
        "classes": ["warlock"],
        "tags": ["damage"],
        "description": "A beam of crackling energy streaks toward a creature. At level 5 this fires 2 beams.",
    },
    {
        "name": "Sacred Flame",
        "level": 0, "school": "evocation", "casting_time": "action",
        "range_type": "ranged", "range_ft": 60, "target_type": "enemy",
        "save_ability": "dexterity",
        "damage_dice": "1d8", "damage_type": "radiant",
        "damage_on_save_half": False,
        "classes": ["cleric"],
        "tags": ["damage"],
        "description": "Flame-like radiance descends. Target makes a DEX save or takes 1d8 radiant (no cover benefit).",
    },
    {
        "name": "Ray of Frost",
        "level": 0, "school": "evocation", "casting_time": "action",
        "range_type": "ranged", "range_ft": 60, "target_type": "enemy",
        "attack_type": "ranged_spell",
        "damage_dice": "1d8", "damage_type": "cold",
        "effects": [{"type": "speed_reduction_ft", "amount": 10, "expires": "source_turn_start"}],
        "classes": ["wizard", "sorcerer", "artificer"],
        "tags": ["damage", "debuff"],
        "description": "A frigid beam of blue-white light. On a hit, 1d8 cold and speed -10ft until start of your next turn.",
    },
    {
        "name": "Chill Touch",
        "level": 0, "school": "necromancy", "casting_time": "action",
        "range_type": "ranged", "range_ft": 120, "target_type": "enemy",
        "attack_type": "ranged_spell",
        "damage_dice": "1d10", "damage_type": "necrotic",
        "effects": [{"type": "prevent_healing", "expires": "source_turn_start"}],
        "classes": ["wizard", "sorcerer", "warlock", "cleric"],
        "tags": ["damage", "debuff"],
        "description": "On a hit, 1d10 necrotic damage and the target can't regain HP until the start of your next turn.",
    },
    {
        "name": "Toll the Dead",
        "level": 0, "school": "necromancy", "casting_time": "action",
        "range_type": "ranged", "range_ft": 60, "target_type": "enemy",
        "save_ability": "wisdom",
        "damage_dice": "1d8", "damage_type": "necrotic",
        "damage_on_save_half": False,
        "effects": [{"type": "empowered_if_wounded", "wounded_dice": "1d12"}],
        "classes": ["cleric", "warlock", "wizard"],
        "tags": ["damage"],
        "description": "WIS save or 1d8 necrotic (1d12 if the target is missing HP).",
    },
    {
        "name": "Shocking Grasp",
        "level": 0, "school": "evocation", "casting_time": "action",
        "range_type": "touch", "target_type": "enemy",
        "attack_type": "melee_spell",
        "damage_dice": "1d8", "damage_type": "lightning",
        "effects": [{"type": "prevent_reaction", "expires": "source_turn_start"}],
        "classes": ["wizard", "sorcerer", "artificer"],
        "tags": ["damage", "debuff"],
        "description": "On a hit, 1d8 lightning and the target can't take reactions until the start of your next turn.",
    },
    {
        "name": "Vicious Mockery",
        "level": 0, "school": "enchantment", "casting_time": "action",
        "range_type": "ranged", "range_ft": 60, "target_type": "enemy",
        "save_ability": "wisdom",
        "damage_dice": "1d4", "damage_type": "psychic",
        "damage_on_save_half": False,
        "effects": [{"type": "disadvantage_on_next_attack", "expires": "source_turn_start"}],
        "classes": ["bard"],
        "tags": ["damage", "debuff"],
        "description": "WIS save or 1d4 psychic and disadvantage on the next attack roll before start of your next turn.",
    },
    {
        "name": "Poison Spray",
        "level": 0, "school": "conjuration", "casting_time": "action",
        "range_type": "ranged", "range_ft": 10, "target_type": "enemy",
        "save_ability": "constitution",
        "damage_dice": "1d12", "damage_type": "poison",
        "damage_on_save_half": False,
        "classes": ["wizard", "druid", "sorcerer", "warlock", "artificer"],
        "tags": ["damage"],
        "description": "CON save or 1d12 poison damage.",
    },
    {
        "name": "Mind Sliver",
        "level": 0, "school": "enchantment", "casting_time": "action",
        "range_type": "ranged", "range_ft": 60, "target_type": "enemy",
        "save_ability": "intelligence",
        "damage_dice": "1d6", "damage_type": "psychic",
        "damage_on_save_half": False,
        "effects": [{"type": "save_penalty_die", "sides": 4, "expires": "source_turn_start"}],
        "classes": ["wizard", "sorcerer", "warlock"],
        "tags": ["damage", "debuff"],
        "description": "INT save or 1d6 psychic and -1d4 to the target's next saving throw.",
    },
    {
        "name": "Thunderclap",
        "level": 0, "school": "evocation", "casting_time": "action",
        "range_type": "self", "target_type": "enemy",
        "save_ability": "constitution",
        "damage_dice": "1d6", "damage_type": "thunder",
        "damage_on_save_half": False,
        "aoe_type": "sphere", "aoe_size_ft": 5,
        "aoe_affects_allies": False, "aoe_affects_enemies": True,
        "classes": ["wizard", "sorcerer", "warlock", "bard", "druid", "ranger", "artificer"],
        "tags": ["damage", "aoe"],
        "description": "CON save within 5ft or 1d6 thunder damage.",
    },
    {
        "name": "Acid Splash",
        "level": 0, "school": "evocation", "casting_time": "action",
        "range_type": "ranged", "range_ft": 60, "target_type": "enemy",
        "save_ability": "dexterity",
        "damage_dice": "1d6", "damage_type": "acid",
        "damage_on_save_half": False,
        "classes": ["wizard", "sorcerer", "artificer"],
        "tags": ["damage"],
        "description": "DEX save or 1d6 acid damage. Can target two adjacent creatures.",
    },

    # ── Level 1 ─────────────────────────────────────────────────────────────
    {
        "name": "Magic Missile",
        "level": 1, "school": "evocation", "casting_time": "action",
        "range_type": "ranged", "range_ft": 120, "target_type": "enemy",
        "damage_dice": "3d4+3", "damage_type": "force",
        "effects": [{"type": "auto_hit", "darts": 3, "dice_per_dart": "1d4+1"}],
        "classes": ["wizard", "sorcerer"],
        "tags": ["damage"],
        "description": "Three darts, each dealing 1d4+1 force, that hit automatically.",
    },
    {
        "name": "Burning Hands",
        "level": 1, "school": "evocation", "casting_time": "action",
        "range_type": "self", "target_type": "enemy",
        "save_ability": "dexterity",
        "damage_dice": "3d6", "damage_type": "fire",
        "damage_on_save_half": True,
        "aoe_type": "cone", "aoe_size_ft": 15,
        "aoe_affects_allies": False, "aoe_affects_enemies": True,
        "classes": ["wizard", "sorcerer"],
        "tags": ["damage", "aoe"],
        "description": "Each creature in a 15ft cone makes a DEX save or takes 3d6 fire (half on success).",
    },
    {
        "name": "Thunderwave",
        "level": 1, "school": "evocation", "casting_time": "action",
        "range_type": "self", "target_type": "enemy",
        "save_ability": "constitution",
        "damage_dice": "2d8", "damage_type": "thunder",
        "damage_on_save_half": True,
        "aoe_type": "cube", "aoe_size_ft": 15,
        "aoe_affects_allies": True, "aoe_affects_enemies": True,
        "effects": [{"type": "push", "distance_ft": 10}],
        "classes": ["wizard", "sorcerer", "bard", "cleric", "druid", "paladin", "ranger", "warlock"],
        "tags": ["damage", "aoe"],
        "description": "15ft cube CON save or 2d8 thunder and pushed 10ft (half damage on success).",
    },
    {
        "name": "Chromatic Orb",
        "level": 1, "school": "evocation", "casting_time": "action",
        "range_type": "ranged", "range_ft": 90, "target_type": "enemy",
        "attack_type": "ranged_spell",
        "damage_dice": "3d8", "damage_type": "fire",
        "classes": ["wizard", "sorcerer"],
        "tags": ["damage"],
        "description": "A 4-inch sphere of fire (or other element). Ranged spell attack for 3d8 damage.",
    },
    {
        "name": "Ray of Sickness",
        "level": 1, "school": "necromancy", "casting_time": "action",
        "range_type": "ranged", "range_ft": 60, "target_type": "enemy",
        "attack_type": "ranged_spell",
        "damage_dice": "2d8", "damage_type": "poison",
        "conditions": ["poisoned"],
        "classes": ["wizard", "sorcerer"],
        "tags": ["damage", "debuff"],
        "description": "Ranged spell attack for 2d8 poison. On a hit the target is Poisoned until end of your next turn.",
    },
    {
        "name": "Guiding Bolt",
        "level": 1, "school": "evocation", "casting_time": "action",
        "range_type": "ranged", "range_ft": 120, "target_type": "enemy",
        "attack_type": "ranged_spell",
        "damage_dice": "4d6", "damage_type": "radiant",
        "effects": [{"type": "grant_advantage_attacks_against", "duration_rounds": 1}],
        "classes": ["cleric"],
        "tags": ["damage", "debuff"],
        "description": "4d6 radiant on a hit. The next attack roll against the target before end of your next turn has advantage.",
    },
    {
        "name": "Inflict Wounds",
        "level": 1, "school": "necromancy", "casting_time": "action",
        "range_type": "touch", "target_type": "enemy",
        "attack_type": "melee_spell",
        "damage_dice": "3d10", "damage_type": "necrotic",
        "classes": ["cleric"],
        "tags": ["damage"],
        "description": "Melee spell attack for 3d10 necrotic damage.",
    },
    {
        "name": "Cure Wounds",
        "level": 1, "school": "abjuration", "casting_time": "action",
        "range_type": "touch", "target_type": "ally",
        "healing_dice": "1d8", "add_spellcasting_mod_to_heal": True,
        "classes": ["cleric", "druid", "bard", "paladin", "ranger", "artificer"],
        "tags": ["healing"],
        "description": "Restore 1d8 + spellcasting modifier HP to a creature you touch.",
    },
    {
        "name": "Healing Word",
        "level": 1, "school": "abjuration", "casting_time": "bonus_action",
        "range_type": "ranged", "range_ft": 60, "target_type": "ally",
        "healing_dice": "1d4", "add_spellcasting_mod_to_heal": True,
        "classes": ["cleric", "druid", "bard"],
        "tags": ["healing"],
        "description": "Restore 1d4 + spellcasting modifier HP (bonus action, 60ft range).",
    },
    {
        "name": "Bane",
        "level": 1, "school": "enchantment", "casting_time": "action",
        "range_type": "ranged", "range_ft": 30, "target_type": "enemy",
        "save_ability": "charisma",
        "duration_rounds": -1, "concentration": True,
        "effects": [{"type": "bane_die", "sides": 4, "max_targets": 3}],
        "aoe_type": "sphere", "aoe_size_ft": 30,
        "aoe_affects_allies": False, "aoe_affects_enemies": True,
        "classes": ["cleric", "bard", "warlock", "paladin"],
        "tags": ["debuff", "control"],
        "description": "Up to 3 creatures CHA save or subtract 1d4 from attack rolls and saves (concentration).",
    },
    {
        "name": "Bless",
        "level": 1, "school": "enchantment", "casting_time": "action",
        "range_type": "ranged", "range_ft": 30, "target_type": "ally",
        "duration_rounds": -1, "concentration": True,
        "effects": [{"type": "bless_die", "sides": 4, "max_targets": 3}],
        "aoe_type": "sphere", "aoe_size_ft": 30,
        "aoe_affects_allies": True, "aoe_affects_enemies": False,
        "classes": ["cleric", "paladin", "bard"],
        "tags": ["buff"],
        "description": "Up to 3 allies add 1d4 to attack rolls and saving throws (concentration).",
    },
    {
        "name": "Faerie Fire",
        "level": 1, "school": "evocation", "casting_time": "action",
        "range_type": "ranged", "range_ft": 60, "target_type": "enemy",
        "save_ability": "dexterity",
        "aoe_type": "cube", "aoe_size_ft": 20,
        "aoe_affects_allies": True, "aoe_affects_enemies": True,
        "duration_rounds": -1, "concentration": True,
        "effects": [{"type": "grant_advantage_attacks_against", "duration_rounds": -1}],
        "classes": ["druid", "bard"],
        "tags": ["control", "debuff", "aoe"],
        "description": "20ft cube DEX save or outlined in light — attacks against them have advantage (concentration).",
    },
    {
        "name": "Shield",
        "level": 1, "school": "abjuration", "casting_time": "reaction",
        "range_type": "self", "target_type": "self",
        "duration_rounds": 1,
        "effects": [{"type": "ac_bonus", "amount": 5, "expires": "source_turn_start"}],
        "classes": ["wizard", "sorcerer"],
        "tags": ["buff"],
        "description": "Reaction: +5 AC until start of your next turn. Requires reaction system (not yet active).",
    },
    {
        "name": "Witch Bolt",
        "level": 1, "school": "evocation", "casting_time": "action",
        "range_type": "ranged", "range_ft": 30, "target_type": "enemy",
        "attack_type": "ranged_spell",
        "damage_dice": "1d12", "damage_type": "lightning",
        "duration_rounds": -1, "concentration": True,
        "effects": [{"type": "ongoing_damage", "dice": "1d12", "damage_type": "lightning", "trigger": "caster_action"}],
        "classes": ["wizard", "sorcerer", "warlock"],
        "tags": ["damage"],
        "description": "1d12 lightning on a hit. On subsequent turns, use action to deal 1d12 lightning automatically.",
    },
    {
        "name": "Sleep",
        "level": 1, "school": "enchantment", "casting_time": "action",
        "range_type": "ranged", "range_ft": 90, "target_type": "enemy",
        "aoe_type": "sphere", "aoe_size_ft": 20,
        "aoe_affects_allies": False, "aoe_affects_enemies": True,
        "duration_rounds": 10,
        "effects": [{"type": "sleep_hp_pool", "dice": "5d8"}],
        "conditions": ["unconscious"],
        "classes": ["wizard", "sorcerer", "bard", "druid"],
        "tags": ["control", "aoe"],
        "description": "Roll 5d8; creatures with HP ≤ that total fall unconscious (lowest HP first), starting with unconscious ones.",
    },
    {
        "name": "Fog Cloud",
        "level": 1, "school": "conjuration", "casting_time": "action",
        "range_type": "ranged", "range_ft": 120, "target_type": "any",
        "aoe_type": "sphere", "aoe_size_ft": 20,
        "aoe_affects_allies": True, "aoe_affects_enemies": True,
        "duration_rounds": -1, "concentration": True,
        "conditions": ["heavily_obscured"],
        "effects": [{"type": "aoe_condition_while_inside", "condition": "heavily_obscured"}],
        "classes": ["wizard", "sorcerer", "druid", "ranger"],
        "tags": ["control", "aoe"],
        "description": "20ft radius sphere of fog. All creatures within are heavily obscured (concentration).",
    },
    {
        "name": "Entangle",
        "level": 1, "school": "conjuration", "casting_time": "action",
        "range_type": "ranged", "range_ft": 90, "target_type": "enemy",
        "save_ability": "strength",
        "aoe_type": "sphere", "aoe_size_ft": 20,
        "aoe_affects_allies": False, "aoe_affects_enemies": True,
        "duration_rounds": -1, "concentration": True,
        "conditions": ["restrained"],
        "classes": ["druid", "ranger"],
        "tags": ["control", "aoe"],
        "description": "20ft square STR save or Restrained by writhing plants (concentration). Repeat save each turn.",
    },

    # ── Level 2 ─────────────────────────────────────────────────────────────
    {
        "name": "Scorching Ray",
        "level": 2, "school": "evocation", "casting_time": "action",
        "range_type": "ranged", "range_ft": 120, "target_type": "enemy",
        "attack_type": "ranged_spell",
        "damage_dice": "2d6", "damage_type": "fire",
        "effects": [{"type": "multi_ray", "rays": 3}],
        "classes": ["wizard", "sorcerer"],
        "tags": ["damage"],
        "description": "Three ranged spell attack rays each dealing 2d6 fire damage.",
    },
    {
        "name": "Hold Person",
        "level": 2, "school": "enchantment", "casting_time": "action",
        "range_type": "ranged", "range_ft": 60, "target_type": "enemy",
        "save_ability": "wisdom",
        "duration_rounds": -1, "concentration": True,
        "conditions": ["paralyzed"],
        "classes": ["wizard", "cleric", "druid", "bard", "warlock", "paladin", "ranger", "sorcerer"],
        "tags": ["control"],
        "description": "WIS save or Paralyzed. Repeat save at end of each turn (concentration).",
    },
    {
        "name": "Blindness/Deafness",
        "level": 2, "school": "necromancy", "casting_time": "action",
        "range_type": "ranged", "range_ft": 30, "target_type": "enemy",
        "save_ability": "constitution",
        "duration_rounds": 10,
        "conditions": ["blinded"],
        "classes": ["wizard", "cleric", "bard", "sorcerer"],
        "tags": ["control", "debuff"],
        "description": "CON save or Blinded (or Deafened) for 1 minute. Repeat save at end of each turn.",
    },
    {
        "name": "Shatter",
        "level": 2, "school": "evocation", "casting_time": "action",
        "range_type": "ranged", "range_ft": 60, "target_type": "enemy",
        "save_ability": "constitution",
        "damage_dice": "3d8", "damage_type": "thunder",
        "damage_on_save_half": True,
        "aoe_type": "sphere", "aoe_size_ft": 10,
        "aoe_affects_allies": True, "aoe_affects_enemies": True,
        "classes": ["wizard", "sorcerer", "bard", "warlock"],
        "tags": ["damage", "aoe"],
        "description": "10ft sphere CON save or 3d8 thunder (half on success).",
    },
    {
        "name": "Spiritual Weapon",
        "level": 2, "school": "evocation", "casting_time": "bonus_action",
        "range_type": "ranged", "range_ft": 60, "target_type": "enemy",
        "attack_type": "melee_spell",
        "damage_dice": "1d8", "damage_type": "force",
        "add_spellcasting_mod_to_damage": True,
        "duration_rounds": 10,
        "classes": ["cleric", "paladin"],
        "tags": ["damage"],
        "description": "Bonus action summon. Melee spell attack (bonus action each turn) for 1d8 + spellcasting mod force.",
    },
    {
        "name": "Web",
        "level": 2, "school": "conjuration", "casting_time": "action",
        "range_type": "ranged", "range_ft": 60, "target_type": "enemy",
        "save_ability": "dexterity",
        "aoe_type": "cube", "aoe_size_ft": 20,
        "aoe_affects_allies": True, "aoe_affects_enemies": True,
        "duration_rounds": -1, "concentration": True,
        "conditions": ["restrained"],
        "classes": ["wizard", "sorcerer", "artificer"],
        "tags": ["control", "aoe"],
        "description": "20ft cube DEX save or Restrained by webs (concentration). STR check to escape.",
    },
    {
        "name": "Misty Step",
        "level": 2, "school": "conjuration", "casting_time": "bonus_action",
        "range_type": "self", "target_type": "self",
        "effects": [{"type": "teleport", "range_ft": 30}],
        "classes": ["wizard", "sorcerer", "warlock", "paladin"],
        "tags": ["buff"],
        "description": "Teleport up to 30ft to an unoccupied space you can see.",
    },
    {
        "name": "Cloud of Daggers",
        "level": 2, "school": "conjuration", "casting_time": "action",
        "range_type": "ranged", "range_ft": 60, "target_type": "any",
        "damage_dice": "4d4", "damage_type": "slashing",
        "aoe_type": "cube", "aoe_size_ft": 5,
        "aoe_affects_allies": True, "aoe_affects_enemies": True,
        "duration_rounds": -1, "concentration": True,
        "effects": [{"type": "aoe_damage_on_enter_or_start"}],
        "classes": ["wizard", "sorcerer", "bard", "warlock"],
        "tags": ["damage", "aoe", "control"],
        "description": "5ft cube of spinning daggers. Any creature entering or starting its turn there takes 4d4 slashing.",
    },
    {
        "name": "Ray of Enfeeblement",
        "level": 2, "school": "necromancy", "casting_time": "action",
        "range_type": "ranged", "range_ft": 60, "target_type": "enemy",
        "attack_type": "ranged_spell",
        "save_ability": "constitution",
        "duration_rounds": -1, "concentration": True,
        "effects": [{"type": "disadvantage_on_str_attacks"}],
        "classes": ["wizard", "warlock"],
        "tags": ["debuff", "control"],
        "description": "Ranged spell attack. On a hit, CON save or target has disadvantage on STR-based attacks.",
    },
    {
        "name": "Acid Arrow",
        "level": 2, "school": "evocation", "casting_time": "action",
        "range_type": "ranged", "range_ft": 90, "target_type": "enemy",
        "attack_type": "ranged_spell",
        "damage_dice": "4d4", "damage_type": "acid",
        "secondary_damage_dice": "2d4", "secondary_damage_type": "acid",
        "classes": ["wizard"],
        "tags": ["damage"],
        "description": "Ranged spell attack for 4d4 acid on a hit. Miss: 2d4 acid. Hit: 2d4 more acid at end of next turn.",
    },
    {
        "name": "Flaming Sphere",
        "level": 2, "school": "conjuration", "casting_time": "action",
        "range_type": "ranged", "range_ft": 60, "target_type": "any",
        "save_ability": "dexterity",
        "damage_dice": "2d6", "damage_type": "fire",
        "aoe_type": "sphere", "aoe_size_ft": 5,
        "aoe_affects_allies": True, "aoe_affects_enemies": True,
        "duration_rounds": -1, "concentration": True,
        "effects": [{"type": "aoe_damage_on_enter_or_start"}],
        "classes": ["wizard", "druid", "sorcerer"],
        "tags": ["damage", "aoe"],
        "description": "5ft sphere of fire. Creatures entering or starting adjacent take 2d6 fire DEX save for half.",
    },

    # ── Level 3 ─────────────────────────────────────────────────────────────
    {
        "name": "Fireball",
        "level": 3, "school": "evocation", "casting_time": "action",
        "range_type": "ranged", "range_ft": 150, "target_type": "enemy",
        "save_ability": "dexterity",
        "damage_dice": "8d6", "damage_type": "fire",
        "damage_on_save_half": True,
        "aoe_type": "sphere", "aoe_size_ft": 20,
        "aoe_affects_allies": True, "aoe_affects_enemies": True,
        "classes": ["wizard", "sorcerer"],
        "tags": ["damage", "aoe"],
        "description": "20ft radius sphere DEX save or 8d6 fire (half on success).",
    },
    {
        "name": "Lightning Bolt",
        "level": 3, "school": "evocation", "casting_time": "action",
        "range_type": "self", "target_type": "enemy",
        "save_ability": "dexterity",
        "damage_dice": "8d6", "damage_type": "lightning",
        "damage_on_save_half": True,
        "aoe_type": "line", "aoe_size_ft": 100,
        "aoe_affects_allies": True, "aoe_affects_enemies": True,
        "classes": ["wizard", "sorcerer"],
        "tags": ["damage", "aoe"],
        "description": "100ft line DEX save or 8d6 lightning (half on success).",
    },
    {
        "name": "Hypnotic Pattern",
        "level": 3, "school": "illusion", "casting_time": "action",
        "range_type": "ranged", "range_ft": 120, "target_type": "enemy",
        "save_ability": "wisdom",
        "aoe_type": "cube", "aoe_size_ft": 30,
        "aoe_affects_allies": False, "aoe_affects_enemies": True,
        "duration_rounds": -1, "concentration": True,
        "conditions": ["incapacitated"],
        "classes": ["wizard", "sorcerer", "bard", "warlock"],
        "tags": ["control", "aoe"],
        "description": "30ft cube WIS save or Incapacitated by a swirling pattern (concentration).",
    },
    {
        "name": "Fear",
        "level": 3, "school": "illusion", "casting_time": "action",
        "range_type": "self", "target_type": "enemy",
        "save_ability": "wisdom",
        "aoe_type": "cone", "aoe_size_ft": 30,
        "aoe_affects_allies": False, "aoe_affects_enemies": True,
        "duration_rounds": -1, "concentration": True,
        "conditions": ["frightened"],
        "classes": ["wizard", "sorcerer", "bard", "warlock"],
        "tags": ["control", "aoe"],
        "description": "30ft cone WIS save or Frightened (must Dash away, concentration).",
    },
    {
        "name": "Slow",
        "level": 3, "school": "transmutation", "casting_time": "action",
        "range_type": "ranged", "range_ft": 120, "target_type": "enemy",
        "save_ability": "wisdom",
        "aoe_type": "sphere", "aoe_size_ft": 40,
        "aoe_affects_allies": False, "aoe_affects_enemies": True,
        "duration_rounds": -1, "concentration": True,
        "conditions": ["slowed"],
        "classes": ["wizard", "sorcerer"],
        "tags": ["control", "debuff", "aoe"],
        "description": "Up to 6 targets in 40ft radius WIS save or Slowed: −2 AC/DEX saves, half speed (concentration).",
    },
    {
        "name": "Vampiric Touch",
        "level": 3, "school": "necromancy", "casting_time": "action",
        "range_type": "touch", "target_type": "enemy",
        "attack_type": "melee_spell",
        "damage_dice": "3d6", "damage_type": "necrotic",
        "duration_rounds": -1, "concentration": True,
        "effects": [{"type": "caster_heal_fraction", "fraction": 0.5}],
        "classes": ["wizard", "warlock"],
        "tags": ["damage"],
        "description": "Melee spell attack for 3d6 necrotic; caster regains HP = half damage dealt (concentration).",
    },
    {
        "name": "Spirit Guardians",
        "level": 3, "school": "conjuration", "casting_time": "action",
        "range_type": "self", "target_type": "enemy",
        "save_ability": "wisdom",
        "damage_dice": "3d8", "damage_type": "radiant",
        "damage_on_save_half": True,
        "aoe_type": "sphere", "aoe_size_ft": 15,
        "aoe_affects_allies": False, "aoe_affects_enemies": True,
        "duration_rounds": -1, "concentration": True,
        "effects": [{"type": "caster_aura_damage_on_enter_or_start"}],
        "classes": ["cleric"],
        "tags": ["damage", "aoe", "control"],
        "description": "15ft aura. Enemies entering or starting their turn there: WIS save or 3d8 radiant (concentration).",
    },
    {
        "name": "Stinking Cloud",
        "level": 3, "school": "conjuration", "casting_time": "action",
        "range_type": "ranged", "range_ft": 90, "target_type": "enemy",
        "save_ability": "constitution",
        "aoe_type": "sphere", "aoe_size_ft": 20,
        "aoe_affects_allies": True, "aoe_affects_enemies": True,
        "duration_rounds": -1, "concentration": True,
        "conditions": ["incapacitated"],
        "classes": ["wizard", "sorcerer", "bard", "druid"],
        "tags": ["control", "aoe"],
        "description": "20ft sphere of nauseating cloud. CON save at start of turn or Incapacitated that turn.",
    },
    {
        "name": "Bestow Curse",
        "level": 3, "school": "necromancy", "casting_time": "action",
        "range_type": "touch", "target_type": "enemy",
        "save_ability": "wisdom",
        "duration_rounds": -1, "concentration": True,
        "conditions": ["cursed"],
        "effects": [{"type": "bestow_curse"}],
        "classes": ["wizard", "cleric", "bard"],
        "tags": ["debuff", "control"],
        "description": "WIS save or target is Cursed (disadvantage on checks and saves with one ability).",
    },

    # ── Level 4 ─────────────────────────────────────────────────────────────
    {
        "name": "Blight",
        "level": 4, "school": "necromancy", "casting_time": "action",
        "range_type": "ranged", "range_ft": 30, "target_type": "enemy",
        "save_ability": "constitution",
        "damage_dice": "8d8", "damage_type": "necrotic",
        "damage_on_save_half": True,
        "classes": ["wizard", "sorcerer", "cleric", "druid", "warlock"],
        "tags": ["damage"],
        "description": "CON save or 8d8 necrotic (half on success). Plants: no save, max damage.",
    },
    {
        "name": "Banishment",
        "level": 4, "school": "abjuration", "casting_time": "action",
        "range_type": "ranged", "range_ft": 60, "target_type": "enemy",
        "save_ability": "charisma",
        "duration_rounds": -1, "concentration": True,
        "conditions": ["banished"],
        "classes": ["wizard", "sorcerer", "cleric", "paladin", "warlock"],
        "tags": ["control"],
        "description": "CHA save or target is sent to a harmless demiplane (concentration). Returns on concentration end.",
    },
    {
        "name": "Confusion",
        "level": 4, "school": "enchantment", "casting_time": "action",
        "range_type": "ranged", "range_ft": 90, "target_type": "enemy",
        "save_ability": "wisdom",
        "aoe_type": "sphere", "aoe_size_ft": 10,
        "aoe_affects_allies": True, "aoe_affects_enemies": True,
        "duration_rounds": -1, "concentration": True,
        "conditions": ["confused"],
        "classes": ["wizard", "sorcerer", "bard", "druid"],
        "tags": ["control", "aoe"],
        "description": "10ft radius WIS save or Confused — random action each turn (concentration).",
    },
    {
        "name": "Ice Storm",
        "level": 4, "school": "evocation", "casting_time": "action",
        "range_type": "ranged", "range_ft": 300, "target_type": "enemy",
        "save_ability": "dexterity",
        "damage_dice": "2d8", "damage_type": "bludgeoning",
        "secondary_damage_dice": "4d6", "secondary_damage_type": "cold",
        "damage_on_save_half": True,
        "aoe_type": "cylinder", "aoe_size_ft": 20,
        "aoe_affects_allies": True, "aoe_affects_enemies": True,
        "classes": ["wizard", "sorcerer", "druid", "cleric"],
        "tags": ["damage", "aoe"],
        "description": "20ft radius cylinder DEX save or 2d8 bludgeoning + 4d6 cold (half on success).",
    },
    {
        "name": "Greater Invisibility",
        "level": 4, "school": "illusion", "casting_time": "action",
        "range_type": "touch", "target_type": "ally",
        "duration_rounds": -1, "concentration": True,
        "conditions": ["invisible"],
        "effects": [{"type": "invisible_persistent"}],
        "classes": ["wizard", "sorcerer", "bard"],
        "tags": ["buff"],
        "description": "Target is Invisible for the duration — doesn't end on attack (concentration).",
    },
    {
        "name": "Wall of Fire",
        "level": 4, "school": "evocation", "casting_time": "action",
        "range_type": "ranged", "range_ft": 120, "target_type": "enemy",
        "save_ability": "dexterity",
        "damage_dice": "5d8", "damage_type": "fire",
        "damage_on_save_half": True,
        "aoe_type": "line", "aoe_size_ft": 60,
        "aoe_affects_allies": False, "aoe_affects_enemies": True,
        "duration_rounds": -1, "concentration": True,
        "effects": [{"type": "aoe_damage_on_enter_or_start"}],
        "classes": ["wizard", "sorcerer", "druid"],
        "tags": ["damage", "aoe", "control"],
        "description": "60ft wall of fire. Entering or starting turn inside: 5d8 fire (DEX save for half).",
    },
    {
        "name": "Black Tentacles",
        "level": 4, "school": "conjuration", "casting_time": "action",
        "range_type": "ranged", "range_ft": 90, "target_type": "enemy",
        "save_ability": "dexterity",
        "damage_dice": "3d6", "damage_type": "bludgeoning",
        "aoe_type": "sphere", "aoe_size_ft": 20,
        "aoe_affects_allies": True, "aoe_affects_enemies": True,
        "duration_rounds": -1, "concentration": True,
        "conditions": ["restrained"],
        "effects": [{"type": "aoe_damage_on_start"}],
        "classes": ["wizard"],
        "tags": ["control", "aoe"],
        "description": "20ft square writhing tentacles. DEX save or Restrained and take 3d6 at start of each turn.",
    },

    # ── Level 5 ─────────────────────────────────────────────────────────────
    {
        "name": "Cone of Cold",
        "level": 5, "school": "evocation", "casting_time": "action",
        "range_type": "self", "target_type": "enemy",
        "save_ability": "constitution",
        "damage_dice": "8d8", "damage_type": "cold",
        "damage_on_save_half": True,
        "aoe_type": "cone", "aoe_size_ft": 60,
        "aoe_affects_allies": False, "aoe_affects_enemies": True,
        "classes": ["wizard", "sorcerer", "druid"],
        "tags": ["damage", "aoe"],
        "description": "60ft cone CON save or 8d8 cold (half on success).",
    },
    {
        "name": "Flame Strike",
        "level": 5, "school": "evocation", "casting_time": "action",
        "range_type": "ranged", "range_ft": 60, "target_type": "enemy",
        "save_ability": "dexterity",
        "damage_dice": "4d6", "damage_type": "fire",
        "secondary_damage_dice": "4d6", "secondary_damage_type": "radiant",
        "damage_on_save_half": True,
        "aoe_type": "cylinder", "aoe_size_ft": 10,
        "aoe_affects_allies": True, "aoe_affects_enemies": True,
        "classes": ["cleric", "paladin", "druid"],
        "tags": ["damage", "aoe"],
        "description": "10ft radius cylinder DEX save or 4d6 fire + 4d6 radiant (half on success).",
    },
    {
        "name": "Hold Monster",
        "level": 5, "school": "enchantment", "casting_time": "action",
        "range_type": "ranged", "range_ft": 90, "target_type": "enemy",
        "save_ability": "wisdom",
        "duration_rounds": -1, "concentration": True,
        "conditions": ["paralyzed"],
        "classes": ["wizard", "sorcerer", "bard", "warlock", "paladin"],
        "tags": ["control"],
        "description": "WIS save or Paralyzed (any creature, not just humanoids). Repeat save each turn (concentration).",
    },
    {
        "name": "Cloudkill",
        "level": 5, "school": "conjuration", "casting_time": "action",
        "range_type": "ranged", "range_ft": 120, "target_type": "enemy",
        "save_ability": "constitution",
        "damage_dice": "5d8", "damage_type": "poison",
        "damage_on_save_half": True,
        "aoe_type": "sphere", "aoe_size_ft": 20,
        "aoe_affects_allies": True, "aoe_affects_enemies": True,
        "duration_rounds": -1, "concentration": True,
        "conditions": ["poisoned"],
        "effects": [{"type": "aoe_damage_on_start"}],
        "classes": ["wizard", "sorcerer", "druid"],
        "tags": ["damage", "aoe", "debuff"],
        "description": "20ft sphere of toxic gas. CON save each turn or 5d8 poison (concentration). Moves 10ft on your turn.",
    },
    {
        "name": "Mass Cure Wounds",
        "level": 5, "school": "abjuration", "casting_time": "action",
        "range_type": "ranged", "range_ft": 60, "target_type": "ally",
        "healing_dice": "3d8", "add_spellcasting_mod_to_heal": True,
        "heal_aoe": True,
        "aoe_type": "sphere", "aoe_size_ft": 30,
        "aoe_affects_allies": True, "aoe_affects_enemies": False,
        "classes": ["cleric", "druid", "bard", "paladin"],
        "tags": ["healing", "aoe"],
        "description": "Up to 6 allies in 30ft each regain 3d8 + spellcasting modifier HP.",
    },
    {
        "name": "Synaptic Static",
        "level": 5, "school": "enchantment", "casting_time": "action",
        "range_type": "ranged", "range_ft": 120, "target_type": "enemy",
        "save_ability": "intelligence",
        "damage_dice": "8d6", "damage_type": "psychic",
        "damage_on_save_half": True,
        "aoe_type": "sphere", "aoe_size_ft": 20,
        "aoe_affects_allies": False, "aoe_affects_enemies": True,
        "effects": [{"type": "attack_penalty_die", "sides": 6, "expires": "source_turn_start"}],
        "classes": ["wizard", "sorcerer", "bard", "warlock"],
        "tags": ["damage", "aoe", "debuff"],
        "description": "20ft radius INT save or 8d6 psychic and -1d6 to attack rolls/ability checks (half damage on success).",
    },
    {
        "name": "Dominate Person",
        "level": 5, "school": "enchantment", "casting_time": "action",
        "range_type": "ranged", "range_ft": 60, "target_type": "enemy",
        "save_ability": "wisdom",
        "duration_rounds": -1, "concentration": True,
        "conditions": ["charmed"],
        "classes": ["wizard", "sorcerer", "bard", "warlock"],
        "tags": ["control"],
        "description": "WIS save or Charmed and under caster's control (concentration). Logged; ally AI not modelled.",
    },

    # ── Level 6 ─────────────────────────────────────────────────────────────
    {
        "name": "Blade Barrier",
        "level": 6, "school": "evocation", "casting_time": "action",
        "range_type": "ranged", "range_ft": 90, "target_type": "enemy",
        "save_ability": "dexterity",
        "damage_dice": "6d10", "damage_type": "slashing",
        "damage_on_save_half": True,
        "aoe_type": "line", "aoe_size_ft": 100,
        "aoe_affects_allies": False, "aoe_affects_enemies": True,
        "duration_rounds": -1, "concentration": True,
        "effects": [{"type": "aoe_damage_on_enter_or_start"}],
        "classes": ["cleric"],
        "tags": ["damage", "aoe", "control"],
        "description": "Wall of spinning blades. DEX save or 6d10 slashing on enter/start of turn (concentration).",
    },
    {
        "name": "Chain Lightning",
        "level": 6, "school": "evocation", "casting_time": "action",
        "range_type": "ranged", "range_ft": 150, "target_type": "enemy",
        "save_ability": "dexterity",
        "damage_dice": "10d8", "damage_type": "lightning",
        "damage_on_save_half": True,
        "effects": [{"type": "chain_lightning", "additional_targets": 3}],
        "classes": ["wizard", "sorcerer"],
        "tags": ["damage", "aoe"],
        "description": "Primary target DEX save or 10d8 lightning. Chains to 3 additional nearby targets.",
    },
    {
        "name": "Circle of Death",
        "level": 6, "school": "necromancy", "casting_time": "action",
        "range_type": "ranged", "range_ft": 150, "target_type": "enemy",
        "save_ability": "constitution",
        "damage_dice": "8d6", "damage_type": "necrotic",
        "damage_on_save_half": True,
        "aoe_type": "sphere", "aoe_size_ft": 60,
        "aoe_affects_allies": True, "aoe_affects_enemies": True,
        "classes": ["wizard", "sorcerer", "warlock"],
        "tags": ["damage", "aoe"],
        "description": "60ft sphere CON save or 8d6 necrotic (half on success).",
    },
    {
        "name": "Disintegrate",
        "level": 6, "school": "transmutation", "casting_time": "action",
        "range_type": "ranged", "range_ft": 60, "target_type": "enemy",
        "save_ability": "dexterity",
        "damage_dice": "10d6+40", "damage_type": "force",
        "damage_on_save_half": False,
        "effects": [{"type": "disintegrate_on_kill"}],
        "classes": ["wizard", "sorcerer"],
        "tags": ["damage"],
        "description": "DEX save or 10d6+40 force. No damage on success. Target disintegrated if killed.",
    },
    {
        "name": "Eyebite",
        "level": 6, "school": "necromancy", "casting_time": "action",
        "range_type": "ranged", "range_ft": 60, "target_type": "enemy",
        "save_ability": "wisdom",
        "duration_rounds": -1, "concentration": True,
        "conditions": ["frightened"],
        "classes": ["wizard", "warlock", "bard"],
        "tags": ["control", "debuff"],
        "description": "WIS save or Frightened/Sickened/Asleep (simplified to frightened). New target each turn (concentration).",
    },
    {
        "name": "Flesh to Stone",
        "level": 6, "school": "transmutation", "casting_time": "action",
        "range_type": "ranged", "range_ft": 60, "target_type": "enemy",
        "save_ability": "constitution",
        "duration_rounds": -1, "concentration": True,
        "conditions": ["restrained"],
        "classes": ["wizard", "warlock"],
        "tags": ["control"],
        "description": "CON save or Restrained. Three failed saves total → Petrified (concentration).",
    },
    {
        "name": "Freezing Sphere",
        "level": 6, "school": "evocation", "casting_time": "action",
        "range_type": "ranged", "range_ft": 300, "target_type": "enemy",
        "save_ability": "constitution",
        "damage_dice": "10d6", "damage_type": "cold",
        "damage_on_save_half": True,
        "aoe_type": "sphere", "aoe_size_ft": 30,
        "aoe_affects_allies": True, "aoe_affects_enemies": True,
        "classes": ["wizard", "sorcerer"],
        "tags": ["damage", "aoe"],
        "description": "30ft radius sphere CON save or 10d6 cold (half on success).",
    },
    {
        "name": "Harm",
        "level": 6, "school": "necromancy", "casting_time": "action",
        "range_type": "ranged", "range_ft": 60, "target_type": "enemy",
        "save_ability": "constitution",
        "damage_dice": "14d6", "damage_type": "necrotic",
        "damage_on_save_half": True,
        "effects": [{"type": "reduce_max_hp_by_damage"}],
        "classes": ["cleric"],
        "tags": ["damage", "debuff"],
        "description": "CON save or 14d6 necrotic and max HP reduced by damage dealt (half on success).",
    },
    {
        "name": "Heal",
        "level": 6, "school": "abjuration", "casting_time": "action",
        "range_type": "touch", "target_type": "ally",
        "healing_dice": "70", "add_spellcasting_mod_to_heal": False,
        "classes": ["cleric", "druid"],
        "tags": ["healing"],
        "description": "Restore 70 HP to a creature you touch. Also removes blinded, deafened, and diseased.",
    },
    {
        "name": "Irresistible Dance",
        "level": 6, "school": "enchantment", "casting_time": "action",
        "range_type": "ranged", "range_ft": 30, "target_type": "enemy",
        "save_ability": "wisdom",
        "duration_rounds": -1, "concentration": True,
        "conditions": ["incapacitated"],
        "effects": [{"type": "dance_ac_penalty", "amount": 4}],
        "classes": ["wizard", "bard"],
        "tags": ["control"],
        "description": "WIS save or target dances: −4 AC, disadvantage on DEX saves, can't move (concentration).",
    },
    {
        "name": "Sunbeam",
        "level": 6, "school": "evocation", "casting_time": "action",
        "range_type": "self", "target_type": "enemy",
        "save_ability": "constitution",
        "damage_dice": "6d8", "damage_type": "radiant",
        "damage_on_save_half": True,
        "aoe_type": "line", "aoe_size_ft": 60,
        "aoe_affects_allies": False, "aoe_affects_enemies": True,
        "duration_rounds": -1, "concentration": True,
        "conditions": ["blinded"],
        "effects": [{"type": "reusable_line_beam"}],
        "classes": ["wizard", "sorcerer", "cleric", "druid"],
        "tags": ["damage", "aoe", "debuff"],
        "description": "60ft line CON save or 6d8 radiant and Blinded. Refire each turn as action (concentration).",
    },
    {
        "name": "Wall of Ice",
        "level": 6, "school": "evocation", "casting_time": "action",
        "range_type": "ranged", "range_ft": 120, "target_type": "enemy",
        "save_ability": "dexterity",
        "damage_dice": "10d6", "damage_type": "cold",
        "damage_on_save_half": True,
        "aoe_type": "line", "aoe_size_ft": 60,
        "aoe_affects_allies": False, "aoe_affects_enemies": True,
        "duration_rounds": -1, "concentration": True,
        "effects": [{"type": "wall_barrier"}],
        "classes": ["wizard"],
        "tags": ["damage", "aoe", "control"],
        "description": "60ft ice wall — DEX save or 10d6 cold for creatures in the area. Creates barrier (concentration).",
    },
]


# ---------------------------------------------------------------------------
# Party tiers — same heroes, cumulative spells/features per level
# ---------------------------------------------------------------------------

from engine.actions.bonus import SecondWindAction  # noqa: E402
from engine.actions.feature import IndomitableAction  # noqa: E402
from engine.features.passives import (  # noqa: E402
    ChannelDivinity,
    FighterExtraAttack,
    SneakAttack,
)
from seed_classes import build_class_roster  # noqa: E402

_WIZARD_SPELLS: dict[int, list[str]] = {
    1: [
        "Fire Bolt", "Ray of Frost", "Chill Touch", "Shocking Grasp",
        "Magic Missile", "Thunderwave", "Chromatic Orb",
    ],
    5: [
        "Scorching Ray", "Hold Person", "Misty Step", "Fireball", "Lightning Bolt",
    ],
    9: [
        "Blight", "Ice Storm", "Wall of Fire", "Cone of Cold",
    ],
    13: [
        "Chain Lightning", "Disintegrate", "Circle of Death", "Freezing Sphere",
    ],
}

_CLERIC_SPELLS: dict[int, list[str]] = {
    1: [
        "Sacred Flame", "Toll the Dead",
        "Cure Wounds", "Healing Word", "Guiding Bolt", "Bless",
    ],
    5: [
        "Inflict Wounds", "Spiritual Weapon", "Hold Person",
        "Blindness/Deafness", "Spirit Guardians",
    ],
    9: [
        "Banishment", "Flame Strike", "Mass Cure Wounds", "Hold Monster",
    ],
    13: [
        "Harm", "Blade Barrier", "Heal",
    ],
}

_SPELL_SLOTS: dict[int, dict] = {
    1: {"1": {"max": 2, "current": 2}},
    5: {
        "1": {"max": 4, "current": 4},
        "2": {"max": 3, "current": 3},
        "3": {"max": 2, "current": 2},
    },
    9: {
        "1": {"max": 4, "current": 4},
        "2": {"max": 3, "current": 3},
        "3": {"max": 3, "current": 3},
        "4": {"max": 3, "current": 3},
        "5": {"max": 1, "current": 1},
    },
    13: {
        "1": {"max": 4, "current": 4},
        "2": {"max": 3, "current": 3},
        "3": {"max": 3, "current": 3},
        "4": {"max": 3, "current": 3},
        "5": {"max": 2, "current": 2},
        "6": {"max": 1, "current": 1},
    },
}

_FIGHTER_STATS: dict[int, dict] = {
    1: {"max_hp": 12, "ac": 18, "pb": 2, "strength": 16, "constitution": 14},
    5: {"max_hp": 44, "ac": 18, "pb": 3, "strength": 18, "constitution": 16},
    9: {"max_hp": 68, "ac": 19, "pb": 4, "strength": 18, "constitution": 16},
    13: {"max_hp": 112, "ac": 19, "pb": 5, "strength": 20, "constitution": 18},
}

_WIZARD_STATS: dict[int, dict] = {
    1: {"max_hp": 8, "ac": 13, "pb": 2, "intelligence": 16, "constitution": 12},
    5: {"max_hp": 28, "ac": 13, "pb": 3, "intelligence": 18, "constitution": 14},
    9: {"max_hp": 48, "ac": 14, "pb": 4, "intelligence": 18, "constitution": 14},
    13: {"max_hp": 78, "ac": 15, "pb": 5, "intelligence": 20, "constitution": 16},
}

_ROGUE_STATS: dict[int, dict] = {
    1: {"max_hp": 10, "ac": 15, "pb": 2, "dexterity": 16, "constitution": 12},
    5: {"max_hp": 32, "ac": 15, "pb": 3, "dexterity": 18, "constitution": 14},
    9: {"max_hp": 52, "ac": 16, "pb": 4, "dexterity": 18, "constitution": 14},
    13: {"max_hp": 78, "ac": 17, "pb": 5, "dexterity": 20, "constitution": 16},
}

_CLERIC_STATS: dict[int, dict] = {
    1: {"max_hp": 10, "ac": 16, "pb": 2, "wisdom": 16, "constitution": 12},
    5: {"max_hp": 36, "ac": 16, "pb": 3, "wisdom": 18, "constitution": 14},
    9: {"max_hp": 58, "ac": 17, "pb": 4, "wisdom": 18, "constitution": 14},
    13: {"max_hp": 88, "ac": 18, "pb": 5, "wisdom": 20, "constitution": 16},
}


def _cumulative_spells(spell_map: dict[int, list[str]], level: int) -> list[str]:
    names: list[str] = []
    for tier in (1, 5, 9, 13):
        if level >= tier:
            names.extend(spell_map.get(tier, []))
    return names


def _build_party(level: int, spell_id) -> dict[str, Creature]:
    f = _FIGHTER_STATS[level]
    w = _WIZARD_STATS[level]
    r = _ROGUE_STATS[level]
    c = _CLERIC_STATS[level]
    sneak = SneakAttack.dice_count(level)
    sneak_count = sneak

    fighter_features: list[dict] = []
    if level >= 1:
        fighter_features.append({
            "name": "Second Wind",
            "description": (
                f"Regain 1d10+{SecondWindAction.heal_flat(level)} HP as a bonus action."
            ),
            "action_type": "bonus_action",
            "uses_per_rest": SecondWindAction.max_uses(level),
            "current_uses": 0,
        })
    if level >= 5:
        fighter_features.append({
            "name": "Action Surge",
            "description": "Once per short rest, take one additional action on your turn.",
            "action_type": "action", "uses_per_rest": 1, "current_uses": 0,
        })
    if level >= 5:
        ea = FighterExtraAttack.extra_attacks(level)
        fighter_features.append({
            "name": "Extra Attack",
            "description": f"Make {ea + 1} attacks when you take the Attack action.",
            "action_type": "passive",
            "extra_attacks": ea,
        })
    indomitable_max = IndomitableAction.max_uses(level)
    if indomitable_max:
        fighter_features.append({
            "name": "Indomitable",
            "description": "Reroll a failed saving throw.",
            "action_type": "action",
            "uses_per_rest": indomitable_max,
            "current_uses": 0,
            "grants": "indomitable",
        })
    if level >= 1:
        fighter_features.append({
            "name": "Fighting Style: Dueling",
            "description": "When wielding a melee weapon in one hand and no other weapon, +2 to damage rolls.",
            "action_type": "passive",
        })

    rogue_reactions = []
    if level >= 5:
        rogue_reactions.append({
            "name": "Uncanny Dodge",
            "description": "When an attacker hits you, halve the attack's damage against you.",
        })

    cleric_features: list[dict] = []
    cd_uses = ChannelDivinity.max_uses(level)
    if cd_uses > 0:
        cleric_features.extend([
            {
                "name": "Channel Divinity: Turn Undead",
                "description": "Undead within 30ft must make a WIS save or be turned.",
                "action_type": "action",
                "uses_per_rest": cd_uses,
                "current_uses": 0,
                "grants": "turn_undead",
            },
            {
                "name": "Channel Divinity: Preserve Life",
                "description": "Distribute 25 HP of healing among creatures within 30ft (Life Domain).",
                "action_type": "action",
                "uses_per_rest": cd_uses,
                "current_uses": 0,
                "grants": "preserve_life",
            },
        ])

    fighter = Creature(
        creature_type="pc",
        name="Aldric the Fighter",
        max_hp=f["max_hp"], ac=f["ac"], speed=30,
        strength=f["strength"], dexterity=12, constitution=f["constitution"],
        intelligence=10, wisdom=10, charisma=10,
        proficiency_bonus=f["pb"],
        saving_throw_proficiencies=["strength", "constitution"],
        skill_proficiencies={"athletics": "proficient", "perception": "proficient"},
        reactions=[{"name": "Protection", "description": "Impose disadvantage on an attack against an adjacent ally (shield required)."}],
        bonus_actions=[],
        senses={}, languages=["Common"],
        pc_class="Fighter", pc_subclass="Champion", level=level,
        race="Human", background="Soldier", alignment="Lawful Good",
        equipment=[
            {"name": "Longsword", "type": "weapon", "equipped": True, "damage_dice": "1d8", "damage_type": "slashing", "properties": ["versatile"]},
            {"name": "Shield", "type": "armor", "equipped": True},
            {"name": "Chain Mail", "type": "armor", "equipped": True},
        ],
        class_features=fighter_features,
        inspiration=False, exhaustion_level=0,
    )

    wizard_spells = _cumulative_spells(_WIZARD_SPELLS, level)
    wizard = Creature(
        creature_type="pc",
        name="Sylara the Wizard",
        max_hp=w["max_hp"], ac=w["ac"], speed=30,
        strength=8, dexterity=14, constitution=w["constitution"],
        intelligence=w["intelligence"], wisdom=12, charisma=10,
        proficiency_bonus=w["pb"],
        saving_throw_proficiencies=["intelligence", "wisdom"],
        skill_proficiencies={"arcana": "expert", "history": "proficient", "investigation": "proficient"},
        reactions=[], bonus_actions=[],
        senses={}, languages=["Common", "Elvish", "Draconic"],
        pc_class="Wizard", pc_subclass="School of Evocation", level=level,
        race="High Elf", background="Sage", alignment="Neutral Good",
        spell_slots=_SPELL_SLOTS[level] if level in _SPELL_SLOTS else None,
        spell_list=[spell_id(n) for n in wizard_spells],
        equipment=[
            {"name": "Arcane Focus", "type": "focus", "equipped": True},
            {"name": "Dagger", "type": "weapon", "equipped": True, "damage_dice": "1d4", "damage_type": "piercing", "properties": ["finesse", "light", "thrown"]},
        ],
        class_features=[],
        inspiration=False, exhaustion_level=0,
    )

    rogue = Creature(
        creature_type="pc",
        name="Mira the Rogue",
        max_hp=r["max_hp"], ac=r["ac"], speed=30,
        strength=10, dexterity=r["dexterity"], constitution=r["constitution"],
        intelligence=12, wisdom=12, charisma=14,
        proficiency_bonus=r["pb"],
        saving_throw_proficiencies=["dexterity", "intelligence"],
        skill_proficiencies={"stealth": "expert", "perception": "proficient", "sleight_of_hand": "proficient", "acrobatics": "proficient"},
        reactions=rogue_reactions,
        bonus_actions=[{
            "name": "Cunning Action",
            "description": "Take Dash, Disengage, or Hide as a bonus action.",
            "subtypes": ["dash", "disengage", "hide"],
        }],
        senses={}, languages=["Common", "Thieves' Cant"],
        pc_class="Rogue", pc_subclass="Thief", level=level,
        race="Halfling", background="Criminal", alignment="Chaotic Neutral",
        equipment=[
            {"name": "Shortsword", "type": "weapon", "equipped": True, "damage_dice": "1d6", "damage_type": "piercing", "properties": ["finesse", "light"]},
            {"name": "Shortbow", "type": "weapon", "equipped": True, "damage_dice": "1d6", "damage_type": "piercing", "ranged": True, "range": "80/320ft", "properties": ["ammunition", "two-handed"]},
            {"name": "Dagger", "type": "weapon", "equipped": True, "damage_dice": "1d4", "damage_type": "piercing", "properties": ["finesse", "light", "thrown"]},
            {"name": "Leather Armor", "type": "armor", "equipped": True},
        ],
        class_features=[
            {
                "name": "Sneak Attack",
                "description": f"Deal {sneak}d6 extra damage once per turn when you have advantage or an ally is adjacent to target.",
                "action_type": "passive",
                "sneak_dice": sneak_count,
            },
            *([{
                "name": "Evasion",
                "description": "When subjected to a DEX save for half damage, succeed = no damage, fail = half.",
                "action_type": "passive",
            }] if level >= 7 else []),
        ],
        inspiration=False, exhaustion_level=0,
    )

    cleric_spells = _cumulative_spells(_CLERIC_SPELLS, level)
    cleric = Creature(
        creature_type="pc",
        name="Orin the Cleric",
        max_hp=c["max_hp"], ac=c["ac"], speed=30,
        strength=14, dexterity=10, constitution=c["constitution"],
        intelligence=10, wisdom=c["wisdom"], charisma=12,
        proficiency_bonus=c["pb"],
        saving_throw_proficiencies=["wisdom", "charisma"],
        skill_proficiencies={"medicine": "proficient", "insight": "proficient", "religion": "proficient"},
        reactions=[], bonus_actions=[],
        senses={}, languages=["Common", "Celestial"],
        pc_class="Cleric", pc_subclass="Life Domain", level=level,
        race="Dwarf", background="Acolyte", alignment="Lawful Good",
        spell_slots=_SPELL_SLOTS[level] if level in _SPELL_SLOTS else None,
        spell_list=[spell_id(n) for n in cleric_spells],
        equipment=[
            {"name": "Warhammer", "type": "weapon", "equipped": True, "damage_dice": "1d8", "damage_type": "bludgeoning", "properties": ["versatile"]},
            {"name": "Chain Mail", "type": "armor", "equipped": True},
            {"name": "Holy Symbol", "type": "focus", "equipped": True},
        ],
        class_features=cleric_features,
        inspiration=False, exhaustion_level=0,
    )

    return {"fighter": fighter, "wizard": wizard, "rogue": rogue, "cleric": cleric}


def _build_damage_mod_lab_creatures(spell_id) -> dict[str, Creature]:
    """Minimal templates for verifying resist / vuln / immune in CombatView.

    Immobile dummies at long range. Levelled spells include Magic Missile
    (auto-hit force) so TacticalAI can show resisted / vulnerable / immune.
    """
    lab_caster = Creature(
        creature_type="pc",
        name="Lab Caster",
        max_hp=40, ac=15, speed=0,
        strength=8, dexterity=14, constitution=14,
        intelligence=18, wisdom=12, charisma=10,
        proficiency_bonus=3,
        saving_throw_proficiencies=["intelligence", "wisdom"],
        skill_proficiencies={"arcana": "proficient"},
        reactions=[], bonus_actions=[],
        senses={}, languages=["Common"],
        pc_class="Wizard", pc_subclass="School of Evocation", level=5,
        race="Human", background="Sage", alignment="Neutral",
        spell_slots={
            "1": {"max": 4, "current": 4},
            "2": {"max": 3, "current": 3},
        },
        spell_list=[
            spell_id("Scorching Ray"),     # fire → resist / vuln
            spell_id("Magic Missile"),     # force auto-hit → immune
            spell_id("Ray of Sickness"),   # poison → immune
            spell_id("Fire Bolt"),
            spell_id("Chill Touch"),       # necrotic → immune
            spell_id("Poison Spray"),
        ],
        equipment=[
            {"name": "Arcane Focus", "type": "focus", "equipped": True},
        ],
        class_features=[],
        inspiration=False, exhaustion_level=0,
    )

    weak_punch = {
        "name": "Punch",
        "attack_bonus": 0,
        "damage_dice": "1",
        "damage_type": "bludgeoning",
        "range": "5ft",
    }

    ember_dummy = Creature(
        creature_type="monster",
        name="Ember Dummy (Resist Fire / Immune Poison+Necrotic+Force)",
        max_hp=18, ac=12, speed=0,
        strength=10, dexterity=10, constitution=12,
        intelligence=3, wisdom=8, charisma=3,
        proficiency_bonus=2,
        saving_throw_proficiencies=[],
        skill_proficiencies={},
        damage_resistances=["fire"],
        damage_immunities=["poison", "necrotic", "force"],
        condition_immunities=["poisoned"],
        reactions=[], bonus_actions=[],
        senses={}, languages=["Common"],
        challenge_rating="0", experience_points=0,
        creature_size="Medium", creature_subtype="construct",
        hit_dice="3d8+3",
        actions=[weak_punch],
        traits=[
            {
                "name": "Lab Target",
                "description": (
                    "Fire resistance; poison, necrotic, and force immunity "
                    "(Scorching Ray / Ray of Sickness / Chill Touch / Magic Missile)."
                ),
            },
        ],
    )

    ashen_dummy = Creature(
        creature_type="monster",
        name="Ashen Dummy (Vuln Fire)",
        max_hp=12, ac=12, speed=0,
        strength=10, dexterity=8, constitution=12,
        intelligence=3, wisdom=8, charisma=3,
        proficiency_bonus=2,
        saving_throw_proficiencies=[],
        skill_proficiencies={},
        damage_vulnerabilities=["fire"],
        reactions=[], bonus_actions=[],
        senses={}, languages=["Common"],
        challenge_rating="0", experience_points=0,
        creature_size="Medium", creature_subtype="undead",
        hit_dice="2d8+2",
        actions=[weak_punch],
        traits=[
            {"name": "Lab Target", "description": "Fire vulnerability — Scorching Ray / Fire Bolt deal double."},
        ],
    )

    return {
        "lab_caster": lab_caster,
        "ember_dummy": ember_dummy,
        "ashen_dummy": ashen_dummy,
    }



# ---------------------------------------------------------------------------
# Map helpers
# ---------------------------------------------------------------------------

def _add_placements(
    db,
    encounter_id: int,
    placements: list[tuple[Creature, int, int, str]],
) -> None:
    db.add_all([
        EncounterCreature(
            encounter_id=encounter_id,
            creature_id=creature.id,
            start_x=x,
            start_y=y,
            team=team,
        )
        for creature, x, y, team in placements
    ])


def _scatter_placements(
    db,
    encounter_id: int,
    roster: list[tuple[Creature, str]],
    width: int,
    height: int,
    blocked: set[tuple[int, int]],
    seed: int,
) -> None:
    positions = _scatter_positions(width, height, blocked, len(roster), seed)
    _add_placements(db, encounter_id, [
        (creature, x, y, team)
        for (creature, team), (x, y) in zip(roster, positions)
    ])


def _edge_difficult_terrain(map_id: int, width: int, height: int) -> list[TerrainCell]:
    cells = []
    for y in (0, 1, height - 2, height - 1):
        for x in range(width):
            cells.append(TerrainCell(map_id=map_id, x=x, y=y, is_difficult_terrain=True))
    return cells


def _object_cells(x: int, y: int, w: int, h: int) -> set[tuple[int, int]]:
    return {(x + dx, y + dy) for dx in range(w) for dy in range(h)}


def _scatter_positions(
    width: int,
    height: int,
    blocked: set[tuple[int, int]],
    count: int,
    seed: int,
) -> list[tuple[int, int]]:
    rng = random.Random(seed)
    candidates = [
        (x, y) for x in range(width) for y in range(height) if (x, y) not in blocked
    ]
    rng.shuffle(candidates)
    return candidates[:count]


def _scatter_rocks(
    width: int,
    height: int,
    count: int,
    seed: int,
    blocked: set[tuple[int, int]] | None = None,
) -> list[tuple[int, int]]:
    rng = random.Random(seed)
    occupied = set(blocked or ())
    rocks: list[tuple[int, int]] = []
    attempts = 0
    while len(rocks) < count and attempts < count * 50:
        attempts += 1
        pos = (rng.randint(0, width - 1), rng.randint(0, height - 1))
        if pos not in occupied:
            rocks.append(pos)
            occupied.add(pos)
    return rocks


def _scatter_terrain_patches(
    width: int,
    height: int,
    count: int,
    patch_size: int,
    seed: int,
    blocked: set[tuple[int, int]] | None = None,
) -> list[tuple[int, int]]:
    rng = random.Random(seed)
    occupied = set(blocked or ())
    patches: list[tuple[int, int]] = []
    attempts = 0
    while len(patches) < count and attempts < count * 50:
        attempts += 1
        ox = rng.randint(0, width - patch_size)
        oy = rng.randint(0, height - patch_size)
        cells = _object_cells(ox, oy, patch_size, patch_size)
        if cells.isdisjoint(occupied):
            patches.append((ox, oy))
            occupied |= cells
    return patches


_ENCOUNTER_CONFIGS = [
    {
        "encounter_name": "Tier I",
        "map_name": "Open Field",
        "level": 1,
        "description": "Tier I (levels 1–4). Aldric, Sylara, Mira, and Orin face goblin raiders on open ground.",
        "scatter_seed": 401,
        "roster_builder": "goblins",
    },
    {
        "encounter_name": "Tier II",
        "map_name": "Dungeon Corridors",
        "level": 5,
        "description": "Tier II (levels 5–8). The party clashes with pirates, their captain, and a giant crocodile in tight corridors.",
        "scatter_seed": 201,
        "roster_builder": "pirates",
    },
    {
        "encounter_name": "Tier III",
        "map_name": "Castle Gate",
        "level": 9,
        "description": "Tier III (levels 9–12). A hierophant, a fiend cultist, and cultist zealots hold the gate.",
        "fixed_placements": True,
        "roster_builder": "cultists",
    },
    {
        "encounter_name": "Tier IV",
        "map_name": "Chaotic Cavern",
        "level": 13,
        "description": "Tier IV (levels 13–16). A desperate fight — a mummy lord and hierophants in a broken cavern.",
        "scatter_seed": 303,
        "roster_builder": "mummy_lord",
    },
]


def _build_monsters(spell_id) -> dict[str, Creature]:
    goblin = Creature(
        name="Goblin",
        creature_type="monster",
        max_hp=7, ac=15, speed=30,
        strength=8, dexterity=14, constitution=10,
        intelligence=10, wisdom=8, charisma=8,
        proficiency_bonus=2,
        saving_throw_proficiencies=[],
        skill_proficiencies={"stealth": "proficient"},
        reactions=[],
        bonus_actions=[
            {"name": "Nimble Escape", "description": "Take the Disengage or Hide action as a bonus action."},
        ],
        senses={"darkvision": 60}, languages=["Common", "Goblin"],
        challenge_rating="1/4", experience_points=50,
        creature_size="Small", creature_subtype="humanoid (goblinoid)",
        hit_dice="2d6",
        actions=[
            {"name": "Scimitar", "attack_bonus": 4, "damage_dice": "1d6+2", "damage_type": "slashing", "range": "5ft"},
            {"name": "Shortbow", "attack_bonus": 4, "damage_dice": "1d6+2", "damage_type": "piercing", "range": "80/320ft"},
        ],
        traits=[
            {"name": "Pack Tactics", "description": "Advantage on attack rolls against a creature if at least one ally is adjacent to it."},
        ],
    )

    goblin_boss = Creature(
        creature_type="monster",
        name="Goblin Boss",
        max_hp=21, ac=17, speed=30,
        strength=10, dexterity=14, constitution=10,
        intelligence=10, wisdom=8, charisma=10,
        proficiency_bonus=2,
        saving_throw_proficiencies=[],
        skill_proficiencies={"stealth": "proficient"},
        reactions=[
            {"name": "Redirect Attack", "description": "When a creature misses the Goblin Boss with an attack, redirect it to an adjacent goblin minion."},
        ],
        bonus_actions=[
            {"name": "Nimble Escape", "description": "Take the Disengage or Hide action as a bonus action."},
        ],
        senses={"darkvision": 60}, languages=["Common", "Goblin"],
        challenge_rating="1", experience_points=200,
        creature_size="Small", creature_subtype="humanoid (goblinoid)",
        hit_dice="6d6",
        actions=[
            {"name": "Mace", "attack_bonus": 4, "damage_dice": "1d6+2", "damage_type": "bludgeoning", "range": "5ft"},
            {"name": "Javelin", "attack_bonus": 4, "damage_dice": "1d6+2", "damage_type": "piercing", "range": "30/120ft"},
        ],
        traits=[
            {"name": "Multiattack", "description": "The goblin boss makes two mace attacks on its turn."},
        ],
    )

    pirate = Creature(
        creature_type="monster",
        name="Pirate",
        max_hp=33, ac=14, speed=30,
        strength=10, dexterity=16, constitution=12,
        intelligence=8, wisdom=12, charisma=14,
        proficiency_bonus=2,
        saving_throw_proficiencies=[],
        skill_proficiencies={},
        reactions=[], bonus_actions=[],
        senses={}, languages=["Common"],
        challenge_rating="1", experience_points=200,
        creature_size="Medium", creature_subtype="humanoid",
        hit_dice="6d8+6",
        actions=[
            {"name": "Dagger", "attack_bonus": 5, "damage_dice": "1d4+3", "damage_type": "piercing", "range": "5ft"},
            {
                "name": "Enthralling Panache",
                "description": "WIS save DC 12 or Charmed until start of pirate's next turn.",
                "save_dc": 12,
                "save_ability": "wisdom",
                "range": "30ft",
                "conditions": ["charmed"],
                "expires": "source_turn_start",
            },
        ],
        traits=[
            {"name": "Multiattack", "description": "The pirate makes two Dagger attacks."},
        ],
    )

    pirate_captain = Creature(
        creature_type="monster",
        name="Pirate Captain",
        max_hp=84, ac=17, speed=30,
        strength=10, dexterity=18, constitution=14,
        intelligence=10, wisdom=14, charisma=16,
        proficiency_bonus=3,
        saving_throw_proficiencies=["dexterity", "wisdom", "charisma"],
        skill_proficiencies={"acrobatics": "proficient", "perception": "proficient"},
        reactions=[], bonus_actions=[],
        senses={}, languages=["Common"],
        challenge_rating="6", experience_points=2300,
        creature_size="Medium", creature_subtype="humanoid",
        hit_dice="13d8+26",
        actions=[
            {"name": "Rapier", "attack_bonus": 7, "damage_dice": "2d8+4", "damage_type": "piercing", "range": "5ft"},
            {"name": "Pistol", "attack_bonus": 7, "damage_dice": "2d10+4", "damage_type": "piercing", "range": "30/90ft"},
            {
                "name": "Captain's Charm",
                "description": "WIS save DC 14 or Charmed until start of captain's next turn.",
                "save_dc": 14,
                "save_ability": "wisdom",
                "range": "30ft",
                "conditions": ["charmed"],
                "expires": "source_turn_start",
            },
        ],
        traits=[
            {"name": "Multiattack", "description": "The pirate captain makes three Rapier or Pistol attacks."},
        ],
    )

    giant_crocodile = Creature(
        creature_type="monster",
        name="Giant Crocodile",
        max_hp=85, ac=14, speed=30,
        strength=21, dexterity=10, constitution=17,
        intelligence=2, wisdom=12, charisma=7,
        proficiency_bonus=3,
        saving_throw_proficiencies=[],
        skill_proficiencies={"stealth": "proficient"},
        reactions=[], bonus_actions=[],
        senses={}, languages=[],
        challenge_rating="5", experience_points=1800,
        creature_size="Large", creature_subtype="beast",
        hit_dice="9d12+27",
        actions=[
            {"name": "Bite", "attack_bonus": 8, "damage_dice": "3d10+5", "damage_type": "piercing", "range": "5ft"},
            {"name": "Tail", "attack_bonus": 8, "damage_dice": "2d8+5", "damage_type": "bludgeoning", "range": "10ft"},
        ],
        traits=[
            {"name": "Hold Breath", "description": "The crocodile can hold its breath for 30 minutes."},
            {"name": "Multiattack", "description": "The crocodile makes two attacks: one with its bite and one with its tail."},
        ],
    )

    cultist = Creature(
        creature_type="monster",
        name="Cultist",
        max_hp=40, ac=14, speed=30,
        strength=12, dexterity=14, constitution=12,
        intelligence=10, wisdom=14, charisma=10,
        proficiency_bonus=2,
        saving_throw_proficiencies=[],
        skill_proficiencies={"deception": "proficient", "religion": "proficient"},
        reactions=[], bonus_actions=[],
        senses={}, languages=["Common"],
        challenge_rating="2", experience_points=450,
        creature_size="Medium", creature_subtype="humanoid",
        hit_dice="6d8+12",
        actions=[
            {"name": "Scimitar", "attack_bonus": 4, "damage_dice": "1d6+2", "damage_type": "slashing", "range": "5ft"},
            {"name": "Light Crossbow", "attack_bonus": 4, "damage_dice": "1d8+2", "damage_type": "piercing", "range": "80/320ft"},
        ],
        traits=[
            {"name": "Multiattack", "description": "The cultist makes two Scimitar attacks."},
        ],
    )

    fiend_cultist = Creature(
        creature_type="monster",
        name="Fiend Cultist",
        max_hp=127, ac=16, speed=30,
        strength=19, dexterity=15, constitution=16,
        intelligence=12, wisdom=18, charisma=10,
        proficiency_bonus=3,
        saving_throw_proficiencies=["constitution", "wisdom"],
        skill_proficiencies={"perception": "proficient", "religion": "proficient"},
        reactions=[
            {"name": "Hellish Rebuke", "description": "Cast Hellish Rebuke when hit (not implemented)."},
        ],
        bonus_actions=[],
        senses={"darkvision": 90}, languages=["Abyssal", "Common", "Infernal"],
        challenge_rating="8", experience_points=3900,
        creature_size="Medium", creature_subtype="humanoid",
        hit_dice="17d8+51",
        spell_list=[spell_id("Scorching Ray"), spell_id("Fireball")],
        spell_slots={"2": {"max": 99, "current": 99}, "3": {"max": 2, "current": 2}},
        actions=[
            {"name": "Pact Axe", "attack_bonus": 7, "damage_dice": "1d12+4", "damage_type": "slashing", "range": "5ft"},
        ],
        traits=[
            {"name": "Multiattack", "description": "The cultist makes three Pact Axe attacks."},
            {"name": "Spellcasting", "description": "WIS-based spellcasting.", "spellcasting_ability": "wisdom"},
        ],
    )

    cultist_hierophant = Creature(
        creature_type="monster",
        name="Cultist Hierophant",
        max_hp=144, ac=16, speed=30,
        strength=14, dexterity=18, constitution=18,
        intelligence=13, wisdom=16, charisma=20,
        proficiency_bonus=4,
        saving_throw_proficiencies=["wisdom", "charisma"],
        skill_proficiencies={"perception": "proficient", "persuasion": "proficient", "religion": "proficient"},
        reactions=[], bonus_actions=[],
        senses={}, languages=["Celestial", "Common"],
        challenge_rating="10", experience_points=5900,
        creature_size="Medium", creature_subtype="humanoid",
        hit_dice="17d8+68",
        spell_list=[spell_id("Flame Strike"), spell_id("Dominate Person")],
        spell_slots={"5": {"max": 1, "current": 1}, "6": {"max": 1, "current": 1}},
        actions=[
            {"name": "Pact Blade", "attack_bonus": 9, "damage_dice": "2d6+5", "damage_type": "slashing", "range": "5ft"},
            {"name": "Radiant Ray", "attack_bonus": 9, "damage_dice": "4d12+5", "damage_type": "radiant", "range": "120ft"},
        ],
        traits=[
            {"name": "Multiattack", "description": "The cultist makes three Pact Blade or Radiant Ray attacks."},
            {"name": "Spellcasting", "description": "CHA-based spellcasting.", "spellcasting_ability": "charisma"},
        ],
    )

    mummy_lord = Creature(
        creature_type="monster",
        name="Mummy Lord",
        max_hp=187, ac=17, speed=30,
        strength=18, dexterity=10, constitution=17,
        intelligence=11, wisdom=19, charisma=16,
        proficiency_bonus=5,
        saving_throw_proficiencies=["intelligence", "wisdom"],
        skill_proficiencies={"history": "proficient", "perception": "proficient", "religion": "proficient"},
        damage_vulnerabilities=["fire"],
        damage_immunities=["necrotic", "poison"],
        condition_immunities=["charmed", "exhaustion", "frightened", "paralyzed", "poisoned"],
        reactions=[
            {"name": "Whirlwind of Sand", "description": "+2 AC and teleport 60ft (not implemented)."},
        ],
        bonus_actions=[],
        senses={"truesight": 60}, languages=["Common"],
        challenge_rating="15", experience_points=13000,
        creature_size="Medium", creature_subtype="undead",
        hit_dice="25d8+75",
        spell_list=[spell_id("Harm"), spell_id("Circle of Death")],
        spell_slots={"6": {"max": 2, "current": 2}},
        actions=[
            {"name": "Rotting Fist", "attack_bonus": 9, "damage_dice": "2d10+4", "damage_type": "bludgeoning", "range": "5ft"},
            {"name": "Channel Negative Energy", "attack_bonus": 9, "damage_dice": "6d6+4", "damage_type": "necrotic", "range": "60ft"},
            {
                "name": "Dreadful Glare",
                "description": "WIS save DC 17 or 6d6+4 psychic and Paralyzed.",
                "save_dc": 17,
                "save_ability": "wisdom",
                "damage_dice": "6d6+4",
                "damage_type": "psychic",
                "range": "60ft",
                "conditions": ["paralyzed"],
                "expires": "source_turn_start",
            },
        ],
        traits=[
            {"name": "Multiattack", "description": "The mummy makes one Rotting Fist or Channel Negative Energy attack and uses Dreadful Glare."},
            {"name": "Legendary Resistance", "description": "3/day, choose to succeed on a failed save."},
            {"name": "Magic Resistance", "description": "Advantage on saves against spells and magical effects."},
            {"name": "Spellcasting", "description": "WIS-based spellcasting.", "spellcasting_ability": "wisdom"},
        ],
        legendary_actions={
            "actions_per_round": 3,
            "list": [
                {"name": "Dread Command", "cost": 1, "description": "Cast Command (not implemented)."},
                {"name": "Glare", "cost": 1, "description": "Use Dreadful Glare."},
                {"name": "Necrotic Strike", "cost": 1, "description": "Make one Rotting Fist or Channel Negative Energy attack."},
            ],
        },
    )

    return {
        "goblin": goblin,
        "goblin_boss": goblin_boss,
        "pirate": pirate,
        "pirate_captain": pirate_captain,
        "giant_crocodile": giant_crocodile,
        "cultist": cultist,
        "fiend_cultist": fiend_cultist,
        "cultist_hierophant": cultist_hierophant,
        "mummy_lord": mummy_lord,
    }


def _enemy_roster(builder: str, monsters: dict[str, Creature]) -> list[tuple[Creature, str]]:
    if builder == "goblins":
        return (
            [(monsters["goblin"], "monsters")] * 4
            + [(monsters["goblin_boss"], "monsters")]
        )
    if builder == "pirates":
        return (
            [(monsters["pirate"], "monsters")] * 4
            + [(monsters["pirate_captain"], "monsters")]
            + [(monsters["giant_crocodile"], "monsters")]
        )
    if builder == "cultists":
        return (
            [(monsters["cultist"], "monsters")] * 5
            + [(monsters["fiend_cultist"], "monsters")]
            + [(monsters["cultist_hierophant"], "monsters")]
        )
    if builder == "mummy_lord":
        return (
            [(monsters["cultist_hierophant"], "monsters")] * 4
            + [(monsters["mummy_lord"], "monsters")]
        )
    raise ValueError(f"Unknown roster builder: {builder}")


def _class_roster_roster(
    roster: dict[str, Creature],
    monsters: dict[str, Creature],
) -> list[tuple[Creature, str]]:
    heroes = [(roster[k], "players") for k in roster]
    pirates = [(monsters["pirate"], "monsters")] * len(heroes)
    captains = [(monsters["pirate_captain"], "monsters")] * 4
    return heroes + pirates + captains


def _party_roster(party: dict[str, Creature]) -> list[tuple[Creature, str]]:
    return [
        (party["fighter"], "players"),
        (party["wizard"], "players"),
        (party["rogue"], "players"),
        (party["cleric"], "players"),
    ]


def _create_maps(db) -> tuple[dict[str, Map], dict[str, set[tuple[int, int]]]]:
    maps: dict[str, Map] = {}
    blocked_by_name: dict[str, set[tuple[int, int]]] = {
        "Open Field": set(),
        "Castle Gate": set(),
    }

    open_field = Map(name="Open Field", width=20, height=20)
    db.add(open_field)
    db.flush()
    maps["Open Field"] = open_field

    dc_size = 12
    dungeon_corridors = Map(name="Dungeon Corridors", width=dc_size, height=dc_size)
    db.add(dungeon_corridors)
    db.flush()
    dc_pillar_origin = dc_size - 4
    pillar_positions = [(1, 1), (dc_pillar_origin, 1), (1, dc_pillar_origin), (dc_pillar_origin, dc_pillar_origin)]
    db.add_all([
        MapObject(map_id=dungeon_corridors.id, label="Stone Pillar", x=x, y=y, cell_width=3, cell_height=3, blocks_movement=True, is_difficult_terrain=False)
        for x, y in pillar_positions
    ])
    maps["Dungeon Corridors"] = dungeon_corridors
    dc_blocked: set[tuple[int, int]] = set()
    for x, y in pillar_positions:
        dc_blocked |= _object_cells(x, y, 3, 3)
    blocked_by_name["Dungeon Corridors"] = dc_blocked

    castle_gate = Map(name="Castle Gate", width=20, height=20)
    db.add(castle_gate)
    db.flush()
    db.add_all([
        MapObject(map_id=castle_gate.id, label="Stone Wall", x=8, y=2, cell_width=3, cell_height=7, blocks_movement=True, is_difficult_terrain=False),
        MapObject(map_id=castle_gate.id, label="Stone Wall", x=8, y=11, cell_width=3, cell_height=7, blocks_movement=True, is_difficult_terrain=False),
    ])
    db.add_all(_edge_difficult_terrain(castle_gate.id, 20, 20))
    maps["Castle Gate"] = castle_gate

    cc_size = 20
    chaotic_cavern = Map(name="Chaotic Cavern", width=cc_size, height=cc_size)
    db.add(chaotic_cavern)
    db.flush()
    rock_positions = _scatter_rocks(cc_size, cc_size, count=20, seed=301)
    db.add_all([
        MapObject(map_id=chaotic_cavern.id, label="Rock", x=x, y=y, cell_width=1, cell_height=1, blocks_movement=True, is_difficult_terrain=False)
        for x, y in rock_positions
    ])
    cc_blocked = set(rock_positions)
    terrain_patch_origins = _scatter_terrain_patches(cc_size, cc_size, count=12, patch_size=2, seed=302, blocked=cc_blocked)
    db.add_all([
        TerrainCell(map_id=chaotic_cavern.id, x=ox + dx, y=oy + dy, is_difficult_terrain=True)
        for ox, oy in terrain_patch_origins
        for dx in range(2)
        for dy in range(2)
    ])
    maps["Chaotic Cavern"] = chaotic_cavern
    blocked_by_name["Chaotic Cavern"] = cc_blocked

    lab_floor = Map(name="Lab Floor", width=8, height=8)
    db.add(lab_floor)
    db.flush()
    maps["Lab Floor"] = lab_floor
    blocked_by_name["Lab Floor"] = set()

    db.flush()
    return maps, blocked_by_name


# ---------------------------------------------------------------------------
# Seed entry point
# ---------------------------------------------------------------------------

def seed(reset: bool = False):
    if reset:
        print("Dropping all tables...")
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        _seed(db)
        db.commit()
        print("Seed complete.")
    except Exception as e:
        db.rollback()
        print(f"Seed failed: {e}")
        raise
    finally:
        db.close()


def _seed(db):
    if db.query(Encounter).filter_by(name="Tier I").first():
        print("  Seed data already present — skipping.")
        return

    print(f"  Inserting {len(SPELL_CATALOGUE)} spells...")
    for spell_data in SPELL_CATALOGUE:
        existing = db.query(Spell).filter_by(name=spell_data["name"]).first()
        if not existing:
            db.add(Spell(**spell_data))
    db.flush()

    def spell_id(name: str) -> int:
        s = db.query(Spell).filter_by(name=name).first()
        if not s:
            raise ValueError(f"Spell '{name}' not found after insert")
        return s.id

    monsters = _build_monsters(spell_id)
    db.add_all(monsters.values())
    db.flush()

    parties: dict[int, dict[str, Creature]] = {}
    for level in (1, 5, 9, 13):
        party = _build_party(level, spell_id)
        db.add_all(party.values())
        parties[level] = party
    db.flush()

    maps, blocked_by_name = _create_maps(db)

    for cfg in _ENCOUNTER_CONFIGS:
        map_obj = maps[cfg["map_name"]]
        encounter = Encounter(
            name=cfg["encounter_name"],
            description=cfg["description"],
            map_id=map_obj.id,
        )
        db.add(encounter)
        db.flush()

        party = parties[cfg["level"]]
        roster = _party_roster(party) + _enemy_roster(cfg["roster_builder"], monsters)

        if cfg.get("fixed_placements"):
            m = monsters
            _add_placements(db, encounter.id, [
                (party["fighter"], 2, 5, "players"),
                (party["wizard"], 2, 8, "players"),
                (party["rogue"], 2, 11, "players"),
                (party["cleric"], 2, 14, "players"),
                (m["cultist"], 14, 4, "monsters"),
                (m["cultist"], 15, 7, "monsters"),
                (m["cultist"], 14, 10, "monsters"),
                (m["cultist"], 15, 13, "monsters"),
                (m["cultist"], 14, 16, "monsters"),
                (m["fiend_cultist"], 17, 8, "monsters"),
                (m["cultist_hierophant"], 16, 10, "monsters"),
            ])
        else:
            blocked = blocked_by_name[cfg["map_name"]]
            _scatter_placements(
                db, encounter.id, roster,
                map_obj.width, map_obj.height,
                blocked, cfg["scatter_seed"],
            )

    # Class Roster Test — 11 distinct PC templates vs 11 pirates + 4 captains
    roster_level = 9
    class_roster = build_class_roster(roster_level, spell_id, parties[roster_level])
    extra_keys = ["barbarian", "bard", "monk", "paladin", "ranger", "sorcerer", "warlock"]
    db.add_all([class_roster[k] for k in extra_keys])
    db.flush()

    open_field = maps["Open Field"]
    roster_encounter = Encounter(
        name="Class Roster Test",
        description="All eleven PC class templates (level 9) vs pirates and four pirate captains on open ground.",
        map_id=open_field.id,
    )
    db.add(roster_encounter)
    db.flush()
    _scatter_placements(
        db, roster_encounter.id,
        _class_roster_roster(class_roster, monsters),
        open_field.width, open_field.height,
        blocked_by_name["Open Field"], 501,
    )

    # Damage Modifiers Lab — short fight to verify resist / vuln / immune in replay
    lab = _build_damage_mod_lab_creatures(spell_id)
    db.add_all(lab.values())
    db.flush()

    lab_map = maps["Lab Floor"]
    lab_encounter = Encounter(
        name="Damage Modifiers Lab",
        description=(
            "Phase 1.1 verification: Lab Caster vs two immobile dummies — "
            "fire resistance + poison/necrotic/force immunity, and fire vulnerability. "
            "Watch log notes resisted / vulnerable / immune."
        ),
        map_id=lab_map.id,
    )
    db.add(lab_encounter)
    db.flush()
    # Fixed long-range placements: dummies are speed 0; caster stays at cantrip/spell range.
    _add_placements(db, lab_encounter.id, [
        (lab["lab_caster"], 0, 4, "players"),
        (lab["ember_dummy"], 7, 2, "monsters"),
        (lab["ashen_dummy"], 7, 6, "monsters"),
    ])

    print("  Created: 4 tiered parties (levels 1, 5, 9, 13)")
    print(f"  Created: {len(monsters)} monster templates + {len(lab) - 1} lab dummies + Lab Caster")
    print("  Created: 7 additional class PC templates (Barbarian–Warlock)")
    print("  Created: Maps — Open Field, Dungeon Corridors, Castle Gate, Chaotic Cavern, Lab Floor")
    print("  Created: Encounters — Tier I–IV, Class Roster Test, Damage Modifiers Lab")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed the database with default encounters.")
    parser.add_argument("--reset", action="store_true", help="Drop all tables before seeding")
    args = parser.parse_args()
    seed(reset=args.reset)
