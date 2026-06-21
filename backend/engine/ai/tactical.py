"""
Tactical AI: full 5E action economy with survivability-aware positioning.

Combines spell/feature/multiattack decision-making with flanking movement
and threat-based target selection.

Turn order:
  1. Flee           — survivability < 0.3, disengage and run
  2. Heal           — healing spell on most-wounded ally (below 50% HP)
  3. Control spell  — AoE control when 2+ enemies present
  4. Resolve target — threat-score argmax (see engine/ai/threat.py)
  5. Damage spell   — highest-level damage spell at threat target
  6. Class feature  — Action Surge etc.
  7. Move           — candidate-pool + flanking injection
  8. Attack         — weapon attack (+ multiattack for monsters)
  9. Bonus-action spell — Healing Word, Spiritual Weapon, Misty Step

Spell lookup: state.spells[spell_id] returns a Spell ORM object.
Tags drive AI decisions: "healing", "control", "damage", "buff", "aoe".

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
        actor: CreatureState,
        state: CombatState,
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
        healing = self._try_heal(actor, allies, state)
        if healing:
            # For bonus-action heals, still take other actions this turn
            if healing.get("is_bonus_action"):
                actions: list[dict[str, Any]] = [healing]
                target = self._refresh_target(actor, state)
                if target:
                    dmg_spell = self._try_damage_spell(actor, target, state)
                    if dmg_spell:
                        actions.extend(dmg_spell)
                    else:
                        attack = _choose_attack(actor, adjacent=state.grid.adjacent(actor.position, target.position) if target else False)
                        if attack:
                            actions.append({"type": "attack", "target_id": target.id, "attack": attack})
                return actions
            return [healing]

        # --- Control spell on grouped enemies ---
        control = self._try_control_spell(actor, enemies, state)
        if control:
            return control

        # --- Resolve threat target ---
        target = self._refresh_target(actor, state)
        if target is None:
            return [{"type": "skip"}]

        # --- Damage spell at threat target ---
        dmg_spell = self._try_damage_spell(actor, target, state)
        if dmg_spell:
            # After a spell action, check for bonus-action spell too
            ba_spell = self._try_bonus_action_spell(actor, target, state)
            if ba_spell:
                return dmg_spell + [ba_spell]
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

        # --- Bonus-action spell (Healing Word, Spiritual Weapon, Misty Step) ---
        ba_spell = self._try_bonus_action_spell(actor, target, state)
        if ba_spell:
            actions.append(ba_spell)
        else:
            ba = _choose_bonus_action(actor)
            if ba:
                actions.append({"type": "bonus_action", "action": ba, "target_id": target.id})

        return actions if actions else [{"type": "skip"}]

    # ------------------------------------------------------------------
    # Spell helpers
    # ------------------------------------------------------------------

    def _try_heal(
        self,
        actor: CreatureState,
        allies: list[CreatureState],
        state: CombatState,
    ) -> dict[str, Any] | None:
        """Cast a healing spell on the most wounded ally (below 50% HP)."""
        spell_ids = self._usable_spell_ids(actor, state)
        if not spell_ids:
            return None
        wounded = [a for a in allies if a.current_hp < a.max_hp * 0.5]
        if not wounded:
            # Also heal self when badly hurt (but not at full HP)
            if actor.current_hp < actor.max_hp * 0.4:
                wounded = [actor]
        if not wounded:
            return None
        heal_target = min(wounded, key=lambda a: a.current_hp)

        # Find the best healing spell (prefer bonus-action for efficiency)
        heal_spells = [
            (sid, state.spells[sid])
            for sid in spell_ids
            if state.spells[sid].healing_dice and self._has_spell_slot(actor, state.spells[sid].level)
        ]
        if not heal_spells:
            return None

        # Prefer bonus-action spell if available and actor still has their action
        ba_spells = [(sid, sp) for sid, sp in heal_spells if sp.casting_time == "bonus_action"]
        action_spells = [(sid, sp) for sid, sp in heal_spells if sp.casting_time == "action"]

        chosen_id: int | None = None
        is_bonus = False

        if ba_spells and not actor.bonus_action_used:
            chosen_id = ba_spells[0][0]
            is_bonus = True
        elif action_spells and not actor.action_used:
            chosen_id = action_spells[0][0]

        if chosen_id is None:
            return None

        return {
            "type": "cast_spell",
            "spell_id": chosen_id,
            "target_id": heal_target.id,
            "is_bonus_action": is_bonus,
        }

    def _try_control_spell(
        self,
        actor: CreatureState,
        enemies: list[CreatureState],
        state: CombatState,
    ) -> list[dict[str, Any]] | None:
        """Cast an AoE control spell when 2+ enemies would be caught in the AoE."""
        if len(enemies) < 2:
            return None
        spell_ids = self._usable_spell_ids(actor, state)
        for sid in spell_ids:
            sp = state.spells[sid]
            if (sp.tags and "control" in sp.tags and sp.aoe_type
                    and self._has_spell_slot(actor, sp.level)
                    and not actor.is_concentrating
                    and self._count_aoe_hits(actor, sid, state) >= 2):
                anchor = self._best_aoe_anchor(actor, enemies, state)
                return [{
                    "type": "cast_spell",
                    "spell_id": sid,
                    "target_id": anchor.id if anchor else None,
                }]
        return None

    def _try_damage_spell(
        self,
        actor: CreatureState,
        target: CreatureState,
        state: CombatState,
    ) -> list[dict[str, Any]] | None:
        """Cast the highest-level available damage spell at the threat target.

        Prefers AoE spells when 2+ enemies would be caught.
        """
        spell_ids = self._usable_spell_ids(actor, state)
        candidates = [
            (sid, state.spells[sid])
            for sid in spell_ids
            if (state.spells[sid].damage_dice
                and state.spells[sid].tags and "damage" in state.spells[sid].tags
                and self._has_spell_slot(actor, state.spells[sid].level))
        ]
        if not candidates:
            return None

        # Score: level + AoE bonus (1 extra per additional enemy hit)
        def _score(item: tuple[int, Any]) -> float:
            sid, sp = item
            if sp.aoe_type:
                hits = self._count_aoe_hits(actor, sid, state)
                return sp.level + max(0, hits - 1) * 0.5
            return float(sp.level)

        best_id, _ = max(candidates, key=_score)
        return [{"type": "cast_spell", "spell_id": best_id, "target_id": target.id}]

    def _try_bonus_action_spell(
        self,
        actor: CreatureState,
        target: CreatureState,
        state: CombatState,
    ) -> dict[str, Any] | None:
        """Try to use a bonus-action spell (Healing Word, Spiritual Weapon, Misty Step)."""
        if actor.bonus_action_used:
            return None
        spell_ids = self._usable_spell_ids(actor, state)
        for sid in spell_ids:
            sp = state.spells[sid]
            if sp.casting_time != "bonus_action":
                continue
            if not self._has_spell_slot(actor, sp.level):
                continue
            # Healing Word → target most wounded ally
            if sp.healing_dice:
                allies = state.living_allies_of(actor)
                wounded = [
                    a for a in allies + [actor]
                    if a.current_hp < a.max_hp
                ]
                if not wounded:
                    continue
                heal_target = min(wounded, key=lambda a: a.current_hp)
                return {
                    "type": "cast_spell",
                    "spell_id": sid,
                    "target_id": heal_target.id,
                    "is_bonus_action": True,
                }
            # Damage / utility → target the threat target
            if sp.damage_dice or sp.effects:
                return {
                    "type": "cast_spell",
                    "spell_id": sid,
                    "target_id": target.id,
                    "is_bonus_action": True,
                }
        return None

    def _usable_spell_ids(
        self, actor: CreatureState, state: CombatState
    ) -> list[int]:
        """Return spell IDs this actor has that are also preloaded in state.spells."""
        spell_list = actor.raw.spell_list or []
        return [sid for sid in spell_list if isinstance(sid, int) and sid in state.spells]

    def _best_aoe_anchor(
        self,
        actor: CreatureState,
        enemies: list[CreatureState],
        state: CombatState,
    ) -> CreatureState | None:
        """Pick the enemy position that has the most enemies nearby (best AoE anchor)."""
        if not enemies:
            return None
        best = max(
            enemies,
            key=lambda e: sum(
                1 for o in enemies
                if state.grid.distance(e.position, o.position) <= 4
            ),
        )
        return best

    def _count_aoe_hits(
        self,
        actor: CreatureState,
        spell_id: int,
        state: CombatState,
    ) -> int:
        """Estimate number of enemies caught in best-placement AoE for a spell."""
        sp = state.spells.get(spell_id)
        if not sp or not sp.aoe_size_ft:
            return 0
        radius_cells = sp.aoe_size_ft // 5
        enemies = state.living_enemies_of(actor)
        best = 0
        for anchor in enemies:
            count = sum(
                1 for e in enemies
                if state.grid.distance(e.position, anchor.position) <= radius_cells
            )
            best = max(best, count)
        return best

    def _try_class_feature(
        self,
        actor: CreatureState,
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

    def _multiattack_count(self, actor: CreatureState) -> int:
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

    def _has_spell_slot(self, actor: CreatureState, level: int) -> bool:
        """True if the actor has at least one remaining spell slot of the given level."""
        if level == 0:
            return bool(actor.raw.spell_list)
        if not actor.spell_slots:
            return False
        slot = actor.spell_slots.get(str(level), {})
        return slot.get("current", 0) > 0

    # ------------------------------------------------------------------
    # Target selection — threat-score argmax (overrides BaseAI._refresh_target)
    # ------------------------------------------------------------------

    def _refresh_target(
        self,
        actor: CreatureState,
        state: CombatState,
    ) -> CreatureState | None:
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
        actor: CreatureState,
        target: CreatureState,
        allies: list[CreatureState],
        state: CombatState,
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
        actor: CreatureState,
        state: CombatState,
        enemies: list[CreatureState],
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
