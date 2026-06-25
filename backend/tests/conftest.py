"""Shared fixtures for engine unit tests."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from engine.combat import CombatState, CreatureState
from engine.grid import GridMap


def make_action_ctx(runner, state, actor, round_num: int = 1, turn_pos: int = 0):
    from engine.actions.base import ActionContext
    return ActionContext(
        run=runner.run, state=state, actor=actor,
        round_num=round_num, turn_pos=turn_pos, runner=runner,
    )


def execute_spell(runner, state, caster, action: dict, round_num: int = 1, turn_pos: int = 0) -> None:
    from engine.actions.spell import CastSpellAction
    CastSpellAction.from_dict(action).execute(make_action_ctx(runner, state, caster, round_num, turn_pos))


def execute_attack(runner, state, actor, action: dict, round_num: int = 1, turn_pos: int = 0) -> None:
    from engine.actions.attack import AttackAction
    AttackAction.from_dict(action).execute(make_action_ctx(runner, state, actor, round_num, turn_pos))


def execute_move(runner, state, actor, action: dict, round_num: int = 1, turn_pos: int = 0) -> None:
    from engine.actions.move import MoveAction
    MoveAction.from_dict(action).execute(make_action_ctx(runner, state, actor, round_num, turn_pos))


def make_creature_raw(**overrides) -> SimpleNamespace:
    """Minimal creature template stand-in (no database)."""
    defaults = {
        "strength": 14,
        "dexterity": 12,
        "constitution": 12,
        "intelligence": 10,
        "wisdom": 10,
        "charisma": 10,
        "proficiency_bonus": 2,
        "actions": [],
        "equipment": [],
        "spell_list": [],
        "spell_slots": None,
        "class_features": [],
        "bonus_actions": [],
        "traits": None,
    }
    defaults.update(overrides)
    return SimpleNamespace(**defaults)


def make_creature_state(
    creature_id: int,
    *,
    name: str = "Test",
    team: str | None = "heroes",
    position: tuple[int, int] = (0, 0),
    max_hp: int = 40,
    current_hp: int | None = None,
    raw: SimpleNamespace | None = None,
    is_dead: bool = False,
    target_id: int | None = None,
    last_attacker_id: int | None = None,
    creature_type: str = "pc",
) -> CreatureState:
    return CreatureState(
        id=creature_id,
        creature_template_id=creature_id,
        name=name,
        creature_type=creature_type,
        team=team,
        raw=raw or make_creature_raw(),
        max_hp=max_hp,
        current_hp=current_hp if current_hp is not None else max_hp,
        ac=15,
        speed=6,
        position=position,
        is_dead=is_dead,
        target_id=target_id,
        last_attacker_id=last_attacker_id,
    )


@pytest.fixture
def open_grid() -> GridMap:
    return GridMap(width=10, height=10, blocked=set(), difficult=set())


@pytest.fixture
def combat_state(open_grid: GridMap) -> CombatState:
    return CombatState(grid=open_grid, creatures=[], round_number=1)
