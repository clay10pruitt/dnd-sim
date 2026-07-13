"""
Abstract AI interface.  All AI strategies implement decide_turn().

BaseAI also provides shared helpers used by every subclass:

  _compute_survivability  — 0–1 score combining personal HP ratio and relative
                             team HP ratio (lower = closer to death)
  _pick_target            — default target selection (closest, tie-break lowest HP);
                             SimpleAI uses this via _refresh_target
  _refresh_target         — evaluate per-turn target-switch conditions in priority
                             order and update actor.target_id; TacticalAI overrides
                             with threat-score argmax
  _has_ranged_attack      — True when the creature has a usable ranged attack
  _optimal_ranged_range   — weapon's normal range in cells (default 12 = 60 ft)
  _choose_move            — candidate-pool + weighted-random movement decision
"""
from __future__ import annotations

import random
from abc import ABC, abstractmethod
from statistics import mean
from typing import TYPE_CHECKING, Any

from engine import conditions

if TYPE_CHECKING:
    from engine.actions.base import Action
    from engine.combat import CombatState, CreatureState


class BaseAI(ABC):
    @abstractmethod
    def decide_turn(
        self,
        actor: CreatureState,
        state: CombatState,
    ) -> list[Action]:
        """
        Given the current actor and full combat state, return an ordered list
        of Action objects to execute this turn.

        Returning an empty list means the creature passes its turn.
        """
        ...

    # ------------------------------------------------------------------
    # Survivability
    # ------------------------------------------------------------------

    @staticmethod
    def _compute_survivability(
        actor: CreatureState,
        allies_and_self: list[CreatureState],
    ) -> float:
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

    # ------------------------------------------------------------------
    # Target management
    # ------------------------------------------------------------------

    def _pick_target(
        self,
        actor: CreatureState,
        state: CombatState,
    ) -> CreatureState:
        """
        Default target selection: closest enemy, tie-break by lowest HP.
        Subclasses override this for smarter priority (e.g. finish near-dead,
        focus fire, threat protection).
        """
        enemies = state.enemies_of(actor)
        grid = state.grid
        return min(enemies, key=lambda e: (grid.distance(actor.position, e.position), e.current_hp))

    def _refresh_target(
        self,
        actor: CreatureState,
        state: CombatState,
    ) -> CreatureState | None:
        """
        Evaluate target-switch conditions in priority order, update
        actor.target_id, and return the chosen target.
        Returns None if no living enemies remain.

        Priority:
          1. Adjacent wounded  — adjacent enemy below 50% HP (easiest kill)
          2. Last attacker     — whoever last hit this creature (reactive aggression)
          3. Keep current      — persisted target_id target is still alive
          4. Pick new          — current target dead/unset; delegate to _pick_target
        """
        enemies = state.enemies_of(actor)
        if not enemies:
            return None

        grid = state.grid

        # 1. Adjacent wounded enemy
        adjacent_wounded = [
            e for e in enemies
            if grid.adjacent(actor.position, e.position) and e.current_hp < e.max_hp * 0.5
        ]
        if adjacent_wounded:
            target = min(adjacent_wounded, key=lambda e: e.current_hp)
            actor.target_id = target.id
            return target

        # 2. Reactive aggression: last creature that hit us
        if actor.last_attacker_id is not None:
            attacker = state.get_by_id(actor.last_attacker_id)
            if attacker and not attacker.is_dead:
                actor.target_id = attacker.id
                return attacker

        # 3. Keep the persisted target if still alive
        if actor.target_id is not None:
            current = state.get_by_id(actor.target_id)
            if current and not current.is_dead:
                return current

        # 4. Pick a new target
        target = self._pick_target(actor, state)
        actor.target_id = target.id
        return target

    # ------------------------------------------------------------------
    # Ranged-weapon helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _has_ranged_attack(actor: CreatureState) -> bool:
        """True if the creature has at least one usable ranged attack."""
        from engine.ai.monster_actions import is_save_action

        if actor.creature_type == "monster" and actor.raw.actions:
            return any(
                a.get("range", "5ft") != "5ft"
                for a in actor.raw.actions
                if is_save_action(a)
                or a.get("attack_bonus") is not None
                or a.get("damage_dice")
            )
        if actor.creature_type == "pc" and actor.raw.equipment:
            return any(
                item.get("ranged", False)
                for item in actor.raw.equipment
                if item.get("type") == "weapon" and item.get("equipped")
            )
        return False

    def _movement_provokes_oa(
        self,
        actor: CreatureState,
        from_pos: tuple[int, int],
        to_pos: tuple[int, int],
        state: CombatState,
    ) -> bool:
        """True if walking from from_pos to to_pos would leave an enemy's reach."""
        if actor.disengaged:
            return False
        grid = state.grid
        occupied = {c.position for c in state.all_living() if c.id != actor.id}
        path = grid.find_path(from_pos, to_pos, occupied=occupied)
        if not path:
            path = [from_pos, to_pos]

        prev = from_pos
        for step in path[1:]:
            for enemy in state.enemies_of(actor, include_downed=True):
                if enemy.reaction_used or enemy.is_dead:
                    continue
                if any(c in enemy.conditions for c in ["incapacitated", "paralyzed"]):
                    continue
                was_adjacent = grid.adjacent(prev, enemy.position)
                will_be_adjacent = grid.adjacent(step, enemy.position)
                if was_adjacent and not will_be_adjacent:
                    return True
            prev = step
        return False

    @staticmethod
    def _try_disengage_ba(actor: CreatureState) -> Any:
        """Return a bonus-action disengage Action if the creature has Nimble Escape or Cunning Action."""
        from engine.actions.bonus import CunningAction, DisengageBAAction
        from engine.ai.simple import _action_available

        for ba in actor.raw.bonus_actions or []:
            if not _action_available(ba, actor):
                continue
            name = ba.get("name", "").lower()
            if "nimble escape" in name:
                return DisengageBAAction(action=ba)
            if "cunning action" in name and "disengage" in ba.get("subtypes", []):
                return CunningAction(choice="disengage")
        return None

    def _maybe_prepend_disengage_ba(
        self,
        actions: list[Any],
        actor: CreatureState,
        state: CombatState,
    ) -> list[Any]:
        """Prepend a disengage BA before the first move that would provoke opportunity attacks."""
        from engine.actions.move import MoveAction

        if actor.bonus_action_used:
            return actions
        for i, action in enumerate(actions):
            # Support both MoveAction objects (new path) and move dicts (legacy)
            if isinstance(action, MoveAction):
                dest = action.destination
            elif isinstance(action, dict) and action.get("type") == "move":
                dest = tuple(action["destination"])
            else:
                continue
            if not self._movement_provokes_oa(actor, actor.position, dest, state):
                continue
            ba = self._try_disengage_ba(actor)
            if ba:
                return actions[:i] + [ba] + actions[i:]
        return actions

    @staticmethod
    def _optimal_ranged_range(actor: CreatureState) -> float:
        """
        Return the weapon's normal range in cells (default 12 = 60 ft).
        Tries to read range_normal (feet) from the equipped ranged weapon or
        monster action range string.
        """
        if actor.creature_type == "pc" and actor.raw.equipment:
            for item in actor.raw.equipment:
                if item.get("type") == "weapon" and item.get("equipped") and item.get("ranged"):
                    feet = item.get("range_normal", 60)
                    return float(feet) / 5.0
        if actor.creature_type == "monster" and actor.raw.actions:
            for action in actor.raw.actions:
                r = action.get("range", "5ft")
                if r != "5ft":
                    try:
                        feet = int(r.replace("ft", "").split("/")[0])
                        return float(feet) / 5.0
                    except (ValueError, AttributeError):
                        pass
        return 12.0  # 60 ft default

    # ------------------------------------------------------------------
    # Movement
    # ------------------------------------------------------------------

    def _choose_move(
        self,
        actor: CreatureState,
        target: CreatureState,
        state: CombatState,
        *,
        extra_candidates: list[tuple[tuple[int, int], float]] | None = None,
    ) -> dict[str, Any] | None:
        """
        Build a pool of valid destination cells and return one drawn via
        weighted random sampling.

        Pool sources
        ------------
        Direct     — every cell adjacent to the target that is reachable this turn
        Guide A    — all reachable steps along A*(start→target, occupied=∅)
                     Finds the theoretically ideal route; ignores ally blocking
        Guide B    — all reachable steps along A*(start→target, occupied=allies)
                     Respects ally positions; discovers bypass routes (e.g. around
                     a clogged hallway via difficult-terrain edge rows) that Guide A
                     never suggests
        Dijkstra-5 — top-5 reachable cells by smallest walkable dist to target

        Extra candidates (e.g. TacticalAI flanking cells) are merged in.

        Weighting
        ---------
        • Charge  (survivability ≥ 0.35, melee) : w = 1 / (dist_to_target + 0.5)
        • Ranged  (has ranged weapon, not adjacent): w = 1 / (|dist − opt_range| + 0.5)
        • Flee    (survivability < 0.35, no ranged): w = min distance from all enemies

        Multiple creatures independently sample their own pool each turn, so they
        scatter to different cells rather than all converging on the same entrance.
        """
        grid = state.grid
        occupied = {c.position for c in state.all_living() if c.id != actor.id}
        reachable = grid.reachable_cells(actor.position, actor.movement_remaining, occupied=occupied)
        reachable = {
            cell: cost
            for cell, cost in reachable.items()
            if conditions.movement_allowed(actor, cell, state)
        }

        if not reachable:
            return None

        # Wall-aware walkable distance from target (ignores creature occupancy).
        dist_from_target = grid.reachable_cells(target.position, max_movement=1000, occupied=set())

        pool: dict[tuple[int, int], float] = {}  # cell → movement cost to reach it

        def _add(cell: tuple[int, int]) -> None:
            if cell in reachable and cell != actor.position:
                cost = reachable[cell]
                if cell not in pool or cost < pool[cell]:
                    pool[cell] = cost

        # --- Direct: all reachable cells adjacent to target ---
        for nx, ny, _ in grid.neighbors(*target.position):
            _add((nx, ny))

        # --- Guide A: A* ignoring ally occupancy (finds ideal route) ---
        guide_a = grid.find_path(actor.position, target.position, occupied=set())
        if guide_a and len(guide_a) > 1:
            for step in guide_a[1:]:
                _add(step)

        # --- Guide B: A* respecting ally occupancy (bypass route discovery) ---
        guide_b = grid.find_path(actor.position, target.position, occupied=occupied)
        if guide_b and len(guide_b) > 1:
            for step in guide_b[1:]:
                _add(step)

        # --- Dijkstra top-5: closest reachable cells by walkable dist to target ---
        sorted_by_dist = sorted(
            (c for c in reachable if c != actor.position),
            key=lambda c: dist_from_target.get(c, float("inf")),
        )
        for cell in sorted_by_dist[:5]:
            _add(cell)

        # --- Extra candidates injected by subclasses (e.g. flanking) ---
        if extra_candidates:
            for cell, _ in extra_candidates:
                _add(cell)

        # --- Survivability-based candidates ---
        allies_and_self = state.living_allies_of(actor) + [actor]
        survivability = self._compute_survivability(actor, allies_and_self)
        has_ranged = self._has_ranged_attack(actor)
        is_adjacent_to_target = grid.adjacent(actor.position, target.position)
        enemies = state.enemies_of(actor)

        if has_ranged and not is_adjacent_to_target:
            # In-range candidates: reachable, within weapon range, not adjacent, has LOS
            optimal_range = self._optimal_ranged_range(actor)
            for cell in list(reachable):
                if cell == actor.position:
                    continue
                d = dist_from_target.get(cell, float("inf"))
                if 1 < d <= optimal_range and grid.has_line_of_sight(cell, target.position):
                    _add(cell)
        elif survivability < 0.35 and enemies:
            # Flee candidates: top-5 reachable cells farthest from all enemies
            flee_sorted = sorted(
                (c for c in reachable if c != actor.position),
                key=lambda c: -min(grid.distance(c, e.position) for e in enemies),
            )
            for cell in flee_sorted[:5]:
                _add(cell)

        if not pool:
            return None

        # --- Compute weights and draw ---
        cells = list(pool.items())
        has_ranged_active = has_ranged and not is_adjacent_to_target
        is_flee = survivability < 0.35 and not has_ranged

        weights: list[float] = []
        for cell, _ in cells:
            d = dist_from_target.get(cell, float("inf"))
            if has_ranged_active:
                optimal_range = self._optimal_ranged_range(actor)
                w = 1.0 / (abs(d - optimal_range) + 0.5)
            elif is_flee:
                if enemies:
                    min_enemy_d = min(grid.distance(cell, e.position) for e in enemies)
                    # Prefer cells that break LOS from enemies with ranged attacks.
                    # Each ranged enemy whose LOS to this cell is blocked adds +1 to
                    # cover_count, multiplying the base flee weight.
                    ranged_enemies = [e for e in enemies if self._has_ranged_attack(e)]
                    los_count = sum(
                        1 for e in ranged_enemies
                        if grid.has_line_of_sight(cell, e.position)
                    )
                    cover_count = len(ranged_enemies) - los_count
                    cover_factor = 1.0 + cover_count
                    w = (float(min_enemy_d) + 0.1) * cover_factor
                else:
                    w = 1.0
            else:
                w = 1.0 / (d + 0.5)
            weights.append(max(w, 1e-6))

        total = sum(weights)
        r = random.random() * total
        cumulative = 0.0
        dest, cost = cells[-1]
        for (cell, c), w in zip(cells, weights):
            cumulative += w
            if r <= cumulative:
                dest, cost = cell, c
                break

        from engine.actions.move import MoveAction
        return MoveAction(destination=dest, cost=cost)

    def _try_flee(
        self,
        actor: CreatureState,
        state: CombatState,
        enemies: list[CreatureState],
    ) -> list[Any] | None:
        from engine.actions.move import MoveAction
        from engine.actions.standard import DisengageAction

        if not enemies:
            return None
        grid = state.grid
        occupied = {c.position for c in state.all_living() if c.id != actor.id}
        reachable = grid.reachable_cells(actor.position, actor.movement_remaining, occupied=occupied)
        reachable = {
            cell: cost
            for cell, cost in reachable.items()
            if conditions.movement_allowed(actor, cell, state)
        }
        if not reachable:
            return None
        best = max(
            reachable.keys(),
            key=lambda c: min(grid.distance(c, e.position) for e in enemies),
            default=None,
        )
        if best and best != actor.position:
            actions: list[Any] = []
            if self._movement_provokes_oa(actor, actor.position, best, state):
                actions.append(DisengageAction())
            actions.append(MoveAction(destination=best, cost=reachable[best]))
            return actions
        return None

    def _try_forced_flee(
        self,
        actor: CreatureState,
        state: CombatState,
    ) -> list[Any] | None:
        flee_sources: list[CreatureState] = []
        for cond in actor.conditions:
            defn = conditions.CONDITION_DEFS.get(cond)
            if defn is None or defn.forced_movement != "flee_source":
                continue
            source_id = conditions.condition_source_id(actor, cond)
            if source_id is None:
                continue
            source = state.get_by_id(source_id)
            if source is not None and not source.is_dead:
                flee_sources.append(source)
        if not flee_sources:
            return None
        return self._try_flee(actor, state, flee_sources)
