from types import SimpleNamespace

from engine.actions.move import MoveAction
from engine.actions.spell import CastSpellAction
from engine.ai.simple import SimpleAI, _action_available, _choose_attack
from engine.ai.tactical import TacticalAI, _is_flanking_cell
from engine.combat import CombatState
from engine.grid import GridMap
from tests.conftest import make_creature_raw, make_creature_state


class TestActionAvailable:
    def test_unlimited_use_action_always_available(self):
        actor = make_creature_state(1)
        assert _action_available({"name": "Cunning Action"}, actor)

    def test_limited_use_respects_current_uses(self):
        actor = make_creature_state(1)
        action = {"name": "Action Surge", "uses_per_rest": 1, "current_uses": 0}
        actor.class_feature_uses = {"Action Surge": 1}
        assert not _action_available(action, actor)

    def test_limited_use_available_when_uses_remain(self):
        actor = make_creature_state(1)
        action = {"name": "Action Surge", "uses_per_rest": 1, "current_uses": 0}
        actor.class_feature_uses = {"Action Surge": 0}
        assert _action_available(action, actor)


class TestChooseAttack:
    def test_prefers_melee_when_adjacent(self):
        raw = make_creature_raw(equipment=[
            {"name": "Sword", "type": "weapon", "equipped": True, "damage_dice": "1d8"},
            {"name": "Bow", "type": "weapon", "equipped": True, "ranged": True, "damage_dice": "1d6"},
        ])
        actor = make_creature_state(1, raw=raw)
        attack = _choose_attack(actor, adjacent=True)
        assert attack["weapon"]["name"] == "Sword"

    def test_prefers_ranged_when_not_adjacent(self):
        raw = make_creature_raw(equipment=[
            {"name": "Sword", "type": "weapon", "equipped": True, "damage_dice": "1d8"},
            {"name": "Bow", "type": "weapon", "equipped": True, "ranged": True, "damage_dice": "1d6"},
        ])
        actor = make_creature_state(1, raw=raw)
        attack = _choose_attack(actor, adjacent=False)
        assert attack["weapon"]["name"] == "Bow"


class TestBaseAIRefreshTarget:
    def test_picks_adjacent_wounded_enemy(self):
        grid = GridMap(10, 10, set(), set())
        actor = make_creature_state(1, team="heroes", position=(5, 5))
        healthy = make_creature_state(2, team="monsters", position=(6, 5))
        wounded = make_creature_state(3, team="monsters", position=(5, 6), current_hp=5)
        state = CombatState(grid=grid, creatures=[actor, healthy, wounded])
        ai = SimpleAI()
        target = ai._refresh_target(actor, state)
        assert target is not None
        assert target.id == wounded.id

    def test_reactive_aggression_targets_last_attacker(self):
        grid = GridMap(10, 10, set(), set())
        actor = make_creature_state(1, team="heroes", position=(5, 5), last_attacker_id=3)
        other = make_creature_state(2, team="monsters", position=(6, 5))
        attacker = make_creature_state(3, team="monsters", position=(8, 5))
        state = CombatState(grid=grid, creatures=[actor, other, attacker])
        ai = SimpleAI()
        target = ai._refresh_target(actor, state)
        assert target is not None
        assert target.id == attacker.id


class TestTacticalAI:
    def test_refresh_target_uses_threat_scoring(self):
        grid = GridMap(10, 10, set(), set())
        actor = make_creature_state(1, team="heroes", position=(5, 5))
        enemy_a = make_creature_state(2, team="monsters", position=(6, 5))
        enemy_b = make_creature_state(3, team="monsters", position=(4, 5))
        state = CombatState(grid=grid, creatures=[actor, enemy_a, enemy_b], round_number=1)
        state.threat.record_damage(enemy_b.id, actor.id, 30)
        ai = TacticalAI()
        target = ai._refresh_target(actor, state)
        assert target is not None
        # Same distance; enemy who dealt more damage should be prioritized
        assert target.id == enemy_b.id

    def test_has_spell_slot(self):
        raw = make_creature_raw(spell_slots={"1": {"max": 4, "current": 2}, "2": {"max": 2, "current": 0}})
        actor = make_creature_state(1, raw=raw)
        actor.spell_slots = {"1": {"current": 2}, "2": {"current": 0}}
        ai = TacticalAI()
        assert ai._has_spell_slot(actor, 1)
        assert not ai._has_spell_slot(actor, 2)

    def test_has_spell_slot_exhausted_at_runtime(self):
        raw = make_creature_raw(spell_slots={"1": {"max": 4, "current": 4}})
        actor = make_creature_state(1, raw=raw)
        actor.spell_slots = {"1": {"current": 0}}
        assert not TacticalAI()._has_spell_slot(actor, 1)

    def test_try_damage_spell_picks_highest_level(self):
        # Use integer spell IDs (new format post-PR A)
        bolt_spell = SimpleNamespace(
            id=1, name="Bolt", level=0, damage_dice="1d10", damage_type="fire",
            healing_dice=None, tags=["damage"], aoe_type=None, aoe_size_ft=None,
            casting_time="action", concentration=False, effects=None,
        )
        fireball_spell = SimpleNamespace(
            id=3, name="Fireball", level=3, damage_dice="8d6", damage_type="fire",
            healing_dice=None, tags=["damage", "aoe"], aoe_type="sphere", aoe_size_ft=20,
            casting_time="action", concentration=False, effects=None,
        )
        missile_spell = SimpleNamespace(
            id=2, name="Magic Missile", level=1, damage_dice="3d4+3", damage_type="force",
            healing_dice=None, tags=["damage"], aoe_type=None, aoe_size_ft=None,
            casting_time="action", concentration=False, effects=None,
        )
        raw = make_creature_raw(spell_list=[1, 3, 2])
        actor = make_creature_state(1, raw=raw)
        actor.spell_slots = {"1": {"current": 1}, "3": {"current": 1}}
        target = make_creature_state(2, team="monsters", position=(6, 5))
        grid = GridMap(10, 10, set(), set())
        state = CombatState(
            grid=grid,
            creatures=[actor, target],
            spells={1: bolt_spell, 2: missile_spell, 3: fireball_spell},
        )
        ai = TacticalAI()
        result = ai._try_damage_spell(actor, target, state)
        assert result is not None
        assert isinstance(result[0], CastSpellAction)
        assert result[0].spell_id == 3  # Fireball is highest level

    def test_try_heal_targets_most_wounded_ally(self):
        cure_spell = SimpleNamespace(
            id=10, name="Cure Wounds", level=1, damage_dice=None, healing_dice="1d8",
            tags=["healing"], aoe_type=None, aoe_size_ft=None,
            casting_time="action", concentration=False, effects=None,
            add_spellcasting_mod_to_heal=True,
        )
        raw = make_creature_raw(spell_list=[10])
        actor = make_creature_state(1, team="heroes", position=(5, 5), raw=raw)
        actor.spell_slots = {"1": {"current": 1}}
        ally_ok = make_creature_state(2, team="heroes", position=(5, 6), current_hp=30)
        ally_bad = make_creature_state(3, team="heroes", position=(6, 5), current_hp=5)
        grid = GridMap(10, 10, set(), set())
        state = CombatState(
            grid=grid,
            creatures=[actor, ally_ok, ally_bad],
            spells={10: cure_spell},
        )
        ai = TacticalAI()
        heal = ai._try_heal(actor, [ally_ok, ally_bad], state)
        assert heal is not None
        assert isinstance(heal, CastSpellAction)
        assert heal.target_id == ally_bad.id

    def test_multiattack_count_from_trait(self):
        raw = make_creature_raw(traits=[
            {"name": "Multiattack", "description": "The creature makes two attacks."},
        ])
        actor = make_creature_state(1, raw=raw)
        assert TacticalAI()._multiattack_count(actor) == 2

    def test_try_damage_spell_skips_when_only_allies_in_blast(self):
        fireball_spell = SimpleNamespace(
            id=3, name="Fireball", level=3, damage_dice="8d6", damage_type="fire",
            healing_dice=None, tags=["damage", "aoe"], aoe_type="sphere", aoe_size_ft=20,
            range_type="ranged", range_ft=150,
            aoe_affects_allies=True, aoe_affects_enemies=True,
            casting_time="action", concentration=False, effects=None,
        )
        raw = make_creature_raw(spell_list=[3])
        actor = make_creature_state(1, team="heroes", position=(0, 0), raw=raw)
        actor.spell_slots = {"3": {"current": 1}}
        ally = make_creature_state(2, team="heroes", position=(1, 0))
        # Enemy stacked with ally — any blast that catches the enemy also catches the ally
        target = make_creature_state(3, team="monsters", position=(1, 0))
        grid = GridMap(10, 10, set(), set())
        state = CombatState(
            grid=grid,
            creatures=[actor, ally, target],
            spells={3: fireball_spell},
        )
        ai = TacticalAI()
        result = ai._try_damage_spell(actor, target, state)
        assert result is None


class TestLOSPlanning:
    def test_tactical_picks_fireball_when_ray_blocked(self):
        ray = SimpleNamespace(
            id=1, name="Scorching Ray", level=2, damage_dice="2d6", damage_type="fire",
            healing_dice=None, tags=["damage"], aoe_type=None, aoe_size_ft=None,
            range_type="ranged", range_ft=120, attack_type="ranged_spell",
            casting_time="action", concentration=False, effects=None,
        )
        fireball = SimpleNamespace(
            id=3, name="Fireball", level=3, damage_dice="8d6", damage_type="fire",
            healing_dice=None, tags=["damage", "aoe"], aoe_type="sphere", aoe_size_ft=20,
            range_type="ranged", range_ft=150,
            aoe_affects_allies=False, aoe_affects_enemies=True,
            casting_time="action", concentration=False, effects=None,
        )
        raw = make_creature_raw(spell_list=[1, 3])
        actor = make_creature_state(1, team="monsters", position=(0, 0), raw=raw)
        actor.spell_slots = {"2": {"current": 1}, "3": {"current": 1}}
        target = make_creature_state(2, team="heroes", position=(6, 0))
        grid = GridMap(10, 10, {(3, 0)}, set())
        state = CombatState(
            grid=grid,
            creatures=[actor, target],
            spells={1: ray, 3: fireball},
        )
        actions = TacticalAI().decide_turn(actor, state)
        casts = [a for a in actions if isinstance(a, CastSpellAction)]
        assert casts
        assert casts[0].spell_id == 3
        assert all(not getattr(a, "blocked", False) for a in actions)

    def test_tactical_sets_intent_when_los_requires_multiple_turns(self):
        ray = SimpleNamespace(
            id=1, name="Scorching Ray", level=2, damage_dice="2d6", damage_type="fire",
            healing_dice=None, tags=["damage"], aoe_type=None, aoe_size_ft=None,
            range_type="ranged", range_ft=120, attack_type="ranged_spell",
            casting_time="action", concentration=False, effects=None,
        )
        raw = make_creature_raw(spell_list=[1])
        actor = make_creature_state(1, team="monsters", position=(0, 0), raw=raw)
        actor.spell_slots = {"2": {"current": 1}}
        actor.movement_remaining = 1
        target = make_creature_state(2, team="heroes", position=(6, 0))
        grid = GridMap(10, 10, {(3, 0)}, set())
        state = CombatState(
            grid=grid,
            creatures=[actor, target],
            spells={1: ray},
        )
        actions = TacticalAI().decide_turn(actor, state)
        assert not any(isinstance(a, CastSpellAction) for a in actions)
        assert any(isinstance(a, MoveAction) for a in actions)
        assert actor.ai_intent is not None
        assert actor.ai_intent["spell_id"] == 1

    def test_tactical_move_then_cast_when_los_open_after_move(self):
        ray = SimpleNamespace(
            id=1, name="Scorching Ray", level=2, damage_dice="2d6", damage_type="fire",
            healing_dice=None, tags=["damage"], aoe_type=None, aoe_size_ft=None,
            range_type="ranged", range_ft=120, attack_type="ranged_spell",
            casting_time="action", concentration=False, effects=None,
        )
        raw = make_creature_raw(spell_list=[1])
        actor = make_creature_state(1, team="monsters", position=(0, 0), raw=raw)
        actor.spell_slots = {"2": {"current": 1}}
        actor.movement_remaining = 6
        target = make_creature_state(2, team="heroes", position=(6, 0))
        grid = GridMap(10, 10, {(3, 0)}, set())
        state = CombatState(
            grid=grid,
            creatures=[actor, target],
            spells={1: ray},
        )
        actions = TacticalAI().decide_turn(actor, state)
        assert isinstance(actions[0], MoveAction)
        assert any(isinstance(a, CastSpellAction) for a in actions)

    def test_simple_skips_blocked_spell(self):
        ray = SimpleNamespace(
            id=1, name="Scorching Ray", level=2, damage_dice="2d6", damage_type="fire",
            healing_dice=None, tags=["damage"], aoe_type=None,
            range_type="ranged", range_ft=120, attack_type="ranged_spell",
            casting_time="action", concentration=False, effects=None,
        )
        raw = make_creature_raw(spell_list=[1], equipment=[
            {"name": "Dagger", "type": "weapon", "equipped": True, "damage_dice": "1d4"},
        ])
        actor = make_creature_state(1, team="monsters", position=(0, 0), raw=raw)
        actor.spell_slots = {"2": {"current": 1}}
        target = make_creature_state(2, team="heroes", position=(6, 0))
        grid = GridMap(10, 10, {(3, 0)}, set())
        state = CombatState(
            grid=grid,
            creatures=[actor, target],
            spells={1: ray},
        )
        actions = SimpleAI().decide_turn(actor, state)
        assert not any(a.get("type") == "cast_spell" for a in actions)


class TestFlankingCell:
    def test_opposite_sides_flank(self):
        assert _is_flanking_cell((4, 5), (5, 5), (6, 5))

    def test_same_side_does_not_flank(self):
        assert not _is_flanking_cell((4, 5), (5, 5), (4, 6))


class TestClassFeatureAI:
    def test_simple_uses_second_wind_when_wounded(self):
        from engine.actions.bonus import SecondWindAction

        raw = make_creature_raw(
            level=5,
            class_features=[{"name": "Second Wind", "action_type": "bonus_action"}],
        )
        actor = make_creature_state(1, raw=raw, current_hp=10, max_hp=40)
        actor.class_feature_uses = {"Second Wind": 0}
        enemy = make_creature_state(2, team="monsters", position=(6, 5))
        grid = GridMap(10, 10, set(), set())
        state = CombatState(grid=grid, creatures=[actor, enemy])
        actions = SimpleAI().decide_turn(actor, state)
        assert any(isinstance(a, SecondWindAction) for a in actions)

    def test_tactical_action_surge_after_first_attack_batch(self):
        from engine.actions.attack import AttackAction
        from engine.actions.feature import ActionSurgeAction

        raw = make_creature_raw(
            level=5,
            pc_class="Fighter",
            class_features=[
                {"name": "Action Surge", "action_type": "action"},
                {"name": "Extra Attack", "action_type": "passive", "extra_attacks": 1},
            ],
            equipment=[
                {"name": "Sword", "type": "weapon", "equipped": True, "damage_dice": "1d8"},
            ],
        )
        actor = make_creature_state(1, team="heroes", position=(5, 5), raw=raw)
        actor.class_feature_uses = {"Action Surge": 0}
        target = make_creature_state(2, team="monsters", position=(6, 5))
        grid = GridMap(10, 10, set(), set())
        state = CombatState(grid=grid, creatures=[actor, target])
        actions = TacticalAI().decide_turn(actor, state)

        attacks = [a for a in actions if isinstance(a, AttackAction)]
        surges = [i for i, a in enumerate(actions) if isinstance(a, ActionSurgeAction)]
        assert len(attacks) == 4
        assert len(surges) == 1
        surge_idx = surges[0]
        assert surge_idx == 2  # after first Extra Attack pair
        assert all(isinstance(a, AttackAction) for a in actions[surge_idx + 1 : surge_idx + 3])

    def test_tactical_rogue_hides_before_attacking_for_sneak(self):
        from engine.actions.bonus import CunningAction

        raw = make_creature_raw(
            level=5,
            pc_class="Rogue",
            dexterity=16,
            skill_proficiencies={"stealth": "expert"},
            bonus_actions=[{
                "name": "Cunning Action",
                "subtypes": ["dash", "disengage", "hide"],
            }],
            class_features=[{"name": "Sneak Attack", "action_type": "passive", "sneak_dice": 3}],
            equipment=[
                {"name": "Shortsword", "type": "weapon", "equipped": True,
                 "damage_dice": "1d6", "properties": ["finesse", "light"]},
            ],
        )
        actor = make_creature_state(1, team="heroes", position=(5, 5), raw=raw)
        target = make_creature_state(2, team="monsters", position=(6, 5))
        grid = GridMap(10, 10, set(), set())
        state = CombatState(grid=grid, creatures=[actor, target])
        actions = TacticalAI().decide_turn(actor, state)
        assert isinstance(actions[0], CunningAction)
        assert actions[0].choice == "hide"

    def test_simple_uses_hunters_mark_on_target(self):
        from engine.actions.bonus import HuntersMarkAction

        raw = make_creature_raw(
            level=5,
            class_features=[{
                "name": "Hunter's Mark",
                "action_type": "bonus_action",
                "grants": "hunters_mark",
            }],
        )
        actor = make_creature_state(1, raw=raw, position=(5, 5))
        target = make_creature_state(2, team="monsters", position=(6, 5))
        grid = GridMap(10, 10, set(), set())
        state = CombatState(grid=grid, creatures=[actor, target])
        actions = SimpleAI().decide_turn(actor, state)
        assert any(isinstance(a, HuntersMarkAction) for a in actions)

    def test_tactical_uses_rage_when_not_adjacent(self):
        from engine.actions.feature import RageAction

        raw = make_creature_raw(
            level=5,
            pc_class="Barbarian",
            class_features=[{
                "name": "Rage",
                "grants": "rage",
                "action_type": "bonus_action",
            }],
        )
        actor = make_creature_state(1, raw=raw, position=(0, 0))
        target = make_creature_state(2, team="monsters", position=(8, 8))
        grid = GridMap(10, 10, set(), set())
        state = CombatState(grid=grid, creatures=[actor, target])
        actions = TacticalAI().decide_turn(actor, state)
        assert any(isinstance(a, RageAction) for a in actions)
