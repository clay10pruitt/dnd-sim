"""
Tactical AI: priority-driven, survivability-aware combat decisions.

Difficulty 3 (Tactical):
  - Survivability metric adjusts aggression: low HP → prefer ranged, very low → flee
  - Target priority: finish near-dead enemies first, then closest/lowest-HP
  - Wall-aware movement: A* guide path routes around obstacles when gap is clogged
  - Proactive flanking: approach from the side opposite engaging allies (within 4 cells)

Difficulty 4 (Legendary):
  - All of difficulty 3 plus:
  - Threat protection: intercept enemies adjacent to critically injured allies
  - Focus fire: coordinate on the same target allied creatures are already engaging
"""
from __future__ import annotations

from statistics import mean
from typing import TYPE_CHECKING, Any

from engine.ai.base import BaseAI
from engine.ai.simple import _choose_attack, _choose_bonus_action

if TYPE_CHECKING:
    from engine.combat import CombatState, CreatureState


# ---------------------------------------------------------------------------
# Survivability metric
# ---------------------------------------------------------------------------

def _compute_survivability(actor: "CreatureState", allies_and_self: list["CreatureState"]) -> float:
    """
    Score from 0.0 (near death) to 1.0 (full health).

    Combines:
      - personal HP ratio (weight 0.7): how much of own HP remains
      - relative HP ratio (weight 0.3): own HP vs. average team max HP
        (creatures with lower base HP are effectively fragile even at full health)
    """
    hp_ratio = actor.current_hp / actor.max_hp
    avg_team_max = mean(a.max_hp for a in allies_and_self) if allies_and_self else actor.max_hp
    relative = min(actor.current_hp / avg_team_max, 1.0)
    return 0.7 * hp_ratio + 0.3 * relative


# ---------------------------------------------------------------------------
# Expected damage estimate (used for kill-priority check)
# ---------------------------------------------------------------------------

def _expected_damage(actor: "CreatureState") -> float:
    """Average damage per attack — used to judge whether a near-dead enemy can be finished."""
    def _dice_avg(dice_str: str) -> float:
        try:
            if "d" in dice_str:
                n_str, rest = dice_str.split("d", 1)
                n = int(n_str) if n_str.strip() else 1
                s = int(rest.split("+")[0].split("-")[0].strip())
                return n * (s + 1) / 2.0
        except (ValueError, IndexError, AttributeError):
            pass
        return 0.0

    if actor.creature_type == "monster" and actor.raw.actions:
        for action in actor.raw.actions:
            dmg = _dice_avg(action.get("damage_dice", ""))
            if dmg > 0:
                return dmg

    if actor.creature_type == "pc" and actor.raw.equipment:
        for item in actor.raw.equipment:
            if item.get("type") == "weapon" and item.get("equipped"):
                dmg = _dice_avg(item.get("damage_dice", ""))
                if dmg > 0:
                    return dmg

    return 4.0  # fallback: unarmed-strike level


# ---------------------------------------------------------------------------
# Flanking geometry
# ---------------------------------------------------------------------------

# Allies within this many cells of the target are considered "engaging" it
# for proactive flanking purposes.
_FLANK_RADIUS = 4


def _is_flanking_cell(
    cell: tuple[int, int],
    enemy_pos: tuple[int, int],
    ally_ref: tuple[float, float] | tuple[int, int],
) -> bool:
    """
    True when `cell` and `ally_ref` are on roughly opposite sides of `enemy_pos`.

    Computed via dot product of the two direction vectors from enemy outward —
    a negative dot product means the vectors point in opposite directions.

    `ally_ref` may be a float tuple (e.g. a centroid of several allies) or an
    integer position; both are handled correctly.
    """
    dx1 = cell[0] - enemy_pos[0]
    dy1 = cell[1] - enemy_pos[1]
    dx2 = ally_ref[0] - enemy_pos[0]
    dy2 = ally_ref[1] - enemy_pos[1]
    return (dx1 * dx2 + dy1 * dy2) < 0


# ---------------------------------------------------------------------------
# TacticalAI
# ---------------------------------------------------------------------------

class TacticalAI(BaseAI):
    """
    Difficulty-aware tactical AI.

    Thresholds (survivability score):
      >= 0.6  full aggression: rush in, melee preferred
      0.3–0.6 guarded: prefer ranged, avoid charging
      < 0.3   desperate: disengage and flee
    """

    def __init__(self, difficulty: int = 3) -> None:
        self.difficulty = difficulty

    def decide_turn(
        self,
        actor: "CreatureState",
        state: "CombatState",
    ) -> list[dict[str, Any]]:
        actions: list[dict[str, Any]] = []
        enemies = state.living_enemies_of(actor)
        allies = state.living_allies_of(actor)

        if not enemies:
            return [{"type": "skip"}]

        allies_and_self = allies + [actor]
        survivability = _compute_survivability(actor, allies_and_self)

        # --- Flee when critically low ---
        if survivability < 0.3:
            flee = self._try_flee(actor, state, enemies)
            if flee:
                return flee

        prefer_ranged = survivability < 0.6

        # --- Select priority target ---
        target = self._select_target(actor, enemies, allies, state)

        # --- Move ---
        grid = state.grid
        is_adjacent = grid.adjacent(actor.position, target.position)
        if not is_adjacent:
            move = self._select_move(actor, target, allies, state, prefer_ranged)
            if move:
                actions.append(move)

        # --- Attack ---
        # Re-check adjacency after any planned move (the engine applies moves
        # before subsequent actions, so we check current position here for
        # the attack-type selection heuristic; the engine re-validates range).
        is_adjacent = grid.adjacent(actor.position, target.position)
        has_los = grid.has_line_of_sight(actor.position, target.position)

        if is_adjacent or has_los:
            # When prefer_ranged, pass adjacent=False so the weapon chooser
            # prefers a ranged weapon. If none exists, it falls back to melee.
            attack_adjacent = is_adjacent and not prefer_ranged
            attack = _choose_attack(actor, adjacent=attack_adjacent)
            if attack:
                actions.append({
                    "type": "attack",
                    "target_id": target.id,
                    "attack": attack,
                })

        # --- Bonus action ---
        ba = _choose_bonus_action(actor)
        if ba:
            actions.append({
                "type": "bonus_action",
                "action": ba,
                "target_id": target.id,
            })

        return actions if actions else [{"type": "skip"}]

    # ------------------------------------------------------------------
    # Target selection
    # ------------------------------------------------------------------

    def _select_target(
        self,
        actor: "CreatureState",
        enemies: list["CreatureState"],
        allies: list["CreatureState"],
        state: "CombatState",
    ) -> "CreatureState":
        grid = state.grid
        expected_dmg = _expected_damage(actor)

        # Priority 1: finish off near-dead enemies (≤25% HP and within expected damage range).
        # The 1.5× buffer accounts for higher-than-average damage rolls.
        near_dead = [
            e for e in enemies
            if e.current_hp / e.max_hp <= 0.25 and e.current_hp <= expected_dmg * 1.5
        ]
        if near_dead:
            return min(
                near_dead,
                key=lambda e: (e.current_hp, grid.distance(actor.position, e.position)),
            )

        # Difficulty 4 only — protect a critically injured ally by targeting the
        # closest threat adjacent to them.
        if self.difficulty >= 4 and allies:
            critical_allies = [a for a in allies if a.current_hp / a.max_hp <= 0.25]
            if critical_allies:
                threatening = [
                    e for e in enemies
                    if any(grid.adjacent(e.position, ca.position) for ca in critical_allies)
                ]
                if threatening:
                    return min(
                        threatening,
                        key=lambda e: grid.distance(actor.position, e.position),
                    )

        # Difficulty 4 only — focus fire: join the fight on an enemy an ally
        # is already engaging (adjacent to).
        if self.difficulty >= 4 and allies:
            being_attacked = {
                e.id: e
                for e in enemies
                if any(grid.adjacent(a.position, e.position) for a in allies)
            }
            if being_attacked:
                return min(
                    being_attacked.values(),
                    key=lambda e: (e.current_hp, grid.distance(actor.position, e.position)),
                )

        # Default: closest enemy, tie-break lowest HP.
        return min(enemies, key=lambda e: (grid.distance(actor.position, e.position), e.current_hp))

    # ------------------------------------------------------------------
    # Movement selection
    # ------------------------------------------------------------------

    def _select_move(
        self,
        actor: "CreatureState",
        target: "CreatureState",
        allies: list["CreatureState"],
        state: "CombatState",
        prefer_ranged: bool,
    ) -> dict[str, Any] | None:
        grid = state.grid
        occupied = {c.position for c in state.all_living() if c.id != actor.id}
        reachable = grid.reachable_cells(
            actor.position, actor.movement_remaining, occupied=occupied
        )
        if not reachable:
            return None

        # --- Guarded: maintain ranged distance (ideal ~3 cells from target) ---
        if prefer_ranged:
            current_dist = grid.distance(actor.position, target.position)
            if current_dist <= 1:
                # Back away from the enemy
                best = max(
                    reachable.keys(),
                    key=lambda c: (grid.distance(c, target.position), -reachable[c]),
                    default=None,
                )
            else:
                # Already at range — move to ideal ranged spot (~3 cells away)
                best = min(
                    reachable.keys(),
                    key=lambda c: abs(grid.distance(c, target.position) - 3),
                    default=None,
                )
            if best and best != actor.position:
                return {"type": "move", "destination": best, "cost": reachable[best]}
            return None

        # --- Difficulty 3+: proactive flanking ---
        # Consider any ally within FLANK_RADIUS cells as "engaging" the target.
        # Use the centroid of those allies as the reference approach direction and
        # approach from the opposite side — even before anyone is adjacent.
        if self.difficulty >= 3 and allies:
            engaging = [
                a for a in allies
                if grid.distance(a.position, target.position) <= _FLANK_RADIUS
            ]
            if engaging:
                avg_x = sum(a.position[0] for a in engaging) / len(engaging)
                avg_y = sum(a.position[1] for a in engaging) / len(engaging)
                flank_cells = [
                    (nx, ny)
                    for nx, ny, _ in grid.neighbors(*target.position)
                    if (nx, ny) in reachable
                    and _is_flanking_cell((nx, ny), target.position, (avg_x, avg_y))
                ]
                if flank_cells:
                    best = min(flank_cells, key=lambda c: reachable[c])
                    return {"type": "move", "destination": best, "cost": reachable[best]}

        # --- Standard: best adjacent cell to target ---
        best_dest: tuple[int, int] | None = None
        best_cost = float("inf")
        for nx, ny, _ in grid.neighbors(*target.position):
            cell = (nx, ny)
            if cell in reachable and reachable[cell] < best_cost:
                best_dest = cell
                best_cost = reachable[cell]

        # Fallback: no adjacent cell reachable this turn (e.g. hallway clogged).
        # Use a wall-aware A* path (ignoring creature occupancy) to find the true
        # route, then follow it as far as the movement budget allows.
        if best_dest is None and reachable:
            guide = grid.find_path(actor.position, target.position, occupied=set())
            if guide and len(guide) > 1:
                for step in reversed(guide[1:]):
                    if step in reachable:
                        best_dest = step
                        best_cost = reachable[step]
                        break
            # Last resort: wall-aware reverse Dijkstra from target (ignoring creature occupancy)
            if best_dest is None:
                dist_from_target = grid.reachable_cells(
                    target.position, max_movement=1000, occupied=set()
                )
                best_dest = min(
                    reachable, key=lambda c: dist_from_target.get(c, float("inf"))
                )
                best_cost = reachable[best_dest]

        if best_dest and best_dest != actor.position:
            return {"type": "move", "destination": best_dest, "cost": best_cost}
        return None

    # ------------------------------------------------------------------
    # Flee
    # ------------------------------------------------------------------

    def _try_flee(
        self,
        actor: "CreatureState",
        state: "CombatState",
        enemies: list["CreatureState"],
    ) -> list[dict[str, Any]] | None:
        grid = state.grid
        occupied = {c.position for c in state.all_living() if c.id != actor.id}
        reachable = grid.reachable_cells(
            actor.position, actor.movement_remaining, occupied=occupied
        )
        if not reachable:
            return None

        best = max(
            reachable.keys(),
            key=lambda c: min(grid.distance(c, e.position) for e in enemies),
            default=None,
        )
        if best and best != actor.position:
            return [
                {"type": "disengage"},
                {"type": "move", "destination": best, "cost": reachable[best]},
            ]
        return None
