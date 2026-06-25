"""
Central registry for how conditions affect combat mechanics.

Step 1: attack-roll hooks (advantage/disadvantage, melee auto-crit, hidden reveal).
Turn-skip, movement, and save modifiers are step 2+.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Callable, Literal

if TYPE_CHECKING:
    from engine.combat import CreatureState
    from engine.roll_modifiers import RollMode

NormalizedAttackMode = Literal["melee", "ranged"]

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


def _prone_target_contributions(
    _attacker: CreatureState,
    _target: CreatureState,
    _attack_mode: str,
    norm: NormalizedAttackMode,
) -> tuple[list[str], list[str]]:
    if norm == "melee":
        return ["Target Prone"], []
    return [], ["Target Prone (ranged)"]


CONDITION_DEFS: dict[str, ConditionDef] = {
    "blinded": ConditionDef(
        name="blinded",
        attacker_dis=True,
        attacks_against_adv=True,
    ),
    "poisoned": ConditionDef(name="poisoned", attacker_dis=True),
    "frightened": ConditionDef(name="frightened", attacker_dis=True),
    "prone": ConditionDef(
        name="prone",
        attacker_dis=True,
        attack_roll_fn=_prone_target_contributions,
    ),
    "hidden": ConditionDef(name="hidden", attacker_adv=True, reveal_on_attack=True),
    "paralyzed": ConditionDef(
        name="paralyzed",
        attacks_against_adv=True,
        melee_auto_crit=True,
    ),
    "restrained": ConditionDef(name="restrained", attacks_against_adv=True),
    "dodging": ConditionDef(
        name="dodging",
        attacks_against_dis=True,
        attacks_against_dis_label="Dodge",
    ),
    "reckless_attacking": ConditionDef(
        name="reckless_attacking",
        attacks_against_adv=True,
        attacks_against_adv_label="Reckless Attack",
    ),
    # Step 2+ stubs — stored on creatures but hooks not yet wired
    "grappled": ConditionDef(name="grappled"),
    "turned": ConditionDef(name="turned"),
    "stunned": ConditionDef(name="stunned"),
    "slowed": ConditionDef(name="slowed"),
    "charmed": ConditionDef(name="charmed"),
    "incapacitated": ConditionDef(name="incapacitated"),
    "unconscious": ConditionDef(name="unconscious"),
    "invisible": ConditionDef(name="invisible"),
}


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
    """Return advantage and disadvantage labels from conditions only."""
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
    for cond in target.conditions:
        defn = CONDITION_DEFS.get(cond)
        if defn is not None and defn.melee_auto_crit:
            return True
    return False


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
