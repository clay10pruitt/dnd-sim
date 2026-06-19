"""
Tactical AI: priority-driven, survivability-aware combat decisions.

Difficulty 3 (Tactical):
  - Survivability metric adjusts aggression: low HP → prefer ranged, very low → flee
  - Target priority: finish near-dead enemies first, then closest/lowest-HP
  - Wall-aware movement via _choose_move (BaseAI): candidate pool with bypass discovery
  - Proactive flanking: flanking cells injected as extra candidates into _choose_move

Difficulty 4 (Legendary):
  - All of difficulty 3 plus:
  - Threat protection: intercept enemies adjacent to critically injured allies
  - Focus fire: coordinate on the same target allied creatures are already engaging
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from engine.ai.base import BaseAI
from engine.ai.simple import _choose_attack, _choose_bonus_action

if TYPE_CHECKING:
    from engine.combat import CombatState, CreatureState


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

    # ------------------------------------------------------------------
    # Target selection (overrides BaseAI._pick_target)
    # ------------------------------------------------------------------

    def _pick_target(
        self,
        actor: "CreatureState",
        state: "CombatState",
    ) -> "CreatureState":
        """Delegate to the full tactical target priority logic."""
        enemies = state.living_enemies_of(actor)
        allies = state.living_allies_of(actor)
        return self._select_target(actor, enemies, allies, state)

    # ------------------------------------------------------------------
    # Main turn logic
    # ------------------------------------------------------------------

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
        survivability = self._compute_survivability(actor, allies_and_self)

        # --- Flee when critically low ---
        if survivability < 0.3:
            flee = self._try_flee(actor, state, enemies)
            if flee:
                return flee

        prefer_ranged = survivability < 0.6

        # --- Target ---
        target = self._refresh_target(actor, state)
        if target is None:
            return [{"type": "skip"}]

        # --- Move ---
        grid = state.grid
        is_adjacent = grid.adjacent(actor.position, target.position)
        if not is_adjacent:
            flank_candidates = self._get_flank_candidates(actor, target, allies, state)
            move = self._choose_move(actor, target, state, extra_candidates=flank_candidates)
            if move:
                actions.append(move)

        # --- Attack ---
        is_adjacent = grid.adjacent(actor.position, target.position)
        has_los = grid.has_line_of_sight(actor.position, target.position)

        if is_adjacent or has_los:
            # Pass adjacent=False when prefer_ranged so the weapon chooser
            # selects a ranged weapon if one exists.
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
    # Target selection priority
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
    # Flanking candidates (injected into _choose_move as extra_candidates)
    # ------------------------------------------------------------------

    def _get_flank_candidates(
        self,
        actor: "CreatureState",
        target: "CreatureState",
        allies: list["CreatureState"],
        state: "CombatState",
    ) -> list[tuple[tuple[int, int], float]]:
        """
        Return reachable flanking cells as (cell, cost) pairs for injection into
        _choose_move.  Only computed at difficulty 3+ when allies are engaging.
        """
        if self.difficulty < 3 or not allies:
            return []

        grid = state.grid
        occupied = {c.position for c in state.all_living() if c.id != actor.id}
        reachable = grid.reachable_cells(actor.position, actor.movement_remaining, occupied=occupied)

        engaging = [
            a for a in allies
            if grid.distance(a.position, target.position) <= _FLANK_RADIUS
        ]
        if not engaging:
            return []

        avg_x = sum(a.position[0] for a in engaging) / len(engaging)
        avg_y = sum(a.position[1] for a in engaging) / len(engaging)

        return [
            ((nx, ny), reachable[(nx, ny)])
            for nx, ny, _ in grid.neighbors(*target.position)
            if (nx, ny) in reachable
            and _is_flanking_cell((nx, ny), target.position, (avg_x, avg_y))
        ]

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
