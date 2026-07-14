"""
Central registry for how conditions affect combat mechanics.

Step 1: attack-roll hooks. Step 2: turn-skip, movement, saves, charm.
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Literal, NamedTuple

if TYPE_CHECKING:
    from engine.combat import CombatState, CreatureState
    from engine.roll_modifiers import RollMode

NormalizedAttackMode = Literal["melee", "ranged"]
ForcedMovement = Literal["block_closer_to_source", "flee_source"]

if TYPE_CHECKING:
    AttackRollFn = Callable[
        [CreatureState, CreatureState, str, NormalizedAttackMode],
        tuple[list[str], list[str]],
    ]
else:
    AttackRollFn = Callable[..., tuple[list[str], list[str]]]


@dataclass(frozen=True)
class ConditionDef:
    name: str
    attacker_dis: bool = False
    attacker_adv: bool = False
    attacks_against_adv: bool = False
    attacks_against_dis: bool = False
    attacks_against_adv_label: str | None = None
    attacks_against_dis_label: str | None = None
    melee_auto_crit: bool = False
    reveal_on_attack: bool = False
    attack_roll_fn: AttackRollFn | None = None
    skips_turn: bool = False
    blocks_reactions: bool = False
    speed_multiplier: float | None = None
    auto_fail_saves: frozenset[str] = field(default_factory=frozenset)
    save_dis_abilities: frozenset[str] = field(default_factory=frozenset)
    forced_movement: ForcedMovement | None = None
    # Self-imposed stances that lapse at the start of the creature's own turn.
    clears_at_turn_start: bool = False


def _prone_target_contributions(
    _attacker: CreatureState,
    _target: CreatureState,
    _attack_mode: str,
    norm: NormalizedAttackMode,
) -> tuple[list[str], list[str]]:
    if norm == "melee":
        return ["Target Prone"], []
    return [], ["Target Prone (ranged)"]


_CONDITION_LIST: list[ConditionDef] = [
    ConditionDef(name="blinded", attacker_dis=True, attacks_against_adv=True),
    ConditionDef(
        name="heavily_obscured",
        attacker_dis=True,
        attacks_against_adv=True,
    ),
    ConditionDef(name="poisoned", attacker_dis=True),
    ConditionDef(name="frightened", attacker_dis=True, forced_movement="block_closer_to_source"),
    ConditionDef(name="prone", attacker_dis=True, attack_roll_fn=_prone_target_contributions),
    ConditionDef(name="hidden", attacker_adv=True, reveal_on_attack=True),
    ConditionDef(
        name="paralyzed",
        attacks_against_adv=True,
        melee_auto_crit=True,
        skips_turn=True,
        blocks_reactions=True,
        auto_fail_saves=frozenset({"strength", "dexterity"}),
    ),
    ConditionDef(
        name="restrained",
        attacks_against_adv=True,
        speed_multiplier=0.0,
        save_dis_abilities=frozenset({"dexterity"}),
    ),
    ConditionDef(
        name="dodging",
        attacks_against_dis=True,
        attacks_against_dis_label="Dodge",
        clears_at_turn_start=True,
    ),
    ConditionDef(
        name="reckless_attacking",
        attacks_against_adv=True,
        attacks_against_adv_label="Reckless Attack",
        clears_at_turn_start=True,
    ),
    ConditionDef(name="grappled", speed_multiplier=0.5),
    ConditionDef(name="turned", forced_movement="flee_source"),
    ConditionDef(
        name="stunned",
        skips_turn=True,
        blocks_reactions=True,
        attacks_against_adv=True,
        auto_fail_saves=frozenset({"strength", "dexterity"}),
    ),
    ConditionDef(
        name="slowed",
        speed_multiplier=0.5,
        save_dis_abilities=frozenset({"dexterity"}),
        blocks_reactions=True,
    ),
    ConditionDef(name="charmed"),
    ConditionDef(name="incapacitated", skips_turn=True, blocks_reactions=True),
    ConditionDef(
        name="unconscious",
        skips_turn=True,
        blocks_reactions=True,
        speed_multiplier=0.0,
        attacks_against_adv=True,
        auto_fail_saves=frozenset({"strength", "dexterity"}),
    ),
    ConditionDef(
        name="invisible",
        attacker_adv=True,
        attacks_against_dis=True,
        attacks_against_dis_label="Target Invisible",
    ),
]

CONDITION_DEFS: dict[str, ConditionDef] = {d.name: d for d in _CONDITION_LIST}


def _iter_active_defs(creature: CreatureState) -> list[ConditionDef]:
    out: list[ConditionDef] = []
    for cond in creature.conditions:
        defn = CONDITION_DEFS.get(cond)
        if defn is not None:
            out.append(defn)
    return out


def normalize_attack_mode(attack_mode: str) -> NormalizedAttackMode:
    if attack_mode in ("melee", "melee_spell"):
        return "melee"
    return "ranged"


def _label_for_attacker(defn: ConditionDef) -> str:
    return defn.name.replace("_", " ").title()


def _label_for_target(defn: ConditionDef, *, advantage: bool) -> str:
    if advantage and defn.attacks_against_adv_label:
        return defn.attacks_against_adv_label
    if not advantage and defn.attacks_against_dis_label:
        return defn.attacks_against_dis_label
    return f"Target {_label_for_attacker(defn)}"


def attack_roll_contributions(
    attacker: CreatureState,
    target: CreatureState,
    attack_mode: str,
) -> tuple[list[str], list[str]]:
    adv_labels: list[str] = []
    dis_labels: list[str] = []
    norm = normalize_attack_mode(attack_mode)

    for cond in attacker.conditions:
        defn = CONDITION_DEFS.get(cond)
        if defn is None:
            continue
        if defn.attacker_dis:
            dis_labels.append(_label_for_attacker(defn))
        if defn.attacker_adv:
            adv_labels.append(_label_for_attacker(defn))

    for cond in target.conditions:
        defn = CONDITION_DEFS.get(cond)
        if defn is None:
            continue
        if defn.attacks_against_adv:
            adv_labels.append(_label_for_target(defn, advantage=True))
        if defn.attacks_against_dis:
            dis_labels.append(_label_for_target(defn, advantage=False))
        if defn.attack_roll_fn is not None:
            extra_adv, extra_dis = defn.attack_roll_fn(attacker, target, attack_mode, norm)
            adv_labels.extend(extra_adv)
            dis_labels.extend(extra_dis)

    return adv_labels, dis_labels


def melee_auto_crit(target: CreatureState, attack_mode: str) -> bool:
    if normalize_attack_mode(attack_mode) != "melee":
        return False
    return any(
        d.melee_auto_crit for d in _iter_active_defs(target)
    )


def reveal_attacker_on_attack(attacker: CreatureState, roll_mode: RollMode) -> None:
    if roll_mode == "disadvantage":
        return
    if "hidden" not in attacker.conditions:
        return
    from engine.roll_modifiers import expire_roll_modifiers, remove_roll_modifier

    remove_roll_modifier(attacker, "condition:hidden")
    expire_roll_modifiers(attacker, "on_first_attack")
    if "hidden" in attacker.conditions:
        attacker.conditions.remove("hidden")


def can_take_turn(creature: CreatureState) -> bool:
    if creature.is_dead:
        return False
    return not any(d.skips_turn for d in _iter_active_defs(creature))


def can_take_reactions(creature: CreatureState) -> bool:
    if creature.is_dead:
        return False
    return not any(d.blocks_reactions for d in _iter_active_defs(creature))


def effective_speed(creature: CreatureState) -> int:
    if creature.is_dead:
        return 0
    multiplier = 1.0
    for defn in _iter_active_defs(creature):
        if defn.speed_multiplier is not None:
            multiplier = min(multiplier, defn.speed_multiplier)
    return max(0, int(creature.speed * multiplier))


def condition_source_id(creature: CreatureState, condition: str) -> int | None:
    for eff in creature.active_effects:
        if eff.get("type") == "condition" and eff.get("condition") == condition:
            sid = eff.get("source_actor_id")
            if sid is not None:
                return int(sid)
    return None


def charm_controller_id(creature: CreatureState) -> int | None:
    if "charmed" not in creature.conditions:
        return None
    return condition_source_id(creature, "charmed")


def charm_blocks_attack(attacker: CreatureState, target: CreatureState) -> bool:
    if "charmed" not in attacker.conditions:
        return False
    controller = charm_controller_id(attacker)
    return controller is not None and controller == target.id


def is_dominated_puppet(creature: CreatureState) -> bool:
    return charm_controller_id(creature) is not None


def movement_allowed(
    creature: CreatureState,
    dest: tuple[int, int],
    state: CombatState,
) -> bool:
    if effective_speed(creature) <= 0:
        return dest == creature.position
    grid = state.grid
    for defn in _iter_active_defs(creature):
        if defn.forced_movement == "block_closer_to_source":
            source_id = condition_source_id(creature, defn.name)
            if source_id is None:
                continue
            source = state.get_by_id(source_id)
            if source is None or source.is_dead:
                continue
            if grid.distance(dest, source.position) < grid.distance(creature.position, source.position):
                return False
    return True


class SaveModifiers(NamedTuple):
    """Outcome of aggregating condition effects on a saving throw.

    No current condition grants save *advantage*, so only auto-fail and
    disadvantage are modelled. Add an advantage field here if that changes.
    """

    auto_fail: bool
    disadvantage: bool
    labels: tuple[str, ...]


def save_roll_modifiers(creature: CreatureState, ability: str) -> SaveModifiers:
    labels: list[str] = []
    for defn in _iter_active_defs(creature):
        if ability in defn.auto_fail_saves:
            return SaveModifiers(True, True, (f"{_label_for_attacker(defn)} (auto-fail)",))
        if ability in defn.save_dis_abilities:
            labels.append(_label_for_attacker(defn))
    return SaveModifiers(False, bool(labels), tuple(labels))


def save_is_auto_fail(creature: CreatureState, ability: str) -> bool:
    return save_roll_modifiers(creature, ability).auto_fail


SOURCE_TURN_START = "source_turn_start"


def add_condition(
    creature: CreatureState,
    name: str,
    *,
    source_actor_id: int | None = None,
    spell_id: int | None = None,
    duration_rounds: int = 0,
    concentration: bool = False,
    expires: str | None = None,
) -> bool:
    """Append condition and optional active_effect metadata. Returns True if newly added."""
    added = False
    if name not in creature.conditions:
        creature.conditions.append(name)
        added = True
    if duration_rounds != 0 or concentration or source_actor_id is not None or expires:
        entry: dict = {
            "type": "condition",
            "condition": name,
            "source_actor_id": source_actor_id,
            "spell_id": spell_id,
            "duration_rounds": duration_rounds,
            "concentration": concentration,
        }
        if expires:
            entry["expires"] = expires
        creature.active_effects.append(entry)
    return added


def expire_source_turn_start_effects(
    state: CombatState,
    source_actor_id: int,
) -> list[tuple[CreatureState, str]]:
    """Remove effects keyed to expire at the start of *source_actor_id*'s turn.

    Returns (bearer, condition_name) for each condition removed.
    """
    removed: list[tuple[CreatureState, str]] = []
    for creature in state.creatures:
        if creature.is_dead:
            continue
        to_drop: list[dict] = []
        for eff in creature.active_effects:
            if eff.get("expires") != SOURCE_TURN_START:
                continue
            if eff.get("source_actor_id") != source_actor_id:
                continue
            to_drop.append(eff)
        for eff in to_drop:
            creature.active_effects.remove(eff)
            if eff.get("type") != "condition":
                continue
            cond = eff.get("condition")
            if not cond:
                continue
            still_active = any(
                e.get("type") == "condition" and e.get("condition") == cond
                for e in creature.active_effects
            )
            if cond in creature.conditions and not still_active:
                creature.conditions.remove(cond)
                removed.append((creature, cond))
    return removed


def remove_condition(creature: CreatureState, name: str) -> None:
    if name in creature.conditions:
        creature.conditions.remove(name)
    creature.active_effects = [
        e for e in creature.active_effects
        if not (e.get("type") == "condition" and e.get("condition") == name)
    ]


def apply_unconscious_on_zero(creature: CreatureState) -> list[str]:
    """PC drops to 0 HP: unconscious + prone, not dead. Returns conditions added.

    Monsters are marked dead by ``combat_damage._mark_dead``; this is PC-only.
    """
    creature.current_hp = 0
    creature.is_dead = False
    creature.death_save_successes = 0
    creature.death_save_failures = 0
    creature.is_stable = False
    added: list[str] = []
    if add_condition(creature, "unconscious"):
        added.append("unconscious")
    if add_condition(creature, "prone"):
        added.append("prone")
    return added


def clear_turn_start_conditions(creature: CreatureState) -> list[str]:
    """Remove conditions flagged to lapse at the start of the creature's turn.

    Note: any roll-modifier side effects (e.g. Dodge/Reckless advantage) are
    expired separately via ``roll_modifiers.expire_roll_modifiers``.
    """
    cleared: list[str] = []
    for cond in list(creature.conditions):
        defn = CONDITION_DEFS.get(cond)
        if defn is not None and defn.clears_at_turn_start:
            remove_condition(creature, cond)
            cleared.append(cond)
    return cleared


def wake_from_unconscious(creature: CreatureState) -> list[str]:
    removed: list[str] = []
    if "unconscious" in creature.conditions:
        remove_condition(creature, "unconscious")
        removed.append("unconscious")
    creature.death_save_successes = 0
    creature.death_save_failures = 0
    creature.is_stable = False
    return removed
