"""Class feature dispatch and heuristics for combat AI."""
from __future__ import annotations

from typing import TYPE_CHECKING, Any, Literal

from engine.features.registry import max_uses

if TYPE_CHECKING:
    from engine.combat import CombatState, CreatureState

Mode = Literal["simple", "tactical"]
Phase = Literal["self_heal", "pre_engage", "bonus", "action"]


def _uses_remaining(feature: dict, actor: CreatureState) -> int | None:
    """Uses left for this feature; None if unlimited."""
    cap = max_uses(feature, actor)
    if cap is None:
        return None
    used = (actor.class_feature_uses or {}).get(feature.get("name", ""), 0)
    return max(0, cap - used)


def _feature_available(feature: dict, actor: CreatureState) -> bool:
    remaining = _uses_remaining(feature, actor)
    if remaining is not None and remaining <= 0:
        return False
    return True


def _has_transformation(actor: CreatureState, name: str) -> bool:
    return any(t.get("name") == name for t in actor.active_transformations)


def _target_has_hunters_mark(actor: CreatureState, target: CreatureState) -> bool:
    return any(
        e.get("type") == "hunters_mark" and e.get("source_actor_id") == actor.id
        for e in target.active_effects
    )


def feature_to_action(
    feature: dict,
    actor: CreatureState,
    state: CombatState,
    *,
    target_id: int | None = None,
    amount: int = 5,
) -> Any | None:
    """Build an Action for a class feature dict, or None if unavailable."""
    if not _feature_available(feature, actor):
        return None

    name = (feature.get("name") or "").lower()
    grants = feature.get("grants")

    if name == "second wind":
        from engine.actions.bonus import SecondWindAction
        return SecondWindAction()

    if name == "lay on hands" or grants == "lay_on_hands":
        from engine.actions.bonus import LayOnHandsAction
        tid = target_id if target_id is not None else actor.id
        return LayOnHandsAction(target_id=tid, amount=amount)

    if grants == "rage" or name == "rage":
        if _has_transformation(actor, "Rage"):
            return None
        from engine.actions.feature import RageAction
        return RageAction(feature=feature)

    if grants == "hunters_mark" or name == "hunter's mark":
        from engine.actions.bonus import HuntersMarkAction
        if target_id is None:
            return None
        return HuntersMarkAction(target_id=target_id)

    if name == "patient defense":
        from engine.actions.bonus import PatientDefenseAction
        return PatientDefenseAction()

    if name == "flurry of blows":
        from engine.actions.bonus import FlurryOfBlowsAction
        if target_id is None:
            return None
        return FlurryOfBlowsAction(target_id=target_id)

    if name == "step of the wind":
        from engine.actions.bonus import StepOfTheWindAction
        return StepOfTheWindAction()

    if grants == "bardic_inspiration" or name == "bardic inspiration":
        from engine.actions.feature import BardicInspirationAction
        if target_id is None:
            return None
        pool = actor.inspiration_pool
        if not pool or pool.get("remaining", 0) <= 0:
            return None
        return BardicInspirationAction(feature=feature, target_id=target_id)

    if grants == "innate_sorcery" or name == "innate sorcery":
        if _has_transformation(actor, "Innate Sorcery"):
            return None
        from engine.actions.feature import InnateSorceryAction
        return InnateSorceryAction(feature=feature)

    if grants == "sacred_weapon" or "sacred weapon" in name:
        if _has_transformation(actor, "Sacred Weapon"):
            return None
        from engine.actions.feature import SacredWeaponAction
        return SacredWeaponAction(feature=feature)

    if "action surge" in name:
        from engine.actions.feature import ActionSurgeAction
        return ActionSurgeAction(feature=feature)

    if grants:
        from engine.actions.feature import UseFeatureAction
        payload: dict[str, Any] = {
            "type": "use_feature",
            "feature": feature,
            "grants": grants,
        }
        if target_id is not None:
            payload["target_id"] = target_id
        if grants == "lay_on_hands":
            payload["amount"] = amount
        return UseFeatureAction.from_dict(payload)

    return None


def _wounded_allies_in_range(
    actor: CreatureState,
    state: CombatState,
    *,
    range_cells: int = 6,
) -> list[CreatureState]:
    out: list[CreatureState] = []
    for ally in state.living_allies_of(actor):
        if ally.current_hp < ally.max_hp // 2:
            if state.grid.distance(actor.position, ally.position) <= range_cells:
                out.append(ally)
    if actor.current_hp < actor.max_hp // 2:
        out.append(actor)
    return out


def suggest_class_features(
    actor: CreatureState,
    state: CombatState,
    *,
    mode: Mode,
    phase: Phase,
    target: CreatureState | None = None,
    survivability: float = 1.0,
) -> list[Any]:
    """Return class-feature actions for the given decision phase."""
    features = actor.raw.class_features or []
    actions: list[Any] = []

    if phase == "self_heal":
        if actor.current_hp >= actor.max_hp // 2:
            return []
        for f in features:
            if f.get("name") == "Second Wind":
                act = feature_to_action(f, actor, state)
                if act:
                    return [act]
        pool = actor.hp_pools.get("Lay on Hands", 0)
        if pool > 0:
            need = actor.max_hp - actor.current_hp
            amount = min(10, pool, need)
            if amount > 0:
                for f in features:
                    if f.get("name") == "Lay on Hands":
                        act = feature_to_action(
                            f, actor, state, target_id=actor.id, amount=amount,
                        )
                        if act:
                            return [act]
        return []

    if phase == "pre_engage":
        for f in features:
            grants = f.get("grants")
            name = (f.get("name") or "").lower()

            if grants == "rage" or name == "rage":
                if _has_transformation(actor, "Rage"):
                    continue
                if mode == "tactical":
                    enemies = state.attackable_enemies_of(actor)
                    if any(state.grid.adjacent(actor.position, e.position) for e in enemies):
                        continue
                act = feature_to_action(f, actor, state)
                if act:
                    actions.append(act)
                continue

            if grants == "hunters_mark" or name == "hunter's mark":
                if target is None or _target_has_hunters_mark(actor, target):
                    continue
                act = feature_to_action(f, actor, state, target_id=target.id)
                if act:
                    actions.append(act)
                continue

            if grants == "sacred_weapon" or "sacred weapon" in name:
                if _has_transformation(actor, "Sacred Weapon"):
                    continue
                act = feature_to_action(f, actor, state)
                if act and f.get("action_type") == "action" and not actor.action_used:
                    actions.append(act)
                continue

            if grants == "innate_sorcery" or name == "innate sorcery":
                if _has_transformation(actor, "Innate Sorcery"):
                    continue
                act = feature_to_action(f, actor, state)
                if act:
                    actions.append(act)
                continue

            if grants == "bardic_inspiration" or name == "bardic inspiration":
                ally = _pick_inspiration_target(actor, state, mode)
                if ally is None:
                    continue
                act = feature_to_action(f, actor, state, target_id=ally.id)
                if act:
                    actions.append(act)

        return actions

    if phase == "bonus":
        for f in features:
            name = (f.get("name") or "").lower()
            if name == "patient defense":
                if mode == "tactical" and survivability >= 0.5:
                    continue
                if actor.current_hp >= actor.max_hp // 2:
                    continue
                if actor.point_pools.get("Ki", 0) < 1:
                    continue
                act = feature_to_action(f, actor, state)
                if act:
                    actions.append(act)
                continue

            if name == "flurry of blows":
                if mode == "simple" or target is None:
                    continue
                if not state.grid.adjacent(actor.position, target.position):
                    continue
                if actor.point_pools.get("Ki", 0) < 1:
                    continue
                act = feature_to_action(f, actor, state, target_id=target.id)
                if act:
                    actions.append(act)

        return actions

    if phase == "action":
        for f in features:
            name = (f.get("name") or "").lower()
            grants = f.get("grants")

            if "action surge" in name:
                if target is None:
                    continue
                if not state.grid.adjacent(actor.position, target.position):
                    continue
                from engine.combat_helpers import _extra_attack_count
                if _extra_attack_count(actor) <= 0:
                    continue
                act = feature_to_action(f, actor, state)
                if act:
                    actions.append(act)
                continue

            if grants == "preserve_life" or "preserve life" in name:
                if not _wounded_allies_in_range(actor, state):
                    continue
                act = feature_to_action(f, actor, state)
                if act:
                    actions.append(act)
                continue

            if grants == "turn_undead" or "turn undead" in name:
                if not _undead_enemies_near(actor, state):
                    continue
                act = feature_to_action(f, actor, state)
                if act:
                    actions.append(act)

        return actions

    return []


def _pick_inspiration_target(
    actor: CreatureState,
    state: CombatState,
    mode: Mode,
) -> CreatureState | None:
    allies = state.living_allies_of(actor)
    if not allies:
        return None
    if mode == "tactical":
        for ally in allies:
            for enemy in state.attackable_enemies_of(actor):
                if state.grid.adjacent(ally.position, enemy.position):
                    return ally
        return None
    return allies[0]


def _undead_enemies_near(actor: CreatureState, state: CombatState) -> bool:
    for enemy in state.attackable_enemies_of(actor):
        subtype = getattr(enemy.raw, "creature_subtype", "") or ""
        if "undead" in subtype.lower():
            if state.grid.distance(actor.position, enemy.position) <= 6:
                return True
    return False


def ally_adjacent_to_target(
    actor: CreatureState,
    state: CombatState,
    target: CreatureState,
) -> bool:
    """True when a living ally is within melee range of the target (Sneak Attack setup)."""
    return any(
        state.grid.adjacent(ally.position, target.position)
        for ally in state.living_allies_of(actor)
    )


def integrate_action_surge(
    actions: list,
    actor: CreatureState,
    state: CombatState,
    target: CreatureState,
    *,
    mode: Mode,
) -> list:
    """Insert Action Surge after the first Attack-action batch and queue a second batch.

    Action Surge grants a second Action on the turn, so a level 5+ Fighter with
    Extra Attack should resolve: attack×N → Action Surge → attack×N.
    """
    from engine.actions.attack import AttackAction
    from engine.actions.feature import ActionSurgeAction
    from engine.combat_helpers import _extra_attack_count

    if any(isinstance(a, ActionSurgeAction) for a in actions):
        return actions

    surges = suggest_class_features(actor, state, mode=mode, phase="action", target=target)
    if not surges:
        return actions

    per_action = _extra_attack_count(actor) + 1
    attack_indices = [i for i, a in enumerate(actions) if isinstance(a, AttackAction)]
    if len(attack_indices) < per_action:
        return actions

    template = actions[attack_indices[0]]
    second_batch = [
        AttackAction(
            target_id=template.target_id,
            attack_info=template.attack_info,
            reckless=getattr(template, "reckless", False),
        )
        for _ in range(per_action)
    ]

    insert_at = attack_indices[per_action - 1] + 1
    return actions[:insert_at] + [surges[0]] + actions[insert_at:] + second_batch
