"""LOS-aware action planning for tactical combat AI."""
from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from engine.ai.simple import _choose_attack
from engine.spell_targeting import (
    best_move_toward_spell_los,
    can_cast_spell_at,
    cells_with_spell_los,
    count_enemies_in_aoe,
    find_best_aoe_placement,
    is_damage_spell,
)

if TYPE_CHECKING:
    from engine.actions.base import Action
    from engine.ai.tactical import TacticalAI
    from engine.combat import CombatState, CreatureState


DELAY_PENALTY = 3.0


@dataclass
class ActionPlan:
    actions: list[Action]
    score: float
    intent: dict | None = None


class ActionPlanner:
    def __init__(self, ai: TacticalAI) -> None:
        self.ai = ai

    def try_fulfill_intent(
        self,
        actor: CreatureState,
        state: CombatState,
    ) -> ActionPlan | None:
        intent = actor.ai_intent
        if not intent or intent.get("kind") != "cast_spell":
            return None

        spell_id = intent.get("spell_id")
        target_id = intent.get("target_id")
        spell = state.spells.get(spell_id) if spell_id else None
        target = state.get_by_id(target_id) if target_id else None
        if not spell or (target_id and (not target or target.is_dead)):
            actor.ai_intent = None
            return None

        cast_action = self._build_cast_action(actor, state, spell_id, spell, target_id, target)
        # build a temp dict for can_cast_spell_at which reads from dict
        _check = self._cast_action_to_dict(cast_action)
        if can_cast_spell_at(state, actor, spell, target_id, _check, avoid_allies=True):
            actor.ai_intent = None
            return ActionPlan(
                actions=[cast_action],
                score=self._spell_score(actor, state, spell, target),
            )

        goal = intent.get("goal_cell")
        if goal:
            move = self._step_toward(actor, state, tuple(goal))
            if move:
                return ActionPlan(actions=[move], score=1.0, intent=intent)

        actor.ai_intent = None
        return None

    def pick_best(
        self,
        actor: CreatureState,
        target: CreatureState,
        state: CombatState,
        *,
        survivability: float,
        prefer_ranged: bool,
    ) -> ActionPlan | None:
        plans = self.generate_plans(
            actor, target, state,
            survivability=survivability,
            prefer_ranged=prefer_ranged,
        )
        if not plans:
            return None
        return max(plans, key=lambda p: p.score)

    def generate_plans(
        self,
        actor: CreatureState,
        target: CreatureState,
        state: CombatState,
        *,
        survivability: float,
        prefer_ranged: bool,
    ) -> list[ActionPlan]:
        plans: list[ActionPlan] = []
        grid = state.grid

        from engine.actions.attack import AttackAction
        from engine.actions.move import MoveAction
        from engine.combat_helpers import _attack_viable, _extra_attack_count

        for sid in self.ai._usable_spell_ids(actor, state):
            sp = state.spells[sid]
            if not getattr(sp, "damage_dice", None) or not getattr(sp, "tags", None):
                continue
            if "damage" not in sp.tags:
                continue
            if not self.ai._has_spell_slot(actor, sp.level):
                continue
            if actor.action_used:
                continue

            cast_action = self._build_cast_action(actor, state, sid, sp, target.id, target)
            score = self._spell_score(actor, state, sp, target)
            _check = self._cast_action_to_dict(cast_action)

            if can_cast_spell_at(state, actor, sp, target.id, _check, avoid_allies=True):
                pre_move = self._aoe_positioning_move(actor, sp, target, state)
                actions = ([pre_move] if pre_move else []) + [cast_action]
                plans.append(ActionPlan(actions=actions, score=score))
                continue

            los_cells = cells_with_spell_los(state, actor, sp, target, avoid_allies=True)
            alternate_cells = [c for c in los_cells if c != actor.position]
            if alternate_cells:
                best_cell = min(
                    alternate_cells,
                    key=lambda c: grid.distance(c, actor.position),
                )
                move = self._move_to(actor, state, best_cell)
                if move:
                    plans.append(ActionPlan(
                        actions=[move, cast_action],
                        score=score - 0.5,
                    ))
                continue

            pursuit = best_move_toward_spell_los(
                state, actor, sp, target, avoid_allies=True,
            )
            if pursuit:
                step, goal = pursuit
                move = self._move_to(actor, state, step)
                if move:
                    rounds_est = max(1.0, grid.distance(actor.position, goal) / max(actor.speed, 1))
                    aoe_intent_extras: dict[str, Any] = {}
                    if cast_action.aoe_origin:
                        aoe_intent_extras["aoe_origin"] = list(cast_action.aoe_origin)
                    if cast_action.aoe_direction:
                        aoe_intent_extras["aoe_direction"] = list(cast_action.aoe_direction)
                    intent = {
                        "kind": "cast_spell",
                        "spell_id": sid,
                        "target_id": target.id,
                        "goal_cell": list(goal),
                        **aoe_intent_extras,
                    }
                    plans.append(ActionPlan(
                        actions=[move],
                        score=score - DELAY_PENALTY * rounds_est,
                        intent=intent,
                    ))

        if not actor.action_used and actor.creature_type == "monster":
            from engine.actions.monster_save import MonsterSaveAction
            from engine.ai.monster_actions import (
                build_multiattack_with_save,
                choose_save_action,
                multiattack_save_action,
                save_action_score,
                save_action_viable,
            )

            is_adjacent = grid.adjacent(actor.position, target.position)
            if multiattack_save_action(actor) is not None:
                multi_actions = build_multiattack_with_save(
                    actor, target, state, actor.position,
                )
                if multi_actions:
                    plans.append(ActionPlan(actions=multi_actions, score=3.8))
            else:
                save = choose_save_action(actor, target, state, actor.position)
                if save and save_action_viable(
                    save, actor, actor.position, target.position, state,
                ):
                    plans.append(ActionPlan(
                        actions=[
                            MonsterSaveAction(target_id=target.id, action_info=save),
                        ],
                        score=save_action_score(save),
                    ))

            if not is_adjacent:
                save = choose_save_action(actor, target, state, actor.position)
                if (
                    save
                    and multiattack_save_action(actor) is None
                    and not save_action_viable(
                        save, actor, actor.position, target.position, state,
                    )
                ):
                    flank_candidates = self.ai._get_flank_candidates(
                        actor, target, state.living_allies_of(actor), state,
                    )
                    move = self.ai._choose_move(
                        actor, target, state, extra_candidates=flank_candidates,
                    )
                    if move and isinstance(move, MoveAction):
                        dest = move.destination
                        if save_action_viable(save, actor, dest, target.position, state):
                            plans.append(ActionPlan(
                                actions=[
                                    move,
                                    MonsterSaveAction(
                                        target_id=target.id, action_info=save,
                                    ),
                                ],
                                score=save_action_score(save) - 0.3,
                            ))

        if not actor.action_used:
            is_adjacent = grid.adjacent(actor.position, target.position)
            attack_adjacent = is_adjacent and not prefer_ranged
            attack = _choose_attack(actor, adjacent=attack_adjacent)

            if attack and _attack_viable(attack, actor.position, target.position, grid):
                n_attacks = _extra_attack_count(actor) + 1
                attack_actions = [
                    AttackAction(target_id=target.id, attack_info=attack)
                    for _ in range(n_attacks)
                ]
                plans.append(ActionPlan(
                    actions=attack_actions,
                    score=2.0 + (0.5 if is_adjacent else 0.0),
                ))

            if not is_adjacent:
                flank_candidates = self.ai._get_flank_candidates(
                    actor, target, state.living_allies_of(actor), state,
                )
                move = self.ai._choose_move(
                    actor, target, state, extra_candidates=flank_candidates,
                )
                if move and isinstance(move, MoveAction):
                    dest = move.destination
                    dest_adjacent = grid.adjacent(dest, target.position)
                    dest_attack_adjacent = dest_adjacent and not prefer_ranged
                    dest_attack = _choose_attack(actor, adjacent=dest_attack_adjacent)
                    if dest_attack and _attack_viable(dest_attack, dest, target.position, grid):
                        n_attacks = _extra_attack_count(actor) + 1
                        attack_actions = [
                            AttackAction(target_id=target.id, attack_info=dest_attack)
                            for _ in range(n_attacks)
                        ]
                        plans.append(ActionPlan(
                            actions=[move, *attack_actions],
                            score=2.5 + (0.5 if dest_adjacent else 0.0),
                        ))
                    else:
                        plans.append(ActionPlan(actions=[move], score=1.0))

        return plans

    def _spell_score(
        self,
        actor: CreatureState,
        state: CombatState,
        spell: Any,
        target: CreatureState,
    ) -> float:
        if spell.aoe_type:
            placement = find_best_aoe_placement(
                state, actor, spell, [target], avoid_allies=True,
            )
            if not placement:
                return -1.0
            origin, direction = placement
            hits = count_enemies_in_aoe(state, actor, spell, origin, direction)
            return spell.level * 2 + max(0, hits - 1) * 0.5
        # Cantrips score 0 via level*2 and lose to move (1.0); keep them above
        # empty move plans while still below levelled spells and adjacent melee.
        if spell.level == 0:
            return 1.5
        score = float(spell.level * 2)
        # Auto-hit (Magic Missile) is more reliable than same-level attack rolls.
        if any(e.get("type") == "auto_hit" for e in (spell.effects or [])):
            score += 0.25
        return score

    def _build_cast_action(
        self,
        actor: CreatureState,
        state: CombatState,
        spell_id: int,
        spell: Any,
        target_id: int | None,
        target: CreatureState | None,
    ) -> Any:
        from engine.spell_effects import build_cast_spell_action

        aoe_origin: tuple[int, int] | None = None
        aoe_direction: tuple[int, int] | None = None
        if spell.aoe_type and target:
            placement = find_best_aoe_placement(
                state, actor, spell, [target], avoid_allies=True,
            )
            if placement:
                aoe_origin, aoe_direction = placement
        return build_cast_spell_action(
            state, actor, spell_id, target_id,
            aoe_origin=aoe_origin,
            aoe_direction=aoe_direction,
        )

    @staticmethod
    def _cast_action_to_dict(cast_action: Any) -> dict[str, Any]:
        """Convert a CastSpellAction to the dict format expected by can_cast_spell_at."""
        d: dict[str, Any] = {
            "type": "cast_spell",
            "spell_id": cast_action.spell_id,
            "target_id": cast_action.target_id,
        }
        if cast_action.aoe_origin:
            d["aoe_origin"] = list(cast_action.aoe_origin)
        if cast_action.aoe_direction:
            d["aoe_direction"] = list(cast_action.aoe_direction)
        if cast_action.ray_targets:
            d["ray_targets"] = list(cast_action.ray_targets)
        return d

    def _aoe_positioning_move(
        self,
        actor: CreatureState,
        spell: Any,
        target: CreatureState,
        state: CombatState,
    ) -> Any | None:
        if not (
            spell.aoe_type
            and is_damage_spell(spell)
            and getattr(spell, "range_type", None) == "self"
            and spell.aoe_type in ("line", "cone", "cube")
        ):
            return None
        return self.ai._try_aoe_positioning_move(actor, spell, target, state)

    def _move_to(
        self,
        actor: CreatureState,
        state: CombatState,
        destination: tuple[int, int],
    ) -> Any | None:
        from engine.actions.move import MoveAction

        grid = state.grid
        occupied = {c.position for c in state.all_living() if c.id != actor.id}
        reachable = grid.reachable_cells(actor.position, actor.movement_remaining, occupied=occupied)
        if destination not in reachable or destination == actor.position:
            return None
        return MoveAction(destination=destination, cost=reachable[destination])

    def _step_toward(
        self,
        actor: CreatureState,
        state: CombatState,
        goal: tuple[int, int],
    ) -> Any | None:
        grid = state.grid
        occupied = {c.position for c in state.all_living() if c.id != actor.id}
        path = grid.find_path(actor.position, goal, occupied=occupied)
        if len(path) < 2:
            return None
        reachable = grid.reachable_cells(actor.position, actor.movement_remaining, occupied=occupied)
        for step in path[1:]:
            if step in reachable:
                return self._move_to(actor, state, step)
        return None
