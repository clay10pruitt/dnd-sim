"""
engine.actions — polymorphic Action class hierarchy.

Each concrete class carries its own data and implements execute(ctx).
Import from here to avoid knowing internal module layout.
"""
from engine.actions.attack import AttackAction
from engine.actions.base import Action, ActionContext  # noqa: F401 (re-export)
from engine.actions.bonus import (
    BonusAction,
    CunningAction,
    DisengageBAAction,
    GenericBonusAction,
    MartialArtsAction,
    OffHandAttackAction,
)
from engine.actions.feature import (
    ActionSurgeAction,
    GenericFeatureAction,
    PreserveLifeAction,
    TurnUndeadAction,
    UseFeatureAction,
)
from engine.actions.monster_save import MonsterSaveAction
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


def action_from_dict(d: dict) -> "Action":
    """Convert a legacy action dict (as returned by the old AI layer) to an Action object.

    Used by AI files to bulk-convert their internal list[dict] at return time,
    allowing the AI internals to keep dict-building logic during migration.
    """
    atype = d.get("type", "")
    if atype == "move":
        return MoveAction.from_dict(d)
    if atype == "attack":
        return AttackAction.from_dict(d)
    if atype == "monster_save":
        return MonsterSaveAction.from_dict(d)
    if atype == "cast_spell":
        return CastSpellAction.from_dict(d)
    if atype == "bonus_action":
        return BonusAction.from_dict(d)
    if atype == "use_feature":
        return UseFeatureAction.from_dict(d)
    if atype == "reckless_attack":
        from engine.actions.standard import RecklessAttackAction
        return RecklessAttackAction()
    if atype == "disengage":
        return DisengageAction()
    if atype == "dodge":
        return DodgeAction()
    if atype == "dash":
        return DashAction()
    if atype == "grapple":
        return GrappleAction.from_dict(d)
    if atype == "shove":
        return ShoveAction.from_dict(d)
    if atype == "hide":
        return HideAction()
    if atype == "search":
        return SearchAction()
    if atype == "skip":
        return SkipAction()
    # Unknown type — treat as skip to avoid crashing
    return SkipAction()


__all__ = [
    "Action",
    "action_from_dict",
    "ActionContext",
    "ActionSurgeAction",
    "AttackAction",
    "BonusAction",
    "CastSpellAction",
    "CunningAction",
    "DashAction",
    "DisengageAction",
    "DisengageBAAction",
    "DodgeAction",
    "GenericBonusAction",
    "GenericFeatureAction",
    "GrappleAction",
    "HideAction",
    "MartialArtsAction",
    "MoveAction",
    "MonsterSaveAction",
    "OffHandAttackAction",
    "PreserveLifeAction",
    "SearchAction",
    "ShoveAction",
    "SkipAction",
    "TurnUndeadAction",
    "UseFeatureAction",
]
