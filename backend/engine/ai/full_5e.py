"""
Full 5E AI: more sophisticated decision-making.

Priority order (loosely follows sage advice / optimized play):
1. Use a reaction trigger if applicable (handled reactively by the engine,
   but we declare reaction availability here).
2. Decide whether to use a powerful class feature / legendary action.
3. Cast a spell if available and beneficial.
4. Use a bonus action that grants an extra attack or healing.
5. Move to optimal position (melee reach or spell range).
6. Attack (single or multi-attack).
7. Flee if HP < 25% and escape is possible.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from engine.ai.base import BaseAI
from engine.ai.simple import _action_available, _choose_attack

if TYPE_CHECKING:
    from engine.combat import CombatState, CreatureState

_HEALING_SPELLS = {"cure wounds", "healing word", "mass cure wounds", "prayer of healing"}
_DAMAGE_SPELLS = {
    "fireball", "lightning bolt", "magic missile", "scorching ray",
    "thunderwave", "shatter", "cone of cold", "ice storm",
}
_CONTROL_SPELLS = {"hold person", "hold monster", "sleep", "hypnotic pattern", "web", "entangle"}


class Full5eAI(BaseAI):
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

        # --- Flee if critically injured ---
        hp_ratio = actor.current_hp / actor.max_hp
        if hp_ratio < 0.25 and len(allies) > 0:
            flee = self._try_flee(actor, state, enemies)
            if flee:
                return flee

        # --- Healing spell on a wounded ally ---
        healing = self._try_heal(actor, allies)
        if healing:
            actions.append(healing)
            return actions

        # --- Control spell on multiple enemies ---
        control = self._try_control_spell(actor, enemies, state)
        if control:
            actions.extend(control)
            return actions

        # --- Damage spell ---
        spell = self._try_damage_spell(actor, enemies, state)
        if spell:
            actions.extend(spell)
            return actions

        # --- Class feature (e.g. Action Surge, Second Wind) ---
        feature = self._try_class_feature(actor, enemies, state)
        if feature:
            actions.extend(feature)

        # --- Standard: move + attack ---
        grid = state.grid
        target = min(
            enemies,
            key=lambda e: (grid.distance(actor.position, e.position), e.current_hp),
        )
        if not grid.adjacent(actor.position, target.position):
            move = self._best_move_toward(actor, target, state)
            if move:
                actions.append(move)

        is_adjacent = grid.adjacent(actor.position, target.position)
        has_los = grid.has_line_of_sight(actor.position, target.position)
        attack = _choose_attack(actor, adjacent=is_adjacent) if (is_adjacent or has_los) else None
        if attack:
            actions.append({"type": "attack", "target_id": target.id, "attack": attack})

            # Multi-attack: monsters with "Multiattack" trait get extra attacks
            if actor.creature_type == "monster":
                multiattack_count = self._multiattack_count(actor)
                for _ in range(multiattack_count - 1):
                    actions.append({"type": "attack", "target_id": target.id, "attack": attack})

        # --- Bonus action ---
        ba = self._choose_bonus_action(actor, target)
        if ba:
            actions.append({"type": "bonus_action", "action": ba, "target_id": target.id})

        return actions if actions else [{"type": "skip"}]

    # ------------------------------------------------------------------
    # Helpers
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
        # Move to the cell furthest from all enemies
        def enemy_proximity(cell: tuple[int, int]) -> float:
            return min(grid.distance(cell, e.position) for e in enemies)
        best = max(reachable.keys(), key=enemy_proximity, default=None)
        if best and best != actor.position:
            return [
                {"type": "disengage"},
                {"type": "move", "destination": best, "cost": reachable[best]},
            ]
        return None

    def _try_heal(
        self,
        actor: "CreatureState",
        allies: list["CreatureState"],
    ) -> dict[str, Any] | None:
        if actor.creature_type != "pc" or not actor.raw.spell_list:
            return None
        wounded = [a for a in allies if a.current_hp < a.max_hp * 0.5]
        if not wounded:
            return None
        for spell in actor.raw.spell_list:
            sname = spell.get("name", "").lower()
            if sname in _HEALING_SPELLS and self._has_spell_slot(actor, spell.get("level", 1)):
                target = min(wounded, key=lambda a: a.current_hp)
                return {"type": "cast_spell", "spell": spell, "target_id": target.id}
        return None

    def _try_control_spell(
        self,
        actor: "CreatureState",
        enemies: list["CreatureState"],
        state: "CombatState",
    ) -> list[dict[str, Any]] | None:
        if actor.creature_type != "pc" or not actor.raw.spell_list:
            return None
        if len(enemies) < 2:
            return None
        for spell in actor.raw.spell_list:
            sname = spell.get("name", "").lower()
            if sname in _CONTROL_SPELLS and self._has_spell_slot(actor, spell.get("level", 1)):
                return [{"type": "cast_spell", "spell": spell, "target_id": None, "aoe": True}]
        return None

    def _try_damage_spell(
        self,
        actor: "CreatureState",
        enemies: list["CreatureState"],
        state: "CombatState",
    ) -> list[dict[str, Any]] | None:
        if actor.creature_type != "pc" or not actor.raw.spell_list:
            return None
        grid = state.grid
        target = min(enemies, key=lambda e: (grid.distance(actor.position, e.position), e.current_hp))
        for spell in actor.raw.spell_list:
            sname = spell.get("name", "").lower()
            if sname in _DAMAGE_SPELLS and self._has_spell_slot(actor, spell.get("level", 1)):
                return [{"type": "cast_spell", "spell": spell, "target_id": target.id}]
        return None

    def _try_class_feature(
        self,
        actor: "CreatureState",
        enemies: list["CreatureState"],
        state: "CombatState",
    ) -> list[dict[str, Any]] | None:
        if actor.creature_type != "pc" or not actor.raw.class_features:
            return None
        grid = state.grid
        target = min(enemies, key=lambda e: grid.distance(actor.position, e.position))
        for feature in actor.raw.class_features:
            fname = feature.get("name", "").lower()
            if not _action_available(feature, actor):
                continue
            # Action Surge: grants an extra action — we signal this to the engine
            if "action surge" in fname:
                return [{"type": "use_feature", "feature": feature, "grants": "extra_action"}]
        return None

    def _best_move_toward(
        self,
        actor: "CreatureState",
        target: "CreatureState",
        state: "CombatState",
    ) -> dict[str, Any] | None:
        grid = state.grid
        occupied = {c.position for c in state.all_living() if c.id != actor.id}
        reachable = grid.reachable_cells(actor.position, actor.movement_remaining, occupied=occupied)
        best_dest = None
        best_cost = float("inf")
        for nx, ny, _ in grid.neighbors(*target.position):
            cell = (nx, ny)
            if cell in reachable and reachable[cell] < best_cost:
                best_dest = cell
                best_cost = reachable[cell]
        # Fallback: if no adjacent cell is reachable this turn, move as
        # close to the target as possible within current movement range.
        if best_dest is None and reachable:
            best_dest = min(reachable, key=lambda c: grid.distance(c, target.position))
            best_cost = reachable[best_dest]

        if best_dest:
            return {"type": "move", "destination": best_dest, "cost": best_cost}
        return None

    def _multiattack_count(self, actor: "CreatureState") -> int:
        if not actor.raw.traits:
            return 1
        for trait in actor.raw.traits:
            if "multiattack" in trait.get("name", "").lower():
                desc = trait.get("description", "")
                for word, count in [("three", 3), ("twice", 2), ("two", 2)]:
                    if word in desc.lower():
                        return count
        return 1

    def _choose_bonus_action(
        self,
        actor: "CreatureState",
        target: "CreatureState",
    ) -> dict[str, Any] | None:
        for ba in (actor.raw.bonus_actions or []):
            if _action_available(ba, actor):
                return ba
        return None

    def _has_spell_slot(self, actor: "CreatureState", level: int) -> bool:
        if not actor.raw.spell_slots:
            return False
        slot_data = actor.raw.spell_slots.get(str(level), {})
        return slot_data.get("current", 0) > 0
