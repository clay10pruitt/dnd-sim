"""
Tactical AI: full 5E action economy with survivability-aware positioning.

Combines spell/feature/multiattack decision-making (formerly Full5eAI) with
flanking movement and threat-based target selection.

Turn order:
  1. Flee          — survivability < 0.3, disengage and run
  2. Heal           — healing spell on most-wounded ally (below 50% HP)
  3. Control spell  — AoE control when 2+ enemies present
  4. Resolve target — threat-score argmax (see engine/ai/threat.py)
  5. Damage spell   — highest-level damage spell at threat target
  6. Class feature  — Action Surge etc.
  7. Move           — candidate-pool + flanking injection
  8. Attack         — weapon attack (+ multiattack for monsters)
  9. Bonus action   — if available

Spell matching uses field-presence, not name allowlists:
  damage  → "damage_dice" key present in spell dict
  healing → "healing": true flag in spell dict
  control → "control": true flag in spell dict

Survivability thresholds:
  >= 0.6  full aggression: rush in, melee preferred
  0.3–0.6 guarded: prefer ranged, avoid charging
  < 0.3   desperate: disengage and flee
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from engine.ai.base import BaseAI
from engine.ai.simple import _action_available, _choose_attack, _choose_bonus_action
from engine.ai.threat import compute_threat_score

if TYPE_CHECKING:
    from engine.combat import CombatState, CreatureState

_FLANK_RADIUS = 4


def _is_flanking_cell(
    cell: tuple[int, int],
    enemy_pos: tuple[int, int],
    ally_ref: tuple[float, float] | tuple[int, int],
) -> bool:
    """True when cell and ally_ref are on roughly opposite sides of enemy_pos."""
    dx1 = cell[0] - enemy_pos[0]
    dy1 = cell[1] - enemy_pos[1]
    dx2 = ally_ref[0] - enemy_pos[0]
    dy2 = ally_ref[1] - enemy_pos[1]
    return (dx1 * dx2 + dy1 * dy2) < 0


class TacticalAI(BaseAI):
    # ------------------------------------------------------------------
    # Main turn
    # ------------------------------------------------------------------

    def decide_turn(
        self,
        actor: "CreatureState",
        state: "CombatState",
    ) -> list[dict[str, Any]]:
        enemies = state.living_enemies_of(actor)
        if not enemies:
            return [{"type": "skip"}]

        allies = state.living_allies_of(actor)
        allies_and_self = allies + [actor]
        survivability = self._compute_survivability(actor, allies_and_self)

        # --- Flee when critically low ---
        if survivability < 0.3:
            flee = self._try_flee(actor, state, enemies)
            if flee:
                return flee

        # --- Healing spell (highest priority after flee) ---
        healing = self._try_heal(actor, allies)
        if healing:
            return [healing]

        # --- Control spell on grouped enemies ---
        control = self._try_control_spell(actor, enemies)
        if control:
            return control

        # --- Resolve threat target (used for damage spell and combat) ---
        target = self._refresh_target(actor, state)
        if target is None:
            return [{"type": "skip"}]

        # --- Damage spell at threat target ---
        dmg_spell = self._try_damage_spell(actor, target)
        if dmg_spell:
            return dmg_spell

        # --- Class features (Action Surge, etc.) ---
        actions: list[dict[str, Any]] = []
        feature = self._try_class_feature(actor)
        if feature:
            actions.extend(feature)

        # --- Move (with flanking candidates) ---
        prefer_ranged = survivability < 0.6
        grid = state.grid
        if not grid.adjacent(actor.position, target.position):
            flank_candidates = self._get_flank_candidates(actor, target, allies, state)
            move = self._choose_move(actor, target, state, extra_candidates=flank_candidates)
            if move:
                actions.append(move)

        # --- Attack (+ multiattack for monsters) ---
        is_adjacent = grid.adjacent(actor.position, target.position)
        has_los = grid.has_line_of_sight(actor.position, target.position)
        if is_adjacent or has_los:
            attack_adjacent = is_adjacent and not prefer_ranged
            attack = _choose_attack(actor, adjacent=attack_adjacent)
            if attack:
                for _ in range(max(1, self._multiattack_count(actor))):
                    actions.append({"type": "attack", "target_id": target.id, "attack": attack})

        # --- Bonus action ---
        ba = _choose_bonus_action(actor)
        if ba:
            actions.append({"type": "bonus_action", "action": ba, "target_id": target.id})

        return actions if actions else [{"type": "skip"}]

    # ------------------------------------------------------------------
    # Spell helpers
    # ------------------------------------------------------------------

    def _try_heal(
        self,
        actor: "CreatureState",
        allies: list["CreatureState"],
    ) -> dict[str, Any] | None:
        """Cast a healing spell on the most wounded ally (below 50% HP)."""
        if not actor.raw.spell_list:
            return None
        wounded = [a for a in allies if a.current_hp < a.max_hp * 0.5]
        if not wounded:
            return None
        target = min(wounded, key=lambda a: a.current_hp)
        for spell in actor.raw.spell_list:
            if spell.get("healing") and self._has_spell_slot(actor, spell.get("level", 1)):
                return {"type": "cast_spell", "spell": spell, "target_id": target.id}
        return None

    def _try_control_spell(
        self,
        actor: "CreatureState",
        enemies: list["CreatureState"],
    ) -> list[dict[str, Any]] | None:
        """Cast an AoE control spell when facing 2+ enemies."""
        if len(enemies) < 2 or not actor.raw.spell_list:
            return None
        for spell in actor.raw.spell_list:
            if spell.get("control") and self._has_spell_slot(actor, spell.get("level", 1)):
                return [{"type": "cast_spell", "spell": spell, "target_id": None, "aoe": True}]
        return None

    def _try_damage_spell(
        self,
        actor: "CreatureState",
        target: "CreatureState",
    ) -> list[dict[str, Any]] | None:
        """Cast the highest-level available damage spell at the threat target.

        A spell is considered a damage spell if it has a 'damage_dice' key —
        no name allowlist needed.
        """
        if not actor.raw.spell_list:
            return None
        candidates = [
            s for s in actor.raw.spell_list
            if "damage_dice" in s and self._has_spell_slot(actor, s.get("level", 1))
        ]
        if not candidates:
            return None
        spell = max(candidates, key=lambda s: s.get("level", 0))
        return [{"type": "cast_spell", "spell": spell, "target_id": target.id}]

    def _try_class_feature(
        self,
        actor: "CreatureState",
    ) -> list[dict[str, Any]] | None:
        """Use a triggered class feature such as Action Surge."""
        if not actor.raw.class_features:
            return None
        for feature in actor.raw.class_features:
            if not _action_available(feature, actor):
                continue
            if "action surge" in feature.get("name", "").lower():
                return [{"type": "use_feature", "feature": feature, "grants": "extra_action"}]
        return None

    def _multiattack_count(self, actor: "CreatureState") -> int:
        """Number of attacks for monsters with the Multiattack trait."""
        if not actor.raw.traits:
            return 1
        for trait in actor.raw.traits:
            if "multiattack" in trait.get("name", "").lower():
                desc = trait.get("description", "")
                for word, count in [("three", 3), ("twice", 2), ("two", 2)]:
                    if word in desc.lower():
                        return count
        return 1

    def _has_spell_slot(self, actor: "CreatureState", level: int) -> bool:
        """True if the actor has at least one remaining spell slot of the given level."""
        if not actor.raw.spell_slots:
            return False
        slot = actor.raw.spell_slots.get(str(level), {})
        return slot.get("current", 0) > 0

    # ------------------------------------------------------------------
    # Target selection — threat-score argmax (overrides BaseAI._refresh_target)
    # ------------------------------------------------------------------

    def _refresh_target(
        self,
        actor: "CreatureState",
        state: "CombatState",
    ) -> "CreatureState | None":
        """Pick the living enemy with the highest threat score this turn."""
        enemies = state.living_enemies_of(actor)
        if not enemies:
            return None
        best = max(enemies, key=lambda e: compute_threat_score(actor, e, state))
        actor.target_id = best.id
        return best

    # ------------------------------------------------------------------
    # Flanking
    # ------------------------------------------------------------------

    def _get_flank_candidates(
        self,
        actor: "CreatureState",
        target: "CreatureState",
        allies: list["CreatureState"],
        state: "CombatState",
    ) -> list[tuple[tuple[int, int], float]]:
        """Reachable cells on the opposite side of the target from allied engagers."""
        if not allies:
            return []
        grid = state.grid
        occupied = {c.position for c in state.all_living() if c.id != actor.id}
        reachable = grid.reachable_cells(actor.position, actor.movement_remaining, occupied=occupied)

        engaging = [a for a in allies if grid.distance(a.position, target.position) <= _FLANK_RADIUS]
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
        reachable = grid.reachable_cells(actor.position, actor.movement_remaining, occupied=occupied)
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
