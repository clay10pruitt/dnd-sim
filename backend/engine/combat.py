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

from engine.dice import SeededRoller, format_damage_breakdown
from engine.grid import GridMap
from engine.spell_targeting import (
    AOE_DIRECTIONS,
    cells_for_spell,
    gather_aoe_creature_targets,
    has_spell_los,
    spell_direction_from_action,
    spell_origin_from_action,
    visible_aoe_cells,
    within_spell_range,
)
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


def _cell_label(pos: tuple[int, int]) -> str:
    """Convert a (col, row) grid position to chess-style notation, e.g. (2, 4) → 'C5'."""
    x, y = pos
    col = chr(ord('A') + x)
    return f"{col}{y + 1}"


def _resolve_attack_mode(
    attack_info: dict,
    actor_pos: tuple[int, int],
    target_pos: tuple[int, int],
    grid: GridMap,
) -> str:
    """Return 'melee', 'ranged', or 'thrown'."""
    is_adjacent = grid.adjacent(actor_pos, target_pos)
    source = attack_info.get("source", "")

    if source == "unarmed":
        return "melee"

    if source == "weapon":
        weapon = attack_info.get("weapon", {})
        props = weapon.get("properties", [])
        if weapon.get("ranged", False):
            return "ranged"
        if "thrown" in props:
            return "melee" if is_adjacent else "thrown"
        return "melee"

    action_range = attack_info.get("range", "5ft")
    return "melee" if action_range.startswith("5") else "ranged"


def _attack_viable(
    attack_info: dict,
    actor_pos: tuple[int, int],
    target_pos: tuple[int, int],
    grid: GridMap,
) -> bool:
    """True when the attack could legally resolve from actor_pos."""
    mode = _resolve_attack_mode(attack_info, actor_pos, target_pos, grid)
    if mode == "melee":
        return grid.adjacent(actor_pos, target_pos)
    if mode in ("ranged", "thrown"):
        return grid.has_line_of_sight(actor_pos, target_pos)
    return False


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
    is_concentrating: bool = False
    concentrating_spell_id: int | None = None
    conditions: list[str] = field(default_factory=list)

    # Ongoing effects on this creature:
    # [{type, source_actor_id, spell_id, duration_rounds, concentration, ...}]
    # duration_rounds: -1 = concentration-limited (removed when concentration breaks)
    active_effects: list[dict] = field(default_factory=list)

    spell_slots: dict | None = None
    class_feature_uses: dict | None = None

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

    def living_enemies_of(self, actor: CreatureState) -> list[CreatureState]:
        living = self.all_living()
        if actor.team:
            return [c for c in living if c.team != actor.team and c.id != actor.id]
        return [c for c in living if c.id != actor.id]

    def living_allies_of(self, actor: CreatureState) -> list[CreatureState]:
        if not actor.team:
            return []
        return [c for c in self.all_living() if c.team == actor.team and c.id != actor.id]

    def get_by_id(self, creature_id: int) -> CreatureState | None:
        return next((c for c in self.creatures if c.id == creature_id), None)


# ---------------------------------------------------------------------------
# Action economy helpers
# ---------------------------------------------------------------------------

def _extra_attack_count(actor: CreatureState) -> int:
    """Return the number of EXTRA attacks per Attack action (0 = 1 total, 1 = 2 total, …).

    PCs:      read `extra_attacks` from the highest "Extra Attack" passive class feature.
    Monsters: parse the Multiattack trait description for attack count words.
    """
    if actor.creature_type == "pc":
        best = 0
        for f in (actor.raw.class_features or []):
            if (f.get("action_type") == "passive"
                    and "extra attack" in f.get("name", "").lower()):
                best = max(best, int(f.get("extra_attacks", 1)))
        return best
    # Monster: parse Multiattack trait
    for trait in (actor.raw.traits or []):
        if "multiattack" in trait.get("name", "").lower():
            desc = trait.get("description", "").lower()
            for word, n in [("four", 4), ("three", 3), ("twice", 2), ("two", 2)]:
                if word in desc:
                    return n - 1
    return 0


def _pick_twf_offhand(actor: CreatureState) -> dict | None:
    """Return the off-hand light melee weapon if Two-Weapon Fighting is possible."""
    if actor.creature_type != "pc":
        return None
    weapons = [
        item for item in (actor.raw.equipment or [])
        if (item.get("type") == "weapon"
            and item.get("equipped")
            and not item.get("ranged")
            and "light" in (item.get("properties") or []))
    ]
    return weapons[1] if len(weapons) >= 2 else None


def _apply_unarmored_defense(cs: CreatureState) -> None:
    """Apply Monk Unarmored Defense passive AC override if applicable."""
    if cs.creature_type != "pc":
        return
    features = cs.raw.class_features or []
    if not any(
        f.get("action_type") == "passive"
        and "unarmored defense" in f.get("name", "").lower()
        and "monk" in f.get("name", "").lower()
        for f in features
    ):
        return
    wearing_armor = any(
        item.get("type") == "armor" and item.get("equipped")
        for item in (cs.raw.equipment or [])
    )
    if not wearing_armor:
        cs.ac = 10 + cs.dex_mod + cs.wis_mod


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
                if not state.living_enemies_of(actor):
                    break

                # Reset per-turn resources
                actor.movement_remaining = float(actor.speed)
                actor.action_used = False
                actor.bonus_action_used = False
                actor.reaction_used = False          # reactions recover at start of your turn
                actor.attacks_this_action = 0
                actor.sneak_attack_used = False
                actor.disengaged = False
                actor.shield_ac_bonus = 0
                actor.zone_damage_this_turn = set()

                # Dodge clears at turn start
                if "dodging" in actor.conditions:
                    actor.conditions.remove("dodging")
                # Reckless Attack drawback clears at turn start
                if "reckless_attacking" in actor.conditions:
                    actor.conditions.remove("reckless_attacking")

                # Auto-stand from prone: costs half speed
                if "prone" in actor.conditions:
                    actor.conditions.remove("prone")
                    stand_cost = actor.speed // 2
                    actor.movement_remaining = max(0.0, actor.movement_remaining - stand_cost)

                # Release grapple if the grappler died
                if "grappled" in actor.conditions:
                    still_grappled = any(
                        actor.id in g.grappling
                        for g in state.all_living()
                        if not g.is_dead
                    )
                    if not still_grappled:
                        actor.conditions.remove("grappled")

                # Apply ongoing AoE effects at start of turn
                self._tick_active_effects(run, state, actor, round_num, turn_pos)
                if actor.is_dead:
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

    def _execute_turn(self, run, state, actor, round_num, turn_pos):
        ai = self._get_ai(run)
        actions = ai.decide_turn(actor, state)

        for action in actions:
            atype = action.get("type")

            if atype == "move":
                self._apply_move(run, state, actor, action, round_num, turn_pos)

            elif atype == "attack":
                self._apply_attack(run, state, actor, action, round_num, turn_pos)

            elif atype == "cast_spell":
                self._apply_spell(run, state, actor, action, round_num, turn_pos)

            elif atype == "bonus_action":
                if not actor.bonus_action_used:
                    self._apply_bonus_action(run, state, actor, action, round_num, turn_pos)
                    actor.bonus_action_used = True

            elif atype == "use_feature":
                self._apply_feature(run, state, actor, action, round_num, turn_pos)

            elif atype == "disengage":
                actor.disengaged = True
                self._log_event(run, round_num, turn_pos, actor.id, actor.name,
                                "disengage", f"{actor.name} uses the Disengage action. No opportunity attacks.", {})
                actor.action_used = True

            elif atype == "dodge":
                self._log_event(run, round_num, turn_pos, actor.id, actor.name,
                                "dodge", f"{actor.name} uses the Dodge action.", {})
                actor.action_used = True
                actor.conditions.append("dodging")

            elif atype == "dash":
                extra = actor.speed
                actor.movement_remaining += extra
                self._log_event(run, round_num, turn_pos, actor.id, actor.name,
                                "dash", f"{actor.name} Dashes, gaining {extra * 5}ft extra movement.", {})
                actor.action_used = True

            elif atype == "grapple":
                self._apply_grapple(run, state, actor, action, round_num, turn_pos)

            elif atype == "shove":
                self._apply_shove(run, state, actor, action, round_num, turn_pos)

            elif atype == "hide":
                self._apply_hide(run, state, actor, action, round_num, turn_pos)

            elif atype == "search":
                self._apply_search(run, state, actor, action, round_num, turn_pos)

            elif atype == "skip":
                self._log_event(run, round_num, turn_pos, actor.id, actor.name,
                                "skip", f"{actor.name} takes no action.", {})

    # ------------------------------------------------------------------
    # Action resolvers
    # ------------------------------------------------------------------

    def _apply_move(self, run, state, actor, action, round_num, turn_pos):
        dest = tuple(action["destination"])
        cost = action.get("cost", 1.0)
        if cost > actor.movement_remaining:
            return
        old_pos = actor.position

        occupied = {c.position for c in state.all_living() if c.id != actor.id}
        path = state.grid.find_path(old_pos, dest, occupied=occupied)
        if not path:
            walk_path = [old_pos, dest]
            log_path = walk_path
        else:
            # Walk the full A* path for OA checks. smooth_path can skip cells
            # within enemy reach, causing missed opportunity attacks.
            walk_path = path
            log_path = state.grid.smooth_path(path)

        # Walk path step-by-step to trigger opportunity attacks at each transition
        prev = old_pos
        for step in walk_path[1:]:
            self._check_opportunity_attacks(run, state, actor, prev, step, round_num, turn_pos)
            prev = step
            if actor.is_dead:
                actor.movement_remaining -= cost
                return

        actor.position = dest
        actor.movement_remaining -= cost
        self._log_event(run, round_num, turn_pos, actor.id, actor.name,
                        "move",
                        f"{actor.name} moves from {_cell_label(old_pos)} to {_cell_label(dest)} ({int(cost * 5)}ft).",
                        {"from": list(old_pos), "to": list(dest), "cost_cells": cost,
                         "path": [list(p) for p in log_path],
                         "walk_path": [list(p) for p in walk_path]})
        self._check_zone_enter_on_move(
            run, state, actor, old_pos, dest, round_num, turn_pos,
        )

    def _apply_attack(self, run, state, actor, action, round_num, turn_pos):
        if actor.action_used:
            return
        target = state.get_by_id(action["target_id"])
        if target is None or target.is_dead:
            return

        attack_info = action.get("attack", {})
        attack_mode = _resolve_attack_mode(
            attack_info, actor.position, target.position, state.grid
        )

        if attack_mode == "melee" and not state.grid.adjacent(actor.position, target.position):
            self._log_event(run, round_num, turn_pos, actor.id, actor.name,
                            "skip",
                            f"{actor.name} cannot reach {target.name} "
                            f"({_cell_label(actor.position)} → {_cell_label(target.position)}).",
                            {"reason": "out_of_melee_range"})
            return

        if attack_mode in ("ranged", "thrown") and \
                not state.grid.has_line_of_sight(actor.position, target.position):
            self._log_event(run, round_num, turn_pos, actor.id, actor.name,
                            "skip",
                            f"{actor.name}'s {attack_mode} attack at {target.name} is blocked by terrain.",
                            {"reason": "no_line_of_sight"})
            return

        attack_bonus, damage_dice, damage_type = self._resolve_attack_stats(actor, attack_info)
        damage_mod = self._resolve_damage_modifier(actor, attack_info)
        weapon_name = self._attack_name(attack_info)
        mode_label = attack_mode

        # --- Advantage / Disadvantage ---
        adv = False
        dis = False

        # Attacker conditions giving disadvantage
        if any(c in actor.conditions for c in ["blinded", "poisoned", "frightened"]):
            dis = True
        # Prone attacker has disadvantage
        if "prone" in actor.conditions:
            dis = True
        # Hidden attacker has advantage (and loses hidden after attacking)
        if "hidden" in actor.conditions:
            adv = True
            actor.conditions.remove("hidden")

        # Reckless Attack: actor attacks with advantage, gains reckless_attacking condition
        if action.get("reckless"):
            adv = True
            if "reckless_attacking" not in actor.conditions:
                actor.conditions.append("reckless_attacking")

        # Target conditions giving advantage to attacker
        if any(c in target.conditions for c in ["blinded", "paralyzed", "restrained"]):
            adv = True
        if "prone" in target.conditions and attack_mode == "melee":
            adv = True
        if "prone" in target.conditions and attack_mode in ("ranged", "thrown"):
            dis = True
        # Reckless attacker: enemies have advantage against them
        if "reckless_attacking" in target.conditions:
            adv = True

        # Active effects
        for eff in target.active_effects:
            if eff.get("type") == "grant_advantage_attacks_against":
                adv = True

        # Dodging gives disadvantage
        if "dodging" in target.conditions:
            dis = True

        if adv and not dis:
            d1, d2, roll = self.roller.roll_advantage()
            roll_note = f"(advantage: {d1}, {d2})"
        elif dis and not adv:
            d1, d2, roll = self.roller.roll_disadvantage()
            roll_note = f"(disadvantage: {d1}, {d2})"
        else:
            roll = self.roller.roll(20)
            roll_note = ""

        fumble = (roll == 1)
        # Auto-crit against paralyzed target in melee
        force_crit = "paralyzed" in target.conditions and attack_mode == "melee"
        crit = (roll == 20) or force_crit
        total_attack = roll + attack_bonus

        # Bless die bonus on attack roll
        for eff in actor.active_effects:
            if eff.get("type") == "bless_die":
                total_attack += self.roller.roll(eff.get("sides", 4))
            elif eff.get("type") == "bane_die":
                total_attack -= self.roller.roll(eff.get("sides", 4))

        # Shield reaction: target may cast Shield to boost AC before hit is resolved
        if not fumble and not crit and not target.reaction_used:
            self._try_shield_reaction(run, state, target, total_attack, round_num, turn_pos)

        effective_ac = target.ac + target.shield_ac_bonus
        hit = crit or (not fumble and total_attack >= effective_ac)

        damage = 0
        damage_rolls_list: list[int] = []
        has_advantage_clean = adv and not dis  # used for Sneak Attack eligibility
        pending_reaction_log: tuple[str, str, dict] | None = None

        if hit:
            dice_count, dice_sides = self._parse_dice(damage_dice)
            roll_count = dice_count * 2 if crit else dice_count
            damage_rolls_list = self.roller.roll_dice(roll_count, dice_sides)

            # Sneak Attack bonus dice
            sneak_rolls: list[int] = []
            sneak_expr = ""
            if not actor.sneak_attack_used:
                sneak_count = self._get_sneak_attack_dice(actor, attack_info, has_advantage_clean, dis, state, target)
                if sneak_count > 0:
                    sneak_roll_count = sneak_count * 2 if crit else sneak_count
                    sneak_rolls = self.roller.roll_dice(sneak_roll_count, 6)
                    sneak_expr = f"{sneak_count}d6"
                    actor.sneak_attack_used = True

            damage = max(1, sum(damage_rolls_list) + sum(sneak_rolls) + damage_mod)
            note = "CRITICAL HIT! " if crit else ""
            dmg_breakdown = format_damage_breakdown(
                damage_dice, damage_rolls_list, damage_mod, crit=crit, total=sum(damage_rolls_list) + damage_mod,
            )
            if sneak_rolls:
                sneak_total = sum(sneak_rolls)
                dmg_breakdown += f" + Sneak Attack {sneak_expr} [{', '.join(str(r) for r in sneak_rolls)}]={sneak_total}"

            # Divine Smite (Paladin): bonus radiant on weapon hit, before damage reduction
            if (attack_mode in ("melee", "thrown")
                    and not actor.sneak_attack_used  # not double-counting; SA is a separate check
                    and self._can_divine_smite(actor)):
                smite_extra, smite_log = self._apply_divine_smite(
                    run, state, actor, target, crit, round_num, turn_pos,
                )
                if smite_extra > 0:
                    damage += smite_extra
                    dmg_breakdown += smite_log

            # Reactions: Uncanny Dodge OR Deflect Attack (only one reaction available)
            if not target.reaction_used and self._has_uncanny_dodge(target):
                damage = max(1, damage // 2)
                dmg_breakdown += ", halved (Uncanny Dodge)"
                target.reaction_used = True
                pending_reaction_log = (
                    "reaction",
                    f"{target.name} uses Uncanny Dodge — damage halved to {damage}!",
                    {"feature": "Uncanny Dodge"},
                )
            elif not target.reaction_used and attack_mode == "melee" and self._has_deflect_attack(target):
                reduce_roll = self.roller.roll(10)
                level = getattr(target.raw, "level", 1) or 1
                reduction = reduce_roll + target.dex_mod + level
                old_damage = damage
                damage = max(0, damage - reduction)
                target.reaction_used = True
                pending_reaction_log = (
                    "reaction",
                    (f"{target.name} uses Deflect Attack — reduces damage by "
                     f"{reduction} (1d10[{reduce_roll}]+DEX+lvl): {old_damage}→{damage}."),
                    {"feature": "Deflect Attack", "reduction": reduction},
                )

            target.current_hp -= damage
            result = (f"{note}{actor.name} hits {target.name} with {mode_label} {weapon_name} "
                      f"for {damage} {damage_type} damage ({dmg_breakdown}) "
                      f"(roll {roll}{roll_note}+{attack_bonus}={total_attack} vs AC {effective_ac}).")

            if target.current_hp <= 0:
                target.current_hp = 0
                target.is_dead = True
                result += f" {target.name} is dead!"

            # --- Concentration break check (state now; log after attack event) ---
            conc_pending = None
            if target.is_concentrating:
                conc_pending = self._try_concentration_break(
                    state, target, damage, run, round_num, turn_pos,
                )
        else:
            fumble_note = "FUMBLE! " if fumble else ""
            result = (f"{fumble_note}{actor.name} misses {target.name} with {mode_label} {weapon_name} "
                      f"(roll {roll}{roll_note}+{attack_bonus}={total_attack} vs AC {effective_ac}).")
            conc_pending = None

        self._log_event(run, round_num, turn_pos, actor.id, actor.name,
                        "attack", result,
                        {
                            "target_id": target.id,
                            "attack_mode": attack_mode,
                            "attack_bonus": attack_bonus,
                            "roll": roll,
                            "total": total_attack,
                            "hit": hit,
                            "crit": crit,
                            "fumble": fumble,
                            "damage": damage,
                            "damage_type": damage_type,
                            "damage_dice": damage_dice,
                            "damage_rolls": damage_rolls_list,
                            "damage_modifier": damage_mod,
                            "target_hp": target.current_hp,
                            "target_dead": target.is_dead,
                        })

        if conc_pending:
            self._log_concentration_break(run, round_num, turn_pos, conc_pending)

        if pending_reaction_log is not None:
            event_type, description, details = pending_reaction_log
            self._log_event(run, round_num, turn_pos, target.id, target.name,
                            event_type, description, details)

        if hit:
            target.last_attacker_id = actor.id
            state.threat.record_damage(actor.id, target.id, damage)
        if hit and target.is_dead:
            state.threat.record_kill(actor.id, target.id, target.team, round_num)
            self._log_event(run, round_num, turn_pos, actor.id, actor.name,
                            "death", f"{target.name} has died.",
                            {"victim_id": target.id, "victim_name": target.name})

        # Extra Attack: only lock out further attacks after exhausting the budget
        actor.attacks_this_action += 1
        if actor.attacks_this_action > _extra_attack_count(actor):
            actor.action_used = True

    def _apply_spell(self, run, state, actor, action, round_num, turn_pos):
        """Resolve a cast_spell action.

        Supports two formats:
        - New: {"type":"cast_spell","spell_id":<int>,"target_id":<int|None>}
        - Legacy: {"type":"cast_spell","spell":<dict>,"target_id":<int|None>}
        """
        is_bonus = action.get("is_bonus_action", False)
        if is_bonus:
            if actor.bonus_action_used:
                return
        else:
            if actor.action_used:
                return

        spell_id = action.get("spell_id")
        spell: Spell | None = state.spells.get(spell_id) if spell_id else None

        if spell is None:
            # Legacy dict-based path (backward compat with old tests and old AI)
            self._apply_spell_legacy(run, state, actor, action, round_num, turn_pos, is_bonus)
            return

        target_id = action.get("target_id")
        origin: tuple[int, int] | None = None
        aoe_direction: tuple[int, int] | None = None

        if spell.aoe_type:
            origin = spell_origin_from_action(state, actor, spell, target_id, action)
            aoe_direction = spell_direction_from_action(
                state, actor, spell, origin, target_id, action,
            )
            if not has_spell_los(state.grid, actor.position, spell, None, origin) or not within_spell_range(
                state.grid, actor.position, spell, None, origin
            ):
                level_suffix = "" if spell.level == 0 else f" (L{spell.level})"
                desc = (
                    f"{actor.name} casts {spell.name}{level_suffix}, "
                    f"but line of sight to the target point is blocked."
                )
                self._log_event(
                    run, round_num, turn_pos, actor.id, actor.name, "spell_cast", desc,
                    {"spell_id": spell_id, "spell": spell.name, "blocked": True},
                )
                if is_bonus:
                    actor.bonus_action_used = True
                else:
                    actor.action_used = True
                return
        elif spell.range_type == "ranged" and target_id:
            target_obj = state.get_by_id(target_id)
            if target_obj and (
                not has_spell_los(state.grid, actor.position, spell, target_obj.position, None)
                or not within_spell_range(
                    state.grid, actor.position, spell, target_obj.position, None
                )
            ):
                level_suffix = "" if spell.level == 0 else f" (L{spell.level})"
                desc = (
                    f"{actor.name} casts {spell.name}{level_suffix} at {target_obj.name}, "
                    f"but line of sight is blocked."
                )
                self._log_event(
                    run, round_num, turn_pos, actor.id, actor.name, "spell_cast", desc,
                    {
                        "spell_id": spell_id,
                        "spell": spell.name,
                        "target_id": target_id,
                        "blocked": True,
                    },
                )
                if is_bonus:
                    actor.bonus_action_used = True
                else:
                    actor.action_used = True
                return

        # 1. Consume spell slot
        if spell.level > 0 and actor.spell_slots:
            slot = actor.spell_slots.get(str(spell.level), {})
            if slot.get("current", 0) > 0:
                slot["current"] -= 1

        # 2. Handle concentration
        if spell.concentration:
            if actor.is_concentrating:
                self._break_concentration(state, actor, run, round_num, turn_pos)
            actor.is_concentrating = True
            actor.concentrating_spell_id = spell_id

        # 3. Gather targets
        targets = self._gather_spell_targets(state, actor, spell, target_id, action)

        # 4. Self-buff: target is the caster
        if spell.target_type == "self" and not targets:
            targets = [actor]

        # 5. Heal AoE: if heal_aoe, include the caster too
        if spell.heal_aoe and actor not in targets:
            is_caster_in_range = True
            if spell.aoe_type and spell.aoe_size_ft:
                origin = self._get_aoe_origin(state, actor, spell, target_id)
                dist = state.grid.distance(actor.position, origin)
                is_caster_in_range = dist <= (spell.aoe_size_ft // 5)
            if is_caster_in_range:
                targets.append(actor)

        # 6. Apply spell to each target
        all_results = []
        pending_concentration: list[dict[str, Any]] = []
        for tgt in targets:
            result = self._resolve_spell_on_target(
                run, state, actor, spell, tgt, round_num, turn_pos,
            )
            conc = result.pop("_concentration_pending", None)
            if conc:
                pending_concentration.append(conc)
            all_results.append(result)

        # 7. Register persistent AoE global effects
        if spell.concentration and spell.aoe_type and spell.effects:
            persistent_types = {
                "aoe_damage_on_enter_or_start",
                "aoe_damage_on_start",
                "caster_aura_damage_on_enter_or_start",
            }
            if any(e.get("type") in persistent_types for e in spell.effects):
                if origin is None:
                    origin = spell_origin_from_action(state, actor, spell, target_id, action)
                is_aura = any(
                    e.get("type") == "caster_aura_damage_on_enter_or_start"
                    for e in spell.effects
                )
                dc = self._spell_save_dc(actor)
                if origin is None:
                    origin = spell_origin_from_action(state, actor, spell, target_id, action)
                if aoe_direction is None:
                    aoe_direction = spell_direction_from_action(
                        state, actor, spell, origin, target_id, action,
                    )
                zone_cells = cells_for_spell(
                    state.grid, spell, origin, aoe_direction,
                )
                effect_types = [
                    e.get("type")
                    for e in spell.effects
                    if e.get("type") in persistent_types
                ]
                zone_id = state.next_zone_id
                state.next_zone_id += 1
                geff = {
                    "zone_id": zone_id,
                    "source_actor_id": actor.id,
                    "spell_id": spell_id,
                    "spell_name": spell.name,
                    "position": origin,
                    "is_aura": is_aura,
                    "aoe_type": spell.aoe_type,
                    "aoe_direction": list(aoe_direction) if aoe_direction else None,
                    "cells": [list(c) for c in sorted(zone_cells)],
                    "effect_types": effect_types,
                    "aoe_size_ft": spell.aoe_size_ft or 0,
                    "damage_dice": spell.damage_dice,
                    "damage_type": spell.damage_type,
                    "save_ability": spell.save_ability,
                    "dc": dc,
                    "damage_on_save_half": spell.damage_on_save_half,
                    "aoe_affects_allies": spell.aoe_affects_allies,
                    "aoe_affects_enemies": spell.aoe_affects_enemies,
                    "concentration": True,
                }
                state.global_effects.append(geff)
                self._log_zone_created(run, round_num, turn_pos, actor, geff)

        # 8. Log event
        n_targets = len(targets)
        if n_targets == 0:
            target_label = "no targets"
        elif n_targets == 1:
            target_label = targets[0].name
        else:
            target_label = f"{n_targets} targets"

        damages = [r["damage"] for r in all_results if r.get("damage")]
        healings = [r["healing"] for r in all_results if r.get("healing")]
        total_damage = sum(damages)
        total_healing = sum(healings)

        level_suffix = "" if spell.level == 0 else f" (L{spell.level})"
        used_multi_desc = False
        if spell.save_ability and all_results:
            desc = f"{actor.name} casts {spell.name}{level_suffix} at {target_label}."
        elif n_targets == 1 and all_results:
            r = all_results[0]
            desc = self._format_spell_cast_description(
                actor, spell, target_label, r, level_suffix,
            )
        elif n_targets > 1 and all_results and spell.attack_type:
            desc = self._format_multi_target_spell_description(
                actor, spell, all_results, level_suffix,
            )
            used_multi_desc = True
        elif total_healing:
            desc = (f"{actor.name} casts {spell.name}{level_suffix} "
                    f"on {target_label}, restoring {total_healing} HP.")
        elif total_damage:
            desc = (f"{actor.name} casts {spell.name}{level_suffix} "
                    f"at {target_label} for {total_damage} damage.")
        else:
            desc = f"{actor.name} casts {spell.name}{level_suffix} targeting {target_label}."

        dead_targets = [r for r in all_results if r.get("target_dead")]
        if dead_targets and not (n_targets == 1 and all_results) and not used_multi_desc:
            names = ", ".join(r["target_name"] for r in dead_targets)
            desc += f" {names} {'is' if len(dead_targets)==1 else 'are'} dead!"

        aoe_meta: dict[str, Any] | None = None
        if spell.aoe_type and origin is not None:
            template = cells_for_spell(state.grid, spell, origin, aoe_direction)
            visible = visible_aoe_cells(state.grid, origin, template)
            aoe_meta = {
                "aoe_origin": list(origin),
                "aoe_type": spell.aoe_type,
                "aoe_size_ft": spell.aoe_size_ft,
                "affected_cells": [list(c) for c in sorted(visible)],
            }

        details = self._build_spell_event_details(
            spell, spell_id, target_id, all_results, n_targets,
            total_damage, total_healing, aoe_meta=aoe_meta,
        )

        self._log_event(run, round_num, turn_pos, actor.id, actor.name, "spell_cast", desc, details)

        if spell.save_ability:
            for r in all_results:
                if r.get("save_roll") is not None:
                    r_with_type = {**r, "damage_type": spell.damage_type or "damage"}
                    self._log_saving_throw(
                        run, round_num, turn_pos,
                        target_id=r["target_id"],
                        target_name=r.get("target_name", "?"),
                        caster_id=actor.id,
                        spell_name=spell.name,
                        spell_id=spell_id,
                        save_ability=spell.save_ability,
                        result=r_with_type,
                        source="spell_cast",
                    )

        for conc in pending_concentration:
            self._log_concentration_break(run, round_num, turn_pos, conc)

        # Log deaths
        for tgt in targets:
            if tgt.is_dead and state.threat.kills:
                # Check if this creature just died this round (from this spell)
                if any(k[1] == tgt.id and k[3] == round_num for k in state.threat.kills):
                    self._log_event(run, round_num, turn_pos, actor.id, actor.name,
                                    "death", f"{tgt.name} has died.",
                                    {"victim_id": tgt.id, "victim_name": tgt.name})

        if is_bonus:
            actor.bonus_action_used = True
        else:
            actor.action_used = True

    def _apply_spell_legacy(self, run, state, actor, action, round_num, turn_pos, is_bonus=False):
        """Backward-compatible handler for old dict-based spell actions."""
        spell_dict = action.get("spell", {})
        spell_name = spell_dict.get("name", "Unknown Spell")
        spell_level = spell_dict.get("level", 1)
        target_id = action.get("target_id")

        if actor.spell_slots and spell_level > 0:
            slot = actor.spell_slots.get(str(spell_level), {})
            if slot.get("current", 0) > 0:
                slot["current"] -= 1

        target_name = "the area"
        target_obj = state.get_by_id(target_id) if target_id else None
        if target_obj:
            target_name = target_obj.name

        damage_dice = spell_dict.get("damage_dice")
        healing_dice = spell_dict.get("healing_dice")

        if healing_dice and target_obj and not target_obj.is_dead:
            if target_obj.current_hp >= target_obj.max_hp:
                desc = (f"{actor.name} casts {spell_name} (level {spell_level}) "
                        f"on {target_name}, but {target_name} is already at full health.")
            else:
                healing = self.roller.parse_and_roll(healing_dice)
                before_hp = target_obj.current_hp
                target_obj.current_hp = min(target_obj.max_hp, target_obj.current_hp + healing)
                healed = target_obj.current_hp - before_hp
                desc = (f"{actor.name} casts {spell_name} (level {spell_level}) "
                        f"on {target_name}, restoring {healed} HP.")
        elif damage_dice:
            damage = self.roller.parse_and_roll(damage_dice)
            if target_obj and not target_obj.is_dead:
                target_obj.current_hp = max(0, target_obj.current_hp - damage)
                if target_obj.current_hp == 0:
                    target_obj.is_dead = True
                state.threat.record_damage(actor.id, target_obj.id, damage)
                if target_obj.is_dead:
                    state.threat.record_kill(actor.id, target_obj.id, target_obj.team, round_num)
            desc = (f"{actor.name} casts {spell_name} (level {spell_level}) "
                    f"at {target_name} for {damage} damage."
                    + (f" {target_name} is dead!" if target_obj and target_obj.is_dead else ""))
        else:
            desc = f"{actor.name} casts {spell_name} (level {spell_level}) targeting {target_name}."

        spell_details: dict = {
            "spell": spell_name,
            "level": spell_level,
            "target_id": target_id,
            "aoe": action.get("aoe", False),
        }
        if target_obj and (damage_dice or healing_dice):
            spell_details["target_hp"] = target_obj.current_hp
        self._log_event(run, round_num, turn_pos, actor.id, actor.name, "spell_cast", desc, spell_details)

        if is_bonus:
            actor.bonus_action_used = True
        else:
            actor.action_used = True
        actor.is_concentrating = spell_dict.get("concentration", False)

        if damage_dice and target_obj and target_obj.is_dead:
            self._log_event(run, round_num, turn_pos, actor.id, actor.name,
                            "death", f"{target_obj.name} has died.",
                            {"victim_id": target_obj.id, "victim_name": target_obj.name})

    def _apply_bonus_action(self, run, state, actor, action, round_num, turn_pos):
        # Two-weapon fighting off-hand attack
        if action.get("subtype") == "off_hand_attack":
            self._apply_offhand_attack(run, state, actor, action, round_num, turn_pos)
            return

        # Nimble Escape / other BA disengage (prepended before movement)
        if action.get("subtype") == "disengage_ba":
            ba = action.get("action", {})
            ba_name = ba.get("name", "Disengage")
            actor.disengaged = True
            self._log_event(run, round_num, turn_pos, actor.id, actor.name,
                            "bonus_action",
                            f"{actor.name} uses {ba_name}: Disengage. No opportunity attacks.",
                            {"bonus_action": ba_name, "effect": "disengage"})
            return

        # Cunning Action: rogue uses BA for Dash/Disengage/Hide
        if action.get("subtype") == "cunning_action":
            choice = action.get("choice", "")
            if choice == "dash":
                extra = actor.speed
                actor.movement_remaining += extra
                self._log_event(run, round_num, turn_pos, actor.id, actor.name,
                                "bonus_action",
                                f"{actor.name} uses Cunning Action: Dash, gaining {extra * 5}ft extra movement.",
                                {"bonus_action": "Cunning Action: Dash"})
            elif choice == "disengage":
                actor.disengaged = True
                self._log_event(run, round_num, turn_pos, actor.id, actor.name,
                                "bonus_action",
                                f"{actor.name} uses Cunning Action: Disengage. No opportunity attacks.",
                                {"bonus_action": "Cunning Action: Disengage"})
            elif choice == "hide":
                stealth_mod = actor.dex_mod
                skill_profs = getattr(actor.raw, "skill_proficiencies", {}) or {}
                if "stealth" in skill_profs:
                    stealth_mod += actor.raw.proficiency_bonus
                stealth_roll = self.roller.roll(20) + stealth_mod
                spotted_by = []
                for enemy in state.living_enemies_of(actor):
                    passive_perc = 10 + enemy.wis_mod
                    e_profs = getattr(enemy.raw, "skill_proficiencies", {}) or {}
                    if "perception" in e_profs:
                        passive_perc += enemy.raw.proficiency_bonus
                    if stealth_roll <= passive_perc:
                        spotted_by.append(enemy.name)
                if not spotted_by:
                    if "hidden" not in actor.conditions:
                        actor.conditions.append("hidden")
                    desc = f"{actor.name} uses Cunning Action: Hide (Stealth {stealth_roll}). Hidden!"
                else:
                    desc = (f"{actor.name} uses Cunning Action: Hide (Stealth {stealth_roll}) "
                            f"but is spotted by {', '.join(spotted_by)}.")
                self._log_event(run, round_num, turn_pos, actor.id, actor.name,
                                "bonus_action", desc,
                                {"bonus_action": "Cunning Action: Hide", "stealth_roll": stealth_roll})
            return

        # Martial Arts Bonus Strike (Monk)
        if action.get("subtype") == "martial_arts_strike":
            target_id = action.get("target_id")
            target = state.get_by_id(target_id) if target_id else None
            if target and not target.is_dead and state.grid.adjacent(actor.position, target.position):
                unarmed = {"source": "unarmed"}
                attack_bonus, damage_dice, damage_type = self._resolve_attack_stats(actor, unarmed)
                damage_mod = actor.str_mod
                roll = self.roller.roll(20)
                total = roll + attack_bonus
                hit_ma = (roll == 20) or (roll != 1 and total >= target.ac)
                if hit_ma:
                    crit_ma = roll == 20
                    dc, ds = self._parse_dice(damage_dice)
                    rolls_ma = self.roller.roll_dice(dc * 2 if crit_ma else dc, ds)
                    dmg_ma = max(1, sum(rolls_ma) + damage_mod)
                    target.current_hp = max(0, target.current_hp - dmg_ma)
                    if target.current_hp == 0:
                        target.is_dead = True
                    state.threat.record_damage(actor.id, target.id, dmg_ma)
                    if target.is_dead:
                        state.threat.record_kill(actor.id, target.id, target.team, round_num)
                    desc = (f"{actor.name} Martial Arts bonus unarmed strike hits {target.name} "
                            f"for {dmg_ma} {damage_type} damage (roll {roll}+{attack_bonus}={total} vs AC {target.ac}).")
                    if target.is_dead:
                        desc += f" {target.name} is dead!"
                else:
                    desc = (f"{actor.name} Martial Arts bonus unarmed strike misses {target.name} "
                            f"(roll {roll}+{attack_bonus}={total} vs AC {target.ac}).")
                self._log_event(run, round_num, turn_pos, actor.id, actor.name,
                                "bonus_action", desc,
                                {"bonus_action": "Martial Arts", "target_id": target_id,
                                 "roll": roll, "total": total, "hit": hit_ma})
                if target.is_dead:
                    self._log_event(run, round_num, turn_pos, actor.id, actor.name,
                                    "death", f"{target.name} has died.",
                                    {"victim_id": target.id, "victim_name": target.name})
            return

        ba = action.get("action", {})
        ba_name = ba.get("name", "bonus action")
        target_id = action.get("target_id")
        target = state.get_by_id(target_id) if target_id else None

        damage_dice = ba.get("damage_dice")
        hit = False
        if damage_dice and target and not target.is_dead:
            attack_bonus = ba.get("attack_bonus", actor.str_mod + actor.raw.proficiency_bonus)
            roll = self.roller.roll(20)
            total = roll + attack_bonus
            if total >= target.ac or roll == 20:
                hit = True
                dmg = self.roller.parse_and_roll(damage_dice)
                target.current_hp = max(0, target.current_hp - dmg)
                if target.current_hp == 0:
                    target.is_dead = True
                state.threat.record_damage(actor.id, target.id, dmg)
                if target.is_dead:
                    state.threat.record_kill(actor.id, target.id, target.team, round_num)
                desc = (f"{actor.name} uses bonus action {ba_name} and hits "
                        f"{target.name} for {dmg} damage.")
            else:
                desc = f"{actor.name} uses bonus action {ba_name} and misses {target.name}."
        else:
            desc = f"{actor.name} uses bonus action: {ba_name}."

        bonus_details: dict = {"bonus_action": ba_name, "target_id": target_id}
        if hit and target:
            bonus_details["target_hp"] = target.current_hp
        self._log_event(run, round_num, turn_pos, actor.id, actor.name,
                        "bonus_action", desc, bonus_details)

    def _apply_feature(self, run, state, actor, action, round_num, turn_pos):
        feature = action.get("feature", {})
        fname = feature.get("name", "class feature")
        grants = action.get("grants")

        if actor.class_feature_uses is not None:
            uses = actor.class_feature_uses.get(fname, 0)
            actor.class_feature_uses[fname] = uses + 1

        desc = f"{actor.name} uses {fname}."
        self._log_event(run, round_num, turn_pos, actor.id, actor.name,
                        "use_feature", desc, {"feature": fname, "grants": grants})

        if grants == "extra_action":
            actor.action_used = False
            actor.attacks_this_action = 0  # reset attack budget for the surge action

        if grants == "turn_undead":
            self._apply_turn_undead(run, state, actor, round_num, turn_pos)

        if grants == "preserve_life":
            self._apply_preserve_life(run, state, actor, round_num, turn_pos)

    # ------------------------------------------------------------------
    # New standard actions
    # ------------------------------------------------------------------

    def _apply_grapple(self, run, state, actor, action, round_num, turn_pos):
        """Grapple: STR(Athletics) vs target's STR(Athletics) or DEX(Acrobatics)."""
        if actor.action_used:
            return
        target = state.get_by_id(action.get("target_id"))
        if target is None or target.is_dead:
            return
        if not state.grid.adjacent(actor.position, target.position):
            return

        atk_roll = self.roller.roll(20) + actor.str_mod + actor.raw.proficiency_bonus
        def_athletics = self.roller.roll(20) + target.str_mod + target.raw.proficiency_bonus
        def_acrobatics = self.roller.roll(20) + target.dex_mod + target.raw.proficiency_bonus
        def_roll = max(def_athletics, def_acrobatics)
        success = atk_roll > def_roll  # ties go to defender

        if success:
            if "grappled" not in target.conditions:
                target.conditions.append("grappled")
            if target.id not in actor.grappling:
                actor.grappling.append(target.id)
            desc = (f"{actor.name} grapples {target.name}! "
                    f"(Athletics {atk_roll} vs {def_roll}) — {target.name} is grappled.")
        else:
            desc = (f"{actor.name} attempts to grapple {target.name} but fails "
                    f"(Athletics {atk_roll} vs {def_roll}).")

        self._log_event(run, round_num, turn_pos, actor.id, actor.name,
                        "grapple", desc,
                        {"target_id": target.id, "success": success,
                         "attacker_roll": atk_roll, "defender_roll": def_roll})
        actor.action_used = True

    def _apply_shove(self, run, state, actor, action, round_num, turn_pos):
        """Shove: STR(Athletics) vs target's STR(Athletics) or DEX(Acrobatics). Prone or 5ft push."""
        if actor.action_used:
            return
        target = state.get_by_id(action.get("target_id"))
        if target is None or target.is_dead:
            return
        if not state.grid.adjacent(actor.position, target.position):
            return

        atk_roll = self.roller.roll(20) + actor.str_mod + actor.raw.proficiency_bonus
        def_athletics = self.roller.roll(20) + target.str_mod + target.raw.proficiency_bonus
        def_acrobatics = self.roller.roll(20) + target.dex_mod + target.raw.proficiency_bonus
        def_roll = max(def_athletics, def_acrobatics)
        success = atk_roll > def_roll
        shove_type = action.get("shove_type", "prone")

        if success:
            if shove_type == "prone":
                if "prone" not in target.conditions:
                    target.conditions.append("prone")
                desc = (f"{actor.name} shoves {target.name} prone! "
                        f"(Athletics {atk_roll} vs {def_roll})")
            else:
                ax, ay = actor.position
                tx, ty = target.position
                dx = 0 if tx == ax else (tx - ax) // abs(tx - ax)
                dy = 0 if ty == ay else (ty - ay) // abs(ty - ay)
                new_pos = (tx + dx, ty + dy)
                occupied = {c.position for c in state.all_living() if c.id != target.id}
                if (state.grid.in_bounds(*new_pos)
                        and state.grid.is_passable(*new_pos)
                        and new_pos not in occupied):
                    target.position = new_pos
                    desc = (f"{actor.name} shoves {target.name} back to {_cell_label(new_pos)}! "
                            f"(Athletics {atk_roll} vs {def_roll})")
                else:
                    desc = (f"{actor.name} shoves {target.name} — nowhere to push! "
                            f"(Athletics {atk_roll} vs {def_roll})")
        else:
            desc = (f"{actor.name} attempts to shove {target.name} but fails "
                    f"(Athletics {atk_roll} vs {def_roll}).")

        self._log_event(run, round_num, turn_pos, actor.id, actor.name,
                        "shove", desc,
                        {"target_id": target.id, "success": success,
                         "shove_type": shove_type,
                         "attacker_roll": atk_roll, "defender_roll": def_roll})
        actor.action_used = True

    def _apply_hide(self, run, state, actor, action, round_num, turn_pos):
        """Hide: DEX(Stealth) vs enemies' Passive Perception."""
        if actor.action_used:
            return

        stealth_mod = actor.dex_mod
        skill_profs = getattr(actor.raw, "skill_proficiencies", {}) or {}
        if "stealth" in skill_profs:
            stealth_mod += actor.raw.proficiency_bonus
        stealth_roll = self.roller.roll(20) + stealth_mod

        spotted_by = []
        for enemy in state.living_enemies_of(actor):
            passive_perc = 10 + enemy.wis_mod
            e_profs = getattr(enemy.raw, "skill_proficiencies", {}) or {}
            if "perception" in e_profs:
                passive_perc += enemy.raw.proficiency_bonus
            if stealth_roll <= passive_perc:
                spotted_by.append(enemy.name)

        if not spotted_by:
            if "hidden" not in actor.conditions:
                actor.conditions.append("hidden")
            desc = f"{actor.name} hides successfully (Stealth {stealth_roll}). Enemies are unaware!"
        else:
            desc = (f"{actor.name} attempts to hide (Stealth {stealth_roll}) "
                    f"but is spotted by {', '.join(spotted_by)}.")

        self._log_event(run, round_num, turn_pos, actor.id, actor.name,
                        "hide", desc,
                        {"stealth_roll": stealth_roll, "hidden": not bool(spotted_by)})
        actor.action_used = True

    def _apply_search(self, run, state, actor, action, round_num, turn_pos):
        """Search: WIS(Perception) check to spot hidden enemies."""
        if actor.action_used:
            return

        perc_mod = actor.wis_mod
        skill_profs = getattr(actor.raw, "skill_proficiencies", {}) or {}
        if "perception" in skill_profs:
            perc_mod += actor.raw.proficiency_bonus
        perc_roll = self.roller.roll(20) + perc_mod

        found = []
        for enemy in state.living_enemies_of(actor):
            if "hidden" not in enemy.conditions:
                continue
            passive_stealth = 10 + enemy.dex_mod
            e_profs = getattr(enemy.raw, "skill_proficiencies", {}) or {}
            if "stealth" in e_profs:
                passive_stealth += enemy.raw.proficiency_bonus
            if perc_roll >= passive_stealth:
                enemy.conditions.remove("hidden")
                found.append(enemy.name)

        if found:
            desc = f"{actor.name} searches and spots {', '.join(found)} (Perception {perc_roll})!"
        else:
            desc = f"{actor.name} searches but finds nothing new (Perception {perc_roll})."

        self._log_event(run, round_num, turn_pos, actor.id, actor.name,
                        "search", desc,
                        {"perception_roll": perc_roll, "found": found})
        actor.action_used = True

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
        for enemy in list(state.living_enemies_of(mover)):
            if enemy.reaction_used or enemy.is_dead:
                continue
            if any(c in enemy.conditions for c in ["incapacitated", "paralyzed"]):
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
        if attacker.creature_type == "monster" and attacker.raw.actions:
            melee_actions = [
                a for a in attacker.raw.actions
                if a.get("attack_bonus") is not None or a.get("damage_dice")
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

        roll = self.roller.roll(20)
        total_attack = roll + attack_bonus
        crit = roll == 20
        fumble = roll == 1
        hit = crit or (not fumble and total_attack >= target.ac)

        damage = 0
        if hit:
            dice_count, dice_sides = self._parse_dice(damage_dice)
            roll_count = dice_count * 2 if crit else dice_count
            rolls = self.roller.roll_dice(roll_count, dice_sides)
            damage = max(1, sum(rolls) + damage_mod)
            target.current_hp = max(0, target.current_hp - damage)
            if target.current_hp == 0:
                target.is_dead = True
            state.threat.record_damage(attacker.id, target.id, damage)
            if target.is_dead:
                state.threat.record_kill(attacker.id, target.id, target.team, round_num)
            note = "CRIT! " if crit else ""
            desc = (f"OPPORTUNITY ATTACK: {note}{attacker.name} hits {target.name} with {weapon_name} "
                    f"for {damage} {damage_type} damage "
                    f"(roll {roll}+{attack_bonus}={total_attack} vs AC {target.ac}).")
            if target.is_dead:
                desc += f" {target.name} is dead!"
        else:
            fumble_note = "FUMBLE! " if fumble else ""
            desc = (f"OPPORTUNITY ATTACK: {fumble_note}{attacker.name} misses {target.name} with {weapon_name} "
                    f"(roll {roll}+{attack_bonus}={total_attack} vs AC {target.ac}).")

        self._log_event(run, round_num, turn_pos, attacker.id, attacker.name,
                        "opportunity_attack", desc,
                        {"target_id": target.id, "roll": roll, "total": total_attack,
                         "hit": hit, "crit": crit, "fumble": fumble,
                         "damage": damage, "damage_type": damage_type,
                         "target_hp": target.current_hp, "target_dead": target.is_dead,
                         "mover_from": list(from_cell), "mover_to": list(to_cell)})

        if hit:
            target.last_attacker_id = attacker.id
        if hit and target.is_dead:
            self._log_event(run, round_num, turn_pos, attacker.id, attacker.name,
                            "death", f"{target.name} has died.",
                            {"victim_id": target.id, "victim_name": target.name})

    # ------------------------------------------------------------------
    # Two-weapon fighting
    # ------------------------------------------------------------------

    def _apply_offhand_attack(self, run, state, actor, action, round_num, turn_pos):
        """Off-hand attack from Two-Weapon Fighting (no ability mod to damage by default)."""
        target_id = action.get("target_id")
        target = state.get_by_id(target_id) if target_id else None
        if target is None or target.is_dead:
            return
        if not state.grid.adjacent(actor.position, target.position):
            return

        weapon = action.get("weapon", {})
        props = weapon.get("properties") or []
        if "finesse" in props:
            mod = max(actor.str_mod, actor.dex_mod)
        else:
            mod = actor.str_mod
        attack_bonus = mod + actor.raw.proficiency_bonus
        damage_dice = weapon.get("damage_dice", "1d4")
        damage_type = weapon.get("damage_type", "slashing")
        weapon_name = weapon.get("name", "off-hand weapon")

        # Two-Weapon Fighting style adds ability modifier to damage
        has_twf_style = any(
            "two-weapon fighting" in (f.get("name", "").lower())
            for f in (actor.raw.class_features or [])
            if f.get("action_type") == "passive"
        )
        damage_mod = mod if has_twf_style else 0

        roll = self.roller.roll(20)
        total = roll + attack_bonus
        crit = roll == 20
        fumble = roll == 1
        hit = crit or (not fumble and total >= target.ac)

        damage = 0
        if hit:
            dice_count, dice_sides = self._parse_dice(damage_dice)
            roll_count = dice_count * 2 if crit else dice_count
            rolls = self.roller.roll_dice(roll_count, dice_sides)
            damage = max(1, sum(rolls) + damage_mod)
            target.current_hp = max(0, target.current_hp - damage)
            if target.current_hp == 0:
                target.is_dead = True
            state.threat.record_damage(actor.id, target.id, damage)
            if target.is_dead:
                state.threat.record_kill(actor.id, target.id, target.team, round_num)
            note = "CRIT! " if crit else ""
            desc = (f"{note}{actor.name} off-hand {weapon_name} hits {target.name} "
                    f"for {damage} {damage_type} damage "
                    f"(roll {roll}+{attack_bonus}={total} vs AC {target.ac}).")
            if target.is_dead:
                desc += f" {target.name} is dead!"
        else:
            fumble_note = "FUMBLE! " if fumble else ""
            desc = (f"{fumble_note}{actor.name} off-hand {weapon_name} misses {target.name} "
                    f"(roll {roll}+{attack_bonus}={total} vs AC {target.ac}).")

        self._log_event(run, round_num, turn_pos, actor.id, actor.name,
                        "off_hand_attack", desc,
                        {"target_id": target.id, "roll": roll, "total": total,
                         "hit": hit, "crit": crit, "fumble": fumble,
                         "damage": damage, "damage_type": damage_type,
                         "target_hp": target.current_hp, "target_dead": target.is_dead})

        if hit and target.is_dead:
            self._log_event(run, round_num, turn_pos, actor.id, actor.name,
                            "death", f"{target.name} has died.",
                            {"victim_id": target.id, "victim_name": target.name})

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

            return int(f.get("sneak_dice", 1))
        return 0  # no Sneak Attack feature found

    # ------------------------------------------------------------------
    # Channel Divinity feature implementations
    # ------------------------------------------------------------------

    def _apply_turn_undead(
        self, run: CombatRun, state: CombatState, actor: CreatureState, round_num: int, turn_pos: int,
    ) -> None:
        dc = 8 + actor.raw.proficiency_bonus + actor.wis_mod
        for enemy in state.living_enemies_of(actor):
            subtype = getattr(enemy.raw, "creature_subtype", "") or ""
            if "undead" not in subtype.lower():
                continue
            save = self._roll_save(enemy, "wisdom")
            if save < dc:
                if "turned" not in enemy.conditions:
                    enemy.conditions.append("turned")
                self._log_event(run, round_num, turn_pos, actor.id, actor.name,
                                "saving_throw",
                                f"{enemy.name} fails WIS save ({save} vs DC {dc}) — Turned!",
                                {"save_roll": save, "dc": dc, "saved": False,
                                 "save_ability": "wisdom", "spell_name": "Turn Undead",
                                 "caster_id": actor.id, "damage": 0})
            else:
                self._log_event(run, round_num, turn_pos, actor.id, actor.name,
                                "saving_throw",
                                f"{enemy.name} resists Turn Undead (WIS {save} vs DC {dc}).",
                                {"save_roll": save, "dc": dc, "saved": True,
                                 "save_ability": "wisdom", "spell_name": "Turn Undead",
                                 "caster_id": actor.id, "damage": 0})

    def _apply_preserve_life(
        self, run: CombatRun, state: CombatState, actor: CreatureState, round_num: int, turn_pos: int,
    ) -> None:
        level = getattr(actor.raw, "level", 1) or 1
        pool = 5 * level
        range_cells = 6  # 30 ft

        candidates = [
            c for c in state.living_allies_of(actor)
            if (c.current_hp < c.max_hp // 2
                and state.grid.distance(actor.position, c.position) <= range_cells)
        ]
        if actor.current_hp < actor.max_hp // 2:
            candidates.append(actor)

        if not candidates:
            self._log_event(run, round_num, turn_pos, actor.id, actor.name,
                            "use_feature", f"{actor.name} uses Preserve Life but no allies need healing.", {})
            return

        healed: list[str] = []
        for c in candidates:
            if pool <= 0:
                break
            cap = (c.max_hp // 2) - c.current_hp
            if cap <= 0:
                continue
            amount = min(pool, cap)
            c.current_hp += amount
            pool -= amount
            healed.append(f"{c.name} +{amount}HP")

        desc = f"{actor.name} uses Preserve Life: {'; '.join(healed)}." if healed else f"{actor.name} uses Preserve Life."
        self._log_event(run, round_num, turn_pos, actor.id, actor.name,
                        "use_feature", desc, {"feature": "Preserve Life", "healed": healed})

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
            return is_enemy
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
            target_ac = result.get("target_ac", 0)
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
            if result.get("damage"):
                breakdown = result.get("damage_breakdown")
                dmg_text = f"for {result['damage']} {dmg_type} damage"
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
        else:
            desc = f"{base} targeting {target_label}."

        if result.get("target_dead"):
            desc += f" {result.get('target_name', target_label)} is dead!"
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
            name = r.get("target_name", "?")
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
                ac = r.get("target_ac", 0)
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
        dead = [r["target_name"] for r in all_results if r.get("target_dead")]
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
            "target_id": target_id,
            "aoe": spell.aoe_type is not None,
            "targets": [r.get("target_id") for r in all_results],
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
            details["target_id"] = r.get("target_id", target_id)
            details["target_hp"] = r.get("target_hp")
            details["target_dead"] = r.get("target_dead", False)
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
            if r.get("damage"):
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

    def _resolve_spell_on_target(
        self,
        run: CombatRun,
        state: CombatState,
        actor: CreatureState,
        spell: Spell,
        target: CreatureState,
        round_num: int,
        turn_pos: int,
    ) -> dict[str, Any]:
        """Apply one spell to one target. Returns a result dict."""
        result: dict[str, Any] = {
            "target_id": target.id,
            "target_name": target.name,
            "hit": False,
            "saved": False,
            "damage": 0,
            "healing": 0,
            "conditions_applied": [],
            "target_hp": target.current_hp,
            "target_dead": False,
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
            result["target_ac"] = target.ac

            # Advantage/disadvantage on spell attack
            adv = any(c in target.conditions for c in ["blinded", "paralyzed", "restrained"])
            dis = "blinded" in actor.conditions

            if adv and not dis:
                _, _, roll = self.roller.roll_advantage()
            elif dis and not adv:
                _, _, roll = self.roller.roll_disadvantage()
            else:
                roll = self.roller.roll(20)

            crit = roll == 20
            fumble = roll == 1
            # Auto-crit for paralyzed in melee
            if "paralyzed" in target.conditions and spell.attack_type == "melee_spell":
                crit = True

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
                result["damage"] = damage
                result["damage_dice"] = dmg_info["dice_expr"]
                result["damage_rolls"] = dmg_info["rolls"]
                result["damage_modifier"] = dmg_info["modifier"]
                result["damage_breakdown"] = dmg_info["breakdown"]
                result["damage_crit"] = crit
                self._deal_damage(state, actor, target, damage, spell.damage_type or "force")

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
                    self._deal_damage(state, actor, target, sec_dmg, spell.secondary_damage_type or "acid")
                    result["damage"] += sec_dmg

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
                    result["damage"] = damage
                    result["damage_dice"] = dmg_info["dice_expr"]
                    result["damage_rolls"] = dmg_info["rolls"]
                    result["damage_modifier"] = dmg_info["modifier"]
                    breakdown = dmg_info["breakdown"]
                    if (saved and spell.damage_on_save_half and damage != full_damage) or \
                       (not saved and has_evasion):
                        breakdown = f"{breakdown}, halved (Evasion)" if has_evasion else f"{breakdown}, halved"
                    elif saved and has_evasion:
                        breakdown = f"{breakdown} (Evasion, no damage)"
                    result["damage_breakdown"] = breakdown
                    self._deal_damage(state, actor, target, damage, spell.damage_type or "force")
                    if target.is_concentrating and damage > 0:
                        conc = self._try_concentration_break(
                        state, target, damage, run, round_num, turn_pos,
                    )
                        if conc:
                            result["_concentration_pending"] = conc

            if not saved:
                self._apply_conditions(state, actor, spell, target, result)
                self._handle_special_effects(state, actor, spell, target, result.get("damage", 0))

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
            # Utility / buff spell (no attack/save/heal)
            self._handle_special_effects(state, actor, spell, target, 0)
            result["hit"] = True

        result["target_hp"] = target.current_hp
        result["target_dead"] = target.is_dead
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
            if cond not in target.conditions:
                target.conditions.append(cond)
                result["conditions_applied"].append(cond)
                if spell.duration_rounds != 0:
                    target.active_effects.append({
                        "type": "condition",
                        "condition": cond,
                        "source_actor_id": actor.id,
                        "spell_id": getattr(spell, "id", None),
                        "duration_rounds": spell.duration_rounds,
                        "concentration": spell.concentration,
                    })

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
    ) -> None:
        target.current_hp = max(0, target.current_hp - damage)
        if target.current_hp == 0:
            target.is_dead = True
        state.threat.record_damage(actor.id, target.id, damage)
        if target.is_dead:
            state.threat.record_kill(actor.id, target.id, target.team, state.round_number)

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
            self._break_concentration(state, target, run, round_num, turn_pos)
            return {
                "target_id": target.id,
                "target_name": target.name,
                "dc": dc,
                "roll": con_roll,
            }
        return None

    def _log_concentration_break(
        self,
        run: CombatRun,
        round_num: int,
        turn_pos: int,
        info: dict[str, Any],
    ) -> None:
        name = info["target_name"]
        con_roll = info["roll"]
        dc = info["dc"]
        self._log_event(
            run, round_num, turn_pos, info["target_id"], name,
            "concentration_break",
            f"{name}'s concentration is broken! (CON save {con_roll} vs DC {dc}).",
            {"dc": dc, "roll": con_roll},
        )

    def _break_concentration(
        self,
        state: CombatState,
        actor: CreatureState,
        run: CombatRun | None = None,
        round_num: int | None = None,
        turn_pos: int | None = None,
    ) -> None:
        """End the actor's concentration and remove sourced conditions/effects."""
        actor.is_concentrating = False
        actor.concentrating_spell_id = None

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
                    if cond and cond in creature.conditions:
                        creature.conditions.remove(cond)

        # Remove global AoE effects from this caster
        zones_to_remove = [
            e for e in state.global_effects
            if e.get("concentration") and e.get("source_actor_id") == actor.id
        ]
        if run is not None:
            for geff in zones_to_remove:
                self._log_zone_removed(run, round_num, turn_pos, geff, "concentration")
        state.global_effects = [
            e for e in state.global_effects
            if not (e.get("concentration") and e.get("source_actor_id") == actor.id)
        ]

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
            )
            for t in effect_types
        )

    def _zone_triggers_on_enter(self, geff: dict) -> bool:
        effect_types = geff.get("effect_types")
        if not effect_types:
            return False
        return any(
            t in ("aoe_damage_on_enter_or_start", "caster_aura_damage_on_enter_or_start")
            for t in effect_types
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
        target_id: int,
        target_name: str,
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
        if damage > 0:
            desc = (
                f"{target_name} makes a {ability} save: {save_roll} vs DC {dc} "
                f"({outcome}), takes {damage} {damage_type} damage."
            )
        else:
            desc = (
                f"{target_name} makes a {ability} save: {save_roll} vs DC {dc} "
                f"({outcome})."
            )
        breakdown = result.get("damage_breakdown")
        if breakdown and damage > 0:
            desc = desc.replace(
                f"takes {damage} {damage_type} damage.",
                f"takes {damage} {damage_type} damage ({breakdown}).",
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
            "target_hp": result.get("target_hp"),
            "target_dead": result.get("target_dead", False),
            "source": source,
        }
        if breakdown:
            details["damage_breakdown"] = breakdown
        self._log_event(
            run, round_num, turn_pos, target_id, target_name,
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
            self._deal_damage(state, source, actor, damage, damage_type)

        result: dict[str, Any] = {
            "save_roll": save_roll if geff.get("save_ability") else None,
            "dc": dc if geff.get("save_ability") else None,
            "saved": saved,
            "damage": damage,
            "damage_breakdown": breakdown or None,
            "damage_type": damage_type,
            "target_hp": actor.current_hp,
            "target_dead": actor.is_dead,
        }
        if geff.get("save_ability"):
            self._log_saving_throw(
                run, round_num, turn_pos,
                target_id=actor.id,
                target_name=actor.name,
                caster_id=source.id,
                spell_name=geff.get("spell_name", "spell"),
                spell_id=geff.get("spell_id"),
                save_ability=geff["save_ability"],
                result=result,
                source="zone",
            )
        elif damage > 0:
            self._log_event(
                run, round_num, turn_pos, actor.id, actor.name,
                "aoe_damage",
                f"{actor.name} takes {damage} {damage_type} "
                f"damage from {geff.get('spell_name', 'spell')}.",
                {
                    "damage": damage,
                    "damage_type": damage_type,
                    "target_hp": actor.current_hp,
                    "target_dead": actor.is_dead,
                },
            )

        if actor.is_dead:
            self._log_event(run, round_num, turn_pos, actor.id, actor.name,
                            "death", f"{actor.name} has died.",
                            {"victim_id": actor.id, "victim_name": actor.name})
            return True
        return False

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
            if not self._zone_affects_creature(actor, geff, source):
                continue
            was_in = self._position_in_zone(old_pos, geff, state.grid, source)
            now_in = self._position_in_zone(new_pos, geff, state.grid, source)
            if now_in and not was_in:
                if self._apply_zone_damage(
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
        # 1. Global AoE damage (Spirit Guardians, Wall of Fire, etc.)
        for geff in list(state.global_effects):
            source = state.get_by_id(geff["source_actor_id"])
            if source is None or source.is_dead:
                self._log_zone_removed(run, round_num, turn_pos, geff, "source_dead")
                state.global_effects.remove(geff)
                continue

            if not self._zone_triggers_on_turn_start(geff):
                continue
            if not self._zone_affects_creature(actor, geff, source):
                continue
            if not self._creature_in_zone(actor, geff, state.grid, source):
                continue

            if self._apply_zone_damage(
                run, state, actor, geff, source, round_num, turn_pos,
            ):
                return

        # 2. Decrement fixed-duration active effects and expire them
        expired = [e for e in actor.active_effects if e.get("duration_rounds", 0) > 0]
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
                            {"condition": cond},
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
        roll = self.roller.roll(20)
        mod = target.modifier(ability)
        profs = getattr(target.raw, "saving_throw_proficiencies", None) or []
        if ability in profs:
            mod += target.raw.proficiency_bonus

        # Bless / Bane adjustments on the saving creature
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
                }
                for c in states
            ]
        }
