"""
Simple AI: move toward the nearest enemy and attack with a basic attack.
Prioritizes the lowest-HP enemy when multiple are equally close.
Uses a bonus action if one is available and applicable.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from engine.ai.base import BaseAI
from engine.spell_targeting import can_cast_spell_at

if TYPE_CHECKING:
    from engine.actions.base import Action
    from engine.combat import CombatState, CreatureState


class SimpleAI(BaseAI):
    def decide_turn(
        self,
        actor: CreatureState,
        state: CombatState,
    ) -> list[Action]:
        from engine.actions.attack import AttackAction
        from engine.actions.bonus import GenericBonusAction, OffHandAttackAction
        from engine.actions.move import MoveAction
        from engine.actions.standard import SkipAction
        from engine.combat_helpers import _attack_viable, _extra_attack_count, _pick_twf_offhand

        if not state.living_enemies_of(actor):
            return [SkipAction()]

        target = self._refresh_target(actor, state)
        if target is None:
            return [SkipAction()]

        grid = state.grid
        actions: list[Any] = []

        spell_action = self._try_damage_spell(actor, target, state)
        if spell_action:
            if not grid.adjacent(actor.position, target.position):
                move = self._choose_move(actor, target, state)
                if move:
                    actions.append(move)
            actions.append(spell_action)
            return self._maybe_prepend_disengage_ba(actions, actor, state)

        # Move toward target if not already adjacent
        move: MoveAction | None = None
        if not grid.adjacent(actor.position, target.position):
            move = self._choose_move(actor, target, state)
            if move:
                actions.append(move)

        # Attack only if viable from the post-move position
        attack_pos = move.destination if move else actor.position
        is_adjacent = grid.adjacent(attack_pos, target.position)
        attack = _choose_attack(actor, adjacent=is_adjacent)
        if attack and _attack_viable(attack, attack_pos, target.position, grid):
            n_attacks = _extra_attack_count(actor) + 1
            for _ in range(n_attacks):
                actions.append(AttackAction(target_id=target.id, attack_info=attack))

        # TWF off-hand attack before generic bonus actions
        offhand = _pick_twf_offhand(actor)
        if offhand and is_adjacent:
            actions.append(OffHandAttackAction(target_id=target.id, weapon=offhand))
        else:
            # Use a bonus action if available (skip disengage-only BAs — handled by prepend)
            ba = _choose_bonus_action(actor, skip_disengage=True)
            if ba:
                actions.append(GenericBonusAction(action=ba, target_id=target.id))

        return self._maybe_prepend_disengage_ba(actions, actor, state)

    def _try_damage_spell(
        self,
        actor: CreatureState,
        target: CreatureState,
        state: CombatState,
    ) -> Any | None:
        """Cast the highest-level damage spell with clear line of sight."""
        from engine.actions.spell import CastSpellAction

        if actor.action_used:
            return None
        spell_list = actor.raw.spell_list or []
        candidates: list[tuple[int, Any]] = []
        for sid in spell_list:
            if not isinstance(sid, int) or sid not in state.spells:
                continue
            sp = state.spells[sid]
            if not sp.damage_dice or not sp.tags or "damage" not in sp.tags:
                continue
            if sp.level > 0:
                slot = (actor.spell_slots or {}).get(str(sp.level), {})
                if slot.get("current", 0) <= 0:
                    continue
            candidates.append((sid, sp))
        if not candidates:
            return None

        best_id, best_sp = max(candidates, key=lambda item: item[1].level)
        action_dict: dict[str, Any] = {
            "type": "cast_spell",
            "spell_id": best_id,
            "target_id": target.id,
        }
        if not can_cast_spell_at(state, actor, best_sp, target.id, action_dict):
            return None
        return CastSpellAction(spell_id=best_id, target_id=target.id)


def _choose_attack(actor: CreatureState, adjacent: bool = True) -> dict[str, Any] | None:
    """Return the best available attack for this creature.

    When adjacent=False (target is out of melee reach), ranged weapons are
    preferred over melee weapons so the actor can still contribute damage
    while closing the gap next turn.
    """
    # Monster: pick the first action that deals damage, respecting range if possible
    if actor.creature_type == "monster" and actor.raw.actions:
        valid = [a for a in actor.raw.actions
                 if a.get("attack_bonus") is not None or a.get("damage_dice")]
        if not valid:
            return actor.raw.actions[0] if actor.raw.actions else None
        if not adjacent:
            ranged = [a for a in valid if a.get("range", "5ft") != "5ft"]
            if ranged:
                return ranged[0]
        else:
            melee = [a for a in valid if a.get("range", "5ft") == "5ft"]
            if melee:
                return melee[0]
        return valid[0]

    # PC: prefer ranged when not adjacent, melee when adjacent
    if actor.creature_type == "pc" and actor.raw.equipment:
        weapons = [
            item for item in actor.raw.equipment
            if item.get("type") == "weapon" and item.get("equipped")
        ]
        if weapons:
            if not adjacent:
                ranged = [w for w in weapons if w.get("ranged")]
                if ranged:
                    return {"source": "weapon", "weapon": ranged[0]}
            else:
                melee = [w for w in weapons if not w.get("ranged")]
                if melee:
                    return {"source": "weapon", "weapon": melee[0]}
            return {"source": "weapon", "weapon": weapons[0]}

    # Unarmed strike fallback
    return {"source": "unarmed"}


def _choose_bonus_action(actor: CreatureState, *, skip_disengage: bool = False) -> dict[str, Any] | None:
    """Return a usable bonus action, if any."""
    bonus_actions = actor.raw.bonus_actions or []
    for ba in bonus_actions:
        if skip_disengage:
            name = ba.get("name", "").lower()
            if "nimble escape" in name:
                continue
            if "cunning action" in name:
                continue
        if _action_available(ba, actor):
            return ba
    return None


def _action_available(action: dict[str, Any], actor: CreatureState) -> bool:
    from engine.features.registry import max_uses

    mu = max_uses(action, actor)
    if mu is None:
        return True
    fname = action.get("name")
    if fname and actor.class_feature_uses is not None and fname in actor.class_feature_uses:
        return actor.class_feature_uses[fname] < mu
    current_uses = action.get("current_uses", 0)
    return current_uses < mu


def _try_resource_self_heal(actor: CreatureState, state: CombatState) -> Any | None:
    """Second Wind or Lay on Hands when below 50% HP."""
    if actor.current_hp >= actor.max_hp // 2:
        return None
    for f in actor.raw.class_features or []:
        if f.get("name") == "Second Wind" and _action_available(f, actor):
            from engine.actions.bonus import SecondWindAction
            return SecondWindAction()
    pool = actor.hp_pools.get("Lay on Hands", 0)
    if pool > 0:
        need = actor.max_hp - actor.current_hp
        amount = min(10, pool, need)
        if amount > 0:
            from engine.actions.bonus import LayOnHandsAction
            return LayOnHandsAction(target_id=actor.id, amount=amount)
    return None


def _try_rage(actor: CreatureState) -> Any | None:
    for f in actor.raw.class_features or []:
        if f.get("name") == "Rage" and _action_available(f, actor):
            if not any(t.get("name") == "Rage" for t in actor.active_transformations):
                from engine.actions.feature import RageAction
                return RageAction(feature=f)
    return None
