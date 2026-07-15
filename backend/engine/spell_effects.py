"""Spell special-effect resolution (Phase 1.3: multi_ray, auto_hit, push, teleport, sleep)."""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from engine import conditions
from engine.combat_helpers import _cell_label
from engine.spell_targeting import has_spell_los, within_spell_range

if TYPE_CHECKING:
    from engine.combat import CombatRunner, CombatRun, CombatState, CreatureState
    from models.spell import Spell


def spell_effect(spell: Spell, effect_type: str) -> dict | None:
    for eff in spell.effects or []:
        if eff.get("type") == effect_type:
            return eff
    return None


def multi_ray_count(spell: Spell) -> int:
    eff = spell_effect(spell, "multi_ray")
    return max(1, int(eff.get("rays", 1))) if eff else 0


def auto_hit_count(spell: Spell) -> int:
    eff = spell_effect(spell, "auto_hit")
    return max(1, int(eff.get("darts", 1))) if eff else 0


def is_valid_bolt_target(
    state: CombatState,
    actor: CreatureState,
    spell: Spell,
    target: CreatureState,
) -> bool:
    if target.is_dead:
        return False
    if actor.team and target.team == actor.team:
        return False
    if spell.range_type == "ranged" and spell.range_ft:
        if not within_spell_range(
            state.grid, actor.position, spell, target.position, None,
        ):
            return False
        if not has_spell_los(state.grid, actor.position, spell, target.position, None):
            return False
    return True


def bolt_candidate_pool(
    state: CombatState,
    actor: CreatureState,
    spell: Spell,
    primary_id: int | None,
) -> list[CreatureState]:
    """Living enemies in range with LOS; primary threat first when valid."""
    pool: list[CreatureState] = []
    seen: set[int] = set()
    if primary_id:
        primary = state.get_by_id(primary_id)
        if primary and is_valid_bolt_target(state, actor, spell, primary):
            pool.append(primary)
            seen.add(primary.id)
    for creature in state.creatures:
        if creature.id in seen:
            continue
        if is_valid_bolt_target(state, actor, spell, creature):
            pool.append(creature)
            seen.add(creature.id)
    return pool


def assign_bolt_targets(
    state: CombatState,
    actor: CreatureState,
    spell: Spell,
    count: int,
    primary_id: int | None,
    ray_targets: list[int] | None = None,
) -> list[CreatureState]:
    """Map each ray/dart to a creature (5e may split across targets)."""
    if count <= 0:
        return []
    pool = bolt_candidate_pool(state, actor, spell, primary_id)
    if not pool:
        return []

    if ray_targets:
        assigned: list[CreatureState] = []
        fallback_idx = 0
        for tid in ray_targets[:count]:
            creature = state.get_by_id(tid)
            if creature and is_valid_bolt_target(state, actor, spell, creature):
                assigned.append(creature)
            else:
                assigned.append(pool[fallback_idx % len(pool)])
                fallback_idx += 1
        while len(assigned) < count:
            assigned.append(pool[len(assigned) % len(pool)])
        return assigned

    return [pool[i % len(pool)] for i in range(count)]


def _aggregate_ray_results(per_ray: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Fold per-ray result dicts into one entry per subject."""
    by_id: dict[int, dict[str, Any]] = {}
    for ray in per_ray:
        sid = ray["subject_id"]
        if sid not in by_id:
            by_id[sid] = {
                "subject_id": sid,
                "subject_name": ray["subject_name"],
                "hit": False,
                "saved": False,
                "damage": 0,
                "healing": 0,
                "conditions_applied": [],
                "subject_hp": ray.get("subject_hp", 0),
                "subject_dead": ray.get("subject_dead", False),
                "rays": [],
            }
        agg = by_id[sid]
        agg["rays"].append(ray)
        if ray.get("auto_hit"):
            agg["auto_hit"] = True
        if ray.get("hit"):
            agg["hit"] = True
        agg["damage"] = agg.get("damage", 0) + ray.get("damage", 0)
        agg["subject_hp"] = ray.get("subject_hp", agg["subject_hp"])
        agg["subject_dead"] = ray.get("subject_dead", agg["subject_dead"])
        for cond in ray.get("conditions_applied") or []:
            if cond not in agg["conditions_applied"]:
                agg["conditions_applied"].append(cond)
        if ray.get("damage_breakdown"):
            parts = agg.get("damage_breakdown_parts") or []
            parts.append(ray["damage_breakdown"])
            agg["damage_breakdown_parts"] = parts
        if ray.get("roll") is not None:
            rolls = agg.get("attack_rolls") or []
            rolls.append(ray["roll"])
            agg["attack_rolls"] = rolls
    for agg in by_id.values():
        parts = agg.pop("damage_breakdown_parts", None)
        if parts:
            agg["damage_breakdown"] = "; ".join(parts)
    return list(by_id.values())


def resolve_multi_ray_cast(
    runner: CombatRunner,
    run: CombatRun,
    state: CombatState,
    actor: CreatureState,
    spell: Spell,
    assigned: list[CreatureState],
    round_num: int,
    turn_pos: int,
) -> list[dict[str, Any]]:
    from engine.roll_modifiers import resolve_attack_roll

    per_ray: list[dict[str, Any]] = []
    conditions_applied_subjects: set[int] = set()

    for target in assigned:
        ray_result: dict[str, Any] = {
            "subject_id": target.id,
            "subject_name": target.name,
            "hit": False,
            "saved": False,
            "damage": 0,
            "healing": 0,
            "conditions_applied": [],
            "subject_hp": target.current_hp,
            "subject_dead": target.is_dead,
        }
        if target.is_dead:
            per_ray.append(ray_result)
            continue

        attack_bonus = runner._spell_attack_bonus(actor)
        mode = spell.attack_type or "ranged_spell"
        roll_result = resolve_attack_roll(actor, target, mode, runner.roller)
        roll = roll_result.roll_kept
        fumble = roll == 1
        crit = roll == 20 or conditions.melee_auto_crit(target, mode)
        total = roll + attack_bonus
        hit = crit or (not fumble and total >= target.ac)

        ray_result["attack_bonus"] = attack_bonus
        ray_result["subject_ac"] = target.ac
        ray_result["roll"] = roll
        ray_result["total"] = total
        ray_result["crit"] = crit
        ray_result["fumble"] = fumble
        ray_result["hit"] = hit

        if hit:
            dmg_info = runner._roll_spell_damage(actor, spell, crit=crit)
            damage = dmg_info["total"]
            ray_result["damage_dice"] = dmg_info["dice_expr"]
            ray_result["damage_rolls"] = dmg_info["rolls"]
            ray_result["damage_modifier"] = dmg_info["modifier"]
            breakdown = dmg_info["breakdown"]
            hp = runner._deal_damage(
                state, actor, target, damage, spell.damage_type or "force",
            )
            damage = hp.get("damage", damage)
            ray_result["damage"] = damage
            if hp.get("damage_modifier_note"):
                breakdown = f"{breakdown}, {hp['damage_modifier_note']}"
            ray_result["damage_breakdown"] = breakdown

            if target.is_concentrating and damage > 0:
                conc = runner._try_concentration_break(
                    state, target, damage, run, round_num, turn_pos,
                )
                if conc:
                    ray_result["_concentration_pending"] = conc

            if target.id not in conditions_applied_subjects:
                runner._apply_conditions(state, actor, spell, target, ray_result)
                if ray_result.get("conditions_applied"):
                    conditions_applied_subjects.add(target.id)

        ray_result["subject_hp"] = target.current_hp
        ray_result["subject_dead"] = target.is_dead
        per_ray.append(ray_result)

    return _aggregate_ray_results(per_ray)


def resolve_auto_hit_cast(
    runner: CombatRunner,
    run: CombatRun,
    state: CombatState,
    actor: CreatureState,
    spell: Spell,
    assigned: list[CreatureState],
    round_num: int,
    turn_pos: int,
) -> list[dict[str, Any]]:
    auto = spell_effect(spell, "auto_hit") or {}
    dice_per = auto.get("dice_per_dart") or spell.damage_dice or "1d4+1"
    per_dart: list[dict[str, Any]] = []

    for target in assigned:
        dart_result: dict[str, Any] = {
            "subject_id": target.id,
            "subject_name": target.name,
            "hit": True,
            "auto_hit": True,
            "saved": False,
            "damage": 0,
            "healing": 0,
            "conditions_applied": [],
            "subject_hp": target.current_hp,
            "subject_dead": target.is_dead,
        }
        if target.is_dead:
            per_dart.append(dart_result)
            continue

        part, part_rolls = runner.roller.parse_and_roll_detailed(dice_per)
        breakdown = (
            f"{dice_per} [{', '.join(str(r) for r in part_rolls)}]={part}, auto-hit"
        )
        hp = runner._deal_damage(
            state, actor, target, part, spell.damage_type or "force",
        )
        damage = hp.get("damage", part)
        dart_result["damage"] = damage
        dart_result["damage_dice"] = dice_per
        dart_result["damage_rolls"] = part_rolls
        dart_result["damage_modifier"] = 0
        if hp.get("damage_modifier_note"):
            breakdown = f"{breakdown}, {hp['damage_modifier_note']}"
        dart_result["damage_breakdown"] = breakdown

        if target.is_concentrating and damage > 0:
            conc = runner._try_concentration_break(
                state, target, damage, run, round_num, turn_pos,
            )
            if conc:
                dart_result["_concentration_pending"] = conc

        dart_result["subject_hp"] = target.current_hp
        dart_result["subject_dead"] = target.is_dead
        per_dart.append(dart_result)

    return _aggregate_ray_results(per_dart)


def apply_push_away(
    runner: CombatRunner,
    run: CombatRun,
    state: CombatState,
    actor: CreatureState,
    target: CreatureState,
    spell: Spell,
    origin: tuple[int, int],
    round_num: int,
    turn_pos: int,
) -> bool:
    """Push target away from origin by distance_ft. Returns True if position changed."""
    push_eff = spell_effect(spell, "push")
    if not push_eff:
        return False
    cells = max(1, int(push_eff.get("distance_ft", 5)) // 5)
    ox, oy = origin
    tx, ty = target.position
    dx = 0 if tx == ox else (tx - ox) // abs(tx - ox)
    dy = 0 if ty == oy else (ty - oy) // abs(ty - oy)
    if dx == 0 and dy == 0:
        dx, dy = 1, 0

    occupied = {c.position for c in state.all_living() if c.id != target.id}
    new_pos = target.position
    for _ in range(cells):
        candidate = (new_pos[0] + dx, new_pos[1] + dy)
        if (
            state.grid.in_bounds(*candidate)
            and state.grid.is_passable(*candidate)
            and candidate not in occupied
        ):
            new_pos = candidate
        else:
            break

    if new_pos == target.position:
        return False

    old_pos = target.position
    target.position = new_pos
    runner._log_creature_move(
        run, round_num, turn_pos, target, old_pos, new_pos,
        f"{target.name} is pushed to {_cell_label(new_pos)}.",
    )
    runner._check_zone_enter_on_move(run, state, target, old_pos, new_pos, round_num, turn_pos)
    runner._check_zone_leave_on_move(run, state, target, old_pos, new_pos, round_num, turn_pos)
    return True


def pick_teleport_destination(
    state: CombatState,
    actor: CreatureState,
    range_ft: int,
) -> tuple[int, int] | None:
    """Pick passable unoccupied cell within range with LOS; maximize distance from enemies."""
    max_cells = max(1, range_ft // 5)
    occupied = {c.position for c in state.all_living() if c.id != actor.id}
    enemies = [
        c for c in state.creatures
        if not c.is_dead and c.id != actor.id
        and actor.team and c.team and c.team != actor.team
    ]
    candidates: list[tuple[int, int]] = []
    ax, ay = actor.position
    for x in range(state.grid.width):
        for y in range(state.grid.height):
            pos = (x, y)
            if pos == actor.position:
                continue
            if pos in occupied:
                continue
            if not state.grid.is_passable(*pos):
                continue
            if state.grid.distance(actor.position, pos) > max_cells:
                continue
            if not state.grid.has_line_of_sight(actor.position, pos):
                continue
            candidates.append(pos)

    if not candidates:
        return None

    def score(pos: tuple[int, int]) -> tuple[int, int, int]:
        if enemies:
            min_dist = min(state.grid.distance(pos, e.position) for e in enemies)
        else:
            min_dist = 0
        return (min_dist, pos[0], pos[1])

    return max(candidates, key=score)


def apply_teleport(
    runner: CombatRunner,
    run: CombatRun,
    state: CombatState,
    actor: CreatureState,
    spell: Spell,
    round_num: int,
    turn_pos: int,
) -> bool:
    tele = spell_effect(spell, "teleport")
    if not tele:
        return False
    dest = pick_teleport_destination(state, actor, int(tele.get("range_ft", 30)))
    if dest is None or dest == actor.position:
        return False
    old_pos = actor.position
    actor.position = dest
    runner._log_creature_move(
        run, round_num, turn_pos, actor, old_pos, dest,
        f"{actor.name} teleports to {_cell_label(dest)}.",
    )
    runner._check_zone_enter_on_move(run, state, actor, old_pos, dest, round_num, turn_pos)
    runner._check_zone_leave_on_move(run, state, actor, old_pos, dest, round_num, turn_pos)
    return True


def sleep_immune(creature: CreatureState) -> bool:
    ctype = (getattr(creature, "creature_type", None) or "").lower()
    return ctype in ("undead", "construct")


def resolve_sleep_hp_pool(
    runner: CombatRunner,
    run: CombatRun,
    state: CombatState,
    actor: CreatureState,
    spell: Spell,
    targets: list[CreatureState],
    round_num: int,
    turn_pos: int,
) -> list[dict[str, Any]]:
    pool_eff = spell_effect(spell, "sleep_hp_pool") or {}
    pool = runner.roller.parse_and_roll(pool_eff.get("dice", "5d8"))
    eligible = [
        t for t in targets
        if not t.is_dead and not sleep_immune(t)
    ]
    eligible.sort(key=lambda t: t.current_hp)

    results: list[dict[str, Any]] = []
    for target in eligible:
        if pool <= 0:
            break
        result: dict[str, Any] = {
            "subject_id": target.id,
            "subject_name": target.name,
            "hit": True,
            "saved": False,
            "damage": 0,
            "healing": 0,
            "conditions_applied": [],
            "subject_hp": target.current_hp,
            "subject_dead": target.is_dead,
            "sleep_pool_remaining": pool,
        }
        if target.current_hp > pool:
            result["sleep_skipped"] = True
            results.append(result)
            break
        if conditions.add_condition(
            target, "unconscious",
            source_actor_id=actor.id,
            spell_id=getattr(spell, "id", None),
            duration_rounds=spell.duration_rounds,
            concentration=spell.concentration,
        ):
            result["conditions_applied"].append("unconscious")
        pool -= target.current_hp
        result["sleep_pool_remaining"] = pool
        results.append(result)

    return results


def ai_ray_targets_for_spell(
    state: CombatState,
    actor: CreatureState,
    spell: Spell,
    primary_id: int | None,
) -> list[int] | None:
    count = multi_ray_count(spell) or auto_hit_count(spell)
    if not count:
        return None
    assigned = assign_bolt_targets(state, actor, spell, count, primary_id)
    if not assigned:
        return None
    return [c.id for c in assigned]


def build_cast_spell_action(
    state: CombatState,
    actor: CreatureState,
    spell_id: int,
    target_id: int | None,
    **kwargs: Any,
) -> Any:
    """Build CastSpellAction with ray_targets and self-teleport target fixes."""
    from engine.actions.spell import CastSpellAction

    spell = state.spells.get(spell_id)
    ray_targets: list[int] | None = None
    resolved_target = target_id
    if spell:
        if spell_effect(spell, "teleport") and spell.target_type == "self":
            resolved_target = actor.id
        else:
            ray_targets = ai_ray_targets_for_spell(state, actor, spell, target_id)
    return CastSpellAction(
        spell_id=spell_id,
        target_id=resolved_target,
        ray_targets=ray_targets,
        **kwargs,
    )
