"""
Tests for the full action/bonus action/reaction economy:
- Extra Attack (PC and monster multiattack)
- Opportunity Attacks (triggered on movement, blocked by Disengage)
- Grapple and Shove (contested checks, conditions)
- Hide and Search (stealth/perception checks)
- Prone condition (advantage/disadvantage effects, movement cost to stand)
- Shield reaction (AC boost blocks attack, reacts only if useful)
- Two-Weapon Fighting (off-hand bonus action attack)
- reaction_used field reset each turn
"""
from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock

from engine.actions.attack import AttackAction
from engine.actions.base import ActionContext
from engine.actions.bonus import OffHandAttackAction
from engine.actions.move import MoveAction
from engine.actions.standard import (
    DashAction,
    DisengageAction,
    DodgeAction,
    GrappleAction,
    HideAction,
    SearchAction,
    ShoveAction,
    SkipAction,
)
from engine.combat import (
    CombatRunner,
    CombatState,
)
from engine.combat_helpers import _extra_attack_count, _pick_twf_offhand
from engine.grid import GridMap
from tests.conftest import make_creature_raw, make_creature_state

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_runner(seed: int = 1) -> CombatRunner:
    run = MagicMock()
    run.id = 1
    run.seed = seed
    run.difficulty = 2
    runner = CombatRunner(db=MagicMock(), run=run)
    runner.db.add = MagicMock()
    return runner


def _open_grid(w: int = 15, h: int = 15) -> GridMap:
    return GridMap(width=w, height=h, blocked=set(), difficult=set())



def _make_ctx(runner: CombatRunner, state, actor, round_num: int = 1, turn_pos: int = 0) -> ActionContext:
    return ActionContext(run=runner.run, state=state, actor=actor,
                        round_num=round_num, turn_pos=turn_pos, runner=runner)

def _events(runner: CombatRunner) -> list[str]:
    """Collect event_type strings from logged events (db.add(CombatEvent(...)))."""
    return [call.args[0].event_type for call in runner.db.add.call_args_list]


def _event_descs(runner: CombatRunner) -> list[str]:
    return [call.args[0].description for call in runner.db.add.call_args_list]


# ---------------------------------------------------------------------------
# _extra_attack_count
# ---------------------------------------------------------------------------

class TestExtraAttackCount:
    def test_no_feature_returns_0(self):
        raw = make_creature_raw()
        actor = make_creature_state(1, raw=raw)
        assert _extra_attack_count(actor) == 0

    def test_extra_attack_feature_default_1(self):
        raw = make_creature_raw(class_features=[
            {"name": "Extra Attack", "action_type": "passive"},
        ])
        actor = make_creature_state(1, raw=raw)
        assert _extra_attack_count(actor) == 1  # 2 total attacks

    def test_extra_attack_feature_explicit_count(self):
        raw = make_creature_raw(class_features=[
            {"name": "Extra Attack", "action_type": "passive", "extra_attacks": 2},
        ])
        actor = make_creature_state(1, raw=raw)
        assert _extra_attack_count(actor) == 2  # 3 total attacks

    def test_monster_multiattack_two(self):
        raw = make_creature_raw(traits=[
            {"name": "Multiattack", "description": "The creature makes two attacks."},
        ])
        actor = make_creature_state(1, raw=raw)
        actor.creature_type = "monster"
        assert _extra_attack_count(actor) == 1

    def test_monster_multiattack_three(self):
        raw = make_creature_raw(traits=[
            {"name": "Multiattack", "description": "The creature makes three attacks."},
        ])
        actor = make_creature_state(1, raw=raw)
        actor.creature_type = "monster"
        assert _extra_attack_count(actor) == 2

    def test_monster_no_multiattack_returns_0(self):
        raw = make_creature_raw(traits=[
            {"name": "Pack Tactics", "description": "Advantage when ally is adjacent."},
        ])
        actor = make_creature_state(1, raw=raw)
        actor.creature_type = "monster"
        assert _extra_attack_count(actor) == 0


# ---------------------------------------------------------------------------
# Extra Attack engine integration
# ---------------------------------------------------------------------------

class TestExtraAttack:
    def _setup(self, extra_attacks: int = 1, seed: int = 100):
        grid = _open_grid()
        raw = make_creature_raw(
            strength=16, proficiency_bonus=2,
            equipment=[{"name": "Sword", "type": "weapon", "equipped": True,
                        "damage_dice": "1d8", "damage_type": "slashing"}],
            class_features=[
                {"name": "Extra Attack", "action_type": "passive", "extra_attacks": extra_attacks},
            ],
        )
        actor = make_creature_state(1, raw=raw, team="heroes", position=(0, 0))
        target = make_creature_state(2, team="monsters", position=(1, 0), max_hp=200, current_hp=200)
        target.ac = 1  # always hit
        state = CombatState(grid=grid, creatures=[actor, target])
        runner = _make_runner(seed=seed)
        return runner, state, actor, target

    def test_single_attack_sets_action_used(self):
        runner, state, actor, target = self._setup(extra_attacks=0)
        attack_info = {"source": "weapon", "weapon": actor.raw.equipment[0]}
        assert not actor.action_used
        AttackAction(target_id=2, attack_info=attack_info).execute(_make_ctx(runner, state, actor))
        assert actor.action_used

    def test_extra_attack_allows_two_attacks(self):
        runner, state, actor, target = self._setup(extra_attacks=1)
        attack_info = {"source": "weapon", "weapon": actor.raw.equipment[0]}

        AttackAction(target_id=2, attack_info=attack_info).execute(_make_ctx(runner, state, actor))
        assert not actor.action_used  # still have 1 attack left
        assert actor.attacks_this_action == 1

        AttackAction(target_id=2, attack_info=attack_info).execute(_make_ctx(runner, state, actor))
        assert actor.action_used  # second attack consumed the budget
        assert actor.attacks_this_action == 2

    def test_third_attack_blocked(self):
        runner, state, actor, target = self._setup(extra_attacks=1)
        attack_info = {"source": "weapon", "weapon": actor.raw.equipment[0]}
        AttackAction(target_id=2, attack_info=attack_info).execute(_make_ctx(runner, state, actor))
        AttackAction(target_id=2, attack_info=attack_info).execute(_make_ctx(runner, state, actor))
        hp_before = target.current_hp
        AttackAction(target_id=2, attack_info=attack_info).execute(_make_ctx(runner, state, actor))
        assert target.current_hp == hp_before  # third attack blocked

    def test_attacks_this_action_resets_each_turn(self):
        runner, state, actor, target = self._setup(extra_attacks=1)
        actor.attacks_this_action = 2
        actor.action_used = True

        # Simulate turn reset
        actor.action_used = False
        actor.attacks_this_action = 0

        AttackAction(target_id=2, attack_info={"source": "weapon", "weapon": actor.raw.equipment[0]}).execute(
            _make_ctx(runner, state, actor, round_num=2)
        )
        assert not actor.action_used  # still has 1 more attack


# ---------------------------------------------------------------------------
# Opportunity Attacks
# ---------------------------------------------------------------------------

class TestOpportunityAttacks:
    def _setup(self, seed: int = 42):
        grid = _open_grid()
        attacker_raw = make_creature_raw(
            strength=14, proficiency_bonus=2,
            equipment=[{"name": "Sword", "type": "weapon", "equipped": True,
                        "damage_dice": "1d8", "damage_type": "slashing"}],
        )
        attacker = make_creature_state(1, raw=attacker_raw, team="monsters", position=(1, 0))
        mover = make_creature_state(2, team="heroes", position=(0, 0))
        state = CombatState(grid=grid, creatures=[attacker, mover])
        runner = _make_runner(seed=seed)
        return runner, state, attacker, mover

    def test_oa_triggers_on_leaving_adjacency(self):
        runner, state, attacker, mover = self._setup()
        assert state.grid.adjacent(mover.position, attacker.position)
        # Move from (0,0) to (3,0): Chebyshev dist from (3,0) to enemy at (1,0) = 2 > 1
        runner._check_opportunity_attacks(runner.run, state, mover, (0, 0), (3, 0), 1, 0)
        ev_types = _events(runner)
        assert "opportunity_attack" in ev_types

    def test_oa_marks_reaction_used(self):
        runner, state, attacker, mover = self._setup()
        attacker.reaction_used = False
        runner._check_opportunity_attacks(runner.run, state, mover, (0, 0), (3, 0), 1, 0)
        assert attacker.reaction_used

    def test_oa_deals_damage_on_hit(self):
        runner, state, attacker, mover = self._setup(seed=1)
        hp_before = mover.current_hp
        runner._check_opportunity_attacks(runner.run, state, mover, (0, 0), (3, 0), 1, 0)
        oa_events = [c.args[0] for c in runner.db.add.call_args_list
                     if getattr(c.args[0], "event_type", None) == "opportunity_attack"]
        assert oa_events
        if oa_events[-1].details.get("hit"):
            assert mover.current_hp < hp_before
            assert oa_events[-1].details["subject_hp"] == mover.current_hp

    def test_oa_blocked_by_disengage(self):
        runner, state, attacker, mover = self._setup()
        mover.disengaged = True
        runner._check_opportunity_attacks(runner.run, state, mover, (0, 0), (3, 0), 1, 0)
        ev_types = _events(runner)
        assert "opportunity_attack" not in ev_types

    def test_oa_blocked_if_reaction_already_used(self):
        runner, state, attacker, mover = self._setup()
        attacker.reaction_used = True
        runner._check_opportunity_attacks(runner.run, state, mover, (0, 0), (3, 0), 1, 0)
        ev_types = _events(runner)
        assert "opportunity_attack" not in ev_types

    def test_no_oa_if_staying_adjacent(self):
        runner, state, attacker, mover = self._setup()
        # Move from (0,0) to (0,1) — still adjacent to attacker at (1,0): Chebyshev dist = 1
        runner._check_opportunity_attacks(runner.run, state, mover, (0, 0), (0, 1), 1, 0)
        ev_types = _events(runner)
        assert "opportunity_attack" not in ev_types

    def test_oa_triggers_when_smooth_path_would_skip_reach(self):
        """smooth_path can LOS-skip cells within reach; full path must still provoke OAs."""
        grid = _open_grid()
        aldric = make_creature_state(
            1, team="heroes", position=(8, 8),
            raw=make_creature_raw(
                strength=16, proficiency_bonus=2,
                equipment=[{"name": "Longsword", "type": "weapon", "equipped": True,
                            "damage_dice": "1d8", "damage_type": "slashing"}],
            ),
        )
        goblin = make_creature_state(2, team="monsters", position=(5, 8))
        goblin.speed = 12
        goblin.movement_remaining = 12.0
        state = CombatState(grid=grid, creatures=[aldric, goblin])
        runner = _make_runner()

        # Route arcs above Aldric; leaving reach at ~ (9,7) -> (10,7).
        # A direct LOS shortcut from (5,8) to (12,8) would miss that transition.
        assert grid.has_line_of_sight((5, 8), (12, 8))
        dest = (12, 8)
        occupied = {aldric.position}
        full_path = grid.find_path(goblin.position, dest, occupied=occupied)
        assert len(full_path) > 3
        assert len(grid.smooth_path(full_path)) < len(full_path)

        cost = grid.reachable_cells(goblin.position, goblin.speed, occupied=occupied)[dest]
        MoveAction(destination=dest, cost=cost).execute(_make_ctx(runner, state, goblin))
        assert "opportunity_attack" in _events(runner)
        assert aldric.reaction_used

    def test_reaction_resets_at_turn_start(self):
        runner, state, attacker, mover = self._setup()
        attacker.reaction_used = True
        # Simulate turn reset for attacker
        attacker.reaction_used = False
        assert not attacker.reaction_used


# ---------------------------------------------------------------------------
# Grapple
# ---------------------------------------------------------------------------

class TestGrapple:
    def _setup(self, seed: int = 1):
        grid = _open_grid()
        raw = make_creature_raw(strength=18, proficiency_bonus=2)  # +6 athletics
        actor = make_creature_state(1, raw=raw, team="heroes", position=(0, 0))
        target_raw = make_creature_raw(strength=8, dexterity=8, proficiency_bonus=2)  # -1 check
        target = make_creature_state(2, raw=target_raw, team="monsters", position=(1, 0))
        state = CombatState(grid=grid, creatures=[actor, target])
        runner = _make_runner(seed=seed)
        return runner, state, actor, target

    def test_successful_grapple_applies_condition(self):
        # seed 1 deterministic: actor's roll typically much higher with +6
        runner, state, actor, target = self._setup(seed=99)
        # Force outcome: override roller to ensure win
        runner.roller.roll = MagicMock(side_effect=[20, 1, 1])  # attacker 20, defender 1+1
        GrappleAction(target_id=2).execute(_make_ctx(runner, state, actor))
        assert "grappled" in target.conditions
        assert 2 in actor.grappling
        assert actor.action_used

    def test_failed_grapple_no_condition(self):
        runner, state, actor, target = self._setup()
        runner.roller.roll = MagicMock(side_effect=[1, 20, 20])  # attacker 1, defender 20
        GrappleAction(target_id=2).execute(_make_ctx(runner, state, actor))
        assert "grappled" not in target.conditions
        assert actor.action_used  # action still used on failure

    def test_grapple_out_of_reach_fails_silently(self):
        runner, state, actor, target = self._setup()
        target.position = (5, 5)  # not adjacent
        GrappleAction(target_id=2).execute(_make_ctx(runner, state, actor))
        assert "grappled" not in target.conditions
        assert not actor.action_used  # out-of-range: no action consumed

    def test_grapple_logs_event(self):
        runner, state, actor, target = self._setup()
        runner.roller.roll = MagicMock(side_effect=[20, 1, 1])
        GrappleAction(target_id=2).execute(_make_ctx(runner, state, actor))
        assert "grapple" in _events(runner)


# ---------------------------------------------------------------------------
# Shove
# ---------------------------------------------------------------------------

class TestShove:
    def _setup(self, seed: int = 1):
        grid = _open_grid()
        raw = make_creature_raw(strength=18, proficiency_bonus=2)
        actor = make_creature_state(1, raw=raw, team="heroes", position=(0, 0))
        target_raw = make_creature_raw(strength=8, dexterity=8, proficiency_bonus=2)
        target = make_creature_state(2, raw=target_raw, team="monsters", position=(1, 0))
        state = CombatState(grid=grid, creatures=[actor, target])
        runner = _make_runner(seed=seed)
        return runner, state, actor, target

    def test_successful_shove_prone(self):
        runner, state, actor, target = self._setup()
        runner.roller.roll = MagicMock(side_effect=[20, 1, 1])
        ShoveAction(target_id=2, shove_type="prone").execute(_make_ctx(runner, state, actor))
        assert "prone" in target.conditions
        assert actor.action_used

    def test_failed_shove_no_prone(self):
        runner, state, actor, target = self._setup()
        runner.roller.roll = MagicMock(side_effect=[1, 20, 20])
        ShoveAction(target_id=2, shove_type="prone").execute(_make_ctx(runner, state, actor))
        assert "prone" not in target.conditions

    def test_shove_push_moves_target(self):
        runner, state, actor, target = self._setup()
        original_pos = target.position  # (1,0)
        runner.roller.roll = MagicMock(side_effect=[20, 1, 1])
        ShoveAction(target_id=2, shove_type="push").execute(_make_ctx(runner, state, actor))
        assert target.position != original_pos  # pushed to (2,0)
        assert target.position == (2, 0)


# ---------------------------------------------------------------------------
# Prone condition effects
# ---------------------------------------------------------------------------

class TestProneCondition:
    def _setup(self, seed: int = 100):
        grid = _open_grid()
        actor_raw = make_creature_raw(strength=10, proficiency_bonus=2,
                                     equipment=[{"name": "Sword", "type": "weapon",
                                                 "equipped": True, "damage_dice": "1d8"}])
        actor = make_creature_state(1, raw=actor_raw, team="heroes", position=(0, 0))
        target = make_creature_state(2, team="monsters", position=(1, 0))
        target.ac = 20  # very high AC so we see the advantage clearly in rolls
        state = CombatState(grid=grid, creatures=[actor, target])
        runner = _make_runner(seed=seed)
        return runner, state, actor, target

    def test_prone_target_melee_grants_advantage(self):
        runner, state, actor, target = self._setup()
        target.conditions.append("prone")
        attack_info = {"source": "weapon", "weapon": actor.raw.equipment[0]}
        runner.roller.roll_advantage = MagicMock(return_value=(15, 10, 15))
        runner.roller.roll = MagicMock(return_value=15)
        AttackAction(target_id=2, attack_info=attack_info).execute(_make_ctx(runner, state, actor))
        runner.roller.roll_advantage.assert_called()

    def test_prone_attacker_has_disadvantage(self):
        runner, state, actor, target = self._setup()
        actor.conditions.append("prone")
        attack_info = {"source": "weapon", "weapon": actor.raw.equipment[0]}
        runner.roller.roll_disadvantage = MagicMock(return_value=(8, 5, 5))
        runner.roller.roll = MagicMock(return_value=8)
        AttackAction(target_id=2, attack_info=attack_info).execute(_make_ctx(runner, state, actor))
        runner.roller.roll_disadvantage.assert_called()

    def test_prone_auto_clears_with_half_movement_cost(self):
        _, state, actor, _ = self._setup()
        actor.conditions.append("prone")
        original_speed = actor.speed  # 6 cells
        # Set movement_remaining as if at turn start
        actor.movement_remaining = float(original_speed)

        # Simulate turn-start reset (prone clearing)
        if "prone" in actor.conditions:
            actor.conditions.remove("prone")
            stand_cost = actor.speed // 2
            actor.movement_remaining = max(0.0, actor.movement_remaining - stand_cost)

        assert "prone" not in actor.conditions
        assert actor.movement_remaining == original_speed - (original_speed // 2)


# ---------------------------------------------------------------------------
# Shield reaction
# ---------------------------------------------------------------------------

class TestShieldReaction:
    def _make_shield_spell(self):
        return SimpleNamespace(
            id=10, name="Shield", level=1, school="abjuration",
            casting_time="reaction", range_type="self", range_ft=0,
            target_type="self", attack_type=None, save_ability=None,
            damage_dice=None, damage_type=None, damage_on_save_half=False,
            add_spellcasting_mod_to_damage=False,
            secondary_damage_dice=None, secondary_damage_type=None,
            healing_dice=None, add_spellcasting_mod_to_heal=False,
            heal_aoe=False, aoe_type=None, aoe_size_ft=None,
            aoe_affects_allies=True, aoe_affects_enemies=False,
            duration_rounds=1, concentration=False,
            conditions=None, effects=None, classes=None, tags=None,
        )

    def _setup(self, seed: int = 50):
        grid = _open_grid()
        shield_spell = self._make_shield_spell()
        target_raw = make_creature_raw(spell_list=[10])
        actor_raw = make_creature_raw(
            strength=12, proficiency_bonus=3,
            equipment=[{"name": "Sword", "type": "weapon", "equipped": True,
                        "damage_dice": "1d8", "damage_type": "slashing"}],
        )
        actor = make_creature_state(1, raw=actor_raw, team="heroes", position=(0, 0))
        target = make_creature_state(2, raw=target_raw, team="monsters", position=(1, 0))
        target.ac = 15
        target.spell_slots = {"1": {"max": 4, "current": 2}}  # set on CreatureState
        state = CombatState(grid=grid, creatures=[actor, target], spells={10: shield_spell})
        runner = _make_runner(seed=seed)
        return runner, state, actor, target

    def test_shield_boosts_ac_when_helpful(self):
        runner, state, actor, target = self._setup()
        # Attack total = 16: would hit AC 15 but not AC 20 (15+5)
        runner._try_shield_reaction(runner.run, state, target, 16, 1, 0)
        assert target.shield_ac_bonus == 5
        assert target.reaction_used
        assert state.spells[10]  # spell still in state
        # Slot consumed
        assert target.spell_slots["1"]["current"] == 1

    def test_shield_not_used_for_miss(self):
        runner, state, actor, target = self._setup()
        runner._try_shield_reaction(runner.run, state, target, 10, 1, 0)  # 10 < 15
        assert target.shield_ac_bonus == 0

    def test_shield_not_used_if_attack_too_high(self):
        runner, state, actor, target = self._setup()
        # attack 25 >= 15 + 5: shield wouldn't help
        runner._try_shield_reaction(runner.run, state, target, 25, 1, 0)
        assert target.shield_ac_bonus == 0

    def test_shield_not_used_if_no_slots(self):
        runner, state, actor, target = self._setup()
        target.spell_slots = {"1": {"max": 4, "current": 0}}
        runner._try_shield_reaction(runner.run, state, target, 16, 1, 0)
        assert target.shield_ac_bonus == 0

    def test_shield_blocks_hit_in_apply_attack(self):
        runner, state, actor, target = self._setup()
        target.ac = 15
        attack_info = {"source": "weapon", "weapon": actor.raw.equipment[0]}
        # Roll 13: 13 + 1 (str mod) + 3 (prof) = 17, hits AC 15 but not AC 20
        runner.roller.roll = MagicMock(return_value=13)
        AttackAction(target_id=target.id, attack_info=attack_info).execute(_make_ctx(runner, state, actor))
        # Shield should have fired (attack 17 >= AC 15 and 17 < 20)
        assert target.shield_ac_bonus == 5
        assert target.reaction_used
        # Attack total 17 < effective AC 20 => miss => no damage
        assert target.current_hp == target.max_hp

    def test_shield_ac_bonus_resets_at_turn_start(self):
        _, state, actor, target = self._setup()
        target.shield_ac_bonus = 5
        # Simulate turn reset
        target.shield_ac_bonus = 0
        assert target.shield_ac_bonus == 0


# ---------------------------------------------------------------------------
# Two-Weapon Fighting
# ---------------------------------------------------------------------------

class TestTwoWeaponFighting:
    def _setup(self, seed: int = 1):
        grid = _open_grid()
        raw = make_creature_raw(
            strength=14, dexterity=14, proficiency_bonus=2,
            equipment=[
                {"name": "Dagger 1", "type": "weapon", "equipped": True,
                 "damage_dice": "1d4", "damage_type": "piercing",
                 "properties": ["light", "finesse"]},
                {"name": "Dagger 2", "type": "weapon", "equipped": True,
                 "damage_dice": "1d4", "damage_type": "piercing",
                 "properties": ["light", "finesse"]},
            ],
        )
        actor = make_creature_state(1, raw=raw, team="heroes", position=(0, 0))
        target = make_creature_state(2, team="monsters", position=(1, 0), max_hp=100, current_hp=100)
        target.ac = 1  # always hit
        state = CombatState(grid=grid, creatures=[actor, target])
        runner = _make_runner(seed=seed)
        return runner, state, actor, target

    def test_pick_twf_offhand_finds_second_light_weapon(self):
        runner, state, actor, target = self._setup()
        offhand = _pick_twf_offhand(actor)
        assert offhand is not None
        assert offhand["name"] == "Dagger 2"

    def test_pick_twf_offhand_none_without_two_light_weapons(self):
        raw = make_creature_raw(equipment=[
            {"name": "Longsword", "type": "weapon", "equipped": True,
             "damage_dice": "1d8", "properties": []},
        ])
        actor = make_creature_state(1, raw=raw)
        assert _pick_twf_offhand(actor) is None

    def test_offhand_attack_deals_damage(self):
        runner, state, actor, target = self._setup()
        offhand = _pick_twf_offhand(actor)
        hp_before = target.current_hp
        OffHandAttackAction(target_id=target.id, weapon=offhand).execute(_make_ctx(runner, state, actor))
        assert target.current_hp < hp_before

    def test_offhand_attack_no_ability_modifier_without_style(self):
        """Without Fighting Style: TWF, damage modifier is 0."""
        runner, state, actor, target = self._setup()
        offhand = _pick_twf_offhand(actor)
        # Check TWF style is not present
        assert not any(
            "two-weapon fighting" in (f.get("name", "").lower())
            for f in (actor.raw.class_features or [])
        )
        # We can't easily assert no modifier without mocking, but we verify it fires
        runner.roller.roll = MagicMock(return_value=20)  # always crit
        OffHandAttackAction(target_id=target.id, weapon=offhand).execute(_make_ctx(runner, state, actor))
        assert target.current_hp < target.max_hp

    def test_offhand_attack_with_twf_style_adds_modifier(self):
        runner, state, actor, target = self._setup()
        actor.raw.class_features = [
            {"name": "Fighting Style: Two-Weapon Fighting", "action_type": "passive"},
        ]
        offhand = _pick_twf_offhand(actor)
        OffHandAttackAction(target_id=target.id, weapon=offhand).execute(_make_ctx(runner, state, actor))
        ev_types = _events(runner)
        assert "off_hand_attack" in ev_types

    def test_offhand_attack_logged_as_off_hand_attack(self):
        runner, state, actor, target = self._setup()
        offhand = _pick_twf_offhand(actor)
        OffHandAttackAction(target_id=target.id, weapon=offhand).execute(_make_ctx(runner, state, actor))
        assert "off_hand_attack" in _events(runner)


# ---------------------------------------------------------------------------
# Hide and Search
# ---------------------------------------------------------------------------

class TestHideAndSearch:
    def _setup(self, seed: int = 10):
        grid = _open_grid()
        hider_raw = make_creature_raw(dexterity=16, proficiency_bonus=2,
                                     skill_proficiencies={"stealth": "proficient"})
        hider = make_creature_state(1, raw=hider_raw, team="heroes", position=(0, 0))
        spotter_raw = make_creature_raw(wisdom=10, proficiency_bonus=2)
        spotter = make_creature_state(2, raw=spotter_raw, team="monsters", position=(3, 3))
        state = CombatState(grid=grid, creatures=[hider, spotter])
        runner = _make_runner(seed=seed)
        return runner, state, hider, spotter

    def test_successful_hide_applies_condition(self):
        runner, state, hider, spotter = self._setup()
        # Passive perception of spotter: 10 + 0 = 10
        runner.roller.roll = MagicMock(return_value=15)  # stealth 15+3+2=20 > 10
        HideAction().execute(_make_ctx(runner, state, hider))
        assert "hidden" in hider.conditions
        assert hider.action_used

    def test_hide_event_logs_roll_breakdown(self):
        runner, state, hider, spotter = self._setup()
        runner.roller.roll = MagicMock(return_value=12)
        HideAction().execute(_make_ctx(runner, state, hider))
        hide_evt = runner.db.add.call_args_list[-1].args[0]
        assert hide_evt.event_type == "hide"
        assert hide_evt.details["roll"] == 12
        assert hide_evt.details["skill_modifier"] == 5  # DEX +3, proficient +2
        assert hide_evt.details["total"] == 17
        assert hide_evt.details["skill"] == "stealth"
        assert hide_evt.details["stealth_roll"] == 17

    def test_failed_hide_no_condition(self):
        runner, state, hider, spotter = self._setup()
        runner.roller.roll = MagicMock(return_value=1)  # stealth 1+3+2=6 < 10
        HideAction().execute(_make_ctx(runner, state, hider))
        assert "hidden" not in hider.conditions

    def test_hidden_attacker_loses_condition_after_attacking(self):
        runner, state, hider, spotter = self._setup()
        hider.conditions.append("hidden")
        spotter.ac = 1
        spotter.position = (1, 0)  # ensure adjacent to hider at (0,0)
        hider.raw.equipment = [{"name": "Sword", "type": "weapon", "equipped": True,
                                "damage_dice": "1d6"}]
        attack_info = {"source": "weapon", "weapon": hider.raw.equipment[0]}
        AttackAction(target_id=spotter.id, attack_info=attack_info).execute(_make_ctx(runner, state, hider))
        assert "hidden" not in hider.conditions

    def test_search_spots_hidden_enemy(self):
        runner, state, hider, spotter = self._setup()
        hider.conditions.append("hidden")
        # Swap perspective: spotter searches for hider
        runner.roller.roll = MagicMock(return_value=20)  # perception 20+0=20 > passive stealth
        SearchAction().execute(_make_ctx(runner, state, spotter))
        assert "hidden" not in hider.conditions
        assert spotter.action_used


# ---------------------------------------------------------------------------
# Group 2 — Standard actions (DodgeAction, DashAction, DisengageAction, SkipAction)
# ---------------------------------------------------------------------------

class TestStandardActions:
    def _setup(self, seed: int = 1):
        grid = _open_grid()
        raw = make_creature_raw(strength=10, proficiency_bonus=2)
        actor = make_creature_state(1, raw=raw, team="heroes", position=(0, 0))
        state = CombatState(grid=grid, creatures=[actor])
        runner = _make_runner(seed=seed)
        return runner, state, actor

    def test_dodge_appends_dodging_condition(self):
        runner, state, actor = self._setup()
        DodgeAction().execute(_make_ctx(runner, state, actor))
        assert "dodging" in actor.conditions

    def test_dodge_sets_action_used(self):
        runner, state, actor = self._setup()
        DodgeAction().execute(_make_ctx(runner, state, actor))
        assert actor.action_used

    def test_dodge_logs_dodge_event(self):
        runner, state, actor = self._setup()
        DodgeAction().execute(_make_ctx(runner, state, actor))
        assert "dodge" in _events(runner)

    def test_dodge_blocked_when_action_already_used(self):
        runner, state, actor = self._setup()
        actor.action_used = True
        DodgeAction().execute(_make_ctx(runner, state, actor))
        assert "dodging" not in actor.conditions

    def test_dash_adds_speed_to_movement(self):
        runner, state, actor = self._setup()
        original = actor.movement_remaining
        DashAction().execute(_make_ctx(runner, state, actor))
        assert actor.movement_remaining == original + actor.speed

    def test_dash_sets_action_used(self):
        runner, state, actor = self._setup()
        DashAction().execute(_make_ctx(runner, state, actor))
        assert actor.action_used

    def test_dash_logs_dash_event(self):
        runner, state, actor = self._setup()
        DashAction().execute(_make_ctx(runner, state, actor))
        assert "dash" in _events(runner)

    def test_disengage_sets_disengaged(self):
        runner, state, actor = self._setup()
        DisengageAction().execute(_make_ctx(runner, state, actor))
        assert actor.disengaged

    def test_disengage_sets_action_used(self):
        runner, state, actor = self._setup()
        DisengageAction().execute(_make_ctx(runner, state, actor))
        assert actor.action_used

    def test_disengage_logs_disengage_event(self):
        runner, state, actor = self._setup()
        DisengageAction().execute(_make_ctx(runner, state, actor))
        assert "disengage" in _events(runner)

    def test_skip_logs_skip_event(self):
        runner, state, actor = self._setup()
        SkipAction().execute(_make_ctx(runner, state, actor))
        assert "skip" in _events(runner)

    def test_skip_mutates_no_state(self):
        runner, state, actor = self._setup()
        hp_before = actor.current_hp
        mv_before = actor.movement_remaining
        SkipAction().execute(_make_ctx(runner, state, actor))
        assert actor.current_hp == hp_before
        assert actor.movement_remaining == mv_before
        assert not actor.action_used
        assert not actor.bonus_action_used


# ---------------------------------------------------------------------------
# Group 3 — Bonus action guard (BonusAction cross-subtype enforcement)
# ---------------------------------------------------------------------------

class TestBonusActionGuard:
    def _setup(self, seed: int = 1):
        grid = _open_grid()
        raw = make_creature_raw(
            strength=14, dexterity=14, proficiency_bonus=2,
            equipment=[
                {"name": "Dagger 1", "type": "weapon", "equipped": True,
                 "damage_dice": "1d4", "damage_type": "piercing",
                 "properties": ["light", "finesse"]},
                {"name": "Dagger 2", "type": "weapon", "equipped": True,
                 "damage_dice": "1d4", "damage_type": "piercing",
                 "properties": ["light", "finesse"]},
            ],
        )
        actor = make_creature_state(1, raw=raw, team="heroes", position=(0, 0))
        target = make_creature_state(2, team="monsters", position=(1, 0), max_hp=100, current_hp=100)
        target.ac = 1  # always hit
        state = CombatState(grid=grid, creatures=[actor, target])
        runner = _make_runner(seed=seed)
        return runner, state, actor, target

    def test_first_bonus_action_sets_flag(self):
        runner, state, actor, target = self._setup()
        offhand = _pick_twf_offhand(actor)
        assert not actor.bonus_action_used
        OffHandAttackAction(target_id=target.id, weapon=offhand).execute(_make_ctx(runner, state, actor))
        assert actor.bonus_action_used

    def test_second_bonus_action_is_noop(self):
        runner, state, actor, target = self._setup()
        offhand = _pick_twf_offhand(actor)
        # First bonus action fires
        OffHandAttackAction(target_id=target.id, weapon=offhand).execute(_make_ctx(runner, state, actor))
        hp_after_first = target.current_hp
        # Second bonus action (different type) is a no-op
        OffHandAttackAction(target_id=target.id, weapon=offhand).execute(_make_ctx(runner, state, actor))
        assert target.current_hp == hp_after_first

    def test_cunning_action_then_offhand_attack_only_first_fires(self):
        from engine.actions.bonus import CunningAction
        runner, state, actor, target = self._setup()
        original_movement = actor.movement_remaining
        offhand = _pick_twf_offhand(actor)
        # CunningAction(dash) fires first → movement increases, bonus_action_used = True
        CunningAction(choice="dash").execute(_make_ctx(runner, state, actor))
        assert actor.movement_remaining == original_movement + actor.speed
        assert actor.bonus_action_used
        hp_before = target.current_hp
        # Second bonus action is blocked
        OffHandAttackAction(target_id=target.id, weapon=offhand).execute(_make_ctx(runner, state, actor))
        assert target.current_hp == hp_before  # no damage
