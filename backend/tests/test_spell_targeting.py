"""Tests for ally-safe AoE placement helpers."""
from __future__ import annotations

from types import SimpleNamespace

from engine.combat import CombatState
from engine.grid import GridMap
from engine.spell_targeting import (
    aoe_excludes_caster,
    find_best_aoe_placement,
    gather_aoe_creature_targets,
    placement_hits_allies,
    placement_hits_caster,
)
from tests.conftest import make_creature_state


def _fireball() -> SimpleNamespace:
    return SimpleNamespace(
        id=1,
        name="Fireball",
        level=3,
        damage_dice="8d6",
        damage_type="fire",
        healing_dice=None,
        save_ability="dexterity",
        range_type="ranged",
        range_ft=150,
        aoe_type="sphere",
        aoe_size_ft=20,
        aoe_affects_allies=True,
        aoe_affects_enemies=True,
        effects=None,
    )


def _lightning_bolt() -> SimpleNamespace:
    return SimpleNamespace(
        id=2,
        name="Lightning Bolt",
        level=3,
        damage_dice="8d6",
        damage_type="lightning",
        healing_dice=None,
        save_ability="dexterity",
        range_type="self",
        range_ft=None,
        aoe_type="line",
        aoe_size_ft=100,
        aoe_affects_allies=True,
        aoe_affects_enemies=True,
        effects=None,
    )


class TestAllySafePlacement:
    def test_aoe_excludes_caster_for_self_origin_spells(self):
        assert aoe_excludes_caster(_lightning_bolt())
        assert not aoe_excludes_caster(_fireball())

    def test_gather_includes_caster_in_point_origin_blast(self):
        spell = _fireball()
        caster = make_creature_state(1, team="heroes", position=(0, 0))
        enemy = make_creature_state(3, team="monsters", position=(2, 0))
        state = CombatState(
            grid=GridMap(10, 10, set(), set()),
            creatures=[caster, enemy],
            spells={spell.id: spell},
        )
        hits = gather_aoe_creature_targets(state, caster, spell, (0, 0), (1, 0))
        hit_ids = {c.id for c in hits}
        assert caster.id in hit_ids
        assert enemy.id in hit_ids

    def test_gather_excludes_caster_for_self_origin_line(self):
        spell = _lightning_bolt()
        caster = make_creature_state(1, team="heroes", position=(0, 0))
        enemy = make_creature_state(3, team="monsters", position=(0, 5))
        state = CombatState(
            grid=GridMap(10, 10, set(), set()),
            creatures=[caster, enemy],
            spells={spell.id: spell},
        )
        hits = gather_aoe_creature_targets(state, caster, spell, (0, 0), (0, 1))
        hit_ids = {c.id for c in hits}
        assert caster.id not in hit_ids
        assert enemy.id in hit_ids

    def test_placement_hits_caster_detects_self_in_fireball(self):
        spell = _fireball()
        caster = make_creature_state(1, team="heroes", position=(0, 0))
        state = CombatState(
            grid=GridMap(10, 10, set(), set()),
            creatures=[caster],
            spells={spell.id: spell},
        )
        assert placement_hits_caster(state, caster, spell, (0, 0), (1, 0))
        assert not placement_hits_caster(state, caster, spell, (7, 0), (1, 0))

    def test_find_best_aoe_placement_avoids_caster_self_damage(self):
        spell = _fireball()
        caster = make_creature_state(1, team="heroes", position=(0, 0))
        enemy = make_creature_state(3, team="monsters", position=(3, 0))
        state = CombatState(
            grid=GridMap(10, 10, set(), set()),
            creatures=[caster, enemy],
            spells={spell.id: spell},
        )
        placement = find_best_aoe_placement(state, caster, spell, [enemy], avoid_allies=True)
        assert placement is not None
        origin, direction = placement
        assert not placement_hits_caster(state, caster, spell, origin, direction)
        hits = gather_aoe_creature_targets(state, caster, spell, origin, direction)
        assert enemy.id in {c.id for c in hits}

    def test_gather_still_hits_allies_when_flag_true(self):
        spell = _fireball()
        caster = make_creature_state(1, team="heroes", position=(0, 0))
        ally = make_creature_state(2, team="heroes", position=(2, 0))
        enemy = make_creature_state(3, team="monsters", position=(2, 0))
        state = CombatState(
            grid=GridMap(10, 10, set(), set()),
            creatures=[caster, ally, enemy],
            spells={spell.id: spell},
        )
        hits = gather_aoe_creature_targets(state, caster, spell, (2, 0), (1, 0))
        hit_ids = {c.id for c in hits}
        assert ally.id in hit_ids
        assert enemy.id in hit_ids

    def test_placement_hits_allies_detects_friendly_fire(self):
        spell = _fireball()
        caster = make_creature_state(1, team="heroes", position=(0, 0))
        ally = make_creature_state(2, team="heroes", position=(2, 0))
        enemy = make_creature_state(3, team="monsters", position=(2, 0))
        state = CombatState(
            grid=GridMap(10, 10, set(), set()),
            creatures=[caster, ally, enemy],
            spells={spell.id: spell},
        )
        assert placement_hits_allies(state, caster, spell, (2, 0), (1, 0))
        assert not placement_hits_allies(state, caster, spell, (7, 0), (1, 0))

    def test_find_best_aoe_placement_skips_ally_covering_origin(self):
        spell = _fireball()
        caster = make_creature_state(1, team="heroes", position=(0, 0))
        ally = make_creature_state(2, team="heroes", position=(1, 0))
        enemy = make_creature_state(3, team="monsters", position=(3, 0))
        state = CombatState(
            grid=GridMap(10, 10, set(), set()),
            creatures=[caster, ally, enemy],
            spells={spell.id: spell},
        )
        placement = find_best_aoe_placement(state, caster, spell, [enemy], avoid_allies=True)
        assert placement is not None
        origin, _direction = placement
        assert not placement_hits_allies(state, caster, spell, origin, _direction)
        hits = gather_aoe_creature_targets(state, caster, spell, origin, _direction)
        assert enemy.id in {c.id for c in hits}

    def test_find_best_aoe_placement_tries_directions(self):
        spell = _lightning_bolt()
        caster = make_creature_state(1, team="heroes", position=(0, 0))
        ally = make_creature_state(2, team="heroes", position=(5, 0))
        enemy = make_creature_state(3, team="monsters", position=(0, 5))
        state = CombatState(
            grid=GridMap(10, 10, set(), set()),
            creatures=[caster, ally, enemy],
            spells={spell.id: spell},
        )
        placement = find_best_aoe_placement(state, caster, spell, [enemy], avoid_allies=True)
        assert placement is not None
        origin, direction = placement
        assert origin == (0, 0)
        assert direction == (0, 1)
        assert not placement_hits_allies(state, caster, spell, origin, direction)

    def test_find_best_aoe_placement_returns_none_when_only_allies_hit(self):
        spell = _fireball()
        caster = make_creature_state(1, team="heroes", position=(0, 0))
        ally = make_creature_state(2, team="heroes", position=(1, 0))
        state = CombatState(
            grid=GridMap(10, 10, set(), set()),
            creatures=[caster, ally],
            spells={spell.id: spell},
        )
        fake_enemy = make_creature_state(3, team="monsters", position=(1, 0))
        placement = find_best_aoe_placement(state, caster, spell, [fake_enemy], avoid_allies=True)
        assert placement is None
