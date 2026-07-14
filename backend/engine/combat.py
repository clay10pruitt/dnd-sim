"""
Core combat simulation engine.

Usage:
    run = CombatRunner(db_session, combat_run_record)
    run.execute()   # runs to completion or the round cap
"""
from __future__ import annotations

import copy
from collections import Counter
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.orm import Session

from engine import conditions, events
from engine.combat_damage import apply_damage, is_making_death_saves, resolve_death_save
from engine.combat_helpers import (
    _apply_unarmored_defense,
    _cell_label,
    apply_damage_modifiers,
    format_damage_modifier_note,
    init_creature_resources,
)
from engine.spell_effects import apply_push_away, spell_effect
from engine.dice import SeededRoller, format_damage_breakdown
from engine.grid import GridMap
from engine.roll_modifiers import RollModifierSource, expire_roll_modifiers, resolve_attack_roll
from engine.spell_targeting import (
    AOE_DIRECTIONS,
    gather_aoe_creature_targets,
    spell_direction_from_action,
    spell_origin_from_action,
)
from engine.transformations import clear_transformations, tick_transformations
from models.creature import Creature
from models.encounter import CombatEvent, CombatRun, Encounter, EncounterCreature
from models.spell import Spell

_MAX_ROUNDS = 100
_END_ROUND = -1

# Spellcasting ability score by class
SPELLCASTING_STATS: dict[str, str] = {
    "wizard": "intelligence",
    "sorcerer": "charisma",
    "warlock": "charisma",
    "cleric": "wisdom",
    "druid": "wisdom",
    "ranger": "wisdom",
    "paladin": "charisma",
    "bard": "charisma",
    "artificer": "intelligence",
}


# _cell_label, _resolve_attack_mode, _attack_viable, _extra_attack_count,
# _pick_twf_offhand, _apply_unarmored_defense are imported from combat_helpers.


# ---------------------------------------------------------------------------
# Runtime creature state
# ---------------------------------------------------------------------------

@dataclass
class CreatureState:
    id: int
    creature_template_id: int
    name: str
    creature_type: str
    team: str | None
    raw: Creature

    max_hp: int
    current_hp: int
    ac: int
    speed: int

    position: tuple[int, int]

    initiative: int = 0
    movement_remaining: float = 0.0
    action_used: bool = False
    bonus_action_used: bool = False
    reaction_used: bool = False
    is_dead: bool = False
    is_stable: bool = False
    death_save_successes: int = 0
    death_save_failures: int = 0
    is_concentrating: bool = False
    concentrating_spell_id: int | None = None
    conditions: list[str] = field(default_factory=list)

    # Ongoing effects on this creature:
    # [{type, source_actor_id, spell_id, duration_rounds, concentration, ...}]
    # duration_rounds: -1 = concentration-limited (removed when concentration breaks)
    active_effects: list[dict] = field(default_factory=list)

    spell_slots: dict | None = None
    class_feature_uses: dict | None = None
    hp_pools: dict[str, int] = field(default_factory=dict)
    point_pools: dict[str, int] = field(default_factory=dict)
    inspiration_pool: dict | None = None
    active_transformations: list[dict] = field(default_factory=list)
    roll_modifiers: list[RollModifierSource] = field(default_factory=list)
    feature_limits: dict[str, int] = field(default_factory=dict)

    target_id: int | None = None
    last_attacker_id: int | None = None
    ai_intent: dict | None = None
    zone_damage_this_turn: set[str] = field(default_factory=set)

    # Per-turn action economy tracking
    attacks_this_action: int = 0        # attacks fired in the current Attack action
    sneak_attack_used: bool = False     # Rogue: once per turn
    disengaged: bool = False            # set by Disengage; blocks OA for this turn
    grappling: list[int] = field(default_factory=list)  # IDs of grappled targets
    shield_ac_bonus: int = 0            # temporary +AC from Shield reaction

    def modifier(self, score_name: str) -> int:
        score = getattr(self.raw, score_name, 10)
        return (score - 10) // 2

    @property
    def str_mod(self) -> int: return self.modifier("strength")
    @property
    def dex_mod(self) -> int: return self.modifier("dexterity")
    @property
    def con_mod(self) -> int: return self.modifier("constitution")
    @property
    def int_mod(self) -> int: return self.modifier("intelligence")
    @property
    def wis_mod(self) -> int: return self.modifier("wisdom")
    @property
    def cha_mod(self) -> int: return self.modifier("charisma")


# ---------------------------------------------------------------------------
# Threat ledger
# ---------------------------------------------------------------------------

@dataclass
class ThreatLedger:
    damage: dict[int, dict[int, int]] = field(default_factory=dict)
    kills: list[tuple[int, int, str | None, int]] = field(default_factory=list)

    def record_damage(self, attacker_id: int, victim_id: int, amount: int) -> None:
        self.damage.setdefault(attacker_id, {})
        self.damage[attacker_id][victim_id] = self.damage[attacker_id].get(victim_id, 0) + amount

    def record_kill(self, killer_id: int, victim_id: int, victim_team: str | None, round_num: int) -> None:
        self.kills.append((killer_id, victim_id, victim_team, round_num))


# ---------------------------------------------------------------------------
# Combat state
# ---------------------------------------------------------------------------

@dataclass
class CombatState:
    grid: GridMap
    creatures: list[CreatureState]
    round_number: int = 0
    threat: ThreatLedger = field(default_factory=ThreatLedger)

    # Preloaded Spell objects keyed by ID
    spells: dict[int, Spell] = field(default_factory=dict)

    # Persistent AoE effects (Cloud of Daggers, Spirit Guardians, etc.)
    # Each entry: {source_actor_id, spell_id, spell_name, position, is_aura,
    #              aoe_size_ft, damage_dice, damage_type, save_ability, dc,
    #              damage_on_save_half, aoe_affects_allies, aoe_affects_enemies, concentration,
    #              zone_id, aoe_type, aoe_direction, cells, effect_types}
    global_effects: list[dict] = field(default_factory=list)
    next_zone_id: int = 1

    def all_living(self) -> list[CreatureState]:
        return [c for c in self.creatures if not c.is_dead]

    def enemies_of(
        self, actor: CreatureState, *, include_downed: bool = False,
    ) -> list[CreatureState]:
        """Living enemies of ``actor``.

        By default this excludes downed PCs (those making death saves), so it is
        the safe "valid attack/spell target" set. Pass ``include_downed=True``
        only for physical-reach checks (opportunity attacks) and combat-end
        detection, where a dying-but-alive body still counts as a combatant.
        """
        living = self.all_living()
        if actor.team:
            enemies = [c for c in living if c.team != actor.team and c.id != actor.id]
        else:
            enemies = [c for c in living if c.id != actor.id]
        if include_downed:
            return enemies
        return [c for c in enemies if not is_making_death_saves(c)]

    def living_allies_of(self, actor: CreatureState) -> list[CreatureState]:
        if not actor.team:
            return []
        return [c for c in self.all_living() if c.team == actor.team and c.id != actor.id]

    def get_by_id(self, creature_id: int) -> CreatureState | None:
        return next((c for c in self.creatures if c.id == creature_id), None)


# ---------------------------------------------------------------------------
# Action economy helpers
# ---------------------------------------------------------------------------



# ---------------------------------------------------------------------------
# Combat runner
# ---------------------------------------------------------------------------

class CombatRunner:
    def __init__(self, db: Session, run: CombatRun):
        self.db = db
        self.run = run
        self.roller = SeededRoller(run.seed)
        self._seq = 0

    def execute(self) -> None:
        db = self.db
        run = self.run

        encounter: Encounter = db.get(Encounter, run.encounter_id)
        from models.map import Map
        map_model = db.get(Map, encounter.map_id)
        grid = GridMap.from_map_model(map_model)

        placements: list[EncounterCreature] = encounter.creature_placements
        creatures_db = {
            p.creature_id: db.get(Creature, p.creature_id) for p in placements
        }

        name_counts = Counter(creatures_db[p.creature_id].name for p in placements)
        name_seen: Counter = Counter()

        states: list[CreatureState] = []
        for placement in placements:
            raw = creatures_db[placement.creature_id]
            if name_counts[raw.name] > 1:
                idx = name_seen[raw.name]
                display_name = f"{raw.name} {chr(65 + idx)}"
                name_seen[raw.name] += 1
            else:
                display_name = raw.name

            cs = CreatureState(
                id=placement.id,
                creature_template_id=raw.id,
                name=display_name,
                creature_type=raw.creature_type,
                team=placement.team,
                raw=raw,
                max_hp=raw.max_hp,
                current_hp=raw.max_hp,
                ac=raw.ac,
                speed=raw.speed // 5,
                position=(placement.start_x, placement.start_y),
                spell_slots=copy.deepcopy(raw.spell_slots) if raw.spell_slots else None,
                class_feature_uses={
                    f["name"]: f.get("current_uses", 0)
                    for f in (raw.class_features or [])
                },
            )
            # Unarmored Defense (Monk): override AC if not wearing armor
            _apply_unarmored_defense(cs)
            init_creature_resources(cs)
            states.append(cs)

        # Preload all Spell objects referenced by any creature
        all_spell_ids: set[int] = set()
        for s in states:
            spell_list = s.raw.spell_list or []
            for item in spell_list:
                if isinstance(item, int):
                    all_spell_ids.add(item)
        if all_spell_ids:
            spell_objs = db.query(Spell).filter(Spell.id.in_(all_spell_ids)).all()
            spell_map = {sp.id: sp for sp in spell_objs}
        else:
            spell_map = {}

        if run.initial_state is None:
            run.initial_state = self._snapshot(states)
            db.flush()

        run.status = "running"
        db.flush()

        state = CombatState(grid=grid, creatures=states, spells=spell_map)

        self._log_event(run, 0, None, None, None, "round_start", "Combat begins! Rolling initiative.", {})

        self._roll_initiative(state)
        initiative_order = sorted(state.all_living(), key=lambda c: (-c.initiative, -c.dex_mod))

        for round_num in range(1, _MAX_ROUNDS + 1):
            state.round_number = round_num
            self._log_event(run, round_num, None, None, None, "round_start", f"Round {round_num} begins.", {})

            for turn_pos, actor in enumerate(initiative_order):
                if actor.is_dead:
                    continue
                if not state.enemies_of(actor, include_downed=True):
                    break

                self._begin_turn(actor, state)

                # Death save at turn start (before ongoing AoE ticks add failures)
                resolve_death_save(self, state, actor, round_num, turn_pos)
                if actor.is_dead:
                    continue

                # Apply ongoing AoE effects at start of turn
                self._tick_active_effects(run, state, actor, round_num, turn_pos)
                if actor.is_dead:
                    continue

                if not conditions.can_take_turn(actor):
                    self._log_event(
                        run, round_num, turn_pos, actor.id, actor.name,
                        "skip",
                        f"{actor.name} cannot take actions.",
                        {"reason": "condition"},
                    )
                    continue

                self._execute_turn(run, state, actor, round_num, turn_pos)
                db.flush()

            # Check end-of-round
            for team in {c.team for c in state.creatures if c.team}:
                living_in_team = [c for c in state.all_living() if c.team == team]
                if not living_in_team:
                    self._log_event(run, _END_ROUND, None, None, None, "combat_end",
                                    f"Team '{team}' has been wiped out. Combat ends.", {})
                    run.status = "complete"
                    run.completed_at = datetime.now(UTC)
                    db.commit()
                    return

            initiative_order = [c for c in initiative_order if not c.is_dead]
            teams_alive = {c.team for c in initiative_order if c.team}
            if teams_alive and len(teams_alive) <= 1:
                self._log_event(run, _END_ROUND, None, None, None, "combat_end",
                                "Only one side remains. Combat ends.", {})
                run.status = "complete"
                run.completed_at = datetime.now(UTC)
                db.commit()
                return

        self._log_event(run, _END_ROUND, None, None, None, "combat_end",
                        f"Combat ended after {_MAX_ROUNDS} rounds (cap reached).", {})
        run.status = "complete"
        run.completed_at = datetime.now(UTC)
        db.commit()

    # ------------------------------------------------------------------
    # Turn execution
    # ------------------------------------------------------------------

    def _begin_turn(self, actor: CreatureState, state: CombatState) -> None:
        """Reset per-turn resources and resolve start-of-turn condition upkeep."""
        actor.movement_remaining = float(conditions.effective_speed(actor))
        actor.action_used = False
        actor.bonus_action_used = False
        actor.reaction_used = False          # reactions recover at start of your turn
        actor.attacks_this_action = 0
        actor.sneak_attack_used = False
        actor.disengaged = False
        actor.shield_ac_bonus = 0
        actor.zone_damage_this_turn = set()

        # Self-imposed stances (Dodge, Reckless) lapse at the start of your turn;
        # their roll-modifier side effects expire separately.
        expire_roll_modifiers(actor, "turn_start")
        conditions.clear_turn_start_conditions(actor)

        tick_transformations(actor)
        if actor.current_hp <= 0:
            clear_transformations(actor)

        # Auto-stand from prone: costs half speed
        if "prone" in actor.conditions:
            conditions.remove_condition(actor, "prone")
            stand_cost = actor.speed // 2
            actor.movement_remaining = max(0.0, actor.movement_remaining - stand_cost)

        # Release grapple if no living grappler still holds this creature
        if "grappled" in actor.conditions:
            still_grappled = any(
                actor.id in g.grappling
                for g in state.all_living()
                if not g.is_dead
            )
            if not still_grappled:
                conditions.remove_condition(actor, "grappled")

    def _execute_turn(self, run, state, actor, round_num, turn_pos):
        from engine.actions.base import ActionContext
        from engine.ai.simple import SimpleAI

        ctx = ActionContext(
            run=run, state=state, actor=actor,
            round_num=round_num, turn_pos=turn_pos, runner=self,
        )

        original_team = None
        ai = self._get_ai(run)
        if conditions.is_dominated_puppet(actor):
            controller_id = conditions.charm_controller_id(actor)
            controller = state.get_by_id(controller_id) if controller_id else None
            if controller and not controller.is_dead:
                ai = SimpleAI()
                original_team = actor.team
                actor.team = controller.team

        try:
            for action in ai.decide_turn(actor, state):
                action.execute(ctx)
        finally:
            if original_team is not None:
                actor.team = original_team

    # ------------------------------------------------------------------
    # Opportunity attacks
    # ------------------------------------------------------------------

    def _check_opportunity_attacks(
        self,
        run: CombatRun,
        state: CombatState,
        mover: CreatureState,
        from_cell: tuple[int, int],
        to_cell: tuple[int, int],
        round_num: int,
        turn_pos: int,
    ) -> None:
        """Trigger opportunity attacks from enemies the mover is leaving adjacency with."""
        if mover.disengaged:
            return
        grid = state.grid
        for enemy in list(state.enemies_of(mover, include_downed=True)):
            if enemy.reaction_used or enemy.is_dead:
                continue
            if not conditions.can_take_reactions(enemy):
                continue
            was_adjacent = grid.adjacent(from_cell, enemy.position)
            will_be_adjacent = grid.adjacent(to_cell, enemy.position)
            if was_adjacent and not will_be_adjacent:
                self._apply_opportunity_attack(
                    run, state, enemy, mover, round_num, turn_pos,
                    from_cell, to_cell,
                )

    def _apply_opportunity_attack(
        self,
        run: CombatRun,
        state: CombatState,
        attacker: CreatureState,
        target: CreatureState,
        round_num: int,
        turn_pos: int,
        from_cell: tuple[int, int],
        to_cell: tuple[int, int],
    ) -> None:
        """Execute a single opportunity attack."""
        attacker.reaction_used = True

        # Pick the attacker's best melee attack
        from engine.ai.monster_actions import is_save_action

        if attacker.creature_type == "monster" and attacker.raw.actions:
            melee_actions = [
                a for a in attacker.raw.actions
                if not is_save_action(a)
                and (a.get("attack_bonus") is not None or a.get("damage_dice"))
                and a.get("range", "5ft") == "5ft"
            ]
            attack_info = melee_actions[0] if melee_actions else (attacker.raw.actions[0] if attacker.raw.actions else {"source": "unarmed"})
        elif attacker.creature_type == "pc" and attacker.raw.equipment:
            melee_weapons = [
                item for item in attacker.raw.equipment
                if item.get("type") == "weapon" and item.get("equipped") and not item.get("ranged")
            ]
            attack_info = {"source": "weapon", "weapon": melee_weapons[0]} if melee_weapons else {"source": "unarmed"}
        else:
            attack_info = {"source": "unarmed"}

        attack_bonus, damage_dice, damage_type = self._resolve_attack_stats(attacker, attack_info)
        damage_mod = self._resolve_damage_modifier(attacker, attack_info)
        weapon_name = self._attack_name(attack_info)

        roll_result = resolve_attack_roll(attacker, target, "melee", self.roller)
        roll = roll_result.roll_kept
        crit = roll == 20 or conditions.melee_auto_crit(target, "melee")
        fumble = roll == 1
        total_attack = roll + attack_bonus
        hit = crit or (not fumble and total_attack >= target.ac)

        damage = 0
        mod_note: str | None = None
        if hit:
            dice_count, dice_sides = self._parse_dice(damage_dice)
            roll_count = dice_count * 2 if crit else dice_count
            rolls = self.roller.roll_dice(roll_count, dice_sides)
            damage = max(1, sum(rolls) + damage_mod)
            pre_mod = damage
            damage = apply_damage_modifiers(target, damage, damage_type)
            mod_note = format_damage_modifier_note(pre_mod, damage)
            hp_details = apply_damage(
                self, state, attacker, target, damage, is_crit=crit,
            )
            note = "CRIT! " if crit else ""
            dmg_text = f"for {damage} {damage_type} damage"
            if mod_note:
                dmg_text += f" ({mod_note})"
            desc = (f"OPPORTUNITY ATTACK: {note}{attacker.name} hits {target.name} with {weapon_name} "
                    f"{dmg_text} "
                    f"(roll {roll}+{attack_bonus}={total_attack} vs AC {target.ac}).")
            if hp_details.get(events.SUBJECT_DEAD):
                desc += f" {target.name} is dead!"
        else:
            fumble_note = "FUMBLE! " if fumble else ""
            desc = (f"OPPORTUNITY ATTACK: {fumble_note}{attacker.name} misses {target.name} with {weapon_name} "
                    f"(roll {roll}+{attack_bonus}={total_attack} vs AC {target.ac}).")

        oa_details: dict[str, Any] = {
            "subject_id": target.id, "roll": roll, "total": total_attack,
            "hit": hit, "crit": crit, "fumble": fumble,
            "damage": damage, "damage_type": damage_type,
            "subject_hp": target.current_hp, "subject_dead": target.is_dead,
            "mover_from": list(from_cell), "mover_to": list(to_cell),
        }
        if mod_note:
            oa_details["damage_breakdown"] = mod_note
        self._log_event(run, round_num, turn_pos, attacker.id, attacker.name,
                        "opportunity_attack", desc, oa_details)

        if hit:
            target.last_attacker_id = attacker.id
        if hit and target.is_dead:
            self._log_event(run, round_num, turn_pos, attacker.id, attacker.name,
                            "death", f"{target.name} has died.",
                            events.death_details(target))

    # ------------------------------------------------------------------
    # Two-weapon fighting
    # ------------------------------------------------------------------

    # ------------------------------------------------------------------
    # Reaction helpers
    # ------------------------------------------------------------------

    def _try_shield_reaction(
        self,
        run: CombatRun,
        state: CombatState,
        target: CreatureState,
        attack_total: int,
        round_num: int,
        turn_pos: int,
    ) -> None:
        """If target can cast Shield as a reaction and it would block this attack, do so."""
        if target.reaction_used or target.shield_ac_bonus > 0:
            return
        if attack_total < target.ac:
            return  # already a miss — no need
        if attack_total >= target.ac + 5:
            return  # even +5 AC won't block this hit

        shield_id = self._find_shield_spell_id(target, state)
        if shield_id is None:
            return

        # Expend a level-1 (minimum) spell slot
        slot_used = None
        for level_key in sorted((target.spell_slots or {}).keys(), key=int):
            slot = (target.spell_slots or {}).get(level_key, {})
            if slot.get("current", 0) > 0:
                slot_used = level_key
                break
        if slot_used is None:
            return

        target.spell_slots[slot_used]["current"] -= 1
        target.reaction_used = True
        target.shield_ac_bonus = 5

        self._log_event(run, round_num, turn_pos, target.id, target.name,
                        "reaction",
                        (f"{target.name} casts Shield as a reaction! "
                         f"+5 AC (now AC {target.ac + 5}) blocks attack roll {attack_total}."),
                        {"spell": "Shield", "ac_bonus": 5, "new_effective_ac": target.ac + 5,
                         "attack_total": attack_total})

    def _find_shield_spell_id(self, actor: CreatureState, state: CombatState) -> int | None:
        """Return the spell ID for Shield if the actor has it in their spell list."""
        for sid in (actor.raw.spell_list or []):
            if not isinstance(sid, int) or sid not in state.spells:
                continue
            if state.spells[sid].name.lower() == "shield":
                return sid
        return None

    @staticmethod
    def _has_uncanny_dodge(target: CreatureState) -> bool:
        """True if the target has Uncanny Dodge available as a reaction."""
        for r in (getattr(target.raw, "reactions", None) or []):
            if "uncanny dodge" in r.get("name", "").lower():
                return True
        return False

    @staticmethod
    def _has_evasion(target: CreatureState) -> bool:
        """True if target has Evasion (Rogue/Monk passive class feature)."""
        for f in (getattr(target.raw, "class_features", None) or []):
            if (f.get("action_type") == "passive"
                    and "evasion" in f.get("name", "").lower()):
                return True
        return False

    @staticmethod
    def _has_deflect_attack(target: CreatureState) -> bool:
        """True if target has Deflect Attack (Monk reaction)."""
        for r in (getattr(target.raw, "reactions", None) or []):
            if "deflect" in r.get("name", "").lower():
                return True
        return False

    def _hunters_mark_bonus(self, actor: CreatureState, target: CreatureState) -> int:
        for eff in target.active_effects:
            if eff.get("type") == "hunters_mark" and eff.get("source_actor_id") == actor.id:
                return sum(self.roller.roll_dice(1, 6))
        return 0

    @staticmethod
    def _can_divine_smite(actor: CreatureState) -> bool:
        """True if actor has Divine Smite in class features and available spell slots."""
        has_feature = any(
            "divine smite" in f.get("name", "").lower()
            for f in (getattr(actor.raw, "class_features", None) or [])
        )
        if not has_feature:
            return False
        return any(
            slot.get("current", 0) > 0
            for slot in (actor.spell_slots or {}).values()
        )

    def _apply_divine_smite(
        self,
        run: CombatRun,
        state: CombatState,
        actor: CreatureState,
        target: CreatureState,
        crit: bool,
        round_num: int,
        turn_pos: int,
    ) -> tuple[int, str]:
        """Expend the lowest available spell slot for Divine Smite; return (extra_damage, log_suffix)."""
        slot_key = None
        slot_level = 0
        for k in sorted((actor.spell_slots or {}).keys(), key=int):
            slot = actor.spell_slots[k]
            if slot.get("current", 0) > 0:
                slot_key = k
                slot_level = int(k)
                break
        if slot_key is None:
            return 0, ""

        actor.spell_slots[slot_key]["current"] -= 1
        smite_count = slot_level + 1  # L1 slot = 2d8, L2 = 3d8, …
        creature_subtype = (getattr(target.raw, "creature_subtype", None) or "").lower()
        if any(x in creature_subtype for x in ("undead", "fiend")):
            smite_count += 1  # +1d8 vs undead/fiends
        roll_count = smite_count * 2 if crit else smite_count
        rolls = self.roller.roll_dice(roll_count, 8)
        dmg = sum(rolls)

        self._log_event(run, round_num, turn_pos, actor.id, actor.name,
                        "divine_smite",
                        (f"{actor.name} channels Divine Smite (L{slot_level} slot) for "
                         f"{dmg} radiant damage ({smite_count}d8=[{', '.join(str(r) for r in rolls)}])."),
                        {"slot_level": slot_level, "smite_damage": dmg, "crit": crit})
        return dmg, f" + Divine Smite [{dmg} radiant]"

    def _get_sneak_attack_dice(
        self,
        actor: CreatureState,
        attack_info: dict,
        has_advantage: bool,
        has_disadvantage: bool,
        state: CombatState,
        target: CreatureState,
    ) -> int:
        """Return the number of Sneak Attack d6 dice to add (0 if not applicable)."""
        from engine.features.passives import SneakAttack
        from engine.features.scaling import pc_level

        for f in (getattr(actor.raw, "class_features", None) or []):
            if not (f.get("action_type") == "passive"
                    and "sneak attack" in f.get("name", "").lower()):
                continue
            # Weapon must be finesse or ranged
            source = attack_info.get("source", "")
            weapon = attack_info.get("weapon", {})
            props = weapon.get("properties") or []
            is_finesse = "finesse" in props
            is_ranged = weapon.get("ranged", False)
            if source == "unarmed":
                return 0  # unarmed is neither finesse nor ranged
            if source == "weapon" and not is_finesse and not is_ranged:
                return 0

            # Need advantage or an ally adjacent to target; no net disadvantage
            ally_adjacent = any(
                state.grid.adjacent(ally.position, target.position)
                for ally in state.living_allies_of(actor)
            )
            if not has_advantage and not ally_adjacent:
                return 0
            if has_disadvantage and not has_advantage:
                return 0

            return SneakAttack.dice_count(pc_level(actor))
        return 0  # no Sneak Attack feature found

    # ------------------------------------------------------------------
    # Channel Divinity feature implementations
    # ------------------------------------------------------------------

    # ------------------------------------------------------------------
    # Spell resolution helpers
    # ------------------------------------------------------------------

    def _gather_spell_targets(
        self,
        state: CombatState,
        actor: CreatureState,
        spell: Spell,
        target_id: int | None,
        action: dict | None = None,
    ) -> list[CreatureState]:
        """Return the list of CreatureState objects that this spell affects."""
        if spell.aoe_type:
            origin = spell_origin_from_action(state, actor, spell, target_id, action)
            direction = spell_direction_from_action(
                state, actor, spell, origin, target_id, action,
            )
            if (
                getattr(spell, "range_type", None) == "self"
                and spell.aoe_type in ("cone", "line")
                and target_id is None
                and not (action and action.get("aoe_direction"))
            ):
                seen: set[int] = set()
                merged: list[CreatureState] = []
                for dir_vec in AOE_DIRECTIONS:
                    for creature in gather_aoe_creature_targets(
                        state, actor, spell, origin, dir_vec,
                    ):
                        if creature.id not in seen:
                            seen.add(creature.id)
                            merged.append(creature)
                return merged
            return gather_aoe_creature_targets(state, actor, spell, origin, direction)
        else:
            target = state.get_by_id(target_id) if target_id else None
            if (
                target
                and not target.is_dead
                and self._is_valid_spell_target(actor, spell, target)
            ):
                return [target]
            return []

    def _is_valid_spell_target(
        self,
        actor: CreatureState,
        spell: Spell,
        target: CreatureState,
    ) -> bool:
        """Check faction targeting rules (enemy / ally / self / any)."""
        is_self = target.id == actor.id
        is_ally = bool(actor.team and target.team == actor.team)
        is_enemy = bool(
            actor.team and target.team and target.team != actor.team
        )

        if spell.target_type == "self":
            return is_self
        if spell.target_type == "ally":
            return is_ally or is_self
        if spell.target_type == "enemy":
            return is_enemy and not is_making_death_saves(target)
        if spell.target_type == "any":
            return True
        return False

    def _spell_kind(self, spell: Spell) -> str:
        if spell.attack_type:
            return "attack"
        if spell.save_ability:
            return "save"
        if spell.healing_dice:
            return "heal"
        if any(e.get("type") == "auto_hit" for e in (spell.effects or [])):
            return "auto_hit"
        return "utility"

    def _format_spell_cast_description(
        self,
        actor: CreatureState,
        spell: Spell,
        target_label: str,
        result: dict[str, Any],
        level_suffix: str,
    ) -> str:
        """Build a combat-log description with roll/save details for a single target."""
        base = f"{actor.name} casts {spell.name}{level_suffix}"
        dmg_type = spell.damage_type or "damage"

        if spell.attack_type:
            bonus = result.get("attack_bonus", 0)
            roll = result.get("roll", 0)
            total = result.get("total", 0)
            crit = result.get("crit", False)
            fumble = result.get("fumble", False)
            target_ac = result.get("subject_ac", 0)
            if result.get("blocked"):
                return f"{base} at {target_label}, but line of sight is blocked."
            if result.get("hit"):
                note = "CRITICAL HIT! " if crit else ""
                damage = result.get("damage", 0)
                breakdown = result.get("damage_breakdown")
                dmg_text = f"for {damage} {dmg_type} damage"
                if breakdown:
                    dmg_text += f" ({breakdown})"
                desc = (
                    f"{note}{base} hits {target_label} {dmg_text} "
                    f"(roll {roll}+{bonus}={total} vs AC {target_ac})."
                )
            else:
                fumble_note = "FUMBLE! " if fumble else ""
                desc = (
                    f"{fumble_note}{base} misses {target_label} "
                    f"(roll {roll}+{bonus}={total} vs AC {target_ac})."
                )
        elif spell.save_ability:
            save_roll = result.get("save_roll", 0)
            dc = result.get("dc", 0)
            saved = result.get("saved", False)
            ability = spell.save_ability[:3].upper()
            outcome = "success" if saved else "fail"
            if result.get("damage") or result.get("damage_breakdown"):
                breakdown = result.get("damage_breakdown")
                dmg_text = f"for {result.get('damage', 0)} {dmg_type} damage"
                if breakdown:
                    dmg_text += f" ({breakdown})"
                desc = (
                    f"{base} hits {target_label} {dmg_text} "
                    f"({ability} save {save_roll} vs DC {dc}, {outcome})."
                )
            else:
                desc = (
                    f"{base} on {target_label} "
                    f"({ability} save {save_roll} vs DC {dc}, {outcome})."
                )
        elif spell.healing_dice:
            healing = result.get("healing", 0)
            if healing:
                desc = f"{base} on {target_label}, restoring {healing} HP."
            else:
                desc = f"{base} on {target_label}, but {target_label} is already at full health."
        elif result.get("auto_hit") or (
            result.get("hit") and (result.get("damage") or result.get("damage_breakdown"))
            and not spell.attack_type and not spell.save_ability
        ):
            damage = result.get("damage", 0)
            breakdown = result.get("damage_breakdown")
            dmg_text = f"for {damage} {dmg_type} damage"
            if breakdown:
                dmg_text += f" ({breakdown})"
            desc = f"{base} hits {target_label} {dmg_text} (auto-hit)."
        else:
            desc = f"{base} targeting {target_label}."

        if result.get("subject_dead"):
            desc += f" {result.get('subject_name', target_label)} is dead!"
        return desc

    def _format_multi_target_spell_description(
        self,
        actor: CreatureState,
        spell: Spell,
        all_results: list[dict[str, Any]],
        level_suffix: str,
    ) -> str:
        """Build combat-log text with per-target roll/save details for AoE spells."""
        base = f"{actor.name} casts {spell.name}{level_suffix}"
        dmg_type = spell.damage_type or "damage"
        ability = spell.save_ability[:3].upper() if spell.save_ability else None
        parts: list[str] = []

        for r in all_results:
            name = r.get("subject_name", "?")
            if spell.save_ability and r.get("save_roll") is not None:
                outcome = "success" if r.get("saved") else "fail"
                damage = r.get("damage", 0)
                damage = r.get("damage", 0)
                dmg_part = f"{damage} {dmg_type}"
                if r.get("damage_breakdown"):
                    dmg_part += f" ({r['damage_breakdown']})"
                parts.append(
                    f"{name}: {ability} {r['save_roll']} vs DC {r.get('dc', '?')} "
                    f"{outcome}, {dmg_part}"
                )
            elif spell.attack_type and r.get("roll") is not None:
                bonus = r.get("attack_bonus", 0)
                total = r.get("total", 0)
                ac = r.get("subject_ac", 0)
                if r.get("hit"):
                    dmg_part = f"{r.get('damage', 0)} {dmg_type}"
                    if r.get("damage_breakdown"):
                        dmg_part += f" ({r['damage_breakdown']})"
                    parts.append(
                        f"{name}: hit (roll {r['roll']}+{bonus}={total} vs AC {ac}), "
                        f"{dmg_part}"
                    )
                else:
                    parts.append(
                        f"{name}: miss (roll {r['roll']}+{bonus}={total} vs AC {ac})"
                    )
            elif r.get("damage"):
                dmg_part = f"{r['damage']} {dmg_type}"
                if r.get("damage_breakdown"):
                    dmg_part += f" ({r['damage_breakdown']})"
                parts.append(f"{name}: {dmg_part}")
            elif r.get("healing"):
                parts.append(f"{name}: +{r['healing']} HP")

        desc = f"{base} — " + "; ".join(parts) if parts else f"{base} at {len(all_results)} targets."
        dead = [r["subject_name"] for r in all_results if r.get("subject_dead")]
        if dead:
            desc += f" {' and '.join(dead)} {'is' if len(dead) == 1 else 'are'} dead!"
        return desc

    def _build_spell_event_details(
        self,
        spell: Spell,
        spell_id: int | None,
        target_id: int | None,
        all_results: list[dict[str, Any]],
        n_targets: int,
        total_damage: int,
        total_healing: int,
        aoe_meta: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Build spell_cast event details mirroring weapon attack payloads."""
        details: dict[str, Any] = {
            "spell_id": spell_id,
            "spell": spell.name,
            "level": spell.level,
            "spell_kind": self._spell_kind(spell),
            "subject_id": target_id,
            "aoe": spell.aoe_type is not None,
            "targets": [r.get("subject_id") for r in all_results],
            "total_damage": total_damage,
            "total_healing": total_healing,
        }
        if spell.attack_type:
            details["attack_mode"] = (
                "melee" if spell.attack_type == "melee_spell" else "ranged"
            )
        if spell.save_ability:
            details["save_ability"] = spell.save_ability
        if spell.damage_type:
            details["damage_type"] = spell.damage_type

        if n_targets == 1 and all_results:
            r = all_results[0]
            details["subject_id"] = r.get("subject_id", target_id)
            details["subject_hp"] = r.get("subject_hp")
            details["subject_dead"] = r.get("subject_dead", False)
            details["hit"] = r.get("hit", False)
            if r.get("roll") is not None:
                details["roll"] = r["roll"]
            if r.get("total") is not None:
                details["total"] = r["total"]
            if r.get("attack_bonus") is not None:
                details["attack_bonus"] = r["attack_bonus"]
            if r.get("crit"):
                details["crit"] = True
            if r.get("fumble"):
                details["fumble"] = True
            if r.get("auto_hit"):
                details["auto_hit"] = True
            if r.get("auto_hit"):
                details["auto_hit"] = True
            if "damage" in r:
                details["damage"] = r["damage"]
            if r.get("damage_dice"):
                details["damage_dice"] = r["damage_dice"]
            if r.get("damage_rolls") is not None:
                details["damage_rolls"] = r["damage_rolls"]
            if r.get("damage_modifier") is not None:
                details["damage_modifier"] = r["damage_modifier"]
            if r.get("damage_breakdown"):
                details["damage_breakdown"] = r["damage_breakdown"]
            if r.get("healing"):
                details["healing"] = r["healing"]
            if r.get("save_roll") is not None:
                details["save_roll"] = r["save_roll"]
            if r.get("dc") is not None:
                details["dc"] = r["dc"]
            if "saved" in r:
                details["saved"] = r["saved"]
        elif all_results:
            details["results"] = all_results

        if aoe_meta:
            details.update(aoe_meta)

        return details

    def _get_aoe_origin(
        self,
        state: CombatState,
        actor: CreatureState,
        spell: Spell,
        target_id: int | None,
        action: dict | None = None,
    ) -> tuple[int, int]:
        return spell_origin_from_action(state, actor, spell, target_id, action)

    def _log_creature_move(
        self,
        run: CombatRun,
        round_num: int,
        turn_pos: int,
        mover: CreatureState,
        from_pos: tuple[int, int],
        to_pos: tuple[int, int],
        description: str | None = None,
    ) -> None:
        self._log_event(
            run, round_num, turn_pos, mover.id, mover.name,
            "move",
            description or (
                f"{mover.name} moves from {_cell_label(from_pos)} to {_cell_label(to_pos)}."
            ),
            {
                "from": list(from_pos),
                "to": list(to_pos),
                "path": [list(from_pos), list(to_pos)],
            },
        )

    def _resolve_spell_on_target(
        self,
        run: CombatRun,
        state: CombatState,
        actor: CreatureState,
        spell: Spell,
        target: CreatureState,
        round_num: int,
        turn_pos: int,
        action: dict | None = None,
    ) -> dict[str, Any]:
        """Apply one spell to one target. Returns a result dict."""
        result: dict[str, Any] = {
            "subject_id": target.id,
            "subject_name": target.name,
            "hit": False,
            "saved": False,
            "damage": 0,
            "healing": 0,
            "conditions_applied": [],
            "subject_hp": target.current_hp,
            "subject_dead": False,
        }

        # LOS check for ranged spells (attack and save)
        if spell.range_type == "ranged" and not spell.aoe_type:
            if not state.grid.has_line_of_sight(actor.position, target.position):
                result["blocked"] = True
                return result
            if spell.range_ft:
                range_cells = spell.range_ft // 5
                if state.grid.distance(actor.position, target.position) > range_cells:
                    result["blocked"] = True
                    result["out_of_range"] = True
                    return result

        if spell.attack_type:
            # Attack roll spell
            attack_bonus = self._spell_attack_bonus(actor)
            result["attack_bonus"] = attack_bonus
            result["subject_ac"] = target.ac

            mode = spell.attack_type or "ranged_spell"
            roll_result = resolve_attack_roll(actor, target, mode, self.roller)
            roll = roll_result.roll_kept
            fumble = roll == 1
            crit = roll == 20 or conditions.melee_auto_crit(target, mode)

            total = roll + attack_bonus
            hit = crit or (not fumble and total >= target.ac)
            result["hit"] = hit
            result["roll"] = roll
            result["total"] = total
            result["crit"] = crit
            result["fumble"] = fumble

            if hit:
                dmg_info = self._roll_spell_damage(actor, spell, crit=crit)
                damage = dmg_info["total"]
                result["damage_dice"] = dmg_info["dice_expr"]
                result["damage_rolls"] = dmg_info["rolls"]
                result["damage_modifier"] = dmg_info["modifier"]
                breakdown = dmg_info["breakdown"]
                result["damage_crit"] = crit
                hp = self._deal_damage(
                    state, actor, target, damage, spell.damage_type or "force",
                )
                damage = hp.get("damage", damage)
                result["damage"] = damage
                if hp.get("damage_modifier_note"):
                    breakdown = f"{breakdown}, {hp['damage_modifier_note']}"
                result["damage_breakdown"] = breakdown

                if target.is_concentrating and damage > 0:
                    conc = self._try_concentration_break(
                        state, target, damage, run, round_num, turn_pos,
                    )
                    if conc:
                        result["_concentration_pending"] = conc

                # Conditions on hit
                self._apply_conditions(state, actor, spell, target, result)

                # Special effects on hit
                self._handle_special_effects(state, actor, spell, target, damage)

                # Secondary damage (e.g. Acid Arrow)
                if spell.secondary_damage_dice:
                    sec_dmg = self.roller.parse_and_roll(spell.secondary_damage_dice)
                    sec_hp = self._deal_damage(
                        state, actor, target, sec_dmg,
                        spell.secondary_damage_type or "acid",
                    )
                    result["damage"] += sec_hp.get("damage", sec_dmg)

        elif spell.save_ability:
            # Saving throw spell
            dc = self._spell_save_dc(actor)
            result["dc"] = dc
            save_roll = self._roll_save(target, spell.save_ability)
            saved = save_roll >= dc
            result["saved"] = saved
            result["save_roll"] = save_roll

            if spell.damage_dice:
                dmg_info = self._roll_spell_damage(actor, spell)
                full_damage = dmg_info["total"]
                has_evasion = (
                    spell.save_ability == "dexterity"
                    and self._has_evasion(target)
                )
                if saved:
                    if has_evasion:
                        damage = 0  # Evasion: no damage on successful DEX save
                    else:
                        damage = full_damage // 2 if spell.damage_on_save_half else 0
                else:
                    if has_evasion:
                        damage = full_damage // 2  # Evasion: half on failed DEX save
                    else:
                        damage = full_damage

                if damage > 0:
                    result["damage_dice"] = dmg_info["dice_expr"]
                    result["damage_rolls"] = dmg_info["rolls"]
                    result["damage_modifier"] = dmg_info["modifier"]
                    breakdown = dmg_info["breakdown"]
                    if (saved and spell.damage_on_save_half and damage != full_damage) or \
                       (not saved and has_evasion):
                        breakdown = f"{breakdown}, halved (Evasion)" if has_evasion else f"{breakdown}, halved"
                    elif saved and has_evasion:
                        breakdown = f"{breakdown} (Evasion, no damage)"
                    hp = self._deal_damage(
                        state, actor, target, damage, spell.damage_type or "force",
                    )
                    damage = hp.get("damage", damage)
                    result["damage"] = damage
                    if hp.get("damage_modifier_note"):
                        breakdown = f"{breakdown}, {hp['damage_modifier_note']}"
                    result["damage_breakdown"] = breakdown
                    if target.is_concentrating and damage > 0:
                        conc = self._try_concentration_break(
                            state, target, damage, run, round_num, turn_pos,
                        )
                        if conc:
                            result["_concentration_pending"] = conc

            if not saved:
                self._apply_conditions(state, actor, spell, target, result)
                self._handle_special_effects(state, actor, spell, target, result.get("damage", 0))
                if spell_effect(spell, "push"):
                    origin = spell_origin_from_action(
                        state, actor, spell,
                        action.get("target_id") if action else None,
                        action,
                    )
                    apply_push_away(
                        self, run, state, actor, target, spell, origin,
                        round_num, turn_pos,
                    )

        elif spell.healing_dice:
            # Healing spell — skip targets already at full HP
            if not target.is_dead and target.current_hp < target.max_hp:
                healing = self.roller.parse_and_roll(spell.healing_dice)
                if spell.add_spellcasting_mod_to_heal:
                    healing = max(0, healing + self._spellcasting_mod(actor))
                before = target.current_hp
                target.current_hp = min(target.max_hp, target.current_hp + max(0, healing))
                result["healing"] = target.current_hp - before
                result["hit"] = True

        else:
            # Utility / buff spell (no attack/save/heal/auto-hit at per-target resolve)
            self._handle_special_effects(state, actor, spell, target, 0)
            self._apply_conditions(state, actor, spell, target, result)
            result["hit"] = True

        result["subject_hp"] = target.current_hp
        result["subject_dead"] = target.is_dead
        return result

    def _apply_conditions(
        self,
        state: CombatState,
        actor: CreatureState,
        spell: Spell,
        target: CreatureState,
        result: dict,
    ) -> None:
        """Append spell conditions to target and register as active effects."""
        for cond in (spell.conditions or []):
            if conditions.add_condition(
                target, cond,
                source_actor_id=actor.id,
                spell_id=getattr(spell, "id", None),
                duration_rounds=spell.duration_rounds,
                concentration=spell.concentration,
            ):
                result["conditions_applied"].append(cond)

    def _handle_special_effects(
        self,
        state: CombatState,
        actor: CreatureState,
        spell: Spell,
        target: CreatureState,
        damage_dealt: int,
    ) -> None:
        """Process data-driven effects[] entries."""
        for eff in (spell.effects or []):
            eff_type = eff.get("type")

            if eff_type in ("grant_advantage_attacks_against", "bless_die", "bane_die",
                            "speed_reduction_ft", "prevent_healing", "disadvantage_on_str_attacks",
                            "disadvantage_on_next_attack", "save_penalty_die", "attack_penalty_die",
                            "bestow_curse"):
                target.active_effects.append({
                    **eff,
                    "source_actor_id": actor.id,
                    "spell_id": getattr(spell, "id", None),
                    "duration_rounds": eff.get("duration_rounds", spell.duration_rounds),
                    "concentration": spell.concentration,
                })

            elif eff_type == "caster_heal_fraction" and damage_dealt > 0:
                fraction = eff.get("fraction", 0.5)
                healing = int(damage_dealt * fraction)
                actor.current_hp = min(actor.max_hp, actor.current_hp + healing)

            elif eff_type == "invisible_persistent":
                if "invisible" not in target.conditions:
                    target.conditions.append("invisible")
                target.active_effects.append({
                    **eff,
                    "source_actor_id": actor.id,
                    "spell_id": getattr(spell, "id", None),
                    "duration_rounds": spell.duration_rounds,
                    "concentration": spell.concentration,
                })

    def _deal_damage(
        self,
        state: CombatState,
        actor: CreatureState,
        target: CreatureState,
        damage: int,
        damage_type: str,
        *,
        is_crit: bool = False,
    ) -> dict[str, Any]:
        pre_mod = damage
        damage = apply_damage_modifiers(target, damage, damage_type)
        details = apply_damage(self, state, actor, target, damage, is_crit=is_crit)
        details["damage"] = damage
        note = format_damage_modifier_note(pre_mod, damage)
        if note:
            details["damage_modifier_note"] = note
        return details

    def _try_concentration_break(
        self,
        state: CombatState,
        target: CreatureState,
        damage: int,
        run: CombatRun | None = None,
        round_num: int | None = None,
        turn_pos: int | None = None,
    ) -> dict[str, Any] | None:
        """Roll CON save; break concentration on failure. Returns log payload or None."""
        dc = max(10, damage // 2)
        con_roll = self.roller.roll(20) + target.con_mod
        profs = getattr(target.raw, "saving_throw_proficiencies", None) or []
        if "constitution" in profs:
            con_roll += target.raw.proficiency_bonus
        if con_roll < dc:
            zones_removed = self._break_concentration(
                state, target, run, round_num, turn_pos, log_zone_removals=False,
            )
            return {
                "subject_id": target.id,
                "subject_name": target.name,
                "dc": dc,
                "roll": con_roll,
                "zones_removed": zones_removed,
            }
        return None

    def _log_concentration_break(
        self,
        run: CombatRun,
        round_num: int,
        turn_pos: int,
        info: dict[str, Any],
    ) -> None:
        name = info["subject_name"]
        con_roll = info["roll"]
        dc = info["dc"]
        self._log_event(
            run, round_num, turn_pos, info["subject_id"], name,
            "concentration_break",
            f"{name}'s concentration is broken! (CON save {con_roll} vs DC {dc}).",
            {"dc": dc, "roll": con_roll, "actor_conditions_removed": ["concentrating"]},
        )
        for geff in info.get("zones_removed") or []:
            self._log_zone_removed(run, round_num, turn_pos, geff, "concentration")

    @staticmethod
    def _add_concentrating_condition(actor: CreatureState) -> None:
        if "concentrating" not in actor.conditions:
            actor.conditions.append("concentrating")

    @staticmethod
    def _remove_concentrating_condition(actor: CreatureState) -> None:
        if "concentrating" in actor.conditions:
            actor.conditions.remove("concentrating")

    def _break_concentration(
        self,
        state: CombatState,
        actor: CreatureState,
        run: CombatRun | None = None,
        round_num: int | None = None,
        turn_pos: int | None = None,
        *,
        log_zone_removals: bool = True,
    ) -> list[dict[str, Any]]:
        """End the actor's concentration and remove sourced conditions/effects."""
        actor.is_concentrating = False
        actor.concentrating_spell_id = None
        self._remove_concentrating_condition(actor)

        # Remove concentration-based effects from all creatures
        for creature in state.creatures:
            to_remove = [
                e for e in creature.active_effects
                if e.get("concentration") and e.get("source_actor_id") == actor.id
            ]
            for e in to_remove:
                creature.active_effects.remove(e)
                if e.get("type") == "condition":
                    cond = e.get("condition")
                    if cond:
                        conditions.remove_condition(creature, cond)

        # Remove global AoE effects from this caster
        zones_to_remove = [
            e for e in state.global_effects
            if e.get("concentration") and e.get("source_actor_id") == actor.id
        ]
        if log_zone_removals and run is not None:
            for geff in zones_to_remove:
                if self._zone_is_condition_zone(geff):
                    for creature in state.creatures:
                        self._remove_zone_condition(
                            run, creature, geff, round_num, turn_pos,
                        )
                self._log_zone_removed(run, round_num, turn_pos, geff, "concentration")
        state.global_effects = [
            e for e in state.global_effects
            if not (e.get("concentration") and e.get("source_actor_id") == actor.id)
        ]
        return zones_to_remove

    # ------------------------------------------------------------------
    # Persistent zone helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _zone_cell_set(geff: dict) -> set[tuple[int, int]]:
        cells = geff.get("cells")
        if not cells:
            return set()
        return {tuple(c) for c in cells}

    def _position_in_zone(
        self,
        position: tuple[int, int],
        geff: dict,
        grid: GridMap,
        source: CreatureState,
    ) -> bool:
        if geff.get("is_aura"):
            radius_cells = geff.get("aoe_size_ft", 0) // 5
            return grid.distance(position, source.position) <= radius_cells
        cell_set = self._zone_cell_set(geff)
        if cell_set:
            return position in cell_set
        origin = geff.get("position", source.position)
        radius_cells = geff.get("aoe_size_ft", 0) // 5
        return grid.distance(position, origin) <= radius_cells

    def _creature_in_zone(
        self,
        actor: CreatureState,
        geff: dict,
        grid: GridMap,
        source: CreatureState,
    ) -> bool:
        return self._position_in_zone(actor.position, geff, grid, source)

    def _zone_affects_creature(
        self,
        actor: CreatureState,
        geff: dict,
        source: CreatureState,
    ) -> bool:
        if actor.id == source.id:
            return False
        is_ally = bool(actor.team and source.team and actor.team == source.team)
        if is_ally and not geff.get("aoe_affects_allies", True):
            return False
        if not is_ally and not geff.get("aoe_affects_enemies", True):
            return False
        return True

    def _zone_triggers_on_turn_start(self, geff: dict) -> bool:
        effect_types = geff.get("effect_types")
        if not effect_types:
            return bool(geff.get("damage_dice"))
        return any(
            t in (
                "aoe_damage_on_start",
                "aoe_damage_on_enter_or_start",
                "caster_aura_damage_on_enter_or_start",
                "aoe_condition_while_inside",
            )
            for t in effect_types
        )

    def _zone_triggers_on_enter(self, geff: dict) -> bool:
        effect_types = geff.get("effect_types")
        if not effect_types:
            return False
        return any(
            t in (
                "aoe_damage_on_enter_or_start",
                "caster_aura_damage_on_enter_or_start",
                "aoe_condition_while_inside",
            )
            for t in effect_types
        )

    def _zone_is_condition_zone(self, geff: dict) -> bool:
        return "aoe_condition_while_inside" in (geff.get("effect_types") or [])

    def _zone_eligible_creature(
        self,
        actor: CreatureState,
        geff: dict,
        source: CreatureState,
    ) -> bool:
        if self._zone_is_condition_zone(geff):
            is_ally = bool(actor.team and source.team and actor.team == source.team)
            if actor.id == source.id:
                return geff.get("aoe_affects_allies", True)
            if is_ally:
                return geff.get("aoe_affects_allies", True)
            return geff.get("aoe_affects_enemies", True)
        return self._zone_affects_creature(actor, geff, source)

    def _apply_zone_condition(
        self,
        run: CombatRun,
        state: CombatState,
        bearer: CreatureState,
        geff: dict,
        source: CreatureState,
        round_num: int,
        turn_pos: int,
    ) -> None:
        cond = geff.get("zone_condition")
        if not cond:
            return
        if cond in bearer.conditions:
            return
        if conditions.add_condition(
            bearer, cond,
            source_actor_id=source.id,
            spell_id=geff.get("spell_id"),
            duration_rounds=-1,
            concentration=geff.get("concentration", False),
        ):
            self._log_event(
                run, round_num, turn_pos, bearer.id, bearer.name,
                "condition_applied",
                f"{bearer.name} is {cond.replace('_', ' ')}.",
                {
                    "condition": cond,
                    **events.subject_state(
                        bearer.id,
                        name=bearer.name,
                        conditions_added=[cond],
                    ),
                },
            )

    def _remove_zone_condition(
        self,
        run: CombatRun,
        bearer: CreatureState,
        geff: dict,
        round_num: int,
        turn_pos: int,
    ) -> None:
        cond = geff.get("zone_condition")
        if not cond or cond not in bearer.conditions:
            return
        conditions.remove_condition(bearer, cond)
        self._log_event(
            run, round_num, turn_pos, bearer.id, bearer.name,
            "condition_expired",
            f"{bearer.name} is no longer {cond.replace('_', ' ')}.",
            {
                "condition": cond,
                **events.subject_state(
                    bearer.id,
                    name=bearer.name,
                    conditions_removed=[cond],
                ),
            },
        )

    def _sync_condition_zones_for_creature(
        self,
        run: CombatRun,
        state: CombatState,
        creature: CreatureState,
        round_num: int,
        turn_pos: int,
    ) -> None:
        """Apply or remove zone-sourced conditions based on current position."""
        for geff in state.global_effects:
            if not self._zone_is_condition_zone(geff):
                continue
            source = state.get_by_id(geff["source_actor_id"])
            if source is None or source.is_dead:
                continue
            in_zone = self._creature_in_zone(creature, geff, state.grid, source)
            eligible = self._zone_eligible_creature(creature, geff, source)
            cond = geff.get("zone_condition")
            if in_zone and eligible:
                self._apply_zone_condition(
                    run, state, creature, geff, source, round_num, turn_pos,
                )
            elif cond and cond in creature.conditions:
                self._remove_zone_condition(run, creature, geff, round_num, turn_pos)

    def _apply_condition_zone_to_occupants(
        self,
        run: CombatRun,
        state: CombatState,
        geff: dict,
        round_num: int,
        turn_pos: int,
    ) -> None:
        source = state.get_by_id(geff["source_actor_id"])
        if source is None:
            return
        for creature in state.creatures:
            if creature.is_dead:
                continue
            if not self._zone_eligible_creature(creature, geff, source):
                continue
            if self._creature_in_zone(creature, geff, state.grid, source):
                self._apply_zone_condition(
                    run, state, creature, geff, source, round_num, turn_pos,
                )

    def _log_zone_created(
        self,
        run: CombatRun,
        round_num: int,
        turn_pos: int,
        caster: CreatureState,
        geff: dict,
    ) -> None:
        self._log_event(
            run, round_num, turn_pos, caster.id, caster.name,
            "zone_created",
            f"{caster.name}'s {geff.get('spell_name', 'zone')} appears on the battlefield.",
            {
                "zone_id": geff.get("zone_id"),
                "spell_name": geff.get("spell_name"),
                "spell_id": geff.get("spell_id"),
                "source_actor_id": geff.get("source_actor_id"),
                "aoe_type": geff.get("aoe_type"),
                "aoe_size_ft": geff.get("aoe_size_ft"),
                "is_aura": geff.get("is_aura", False),
                "cells": geff.get("cells", []),
                "damage_type": geff.get("damage_type"),
            },
        )

    def _log_zone_removed(
        self,
        run: CombatRun,
        round_num: int | None,
        turn_pos: int | None,
        geff: dict,
        reason: str,
    ) -> None:
        spell_name = geff.get("spell_name", "zone")
        self._log_event(
            run, round_num, turn_pos, None, None,
            "zone_removed",
            f"{spell_name} fades away ({reason.replace('_', ' ')}).",
            {"zone_id": geff.get("zone_id"), "reason": reason},
        )

    def _log_saving_throw(
        self,
        run: CombatRun,
        round_num: int,
        turn_pos: int,
        *,
        subject_id: int,
        subject_name: str,
        caster_id: int,
        spell_name: str,
        spell_id: int | None,
        save_ability: str,
        result: dict[str, Any],
        source: str,
    ) -> None:
        save_roll = result.get("save_roll", 0)
        dc = result.get("dc", 0)
        saved = result.get("saved", False)
        damage = result.get("damage", 0)
        damage_type = result.get("damage_type", "damage")
        ability = save_ability[:3].upper()
        outcome = "success" if saved else "fail"
        breakdown = result.get("damage_breakdown")
        conditions_applied = result.get("conditions_applied") or []
        cond_suffix = ""
        if conditions_applied and not saved:
            labels = ", ".join(c.replace("_", " ") for c in conditions_applied)
            cond_suffix = f" and is {labels}."
        if damage > 0 or breakdown:
            desc = (
                f"{subject_name} makes a {ability} save: {save_roll} vs DC {dc} "
                f"({outcome}), takes {damage} {damage_type} damage."
            )
            if breakdown:
                desc = desc.replace(
                    f"takes {damage} {damage_type} damage.",
                    f"takes {damage} {damage_type} damage ({breakdown}).",
                )
            if cond_suffix:
                desc = desc.rstrip(".") + cond_suffix
        else:
            desc = (
                f"{subject_name} makes a {ability} save: {save_roll} vs DC {dc} "
                f"({outcome}){cond_suffix or '.'}"
            )
        details: dict[str, Any] = {
            "save_roll": save_roll,
            "dc": dc,
            "saved": saved,
            "save_ability": save_ability,
            "spell_name": spell_name,
            "spell_id": spell_id,
            "caster_id": caster_id,
            "damage": damage,
            "damage_type": damage_type,
            "source": source,
            **events.subject_state(
                subject_id,
                hp=result.get("subject_hp"),
                dead=result.get("subject_dead", False),
            ),
        }
        if conditions_applied and not saved:
            details["subject_conditions_added"] = list(conditions_applied)
        if breakdown:
            details["damage_breakdown"] = breakdown
        self._log_event(
            run, round_num, turn_pos, subject_id, subject_name,
            "saving_throw", desc, details,
        )

    def _roll_zone_damage(self, dice_expr: str) -> dict[str, Any]:
        total = self.roller.parse_and_roll(dice_expr)
        return {
            "total": total,
            "breakdown": format_damage_breakdown(dice_expr, [], 0, total=total),
        }

    def _apply_zone_damage(
        self,
        run: CombatRun,
        state: CombatState,
        actor: CreatureState,
        geff: dict,
        source: CreatureState,
        round_num: int,
        turn_pos: int,
    ) -> bool:
        """Apply zone damage once per turn per zone. Returns True if actor died."""
        zone_key = str(geff.get("zone_id", ""))
        if zone_key in actor.zone_damage_this_turn:
            return False
        if not geff.get("damage_dice"):
            return False

        actor.zone_damage_this_turn.add(zone_key)

        damage = 0
        saved = False
        save_roll = 0
        dc = geff.get("dc", 0)
        breakdown = ""
        damage_type = geff.get("damage_type", "force")

        if geff.get("save_ability") and geff.get("dc"):
            save_roll = self._roll_save(actor, geff["save_ability"])
            saved = save_roll >= dc
            dmg_info = self._roll_zone_damage(geff["damage_dice"])
            full_dmg = dmg_info["total"]
            breakdown = dmg_info["breakdown"]
            has_evasion = (
                geff.get("save_ability") == "dexterity"
                and self._has_evasion(actor)
            )
            if saved:
                if has_evasion:
                    damage = 0  # Evasion: no damage on successful DEX save
                else:
                    damage = full_dmg // 2 if geff.get("damage_on_save_half") else 0
                if damage and breakdown:
                    breakdown = f"{breakdown}, halved"
            else:
                if has_evasion:
                    damage = full_dmg // 2
                    breakdown = f"{breakdown}, halved (Evasion)"
                else:
                    damage = full_dmg
        else:
            dmg_info = self._roll_zone_damage(geff["damage_dice"])
            damage = dmg_info["total"]
            breakdown = dmg_info["breakdown"]

        if damage > 0:
            hp = self._deal_damage(state, source, actor, damage, damage_type)
            damage = hp.get("damage", damage)
            if hp.get("damage_modifier_note"):
                breakdown = (
                    f"{breakdown}, {hp['damage_modifier_note']}"
                    if breakdown
                    else hp["damage_modifier_note"]
                )
            dealt = True
        else:
            dealt = False

        result: dict[str, Any] = {
            "save_roll": save_roll if geff.get("save_ability") else None,
            "dc": dc if geff.get("save_ability") else None,
            "saved": saved,
            "damage": damage,
            "damage_breakdown": breakdown or None,
            "damage_type": damage_type,
            "subject_hp": actor.current_hp,
            "subject_dead": actor.is_dead,
        }
        if geff.get("save_ability"):
            self._log_saving_throw(
                run, round_num, turn_pos,
                subject_id=actor.id,
                subject_name=actor.name,
                caster_id=source.id,
                spell_name=geff.get("spell_name", "spell"),
                spell_id=geff.get("spell_id"),
                save_ability=geff["save_ability"],
                result=result,
                source="zone",
            )
        elif dealt:
            # Log even when post-mod damage is 0 (e.g. immunity) so the tick is visible.
            dmg_text = f"{damage} {damage_type} damage"
            if breakdown:
                dmg_text += f" ({breakdown})"
            self._log_event(
                run, round_num, turn_pos, actor.id, actor.name,
                "aoe_damage",
                f"{actor.name} takes {dmg_text} "
                f"from {geff.get('spell_name', 'spell')}.",
                {
                    "damage": damage,
                    "damage_type": damage_type,
                    "damage_breakdown": breakdown or None,
                    **events.subject_state(
                        actor.id, hp=actor.current_hp, dead=actor.is_dead,
                    ),
                },
            )

        if actor.is_dead:
            self._log_event(run, round_num, turn_pos, actor.id, actor.name,
                            "death", f"{actor.name} has died.",
                            events.death_details(actor))
            return True
        return False

    def _check_zone_leave_on_move(
        self,
        run: CombatRun,
        state: CombatState,
        actor: CreatureState,
        old_pos: tuple[int, int],
        new_pos: tuple[int, int],
        round_num: int,
        turn_pos: int,
    ) -> None:
        if old_pos == new_pos:
            return
        for geff in state.global_effects:
            if not self._zone_is_condition_zone(geff):
                continue
            source = state.get_by_id(geff["source_actor_id"])
            if source is None:
                continue
            was_in = self._position_in_zone(old_pos, geff, state.grid, source)
            now_in = self._position_in_zone(new_pos, geff, state.grid, source)
            if was_in and not now_in:
                self._remove_zone_condition(run, actor, geff, round_num, turn_pos)

    def _check_zone_enter_on_move(
        self,
        run: CombatRun,
        state: CombatState,
        actor: CreatureState,
        old_pos: tuple[int, int],
        new_pos: tuple[int, int],
        round_num: int,
        turn_pos: int,
    ) -> None:
        if old_pos == new_pos:
            return
        for geff in list(state.global_effects):
            if not self._zone_triggers_on_enter(geff):
                continue
            source = state.get_by_id(geff["source_actor_id"])
            if source is None or source.is_dead:
                continue
            if not self._zone_eligible_creature(actor, geff, source):
                continue
            was_in = self._position_in_zone(old_pos, geff, state.grid, source)
            now_in = self._position_in_zone(new_pos, geff, state.grid, source)
            if now_in and not was_in:
                if self._zone_is_condition_zone(geff):
                    self._apply_zone_condition(
                        run, state, actor, geff, source, round_num, turn_pos,
                    )
                elif self._apply_zone_damage(
                    run, state, actor, geff, source, round_num, turn_pos,
                ):
                    return

    # ------------------------------------------------------------------
    # Ongoing AoE tick
    # ------------------------------------------------------------------

    def _tick_active_effects(
        self,
        run: CombatRun,
        state: CombatState,
        actor: CreatureState,
        round_num: int,
        turn_pos: int,
    ) -> None:
        """Process effects at the start of a creature's turn."""
        # 0. Expire "until start of your next turn" effects sourced by this actor
        for bearer, cond in conditions.expire_source_turn_start_effects(state, actor.id):
            self._log_event(
                run, round_num, turn_pos, bearer.id, bearer.name,
                "condition_expired",
                f"{bearer.name} is no longer {cond}.",
                {
                    "condition": cond,
                    **events.subject_state(
                        bearer.id,
                        name=bearer.name,
                        conditions_removed=[cond],
                    ),
                },
            )

        # 1. Global AoE damage (Spirit Guardians, Wall of Fire, etc.)
        for geff in list(state.global_effects):
            source = state.get_by_id(geff["source_actor_id"])
            if source is None or source.is_dead:
                self._log_zone_removed(run, round_num, turn_pos, geff, "source_dead")
                state.global_effects.remove(geff)
                continue

            if not self._zone_triggers_on_turn_start(geff):
                continue
            if not self._zone_eligible_creature(actor, geff, source):
                continue
            if not self._creature_in_zone(actor, geff, state.grid, source):
                continue

            if self._zone_is_condition_zone(geff):
                self._apply_zone_condition(
                    run, state, actor, geff, source, round_num, turn_pos,
                )
                continue

            if self._apply_zone_damage(
                run, state, actor, geff, source, round_num, turn_pos,
            ):
                return

        # 2. Decrement fixed-duration active effects and expire them
        expired = [
            e for e in actor.active_effects
            if e.get("duration_rounds", 0) > 0
            and e.get("expires") != conditions.SOURCE_TURN_START
        ]
        for e in expired:
            e["duration_rounds"] -= 1
            if e["duration_rounds"] == 0:
                actor.active_effects.remove(e)
                if e.get("type") == "condition":
                    cond = e.get("condition")
                    if cond and cond in actor.conditions:
                        actor.conditions.remove(cond)
                        self._log_event(
                            run, round_num, turn_pos, actor.id, actor.name,
                            "condition_expired",
                            f"{actor.name} is no longer {cond}.",
                            {
                                "condition": cond,
                                **events.subject_state(
                                    actor.id,
                                    name=actor.name,
                                    conditions_removed=[cond],
                                ),
                            },
                        )

    # ------------------------------------------------------------------
    # Spellcasting helpers
    # ------------------------------------------------------------------

    def _spellcasting_stat(self, actor: CreatureState) -> str:
        if actor.creature_type == "monster":
            for trait in actor.raw.traits or []:
                ability = trait.get("spellcasting_ability")
                if ability:
                    return ability
        pc_class = getattr(actor.raw, "pc_class", "") or ""
        return SPELLCASTING_STATS.get(pc_class.lower(), "intelligence")

    def _spellcasting_mod(self, actor: CreatureState) -> int:
        stat = self._spellcasting_stat(actor)
        return actor.modifier(stat)

    def _spell_save_dc(self, actor: CreatureState) -> int:
        return 8 + actor.raw.proficiency_bonus + self._spellcasting_mod(actor)

    def _spell_attack_bonus(self, actor: CreatureState) -> int:
        return actor.raw.proficiency_bonus + self._spellcasting_mod(actor)

    def _roll_save(self, target: CreatureState, ability: str) -> int:
        mods = conditions.save_roll_modifiers(target, ability)
        if mods.auto_fail:
            return 0

        if mods.disadvantage:
            _, _, roll = self.roller.roll_disadvantage()
        else:
            roll = self.roller.roll(20)

        mod = target.modifier(ability)
        profs = getattr(target.raw, "saving_throw_proficiencies", None) or []
        if ability in profs:
            mod += target.raw.proficiency_bonus

        for eff in target.active_effects:
            if eff.get("type") == "bless_die":
                roll += self.roller.roll(eff.get("sides", 4))
            elif eff.get("type") == "bane_die":
                roll -= self.roller.roll(eff.get("sides", 4))

        return roll + mod

    def _roll_spell_damage(
        self, actor: CreatureState, spell: Spell, crit: bool = False,
    ) -> dict[str, Any]:
        """Roll spell damage dice; return total, rolls, and formatted breakdown."""
        empty: dict[str, Any] = {
            "total": 0,
            "rolls": [],
            "dice_expr": "",
            "modifier": 0,
            "breakdown": "",
            "crit": crit,
        }
        if not spell.damage_dice:
            return empty
        _count, sides, dice_mod = self._parse_spell_dice(spell.damage_dice)
        roll_count = _count * 2 if crit else _count
        spell_mod = self._spellcasting_mod(actor) if spell.add_spellcasting_mod_to_damage else 0
        rolls: list[int] = []
        if sides == 1:
            total = dice_mod + spell_mod
        else:
            rolls = self.roller.roll_dice(roll_count, sides)
            total = sum(rolls) + dice_mod + spell_mod
        total = max(0, total)
        breakdown = format_damage_breakdown(
            spell.damage_dice, rolls, spell_mod, crit=crit, total=total,
        )
        return {
            "total": total,
            "rolls": rolls,
            "dice_expr": spell.damage_dice,
            "modifier": dice_mod + spell_mod,
            "breakdown": breakdown,
            "crit": crit,
        }

    @staticmethod
    def _parse_spell_dice(dice_str: str) -> tuple[int, int, int]:
        """Parse '8d6', '3d4+3', '10d6+40' into (count, sides, modifier)."""
        try:
            if "d" not in dice_str:
                return 1, 1, int(dice_str)
            parts = dice_str.split("d", 1)
            count = int(parts[0]) if parts[0] else 1
            rest = parts[1]
            if "+" in rest:
                sides_str, mod_str = rest.split("+", 1)
                return count, int(sides_str), int(mod_str)
            elif "-" in rest:
                sides_str, mod_str = rest.split("-", 1)
                return count, int(sides_str), -int(mod_str)
            else:
                return count, int(rest), 0
        except (ValueError, IndexError):
            return 1, 4, 0

    # ------------------------------------------------------------------
    # Initiative
    # ------------------------------------------------------------------

    def _roll_initiative(self, state: CombatState) -> None:
        for c in state.all_living():
            roll = self.roller.roll(20)
            c.initiative = roll + c.dex_mod
            self._log_event(
                self.run, 0, None, c.id, c.name,
                "initiative",
                f"{c.name} rolls initiative: {roll} + {c.dex_mod} (DEX) = {c.initiative}",
                {"roll": roll, "dex_mod": c.dex_mod, "total": c.initiative},
            )

    # ------------------------------------------------------------------
    # Weapon attack utilities
    # ------------------------------------------------------------------

    def _resolve_damage_modifier(self, actor: CreatureState, attack_info: dict) -> int:
        source = attack_info.get("source", "")
        if source == "unarmed":
            return actor.str_mod
        if source == "weapon":
            weapon = attack_info.get("weapon", {})
            props = weapon.get("properties", [])
            if "finesse" in props:
                return max(actor.str_mod, actor.dex_mod)
            if weapon.get("ranged", False):
                return actor.dex_mod
            return actor.str_mod
        return 0

    def _resolve_attack_stats(
        self, actor: CreatureState, attack_info: dict
    ) -> tuple[int, str, str]:
        source = attack_info.get("source", "")

        if source == "unarmed":
            bonus = actor.str_mod + actor.raw.proficiency_bonus
            return bonus, "1", "bludgeoning"

        if source == "weapon":
            weapon = attack_info.get("weapon", {})
            damage_dice = weapon.get("damage_dice", "1d4")
            damage_type = weapon.get("damage_type", "slashing")
            props = weapon.get("properties", [])
            if "finesse" in props:
                mod = max(actor.str_mod, actor.dex_mod)
            elif weapon.get("ranged"):
                mod = actor.dex_mod
            else:
                mod = actor.str_mod
            bonus = mod + actor.raw.proficiency_bonus
            return bonus, damage_dice, damage_type

        attack_bonus = attack_info.get("attack_bonus", actor.str_mod + actor.raw.proficiency_bonus)
        damage_dice = attack_info.get("damage_dice", "1d6")
        damage_type = attack_info.get("damage_type", "bludgeoning")
        return attack_bonus, damage_dice, damage_type

    @staticmethod
    def _attack_name(attack_info: dict) -> str:
        source = attack_info.get("source", "")
        if source == "unarmed":
            return "unarmed strike"
        if source == "weapon":
            return attack_info.get("weapon", {}).get("name", "weapon")
        return attack_info.get("name", "attack")

    @staticmethod
    def _parse_dice(dice_str: str) -> tuple[int, int]:
        """Parse 'NdS' into (N, S). Falls back to (1, 4)."""
        try:
            if "d" in dice_str:
                parts = dice_str.split("d")
                return int(parts[0]) if parts[0] else 1, int(parts[1].split("+")[0].split("-")[0])
        except (ValueError, IndexError):
            pass
        return 1, 4

    def _get_ai(self, run: CombatRun):
        from engine.ai.simple import SimpleAI
        from engine.ai.tactical import TacticalAI

        if getattr(run, "difficulty", 1) >= 2:
            return TacticalAI()
        return SimpleAI()

    def _log_event(
        self,
        run: CombatRun,
        round_number: int,
        turn_order: int | None,
        actor_id: int | None,
        actor_name: str | None,
        event_type: str,
        description: str,
        details: dict,
    ) -> None:
        self._seq += 1
        event = CombatEvent(
            run_id=run.id,
            sequence=self._seq,
            round_number=round_number,
            turn_order=turn_order,
            actor_id=actor_id,
            actor_name=actor_name,
            event_type=event_type,
            description=description,
            details=details,
        )
        self.db.add(event)

    @staticmethod
    def _snapshot(states: list[CreatureState]) -> dict:
        return {
            "creatures": [
                {
                    "id": c.id,
                    "name": c.name,
                    "team": c.team,
                    "position": list(c.position),
                    "max_hp": c.max_hp,
                    "current_hp": c.current_hp,
                    "ac": c.ac,
                    "speed": c.speed,
                    "class_feature_uses": copy.deepcopy(c.class_feature_uses),
                    "hp_pools": copy.deepcopy(c.hp_pools),
                    "point_pools": copy.deepcopy(c.point_pools),
                    "spell_slots": copy.deepcopy(c.spell_slots),
                    "conditions": list(c.conditions),
                    "active_transformations": copy.deepcopy(c.active_transformations),
                    "inspiration_pool": copy.deepcopy(c.inspiration_pool),
                    "feature_limits": copy.deepcopy(c.feature_limits),
                }
                for c in states
            ]
        }
