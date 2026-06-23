"""Dispatch feature scaling by grants string or feature name."""
from __future__ import annotations

from typing import TYPE_CHECKING

from engine.features.passives import (
    BarbarianExtraAttack,
    FighterExtraAttack,
    KiPool,
    SneakAttack,
)
from engine.features.scaling import pc_level

if TYPE_CHECKING:
    from engine.combat import CreatureState

_ACTION_BY_GRANTS: dict[str, str] = {
    "extra_action": "ActionSurgeAction",
    "turn_undead": "TurnUndeadAction",
    "preserve_life": "PreserveLifeAction",
    "rage": "RageAction",
    "bardic_inspiration": "BardicInspirationAction",
    "magical_cunning": "MagicalCunningAction",
    "sacred_weapon": "SacredWeaponAction",
    "stroke_of_luck": "StrokeOfLuckAction",
    "indomitable": "IndomitableAction",
    "wholeness_of_body": "WholenessOfBodyAction",
    "empty_body": "EmptyBodyAction",
}

_ACTION_BY_NAME: dict[str, str] = {
    "Second Wind": "SecondWindAction",
    "Action Surge": "ActionSurgeAction",
    "Turn Undead": "TurnUndeadAction",
    "Preserve Life": "PreserveLifeAction",
    "Rage": "RageAction",
    "Bardic Inspiration": "BardicInspirationAction",
    "Magical Cunning": "MagicalCunningAction",
    "Channel Divinity: Sacred Weapon": "SacredWeaponAction",
    "Channel Divinity: Turn Undead": "TurnUndeadAction",
    "Channel Divinity: Preserve Life": "PreserveLifeAction",
    "Stroke of Luck": "StrokeOfLuckAction",
    "Indomitable": "IndomitableAction",
    "Wholeness of Body": "WholenessOfBodyAction",
    "Empty Body": "EmptyBodyAction",
}


def _action_class(class_name: str):
    if class_name in ("SecondWindAction", "LayOnHandsAction"):
        from engine.actions import bonus as bonus_mod

        return getattr(bonus_mod, class_name)
    from engine.actions import feature as feature_mod

    return getattr(feature_mod, class_name)


def _resolve_action_class(feature: dict):
    grants = feature.get("grants")
    name = feature.get("name", "")
    class_name = _ACTION_BY_GRANTS.get(grants) or _ACTION_BY_NAME.get(name)
    if class_name:
        return _action_class(class_name)
    if "channel divinity" in name.lower():
        from engine.features.passives import ChannelDivinity

        return ChannelDivinity
    return None


def max_uses(feature: dict, actor: CreatureState) -> int | None:
    """Return max uses per rest for a class feature dict, or None if unlimited."""
    cls = _resolve_action_class(feature)
    if cls is None:
        raw = feature.get("uses_per_rest")
        return int(raw) if raw is not None else None
    if hasattr(cls, "max_uses_for"):
        return cls.max_uses_for(actor)
    if hasattr(cls, "max_uses"):
        level = pc_level(actor)
        result = cls.max_uses(level)
        if cls.__name__ == "ChannelDivinity":
            return result if result > 0 else None
        return result
    return None


def build_feature_limits(actor: CreatureState) -> dict[str, int]:
    limits: dict[str, int] = {}
    for f in actor.raw.class_features or []:
        name = f.get("name")
        if not name:
            continue
        mu = max_uses(f, actor)
        if mu is not None and mu > 0:
            limits[name] = mu
    return limits


def init_pools(actor: CreatureState) -> None:
    """Initialize combat resource pools from feature classes."""
    from engine.actions.bonus import LayOnHandsAction
    from engine.actions.feature import BardicInspirationAction

    actor.hp_pools = {}
    actor.point_pools = {}
    actor.inspiration_pool = None
    actor.active_transformations = []
    actor.roll_modifiers = []

    features = actor.raw.class_features or []
    names = {f.get("name") for f in features}
    grants = {f.get("grants") for f in features}

    if "Lay on Hands" in names or "lay_on_hands" in grants:
        LayOnHandsAction.init_pools(actor)
    if any(f.get("name") == "Ki" for f in features):
        KiPool.init_pools(actor)
    if "bardic_inspiration" in grants or "Bardic Inspiration" in names:
        BardicInspirationAction.init_pools(actor)

    actor.feature_limits = build_feature_limits(actor)


def extra_attacks_for(actor: CreatureState) -> int:
    """Extra attacks per Attack action from passive Extra Attack feature."""
    level = pc_level(actor)
    pc = (getattr(actor.raw, "pc_class", "") or "").lower()
    for f in actor.raw.class_features or []:
        if (
            f.get("action_type") == "passive"
            and "extra attack" in f.get("name", "").lower()
        ):
            if pc == "fighter":
                return FighterExtraAttack.extra_attacks(level)
            if pc == "barbarian":
                return BarbarianExtraAttack.extra_attacks(level)
            return int(f.get("extra_attacks", 1))
    return 0


def sneak_attack_dice_count(actor: CreatureState) -> int:
    for f in actor.raw.class_features or []:
        if (
            f.get("action_type") == "passive"
            and "sneak attack" in f.get("name", "").lower()
        ):
            return SneakAttack.dice_count(pc_level(actor))
    return 0
