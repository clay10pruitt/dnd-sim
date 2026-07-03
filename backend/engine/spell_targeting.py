"""Shared spell targeting helpers for combat resolution and AI."""
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engine.combat import CombatState, CreatureState
    from engine.grid import GridMap
    from models.spell import Spell

AOE_DIRECTIONS: list[tuple[int, int]] = [
    (1, 0), (-1, 0), (0, 1), (0, -1),
    (1, 1), (1, -1), (-1, 1), (-1, -1),
]


def is_damage_spell(spell: Spell) -> bool:
    """True for spells that deal damage and are not primarily healing."""
    return bool(getattr(spell, "damage_dice", None)) and not getattr(spell, "healing_dice", None)


def aoe_excludes_caster(spell: Spell) -> bool:
    """True when the AoE emanates from the caster (line/cone/sphere at self).

    Point-targeted blasts (Fireball, Flame Strike) use ranged range and can
    include the caster if they are inside the template.
    """
    return getattr(spell, "range_type", None) == "self"


def aoe_direction(
    from_pos: tuple[int, int],
    to_pos: tuple[int, int],
) -> tuple[int, int]:
    """Unit-ish direction from from_pos toward to_pos (each component -1, 0, or 1)."""
    dx = to_pos[0] - from_pos[0]
    dy = to_pos[1] - from_pos[1]
    if dx == 0 and dy == 0:
        return (1, 0)
    return (
        0 if dx == 0 else (1 if dx > 0 else -1),
        0 if dy == 0 else (1 if dy > 0 else -1),
    )


def cells_for_spell(
    grid: GridMap,
    spell: Spell,
    origin: tuple[int, int],
    direction: tuple[int, int] | None = None,
) -> set[tuple[int, int]]:
    """All grid cells in the spell's AoE template (before occlusion)."""
    if not spell.aoe_type or not spell.aoe_size_ft:
        return set()
    radius_cells = spell.aoe_size_ft // 5
    aoe_type = spell.aoe_type
    if aoe_type in ("sphere", "cube", "cylinder"):
        return grid.cells_in_sphere(origin, radius_cells)
    if aoe_type == "line":
        d = direction or (1, 0)
        return grid.cells_in_line(origin, d, radius_cells)
    if aoe_type == "cone":
        d = direction or (1, 0)
        return grid.cells_in_cone(origin, d, radius_cells)
    return grid.cells_in_sphere(origin, radius_cells)


def visible_aoe_cells(
    grid: GridMap,
    origin: tuple[int, int],
    template_cells: set[tuple[int, int]],
) -> set[tuple[int, int]]:
    """Cells in template that have line of sight from origin (object shadow)."""
    return {cell for cell in template_cells if grid.has_line_of_sight(origin, cell)}


def spell_origin_from_action(
    state: CombatState,
    actor: CreatureState,
    spell: Spell,
    target_id: int | None,
    action: dict | None = None,
) -> tuple[int, int]:
    """Resolve AoE origin from action override, spell range rules, or target position."""
    if action:
        raw = action.get("aoe_origin")
        if raw and len(raw) == 2:
            return (int(raw[0]), int(raw[1]))
    if spell.range_type == "self":
        return actor.position
    if target_id:
        target = state.get_by_id(target_id)
        if target:
            return target.position
    return actor.position


def aoe_direction_for_spell(
    state: CombatState,
    actor: CreatureState,
    spell: Spell,
    origin: tuple[int, int],
    target_id: int | None,
) -> tuple[int, int]:
    if target_id:
        target = state.get_by_id(target_id)
        if target:
            return aoe_direction(actor.position, target.position)
    return aoe_direction(actor.position, origin)


def spell_direction_from_action(
    state: CombatState,
    actor: CreatureState,
    spell: Spell,
    origin: tuple[int, int],
    target_id: int | None,
    action: dict | None = None,
) -> tuple[int, int]:
    """Resolve AoE direction from action override or target bearing."""
    if action:
        raw = action.get("aoe_direction")
        if raw and len(raw) == 2:
            return (int(raw[0]), int(raw[1]))
    return aoe_direction_for_spell(state, actor, spell, origin, target_id)


def allies_in_aoe(
    state: CombatState,
    actor: CreatureState,
    spell: Spell,
    origin: tuple[int, int],
    direction: tuple[int, int] | None = None,
) -> list[CreatureState]:
    """Living allies (excluding self) whose cell is inside the occluded AoE."""
    ally_ids = {a.id for a in state.living_allies_of(actor)}
    hits = gather_aoe_creature_targets(state, actor, spell, origin, direction)
    return [c for c in hits if c.id in ally_ids]


def placement_hits_caster(
    state: CombatState,
    actor: CreatureState,
    spell: Spell,
    origin: tuple[int, int],
    direction: tuple[int, int] | None = None,
) -> bool:
    """True when a point-origin damage blast would include the caster's cell."""
    if aoe_excludes_caster(spell) or not is_damage_spell(spell):
        return False
    template = cells_for_spell(state.grid, spell, origin, direction)
    visible = visible_aoe_cells(state.grid, origin, template)
    return actor.position in visible


def placement_hits_allies(
    state: CombatState,
    actor: CreatureState,
    spell: Spell,
    origin: tuple[int, int],
    direction: tuple[int, int] | None = None,
) -> bool:
    """True when a damage placement would include allies (RAW friendly fire)."""
    if not is_damage_spell(spell):
        return False
    if not getattr(spell, "aoe_affects_allies", True):
        return False
    return len(allies_in_aoe(state, actor, spell, origin, direction)) > 0


def placement_hits_friendlies(
    state: CombatState,
    actor: CreatureState,
    spell: Spell,
    origin: tuple[int, int],
    direction: tuple[int, int] | None = None,
) -> bool:
    """True when a damage placement would hit allies and/or the caster (AI avoidance)."""
    return (
        placement_hits_allies(state, actor, spell, origin, direction)
        or placement_hits_caster(state, actor, spell, origin, direction)
    )


def _directions_for_placement(
    spell: Spell,
    caster_pos: tuple[int, int],
    origin: tuple[int, int],
    must_hit: list[CreatureState],
) -> list[tuple[int, int]]:
    """Candidate facing directions for an AoE placement."""
    range_type = getattr(spell, "range_type", None)
    aoe_type = spell.aoe_type
    if range_type == "self" and aoe_type in ("line", "cone"):
        return list(AOE_DIRECTIONS)
    if must_hit:
        return [aoe_direction(caster_pos, must_hit[0].position)]
    return [aoe_direction(caster_pos, origin)]


def _origin_candidates(
    state: CombatState,
    actor: CreatureState,
    spell: Spell,
    caster_pos: tuple[int, int],
    enemies: list[CreatureState],
) -> set[tuple[int, int]]:
    grid = state.grid
    range_type = getattr(spell, "range_type", None)
    range_ft = getattr(spell, "range_ft", None) or 0
    range_cells = range_ft // 5 if range_type == "ranged" else 0
    radius_cells = (spell.aoe_size_ft // 5) if spell.aoe_size_ft else 0

    candidates: set[tuple[int, int]] = set()
    if range_type == "self":
        candidates.add(caster_pos)
    else:
        for creature in state.all_living():
            cx, cy = creature.position
            if range_cells and grid.distance(caster_pos, (cx, cy)) > range_cells:
                continue
            if grid.has_line_of_sight(caster_pos, (cx, cy)):
                candidates.add((cx, cy))
        for enemy in enemies:
            ex, ey = enemy.position
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    cell = (ex + dx, ey + dy)
                    if not grid.in_bounds(*cell):
                        continue
                    if range_cells and grid.distance(caster_pos, cell) > range_cells:
                        continue
                    if grid.has_line_of_sight(caster_pos, cell):
                        candidates.add(cell)
            if radius_cells and spell.aoe_type in ("sphere", "cube", "cylinder"):
                for cx in range(max(0, ex - radius_cells), min(grid.width, ex + radius_cells + 1)):
                    for cy in range(max(0, ey - radius_cells), min(grid.height, ey + radius_cells + 1)):
                        cell = (cx, cy)
                        if grid.distance(cell, (ex, ey)) > radius_cells:
                            continue
                        if range_cells and grid.distance(caster_pos, cell) > range_cells:
                            continue
                        if grid.has_line_of_sight(caster_pos, cell):
                            candidates.add(cell)
    return candidates


def gather_aoe_creature_targets(
    state: CombatState,
    actor: CreatureState,
    spell: Spell,
    origin: tuple[int, int],
    direction: tuple[int, int] | None = None,
) -> list[CreatureState]:
    """Living creatures in occluded AoE cells, respecting faction flags."""
    template = cells_for_spell(state.grid, spell, origin, direction)
    visible = visible_aoe_cells(state.grid, origin, template)
    max_targets = None
    for eff in spell.effects or []:
        if "max_targets" in eff:
            max_targets = eff["max_targets"]
            break

    result: list[CreatureState] = []
    for creature in state.all_living():
        if creature.position not in visible:
            continue
        is_self = creature.id == actor.id
        is_ally = bool(actor.team and creature.team == actor.team)
        if is_self:
            if aoe_excludes_caster(spell):
                continue
            if is_damage_spell(spell):
                result.append(creature)
            continue
        if is_ally:
            if not getattr(spell, "aoe_affects_allies", True):
                continue
        else:
            if not getattr(spell, "aoe_affects_enemies", True):
                continue
        result.append(creature)
        if max_targets and len(result) >= max_targets:
            break
    return result


def count_enemies_in_aoe(
    state: CombatState,
    actor: CreatureState,
    spell: Spell,
    origin: tuple[int, int],
    direction: tuple[int, int] | None = None,
) -> int:
    enemies = state.attackable_enemies_of(actor)
    enemy_ids = {e.id for e in enemies}
    targets = gather_aoe_creature_targets(state, actor, spell, origin, direction)
    return sum(1 for t in targets if t.id in enemy_ids)


def find_best_aoe_placement(
    state: CombatState,
    actor: CreatureState,
    spell: Spell,
    must_hit: list[CreatureState],
    caster_position: tuple[int, int] | None = None,
    avoid_allies: bool = True,
) -> tuple[tuple[int, int], tuple[int, int]] | None:
    """Find origin + direction in LOS/range; optionally reject ally-hitting damage placements."""
    if not spell.aoe_type or not spell.aoe_size_ft:
        return None
    caster_pos = caster_position or actor.position
    must_hit_ids = {c.id for c in must_hit}
    enemies = state.attackable_enemies_of(actor)
    enemy_ids = {e.id for e in enemies}

    best: tuple[tuple[int, int], tuple[int, int]] | None = None
    best_score = -1

    for origin in _origin_candidates(state, actor, spell, caster_pos, enemies):
        for direction in _directions_for_placement(spell, caster_pos, origin, must_hit):
            if avoid_allies and placement_hits_friendlies(state, actor, spell, origin, direction):
                continue
            hits = gather_aoe_creature_targets(state, actor, spell, origin, direction)
            hit_ids = {c.id for c in hits}
            if must_hit_ids and not must_hit_ids.intersection(hit_ids):
                continue
            score = sum(1 for c in hits if c.id in enemy_ids)
            if score > best_score:
                best_score = score
                best = (origin, direction)
    return best


def find_best_aoe_origin(
    state: CombatState,
    actor: CreatureState,
    spell: Spell,
    must_hit: list[CreatureState],
    caster_position: tuple[int, int] | None = None,
    avoid_allies: bool = True,
) -> tuple[int, int] | None:
    """Thin wrapper returning only the origin from find_best_aoe_placement."""
    placement = find_best_aoe_placement(
        state, actor, spell, must_hit, caster_position, avoid_allies,
    )
    return placement[0] if placement else None


def has_spell_los(
    grid: GridMap,
    actor_pos: tuple[int, int],
    spell: Spell,
    target_pos: tuple[int, int] | None,
    origin: tuple[int, int] | None,
) -> bool:
    """True if caster has line of sight to cast (target or AoE origin)."""
    range_type = getattr(spell, "range_type", None)
    if range_type == "self":
        return True
    if range_type == "touch":
        return grid.adjacent(actor_pos, target_pos) if target_pos else False
    if range_type == "ranged":
        check = origin if spell.aoe_type and origin else target_pos
        if check is None:
            return False
        return grid.has_line_of_sight(actor_pos, check)
    return True


def within_spell_range(
    grid: GridMap,
    actor_pos: tuple[int, int],
    spell: Spell,
    target_pos: tuple[int, int] | None,
    origin: tuple[int, int] | None,
) -> bool:
    range_type = getattr(spell, "range_type", None)
    range_ft = getattr(spell, "range_ft", None)
    if range_type != "ranged" or not range_ft:
        return True
    range_cells = range_ft // 5
    check = origin if spell.aoe_type and origin else target_pos
    if check is None:
        return False
    return grid.distance(actor_pos, check) <= range_cells


def can_cast_spell_at(
    state: CombatState,
    actor: CreatureState,
    spell: Spell,
    target_id: int | None,
    action: dict | None = None,
    *,
    caster_position: tuple[int, int] | None = None,
    avoid_allies: bool = False,
) -> bool:
    """True when the caster could resolve this spell without LOS/range block."""
    pos = caster_position or actor.position
    action_payload = action or {}

    if spell.aoe_type:
        if action_payload.get("aoe_origin") and len(action_payload["aoe_origin"]) == 2:
            origin = (int(action_payload["aoe_origin"][0]), int(action_payload["aoe_origin"][1]))
        elif getattr(spell, "range_type", None) == "self":
            origin = pos
        else:
            origin = spell_origin_from_action(state, actor, spell, target_id, action_payload)
        if not has_spell_los(state.grid, pos, spell, None, origin):
            return False
        if not within_spell_range(state.grid, pos, spell, None, origin):
            return False
        if target_id:
            target = state.get_by_id(target_id)
            if target and avoid_allies and is_damage_spell(spell):
                return find_best_aoe_placement(
                    state, actor, spell, [target],
                    caster_position=pos, avoid_allies=True,
                ) is not None
        return True

    range_type = getattr(spell, "range_type", None)
    if range_type == "ranged" and target_id:
        target = state.get_by_id(target_id)
        if not target:
            return False
        return (
            has_spell_los(state.grid, pos, spell, target.position, None)
            and within_spell_range(state.grid, pos, spell, target.position, None)
        )
    if range_type == "touch" and target_id:
        target = state.get_by_id(target_id)
        return bool(target and state.grid.adjacent(pos, target.position))
    return True


def cells_with_spell_los(
    state: CombatState,
    actor: CreatureState,
    spell: Spell,
    target: CreatureState,
    *,
    avoid_allies: bool = False,
) -> list[tuple[int, int]]:
    """Reachable cells (including current) from which the spell can be cast at target."""
    grid = state.grid
    occupied = {c.position for c in state.all_living() if c.id != actor.id}
    reachable = grid.reachable_cells(actor.position, actor.movement_remaining, occupied=occupied)
    candidates = [actor.position, *reachable.keys()]
    valid: list[tuple[int, int]] = []
    seen: set[tuple[int, int]] = set()
    for cell in candidates:
        if cell in seen:
            continue
        seen.add(cell)
        if can_cast_spell_at(
            state, actor, spell, target.id,
            caster_position=cell, avoid_allies=avoid_allies,
        ):
            valid.append(cell)
    return valid


def _nearest_los_goal_cell(
    state: CombatState,
    actor: CreatureState,
    spell: Spell,
    target: CreatureState,
    *,
    avoid_allies: bool = False,
    max_rounds: int = 3,
) -> tuple[int, int] | None:
    """Nearest cell within a few rounds' travel from which the spell is castable."""
    grid = state.grid
    occupied = {c.position for c in state.all_living() if c.id != actor.id}
    max_move = float(actor.movement_remaining or actor.speed) * max_rounds
    reachable = grid.reachable_cells(actor.position, max_move, occupied=occupied)

    best: tuple[int, int] | None = None
    best_cost = float("inf")
    for cell, cost in reachable.items():
        if cell == actor.position:
            continue
        if can_cast_spell_at(
            state, actor, spell, target.id,
            caster_position=cell, avoid_allies=avoid_allies,
        ) and cost < best_cost:
            best_cost = cost
            best = cell
    return best


def best_move_toward_spell_los(
    state: CombatState,
    actor: CreatureState,
    spell: Spell,
    target: CreatureState,
    *,
    avoid_allies: bool = False,
    max_rounds: int = 3,
) -> tuple[tuple[int, int], tuple[int, int]] | None:
    """First step this turn and goal cell toward a future LOS cast position."""
    goal = _nearest_los_goal_cell(
        state, actor, spell, target, avoid_allies=avoid_allies, max_rounds=max_rounds,
    )
    if goal is None or goal == actor.position:
        return None

    grid = state.grid
    occupied = {c.position for c in state.all_living() if c.id != actor.id}
    path = grid.find_path(actor.position, goal, occupied=occupied)
    if len(path) < 2:
        return None

    reachable = grid.reachable_cells(actor.position, actor.movement_remaining, occupied=occupied)
    for step in path[1:]:
        if step in reachable:
            return step, goal
    return None
