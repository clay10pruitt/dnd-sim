"""
Seed script: inserts a default test encounter into the database.

Run from the backend/ directory with the venv active:
    python seed.py

Creates:
  - 4 Player Characters (Fighter, Wizard, Rogue, Cleric)
  - 4 standard Goblins
  - 1 Goblin Boss
  - 1 Map (20×20) with a stone wall and a patch of difficult terrain
  - 1 Encounter placing PCs on the left and goblins on the right
"""
import sys
import os

# Ensure the backend package root is on the path when run directly
sys.path.insert(0, os.path.dirname(__file__))

from database import SessionLocal, Base, engine
from models.creature import Creature
from models.map import Map, MapObject, TerrainCell
from models.encounter import Encounter, EncounterCreature

Base.metadata.create_all(bind=engine)


def seed():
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
    # Guard: skip entirely if the seed data is already present
    if db.query(Creature).filter_by(name="Aldric the Fighter").first():  # idempotency guard
        print("  Seed data already present — skipping.")
        return

    # ------------------------------------------------------------------
    # Player Characters
    # ------------------------------------------------------------------

    fighter = Creature(
        creature_type="pc",
        name="Aldric the Fighter",
        max_hp=44, ac=18, speed=30,
        strength=18, dexterity=12, constitution=16,
        intelligence=10, wisdom=10, charisma=10,
        proficiency_bonus=3,
        saving_throw_proficiencies=["strength", "constitution"],
        skill_proficiencies={"athletics": "proficient", "perception": "proficient"},
        reactions=[{"name": "Protection", "description": "Impose disadvantage on an attack against an adjacent ally (shield required)."}],
        bonus_actions=[],
        senses={}, languages=["Common"],
        pc_class="Fighter", pc_subclass="Champion", level=5,
        race="Human", background="Soldier", alignment="Lawful Good",
        equipment=[
            {"name": "Longsword", "type": "weapon", "equipped": True, "damage_dice": "1d8", "damage_type": "slashing", "properties": ["versatile"]},
            {"name": "Shield", "type": "armor", "equipped": True},
            {"name": "Chain Mail", "type": "armor", "equipped": True},
        ],
        class_features=[
            {"name": "Action Surge", "description": "Once per short rest, take one additional action on your turn.", "action_type": "action", "uses_per_rest": 1, "current_uses": 0},
            {"name": "Second Wind", "description": "Regain 1d10+5 HP as a bonus action once per short rest.", "action_type": "bonus_action", "uses_per_rest": 1, "current_uses": 0},
        ],
        inspiration=False, exhaustion_level=0,
    )

    wizard = Creature(
        creature_type="pc",
        name="Sylara the Wizard",
        max_hp=28, ac=13, speed=30,
        strength=8, dexterity=14, constitution=14,
        intelligence=18, wisdom=12, charisma=10,
        proficiency_bonus=3,
        saving_throw_proficiencies=["intelligence", "wisdom"],
        skill_proficiencies={"arcana": "expert", "history": "proficient", "investigation": "proficient"},
        reactions=[],
        bonus_actions=[],
        senses={}, languages=["Common", "Elvish", "Draconic"],
        pc_class="Wizard", pc_subclass="School of Evocation", level=5,
        race="High Elf", background="Sage", alignment="Neutral Good",
        spell_slots={"1": {"max": 4, "current": 4}, "2": {"max": 3, "current": 3}, "3": {"max": 2, "current": 2}},
        spell_list=[
            {"name": "Fireball", "level": 3, "damage_dice": "8d6", "damage_type": "fire", "concentration": False},
            {"name": "Magic Missile", "level": 1, "damage_dice": "3d4+3", "damage_type": "force", "concentration": False},
            {"name": "Thunderwave", "level": 1, "damage_dice": "2d8", "damage_type": "thunder", "concentration": False},
            {"name": "Hold Person", "level": 2, "description": "Paralyze a humanoid (WIS DC 15).", "concentration": True},
            {"name": "Fire Bolt", "level": 0, "damage_dice": "2d10", "damage_type": "fire", "concentration": False},
        ],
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
        max_hp=32, ac=15, speed=30,
        strength=10, dexterity=18, constitution=14,
        intelligence=12, wisdom=12, charisma=14,
        proficiency_bonus=3,
        saving_throw_proficiencies=["dexterity", "intelligence"],
        skill_proficiencies={"stealth": "expert", "perception": "proficient", "sleight_of_hand": "proficient", "acrobatics": "proficient"},
        reactions=[{"name": "Uncanny Dodge", "description": "When an attacker hits you, halve the attack's damage against you."}],
        bonus_actions=[{"name": "Cunning Action", "description": "Take Dash, Disengage, or Hide as a bonus action."}],
        senses={}, languages=["Common", "Thieves' Cant"],
        pc_class="Rogue", pc_subclass="Arcane Trickster", level=5,
        race="Halfling", background="Criminal", alignment="Chaotic Neutral",
        equipment=[
            {"name": "Shortsword", "type": "weapon", "equipped": True, "damage_dice": "1d6", "damage_type": "piercing", "properties": ["finesse", "light"]},
            {"name": "Shortbow", "type": "weapon", "equipped": True, "damage_dice": "1d6", "damage_type": "piercing", "ranged": True, "range": "80/320ft", "properties": ["ammunition", "two-handed"]},
            {"name": "Dagger", "type": "weapon", "equipped": True, "damage_dice": "1d4", "damage_type": "piercing", "properties": ["finesse", "light", "thrown"]},
            {"name": "Leather Armor", "type": "armor", "equipped": True},
        ],
        class_features=[
            {"name": "Sneak Attack", "description": "Deal 3d6 extra damage once per turn when you have advantage or an ally is adjacent to target.", "action_type": "passive"},
        ],
        inspiration=False, exhaustion_level=0,
    )

    cleric = Creature(
        creature_type="pc",
        name="Orin the Cleric",
        max_hp=36, ac=16, speed=30,
        strength=14, dexterity=10, constitution=14,
        intelligence=10, wisdom=18, charisma=12,
        proficiency_bonus=3,
        saving_throw_proficiencies=["wisdom", "charisma"],
        skill_proficiencies={"medicine": "proficient", "insight": "proficient", "religion": "proficient"},
        reactions=[],
        bonus_actions=[],
        senses={}, languages=["Common", "Celestial"],
        pc_class="Cleric", pc_subclass="Life Domain", level=5,
        race="Dwarf", background="Acolyte", alignment="Lawful Good",
        spell_slots={"1": {"max": 4, "current": 4}, "2": {"max": 3, "current": 3}, "3": {"max": 2, "current": 2}},
        spell_list=[
            {"name": "Cure Wounds", "level": 1, "description": "Restore 1d8+4 HP on touch.", "concentration": False},
            {"name": "Healing Word", "level": 1, "description": "Restore 1d4+4 HP at range as a bonus action.", "concentration": False},
            {"name": "Sacred Flame", "level": 0, "damage_dice": "1d8", "damage_type": "radiant", "concentration": False},
            {"name": "Guiding Bolt", "level": 1, "damage_dice": "4d6", "damage_type": "radiant", "concentration": False},
            {"name": "Spiritual Weapon", "level": 2, "damage_dice": "1d8+4", "damage_type": "radiant", "concentration": False},
        ],
        equipment=[
            {"name": "Warhammer", "type": "weapon", "equipped": True, "damage_dice": "1d8", "damage_type": "bludgeoning", "properties": ["versatile"]},
            {"name": "Chain Mail", "type": "armor", "equipped": True},
            {"name": "Holy Symbol", "type": "focus", "equipped": True},
        ],
        class_features=[
            {"name": "Channel Divinity: Turn Undead", "description": "Undead within 30ft must make a WIS save or be turned.", "action_type": "action", "uses_per_rest": 2, "current_uses": 0},
            {"name": "Channel Divinity: Preserve Life", "description": "Distribute 25 HP of healing among creatures within 30ft (Life Domain).", "action_type": "action", "uses_per_rest": 2, "current_uses": 0},
        ],
        inspiration=False, exhaustion_level=0,
    )

    db.add_all([fighter, wizard, rogue, cleric])
    db.flush()

    # ------------------------------------------------------------------
    # Goblins (×4)
    # ------------------------------------------------------------------

    goblin_stats = dict(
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

    goblin = Creature(name="Goblin", **goblin_stats)
    db.add(goblin)
    db.flush()

    # ------------------------------------------------------------------
    # Goblin Boss
    # ------------------------------------------------------------------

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
            {"name": "Multiattack", "description": "The goblin boss makes two attacks with its Mace."},
            {"name": "Mace", "attack_bonus": 2, "damage_dice": "1d6", "damage_type": "bludgeoning", "range": "5ft"},
            {"name": "Javelin", "attack_bonus": 2, "damage_dice": "1d6", "damage_type": "piercing", "range": "30/120ft"},
        ],
        traits=[
            {"name": "Multiattack", "description": "The goblin boss makes two mace attacks on its turn."},
        ],
    )
    db.add(goblin_boss)
    db.flush()

    # ------------------------------------------------------------------
    # Map: "Dungeon Corridor" (20×20)
    # ------------------------------------------------------------------
    # Layout:
    #   - A stone wall running roughly through the middle (cols 8–10, rows 3–16)
    #     with a gap at row 9–10 to allow passage
    #   - Difficult terrain patch in the bottom-right corner (cols 13–17, rows 14–18)

    game_map = Map(name="Dungeon Corridor", width=20, height=20)
    db.add(game_map)
    db.flush()

    # Stone wall (blocking, 3 wide × 14 tall) with a 2-cell gap in the middle
    wall_top = MapObject(
        map_id=game_map.id, label="Stone Wall",
        x=8, y=2, cell_width=3, cell_height=7,
        blocks_movement=True, is_difficult_terrain=False,
    )
    wall_bottom = MapObject(
        map_id=game_map.id, label="Stone Wall",
        x=8, y=11, cell_width=3, cell_height=7,
        blocks_movement=True, is_difficult_terrain=False,
    )
    db.add_all([wall_top, wall_bottom])

    # Difficult terrain: rubble in bottom-right corner (5×5 patch)
    terrain_cells = [
        TerrainCell(map_id=game_map.id, x=x, y=y, is_difficult_terrain=True)
        for x in range(13, 18)
        for y in range(14, 19)
    ]
    db.add_all(terrain_cells)
    db.flush()

    # ------------------------------------------------------------------
    # Encounter: "Test Encounter"
    # PCs on the left side (cols 1–4), goblins on the right (cols 14–18)
    # ------------------------------------------------------------------

    encounter = Encounter(name="Test Encounter", map_id=game_map.id)
    db.add(encounter)
    db.flush()

    pc_positions = [(2, 5), (2, 8), (2, 11), (2, 14)]
    goblin_positions = [(15, 4), (17, 7), (15, 12), (17, 15)]
    boss_position = (16, 10)

    placements = []
    for pc, (x, y) in zip([fighter, wizard, rogue, cleric], pc_positions):
        placements.append(EncounterCreature(
            encounter_id=encounter.id,
            creature_id=pc.id,
            start_x=x, start_y=y,
            team="players",
        ))
    # Four placements all referencing the single goblin template
    for (x, y) in goblin_positions:
        placements.append(EncounterCreature(
            encounter_id=encounter.id,
            creature_id=goblin.id,
            start_x=x, start_y=y,
            team="monsters",
        ))
    placements.append(EncounterCreature(
        encounter_id=encounter.id,
        creature_id=goblin_boss.id,
        start_x=boss_position[0], start_y=boss_position[1],
        team="monsters",
    ))
    db.add_all(placements)

    print(f"  Created: Fighter (id={fighter.id}), Wizard (id={wizard.id}), "
          f"Rogue (id={rogue.id}), Cleric (id={cleric.id})")
    print(f"  Created: Goblin template (id={goblin.id}, ×4 placements), Goblin Boss (id={goblin_boss.id})")
    print(f"  Created: Map '{game_map.name}' (id={game_map.id})")
    print(f"  Created: Encounter '{encounter.name}' (id={encounter.id})")


if __name__ == "__main__":
    seed()
