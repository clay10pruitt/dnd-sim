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
from engine.ai.planner import ActionPlanner
from engine.ai.simple import (
    _choose_attack,
    _choose_bonus_action,
)
from engine.ai.threat import compute_threat_score
from engine.spell_targeting import (
    can_cast_spell_at,
    count_enemies_in_aoe,
    find_best_aoe_placement,
    is_damage_spell,
)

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
    ) -> list[Any]:
        from engine.actions.attack import AttackAction
        from engine.actions.bonus import GenericBonusAction, OffHandAttackAction
        from engine.actions.standard import SkipAction
        from engine.combat_helpers import _attack_viable, _extra_attack_count, _pick_twf_offhand

        enemies = state.enemies_of(actor)
        if not enemies:
            return [SkipAction()]

        forced_flee = self._try_forced_flee(actor, state)
        if forced_flee:
            return forced_flee

        allies = state.living_allies_of(actor)
        allies_and_self = allies + [actor]
        survivability = self._compute_survivability(actor, allies_and_self)

        # --- Flee when critically low ---
        if survivability < 0.3:
            flee = self._try_flee(actor, state, enemies)
            if flee:
                return flee

        from engine.ai.class_features import suggest_class_features

        # --- Resource self-heal (Second Wind, Lay on Hands) ---
        heal_feats = suggest_class_features(actor, state, mode="tactical", phase="self_heal")
        if heal_feats:
            return heal_feats

        # --- Rage before engaging (not adjacent to enemies) ---
        target = self._refresh_target(actor, state)
        if target and not any(state.grid.adjacent(actor.position, e.position) for e in enemies):
            from engine.ai.class_features import _has_transformation, feature_to_action
            for f in actor.raw.class_features or []:
                fname = (f.get("name") or "").lower()
                if f.get("grants") == "rage" or fname == "rage":
                    if not _has_transformation(actor, "Rage"):
                        act = feature_to_action(f, actor, state)
                        if act and not actor.bonus_action_used:
                            return [act]
                    break

        # --- Healing spell (highest priority after flee) ---
        healing = self._try_heal(actor, allies, state)
        if healing:
            from engine.actions.spell import CastSpellAction
            # For bonus-action heals, still take other actions this turn
            if isinstance(healing, CastSpellAction) and healing.is_bonus_action:
                actions: list[Any] = [healing]
                target = self._refresh_target(actor, state)
                if target:
                    dmg_spell = self._try_damage_spell(actor, target, state)
                    if dmg_spell:
                        actions.extend(dmg_spell)
                    else:
                        attack = _choose_attack(
                            actor,
                            adjacent=state.grid.adjacent(actor.position, target.position) if target else False,
                        )
                        if attack:
                            actions.append(AttackAction(target_id=target.id, attack_info=attack))
                return actions
            return [healing]

        # --- Control spell on grouped enemies ---
        control = self._try_control_spell(actor, enemies, state)
        if control:
            return control

        # --- Resolve threat target ---
        target = self._refresh_target(actor, state)
        if target is None:
            return [SkipAction()]

        planner = ActionPlanner(self)
        intent_plan = planner.try_fulfill_intent(actor, state)
        if intent_plan:
            return self._maybe_prepend_disengage_ba(
                self._apply_plan(actor, target, state, intent_plan, survivability),
                actor, state,
            )

        prefer_ranged = survivability < 0.6
        plan = planner.pick_best(
            actor, target, state,
            survivability=survivability,
            prefer_ranged=prefer_ranged,
        )
        if plan and plan.score > 0:
            actor.ai_intent = plan.intent
            return self._maybe_prepend_disengage_ba(
                self._apply_plan(actor, target, state, plan, survivability),
                actor, state,
            )

        # --- Class features (Action Surge, Channel Divinity, offensive buffs) ---
        actions: list[Any] = []

        pre_feats = suggest_class_features(
            actor, state, mode="tactical", phase="pre_engage",
            target=target, survivability=survivability,
        )
        if pre_feats and not actor.bonus_action_used:
            actions.append(pre_feats[0])

        # --- Fallback move toward target ---
        grid = state.grid
        move = None
        if not grid.adjacent(actor.position, target.position):
            flank_candidates = self._get_flank_candidates(actor, target, allies, state)
            move = self._choose_move(actor, target, state, extra_candidates=flank_candidates)
            if move:
                actions.append(move)

        from engine.actions.move import MoveAction
        from engine.ai.monster_actions import build_monster_turn_actions
        attack_pos = move.destination if isinstance(move, MoveAction) else actor.position
        is_adjacent = grid.adjacent(attack_pos, target.position)
        has_los = grid.has_line_of_sight(attack_pos, target.position)
        hide_ba = None
        monster_actions = build_monster_turn_actions(actor, target, state, attack_pos)
        if monster_actions:
            actions.extend(monster_actions)
        elif is_adjacent or has_los:
            attack_adjacent = is_adjacent and not prefer_ranged
            attack = _choose_attack(actor, adjacent=attack_adjacent)
            if attack and _attack_viable(attack, attack_pos, target.position, grid):
                hide_ba = self._try_hide_for_sneak(actor, target, state)
                if hide_ba:
                    actions.append(hide_ba)
                n_attacks = _extra_attack_count(actor) + 1
                is_barbarian = getattr(actor.raw, "pc_class", "").lower() == "barbarian"
                for _ in range(n_attacks):
                    reckless = is_barbarian and not attack.get("ranged")
                    actions.append(AttackAction(target_id=target.id, attack_info=attack, reckless=reckless))

        from engine.ai.class_features import integrate_action_surge

        actions = integrate_action_surge(actions, actor, state, target, mode="tactical")

        ba_spell = self._try_bonus_action_spell(actor, target, state)
        if ba_spell:
            actions.append(ba_spell)
        else:
            # TWF off-hand attack before checking generic bonus actions
            offhand = _pick_twf_offhand(actor)
            if offhand and is_adjacent:
                actions.append(OffHandAttackAction(target_id=target.id, weapon=offhand))
            else:
                # Cunning Action (Rogue): prefer Hide when hidden would be useful
                ba = self._try_cunning_action(actor, target, state)
                if ba and hide_ba is not None and ba.choice == "hide":
                    ba = None
                if ba:
                    actions.append(ba)
                else:
                    bonus_feats = suggest_class_features(
                        actor, state, mode="tactical", phase="bonus",
                        target=target, survivability=survivability,
                    )
                    if bonus_feats and not actor.bonus_action_used:
                        actions.append(bonus_feats[0])
                    else:
                        ba = _choose_bonus_action(actor)
                        if ba:
                            actions.append(GenericBonusAction(action=ba, target_id=target.id))

        return self._maybe_prepend_disengage_ba(
            actions if actions else [SkipAction()],
            actor, state,
        )

    def _apply_plan(
        self,
        actor: CreatureState,
        target: CreatureState,
        state: CombatState,
        plan: Any,
        survivability: float,
    ) -> list[Any]:
        from engine.actions.spell import CastSpellAction
        from engine.ai.class_features import integrate_action_surge

        actions = list(plan.actions)
        cast_used = any(isinstance(a, CastSpellAction) and not a.is_bonus_action for a in actions)
        if cast_used:
            ba_spell = self._try_bonus_action_spell(actor, target, state)
            if ba_spell:
                actions.append(ba_spell)

        hide_ba = self._try_hide_for_sneak(actor, target, state)
        if hide_ba:
            from engine.actions.attack import AttackAction

            attack_idx = next(
                (i for i, a in enumerate(actions) if isinstance(a, AttackAction)),
                None,
            )
            if attack_idx is not None:
                actions = actions[:attack_idx] + [hide_ba] + actions[attack_idx:]

        return integrate_action_surge(actions, actor, state, target, mode="tactical")

    # ------------------------------------------------------------------
    # Spell helpers
    # ------------------------------------------------------------------

    def _try_heal(
        self,
        actor: CreatureState,
        allies: list[CreatureState],
        state: CombatState,
    ) -> Any | None:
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

        from engine.spell_effects import build_cast_spell_action
        return build_cast_spell_action(
            state, actor, chosen_id, heal_target.id, is_bonus_action=is_bonus,
        )

    def _try_control_spell(
        self,
        actor: CreatureState,
        enemies: list[CreatureState],
        state: CombatState,
    ) -> list[Any] | None:
        """Cast an AoE control spell when 2+ enemies would be caught in the AoE."""
        if len(enemies) < 2:
            return None
        spell_ids = self._usable_spell_ids(actor, state)
        for sid in spell_ids:
            sp = state.spells[sid]
            if (sp.tags and "control" in sp.tags and sp.aoe_type
                    and self._has_spell_slot(actor, sp.level)
                    and not actor.is_concentrating):
                anchor = self._best_aoe_anchor(actor, enemies, state)
                if not anchor:
                    continue
                placement = find_best_aoe_placement(state, actor, sp, [anchor], avoid_allies=True)
                if placement is None:
                    continue
                origin, direction = placement
                hits = self._count_aoe_hits_at(actor, sid, state, origin, direction)
                if hits < 2:
                    continue
                from engine.spell_effects import build_cast_spell_action
                return [build_cast_spell_action(
                    state, actor, sid, anchor.id,
                    aoe_origin=tuple(origin),
                    aoe_direction=tuple(direction),
                )]
        return None

    def _try_damage_spell(
        self,
        actor: CreatureState,
        target: CreatureState,
        state: CombatState,
    ) -> list[Any] | None:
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
                placement = find_best_aoe_placement(state, actor, sp, [target], avoid_allies=True)
                if placement is None:
                    return -1.0
                origin, direction = placement
                hits = self._count_aoe_hits_at(actor, sid, state, origin, direction)
                return sp.level + max(0, hits - 1) * 0.5
            return float(sp.level)

        best_id, best_sp = max(candidates, key=_score)
        if _score((best_id, best_sp)) < 0:
            return None
        placement = (
            find_best_aoe_placement(state, actor, best_sp, [target], avoid_allies=True)
            if best_sp.aoe_type else None
        )
        if best_sp.aoe_type and placement is None:
            return None
        # Build a temporary dict to pass to can_cast_spell_at (it reads aoe_* from dict)
        _check_dict: dict[str, Any] = {"type": "cast_spell", "spell_id": best_id, "target_id": target.id}
        aoe_origin: tuple[int, int] | None = None
        aoe_direction_val: tuple[int, int] | None = None
        if placement:
            aoe_origin, aoe_direction_val = placement
            _check_dict["aoe_origin"] = list(aoe_origin)
            _check_dict["aoe_direction"] = list(aoe_direction_val)
        if not can_cast_spell_at(state, actor, best_sp, target.id, _check_dict, avoid_allies=True):
            return None

        from engine.spell_effects import build_cast_spell_action
        cast_action = build_cast_spell_action(
            state, actor, best_id, target.id,
            aoe_origin=aoe_origin,
            aoe_direction=aoe_direction_val,
        )
        result: list[Any] = []
        if (
            best_sp.aoe_type
            and is_damage_spell(best_sp)
            and getattr(best_sp, "range_type", None) == "self"
            and best_sp.aoe_type in ("line", "cone", "cube")
        ):
            pos_move = self._try_aoe_positioning_move(actor, best_sp, target, state)
            if pos_move:
                result.append(pos_move)
        result.append(cast_action)
        return result

    def _try_bonus_action_spell(
        self,
        actor: CreatureState,
        target: CreatureState,
        state: CombatState,
    ) -> Any | None:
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
            from engine.spell_effects import build_cast_spell_action, spell_effect
            # Healing Word → target most wounded ally
            if sp.healing_dice:
                allies = state.living_allies_of(actor)
                wounded = [a for a in allies + [actor] if a.current_hp < a.max_hp]
                if not wounded:
                    continue
                heal_target = min(wounded, key=lambda a: a.current_hp)
                return build_cast_spell_action(
                    state, actor, sid, heal_target.id, is_bonus_action=True,
                )
            # Damage / utility → target the threat target (self for teleport)
            if sp.damage_dice or sp.effects:
                tele_self = spell_effect(sp, "teleport") and sp.target_type == "self"
                cast_target_id = actor.id if tele_self else target.id
                _check: dict[str, Any] = {
                    "type": "cast_spell", "spell_id": sid,
                    "target_id": cast_target_id, "is_bonus_action": True,
                }
                if can_cast_spell_at(state, actor, sp, cast_target_id, _check):
                    return build_cast_spell_action(
                        state, actor, sid, cast_target_id, is_bonus_action=True,
                    )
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

    def _count_aoe_hits_at(
        self,
        actor: CreatureState,
        spell_id: int,
        state: CombatState,
        origin: tuple[int, int],
        direction: tuple[int, int] | None = None,
    ) -> int:
        """Enemies caught in occluded AoE at a specific origin."""
        sp = state.spells.get(spell_id)
        if not sp:
            return 0
        return count_enemies_in_aoe(state, actor, sp, origin, direction)

    def _count_aoe_hits(
        self,
        actor: CreatureState,
        spell_id: int,
        state: CombatState,
    ) -> int:
        """Estimate max enemies caught using best ally-safe cast point."""
        sp = state.spells.get(spell_id)
        if not sp or not sp.aoe_size_ft:
            return 0
        enemies = state.enemies_of(actor)
        best = 0
        for anchor in enemies:
            placement = find_best_aoe_placement(state, actor, sp, [anchor], avoid_allies=True)
            if placement:
                origin, direction = placement
                best = max(best, self._count_aoe_hits_at(actor, spell_id, state, origin, direction))
        return best

    def _try_aoe_positioning_move(
        self,
        actor: CreatureState,
        spell: Any,
        target: CreatureState,
        state: CombatState,
    ) -> Any | None:
        """Move before a self-origin damage AoE when standing still would clip allies."""
        if find_best_aoe_placement(state, actor, spell, [target], avoid_allies=True):
            return None

        grid = state.grid
        from engine import conditions
        occupied = {c.position for c in state.all_living() if c.id != actor.id}
        reachable = grid.reachable_cells(actor.position, actor.movement_remaining, occupied=occupied)
        reachable = {
            cell: cost
            for cell, cost in reachable.items()
            if conditions.movement_allowed(actor, cell, state)
        }

        best_cell: tuple[int, int] | None = None
        best_score = -1
        for cell in reachable:
            if cell == actor.position:
                continue
            placement = find_best_aoe_placement(
                state, actor, spell, [target], caster_position=cell, avoid_allies=True,
            )
            if not placement:
                continue
            origin, direction = placement
            score = count_enemies_in_aoe(state, actor, spell, origin, direction)
            if score > best_score:
                best_score = score
                best_cell = cell

        if best_cell is None:
            return None
        from engine.actions.move import MoveAction
        return MoveAction(destination=best_cell, cost=reachable[best_cell])

    def _try_hide_for_sneak(
        self,
        actor: CreatureState,
        target: CreatureState,
        state: CombatState,
    ) -> Any | None:
        """Hide before attacking when Sneak Attack needs advantage and no ally is flanking."""
        from engine.actions.bonus import CunningAction
        from engine.ai.class_features import ally_adjacent_to_target

        if actor.bonus_action_used or "hidden" in actor.conditions:
            return None
        if not any(
            "cunning action" in ba.get("name", "").lower()
            for ba in (actor.raw.bonus_actions or [])
        ):
            return None
        if not any(
            f.get("action_type") == "passive" and "sneak attack" in f.get("name", "").lower()
            for f in (actor.raw.class_features or [])
        ):
            return None
        if ally_adjacent_to_target(actor, state, target):
            return None
        return CunningAction(choice="hide", target_id=target.id)

    def _try_cunning_action(
        self,
        actor: CreatureState,
        target: CreatureState,
        state: CombatState,
    ) -> Any | None:
        """Rogue Cunning Action: Hide when useful, Dash to close — never waste Disengage."""
        from engine.actions.bonus import CunningAction

        for ba in (actor.raw.bonus_actions or []):
            if "cunning action" not in ba.get("name", "").lower():
                continue
            hp_fraction = actor.current_hp / actor.max_hp
            is_adjacent = state.grid.adjacent(actor.position, target.position)
            if hp_fraction < 0.5 or (not is_adjacent and self._has_ranged_attack(actor)):
                choice = "hide"
            elif not is_adjacent:
                choice = "dash"
            else:
                choice = "hide"
            return CunningAction(choice=choice, target_id=target.id)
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
        enemies = state.enemies_of(actor)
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
        from engine import conditions
        occupied = {c.position for c in state.all_living() if c.id != actor.id}
        reachable = grid.reachable_cells(actor.position, actor.movement_remaining, occupied=occupied)
        reachable = {
            cell: cost
            for cell, cost in reachable.items()
            if conditions.movement_allowed(actor, cell, state)
        }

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
    # Flee (inherited from BaseAI; flanking helpers below)
    # ------------------------------------------------------------------
