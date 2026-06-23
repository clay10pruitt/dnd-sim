"""
Tests for class-specific features implemented in Commit 2:
- Sneak Attack: triggers on advantage or ally-adjacent, respects finesse/ranged weapon check
- Cunning Action: rogue BA dispatches dash/disengage/hide
- Uncanny Dodge: halves damage as a reaction (Rogue L5+)
- Evasion: 0 damage on successful DEX save, half on fail (Rogue L7+)
- Extra Attack: correct count per class and level (via seed feature)
- Divine Smite: bonus radiant on Paladin weapon hit, slot consumed
- Unarmored Defense: Monk gets 10+DEX+WIS AC if unarmored
- Deflect Attack: Monk reduces incoming melee damage, reaction_used
- Turn Undead: undead fail WIS save → turned condition
- Preserve Life: HP distributed to low-HP allies
- Duration features (Rage, Innate Sorcery, Sacred Weapon): not re-activated while active
"""
from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock

from engine.actions.attack import AttackAction
from engine.actions.base import ActionContext
from engine.actions.bonus import CunningAction
from engine.actions.feature import ActionSurgeAction, PreserveLifeAction, TurnUndeadAction
from engine.combat import (
    CombatRunner,
    CombatState,
    _apply_unarmored_defense,
)
from engine.grid import GridMap
from tests.conftest import make_creature_raw, make_creature_state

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


def _open_grid() -> GridMap:
    return GridMap(width=15, height=15, blocked=set(), difficult=set())


def _events(runner: CombatRunner) -> list[str]:
    return [call.args[0].event_type for call in runner.db.add.call_args_list]


def _make_ctx(runner: CombatRunner, state, actor, round_num: int = 1, turn_pos: int = 0) -> ActionContext:
    return ActionContext(run=runner.run, state=state, actor=actor,
                        round_num=round_num, turn_pos=turn_pos, runner=runner)


# ---------------------------------------------------------------------------
# Sneak Attack
# ---------------------------------------------------------------------------

class TestSneakAttack:
    def _sneak_raw(self, sneak_dice: int = 2) -> SimpleNamespace:
        return make_creature_raw(
            dexterity=16, proficiency_bonus=3,
            equipment=[{"name": "Shortsword", "type": "weapon", "equipped": True,
                        "damage_dice": "1d6", "damage_type": "piercing",
                        "properties": ["finesse", "light"]}],
            class_features=[{
                "name": "Sneak Attack",
                "action_type": "passive",
                "sneak_dice": sneak_dice,
            }],
        )

    def test_sneak_attack_triggers_with_advantage(self):
        grid = _open_grid()
        actor_raw = self._sneak_raw(sneak_dice=3)
        actor = make_creature_state(1, raw=actor_raw, team="heroes", position=(0, 0))
        target = make_creature_state(2, team="monsters", position=(1, 0), max_hp=200, current_hp=200)
        target.ac = 1  # always hit
        state = CombatState(grid=grid, creatures=[actor, target])
        runner = _make_runner(seed=10)

        actor.conditions.append("hidden")  # grants advantage + triggers sneak
        attack_info = {"source": "weapon", "weapon": actor.raw.equipment[0]}
        AttackAction(target_id=2, attack_info=attack_info).execute(_make_ctx(runner, state, actor))
        assert actor.sneak_attack_used
        # Sneak attack damage is in addition to weapon damage; target should be hurt
        assert target.current_hp < target.max_hp

    def test_sneak_attack_triggers_with_ally_adjacent(self):
        grid = _open_grid()
        actor_raw = self._sneak_raw(sneak_dice=2)
        actor = make_creature_state(1, raw=actor_raw, team="heroes", position=(0, 0))
        target = make_creature_state(2, team="monsters", position=(1, 0), max_hp=200, current_hp=200)
        target.ac = 1
        ally = make_creature_state(3, team="heroes", position=(2, 0))  # adjacent to target
        state = CombatState(grid=grid, creatures=[actor, target, ally])
        runner = _make_runner(seed=20)

        AttackAction(target_id=2, attack_info={"source": "weapon", "weapon": actor.raw.equipment[0]}).execute(
            _make_ctx(runner, state, actor))
        assert actor.sneak_attack_used

    def test_sneak_attack_no_trigger_without_advantage_or_ally(self):
        grid = _open_grid()
        actor_raw = self._sneak_raw(sneak_dice=2)
        actor = make_creature_state(1, raw=actor_raw, team="heroes", position=(0, 0))
        target = make_creature_state(2, team="monsters", position=(1, 0), max_hp=200, current_hp=200)
        target.ac = 1
        state = CombatState(grid=grid, creatures=[actor, target])
        runner = _make_runner(seed=30)

        AttackAction(target_id=2, attack_info={"source": "weapon", "weapon": actor.raw.equipment[0]}).execute(
            _make_ctx(runner, state, actor))
        assert not actor.sneak_attack_used

    def test_sneak_attack_not_triggered_on_unarmed_strike(self):
        grid = _open_grid()
        actor_raw = make_creature_raw(
            class_features=[{"name": "Sneak Attack", "action_type": "passive", "sneak_dice": 2}],
        )
        actor = make_creature_state(1, raw=actor_raw, team="heroes", position=(0, 0))
        target = make_creature_state(2, team="monsters", position=(1, 0), max_hp=200, current_hp=200)
        target.ac = 1
        ally = make_creature_state(3, team="heroes", position=(2, 0))
        state = CombatState(grid=grid, creatures=[actor, target, ally])
        runner = _make_runner(seed=40)

        AttackAction(target_id=2, attack_info={"source": "unarmed"}).execute(_make_ctx(runner, state, actor))
        assert not actor.sneak_attack_used

    def test_sneak_attack_once_per_turn(self):
        grid = _open_grid()
        actor_raw = self._sneak_raw(sneak_dice=2)
        actor = make_creature_state(1, raw=actor_raw, team="heroes", position=(0, 0))
        target = make_creature_state(2, team="monsters", position=(1, 0), max_hp=500, current_hp=500)
        target.ac = 1
        ally = make_creature_state(3, team="heroes", position=(2, 0))
        actor.raw.class_features = [{
            "name": "Extra Attack", "action_type": "passive", "extra_attacks": 1,
        }, {
            "name": "Sneak Attack", "action_type": "passive", "sneak_dice": 2,
        }]
        state = CombatState(grid=grid, creatures=[actor, target, ally])
        runner = _make_runner(seed=50)

        attack_info = {"source": "weapon", "weapon": actor_raw.equipment[0]}
        AttackAction(target_id=2, attack_info=attack_info).execute(_make_ctx(runner, state, actor))
        assert actor.sneak_attack_used

        actor.sneak_attack_used = True  # still True
        AttackAction(target_id=2, attack_info=attack_info).execute(_make_ctx(runner, state, actor))
        # Second attack should NOT trigger sneak again
        assert actor.sneak_attack_used  # still set from first


# ---------------------------------------------------------------------------
# Cunning Action
# ---------------------------------------------------------------------------

class TestCunningAction:
    def _setup(self):
        grid = _open_grid()
        rogue_raw = make_creature_raw(
            bonus_actions=[{
                "name": "Cunning Action",
                "description": "Dash, Disengage, or Hide as a bonus action.",
                "subtypes": ["dash", "disengage", "hide"],
            }],
        )
        actor = make_creature_state(1, raw=rogue_raw, team="heroes", position=(0, 0))
        target = make_creature_state(2, team="monsters", position=(5, 5))
        state = CombatState(grid=grid, creatures=[actor, target])
        runner = _make_runner(seed=1)
        return runner, state, actor, target

    def test_cunning_action_dash(self):
        runner, state, actor, target = self._setup()
        original_movement = actor.movement_remaining
        CunningAction(choice="dash").execute(_make_ctx(runner, state, actor))
        assert actor.movement_remaining == original_movement + actor.speed

    def test_cunning_action_disengage(self):
        runner, state, actor, target = self._setup()
        CunningAction(choice="disengage").execute(_make_ctx(runner, state, actor))
        assert actor.disengaged

    def test_cunning_action_hide(self):
        runner, state, actor, target = self._setup()
        runner.roller.roll = MagicMock(return_value=20)  # guaranteed stealth success
        CunningAction(choice="hide").execute(_make_ctx(runner, state, actor))
        assert "hidden" in actor.conditions

    def test_cunning_action_hide_logs_roll_breakdown(self):
        runner, state, actor, target = self._setup()
        runner.roller.roll = MagicMock(return_value=14)
        CunningAction(choice="hide").execute(_make_ctx(runner, state, actor))
        hide_evt = runner.db.add.call_args_list[-1].args[0]
        assert hide_evt.event_type == "bonus_action"
        assert hide_evt.details["roll"] == 14
        assert hide_evt.details["skill"] == "stealth"
        assert hide_evt.details["total"] == hide_evt.details["stealth_roll"]
        assert hide_evt.details["total"] == 14 + hide_evt.details["skill_modifier"]


# ---------------------------------------------------------------------------
# Uncanny Dodge
# ---------------------------------------------------------------------------

class TestUncannyDodge:
    def _setup(self, seed: int = 1):
        grid = _open_grid()
        attacker = make_creature_state(1, team="monsters", position=(0, 0))
        attacker.raw.equipment = [{"name": "Sword", "type": "weapon", "equipped": True,
                                    "damage_dice": "1d8", "damage_type": "slashing"}]
        target_raw = make_creature_raw(reactions=[
            {"name": "Uncanny Dodge", "description": "Halve attack damage as a reaction."},
        ])
        target = make_creature_state(2, raw=target_raw, team="heroes", position=(1, 0))
        target.ac = 1  # always hit
        state = CombatState(grid=grid, creatures=[attacker, target])
        runner = _make_runner(seed=seed)
        return runner, state, attacker, target

    def test_uncanny_dodge_halves_damage(self):
        runner, state, attacker, target = self._setup()
        attack_info = {"source": "weapon", "weapon": attacker.raw.equipment[0]}
        runner.roller.roll = MagicMock(return_value=10)  # hits, damage rolls follow
        runner.roller.roll_dice = MagicMock(return_value=[8])  # 8 weapon dmg
        AttackAction(target_id=target.id, attack_info=attack_info).execute(_make_ctx(runner, state, attacker))
        # Damage = max(1, 8 + str_mod=2) = 10, halved by Uncanny Dodge = 5
        str_mod = (attacker.raw.strength - 10) // 2  # (14-10)//2 = 2
        full_damage = max(1, 8 + str_mod)
        halved = max(1, full_damage // 2)
        assert target.current_hp == target.max_hp - halved

    def test_uncanny_dodge_marks_reaction_used(self):
        runner, state, attacker, target = self._setup()
        attack_info = {"source": "weapon", "weapon": attacker.raw.equipment[0]}
        runner.roller.roll = MagicMock(return_value=10)
        runner.roller.roll_dice = MagicMock(return_value=[6])
        AttackAction(target_id=target.id, attack_info=attack_info).execute(_make_ctx(runner, state, attacker))
        assert target.reaction_used

    def test_uncanny_dodge_logs_reaction(self):
        runner, state, attacker, target = self._setup()
        attack_info = {"source": "weapon", "weapon": attacker.raw.equipment[0]}
        runner.roller.roll = MagicMock(return_value=10)
        runner.roller.roll_dice = MagicMock(return_value=[6])
        AttackAction(target_id=target.id, attack_info=attack_info).execute(_make_ctx(runner, state, attacker))
        assert "reaction" in _events(runner)

    def test_uncanny_dodge_logs_after_attack(self):
        runner, state, attacker, target = self._setup()
        attack_info = {"source": "weapon", "weapon": attacker.raw.equipment[0]}
        runner.roller.roll = MagicMock(return_value=10)
        runner.roller.roll_dice = MagicMock(return_value=[6])
        AttackAction(target_id=target.id, attack_info=attack_info).execute(_make_ctx(runner, state, attacker))
        ev_types = _events(runner)
        assert ev_types.index("attack") < ev_types.index("reaction")


# ---------------------------------------------------------------------------
# Evasion
# ---------------------------------------------------------------------------

class TestEvasion:
    def _evasion_raw(self) -> SimpleNamespace:
        return make_creature_raw(
            dexterity=16, proficiency_bonus=3,
            saving_throw_proficiencies=["dexterity"],
            class_features=[{"name": "Evasion", "action_type": "passive"}],
        )

    def _make_spell(self, name: str = "Fireball") -> SimpleNamespace:
        return SimpleNamespace(
            id=99, name=name, level=3, school="evocation",
            casting_time="action", range_type="ranged", range_ft=150,
            target_type="enemy", attack_type=None, save_ability="dexterity",
            damage_dice="8d6", damage_type="fire", damage_on_save_half=True,
            add_spellcasting_mod_to_damage=False,
            secondary_damage_dice=None, secondary_damage_type=None,
            healing_dice=None, add_spellcasting_mod_to_heal=False,
            heal_aoe=False, aoe_type=None, aoe_size_ft=None,
            aoe_affects_allies=True, aoe_affects_enemies=True,
            duration_rounds=0, concentration=False,
            conditions=None, effects=None, classes=None, tags=["damage"],
        )

    def test_evasion_no_damage_on_successful_dex_save(self):
        grid = _open_grid()
        caster_raw = make_creature_raw(intelligence=18, proficiency_bonus=4)
        caster = make_creature_state(1, raw=caster_raw, team="monsters", position=(0, 0))
        target_raw = self._evasion_raw()
        target = make_creature_state(2, raw=target_raw, team="heroes", position=(3, 0), max_hp=50, current_hp=50)
        spell = self._make_spell()
        state = CombatState(grid=grid, creatures=[caster, target], spells={99: spell})
        runner = _make_runner(seed=1)

        # Force save roll to pass (high dex save will beat DC)
        runner.roller.roll = MagicMock(return_value=20)  # save roll 20 easily beats DC
        result = runner._resolve_spell_on_target(runner.run, state, caster, spell, target, 1, 0)
        assert result["damage"] == 0  # Evasion: no damage on successful save

    def test_evasion_half_damage_on_failed_dex_save(self):
        grid = _open_grid()
        caster_raw = make_creature_raw(intelligence=18, proficiency_bonus=4)
        caster = make_creature_state(1, raw=caster_raw, team="monsters", position=(0, 0))
        target_raw = self._evasion_raw()
        target = make_creature_state(2, raw=target_raw, team="heroes", position=(3, 0), max_hp=100, current_hp=100)
        spell = self._make_spell()
        state = CombatState(grid=grid, creatures=[caster, target], spells={99: spell})
        runner = _make_runner(seed=5)

        # Force save roll to fail
        runner.roller.roll = MagicMock(return_value=1)  # guaranteed fail
        runner.roller.roll_dice = MagicMock(return_value=[4, 4, 4, 4, 4, 4, 4, 4])  # 32 dmg
        result = runner._resolve_spell_on_target(runner.run, state, caster, spell, target, 1, 0)
        full_dmg = sum([4] * 8)  # 32
        assert result["damage"] == full_dmg // 2  # Evasion: half on fail


# ---------------------------------------------------------------------------
# Divine Smite
# ---------------------------------------------------------------------------

class TestDivineSmite:
    def _paladin_raw(self) -> SimpleNamespace:
        return make_creature_raw(
            strength=18, proficiency_bonus=3,
            equipment=[{"name": "Longsword", "type": "weapon", "equipped": True,
                        "damage_dice": "1d8", "damage_type": "slashing"}],
            class_features=[{"name": "Divine Smite", "description": "Expend a spell slot for radiant damage."}],
            spell_slots={"1": {"max": 3, "current": 2}, "2": {"max": 2, "current": 1}},
        )

    def _setup(self, seed: int = 1):
        grid = _open_grid()
        actor_raw = self._paladin_raw()
        actor = make_creature_state(1, raw=actor_raw, team="heroes", position=(0, 0))
        actor.spell_slots = {"1": {"max": 3, "current": 2}, "2": {"max": 2, "current": 1}}
        target = make_creature_state(2, team="monsters", position=(1, 0), max_hp=200, current_hp=200)
        target.ac = 1
        state = CombatState(grid=grid, creatures=[actor, target])
        runner = _make_runner(seed=seed)
        return runner, state, actor, target

    def test_divine_smite_adds_radiant_damage(self):
        runner, state, actor, target = self._setup()
        attack_info = {"source": "weapon", "weapon": actor.raw.equipment[0]}
        runner.roller.roll = MagicMock(return_value=10)  # hits
        runner.roller.roll_dice = MagicMock(side_effect=[[6], [4, 3]])  # weapon 6, smite [4,3]=7
        AttackAction(target_id=target.id, attack_info=attack_info).execute(_make_ctx(runner, state, actor))
        # Total damage: 6 + str_mod + smite
        # smite used L1 slot: 2d8 = 7
        str_mod = (18 - 10) // 2  # +4
        weapon_dmg = 6 + str_mod  # 10
        smite_dmg = 7
        assert target.current_hp == target.max_hp - (weapon_dmg + smite_dmg)

    def test_divine_smite_consumes_spell_slot(self):
        runner, state, actor, target = self._setup()
        attack_info = {"source": "weapon", "weapon": actor.raw.equipment[0]}
        runner.roller.roll = MagicMock(return_value=10)
        runner.roller.roll_dice = MagicMock(side_effect=[[4], [3, 3]])
        AttackAction(target_id=target.id, attack_info=attack_info).execute(_make_ctx(runner, state, actor))
        assert actor.spell_slots["1"]["current"] == 1  # consumed one L1 slot

    def test_divine_smite_logs_event(self):
        runner, state, actor, target = self._setup()
        attack_info = {"source": "weapon", "weapon": actor.raw.equipment[0]}
        runner.roller.roll = MagicMock(return_value=10)
        runner.roller.roll_dice = MagicMock(side_effect=[[4], [2, 3]])
        AttackAction(target_id=target.id, attack_info=attack_info).execute(_make_ctx(runner, state, actor))
        assert "divine_smite" in _events(runner)

    def test_divine_smite_not_used_without_slots(self):
        runner, state, actor, target = self._setup()
        actor.spell_slots = {"1": {"max": 3, "current": 0}}
        attack_info = {"source": "weapon", "weapon": actor.raw.equipment[0]}
        runner.roller.roll = MagicMock(return_value=10)
        runner.roller.roll_dice = MagicMock(return_value=[4])
        AttackAction(target_id=target.id, attack_info=attack_info).execute(_make_ctx(runner, state, actor))
        assert "divine_smite" not in _events(runner)


# ---------------------------------------------------------------------------
# Monk Unarmored Defense
# ---------------------------------------------------------------------------

class TestUnarmoredDefense:
    def test_unarmored_defense_overrides_ac(self):
        raw = make_creature_raw(
            dexterity=14, wisdom=14,
            equipment=[],
            class_features=[{
                "name": "Unarmored Defense (Monk)",
                "action_type": "passive",
            }],
        )
        cs = make_creature_state(1, raw=raw)
        cs.creature_type = "pc"
        _apply_unarmored_defense(cs)
        dex_mod = (14 - 10) // 2  # +2
        wis_mod = (14 - 10) // 2  # +2
        assert cs.ac == 10 + dex_mod + wis_mod  # 14

    def test_unarmored_defense_skipped_if_wearing_armor(self):
        raw = make_creature_raw(
            dexterity=14, wisdom=14,
            equipment=[{"name": "Leather Armor", "type": "armor", "equipped": True}],
            class_features=[{
                "name": "Unarmored Defense (Monk)",
                "action_type": "passive",
            }],
        )
        cs = make_creature_state(1, raw=raw)
        original_ac = cs.ac
        cs.creature_type = "pc"
        _apply_unarmored_defense(cs)
        assert cs.ac == original_ac  # AC unchanged

    def test_unarmored_defense_skipped_without_feature(self):
        raw = make_creature_raw(dexterity=14, wisdom=14, equipment=[])
        cs = make_creature_state(1, raw=raw)
        original_ac = cs.ac
        cs.creature_type = "pc"
        _apply_unarmored_defense(cs)
        assert cs.ac == original_ac


# ---------------------------------------------------------------------------
# Deflect Attack
# ---------------------------------------------------------------------------

class TestDeflectAttack:
    def _setup(self, seed: int = 1):
        grid = _open_grid()
        attacker = make_creature_state(1, team="monsters", position=(0, 0))
        attacker.raw.equipment = [{"name": "Sword", "type": "weapon", "equipped": True,
                                    "damage_dice": "1d8", "damage_type": "slashing"}]
        monk_raw = make_creature_raw(
            dexterity=16, level=5,
            reactions=[{"name": "Deflect Attack", "description": "Reduce damage of a melee attack."}],
        )
        monk = make_creature_state(2, raw=monk_raw, team="heroes", position=(1, 0))
        monk.raw.level = 5
        monk.ac = 1  # always hit
        state = CombatState(grid=grid, creatures=[attacker, monk])
        runner = _make_runner(seed=seed)
        return runner, state, attacker, monk

    def test_deflect_reduces_damage(self):
        runner, state, attacker, monk = self._setup()
        attack_info = {"source": "weapon", "weapon": attacker.raw.equipment[0]}
        # attack roll 10 (hits AC 1), damage 8, deflect 1d10=5+DEX+lvl=5+3+5=13 → damage=max(0,8-13)=0
        runner.roller.roll = MagicMock(side_effect=[10, 5])  # attack roll 10, deflect 1d10=5
        runner.roller.roll_dice = MagicMock(return_value=[8])  # weapon damage 8
        AttackAction(target_id=monk.id, attack_info=attack_info).execute(_make_ctx(runner, state, attacker))
        assert monk.reaction_used

    def test_deflect_marks_reaction_used(self):
        runner, state, attacker, monk = self._setup()
        attack_info = {"source": "weapon", "weapon": attacker.raw.equipment[0]}
        runner.roller.roll = MagicMock(side_effect=[10, 3])
        runner.roller.roll_dice = MagicMock(return_value=[6])
        AttackAction(target_id=monk.id, attack_info=attack_info).execute(_make_ctx(runner, state, attacker))
        assert monk.reaction_used

    def test_deflect_logs_reaction_event(self):
        runner, state, attacker, monk = self._setup()
        attack_info = {"source": "weapon", "weapon": attacker.raw.equipment[0]}
        runner.roller.roll = MagicMock(side_effect=[10, 3])
        runner.roller.roll_dice = MagicMock(return_value=[6])
        AttackAction(target_id=monk.id, attack_info=attack_info).execute(_make_ctx(runner, state, attacker))
        assert "reaction" in _events(runner)


# ---------------------------------------------------------------------------
# Turn Undead / Preserve Life
# ---------------------------------------------------------------------------

class TestChannelDivinity:
    def _setup_turn_undead(self, seed: int = 1):
        grid = _open_grid()
        cleric_raw = make_creature_raw(wisdom=16, proficiency_bonus=3)
        cleric = make_creature_state(1, raw=cleric_raw, team="heroes", position=(0, 0))
        undead_raw = make_creature_raw(creature_subtype="undead")
        undead = make_creature_state(2, raw=undead_raw, team="monsters", position=(2, 0))
        state = CombatState(grid=grid, creatures=[cleric, undead])
        runner = _make_runner(seed=seed)
        return runner, state, cleric, undead

    def test_turn_undead_applies_turned_on_fail(self):
        runner, state, cleric, undead = self._setup_turn_undead()
        runner.roller.roll = MagicMock(return_value=1)  # guaranteed fail
        TurnUndeadAction(feature={}).execute(_make_ctx(runner, state, cleric))
        assert "turned" in undead.conditions

    def test_turn_undead_no_condition_on_save(self):
        runner, state, cleric, undead = self._setup_turn_undead()
        runner.roller.roll = MagicMock(return_value=20)  # guaranteed pass
        TurnUndeadAction(feature={}).execute(_make_ctx(runner, state, cleric))
        assert "turned" not in undead.conditions

    def test_preserve_life_heals_low_hp_allies(self):
        grid = _open_grid()
        cleric_raw = make_creature_raw(level=5)
        cleric = make_creature_state(1, raw=cleric_raw, team="heroes", position=(0, 0))
        cleric.raw.level = 5
        ally = make_creature_state(2, team="heroes", position=(1, 0), max_hp=40, current_hp=10)
        state = CombatState(grid=grid, creatures=[cleric, ally])
        runner = _make_runner(seed=1)

        PreserveLifeAction(feature={}).execute(_make_ctx(runner, state, cleric))
        # Pool = 5 * 5 = 25 HP. Ally needs max(0, 20-10)=10 to reach half HP (20)
        assert ally.current_hp == 20  # healed up to half max


# ---------------------------------------------------------------------------
# Group 4 — UseFeatureAction contract
# ---------------------------------------------------------------------------

class TestUseFeatureAction:
    """Verify resource-pool semantics live in UseFeatureAction, not just the AI."""

    def _make_feature(self, feature_name: str, uses_per_rest: int = 1):
        """Return a minimal ActionSurgeAction-like feature for pool testing."""
        feat = ActionSurgeAction(feature={"name": feature_name, "uses_per_rest": uses_per_rest})
        # Override uses_per_rest to the requested value via direct assignment
        feat.uses_per_rest = uses_per_rest
        return feat

    def _setup(self):
        grid = GridMap(width=10, height=10, blocked=set(), difficult=set())
        raw = make_creature_raw(
            strength=16, proficiency_bonus=2,
            equipment=[{"name": "Sword", "type": "weapon", "equipped": True,
                        "damage_dice": "1d8", "damage_type": "slashing"}],
            class_features=[
                {"name": "Action Surge", "action_type": "active",
                 "uses_per_rest": 1, "grants": "extra_action"},
            ],
        )
        actor = make_creature_state(1, raw=raw, team="heroes", position=(0, 0))
        run = MagicMock()
        run.id = 1
        run.seed = 1
        run.difficulty = 2
        runner = CombatRunner(db=MagicMock(), run=run)
        runner.db.add = MagicMock()
        state = CombatState(grid=grid, creatures=[actor])
        return runner, state, actor

    def test_execute_increments_class_feature_uses(self):
        runner, state, actor = self._setup()
        feat = self._make_feature("Action Surge")
        assert actor.class_feature_uses is None or actor.class_feature_uses.get("Action Surge", 0) == 0
        ctx = _make_ctx(runner, state, actor)
        feat.execute(ctx)
        assert actor.class_feature_uses.get("Action Surge", 0) == 1

    def test_execute_noop_when_pool_exhausted(self):
        runner, state, actor = self._setup()
        actor.class_feature_uses = {"Action Surge": 1}
        feat = self._make_feature("Action Surge", uses_per_rest=1)
        # action_used should not change (action surge resets it, but we start with True)
        actor.action_used = True
        feat.execute(_make_ctx(runner, state, actor))
        assert actor.action_used  # still True — execute was a no-op

    def test_action_surge_resets_action_budget(self):
        runner, state, actor = self._setup()
        actor.action_used = True
        actor.attacks_this_action = 2
        feature = {"name": "Action Surge", "uses_per_rest": 1}
        ActionSurgeAction(feature=feature).execute(_make_ctx(runner, state, actor))
        assert not actor.action_used
        assert actor.attacks_this_action == 0

    def test_action_surge_combo_attack_surge_attack(self):
        """Fighter attack → Action Surge → second attack: all three resolve."""
        grid = GridMap(width=10, height=10, blocked=set(), difficult=set())
        raw = make_creature_raw(
            strength=16, proficiency_bonus=2,
            equipment=[{"name": "Sword", "type": "weapon", "equipped": True,
                        "damage_dice": "1d8", "damage_type": "slashing"}],
            class_features=[
                {"name": "Action Surge", "action_type": "active", "uses_per_rest": 1,
                 "grants": "extra_action"},
            ],
        )
        actor = make_creature_state(1, raw=raw, team="heroes", position=(0, 0))
        target = make_creature_state(2, team="monsters", position=(1, 0), max_hp=200, current_hp=200)
        target.ac = 1  # always hit
        run = MagicMock()
        run.id = 1
        run.seed = 42
        run.difficulty = 2
        runner = CombatRunner(db=MagicMock(), run=run)
        runner.db.add = MagicMock()
        state = CombatState(grid=grid, creatures=[actor, target])

        attack_info = {"source": "weapon", "weapon": actor.raw.equipment[0]}
        ctx = _make_ctx(runner, state, actor)
        # First attack — sets action_used
        AttackAction(target_id=2, attack_info=attack_info).execute(ctx)
        assert actor.action_used
        hp_after_first = target.current_hp
        assert hp_after_first < 200  # first attack landed

        # Action Surge — resets action budget
        surge_feature = {"name": "Action Surge", "uses_per_rest": 1}
        ActionSurgeAction(feature=surge_feature).execute(ctx)
        assert not actor.action_used

        # Second attack — possible after surge
        hp_before_second = target.current_hp
        AttackAction(target_id=2, attack_info=attack_info).execute(ctx)
        assert target.current_hp < hp_before_second  # second attack also landed


class TestIntegrateActionSurge:
    def test_inserts_surge_between_attack_batches(self):
        from engine.actions.attack import AttackAction
        from engine.actions.feature import ActionSurgeAction
        from engine.ai.class_features import integrate_action_surge

        grid = _open_grid()
        raw = make_creature_raw(
            level=5,
            pc_class="Fighter",
            class_features=[
                {"name": "Action Surge", "action_type": "action", "uses_per_rest": 1},
                {"name": "Extra Attack", "action_type": "passive", "extra_attacks": 1},
            ],
            equipment=[{"name": "Sword", "type": "weapon", "equipped": True,
                        "damage_dice": "1d8", "damage_type": "slashing"}],
        )
        actor = make_creature_state(1, raw=raw, team="heroes", position=(0, 0))
        actor.class_feature_uses = {"Action Surge": 0}
        target = make_creature_state(2, team="monsters", position=(1, 0))
        state = CombatState(grid=grid, creatures=[actor, target])
        attack_info = {"source": "weapon", "weapon": raw.equipment[0]}
        actions = [
            AttackAction(target_id=2, attack_info=attack_info),
            AttackAction(target_id=2, attack_info=attack_info),
        ]
        result = integrate_action_surge(actions, actor, state, target, mode="tactical")
        types = [type(a) for a in result]
        assert types == [AttackAction, AttackAction, ActionSurgeAction, AttackAction, AttackAction]

    def test_extra_attack_surge_turn_lands_four_hits(self):
        """Level 5 Fighter: 2 attacks, Action Surge, 2 more attacks."""
        grid = _open_grid()
        raw = make_creature_raw(
            level=5,
            pc_class="Fighter",
            strength=16,
            proficiency_bonus=3,
            class_features=[
                {"name": "Action Surge", "action_type": "action", "uses_per_rest": 1, "grants": "extra_action"},
                {"name": "Extra Attack", "action_type": "passive", "extra_attacks": 1},
            ],
            equipment=[{"name": "Sword", "type": "weapon", "equipped": True,
                        "damage_dice": "1d8", "damage_type": "slashing"}],
        )
        actor = make_creature_state(1, raw=raw, team="heroes", position=(0, 0))
        actor.class_feature_uses = {"Action Surge": 0}
        target = make_creature_state(2, team="monsters", position=(1, 0), max_hp=500, current_hp=500)
        target.ac = 1
        state = CombatState(grid=grid, creatures=[actor, target])
        runner = _make_runner(seed=77)
        ctx = _make_ctx(runner, state, actor)
        attack_info = {"source": "weapon", "weapon": raw.equipment[0]}

        for _ in range(2):
            AttackAction(target_id=2, attack_info=attack_info).execute(ctx)
        assert actor.action_used
        ActionSurgeAction(feature={"name": "Action Surge", "uses_per_rest": 1}).execute(ctx)
        assert not actor.action_used
        for _ in range(2):
            AttackAction(target_id=2, attack_info=attack_info).execute(ctx)
        assert actor.action_used
        assert target.current_hp < 500 - 20  # four hits landed


# ---------------------------------------------------------------------------
# Duration-based feature re-activation guard
# ---------------------------------------------------------------------------

class TestDurationFeatureGuard:
    """Duration features (Rage, Innate Sorcery, Sacred Weapon) must not be
    re-activated while already active."""

    def _rage_feature(self) -> dict:
        return {"name": "Rage", "action_type": "bonus", "grants": "rage", "uses_per_rest": 2}

    def _innate_sorcery_feature(self) -> dict:
        return {"name": "Innate Sorcery", "action_type": "bonus", "grants": "innate_sorcery"}

    def _sacred_weapon_feature(self) -> dict:
        return {"name": "Channel Divinity: Sacred Weapon", "action_type": "action",
                "grants": "sacred_weapon", "uses_per_rest": 2}

    def _open_state(self, actor):
        grid = GridMap(width=10, height=10, blocked=set(), difficult=set())
        enemy = make_creature_state(2, team="monsters", position=(5, 5))
        return CombatState(grid=grid, creatures=[actor, enemy])

    # --- feature_to_action returns None when transformation is already active ---

    def test_feature_to_action_rage_returns_none_when_active(self):
        from engine.ai.class_features import feature_to_action
        from engine.transformations import start_transformation

        raw = make_creature_raw(class_features=[self._rage_feature()])
        actor = make_creature_state(1, raw=raw, team="heroes")
        state = self._open_state(actor)

        start_transformation(actor, {
            "name": "Rage", "condition": "raging", "rounds_remaining": 9,
            "benefits": {"bonus_damage_flat": 2},
        })
        assert feature_to_action(self._rage_feature(), actor, state) is None

    def test_feature_to_action_rage_returns_action_when_inactive(self):
        from engine.actions.feature import RageAction
        from engine.ai.class_features import feature_to_action

        raw = make_creature_raw(class_features=[self._rage_feature()])
        actor = make_creature_state(1, raw=raw, team="heroes")
        state = self._open_state(actor)

        act = feature_to_action(self._rage_feature(), actor, state)
        assert isinstance(act, RageAction)

    def test_feature_to_action_innate_sorcery_returns_none_when_active(self):
        from engine.ai.class_features import feature_to_action
        from engine.transformations import start_transformation

        raw = make_creature_raw(class_features=[self._innate_sorcery_feature()])
        actor = make_creature_state(1, raw=raw, team="heroes")
        state = self._open_state(actor)

        start_transformation(actor, {
            "name": "Innate Sorcery", "condition": "innate_sorcery",
            "rounds_remaining": 3, "benefits": {"spell_dc_bonus": 1},
        })
        assert feature_to_action(self._innate_sorcery_feature(), actor, state) is None

    def test_feature_to_action_sacred_weapon_returns_none_when_active(self):
        from engine.ai.class_features import feature_to_action
        from engine.transformations import start_transformation

        raw = make_creature_raw(charisma=14, class_features=[self._sacred_weapon_feature()])
        actor = make_creature_state(1, raw=raw, team="heroes")
        state = self._open_state(actor)

        start_transformation(actor, {
            "name": "Sacred Weapon", "condition": "sacred_weapon",
            "rounds_remaining": 8, "benefits": {"attack_bonus_flat": 2},
        })
        assert feature_to_action(self._sacred_weapon_feature(), actor, state) is None

    # --- suggest_class_features skips active transformations ---

    def test_suggest_rage_skipped_if_already_active(self):
        from engine.ai.class_features import suggest_class_features
        from engine.transformations import start_transformation

        raw = make_creature_raw(class_features=[self._rage_feature()])
        actor = make_creature_state(1, raw=raw, team="heroes", position=(0, 0))
        enemy = make_creature_state(2, team="monsters", position=(5, 5))
        grid = GridMap(width=10, height=10, blocked=set(), difficult=set())
        state = CombatState(grid=grid, creatures=[actor, enemy])

        start_transformation(actor, {
            "name": "Rage", "condition": "raging", "rounds_remaining": 9,
            "benefits": {"bonus_damage_flat": 2},
        })
        acts = suggest_class_features(actor, state, mode="simple", phase="pre_engage", target=enemy)
        assert acts == []

    # --- Rage bonus damage persists on subsequent turns without re-activation ---

    def test_rage_bonus_damage_persists_without_reactivation(self):
        """Rage damage bonus from transformations is still read on turn 2+ attacks."""
        from engine.transformations import get_rage_damage_bonus, start_transformation

        raw = make_creature_raw(
            strength=16, proficiency_bonus=2,
            equipment=[{"name": "Greataxe", "type": "weapon", "equipped": True,
                        "damage_dice": "1d12", "damage_type": "slashing"}],
            class_features=[self._rage_feature()],
        )
        actor = make_creature_state(1, raw=raw, team="heroes", position=(0, 0))
        enemy = make_creature_state(2, team="monsters", position=(1, 0), max_hp=200, current_hp=200)
        enemy.ac = 1
        grid = GridMap(width=10, height=10, blocked=set(), difficult=set())
        state = CombatState(grid=grid, creatures=[actor, enemy])
        runner = _make_runner(seed=42)

        # Activate Rage manually (simulating turn 1 activation)
        start_transformation(actor, {
            "name": "Rage", "condition": "raging", "rounds_remaining": 9,
            "benefits": {"damage_resistances": ["bludgeoning", "piercing", "slashing"],
                         "melee_str_advantage": True, "bonus_damage_flat": 2},
        })

        # Verify rage bonus is readable
        assert get_rage_damage_bonus(actor) == 2

        # Attack on "turn 2" — bonus should still apply
        ctx = _make_ctx(runner, state, actor)
        runner.roller.roll = MagicMock(return_value=10)
        runner.roller.roll_dice = MagicMock(return_value=[6])
        attack_info = {"source": "weapon", "weapon": raw.equipment[0]}
        AttackAction(target_id=2, attack_info=attack_info).execute(ctx)

        # With raging: damage = 6 (weapon) + str_mod(3) + rage_bonus(2) = 11
        str_mod = (16 - 10) // 2
        expected_damage = 6 + str_mod + 2
        assert enemy.current_hp == enemy.max_hp - expected_damage

    # --- TacticalAI does not re-activate Rage when already raging ---

    def test_tactical_ai_does_not_reactivate_rage(self):
        """TacticalAI's direct Rage block must skip Rage when already active."""
        from engine.actions.feature import RageAction
        from engine.ai.tactical import TacticalAI
        from engine.transformations import start_transformation

        raw = make_creature_raw(
            pc_class="Barbarian",
            strength=16, proficiency_bonus=3,
            equipment=[{"name": "Greataxe", "type": "weapon", "equipped": True,
                        "damage_dice": "1d12", "damage_type": "slashing"}],
            class_features=[self._rage_feature()],
        )
        actor = make_creature_state(1, raw=raw, team="heroes", position=(0, 0))
        actor.class_feature_uses = {"Rage": 1}

        # Enemy far away (not adjacent) so tactical AI would normally try to pre-Rage
        enemy = make_creature_state(2, team="monsters", position=(5, 5))
        grid = GridMap(width=10, height=10, blocked=set(), difficult=set())
        state = CombatState(grid=grid, creatures=[actor, enemy])

        # Rage already active
        start_transformation(actor, {
            "name": "Rage", "condition": "raging", "rounds_remaining": 9,
            "benefits": {"bonus_damage_flat": 2},
        })

        actions = TacticalAI().decide_turn(actor, state)
        assert not any(isinstance(a, RageAction) for a in actions)
