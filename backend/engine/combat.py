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

from sqlalchemy.orm import Session

from engine.dice import SeededRoller
from engine.grid import GridMap
from models.creature import Creature
from models.encounter import CombatEvent, CombatRun, Encounter, EncounterCreature

_MAX_ROUNDS = 100  # safety cap to prevent infinite loops
_END_ROUND = -1   # synthetic round number for combat_end events (displayed as "End")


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
    """
    Return 'melee', 'ranged', or 'thrown'.

    Thrown weapons used at adjacent range count as melee; at longer range they
    count as a thrown (ranged) attack that requires line of sight.
    """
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

    # Monster action: 5ft range = melee
    action_range = attack_info.get("range", "5ft")
    return "melee" if action_range.startswith("5") else "ranged"


# ---------------------------------------------------------------------------
# Runtime creature state
# ---------------------------------------------------------------------------

@dataclass
class CreatureState:
    id: int                    # placement ID (unique even for repeated creature templates)
    creature_template_id: int  # original Creature.id for reference
    name: str
    creature_type: str  # "pc" | "monster"
    team: str | None
    raw: Creature        # reference to ORM object (read-only during run)

    max_hp: int
    current_hp: int
    ac: int
    speed: int           # in cells (speed ft / 5)

    position: tuple[int, int]

    initiative: int = 0
    movement_remaining: float = 0.0
    action_used: bool = False
    bonus_action_used: bool = False
    reaction_used: bool = False
    is_dead: bool = False
    is_concentrating: bool = False
    conditions: list[str] = field(default_factory=list)

    # Spell slot snapshot (mutable during run)
    spell_slots: dict | None = None
    # Class feature uses snapshot
    class_feature_uses: dict | None = None

    # Persistent target memory (set/updated by AI each turn)
    target_id: int | None = None
    # Last creature that landed a successful hit on this creature (reactive aggression)
    last_attacker_id: int | None = None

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
# Threat ledger — tracks cumulative damage and kills across the whole combat
# ---------------------------------------------------------------------------

@dataclass
class ThreatLedger:
    """
    Runtime-only record of who has dealt damage to whom and who killed whom.
    Used by TacticalAI to compute per-enemy threat scores each turn.

    damage[attacker_id][victim_id] = cumulative HP dealt
    kills = list of (killer_id, victim_id, victim_team, round_num)
    """
    damage: dict[int, dict[int, int]] = field(default_factory=dict)
    kills: list[tuple[int, int, str | None, int]] = field(default_factory=list)

    def record_damage(self, attacker_id: int, victim_id: int, amount: int) -> None:
        self.damage.setdefault(attacker_id, {})
        self.damage[attacker_id][victim_id] = self.damage[attacker_id].get(victim_id, 0) + amount

    def record_kill(self, killer_id: int, victim_id: int, victim_team: str | None, round_num: int) -> None:
        self.kills.append((killer_id, victim_id, victim_team, round_num))


# ---------------------------------------------------------------------------
# Full combat state (passed to AI each turn)
# ---------------------------------------------------------------------------

@dataclass
class CombatState:
    grid: GridMap
    creatures: list[CreatureState]
    round_number: int = 0
    threat: ThreatLedger = field(default_factory=ThreatLedger)

    def all_living(self) -> list[CreatureState]:
        return [c for c in self.creatures if not c.is_dead]

    def living_enemies_of(self, actor: CreatureState) -> list[CreatureState]:
        living = self.all_living()
        if actor.team:
            return [c for c in living if c.team != actor.team and c.id != actor.id]
        # No team: everyone else is an enemy (free-for-all)
        return [c for c in living if c.id != actor.id]

    def living_allies_of(self, actor: CreatureState) -> list[CreatureState]:
        if not actor.team:
            return []
        return [c for c in self.all_living() if c.team == actor.team and c.id != actor.id]

    def get_by_id(self, creature_id: int) -> CreatureState | None:
        return next((c for c in self.creatures if c.id == creature_id), None)


# ---------------------------------------------------------------------------
# Combat runner
# ---------------------------------------------------------------------------

class CombatRunner:
    def __init__(self, db: Session, run: CombatRun):
        self.db = db
        self.run = run
        self.roller = SeededRoller(run.seed)
        self._seq = 0  # event sequence counter

    def execute(self) -> None:
        """Run combat until complete or the round cap is hit."""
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

        # Build runtime states — keyed by placement.id so the same creature
        # template can appear multiple times without ID collisions.
        name_counts = Counter(creatures_db[p.creature_id].name for p in placements)
        name_seen: Counter = Counter()

        states: list[CreatureState] = []
        for placement in placements:
            raw = creatures_db[placement.creature_id]
            if name_counts[raw.name] > 1:
                idx = name_seen[raw.name]
                display_name = f"{raw.name} {chr(65 + idx)}"  # "Goblin A", "Goblin B", …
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
                speed=raw.speed // 5,  # convert ft to cells
                position=(placement.start_x, placement.start_y),
                spell_slots=copy.deepcopy(raw.spell_slots) if raw.spell_slots else None,
                class_feature_uses={
                    f["name"]: f.get("current_uses", 0)
                    for f in (raw.class_features or [])
                },
            )
            states.append(cs)

        # Save initial state snapshot
        if run.initial_state is None:
            run.initial_state = self._snapshot(states)
            db.flush()

        run.status = "running"
        db.flush()

        state = CombatState(grid=grid, creatures=states)

        self._log_event(
            run, 0, None, None, None, "round_start",
            "Combat begins! Rolling initiative.", {},
        )

        # Roll initiative
        self._roll_initiative(state)
        initiative_order = sorted(state.all_living(), key=lambda c: (-c.initiative, -c.dex_mod))

        # Main round loop
        for round_num in range(1, _MAX_ROUNDS + 1):
            state.round_number = round_num
            self._log_event(run, round_num, None, None, None, "round_start", f"Round {round_num} begins.", {})

            for turn_pos, actor in enumerate(initiative_order):
                if actor.is_dead:
                    continue
                if not state.living_enemies_of(actor):
                    break  # combat over

                # Reset per-turn resources (Dodge lasts until start of your next turn)
                if "dodging" in actor.conditions:
                    actor.conditions.remove("dodging")
                actor.movement_remaining = float(actor.speed)
                actor.action_used = False
                actor.bonus_action_used = False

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

            # Rebuild initiative order (remove dead)
            initiative_order = [c for c in initiative_order if not c.is_dead]
            teams_alive = {c.team for c in initiative_order if c.team}
            if teams_alive and len(teams_alive) <= 1:
                self._log_event(run, _END_ROUND, None, None, None, "combat_end",
                                "Only one side remains. Combat ends.", {})
                run.status = "complete"
                run.completed_at = datetime.now(UTC)
                db.commit()
                return

        # Round cap reached
        self._log_event(run, _END_ROUND, None, None, None, "combat_end",
                        f"Combat ended after {_MAX_ROUNDS} rounds (cap reached).", {})
        run.status = "complete"
        run.completed_at = datetime.now(UTC)
        db.commit()

    # ------------------------------------------------------------------
    # Turn execution
    # ------------------------------------------------------------------

    def _execute_turn(
        self,
        run: CombatRun,
        state: CombatState,
        actor: CreatureState,
        round_num: int,
        turn_pos: int,
    ) -> None:
        """Execute one creature's turn."""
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
                self._log_event(run, round_num, turn_pos, actor.id, actor.name,
                                "disengage", f"{actor.name} uses the Disengage action.", {})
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

            elif atype == "skip":
                self._log_event(run, round_num, turn_pos, actor.id, actor.name,
                                "skip", f"{actor.name} takes no action.", {})

    # ------------------------------------------------------------------
    # Action resolvers
    # ------------------------------------------------------------------

    def _apply_move(
        self,
        run: CombatRun,
        state: CombatState,
        actor: CreatureState,
        action: dict,
        round_num: int,
        turn_pos: int,
    ) -> None:
        dest = tuple(action["destination"])
        cost = action.get("cost", 1.0)
        if cost > actor.movement_remaining:
            return
        old_pos = actor.position

        # Compute the actual A* path for faithful trail visualisation in the UI.
        occupied = {c.position for c in state.all_living() if c.id != actor.id}
        path = state.grid.find_path(old_pos, dest, occupied=occupied)
        if not path:
            path = [old_pos, dest]
        else:
            path = state.grid.smooth_path(path)

        actor.position = dest
        actor.movement_remaining -= cost
        self._log_event(run, round_num, turn_pos, actor.id, actor.name,
                        "move",
                        f"{actor.name} moves from {_cell_label(old_pos)} to {_cell_label(dest)} ({int(cost * 5)}ft).",
                        {"from": list(old_pos), "to": list(dest), "cost_cells": cost,
                         "path": [list(p) for p in path]})

    def _apply_attack(
        self,
        run: CombatRun,
        state: CombatState,
        actor: CreatureState,
        action: dict,
        round_num: int,
        turn_pos: int,
    ) -> None:
        if actor.action_used:
            return
        target = state.get_by_id(action["target_id"])
        if target is None or target.is_dead:
            return

        attack_info = action.get("attack", {})
        attack_mode = _resolve_attack_mode(
            attack_info, actor.position, target.position, state.grid
        )

        # Range enforcement based on resolved mode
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
        mode_label = {"melee": "melee", "ranged": "ranged", "thrown": "thrown"}.get(attack_mode, "melee")

        # Roll attack
        if "dodging" in target.conditions:
            d1, d2, roll = self.roller.roll_disadvantage()
            roll_note = f"(disadvantage: {d1}, {d2})"
        else:
            roll = self.roller.roll(20)
            roll_note = ""

        fumble = (roll == 1)
        total_attack = roll + attack_bonus
        crit = roll == 20
        hit = crit or (not fumble and total_attack >= target.ac)

        damage = 0
        damage_rolls_list: list[int] = []

        if hit:
            dice_count, dice_sides = self._parse_dice(damage_dice)
            roll_count = dice_count * 2 if crit else dice_count
            damage_rolls_list = self.roller.roll_dice(roll_count, dice_sides)
            damage = max(1, sum(damage_rolls_list) + damage_mod)
            note = "CRITICAL HIT! " if crit else ""
            target.current_hp -= damage
            result = (f"{note}{actor.name} hits {target.name} with {mode_label} {weapon_name} "
                      f"for {damage} {damage_type} damage "
                      f"(roll {roll}{roll_note}+{attack_bonus}={total_attack} vs AC {target.ac}).")

            if target.current_hp <= 0:
                target.current_hp = 0
                target.is_dead = True
                result += f" {target.name} is dead!"
        else:
            fumble_note = "FUMBLE! " if fumble else ""
            result = (f"{fumble_note}{actor.name} misses {target.name} with {mode_label} {weapon_name} "
                      f"(roll {roll}{roll_note}+{attack_bonus}={total_attack} vs AC {target.ac}).")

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
        if hit:
            target.last_attacker_id = actor.id
            state.threat.record_damage(actor.id, target.id, damage)
        if hit and target.is_dead:
            state.threat.record_kill(actor.id, target.id, target.team, round_num)
            self._log_event(run, round_num, turn_pos, actor.id, actor.name,
                            "death", f"{target.name} has died.",
                            {"victim_id": target.id, "victim_name": target.name})
        actor.action_used = True

    def _apply_spell(
        self,
        run: CombatRun,
        state: CombatState,
        actor: CreatureState,
        action: dict,
        round_num: int,
        turn_pos: int,
    ) -> None:
        if actor.action_used:
            return
        spell = action.get("spell", {})
        spell_name = spell.get("name", "Unknown Spell")
        spell_level = spell.get("level", 1)
        target_id = action.get("target_id")
        is_aoe = action.get("aoe", False)

        # Consume spell slot
        if actor.spell_slots:
            slot = actor.spell_slots.get(str(spell_level), {})
            if slot.get("current", 0) > 0:
                slot["current"] -= 1

        target_name = "the area"
        if target_id:
            target = state.get_by_id(target_id)
            target_name = target.name if target else "unknown"

        damage_dice = spell.get("damage_dice")
        healing_dice = spell.get("healing_dice")
        target_obj = state.get_by_id(target_id) if target_id else None
        if healing_dice and target_obj and not target_obj.is_dead:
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
            "aoe": is_aoe,
        }
        if target_obj and (damage_dice or healing_dice):
            spell_details["target_hp"] = target_obj.current_hp
        self._log_event(run, round_num, turn_pos, actor.id, actor.name,
                        "spell_cast", desc, spell_details)
        actor.action_used = True
        actor.is_concentrating = spell.get("concentration", False)

        # Log death from spell damage
        if damage_dice:
            target_obj = state.get_by_id(target_id) if target_id else None
            if target_obj and target_obj.is_dead:
                self._log_event(run, round_num, turn_pos, actor.id, actor.name,
                                "death", f"{target_obj.name} has died.",
                                {"victim_id": target_obj.id, "victim_name": target_obj.name})

    def _apply_bonus_action(
        self,
        run: CombatRun,
        state: CombatState,
        actor: CreatureState,
        action: dict,
        round_num: int,
        turn_pos: int,
    ) -> None:
        ba = action.get("action", {})
        ba_name = ba.get("name", "bonus action")
        target_id = action.get("target_id")
        target = state.get_by_id(target_id) if target_id else None

        # Simple resolution: if it's an attack-like bonus action, roll it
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

    def _apply_feature(
        self,
        run: CombatRun,
        state: CombatState,
        actor: CreatureState,
        action: dict,
        round_num: int,
        turn_pos: int,
    ) -> None:
        feature = action.get("feature", {})
        fname = feature.get("name", "class feature")
        grants = action.get("grants")

        # Mark feature as used
        if actor.class_feature_uses is not None:
            uses = actor.class_feature_uses.get(fname, 0)
            actor.class_feature_uses[fname] = uses + 1

        desc = f"{actor.name} uses {fname}."
        self._log_event(run, round_num, turn_pos, actor.id, actor.name,
                        "use_feature", desc,
                        {"feature": fname, "grants": grants})

        # Action Surge: un-use the action so the AI can act again
        if grants == "extra_action":
            actor.action_used = False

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
    # Utilities
    # ------------------------------------------------------------------

    def _resolve_damage_modifier(self, actor: CreatureState, attack_info: dict) -> int:
        """Return the ability score modifier applied to damage (not proficiency bonus)."""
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
        # Monster actions: modifier baked into damage_dice string
        return 0

    def _resolve_attack_stats(
        self, actor: CreatureState, attack_info: dict
    ) -> tuple[int, str, str]:
        """Return (attack_bonus, damage_dice_str, damage_type)."""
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

        # Monster action
        attack_bonus = attack_info.get("attack_bonus", actor.str_mod + actor.raw.proficiency_bonus)
        damage_dice = attack_info.get("damage_dice", "1d6")
        damage_type = attack_info.get("damage_type", "bludgeoning")
        return attack_bonus, damage_dice, damage_type

    @staticmethod
    def _attack_name(attack_info: dict) -> str:
        """Return a human-readable name for the attack (e.g. 'Shortsword', 'unarmed strike')."""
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
