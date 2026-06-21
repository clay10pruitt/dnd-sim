"""
Seed script: inserts default encounters into the database.

Run from the backend/ directory with the venv active:
    python seed.py
    python seed.py --reset   # drop all tables and re-seed

Creates:
  - 4 Player Characters (Fighter, Wizard, Rogue, Cleric)
  - 4 standard Goblins
  - 1 Goblin Boss
  - 4 Maps (Castle Gate, Dungeon Corridors, Chaotic Cavern, Open Field)
  - 4 Encounters with creature placements
"""
import argparse
import os
import random
import sys

# Ensure the backend package root is on the path when run directly
sys.path.insert(0, os.path.dirname(__file__))

from database import Base, SessionLocal, engine
from models.creature import Creature
from models.encounter import Encounter, EncounterCreature
from models.map import Map, MapObject, TerrainCell

Base.metadata.create_all(bind=engine)


def _add_placements(
    db,
    encounter_id: int,
    fighter,
    wizard,
    rogue,
    cleric,
    goblin,
    goblin_boss,
    positions: list[tuple],
) -> None:
    """Add creature placements from (creature_key, x, y, team) tuples."""
    creatures = {
        "fighter": fighter,
        "wizard": wizard,
        "rogue": rogue,
        "cleric": cleric,
        "goblin": goblin,
        "goblin_boss": goblin_boss,
    }
    placements = [
        EncounterCreature(
            encounter_id=encounter_id,
            creature_id=creatures[key].id,
            start_x=x,
            start_y=y,
            team=team,
        )
        for key, x, y, team in positions
    ]
    db.add_all(placements)


def _edge_difficult_terrain(map_id: int, width: int, height: int) -> list[TerrainCell]:
    """Difficult terrain on the top two and bottom two rows."""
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
    """Pick random passable cells for creature placement."""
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
    """Scatter non-overlapping 1×1 blocking rocks."""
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
    """Scatter non-overlapping patch origins for difficult terrain."""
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


_CREATURE_ROSTER = [
    ("fighter", "players"),
    ("wizard", "players"),
    ("rogue", "players"),
    ("cleric", "players"),
    ("goblin", "monsters"),
    ("goblin", "monsters"),
    ("goblin", "monsters"),
    ("goblin", "monsters"),
    ("goblin_boss", "monsters"),
]


def _scatter_encounter_placements(
    db,
    encounter_id: int,
    fighter,
    wizard,
    rogue,
    cleric,
    goblin,
    goblin_boss,
    width: int,
    height: int,
    blocked: set[tuple[int, int]],
    seed: int,
) -> None:
    positions = _scatter_positions(width, height, blocked, len(_CREATURE_ROSTER), seed)
    placements = [
        (key, x, y, team)
        for (key, team), (x, y) in zip(_CREATURE_ROSTER, positions)
    ]
    _add_placements(
        db, encounter_id, fighter, wizard, rogue, cleric, goblin, goblin_boss, placements
    )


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
            {"name": "Hold Person", "level": 2, "description": "Paralyze a humanoid (WIS DC 15).", "concentration": True, "control": True},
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
            {"name": "Cure Wounds", "level": 1, "description": "Restore 1d8+4 HP on touch.", "concentration": False, "healing": True, "healing_dice": "1d8+4"},
            {"name": "Healing Word", "level": 1, "description": "Restore 1d4+4 HP at range as a bonus action.", "concentration": False, "healing": True, "healing_dice": "1d4+4"},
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
    # Map 1: "Castle Gate" (20×20)
    # ------------------------------------------------------------------
    # Stone wall through the middle (cols 8–10) with a 2-cell gap at rows 9–10.
    # Difficult terrain on the top two and bottom two rows.

    castle_gate = Map(name="Castle Gate", width=20, height=20)
    db.add(castle_gate)
    db.flush()

    db.add_all([
        MapObject(
            map_id=castle_gate.id, label="Stone Wall",
            x=8, y=2, cell_width=3, cell_height=7,
            blocks_movement=True, is_difficult_terrain=False,
        ),
        MapObject(
            map_id=castle_gate.id, label="Stone Wall",
            x=8, y=11, cell_width=3, cell_height=7,
            blocks_movement=True, is_difficult_terrain=False,
        ),
    ])
    db.add_all(_edge_difficult_terrain(castle_gate.id, 20, 20))
    db.flush()

    encounter_castle_gate = Encounter(name="Castle Gate", map_id=castle_gate.id)
    db.add(encounter_castle_gate)
    db.flush()

    _add_placements(db, encounter_castle_gate.id, fighter, wizard, rogue, cleric, goblin, goblin_boss, [
        ("fighter", 2, 5, "players"),
        ("wizard", 2, 8, "players"),
        ("rogue", 2, 11, "players"),
        ("cleric", 2, 14, "players"),
        ("goblin", 15, 4, "monsters"),
        ("goblin", 17, 7, "monsters"),
        ("goblin", 15, 12, "monsters"),
        ("goblin", 17, 15, "monsters"),
        ("goblin_boss", 16, 10, "monsters"),
    ])

    # ------------------------------------------------------------------
    # Map 2: "Dungeon Corridors" (12×12)
    # ------------------------------------------------------------------
    # Four 3×3 pillars one row/column in from each corner.

    dc_size = 12
    dungeon_corridors = Map(name="Dungeon Corridors", width=dc_size, height=dc_size)
    db.add(dungeon_corridors)
    db.flush()

    dc_pillar_origin = dc_size - 4  # one row/col in from edge for a 3×3 pillar
    pillar_positions = [(1, 1), (dc_pillar_origin, 1), (1, dc_pillar_origin), (dc_pillar_origin, dc_pillar_origin)]
    db.add_all([
        MapObject(
            map_id=dungeon_corridors.id, label="Stone Pillar",
            x=x, y=y, cell_width=3, cell_height=3,
            blocks_movement=True, is_difficult_terrain=False,
        )
        for x, y in pillar_positions
    ])
    db.flush()

    dc_blocked = set()
    for x, y in pillar_positions:
        dc_blocked |= _object_cells(x, y, 3, 3)

    encounter_dungeon_corridors = Encounter(name="Dungeon Corridors", map_id=dungeon_corridors.id)
    db.add(encounter_dungeon_corridors)
    db.flush()

    _scatter_encounter_placements(
        db, encounter_dungeon_corridors.id,
        fighter, wizard, rogue, cleric, goblin, goblin_boss,
        dc_size, dc_size, dc_blocked, seed=201,
    )

    # ------------------------------------------------------------------
    # Map 3: "Chaotic Cavern" (20×20)
    # ------------------------------------------------------------------
    # Scattered 1×1 rocks and 2×2 difficult terrain patches.

    chaotic_cavern = Map(name="Chaotic Cavern", width=20, height=20)
    db.add(chaotic_cavern)
    db.flush()

    cc_size = 20
    rock_positions = _scatter_rocks(cc_size, cc_size, count=20, seed=301)
    db.add_all([
        MapObject(
            map_id=chaotic_cavern.id, label="Rock",
            x=x, y=y, cell_width=1, cell_height=1,
            blocks_movement=True, is_difficult_terrain=False,
        )
        for x, y in rock_positions
    ])

    cc_blocked = set(rock_positions)
    terrain_patch_origins = _scatter_terrain_patches(
        cc_size, cc_size, count=12, patch_size=2, seed=302, blocked=cc_blocked,
    )
    db.add_all([
        TerrainCell(map_id=chaotic_cavern.id, x=ox + dx, y=oy + dy, is_difficult_terrain=True)
        for ox, oy in terrain_patch_origins
        for dx in range(2)
        for dy in range(2)
    ])
    db.flush()

    encounter_chaotic_cavern = Encounter(name="Chaotic Cavern", map_id=chaotic_cavern.id)
    db.add(encounter_chaotic_cavern)
    db.flush()

    _scatter_encounter_placements(
        db, encounter_chaotic_cavern.id,
        fighter, wizard, rogue, cleric, goblin, goblin_boss,
        cc_size, cc_size, cc_blocked, seed=303,
    )

    # ------------------------------------------------------------------
    # Map 4: "Open Field" (20×20)
    # ------------------------------------------------------------------
    # No objects or difficult terrain.

    open_field = Map(name="Open Field", width=20, height=20)
    db.add(open_field)
    db.flush()

    encounter_open_field = Encounter(name="Open Field", map_id=open_field.id)
    db.add(encounter_open_field)
    db.flush()

    _scatter_encounter_placements(
        db, encounter_open_field.id,
        fighter, wizard, rogue, cleric, goblin, goblin_boss,
        20, 20, set(), seed=401,
    )

    print(f"  Created: Fighter (id={fighter.id}), Wizard (id={wizard.id}), "
          f"Rogue (id={rogue.id}), Cleric (id={cleric.id})")
    print(f"  Created: Goblin template (id={goblin.id}, ×4 placements each), Goblin Boss (id={goblin_boss.id})")
    print(f"  Created: Map '{castle_gate.name}' (id={castle_gate.id})")
    print(f"  Created: Map '{dungeon_corridors.name}' (id={dungeon_corridors.id})")
    print(f"  Created: Map '{chaotic_cavern.name}' (id={chaotic_cavern.id})")
    print(f"  Created: Map '{open_field.name}' (id={open_field.id})")
    print("  Created: Encounters — Castle Gate, Dungeon Corridors, Chaotic Cavern, Open Field")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed the database with default encounters.")
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Drop all tables before seeding",
    )
    args = parser.parse_args()
    seed(reset=args.reset)
