from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from engine import events
from engine.actions.base import Action, ActionContext
from engine.combat_damage import apply_damage, apply_healing
from engine.combat_helpers import apply_damage_modifiers, format_damage_modifier_note
from engine.spell_effects import (
    apply_teleport,
    assign_bolt_targets,
    auto_hit_count,
    multi_ray_count,
    resolve_auto_hit_cast,
    resolve_multi_ray_cast,
    resolve_sleep_hp_pool,
    spell_effect,
)
from engine.spell_targeting import (
    cells_for_spell,
    has_spell_los,
    spell_direction_from_action,
    spell_origin_from_action,
    visible_aoe_cells,
    within_spell_range,
)

if TYPE_CHECKING:
    pass


def _execute_spell_legacy(ctx: ActionContext, action: dict[str, Any], is_bonus: bool) -> None:
    """Resolve old dict-based spell fixtures (no Spell object in state.spells)."""
    actor = ctx.actor
    runner = ctx.runner
    state = ctx.state

    spell_dict = action.get("spell", {})
    spell_name = spell_dict.get("name", "Unknown Spell")
    spell_level = spell_dict.get("level", 1)
    target_id = action.get("target_id")

    if actor.spell_slots and spell_level > 0:
        slot = actor.spell_slots.get(str(spell_level), {})
        if slot.get("current", 0) > 0:
            slot["current"] -= 1

    target_name = "the area"
    target_obj = state.get_by_id(target_id) if target_id else None
    if target_obj:
        target_name = target_obj.name

    damage_dice = spell_dict.get("damage_dice")
    healing_dice = spell_dict.get("healing_dice")

    hp_details: dict = {}
    damage = 0
    mod_note: str | None = None
    if healing_dice and target_obj and not target_obj.is_dead:
        if target_obj.current_hp >= target_obj.max_hp:
            desc = (f"{actor.name} casts {spell_name} (level {spell_level}) "
                    f"on {target_name}, but {target_name} is already at full health.")
        else:
            healing = runner.roller.parse_and_roll(healing_dice)
            before_hp = target_obj.current_hp
            hp_details = apply_healing(runner, state, actor, target_obj, healing)
            healed = target_obj.current_hp - before_hp
            desc = (f"{actor.name} casts {spell_name} (level {spell_level}) "
                    f"on {target_name}, restoring {healed} HP.")
    elif damage_dice:
        damage = runner.roller.parse_and_roll(damage_dice)
        damage_type = spell_dict.get("damage_type", "force")
        if target_obj and not target_obj.is_dead:
            pre_mod = damage
            damage = apply_damage_modifiers(target_obj, damage, damage_type)
            mod_note = format_damage_modifier_note(pre_mod, damage)
            hp_details = apply_damage(runner, state, actor, target_obj, damage)
            dmg_text = f"for {damage} {damage_type} damage"
            if mod_note:
                dmg_text += f" ({mod_note})"
            desc = (
                f"{actor.name} casts {spell_name} (level {spell_level}) "
                f"at {target_name} {dmg_text}."
            )
            if hp_details.get(events.SUBJECT_DEAD):
                desc += f" {target_name} is dead!"
        else:
            desc = (
                f"{actor.name} casts {spell_name} (level {spell_level}) "
                f"at {target_name} for {damage} {damage_type} damage."
            )
    else:
        desc = f"{actor.name} casts {spell_name} (level {spell_level}) targeting {target_name}."

    spell_details: dict = {
        "spell": spell_name,
        "level": spell_level,
        "subject_id": target_id,
        "aoe": action.get("aoe", False),
    }
    if hp_details:
        spell_details.update(hp_details)
    if target_obj and (damage_dice or healing_dice):
        spell_details["subject_hp"] = target_obj.current_hp
    if damage_dice and target_obj and hp_details:
        spell_details["damage"] = damage
        spell_details["damage_type"] = spell_dict.get("damage_type", "force")
        if mod_note:
            spell_details["damage_breakdown"] = mod_note
    if spell_dict.get("concentration"):
        if actor.is_concentrating:
            runner._break_concentration(state, actor, ctx.run, ctx.round_num, ctx.turn_pos)
        actor.is_concentrating = True
        runner._add_concentrating_condition(actor)
        spell_details["actor_conditions_added"] = ["concentrating"]
    ctx.log("spell_cast", desc, spell_details)

    if is_bonus:
        actor.bonus_action_used = True
    else:
        actor.action_used = True

    if damage_dice and target_obj and target_obj.is_dead:
        ctx.log(
            "death", f"{target_obj.name} has died.",
            events.death_details(target_obj),
        )


@dataclass
class CastSpellAction(Action):
    """
    Cast a spell — handles both the new spell_id path and the legacy dict path.

    *is_bonus_action* True  → consumes bonus_action_used instead of action_used.
    *aoe_origin* / *aoe_direction* — pre-computed targeting for AoE casts from
    the AI planner; None means they are derived from target_id at resolution time.
    *spell* — legacy dict kept only for backward compat with old test fixtures.
    """

    spell_id: int | None = None
    target_id: int | None = None
    is_bonus_action: bool = False
    aoe_origin: tuple[int, int] | None = None
    aoe_direction: tuple[int, int] | None = None
    ray_targets: list[int] | None = None
    spell: dict | None = None  # legacy path only

    def execute(self, ctx: ActionContext) -> None:  # noqa: C901
        actor = ctx.actor
        runner = ctx.runner
        run = ctx.run
        state = ctx.state
        round_num = ctx.round_num
        turn_pos = ctx.turn_pos

        is_bonus = self.is_bonus_action
        if is_bonus:
            if actor.bonus_action_used:
                return
        else:
            if actor.action_used:
                return

        spell_id = self.spell_id
        spell = state.spells.get(spell_id) if spell_id else None

        if spell is None:
            # Legacy dict-based path
            legacy_action: dict[str, Any] = {
                "spell_id": spell_id,
                "target_id": self.target_id,
                "is_bonus_action": is_bonus,
            }
            if self.spell:
                legacy_action["spell"] = self.spell
            if self.aoe_origin:
                legacy_action["aoe_origin"] = list(self.aoe_origin)
            if self.aoe_direction:
                legacy_action["aoe_direction"] = list(self.aoe_direction)
            _execute_spell_legacy(ctx, legacy_action, is_bonus)
            return

        target_id = self.target_id
        origin: tuple[int, int] | None = self.aoe_origin
        aoe_direction: tuple[int, int] | None = self.aoe_direction

        # Build action dict that passes ONLY explicitly-provided targeting overrides.
        # _gather_spell_targets has special handling for self-origin cone/line spells with
        # no explicit direction (sweeps all directions); injecting a computed direction would
        # bypass that sweep and cause AoE spells to miss perpendicular targets.
        gather_dict: dict[str, Any] = {"spell_id": spell_id, "target_id": target_id}
        if origin:
            gather_dict["aoe_origin"] = list(origin)
        if aoe_direction:
            gather_dict["aoe_direction"] = list(aoe_direction)

        if spell.aoe_type:
            if origin is None:
                origin = spell_origin_from_action(state, actor, spell, target_id, gather_dict)
            if not has_spell_los(
                state.grid, actor.position, spell, None, origin
            ) or not within_spell_range(state.grid, actor.position, spell, None, origin):
                level_suffix = "" if spell.level == 0 else f" (L{spell.level})"
                desc = (
                    f"{actor.name} casts {spell.name}{level_suffix}, "
                    f"but line of sight to the target point is blocked."
                )
                ctx.log("spell_cast", desc, {"spell_id": spell_id, "spell": spell.name, "blocked": True})
                if is_bonus:
                    actor.bonus_action_used = True
                else:
                    actor.action_used = True
                return
        elif spell.range_type == "ranged" and target_id:
            target_obj = state.get_by_id(target_id)
            if target_obj and (
                not has_spell_los(state.grid, actor.position, spell, target_obj.position, None)
                or not within_spell_range(
                    state.grid, actor.position, spell, target_obj.position, None
                )
            ):
                level_suffix = "" if spell.level == 0 else f" (L{spell.level})"
                desc = (
                    f"{actor.name} casts {spell.name}{level_suffix} at {target_obj.name}, "
                    f"but line of sight is blocked."
                )
                ctx.log(
                    "spell_cast",
                    desc,
                    {"spell_id": spell_id, "spell": spell.name, "subject_id": target_id, "blocked": True},
                )
                if is_bonus:
                    actor.bonus_action_used = True
                else:
                    actor.action_used = True
                return

        # 1. Consume spell slot
        slot_delta: dict[str, dict[str, int]] | None = None
        if spell.level > 0 and actor.spell_slots:
            slot = actor.spell_slots.get(str(spell.level), {})
            if slot.get("current", 0) > 0:
                slot["current"] -= 1
                slot_delta = {str(spell.level): {"current": slot["current"]}}

        # 2. Handle concentration
        if spell.concentration:
            if actor.is_concentrating:
                runner._break_concentration(state, actor, run, round_num, turn_pos)
            actor.is_concentrating = True
            actor.concentrating_spell_id = spell_id
            runner._add_concentrating_condition(actor)

        # 3. Gather targets — pass gather_dict without computed direction so that
        # _gather_spell_targets can apply the all-directions sweep for self-origin AoEs.
        targets = runner._gather_spell_targets(state, actor, spell, target_id, gather_dict)

        # Compute aoe_direction now (after gathering) for zone creation and logging.
        if spell.aoe_type and origin is not None and aoe_direction is None:
            aoe_direction = spell_direction_from_action(
                state, actor, spell, origin, target_id, gather_dict
            )

        # 4. Self-buff
        if spell.target_type == "self" and not targets:
            targets = [actor]

        # 5. Heal AoE: include caster
        if spell.heal_aoe and actor not in targets:
            is_caster_in_range = True
            if spell.aoe_type and spell.aoe_size_ft:
                aoe_orig = runner._get_aoe_origin(state, actor, spell, target_id)
                dist = state.grid.distance(actor.position, aoe_orig)
                is_caster_in_range = dist <= (spell.aoe_size_ft // 5)
            if is_caster_in_range:
                targets.append(actor)

        # 6. Apply spell — special cast paths or per-target resolution
        all_results: list[dict[str, Any]] = []
        pending_concentration: list[dict[str, Any]] = []
        targets_for_log = targets

        if spell_effect(spell, "sleep_hp_pool"):
            all_results = resolve_sleep_hp_pool(
                runner, run, state, actor, spell, targets, round_num, turn_pos,
            )
            targets_for_log = [
                state.get_by_id(r["subject_id"])
                for r in all_results
                if state.get_by_id(r["subject_id"])
            ]
            for r in all_results:
                conc = r.pop("_concentration_pending", None)
                if conc:
                    pending_concentration.append(conc)
        elif multi_ray_count(spell):
            ray_count = multi_ray_count(spell)
            assigned = assign_bolt_targets(
                state, actor, spell, ray_count, target_id, self.ray_targets,
            )
            all_results = resolve_multi_ray_cast(
                runner, run, state, actor, spell, assigned, round_num, turn_pos,
            )
            seen_ids: set[int] = set()
            targets_for_log = []
            for c in assigned:
                if c.id not in seen_ids:
                    seen_ids.add(c.id)
                    targets_for_log.append(c)
            for r in all_results:
                conc = r.pop("_concentration_pending", None)
                if conc:
                    pending_concentration.append(conc)
        elif auto_hit_count(spell):
            dart_count = auto_hit_count(spell)
            assigned = assign_bolt_targets(
                state, actor, spell, dart_count, target_id, self.ray_targets,
            )
            all_results = resolve_auto_hit_cast(
                runner, run, state, actor, spell, assigned, round_num, turn_pos,
            )
            seen_ids = set()
            targets_for_log = []
            for c in assigned:
                if c.id not in seen_ids:
                    seen_ids.add(c.id)
                    targets_for_log.append(c)
            for r in all_results:
                conc = r.pop("_concentration_pending", None)
                if conc:
                    pending_concentration.append(conc)
        elif spell_effect(spell, "teleport") and spell.target_type == "self":
            targets_for_log = [actor]
            teleported = apply_teleport(runner, run, state, actor, spell, round_num, turn_pos)
            all_results = [{
                "subject_id": actor.id,
                "subject_name": actor.name,
                "hit": teleported,
                "teleport": teleported,
                "saved": False,
                "damage": 0,
                "healing": 0,
                "conditions_applied": [],
                "subject_hp": actor.current_hp,
                "subject_dead": actor.is_dead,
            }]
        else:
            for tgt in targets:
                result = runner._resolve_spell_on_target(
                    run, state, actor, spell, tgt, round_num, turn_pos, gather_dict,
                )
                conc = result.pop("_concentration_pending", None)
                if conc:
                    pending_concentration.append(conc)
                all_results.append(result)

        targets = targets_for_log
        n_targets = len(targets)
        # 7. Register persistent AoE global effects (log zone_created after spell_cast)
        pending_zone_log: dict | None = None
        if spell.concentration and spell.aoe_type and spell.effects:
            persistent_types = {
                "aoe_damage_on_enter_or_start",
                "aoe_damage_on_start",
                "caster_aura_damage_on_enter_or_start",
                "aoe_condition_while_inside",
            }
            cond_eff = spell_effect(spell, "aoe_condition_while_inside")
            if any(e.get("type") in persistent_types for e in spell.effects):
                if origin is None:
                    origin = spell_origin_from_action(state, actor, spell, target_id, gather_dict)
                is_aura = any(
                    e.get("type") == "caster_aura_damage_on_enter_or_start"
                    for e in spell.effects
                )
                dc = runner._spell_save_dc(actor)
                if aoe_direction is None:
                    aoe_direction = spell_direction_from_action(
                        state, actor, spell, origin, target_id, gather_dict
                    )
                zone_cells = cells_for_spell(state.grid, spell, origin, aoe_direction)
                effect_types = [
                    e.get("type") for e in spell.effects if e.get("type") in persistent_types
                ]
                zone_id = state.next_zone_id
                state.next_zone_id += 1
                geff = {
                    "zone_id": zone_id,
                    "source_actor_id": actor.id,
                    "spell_id": spell_id,
                    "spell_name": spell.name,
                    "position": origin,
                    "is_aura": is_aura,
                    "aoe_type": spell.aoe_type,
                    "aoe_direction": list(aoe_direction) if aoe_direction else None,
                    "cells": [list(c) for c in sorted(zone_cells)],
                    "effect_types": effect_types,
                    "aoe_size_ft": spell.aoe_size_ft or 0,
                    "damage_dice": spell.damage_dice,
                    "damage_type": spell.damage_type,
                    "save_ability": spell.save_ability,
                    "dc": dc,
                    "damage_on_save_half": spell.damage_on_save_half,
                    "aoe_affects_allies": spell.aoe_affects_allies,
                    "aoe_affects_enemies": spell.aoe_affects_enemies,
                    "concentration": True,
                }
                if cond_eff:
                    geff["zone_condition"] = cond_eff.get("condition", "heavily_obscured")
                state.global_effects.append(geff)
                pending_zone_log = geff
                runner._apply_condition_zone_to_occupants(
                    run, state, geff, round_num, turn_pos,
                )

        # 8. Log main spell_cast event
        n_targets = len(targets)
        if n_targets == 0:
            target_label = "no targets"
        elif n_targets == 1:
            target_label = targets[0].name
        else:
            target_label = f"{n_targets} targets"

        damages = [r["damage"] for r in all_results if r.get("damage")]
        healings = [r["healing"] for r in all_results if r.get("healing")]
        total_damage = sum(damages)
        total_healing = sum(healings)

        level_suffix = "" if spell.level == 0 else f" (L{spell.level})"
        used_multi_desc = False
        if spell.save_ability and all_results:
            desc = f"{actor.name} casts {spell.name}{level_suffix} at {target_label}."
        elif n_targets == 1 and all_results:
            r = all_results[0]
            desc = runner._format_spell_cast_description(actor, spell, target_label, r, level_suffix)
        elif n_targets > 1 and all_results and (
            spell.attack_type or multi_ray_count(spell) or auto_hit_count(spell)
        ):
            desc = runner._format_multi_target_spell_description(
                actor, spell, all_results, level_suffix
            )
            used_multi_desc = True
        elif total_healing:
            desc = (
                f"{actor.name} casts {spell.name}{level_suffix} "
                f"on {target_label}, restoring {total_healing} HP."
            )
        elif total_damage:
            desc = (
                f"{actor.name} casts {spell.name}{level_suffix} "
                f"at {target_label} for {total_damage} damage."
            )
        else:
            desc = f"{actor.name} casts {spell.name}{level_suffix} targeting {target_label}."

        dead_targets = [r for r in all_results if r.get("subject_dead")]
        if dead_targets and not (n_targets == 1 and all_results) and not used_multi_desc:
            names = ", ".join(r["subject_name"] for r in dead_targets)
            desc += f" {names} {'is' if len(dead_targets) == 1 else 'are'} dead!"

        aoe_meta: dict[str, Any] | None = None
        if spell.aoe_type and origin is not None:
            template = cells_for_spell(state.grid, spell, origin, aoe_direction)
            visible = visible_aoe_cells(state.grid, origin, template)
            aoe_meta = {
                "aoe_origin": list(origin),
                "aoe_type": spell.aoe_type,
                "aoe_size_ft": spell.aoe_size_ft,
                "affected_cells": [list(c) for c in sorted(visible)],
            }

        details = runner._build_spell_event_details(
            spell, spell_id, target_id, all_results, n_targets,
            total_damage, total_healing, aoe_meta=aoe_meta,
        )
        if slot_delta:
            details["resource_delta"] = {"spell_slots": slot_delta}
        if spell.concentration:
            details["actor_conditions_added"] = ["concentrating"]
        ctx.log("spell_cast", desc, details)

        if spell.save_ability:
            for r in all_results:
                if r.get("save_roll") is not None:
                    r_with_type = {**r, "damage_type": spell.damage_type or "damage"}
                    runner._log_saving_throw(
                        run, round_num, turn_pos,
                        subject_id=r["subject_id"],
                        subject_name=r.get("subject_name", "?"),
                        caster_id=actor.id,
                        spell_name=spell.name,
                        spell_id=spell_id,
                        save_ability=spell.save_ability,
                        source="spell_cast",
                        result=r_with_type,
                    )
        elif spell_effect(spell, "sleep_hp_pool"):
            for r in all_results:
                conds = r.get("conditions_applied") or []
                if conds:
                    runner._log_event(
                        run, round_num, turn_pos,
                        r["subject_id"], r.get("subject_name", "?"),
                        "saving_throw",
                        (
                            f"{r.get('subject_name', '?')} falls unconscious "
                            f"(Sleep HP pool)."
                        ),
                        {
                            "spell_name": spell.name,
                            "spell_id": spell_id,
                            "source": "spell_cast",
                            **events.subject_state(
                                r["subject_id"],
                                name=r.get("subject_name"),
                                hp=r.get("subject_hp"),
                                conditions_added=conds,
                            ),
                        },
                    )

        for conc in pending_concentration:
            runner._log_concentration_break(run, round_num, turn_pos, conc)

        for r in all_results:
            if r.get("subject_dead"):
                runner._log_event(
                    run, round_num, turn_pos, actor.id, actor.name,
                    "death", f"{r['subject_name']} has died.",
                    {
                        events.SUBJECT_ID: r["subject_id"],
                        events.SUBJECT_NAME: r["subject_name"],
                    },
                )

        if pending_zone_log is not None:
            runner._log_zone_created(run, round_num, turn_pos, actor, pending_zone_log)

        if is_bonus:
            actor.bonus_action_used = True
        else:
            actor.action_used = True

    @classmethod
    def from_dict(cls, d: dict) -> CastSpellAction:
        aoe_origin = d.get("aoe_origin")
        aoe_direction = d.get("aoe_direction")
        ray_targets = d.get("ray_targets")
        return cls(
            spell_id=d.get("spell_id"),
            target_id=d.get("target_id"),
            is_bonus_action=d.get("is_bonus_action", False),
            aoe_origin=tuple(aoe_origin) if aoe_origin else None,
            aoe_direction=tuple(aoe_direction) if aoe_direction else None,
            ray_targets=list(ray_targets) if ray_targets else None,
            spell=d.get("spell"),
        )
