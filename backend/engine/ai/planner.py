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
    from engine.ai.tactical import TacticalAI
    from engine.combat import CombatState, CreatureState


DELAY_PENALTY = 3.0


@dataclass
class ActionPlan:
    actions: list[dict[str, Any]]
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
        if can_cast_spell_at(
            state, actor, spell, target_id, cast_action, avoid_allies=True,
        ):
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

            if can_cast_spell_at(state, actor, sp, target.id, cast_action, avoid_allies=True):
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
                    intent = {
                        "kind": "cast_spell",
                        "spell_id": sid,
                        "target_id": target.id,
                        "goal_cell": list(goal),
                        **{k: v for k, v in cast_action.items() if k.startswith("aoe_")},
                    }
                    plans.append(ActionPlan(
                        actions=[move],
                        score=score - DELAY_PENALTY * rounds_est,
                        intent=intent,
                    ))

        if not actor.action_used:
            is_adjacent = grid.adjacent(actor.position, target.position)
            attack_adjacent = is_adjacent and not prefer_ranged
            attack = _choose_attack(actor, adjacent=attack_adjacent)
            from engine.combat import _attack_viable, _extra_attack_count

            if attack and _attack_viable(attack, actor.position, target.position, grid):
                n_attacks = _extra_attack_count(actor) + 1
                attack_actions = [
                    {"type": "attack", "target_id": target.id, "attack": attack}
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
                if move:
                    dest = tuple(move["destination"])
                    dest_adjacent = grid.adjacent(dest, target.position)
                    dest_attack_adjacent = dest_adjacent and not prefer_ranged
                    dest_attack = _choose_attack(actor, adjacent=dest_attack_adjacent)
                    if dest_attack and _attack_viable(dest_attack, dest, target.position, grid):
                        n_attacks = _extra_attack_count(actor) + 1
                        attack_actions = [
                            {"type": "attack", "target_id": target.id, "attack": dest_attack}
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
        return float(spell.level * 2)

    def _build_cast_action(
        self,
        actor: CreatureState,
        state: CombatState,
        spell_id: int,
        spell: Any,
        target_id: int | None,
        target: CreatureState | None,
    ) -> dict[str, Any]:
        action: dict[str, Any] = {
            "type": "cast_spell",
            "spell_id": spell_id,
            "target_id": target_id,
        }
        if spell.aoe_type and target:
            placement = find_best_aoe_placement(
                state, actor, spell, [target], avoid_allies=True,
            )
            if placement:
                origin, direction = placement
                action["aoe_origin"] = list(origin)
                action["aoe_direction"] = list(direction)
        return action

    def _aoe_positioning_move(
        self,
        actor: CreatureState,
        spell: Any,
        target: CreatureState,
        state: CombatState,
    ) -> dict[str, Any] | None:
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
    ) -> dict[str, Any] | None:
        grid = state.grid
        occupied = {c.position for c in state.all_living() if c.id != actor.id}
        reachable = grid.reachable_cells(actor.position, actor.movement_remaining, occupied=occupied)
        if destination not in reachable or destination == actor.position:
            return None
        return {"type": "move", "destination": destination, "cost": reachable[destination]}

    def _step_toward(
        self,
        actor: CreatureState,
        state: CombatState,
        goal: tuple[int, int],
    ) -> dict[str, Any] | None:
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
