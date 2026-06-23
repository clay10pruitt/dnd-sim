"""Shared helpers for catalogue-driven spell tests."""
from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock

from engine.combat import CombatRunner, CombatState, CreatureState
from engine.grid import GridMap
from seed import SPELL_CATALOGUE
from tests.conftest import execute_spell, make_creature_raw, make_creature_state

PERSISTENT_AOE_EFFECT_TYPES = {
    "aoe_damage_on_enter_or_start",
    "aoe_damage_on_start",
    "caster_aura_damage_on_enter_or_start",
}

STORED_EFFECT_TYPES = {
    "grant_advantage_attacks_against",
    "bless_die",
    "bane_die",
    "speed_reduction_ft",
    "prevent_healing",
    "disadvantage_on_str_attacks",
    "disadvantage_on_next_attack",
    "save_penalty_die",
    "attack_penalty_die",
    "bestow_curse",
    "invisible_persistent",
}

UNIMPLEMENTED_EFFECT_SPELLS: dict[str, str] = {
    "Magic Missile": "auto_hit",
    "Misty Step": "teleport",
    "Thunderwave": "push",
    "Witch Bolt": "ongoing_damage",
    "Sleep": "sleep_hp_pool",
    "Chain Lightning": "chain_lightning",
    "Harm": "reduce_max_hp_by_damage",
    "Irresistible Dance": "dance_ac_penalty",
    "Disintegrate": "disintegrate_on_kill",
    "Sunbeam": "reusable_line_beam",
}


def catalogue_to_spell(spell_id: int, data: dict) -> SimpleNamespace:
    """Build a Spell-like object from a SPELL_CATALOGUE entry."""
    return SimpleNamespace(
        id=spell_id,
        name=data["name"],
        level=data.get("level", 0),
        school=data.get("school", "evocation"),
        casting_time=data.get("casting_time", "action"),
        range_type=data.get("range_type", "ranged"),
        range_ft=data.get("range_ft"),
        target_type=data.get("target_type", "enemy"),
        attack_type=data.get("attack_type"),
        save_ability=data.get("save_ability"),
        damage_dice=data.get("damage_dice"),
        damage_type=data.get("damage_type"),
        damage_on_save_half=data.get("damage_on_save_half", False),
        add_spellcasting_mod_to_damage=data.get("add_spellcasting_mod_to_damage", False),
        secondary_damage_dice=data.get("secondary_damage_dice"),
        secondary_damage_type=data.get("secondary_damage_type"),
        healing_dice=data.get("healing_dice"),
        add_spellcasting_mod_to_heal=data.get("add_spellcasting_mod_to_heal", True),
        heal_aoe=data.get("heal_aoe", False),
        aoe_type=data.get("aoe_type"),
        aoe_size_ft=data.get("aoe_size_ft"),
        aoe_affects_allies=data.get("aoe_affects_allies", True),
        aoe_affects_enemies=data.get("aoe_affects_enemies", True),
        duration_rounds=data.get("duration_rounds", 0),
        concentration=data.get("concentration", False),
        conditions=data.get("conditions"),
        effects=data.get("effects"),
        classes=data.get("classes"),
        tags=data.get("tags"),
    )


def make_runner(seed: int = 42) -> CombatRunner:
    run = MagicMock()
    run.id = 1
    run.seed = seed
    run.difficulty = 2
    runner = CombatRunner(db=MagicMock(), run=run)
    runner.db.add = MagicMock()
    return runner


def make_caster(
    creature_id: int = 1,
    *,
    pc_class: str = "Wizard",
    position: tuple[int, int] = (0, 0),
    team: str = "heroes",
) -> CreatureState:
    stat_field = {
        "Wizard": "intelligence",
        "Cleric": "wisdom",
        "Warlock": "charisma",
    }.get(pc_class, "intelligence")
    raw_kwargs = {
        "intelligence": 10,
        "wisdom": 10,
        "charisma": 10,
        "proficiency_bonus": 3,
    }
    raw_kwargs[stat_field] = 18
    raw = make_creature_raw(**raw_kwargs)
    raw.pc_class = pc_class
    caster = make_creature_state(creature_id, raw=raw, team=team, position=position)
    caster.spell_slots = {str(level): {"current": 9} for level in range(1, 7)}
    return caster


def make_target(
    creature_id: int = 2,
    *,
    team: str = "monsters",
    position: tuple[int, int] = (3, 0),
    ac: int = 15,
    save_ability: str | None = None,
    weak_save: bool = True,
) -> CreatureState:
    raw_kwargs: dict = {"proficiency_bonus": 0}
    if save_ability:
        if weak_save:
            raw_kwargs[save_ability] = 1
        else:
            raw_kwargs[save_ability] = 20
            raw_kwargs["proficiency_bonus"] = 6
    raw = make_creature_raw(**raw_kwargs)
    if save_ability:
        raw.saving_throw_proficiencies = [] if weak_save else [save_ability]
    target = make_creature_state(creature_id, raw=raw, team=team, position=position)
    target.ac = ac
    return target


def make_state(
    caster: CreatureState,
    spell: SimpleNamespace,
    *others: CreatureState,
    grid_size: int = 20,
) -> CombatState:
    grid = GridMap(grid_size, grid_size, set(), set())
    return CombatState(
        grid=grid,
        creatures=[caster, *others],
        spells={spell.id: spell},
    )


def cast_spell(
    runner: CombatRunner,
    state: CombatState,
    caster: CreatureState,
    spell: SimpleNamespace,
    *,
    target_id: int | None = None,
    is_bonus_action: bool = False,
    seed: int = 1,
) -> None:
    runner.roller = make_runner(seed).roller
    execute_spell(
        runner, state, caster,
        {
            "type": "cast_spell",
            "spell_id": spell.id,
            "target_id": target_id,
            "is_bonus_action": is_bonus_action,
        },
        round_num=1, turn_pos=0,
    )


def adjacent_target_position(
    caster_pos: tuple[int, int], spell: SimpleNamespace
) -> tuple[int, int]:
    if spell.attack_type == "melee_spell" or spell.range_type == "touch":
        return (caster_pos[0] + 1, caster_pos[1])
    return (caster_pos[0] + 3, caster_pos[1])


def filter_catalogue(predicate) -> list[tuple[int, dict]]:
    return [(i, data) for i, data in enumerate(SPELL_CATALOGUE, start=1) if predicate(data)]


def effect_types_on(*creatures: CreatureState) -> set[str]:
    types: set[str] = set()
    for creature in creatures:
        for effect in creature.active_effects:
            if effect.get("type"):
                types.add(effect["type"])
    return types


def assert_unimplemented_effect(
    effect_type: str,
    *,
    caster: CreatureState,
    target: CreatureState,
    before_hp: int,
    before_max_hp: int,
    before_target_pos: tuple[int, int],
    before_caster_pos: tuple[int, int],
    secondary: CreatureState | None = None,
) -> None:
    """Assert the catalogue-specific special effect is implemented (not just base damage)."""
    if effect_type == "auto_hit":
        assert target.current_hp < before_hp
    elif effect_type == "teleport":
        assert caster.position != before_caster_pos
    elif effect_type == "sleep_hp_pool":
        assert "unconscious" in target.conditions
    elif effect_type == "push":
        assert target.position != before_target_pos
    elif effect_type == "ongoing_damage":
        assert "ongoing_damage" in effect_types_on(target, caster)
    elif effect_type == "chain_lightning":
        assert secondary is not None
        assert secondary.current_hp < secondary.max_hp
    elif effect_type == "reduce_max_hp_by_damage":
        assert target.max_hp < before_max_hp
    elif effect_type == "dance_ac_penalty":
        assert "dance_ac_penalty" in effect_types_on(target)
    elif effect_type == "disintegrate_on_kill":
        assert target.is_dead
        assert "disintegrate_on_kill" in effect_types_on(target)
    elif effect_type == "reusable_line_beam":
        assert "reusable_line_beam" in effect_types_on(caster, target)
    else:
        raise AssertionError(f"No assertion defined for effect type: {effect_type}")
