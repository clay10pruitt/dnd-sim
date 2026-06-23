"""
Class feature actions.

UseFeatureAction is the abstract base class for all resource-based features.
It handles use-count tracking and pool exhaustion, then delegates to _apply()
for the feature-specific effect.  Concrete subclasses add their own data and
implement _apply().
"""
from __future__ import annotations

from abc import abstractmethod
from dataclasses import dataclass, field

from engine.actions.base import Action, ActionContext


class UseFeatureAction(Action):
    """
    Abstract base for resource-gated class features.

    execute() increments the use count for this feature and, if a
    uses_per_rest limit is set and the pool is already exhausted, returns
    without calling _apply() (pool guard lives here, not only in the AI).
    Subclasses implement _apply() for the actual feature effect.
    """

    feature_name: str = ""
    uses_per_rest: int | None = None

    def execute(self, ctx: ActionContext) -> None:
        uses = ctx.actor.class_feature_uses if ctx.actor.class_feature_uses is not None else {}

        if self.uses_per_rest is not None:
            if uses.get(self.feature_name, 0) >= self.uses_per_rest:
                return  # pool exhausted

        uses[self.feature_name] = uses.get(self.feature_name, 0) + 1
        ctx.actor.class_feature_uses = uses

        self._apply(ctx)

    @abstractmethod
    def _apply(self, ctx: ActionContext) -> None: ...

    @classmethod
    def from_dict(cls, d: dict) -> "UseFeatureAction":
        """Factory — dispatch on grants value."""
        feature = d.get("feature", {})
        grants = d.get("grants")
        if grants == "extra_action":
            return ActionSurgeAction(feature=feature)
        if grants == "turn_undead":
            return TurnUndeadAction(feature=feature)
        if grants == "preserve_life":
            return PreserveLifeAction(feature=feature)
        return GenericFeatureAction(feature=feature, grants=grants)


# ---------------------------------------------------------------------------
# Action Surge (Fighter)
# ---------------------------------------------------------------------------

@dataclass
class ActionSurgeAction(UseFeatureAction):
    """Fighter Action Surge: resets the action budget for one extra Attack action."""

    feature: dict = field(default_factory=dict)

    @property
    def feature_name(self) -> str:  # type: ignore[override]
        return self.feature.get("name", "Action Surge")

    uses_per_rest: int | None = 1

    def _apply(self, ctx: ActionContext) -> None:
        actor = ctx.actor
        actor.action_used = False
        actor.attacks_this_action = 0
        desc = f"{actor.name} uses {self.feature_name}."
        ctx.log("use_feature", desc, {"feature": self.feature_name, "grants": "extra_action"})


# ---------------------------------------------------------------------------
# Turn Undead (Cleric Channel Divinity)
# ---------------------------------------------------------------------------

@dataclass
class TurnUndeadAction(UseFeatureAction):
    """Cleric Channel Divinity — Turn Undead."""

    feature: dict = field(default_factory=dict)

    @property
    def feature_name(self) -> str:  # type: ignore[override]
        return self.feature.get("name", "Turn Undead")

    uses_per_rest: int | None = 2

    def _apply(self, ctx: ActionContext) -> None:
        actor = ctx.actor
        runner = ctx.runner
        state = ctx.state
        run = ctx.run
        round_num = ctx.round_num
        turn_pos = ctx.turn_pos

        desc = f"{actor.name} uses {self.feature_name}."
        ctx.log("use_feature", desc, {"feature": self.feature_name, "grants": "turn_undead"})

        dc = 8 + actor.raw.proficiency_bonus + actor.wis_mod
        for enemy in state.living_enemies_of(actor):
            subtype = getattr(enemy.raw, "creature_subtype", "") or ""
            if "undead" not in subtype.lower():
                continue
            save = runner._roll_save(enemy, "wisdom")
            if save < dc:
                if "turned" not in enemy.conditions:
                    enemy.conditions.append("turned")
                runner._log_event(
                    run, round_num, turn_pos, actor.id, actor.name,
                    "saving_throw",
                    f"{enemy.name} fails WIS save ({save} vs DC {dc}) — Turned!",
                    {
                        "save_roll": save, "dc": dc, "saved": False,
                        "save_ability": "wisdom", "spell_name": "Turn Undead",
                        "caster_id": actor.id, "damage": 0,
                    },
                )
            else:
                runner._log_event(
                    run, round_num, turn_pos, actor.id, actor.name,
                    "saving_throw",
                    f"{enemy.name} resists Turn Undead (WIS {save} vs DC {dc}).",
                    {
                        "save_roll": save, "dc": dc, "saved": True,
                        "save_ability": "wisdom", "spell_name": "Turn Undead",
                        "caster_id": actor.id, "damage": 0,
                    },
                )


# ---------------------------------------------------------------------------
# Preserve Life (Cleric Channel Divinity)
# ---------------------------------------------------------------------------

@dataclass
class PreserveLifeAction(UseFeatureAction):
    """Cleric Channel Divinity — Preserve Life."""

    feature: dict = field(default_factory=dict)

    @property
    def feature_name(self) -> str:  # type: ignore[override]
        return self.feature.get("name", "Preserve Life")

    uses_per_rest: int | None = 2

    def _apply(self, ctx: ActionContext) -> None:
        actor = ctx.actor
        state = ctx.state
        run = ctx.run
        round_num = ctx.round_num
        turn_pos = ctx.turn_pos
        runner = ctx.runner

        ctx.log(
            "use_feature",
            f"{actor.name} uses {self.feature_name}.",
            {"feature": self.feature_name, "grants": "preserve_life"},
        )

        level = getattr(actor.raw, "level", 1) or 1
        pool = 5 * level
        range_cells = 6  # 30 ft

        candidates = [
            c
            for c in state.living_allies_of(actor)
            if (
                c.current_hp < c.max_hp // 2
                and state.grid.distance(actor.position, c.position) <= range_cells
            )
        ]
        if actor.current_hp < actor.max_hp // 2:
            candidates.append(actor)

        if not candidates:
            runner._log_event(
                run, round_num, turn_pos, actor.id, actor.name,
                "use_feature",
                f"{actor.name} uses Preserve Life but no allies need healing.",
                {},
            )
            return

        healed: list[str] = []
        for c in candidates:
            if pool <= 0:
                break
            cap = (c.max_hp // 2) - c.current_hp
            if cap <= 0:
                continue
            amount = min(pool, cap)
            c.current_hp += amount
            pool -= amount
            healed.append(f"{c.name} +{amount}HP")

        desc = (
            f"{actor.name} uses Preserve Life: {'; '.join(healed)}."
            if healed
            else f"{actor.name} uses Preserve Life."
        )
        runner._log_event(
            run, round_num, turn_pos, actor.id, actor.name,
            "use_feature", desc,
            {"feature": "Preserve Life", "healed": healed},
        )


# ---------------------------------------------------------------------------
# Generic feature (fallback for any unrecognised grants value)
# ---------------------------------------------------------------------------

@dataclass
class GenericFeatureAction(UseFeatureAction):
    """Catch-all for features not explicitly modelled."""

    feature: dict = field(default_factory=dict)
    grants: str | None = None

    @property
    def feature_name(self) -> str:  # type: ignore[override]
        return self.feature.get("name", "class feature")

    def _apply(self, ctx: ActionContext) -> None:
        desc = f"{ctx.actor.name} uses {self.feature_name}."
        ctx.log(
            "use_feature", desc,
            {"feature": self.feature_name, "grants": self.grants},
        )
