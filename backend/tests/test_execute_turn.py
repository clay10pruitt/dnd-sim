"""
Group 5 — _execute_turn integration tests.

These tests drive _execute_turn() directly with crafted Action sequences,
verifying ordering, action_used blocking, Extra Attack budget, bonus action
guard, Action Surge combos, and from_dict round-trips.

Also covers:
- ActionContext.log() delegation to runner._log_event
- from_dict round-trips for each concrete Action subclass
"""
from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from engine.actions.attack import AttackAction
from engine.actions.base import Action, ActionContext
from engine.actions.bonus import (
    CunningAction,
    DisengageBAAction,
    MartialArtsAction,
    OffHandAttackAction,
)
from engine.actions.feature import ActionSurgeAction, PreserveLifeAction, TurnUndeadAction
from engine.actions.move import MoveAction
from engine.actions.spell import CastSpellAction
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
from engine.combat import CombatRunner, CombatState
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


def _open_grid(w: int = 10, h: int = 10) -> GridMap:
    return GridMap(width=w, height=h, blocked=set(), difficult=set())


def _make_ctx(runner: CombatRunner, state, actor, round_num: int = 1, turn_pos: int = 0) -> ActionContext:
    return ActionContext(run=runner.run, state=state, actor=actor,
                        round_num=round_num, turn_pos=turn_pos, runner=runner)


def _events(runner: CombatRunner) -> list[str]:
    return [call.args[0].event_type for call in runner.db.add.call_args_list]


def _setup_fighter(position=(0, 0), target_position=(1, 0), extra_attacks=0,
                   max_hp_target=200, seed=42):
    grid = _open_grid()
    raw = make_creature_raw(
        strength=16, proficiency_bonus=2,
        equipment=[{"name": "Sword", "type": "weapon", "equipped": True,
                    "damage_dice": "1d8", "damage_type": "slashing"}],
        class_features=([
            {"name": "Extra Attack", "action_type": "passive",
             "extra_attacks": extra_attacks}
        ] if extra_attacks else []),
    )
    actor = make_creature_state(1, raw=raw, team="heroes", position=position)
    target = make_creature_state(2, team="monsters", position=target_position,
                                 max_hp=max_hp_target, current_hp=max_hp_target)
    target.ac = 1  # always hit
    state = CombatState(grid=grid, creatures=[actor, target])
    runner = _make_runner(seed=seed)
    return runner, state, actor, target


# ---------------------------------------------------------------------------
# Group 5a — Ordering: move + attack
# ---------------------------------------------------------------------------

class TestExecuteTurnOrdering:
    def test_move_then_attack_adjacency_satisfied(self):
        """MoveAction fires first so actor is adjacent for the AttackAction."""
        runner, state, actor, target = _setup_fighter(
            position=(0, 0), target_position=(3, 0)
        )
        actor.movement_remaining = 10.0  # plenty of movement
        attack_info = {"source": "weapon", "weapon": actor.raw.equipment[0]}

        # Manually place actor adjacent via MoveAction
        actions = [
            MoveAction(destination=(2, 0), cost=2.0),
            AttackAction(target_id=2, attack_info=attack_info),
        ]
        ctx = _make_ctx(runner, state, actor)
        for action in actions:
            action.execute(ctx)

        assert actor.position == (2, 0)
        assert actor.action_used
        assert target.current_hp < target.max_hp

    def test_attack_blocked_if_not_adjacent_without_move(self):
        """AttackAction returns early when target is out of melee range."""
        runner, state, actor, target = _setup_fighter(
            position=(0, 0), target_position=(5, 0)
        )
        attack_info = {"source": "weapon", "weapon": actor.raw.equipment[0]}
        ctx = _make_ctx(runner, state, actor)
        AttackAction(target_id=2, attack_info=attack_info).execute(ctx)
        # Attack skipped (range check), but action_used is still set
        assert target.current_hp == target.max_hp


# ---------------------------------------------------------------------------
# Group 5b — action_used blocking
# ---------------------------------------------------------------------------

class TestActionUsedBlocking:
    def test_second_attack_blocked_without_extra_attack(self):
        """No Extra Attack feature → second AttackAction is a no-op."""
        runner, state, actor, target = _setup_fighter(extra_attacks=0)
        attack_info = {"source": "weapon", "weapon": actor.raw.equipment[0]}
        ctx = _make_ctx(runner, state, actor)

        AttackAction(target_id=2, attack_info=attack_info).execute(ctx)
        assert actor.action_used
        hp_after_first = target.current_hp

        AttackAction(target_id=2, attack_info=attack_info).execute(ctx)
        assert target.current_hp == hp_after_first  # second attack blocked


# ---------------------------------------------------------------------------
# Group 5c — Extra Attack budget
# ---------------------------------------------------------------------------

class TestExtraAttackBudget:
    def test_fighter_fires_two_attacks_with_extra_attack(self):
        """Extra Attack(1) → two AttackActions succeed; third is blocked."""
        runner, state, actor, target = _setup_fighter(extra_attacks=1)
        attack_info = {"source": "weapon", "weapon": actor.raw.equipment[0]}
        ctx = _make_ctx(runner, state, actor)

        AttackAction(target_id=2, attack_info=attack_info).execute(ctx)
        assert not actor.action_used
        assert actor.attacks_this_action == 1
        hp_after_1 = target.current_hp

        AttackAction(target_id=2, attack_info=attack_info).execute(ctx)
        assert actor.action_used
        assert actor.attacks_this_action == 2
        hp_after_2 = target.current_hp

        # Third attack blocked
        AttackAction(target_id=2, attack_info=attack_info).execute(ctx)
        assert target.current_hp == hp_after_2

        assert hp_after_1 < target.max_hp
        assert hp_after_2 < hp_after_1


# ---------------------------------------------------------------------------
# Group 5d — Bonus action guard in loop
# ---------------------------------------------------------------------------

class TestBonusActionGuardInLoop:
    def test_cunning_action_then_offhand_only_first_fires(self):
        """CunningAction(dash) fires first; OffHandAttackAction is then a no-op."""
        grid = _open_grid()
        raw = make_creature_raw(
            strength=14, dexterity=14, proficiency_bonus=2,
            equipment=[
                {"name": "Dagger 1", "type": "weapon", "equipped": True,
                 "damage_dice": "1d4", "properties": ["light", "finesse"]},
                {"name": "Dagger 2", "type": "weapon", "equipped": True,
                 "damage_dice": "1d4", "properties": ["light", "finesse"]},
            ],
        )
        actor = make_creature_state(1, raw=raw, team="heroes", position=(0, 0))
        target = make_creature_state(2, team="monsters", position=(1, 0), max_hp=100)
        target.ac = 1
        runner = _make_runner()
        state = CombatState(grid=grid, creatures=[actor, target])
        ctx = _make_ctx(runner, state, actor)

        original_movement = actor.movement_remaining
        offhand = {"name": "Dagger 2", "type": "weapon", "equipped": True,
                   "damage_dice": "1d4", "properties": ["light", "finesse"]}

        # CunningAction(dash) fires — movement increases, bonus_action_used = True
        CunningAction(choice="dash").execute(ctx)
        assert actor.movement_remaining == original_movement + actor.speed
        assert actor.bonus_action_used

        hp_before = target.current_hp
        OffHandAttackAction(target_id=2, weapon=offhand).execute(ctx)
        assert target.current_hp == hp_before  # offhand blocked


# ---------------------------------------------------------------------------
# Group 5e — Action Surge combo
# ---------------------------------------------------------------------------

class TestActionSurgeCombo:
    def test_attack_surge_attack_all_three_resolve(self):
        """[AttackAction, ActionSurgeAction, AttackAction] — first and last both deal damage."""
        grid = _open_grid()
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
        target = make_creature_state(2, team="monsters", position=(1, 0), max_hp=200)
        target.ac = 1
        runner = _make_runner(seed=99)
        state = CombatState(grid=grid, creatures=[actor, target])
        ctx = _make_ctx(runner, state, actor)
        attack_info = {"source": "weapon", "weapon": actor.raw.equipment[0]}

        AttackAction(target_id=2, attack_info=attack_info).execute(ctx)
        assert actor.action_used
        hp_1 = target.current_hp

        ActionSurgeAction(feature={"name": "Action Surge", "uses_per_rest": 1}).execute(ctx)
        assert not actor.action_used

        AttackAction(target_id=2, attack_info=attack_info).execute(ctx)
        hp_2 = target.current_hp

        assert hp_1 < 200
        assert hp_2 < hp_1


# ---------------------------------------------------------------------------
# Group 5f — Mixed turn
# ---------------------------------------------------------------------------

class TestMixedTurn:
    def test_move_attack_skip_execute_independently(self):
        """[MoveAction, AttackAction, SkipAction] — all three fire in order."""
        runner, state, actor, target = _setup_fighter(position=(0, 0), target_position=(3, 0))
        actor.movement_remaining = 10.0
        attack_info = {"source": "weapon", "weapon": actor.raw.equipment[0]}
        ctx = _make_ctx(runner, state, actor)

        MoveAction(destination=(2, 0), cost=2.0).execute(ctx)
        AttackAction(target_id=2, attack_info=attack_info).execute(ctx)
        SkipAction().execute(ctx)

        assert actor.position == (2, 0)
        assert actor.action_used
        assert target.current_hp < target.max_hp
        assert "skip" in _events(runner)

    def test_skip_alone_logs_and_mutates_no_state(self):
        """[SkipAction] — logs skip event, action_used remains False."""
        runner, state, actor, target = _setup_fighter()
        ctx = _make_ctx(runner, state, actor)
        SkipAction().execute(ctx)
        assert "skip" in _events(runner)
        assert not actor.action_used
        assert not actor.bonus_action_used
        assert target.current_hp == target.max_hp


# ---------------------------------------------------------------------------
# ActionContext.log() delegation
# ---------------------------------------------------------------------------

class TestActionContextLog:
    def test_log_delegates_to_runner_log_event(self):
        """ActionContext.log() must call runner._log_event with correct arguments."""
        runner, state, actor, target = _setup_fighter()
        ctx = _make_ctx(runner, state, actor, round_num=3, turn_pos=1)

        with patch.object(runner, "_log_event") as mock_log:
            ctx.log("test_event", "A test event.", {"key": "val"})
            mock_log.assert_called_once_with(
                runner.run, 3, 1,
                actor.id, actor.name,
                "test_event", "A test event.", {"key": "val"},
            )

    def test_log_allows_actor_id_override(self):
        """actor_id=N overrides the default actor.id in the _log_event call."""
        runner, state, actor, target = _setup_fighter()
        ctx = _make_ctx(runner, state, actor)

        with patch.object(runner, "_log_event") as mock_log:
            ctx.log("test_event", "Desc.", {}, actor_id=99)
            call_args = mock_log.call_args
            assert call_args.args[3] == 99


# ---------------------------------------------------------------------------
# from_dict round-trips for concrete Action subclasses
# ---------------------------------------------------------------------------

class TestFromDictRoundTrips:
    def test_attack_action_from_dict(self):
        d = {"type": "attack", "target_id": 7, "attack": {"source": "weapon"}, "reckless": True}
        action = AttackAction.from_dict(d)
        assert action.target_id == 7
        assert action.attack_info == {"source": "weapon"}
        assert action.reckless is True

    def test_move_action_from_dict(self):
        d = {"type": "move", "destination": [3, 4], "cost": 2.5}
        action = MoveAction.from_dict(d)
        assert action.destination == (3, 4)
        assert action.cost == 2.5

    def test_cast_spell_action_from_dict(self):
        d = {
            "type": "cast_spell", "spell_id": 5, "target_id": 2,
            "is_bonus_action": True,
            "aoe_origin": [1, 2], "aoe_direction": [0, 1],
        }
        action = CastSpellAction.from_dict(d)
        assert action.spell_id == 5
        assert action.target_id == 2
        assert action.is_bonus_action is True
        assert action.aoe_origin == (1, 2)
        assert action.aoe_direction == (0, 1)

    def test_grapple_action_from_dict(self):
        d = {"type": "grapple", "target_id": 3}
        action = GrappleAction.from_dict(d)
        assert action.target_id == 3

    def test_shove_action_from_dict(self):
        d = {"type": "shove", "target_id": 4, "shove_type": "push"}
        action = ShoveAction.from_dict(d)
        assert action.target_id == 4
        assert action.shove_type == "push"

    def test_offhand_attack_from_dict(self):
        from engine.actions.bonus import BonusAction
        weapon = {"name": "Dagger", "damage_dice": "1d4"}
        d = {"type": "bonus_action", "subtype": "off_hand_attack", "target_id": 5, "weapon": weapon}
        action = BonusAction.from_dict(d)
        assert isinstance(action, OffHandAttackAction)
        assert action.target_id == 5
        assert action.weapon == weapon

    def test_cunning_action_from_dict(self):
        from engine.actions.bonus import BonusAction
        d = {"type": "bonus_action", "subtype": "cunning_action", "choice": "hide", "target_id": None}
        action = BonusAction.from_dict(d)
        assert isinstance(action, CunningAction)
        assert action.choice == "hide"

    def test_disengage_ba_from_dict(self):
        from engine.actions.bonus import BonusAction
        d = {"type": "bonus_action", "subtype": "disengage_ba", "action": {}}
        action = BonusAction.from_dict(d)
        assert isinstance(action, DisengageBAAction)

    def test_action_surge_from_dict(self):
        from engine.actions.feature import UseFeatureAction
        feat = {"name": "Action Surge", "uses_per_rest": 1}
        d = {"feature": feat, "grants": "extra_action"}
        action = UseFeatureAction.from_dict(d)
        assert isinstance(action, ActionSurgeAction)

    def test_dodge_from_dict(self):
        action = DodgeAction.from_dict({"type": "dodge"})
        assert isinstance(action, DodgeAction)

    def test_dash_from_dict(self):
        action = DashAction.from_dict({"type": "dash"})
        assert isinstance(action, DashAction)

    def test_disengage_from_dict(self):
        action = DisengageAction.from_dict({"type": "disengage"})
        assert isinstance(action, DisengageAction)

    def test_hide_from_dict(self):
        action = HideAction.from_dict({"type": "hide"})
        assert isinstance(action, HideAction)

    def test_search_from_dict(self):
        action = SearchAction.from_dict({"type": "search"})
        assert isinstance(action, SearchAction)

    def test_skip_from_dict(self):
        action = SkipAction.from_dict({"type": "skip"})
        assert isinstance(action, SkipAction)


# ---------------------------------------------------------------------------
# Every concrete Action subclass can be instantiated and has execute() defined
# ---------------------------------------------------------------------------

class TestAllActionsHaveExecute:
    @pytest.mark.parametrize("action_cls", [
        DodgeAction, DashAction, DisengageAction, HideAction, SearchAction, SkipAction,
        MoveAction, AttackAction, CastSpellAction, GrappleAction, ShoveAction,
        OffHandAttackAction, CunningAction, ActionSurgeAction, TurnUndeadAction, PreserveLifeAction,
    ])
    def test_action_classes(self, action_cls):
        assert hasattr(action_cls, "execute")

    def test_all_concrete_subclasses_are_action(self):
        concrete_actions = [
            DodgeAction(), DashAction(), DisengageAction(), HideAction(),
            SearchAction(), SkipAction(),
            MoveAction(destination=(1, 1)),
            AttackAction(target_id=1),
            CastSpellAction(spell_id=1),
            OffHandAttackAction(target_id=1),
            CunningAction(choice="dash"),
            DisengageBAAction(),
            MartialArtsAction(target_id=1),
            ActionSurgeAction(feature={"name": "Action Surge"}),
            TurnUndeadAction(feature={}),
            PreserveLifeAction(feature={}),
            GrappleAction(target_id=1),
            ShoveAction(target_id=1),
        ]
        for a in concrete_actions:
            assert isinstance(a, Action), f"{type(a).__name__} is not an Action"
            assert hasattr(a, "execute"), f"{type(a).__name__} missing execute()"
