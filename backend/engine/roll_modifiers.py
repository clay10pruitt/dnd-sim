"""
Source-based advantage/disadvantage for attack rolls (2024 D&D exclusive cancellation).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Literal

from engine import conditions

if TYPE_CHECKING:
    from engine.combat import CreatureState
    from engine.dice import SeededRoller

RollMode = Literal["normal", "advantage", "disadvantage"]
ModifierKind = Literal["advantage", "disadvantage"]
ModifierScope = Literal["attack_roll", "attacks_against", "dex_save", "all_saves"]
ExpireWhen = Literal["turn_start", "turn_end", "on_first_attack", "manual"]


@dataclass
class RollModifierSource:
    id: str
    label: str
    kind: ModifierKind
    scope: ModifierScope
    attack_mode: str | None = None
    expires: ExpireWhen = "manual"


@dataclass
class RollResult:
    mode: RollMode
    syntax: str
    d20_rolls: list[int]
    roll_kept: int
    advantage_sources: list[str] = field(default_factory=list)
    disadvantage_sources: list[str] = field(default_factory=list)


def net_roll_mode(adv_count: int, dis_count: int) -> RollMode:
    if adv_count > 0 and dis_count > 0:
        return "normal"
    if adv_count > 0:
        return "advantage"
    if dis_count > 0:
        return "disadvantage"
    return "normal"


def add_roll_modifier(creature: CreatureState, source: RollModifierSource) -> None:
    creature.roll_modifiers = [
        s for s in creature.roll_modifiers if s.id != source.id
    ]
    creature.roll_modifiers.append(source)


def remove_roll_modifier(creature: CreatureState, source_id: str) -> None:
    creature.roll_modifiers = [s for s in creature.roll_modifiers if s.id != source_id]


def expire_roll_modifiers(creature: CreatureState, when: ExpireWhen) -> None:
    creature.roll_modifiers = [
        s for s in creature.roll_modifiers if s.expires != when
    ]


def _source_matches(s: RollModifierSource, scope: str, kind: str, attack_mode: str) -> bool:
    if s.scope != scope or s.kind != kind:
        return False
    if s.attack_mode is not None and s.attack_mode != attack_mode:
        return False
    return True


def _count_in_scope(
    sources: list[RollModifierSource],
    scope: str,
    kind: str,
    attack_mode: str,
) -> int:
    adv_n = sum(
        1 for s in sources
        if _source_matches(s, scope, "advantage", attack_mode)
    )
    dis_n = sum(
        1 for s in sources
        if _source_matches(s, scope, "disadvantage", attack_mode)
    )
    if adv_n > 0 and dis_n > 0:
        return 0
    return adv_n if kind == "advantage" else dis_n


def _effect_attack_roll_contributions(target: CreatureState) -> list[str]:
    """Spell effect labels that modify attacks against the target."""
    labels: list[str] = []
    for eff in target.active_effects:
        if eff.get("type") == "grant_advantage_attacks_against":
            labels.append(eff.get("label", "Marked"))
    return labels


def count_attack_roll_modifiers(
    attacker: CreatureState,
    target: CreatureState,
    attack_mode: str,
) -> tuple[int, int, list[str], list[str]]:
    """Return adv count, dis count, and human labels for logging."""
    stored_adv = (
        _count_in_scope(attacker.roll_modifiers, "attack_roll", "advantage", attack_mode)
        + _count_in_scope(target.roll_modifiers, "attacks_against", "advantage", attack_mode)
    )
    stored_dis = (
        _count_in_scope(attacker.roll_modifiers, "attack_roll", "disadvantage", attack_mode)
        + _count_in_scope(target.roll_modifiers, "attacks_against", "disadvantage", attack_mode)
    )

    cond_adv, cond_dis = conditions.attack_roll_contributions(attacker, target, attack_mode)
    effect_adv = _effect_attack_roll_contributions(target)
    cond_adv = cond_adv + effect_adv
    cond_adv_n = 1 if cond_adv else 0
    cond_dis_n = 1 if cond_dis else 0

    adv_labels = [
        s.label for s in attacker.roll_modifiers
        if _source_matches(s, "attack_roll", "advantage", attack_mode)
    ] + [
        s.label for s in target.roll_modifiers
        if _source_matches(s, "attacks_against", "advantage", attack_mode)
    ] + cond_adv

    dis_labels = [
        s.label for s in attacker.roll_modifiers
        if _source_matches(s, "attack_roll", "disadvantage", attack_mode)
    ] + [
        s.label for s in target.roll_modifiers
        if _source_matches(s, "attacks_against", "disadvantage", attack_mode)
    ] + cond_dis

    adv = stored_adv + cond_adv_n
    dis = stored_dis + cond_dis_n

    if adv > 0 and dis > 0:
        return 0, 0, [], []

    return adv, dis, adv_labels, dis_labels


def resolve_attack_roll(
    attacker: CreatureState,
    target: CreatureState,
    attack_mode: str,
    roller: SeededRoller,
) -> RollResult:
    adv_count, dis_count, adv_labels, dis_labels = count_attack_roll_modifiers(
        attacker, target, attack_mode,
    )
    mode = net_roll_mode(adv_count, dis_count)

    if mode == "advantage":
        d1, d2, kept = roller.roll_advantage()
        d20_rolls = [d1, d2]
        syntax = "2d20kh1"
    elif mode == "disadvantage":
        d1, d2, kept = roller.roll_disadvantage()
        d20_rolls = [d1, d2]
        syntax = "2d20kl1"
    else:
        kept = roller.roll(20)
        d20_rolls = [kept]
        syntax = "1d20"

    conditions.reveal_attacker_on_attack(attacker, mode)

    return RollResult(
        mode=mode,
        syntax=syntax,
        d20_rolls=d20_rolls,
        roll_kept=kept,
        advantage_sources=adv_labels if mode == "advantage" else [],
        disadvantage_sources=dis_labels if mode == "disadvantage" else [],
    )


def format_roll_note(result: RollResult) -> str:
    rolls_str = ", ".join(str(r) for r in result.d20_rolls)
    if result.mode == "advantage":
        return f"(advantage): {result.syntax} [{rolls_str}] → {result.roll_kept}"
    if result.mode == "disadvantage":
        return f"(disadvantage): {result.syntax} [{rolls_str}] → {result.roll_kept}"
    return f"{result.syntax} [{rolls_str}]"


def sync_condition_roll_modifiers(creature: CreatureState, condition: str, added: bool) -> None:
    """Keep roll_modifiers in sync when conditions are appended/removed.

    Attack-roll conditions are read from creature.conditions via engine.conditions;
    this hook remains for future non-attack-roll modifier sync.
    """
    _ = creature, condition, added


def add_reckless_attack_modifiers(creature: CreatureState) -> None:
    add_roll_modifier(creature, RollModifierSource(
        id="reckless_attack",
        label="Reckless Attack",
        kind="advantage",
        scope="attack_roll",
        expires="turn_start",
    ))
    if "reckless_attacking" not in creature.conditions:
        creature.conditions.append("reckless_attacking")
