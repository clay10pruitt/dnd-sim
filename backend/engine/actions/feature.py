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
from engine.features.scaling import pc_level


class UseFeatureAction(Action):
    """
    Abstract base for resource-gated class features.

    execute() increments the use count for this feature and, if a
    uses_per_rest limit is set and the pool is already exhausted, returns
    without calling _apply() (pool guard lives here, not only in the AI).
    Subclasses implement _apply() for the actual feature effect.
    """

    feature_name: str = ""

    @classmethod
    def max_uses(cls, level: int) -> int | None:
        """Max uses per rest at the given PC level; None = unlimited."""
        return None

    @classmethod
    def max_uses_for(cls, actor) -> int | None:
        return cls.max_uses(pc_level(actor))

    def execute(self, ctx: ActionContext) -> None:
        uses = ctx.actor.class_feature_uses if ctx.actor.class_feature_uses is not None else {}

        max_u = type(self).max_uses_for(ctx.actor)
        if max_u is not None:
            if max_u <= 0 or uses.get(self.feature_name, 0) >= max_u:
                return

        uses[self.feature_name] = uses.get(self.feature_name, 0) + 1
        ctx.actor.class_feature_uses = uses

        self._apply(ctx)

    @abstractmethod
    def _apply(self, ctx: ActionContext) -> None: ...

    @classmethod
    def from_dict(cls, d: dict) -> UseFeatureAction:
        """Factory — dispatch on grants value."""
        feature = d.get("feature", {})
        grants = d.get("grants")
        if grants == "extra_action":
            return ActionSurgeAction(feature=feature)
        if grants == "turn_undead":
            return TurnUndeadAction(feature=feature)
        if grants == "preserve_life":
            return PreserveLifeAction(feature=feature)
        if grants == "rage":
            return RageAction(feature=feature)
        if grants == "bardic_inspiration":
            return BardicInspirationAction(feature=feature, target_id=d.get("target_id"))
        if grants == "lay_on_hands":
            return LayOnHandsFeatureAction(feature=feature, target_id=d.get("target_id"), amount=d.get("amount", 5))
        if grants == "magical_cunning":
            return MagicalCunningAction(feature=feature)
        if grants == "sacred_weapon":
            return SacredWeaponAction(feature=feature)
        if grants == "innate_sorcery":
            return InnateSorceryAction(feature=feature)
        if grants == "stroke_of_luck":
            return StrokeOfLuckAction(feature=feature)
        if grants == "indomitable":
            return IndomitableAction(feature=feature)
        if grants == "stunning_strike":
            return StunningStrikeAction(feature=feature, target_id=d.get("target_id"))
        if grants == "wholeness_of_body":
            return WholenessOfBodyAction(feature=feature)
        if grants == "empty_body":
            return EmptyBodyAction(feature=feature)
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

    @classmethod
    def max_uses(cls, level: int) -> int | None:
        return 1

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

    @classmethod
    def max_uses(cls, level: int) -> int | None:
        from engine.features.passives import ChannelDivinity

        u = ChannelDivinity.max_uses(level)
        return u if u > 0 else None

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
        for enemy in state.enemies_of(actor):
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

    @classmethod
    def max_uses(cls, level: int) -> int | None:
        from engine.features.passives import ChannelDivinity

        u = ChannelDivinity.max_uses(level)
        return u if u > 0 else None

    @staticmethod
    def healing_pool(level: int) -> int:
        return 5 * level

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

        level = pc_level(actor)
        pool = self.healing_pool(level)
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


# ---------------------------------------------------------------------------
# Rage (Barbarian)
# ---------------------------------------------------------------------------

@dataclass
class RageAction(UseFeatureAction):
    feature: dict = field(default_factory=dict)

    @property
    def feature_name(self) -> str:
        return self.feature.get("name", "Rage")

    @classmethod
    def max_uses(cls, level: int) -> int | None:
        if level >= 20:
            return 6
        if level >= 17:
            return 5
        if level >= 12:
            return 4
        if level >= 6:
            return 3
        return 2

    @staticmethod
    def damage_bonus(level: int) -> int:
        if level >= 16:
            return 4
        if level >= 9:
            return 3
        return 2

    def _apply(self, ctx: ActionContext) -> None:
        from engine.transformations import start_transformation

        actor = ctx.actor
        level = pc_level(actor)
        bonus = self.damage_bonus(level)
        start_transformation(actor, {
            "name": "Rage",
            "condition": "raging",
            "rounds_remaining": 10,
            "benefits": {
                "damage_resistances": ["bludgeoning", "piercing", "slashing"],
                "melee_str_advantage": True,
                "bonus_damage_flat": bonus,
            },
        })
        ctx.log(
            "use_feature",
            f"{actor.name} enters Rage (+{bonus} melee damage, resistance to B/P/S).",
            {
                "feature": "Rage",
                "actor_conditions_added": ["raging"],
                "resource_delta": {"class_feature_uses": {"Rage": 1}},
            },
        )


# ---------------------------------------------------------------------------
# Bardic Inspiration (Bard)
# ---------------------------------------------------------------------------

@dataclass
class BardicInspirationAction(UseFeatureAction):
    feature: dict = field(default_factory=dict)
    target_id: int | None = None

    @property
    def feature_name(self) -> str:
        return self.feature.get("name", "Bardic Inspiration")

    @staticmethod
    def inspiration_die(level: int) -> str:
        if level >= 15:
            return "d12"
        if level >= 10:
            return "d10"
        if level >= 5:
            return "d8"
        return "d6"

    @classmethod
    def max_uses_for(cls, actor) -> int | None:
        return max(1, actor.cha_mod)

    @classmethod
    def init_pools(cls, actor) -> None:
        level = pc_level(actor)
        actor.inspiration_pool = {
            "remaining": cls.max_uses_for(actor) or 1,
            "die": cls.inspiration_die(level),
        }

    def _apply(self, ctx: ActionContext) -> None:
        actor = ctx.actor
        state = ctx.state
        pool = actor.inspiration_pool
        if not pool or pool.get("remaining", 0) <= 0:
            return

        ally = state.get_by_id(self.target_id) if self.target_id else None
        if ally is None or ally.is_dead:
            return

        pool["remaining"] = pool["remaining"] - 1
        die = pool.get("die", "d6")
        sides = int(die[1:]) if die.startswith("d") else 6
        ally.active_effects.append({
            "type": "bardic_inspiration",
            "source_actor_id": actor.id,
            "die_sides": sides,
            "label": "Bardic Inspiration",
            "duration_rounds": 10,
        })

        ctx.log(
            "use_feature",
            f"{actor.name} grants Bardic Inspiration ({die}) to {ally.name}.",
            {
                "feature": "Bardic Inspiration",
                "subject_id": ally.id,
                "resource_delta": {"inspiration_pool": {"remaining": -1}},
            },
        )


# ---------------------------------------------------------------------------
# Lay on Hands (feature dispatch — BA handled in bonus.py)
# ---------------------------------------------------------------------------

@dataclass
class LayOnHandsFeatureAction(UseFeatureAction):
    feature: dict = field(default_factory=dict)
    target_id: int = 0
    amount: int = 5

    @property
    def feature_name(self) -> str:
        return "Lay on Hands"

    def execute(self, ctx: ActionContext) -> None:
        from engine.actions.bonus import LayOnHandsAction
        LayOnHandsAction(target_id=self.target_id, amount=self.amount).execute(ctx)


# ---------------------------------------------------------------------------
# Magical Cunning (Warlock)
# ---------------------------------------------------------------------------

@dataclass
class MagicalCunningAction(UseFeatureAction):
    feature: dict = field(default_factory=dict)

    @property
    def feature_name(self) -> str:
        return self.feature.get("name", "Magical Cunning")

    @classmethod
    def max_uses(cls, level: int) -> int | None:
        return 1

    def _apply(self, ctx: ActionContext) -> None:
        actor = ctx.actor
        slots = actor.spell_slots or {}
        recovered = 0
        for level_key, slot in slots.items():
            if int(level_key) > 0:
                max_s = slot.get("max", 0)
                current = slot.get("current", 0)
                regain = max(0, (max_s + 1) // 2 - (max_s - current))
                if regain > 0:
                    slot["current"] = min(max_s, current + regain)
                    recovered += regain

        ctx.log(
            "use_feature",
            f"{actor.name} uses Magical Cunning: recovers {recovered} Pact Magic slot(s).",
            {"feature": "Magical Cunning", "slots_recovered": recovered},
        )


# ---------------------------------------------------------------------------
# Sacred Weapon (Paladin CD)
# ---------------------------------------------------------------------------

@dataclass
class SacredWeaponAction(UseFeatureAction):
    feature: dict = field(default_factory=dict)

    @property
    def feature_name(self) -> str:
        return self.feature.get("name", "Channel Divinity: Sacred Weapon")

    @classmethod
    def max_uses(cls, level: int) -> int | None:
        from engine.features.passives import ChannelDivinity

        u = ChannelDivinity.max_uses(level)
        return u if u > 0 else None

    def _apply(self, ctx: ActionContext) -> None:
        from engine.transformations import start_transformation

        actor = ctx.actor
        cha = actor.cha_mod
        start_transformation(actor, {
            "name": "Sacred Weapon",
            "condition": "sacred_weapon",
            "rounds_remaining": 10,
            "benefits": {
                "attack_bonus_flat": cha,
                "damage_bonus_flat": cha,
            },
        })
        ctx.log(
            "use_feature",
            f"{actor.name} channels Sacred Weapon (+{cha} attack and damage).",
            {"feature": "Sacred Weapon", "actor_conditions_added": ["sacred_weapon"]},
        )


# ---------------------------------------------------------------------------
# Innate Sorcery (Sorcerer)
# ---------------------------------------------------------------------------

@dataclass
class InnateSorceryAction(UseFeatureAction):
    feature: dict = field(default_factory=dict)

    @property
    def feature_name(self) -> str:
        return self.feature.get("name", "Innate Sorcery")

    def _apply(self, ctx: ActionContext) -> None:
        from engine.transformations import start_transformation

        actor = ctx.actor
        start_transformation(actor, {
            "name": "Innate Sorcery",
            "condition": "innate_sorcery",
            "rounds_remaining": 4,
            "benefits": {"spell_dc_bonus": 1},
        })
        ctx.log(
            "use_feature",
            f"{actor.name} activates Innate Sorcery.",
            {"feature": "Innate Sorcery", "actor_conditions_added": ["innate_sorcery"]},
        )


# ---------------------------------------------------------------------------
# Stroke of Luck (Rogue)
# ---------------------------------------------------------------------------

@dataclass
class StrokeOfLuckAction(UseFeatureAction):
    feature: dict = field(default_factory=dict)

    @property
    def feature_name(self) -> str:
        return self.feature.get("name", "Stroke of Luck")

    @classmethod
    def max_uses(cls, level: int) -> int | None:
        return 1

    def _apply(self, ctx: ActionContext) -> None:
        ctx.actor.conditions.append("stroke_of_luck_ready")
        ctx.log(
            "use_feature",
            f"{ctx.actor.name} prepares Stroke of Luck.",
            {"feature": "Stroke of Luck"},
        )


# ---------------------------------------------------------------------------
# Indomitable (Fighter)
# ---------------------------------------------------------------------------

@dataclass
class IndomitableAction(UseFeatureAction):
    feature: dict = field(default_factory=dict)

    @property
    def feature_name(self) -> str:
        return self.feature.get("name", "Indomitable")

    @classmethod
    def max_uses(cls, level: int) -> int | None:
        if level >= 17:
            return 3
        if level >= 13:
            return 2
        if level >= 9:
            return 1
        return None

    def _apply(self, ctx: ActionContext) -> None:
        ctx.actor.conditions.append("indomitable_ready")
        ctx.log(
            "use_feature",
            f"{ctx.actor.name} prepares Indomitable (may reroll next failed save).",
            {"feature": "Indomitable"},
        )


# ---------------------------------------------------------------------------
# Monk Ki features (action-cost)
# ---------------------------------------------------------------------------

@dataclass
class StunningStrikeAction(UseFeatureAction):
    feature: dict = field(default_factory=dict)
    target_id: int = 0

    @property
    def feature_name(self) -> str:
        return "Stunning Strike"

    def execute(self, ctx: ActionContext) -> None:
        from engine.actions.bonus import _spend_ki

        if not _spend_ki(ctx.actor, 1):
            return
        self._apply(ctx)

    def _apply(self, ctx: ActionContext) -> None:
        actor = ctx.actor
        state = ctx.state
        target = state.get_by_id(self.target_id)
        if target is None or target.is_dead:
            return

        dc = 8 + actor.raw.proficiency_bonus + actor.wis_mod
        save = ctx.runner._roll_save(target, "constitution")
        if save < dc:
            if "stunned" not in target.conditions:
                target.conditions.append("stunned")
            desc = f"{actor.name} uses Stunning Strike: {target.name} is stunned!"
        else:
            desc = f"{actor.name} uses Stunning Strike: {target.name} resists (CON {save} vs DC {dc})."

        ctx.log("use_feature", desc, {"feature": "Stunning Strike", "subject_id": target.id})


@dataclass
class WholenessOfBodyAction(UseFeatureAction):
    feature: dict = field(default_factory=dict)

    @property
    def feature_name(self) -> str:
        return "Wholeness of Body"

    @classmethod
    def max_uses(cls, level: int) -> int | None:
        return 1

    def execute(self, ctx: ActionContext) -> None:
        from engine.actions.bonus import _spend_ki

        if not _spend_ki(ctx.actor, 3):
            return
        uses = ctx.actor.class_feature_uses or {}
        max_u = type(self).max_uses_for(ctx.actor)
        if max_u is not None and uses.get("Wholeness of Body", 0) >= max_u:
            return
        uses["Wholeness of Body"] = uses.get("Wholeness of Body", 0) + 1
        ctx.actor.class_feature_uses = uses
        self._apply(ctx)

    def _apply(self, ctx: ActionContext) -> None:
        actor = ctx.actor
        level = pc_level(actor)
        heal = level * 3
        actor.current_hp = min(actor.max_hp, actor.current_hp + heal)
        ctx.log(
            "use_feature",
            f"{actor.name} uses Wholeness of Body: heals {heal} HP (3 Ki).",
            {"feature": "Wholeness of Body", "heal": heal, "actor_hp": actor.current_hp},
        )


@dataclass
class EmptyBodyAction(UseFeatureAction):
    feature: dict = field(default_factory=dict)

    @property
    def feature_name(self) -> str:
        return "Empty Body"

    @classmethod
    def max_uses(cls, level: int) -> int | None:
        return 1

    def execute(self, ctx: ActionContext) -> None:
        from engine.actions.bonus import _spend_ki

        if not _spend_ki(ctx.actor, 4):
            return
        uses = ctx.actor.class_feature_uses or {}
        max_u = type(self).max_uses_for(ctx.actor)
        if max_u is not None and uses.get("Empty Body", 0) >= max_u:
            return
        uses["Empty Body"] = uses.get("Empty Body", 0) + 1
        ctx.actor.class_feature_uses = uses
        self._apply(ctx)

    def _apply(self, ctx: ActionContext) -> None:
        from engine.transformations import start_transformation

        actor = ctx.actor
        start_transformation(actor, {
            "name": "Empty Body",
            "condition": "empty_body",
            "rounds_remaining": 1,
            "benefits": {"invisible": True},
        })
        if "invisible" not in actor.conditions:
            actor.conditions.append("invisible")
        ctx.log(
            "use_feature",
            f"{actor.name} uses Empty Body: invisible until end of next turn (4 Ki).",
            {"feature": "Empty Body", "actor_conditions_added": ["invisible"]},
        )
