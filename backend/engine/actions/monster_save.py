"""Monster save actions — resolve save_dc + save_ability on creature action dicts."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from engine import conditions
from engine.actions.base import Action, ActionContext
from engine.ai.monster_actions import save_action_viable
from engine.combat_helpers import _cell_label
from engine.dice import format_damage_breakdown


def resolve_monster_save(
    ctx: ActionContext,
    action_info: dict[str, Any],
    target,
    *,
    consume_action: bool = True,
) -> bool:
    """
    Resolve a monster save action against target.

    Reused by MonsterSaveAction now; legendary actions and monster reactions
    should call this helper later (with consume_action=False when appropriate).
  """
    actor = ctx.actor
    state = ctx.state
    runner = ctx.runner

    if consume_action and actor.action_used:
        return False
    if target is None or target.is_dead:
        return False

    action_name = action_info.get("name", "Save")

    if not save_action_viable(action_info, actor, actor.position, target.position, state):
        ctx.log(
            "skip",
            (
                f"{actor.name} cannot reach {target.name} with {action_name} "
                f"({_cell_label(actor.position)} → {_cell_label(target.position)})."
            ),
            {"reason": "out_of_save_range", "action": action_name},
        )
        return False

    ctx.log(
        "use_feature",
        f"{actor.name} uses {action_name}.",
        {"feature": action_name, "grants": "monster_save"},
    )

    save_ability = action_info["save_ability"]
    dc = int(action_info["save_dc"])
    save_roll = runner._roll_save(target, save_ability)
    saved = save_roll >= dc

    result: dict[str, Any] = {
        "save_roll": save_roll,
        "dc": dc,
        "saved": saved,
        "damage": 0,
        "damage_type": action_info.get("damage_type", "damage"),
        "conditions_applied": [],
    }

    if not saved:
        damage_dice = action_info.get("damage_dice")
        if damage_dice:
            total, rolls = runner.roller.parse_and_roll_detailed(damage_dice)
            damage_type = action_info.get("damage_type", "damage")
            hp = runner._deal_damage(state, actor, target, total, damage_type)
            damage = hp.get("damage", total)
            result["damage"] = damage
            breakdown = format_damage_breakdown(damage_dice, rolls, 0, total=damage)
            if hp.get("damage_modifier_note"):
                breakdown = f"{breakdown}, {hp['damage_modifier_note']}"
            result["damage_breakdown"] = breakdown
            result["subject_hp"] = hp.get("subject_hp", target.current_hp)
            result["subject_dead"] = hp.get("subject_dead", target.is_dead)

        for cond in action_info.get("conditions") or []:
            immunities = getattr(target.raw, "condition_immunities", None) or []
            if cond in immunities:
                continue
            expires = action_info.get("expires", conditions.SOURCE_TURN_START)
            duration_rounds = 0 if expires == conditions.SOURCE_TURN_START else action_info.get(
                "duration_rounds", 0,
            )
            if conditions.add_condition(
                target,
                cond,
                source_actor_id=actor.id,
                duration_rounds=duration_rounds,
                expires=expires,
            ):
                result["conditions_applied"].append(cond)

    if "subject_hp" not in result:
        result["subject_hp"] = target.current_hp
        result["subject_dead"] = target.is_dead

    runner._log_saving_throw(
        ctx.run,
        ctx.round_num,
        ctx.turn_pos,
        subject_id=target.id,
        subject_name=target.name,
        caster_id=actor.id,
        spell_name=action_name,
        spell_id=None,
        save_ability=save_ability,
        result=result,
        source="monster_action",
    )

    if consume_action:
        actor.action_used = True
    return True


@dataclass
class MonsterSaveAction(Action):
    """Resolve a monster action that forces a saving throw (fixed DC from action dict)."""

    target_id: int
    action_info: dict = field(default_factory=dict)
    consume_action: bool = True

    def execute(self, ctx: ActionContext) -> None:
        target = ctx.state.get_by_id(self.target_id)
        resolve_monster_save(
            ctx,
            self.action_info,
            target,
            consume_action=self.consume_action,
        )

    @classmethod
    def from_dict(cls, d: dict) -> MonsterSaveAction:
        return cls(
            target_id=d["target_id"],
            action_info=d.get("action_info", {}),
            consume_action=d.get("consume_action", True),
        )
