"""PC class templates for the seven classes beyond the tier-I–IV core four."""
from __future__ import annotations

from collections.abc import Callable

from engine.actions.bonus import LayOnHandsAction
from engine.actions.feature import BardicInspirationAction, RageAction
from engine.features.passives import BarbarianExtraAttack, ChannelDivinity, KiPool
from models.creature import Creature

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
        "5": {"max": 2, "current": 2},
    },
    13: {
        "1": {"max": 4, "current": 4},
        "2": {"max": 3, "current": 3},
        "3": {"max": 3, "current": 3},
        "4": {"max": 3, "current": 3},
        "5": {"max": 2, "current": 2},
        "6": {"max": 1, "current": 1},
        "7": {"max": 1, "current": 1},
    },
}

_PACT_SLOTS: dict[int, dict] = {
    1: {"1": {"max": 1, "current": 1}},
    5: {"1": {"max": 2, "current": 2}, "2": {"max": 2, "current": 2}},
    9: {
        "1": {"max": 2, "current": 2},
        "2": {"max": 2, "current": 2},
        "3": {"max": 2, "current": 2},
        "4": {"max": 1, "current": 1},
        "5": {"max": 1, "current": 1},
    },
    13: {
        "1": {"max": 2, "current": 2},
        "2": {"max": 2, "current": 2},
        "3": {"max": 2, "current": 2},
        "4": {"max": 2, "current": 2},
        "5": {"max": 2, "current": 2},
    },
}

_BARBARIAN_STATS = {
    1: {"max_hp": 14, "ac": 14, "pb": 2, "strength": 16, "constitution": 14},
    5: {"max_hp": 44, "ac": 15, "pb": 3, "strength": 18, "constitution": 16},
    9: {"max_hp": 72, "ac": 16, "pb": 4, "strength": 18, "constitution": 16},
    13: {"max_hp": 104, "ac": 17, "pb": 5, "strength": 20, "constitution": 18},
}

_BARD_STATS = {
    1: {"max_hp": 10, "ac": 13, "pb": 2, "charisma": 16, "constitution": 12},
    5: {"max_hp": 32, "ac": 14, "pb": 3, "charisma": 18, "constitution": 14},
    9: {"max_hp": 52, "ac": 15, "pb": 4, "charisma": 18, "constitution": 14},
    13: {"max_hp": 78, "ac": 16, "pb": 5, "charisma": 20, "constitution": 16},
}

_MONK_STATS = {
    1: {"max_hp": 10, "ac": 15, "pb": 2, "dexterity": 16, "wisdom": 14},
    5: {"max_hp": 32, "ac": 16, "pb": 3, "dexterity": 18, "wisdom": 16},
    9: {"max_hp": 52, "ac": 17, "pb": 4, "dexterity": 18, "wisdom": 16},
    13: {"max_hp": 78, "ac": 18, "pb": 5, "dexterity": 20, "wisdom": 18},
}

_PALADIN_STATS = {
    1: {"max_hp": 12, "ac": 18, "pb": 2, "strength": 16, "charisma": 14},
    5: {"max_hp": 40, "ac": 18, "pb": 3, "strength": 18, "charisma": 14},
    9: {"max_hp": 64, "ac": 19, "pb": 4, "strength": 18, "charisma": 16},
    13: {"max_hp": 96, "ac": 20, "pb": 5, "strength": 20, "charisma": 16},
}

_RANGER_STATS = {
    1: {"max_hp": 12, "ac": 15, "pb": 2, "dexterity": 16, "wisdom": 14},
    5: {"max_hp": 38, "ac": 16, "pb": 3, "dexterity": 18, "wisdom": 14},
    9: {"max_hp": 60, "ac": 17, "pb": 4, "dexterity": 18, "wisdom": 16},
    13: {"max_hp": 90, "ac": 18, "pb": 5, "dexterity": 20, "wisdom": 16},
}

_SORCERER_STATS = {
    1: {"max_hp": 8, "ac": 12, "pb": 2, "charisma": 16, "constitution": 14},
    5: {"max_hp": 28, "ac": 13, "pb": 3, "charisma": 18, "constitution": 14},
    9: {"max_hp": 48, "ac": 14, "pb": 4, "charisma": 18, "constitution": 14},
    13: {"max_hp": 72, "ac": 15, "pb": 5, "charisma": 20, "constitution": 16},
}

_WARLOCK_STATS = {
    1: {"max_hp": 10, "ac": 13, "pb": 2, "charisma": 16, "constitution": 14},
    5: {"max_hp": 34, "ac": 14, "pb": 3, "charisma": 18, "constitution": 14},
    9: {"max_hp": 54, "ac": 15, "pb": 4, "charisma": 18, "constitution": 14},
    13: {"max_hp": 80, "ac": 16, "pb": 5, "charisma": 20, "constitution": 16},
}

_BARD_SPELLS: dict[int, list[str]] = {
    1: ["Fire Bolt", "Ray of Frost", "Magic Missile", "Thunderwave"],
    5: ["Scorching Ray", "Hold Person", "Misty Step", "Fireball"],
    9: ["Blight", "Ice Storm", "Wall of Fire"],
    13: ["Chain Lightning", "Cone of Cold"],
}

_PALADIN_SPELLS: dict[int, list[str]] = {
    1: ["Sacred Flame", "Cure Wounds", "Bless", "Guiding Bolt"],
    5: ["Spiritual Weapon", "Hold Person", "Blindness/Deafness", "Spirit Guardians"],
    9: ["Banishment", "Flame Strike", "Hold Monster"],
    13: ["Harm", "Blade Barrier", "Heal"],
}

_RANGER_SPELLS: dict[int, list[str]] = {
    1: ["Fire Bolt", "Magic Missile", "Cure Wounds", "Guiding Bolt"],
    5: ["Scorching Ray", "Hold Person", "Lightning Bolt"],
    9: ["Blight", "Ice Storm"],
    13: ["Chain Lightning", "Cone of Cold"],
}

_SORCERER_SPELLS: dict[int, list[str]] = {
    1: ["Fire Bolt", "Ray of Frost", "Magic Missile", "Burning Hands"],
    5: ["Scorching Ray", "Hold Person", "Fireball"],
    9: ["Blight", "Ice Storm"],
    13: ["Chain Lightning", "Cone of Cold"],
}

_WARLOCK_SPELLS: dict[int, list[str]] = {
    1: ["Eldritch Blast", "Fire Bolt", "Magic Missile"],
    5: ["Hold Person", "Misty Step", "Fireball"],
    9: ["Blight", "Banishment"],
    13: ["Cone of Cold", "Wall of Fire"],
}


def _cumulative(spell_map: dict[int, list[str]], level: int) -> list[str]:
    names: list[str] = []
    for tier in (1, 5, 9, 13):
        if level >= tier:
            names.extend(spell_map.get(tier, []))
    return names


def _tier_stats(stats: dict, level: int) -> dict:
    for tier in (13, 9, 5, 1):
        if level >= tier:
            return stats[tier]
    return stats[1]


def build_class_roster(level: int, spell_id: Callable[[str], int], party: dict[str, Creature]) -> dict[str, Creature]:
    return {
        **party,
        "barbarian": build_barbarian(level, spell_id),
        "bard": build_bard(level, spell_id),
        "monk": build_monk(level, spell_id),
        "paladin": build_paladin(level, spell_id),
        "ranger": build_ranger(level, spell_id),
        "sorcerer": build_sorcerer(level, spell_id),
        "warlock": build_warlock(level, spell_id),
    }


def build_barbarian(level: int, spell_id: Callable[[str], int]) -> Creature:
    s = _tier_stats(_BARBARIAN_STATS, level)
    features: list[dict] = [{
        "name": "Rage",
        "description": f"Enter Rage for +{RageAction.damage_bonus(level)} melee damage and B/P/S resistance.",
        "action_type": "bonus_action",
        "uses_per_rest": RageAction.max_uses(level),
        "current_uses": 0,
        "grants": "rage",
    }]
    if level >= 2:
        features.append({
            "name": "Reckless Attack",
            "description": "Attack recklessly for advantage; attacks against you have advantage.",
            "action_type": "free",
        })
    if level >= 5:
        features.append({
            "name": "Extra Attack",
            "action_type": "passive",
            "extra_attacks": BarbarianExtraAttack.extra_attacks(level),
        })
    return Creature(
        creature_type="pc", name="Brak the Barbarian",
        max_hp=s["max_hp"], ac=s["ac"], speed=30,
        strength=s["strength"], dexterity=14, constitution=s["constitution"],
        intelligence=8, wisdom=12, charisma=10,
        proficiency_bonus=s["pb"],
        saving_throw_proficiencies=["strength", "constitution"],
        skill_proficiencies={"athletics": "proficient", "intimidation": "proficient"},
        reactions=[], bonus_actions=[],
        pc_class="Barbarian", pc_subclass="Path of the Berserker", level=level,
        race="Half-Orc", background="Outlander", alignment="Chaotic Neutral",
        equipment=[
            {"name": "Greataxe", "type": "weapon", "equipped": True,
             "damage_dice": "1d12", "damage_type": "slashing", "properties": ["heavy", "two-handed"]},
        ],
        class_features=features,
        inspiration=False, exhaustion_level=0,
    )


def build_bard(level: int, spell_id: Callable[[str], int]) -> Creature:
    s = _tier_stats(_BARD_STATS, level)
    cha_mod = (s["charisma"] - 10) // 2
    spells = _cumulative(_BARD_SPELLS, level)
    return Creature(
        creature_type="pc", name="Lyra the Bard",
        max_hp=s["max_hp"], ac=s["ac"], speed=30,
        strength=10, dexterity=14, constitution=s["constitution"],
        intelligence=12, wisdom=12, charisma=s["charisma"],
        proficiency_bonus=s["pb"],
        saving_throw_proficiencies=["dexterity", "charisma"],
        skill_proficiencies={"performance": "expert", "persuasion": "proficient"},
        reactions=[], bonus_actions=[],
        pc_class="Bard", pc_subclass="College of Lore", level=level,
        race="Tiefling", background="Entertainer", alignment="Chaotic Good",
        spell_slots=_SPELL_SLOTS.get(level),
        spell_list=[spell_id(n) for n in spells],
        equipment=[
            {"name": "Rapier", "type": "weapon", "equipped": True,
             "damage_dice": "1d8", "damage_type": "piercing", "properties": ["finesse"]},
        ],
        class_features=[{
            "name": "Bardic Inspiration",
            "description": f"Grant {BardicInspirationAction.inspiration_die(level)} to an ally.",
            "action_type": "bonus_action",
            "uses_per_rest": max(1, cha_mod),
            "current_uses": 0,
            "grants": "bardic_inspiration",
        }],
        inspiration=False, exhaustion_level=0,
    )


def build_monk(level: int, spell_id: Callable[[str], int]) -> Creature:
    s = _tier_stats(_MONK_STATS, level)
    features: list[dict] = [
        {"name": "Martial Arts", "action_type": "passive"},
        {"name": "Unarmored Defense (Monk)", "action_type": "passive"},
    ]
    if level >= 2:
        features.append({
            "name": "Ki",
            "description": f"{KiPool.pool_max(level)} Ki points for monk features.",
            "action_type": "passive",
            "pool_max": KiPool.pool_max(level),
        })
    if level >= 5:
        features.extend([
            {"name": "Stunning Strike", "action_type": "passive", "grants": "stunning_strike"},
            {"name": "Patient Defense", "action_type": "bonus_action"},
        ])
    if level >= 6:
        features.append({"name": "Wholeness of Body", "action_type": "action", "grants": "wholeness_of_body"})
    if level >= 13:
        features.append({"name": "Empty Body", "action_type": "action", "grants": "empty_body"})
    return Creature(
        creature_type="pc", name="Kael the Monk",
        max_hp=s["max_hp"], ac=s["ac"], speed=40,
        strength=12, dexterity=s["dexterity"], constitution=14,
        intelligence=10, wisdom=s["wisdom"], charisma=10,
        proficiency_bonus=s["pb"],
        saving_throw_proficiencies=["strength", "dexterity"],
        skill_proficiencies={"acrobatics": "proficient", "stealth": "proficient"},
        reactions=[], bonus_actions=[],
        pc_class="Monk", pc_subclass="Warrior of the Open Hand", level=level,
        race="Human", background="Hermit", alignment="Lawful Neutral",
        equipment=[],
        class_features=features,
        inspiration=False, exhaustion_level=0,
    )


def build_paladin(level: int, spell_id: Callable[[str], int]) -> Creature:
    s = _tier_stats(_PALADIN_STATS, level)
    spells = _cumulative(_PALADIN_SPELLS, level)
    features: list[dict] = [{
        "name": "Lay on Hands",
        "description": f"{LayOnHandsAction.pool_max(level)} HP healing pool.",
        "action_type": "bonus_action",
        "grants": "lay_on_hands",
    }, {
        "name": "Divine Smite",
        "action_type": "passive",
    }]
    cd_uses = ChannelDivinity.max_uses(level)
    if cd_uses > 0:
        features.append({
            "name": "Channel Divinity: Sacred Weapon",
            "action_type": "action",
            "uses_per_rest": cd_uses,
            "current_uses": 0,
            "grants": "sacred_weapon",
        })
    return Creature(
        creature_type="pc", name="Seren the Paladin",
        max_hp=s["max_hp"], ac=s["ac"], speed=30,
        strength=s["strength"], dexterity=10, constitution=14,
        intelligence=10, wisdom=12, charisma=s["charisma"],
        proficiency_bonus=s["pb"],
        saving_throw_proficiencies=["wisdom", "charisma"],
        skill_proficiencies={"athletics": "proficient", "religion": "proficient"},
        reactions=[], bonus_actions=[],
        pc_class="Paladin", pc_subclass="Oath of Devotion", level=level,
        race="Dragonborn", background="Noble", alignment="Lawful Good",
        spell_slots=_SPELL_SLOTS.get(level),
        spell_list=[spell_id(n) for n in spells],
        equipment=[
            {"name": "Longsword", "type": "weapon", "equipped": True,
             "damage_dice": "1d8", "damage_type": "slashing", "properties": ["versatile"]},
            {"name": "Shield", "type": "armor", "equipped": True},
            {"name": "Chain Mail", "type": "armor", "equipped": True},
        ],
        class_features=features,
        inspiration=False, exhaustion_level=0,
    )


def build_ranger(level: int, spell_id: Callable[[str], int]) -> Creature:
    s = _tier_stats(_RANGER_STATS, level)
    spells = _cumulative(_RANGER_SPELLS, level)
    return Creature(
        creature_type="pc", name="Thorn the Ranger",
        max_hp=s["max_hp"], ac=s["ac"], speed=30,
        strength=12, dexterity=s["dexterity"], constitution=14,
        intelligence=10, wisdom=s["wisdom"], charisma=10,
        proficiency_bonus=s["pb"],
        saving_throw_proficiencies=["strength", "dexterity"],
        skill_proficiencies={"perception": "proficient", "survival": "proficient"},
        reactions=[], bonus_actions=[],
        pc_class="Ranger", pc_subclass="Hunter", level=level,
        race="Wood Elf", background="Outlander", alignment="Neutral Good",
        spell_slots=_SPELL_SLOTS.get(level),
        spell_list=[spell_id(n) for n in spells],
        equipment=[
            {"name": "Longbow", "type": "weapon", "equipped": True,
             "damage_dice": "1d8", "damage_type": "piercing", "ranged": True,
             "range": "150/600ft", "properties": ["ammunition", "heavy", "two-handed"]},
            {"name": "Shortsword", "type": "weapon", "equipped": True,
             "damage_dice": "1d6", "damage_type": "piercing", "properties": ["finesse", "light"]},
        ],
        class_features=[{
            "name": "Hunter's Mark",
            "action_type": "bonus_action",
            "grants": "hunters_mark",
        }],
        inspiration=False, exhaustion_level=0,
    )


def build_sorcerer(level: int, spell_id: Callable[[str], int]) -> Creature:
    s = _tier_stats(_SORCERER_STATS, level)
    spells = _cumulative(_SORCERER_SPELLS, level)
    features: list[dict] = []
    if level >= 5:
        features.append({
            "name": "Innate Sorcery",
            "action_type": "bonus_action",
            "uses_per_rest": 2,
            "current_uses": 0,
            "grants": "innate_sorcery",
        })
    return Creature(
        creature_type="pc", name="Ember the Sorcerer",
        max_hp=s["max_hp"], ac=s["ac"], speed=30,
        strength=8, dexterity=14, constitution=s["constitution"],
        intelligence=10, wisdom=10, charisma=s["charisma"],
        proficiency_bonus=s["pb"],
        saving_throw_proficiencies=["constitution", "charisma"],
        skill_proficiencies={"arcana": "proficient", "deception": "proficient"},
        reactions=[], bonus_actions=[],
        pc_class="Sorcerer", pc_subclass="Draconic Bloodline", level=level,
        race="Half-Elf", background="Sage", alignment="Chaotic Good",
        spell_slots=_SPELL_SLOTS.get(level),
        spell_list=[spell_id(n) for n in spells],
        equipment=[
            {"name": "Dagger", "type": "weapon", "equipped": True,
             "damage_dice": "1d4", "damage_type": "piercing", "properties": ["finesse", "light"]},
        ],
        class_features=features,
        inspiration=False, exhaustion_level=0,
    )


def build_warlock(level: int, spell_id: Callable[[str], int]) -> Creature:
    s = _tier_stats(_WARLOCK_STATS, level)
    spells = _cumulative(_WARLOCK_SPELLS, level)
    features: list[dict] = [{
        "name": "Eldritch Blast",
        "action_type": "passive",
    }]
    if level >= 5:
        features.append({
            "name": "Magical Cunning",
            "action_type": "action",
            "uses_per_rest": 1,
            "current_uses": 0,
            "grants": "magical_cunning",
        })
    return Creature(
        creature_type="pc", name="Vesper the Warlock",
        max_hp=s["max_hp"], ac=s["ac"], speed=30,
        strength=10, dexterity=14, constitution=s["constitution"],
        intelligence=12, wisdom=10, charisma=s["charisma"],
        proficiency_bonus=s["pb"],
        saving_throw_proficiencies=["wisdom", "charisma"],
        skill_proficiencies={"arcana": "proficient", "intimidation": "proficient"},
        reactions=[], bonus_actions=[],
        pc_class="Warlock", pc_subclass="The Fiend", level=level,
        race="Tiefling", background="Charlatan", alignment="Neutral Evil",
        spell_slots=_PACT_SLOTS.get(level),
        spell_list=[spell_id(n) for n in spells],
        equipment=[
            {"name": "Light Crossbow", "type": "weapon", "equipped": True,
             "damage_dice": "1d8", "damage_type": "piercing", "ranged": True,
             "properties": ["ammunition", "loading", "two-handed"]},
        ],
        class_features=features,
        inspiration=False, exhaustion_level=0,
    )
