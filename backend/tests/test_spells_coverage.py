"""
Parametrized engine coverage tests for every spell in SPELL_CATALOGUE.

Runs each spell through CastSpellAction and asserts outcomes by mechanic type.
"""
from __future__ import annotations

import pytest

from seed import SPELL_CATALOGUE
from tests.spell_test_helpers import (
    PERSISTENT_AOE_EFFECT_TYPES,
    STORED_EFFECT_TYPES,
    UNIMPLEMENTED_EFFECT_SPELLS,
    adjacent_target_position,
    assert_unimplemented_effect,
    cast_spell,
    catalogue_to_spell,
    filter_catalogue,
    make_caster,
    make_runner,
    make_state,
    make_target,
)

ATTACK_SPELLS = filter_catalogue(
    lambda s: s.get("attack_type") and s.get("damage_dice")
)
ATTACK_SPELL_IDS = [data["name"] for _, data in ATTACK_SPELLS]
SAVE_DAMAGE_SPELLS = filter_catalogue(
    lambda s: s.get("save_ability") and s.get("damage_dice")
)
SAVE_DAMAGE_SPELL_IDS = [data["name"] for _, data in SAVE_DAMAGE_SPELLS]
HALF_ON_SAVE_SPELLS = filter_catalogue(
    lambda s: s.get("save_ability")
    and s.get("damage_dice")
    and s.get("damage_on_save_half")
)
HALF_ON_SAVE_SPELL_IDS = [data["name"] for _, data in HALF_ON_SAVE_SPELLS]
CONDITION_ATTACK_SPELLS = filter_catalogue(
    lambda s: s.get("attack_type") and s.get("conditions")
)
CONDITION_ATTACK_SPELL_IDS = [data["name"] for _, data in CONDITION_ATTACK_SPELLS]
CONDITION_SAVE_SPELLS = filter_catalogue(
    lambda s: s.get("save_ability") and s.get("conditions") and not s.get("attack_type")
)
CONDITION_SAVE_SPELL_IDS = [data["name"] for _, data in CONDITION_SAVE_SPELLS]
CONDITION_UTILITY_SPELLS = filter_catalogue(
    lambda s: s.get("conditions")
    and not s.get("attack_type")
    and not s.get("save_ability")
    and not any(
        e.get("type") == "invisible_persistent" for e in (s.get("effects") or [])
    )
)
CONDITION_UTILITY_SPELL_IDS = [data["name"] for _, data in CONDITION_UTILITY_SPELLS]
HEALING_SPELLS = filter_catalogue(lambda s: s.get("healing_dice"))
HEALING_SPELL_IDS = [data["name"] for _, data in HEALING_SPELLS]
IMMEDIATE_AOE_DAMAGE_SPELLS = filter_catalogue(
    lambda s: s.get("aoe_type")
    and s.get("damage_dice")
    and (
        s.get("save_ability")
        or not {e.get("type") for e in (s.get("effects") or [])}.issubset(
            {"aoe_damage_on_enter_or_start", "aoe_damage_on_start"}
        )
    )
)
AOE_DAMAGE_SPELLS = IMMEDIATE_AOE_DAMAGE_SPELLS
AOE_DAMAGE_SPELL_IDS = [data["name"] for _, data in AOE_DAMAGE_SPELLS]
CONCENTRATION_SPELLS = filter_catalogue(lambda s: s.get("concentration"))
CONCENTRATION_SPELL_IDS = [data["name"] for _, data in CONCENTRATION_SPELLS]
PERSISTENT_AOE_SPELLS = filter_catalogue(
    lambda s: any(
        eff.get("type") in PERSISTENT_AOE_EFFECT_TYPES
        for eff in (s.get("effects") or [])
    )
)
PERSISTENT_AOE_SPELL_IDS = [data["name"] for _, data in PERSISTENT_AOE_SPELLS]
STORED_EFFECT_SPELLS = filter_catalogue(
    lambda s: any(
        eff.get("type") in STORED_EFFECT_TYPES for eff in (s.get("effects") or [])
    )
)
STORED_EFFECT_SPELL_IDS = [data["name"] for _, data in STORED_EFFECT_SPELLS]


class TestAttackRollSpells:
    @pytest.mark.parametrize(
        ("spell_id", "spell_data"),
        ATTACK_SPELLS,
        ids=ATTACK_SPELL_IDS,
    )
    def test_attack_spell_hits_and_deals_damage(self, spell_id: int, spell_data: dict):
        spell = catalogue_to_spell(spell_id, spell_data)
        caster = make_caster(position=(0, 0))
        target_pos = adjacent_target_position(caster.position, spell)
        target = make_target(position=target_pos, ac=1)
        state = make_state(caster, spell, target)
        runner = make_runner()

        cast_spell(runner, state, caster, spell, target_id=target.id)

        assert caster.action_used is True
        assert target.current_hp < target.max_hp


class TestSaveDamageSpells:
    @pytest.mark.parametrize(
        ("spell_id", "spell_data"),
        SAVE_DAMAGE_SPELLS,
        ids=SAVE_DAMAGE_SPELL_IDS,
    )
    def test_save_spell_deals_damage_on_failed_save(self, spell_id: int, spell_data: dict):
        spell = catalogue_to_spell(spell_id, spell_data)
        caster = make_caster(position=(0, 0))
        save_ability = spell_data["save_ability"]
        radius_cells = (spell_data.get("aoe_size_ft") or 0) // 5
        if spell_data.get("aoe_type") and spell_data.get("range_type") == "self":
            target_pos = (min(radius_cells, 1), 0)
        else:
            range_ft = spell_data.get("range_ft") or 120
            range_cells = max(1, range_ft // 5)
            target_pos = (min(range_cells, 3), 0)
        target = make_target(
            position=target_pos,
            save_ability=save_ability,
            weak_save=True,
        )
        state = make_state(caster, spell, target)
        runner = make_runner()

        cast_spell(runner, state, caster, spell, target_id=target.id)

        assert target.current_hp < target.max_hp


class TestSaveHalfDamage:
    @pytest.mark.parametrize(
        ("spell_id", "spell_data"),
        HALF_ON_SAVE_SPELLS,
        ids=HALF_ON_SAVE_SPELL_IDS,
    )
    def test_half_damage_on_successful_save(self, spell_id: int, spell_data: dict):
        spell = catalogue_to_spell(spell_id, spell_data)
        caster = make_caster(position=(0, 0))
        save_ability = spell_data["save_ability"]
        target = make_target(
            position=(3, 0),
            save_ability=save_ability,
            weak_save=False,
        )
        state = make_state(caster, spell, target)
        runner = make_runner()

        cast_spell(runner, state, caster, spell, target_id=target.id)

        assert target.current_hp < target.max_hp


class TestConditionSpells:
    @pytest.mark.parametrize(
        ("spell_id", "spell_data"),
        CONDITION_ATTACK_SPELLS,
        ids=CONDITION_ATTACK_SPELL_IDS,
    )
    def test_attack_condition_applied_on_hit(self, spell_id: int, spell_data: dict):
        spell = catalogue_to_spell(spell_id, spell_data)
        caster = make_caster(position=(0, 0))
        target = make_target(
            position=adjacent_target_position(caster.position, spell),
            ac=1,
        )
        state = make_state(caster, spell, target)
        runner = make_runner()

        cast_spell(runner, state, caster, spell, target_id=target.id)

        for cond in spell_data["conditions"]:
            assert cond in target.conditions

    @pytest.mark.parametrize(
        ("spell_id", "spell_data"),
        CONDITION_SAVE_SPELLS,
        ids=CONDITION_SAVE_SPELL_IDS,
    )
    def test_save_condition_applied_on_failed_save(self, spell_id: int, spell_data: dict):
        spell = catalogue_to_spell(spell_id, spell_data)
        caster = make_caster(position=(0, 0))
        save_ability = spell_data["save_ability"]
        target = make_target(
            position=(3, 0),
            save_ability=save_ability,
            weak_save=True,
        )
        state = make_state(caster, spell, target)
        runner = make_runner()

        cast_spell(runner, state, caster, spell, target_id=target.id)

        for cond in spell_data["conditions"]:
            assert cond in target.conditions

    @pytest.mark.parametrize(
        ("spell_id", "spell_data"),
        CONDITION_UTILITY_SPELLS,
        ids=CONDITION_UTILITY_SPELL_IDS,
    )
    @pytest.mark.xfail(strict=False, reason="utility-path spells do not apply conditions yet")
    def test_utility_condition_applied(self, spell_id: int, spell_data: dict):
        spell = catalogue_to_spell(spell_id, spell_data)
        caster = make_caster(position=(0, 0))
        target = make_target(position=(3, 0))
        state = make_state(caster, spell, target)
        runner = make_runner()

        cast_spell(runner, state, caster, spell, target_id=target.id)

        for cond in spell_data["conditions"]:
            assert cond in target.conditions


class TestHealingSpells:
    @pytest.mark.parametrize(
        ("spell_id", "spell_data"),
        HEALING_SPELLS,
        ids=HEALING_SPELL_IDS,
    )
    def test_healing_restores_hp(self, spell_id: int, spell_data: dict):
        spell = catalogue_to_spell(spell_id, spell_data)
        caster = make_caster(pc_class="Cleric", position=(0, 0))
        if spell.heal_aoe:
            ally = make_target(creature_id=2, team="heroes", position=(1, 0), ac=10)
            ally.current_hp = ally.max_hp // 2
            before = ally.current_hp
            state = make_state(caster, spell, ally)
            cast_spell(make_runner(), state, caster, spell, target_id=ally.id)
            assert ally.current_hp > before
            assert ally.current_hp <= ally.max_hp
            return

        ally = make_target(creature_id=2, team="heroes", position=(1, 0), ac=10)
        ally.current_hp = ally.max_hp // 2
        before = ally.current_hp
        state = make_state(caster, spell, ally)
        runner = make_runner()

        cast_spell(runner, state, caster, spell, target_id=ally.id)

        assert ally.current_hp > before
        assert ally.current_hp <= ally.max_hp


class TestAoEMultiTarget:
    @pytest.mark.parametrize(
        ("spell_id", "spell_data"),
        AOE_DAMAGE_SPELLS,
        ids=AOE_DAMAGE_SPELL_IDS,
    )
    def test_aoe_hits_in_range_and_misses_out_of_range(self, spell_id: int, spell_data: dict):
        spell = catalogue_to_spell(spell_id, spell_data)
        caster = make_caster(position=(0, 0))
        radius_cells = (spell_data.get("aoe_size_ft") or 0) // 5
        if spell_data.get("range_type") == "self":
            origin = caster.position
            in_range_1 = make_target(creature_id=2, position=(1, 0))
            in_range_2 = make_target(creature_id=3, position=(0, 1))
        else:
            range_cells_cast = (spell_data.get("range_ft") or 120) // 5
            origin = (min(radius_cells, range_cells_cast), 0)
            if spell_data.get("aoe_type") == "line":
                in_range_1 = make_target(creature_id=2, position=origin)
                in_range_2 = make_target(creature_id=3, position=(origin[0] + 1, origin[1]))
            else:
                in_range_1 = make_target(creature_id=2, position=origin)
                in_range_2 = make_target(
                    creature_id=3,
                    position=(origin[0], origin[1] + max(1, radius_cells // 2)),
                )
        out_of_range = make_target(
            creature_id=4,
            position=(origin[0] + radius_cells * 2 + 3, origin[1]),
        )
        save_ability = spell_data.get("save_ability")
        if save_ability:
            for target in (in_range_1, in_range_2, out_of_range):
                target.raw = make_target(save_ability=save_ability, weak_save=True).raw

        state = make_state(caster, spell, in_range_1, in_range_2, out_of_range)
        runner = make_runner()
        anchor_id = in_range_1.id
        if spell_data.get("range_type") == "self":
            anchor_id = None

        cast_spell(runner, state, caster, spell, target_id=anchor_id)

        assert in_range_1.current_hp < in_range_1.max_hp
        assert in_range_2.current_hp < in_range_2.max_hp
        assert out_of_range.current_hp == out_of_range.max_hp


class TestConcentration:
    @pytest.mark.parametrize(
        ("spell_id", "spell_data"),
        CONCENTRATION_SPELLS,
        ids=CONCENTRATION_SPELL_IDS,
    )
    def test_concentration_flag_set_on_cast(self, spell_id: int, spell_data: dict):
        spell = catalogue_to_spell(spell_id, spell_data)
        radius_cells = (spell_data.get("aoe_size_ft") or 0) // 5
        caster_pos = (0, 0)
        target = None
        if spell.target_type in ("enemy", "any"):
            save = spell_data.get("save_ability")
            target_pos = (3, 0)
            if spell_data.get("aoe_type") and spell_data.get("aoe_affects_allies", True):
                caster_pos = (target_pos[0] + radius_cells + 1, target_pos[1])
            target = make_target(
                position=target_pos,
                save_ability=save,
                weak_save=True if save else False,
                ac=1 if spell.attack_type else 15,
            )
        elif spell.target_type == "ally":
            target = make_target(creature_id=2, team="heroes", position=(1, 0))

        caster = make_caster(position=caster_pos)
        extras = [target] if target else []
        state = make_state(caster, spell, *extras)
        runner = make_runner()
        target_id = target.id if target else None
        if spell.target_type == "self":
            target_id = None

        cast_spell(runner, state, caster, spell, target_id=target_id)

        assert caster.is_concentrating is True
        assert caster.concentrating_spell_id == spell.id

    def test_new_concentration_breaks_previous(self):
        hold_id, hold_data = next(
            (i, d) for i, d in enumerate(SPELL_CATALOGUE, start=1) if d["name"] == "Hold Person"
        )
        web_id, web_data = next(
            (i, d) for i, d in enumerate(SPELL_CATALOGUE, start=1) if d["name"] == "Web"
        )
        hold = catalogue_to_spell(hold_id, hold_data)
        web = catalogue_to_spell(web_id, web_data)
        caster = make_caster(position=(0, 0))
        target = make_target(save_ability="wisdom", weak_save=True)
        state = make_state(caster, hold, target)
        state.spells[web.id] = web
        runner = make_runner()

        cast_spell(runner, state, caster, hold, target_id=target.id)
        assert "paralyzed" in target.conditions

        caster.action_used = False
        cast_spell(runner, state, caster, web, target_id=target.id)
        assert caster.concentrating_spell_id == web.id
        assert "paralyzed" not in target.conditions


class TestPersistentAoE:
    @pytest.mark.parametrize(
        ("spell_id", "spell_data"),
        PERSISTENT_AOE_SPELLS,
        ids=PERSISTENT_AOE_SPELL_IDS,
    )
    def test_persistent_aoe_registered_and_ticks(self, spell_id: int, spell_data: dict):
        spell = catalogue_to_spell(spell_id, spell_data)
        caster = make_caster(position=(0, 0))
        victim = make_target(
            creature_id=2,
            position=(1, 0),
            save_ability=spell_data.get("save_ability"),
            weak_save=True if spell_data.get("save_ability") else False,
        )
        state = make_state(caster, spell, victim)
        runner = make_runner()
        target_id = victim.id if spell_data.get("range_type") != "self" else None

        cast_spell(runner, state, caster, spell, target_id=target_id)

        assert any(geff.get("spell_id") == spell.id for geff in state.global_effects)

        before = victim.current_hp
        runner._tick_active_effects(runner.run, state, victim, round_num=2, turn_pos=0)
        assert victim.current_hp < before


class TestStoredEffects:
    @pytest.mark.parametrize(
        ("spell_id", "spell_data"),
        STORED_EFFECT_SPELLS,
        ids=STORED_EFFECT_SPELL_IDS,
    )
    def test_effect_stored_in_active_effects(self, spell_id: int, spell_data: dict):
        spell = catalogue_to_spell(spell_id, spell_data)
        expected_types = {
            eff["type"]
            for eff in (spell_data.get("effects") or [])
            if eff["type"] in STORED_EFFECT_TYPES
        }
        caster = make_caster(
            pc_class="Cleric" if spell.name == "Bless" else "Wizard",
            position=(0, 0),
        )
        if spell.target_type == "ally" or spell.name == "Bless":
            target = make_target(creature_id=2, team="heroes", position=(1, 0))
        else:
            save = spell_data.get("save_ability")
            target = make_target(
                position=adjacent_target_position(caster.position, spell)
                if spell.attack_type
                else (3, 0),
                ac=1 if spell.attack_type else 15,
                save_ability=save,
                weak_save=True if save else False,
            )
        state = make_state(caster, spell, target)
        runner = make_runner()
        target_id = target.id if spell.target_type != "self" else None

        cast_spell(runner, state, caster, spell, target_id=target_id)

        stored_types = {eff.get("type") for eff in target.active_effects}
        assert expected_types.issubset(stored_types)


class TestUnimplementedEffects:
    @pytest.mark.parametrize(
        "spell_name",
        list(UNIMPLEMENTED_EFFECT_SPELLS.keys()),
    )
    @pytest.mark.xfail(strict=False, reason="special effect not yet implemented in engine")
    def test_unimplemented_effect_has_mechanical_outcome(self, spell_name: str):
        spell_id, spell_data = next(
            (i, d) for i, d in enumerate(SPELL_CATALOGUE, start=1) if d["name"] == spell_name
        )
        spell = catalogue_to_spell(spell_id, spell_data)
        effect_type = UNIMPLEMENTED_EFFECT_SPELLS[spell_name]
        caster = make_caster(position=(0, 0))
        secondary = None

        if spell_name == "Thunderwave":
            target = make_target(
                position=(1, 0),
                save_ability="constitution",
                weak_save=True,
            )
        elif spell_name == "Chain Lightning":
            target = make_target(
                position=(3, 0),
                save_ability="dexterity",
                weak_save=True,
            )
            secondary = make_target(
                creature_id=3,
                position=(3, 1),
                save_ability="dexterity",
                weak_save=True,
            )
        elif spell_name == "Harm":
            target = make_target(
                position=(3, 0),
                save_ability="constitution",
                weak_save=True,
            )
            target.max_hp = 100
            target.current_hp = 100
        elif spell_name == "Sunbeam":
            target = make_target(
                position=(1, 0),
                save_ability="constitution",
                weak_save=True,
            )
        elif spell_name == "Irresistible Dance":
            target = make_target(
                position=(3, 0),
                save_ability="wisdom",
                weak_save=True,
            )
        else:
            target = make_target(
                position=adjacent_target_position(caster.position, spell)
                if spell.attack_type
                else (3, 0),
                ac=1 if spell.attack_type else 15,
                save_ability=spell_data.get("save_ability"),
                weak_save=True if spell_data.get("save_ability") else False,
            )

        extras = [target] if secondary is None else [target, secondary]
        state = make_state(caster, spell, *extras)
        runner = make_runner()
        before_hp = target.current_hp
        before_max_hp = target.max_hp
        before_target_pos = target.position
        before_caster_pos = caster.position

        cast_spell(runner, state, caster, spell, target_id=target.id)

        assert_unimplemented_effect(
            effect_type,
            caster=caster,
            target=target,
            before_hp=before_hp,
            before_max_hp=before_max_hp,
            before_target_pos=before_target_pos,
            before_caster_pos=before_caster_pos,
            secondary=secondary,
        )
