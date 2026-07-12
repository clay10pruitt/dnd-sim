---
type: concept
title: Action economy
description: Standard actions, bonus actions, reactions, class features
tags: [actions, combat, 5e]
updated: 2026-07-08
sources: [todo.md]
---

# Action economy

Engine: `_execute_turn` dispatches `list[Action]` from AI — see [[entities/action-hierarchy]]. AI class features: `backend/engine/ai/class_features.py`.

## Standard actions — implemented

Attack (Extra Attack), Cast spell, Move, Dash, Disengage, Dodge, Grapple, Shove, Hide, Search, Use feature, Skip.

## Bonus actions — implemented

TWF off-hand, Cunning Action (Rogue), Nimble Escape (Goblin), Martial Arts (Monk), BA spells (Healing Word), Second Wind, Lay on Hands, Monk ki, Hunter's Mark.

## Resource-pool features — implemented (Jun 2026)

Second Wind, Action Surge, Indomitable, Rage, Bardic Inspiration, Lay on Hands, Sacred Weapon, Hunter's Mark, Monk ki suite, Stroke of Luck, Innate Sorcery, Magical Cunning. Scaling: `backend/engine/features/`.

**AI:** `feature_to_action()` + `suggest_class_features()` — Simple uses ASAP; Tactical uses gates (Action Surge after first Extra Attack batch; rogue Hide before Sneak Attack setup).

**Not implemented:** Metamagic, Mystic Arcanum, Wild Shape — see [[backlog/open-priorities#Excluded class features]].

## Reactions — implemented

Opportunity attack, Shield, Uncanny Dodge, Deflect Attack. `reaction_used` resets at turn start.

**Open:** Counterspell, Hellish Rebuke, monster reactions, Fire Shield, Protection (feat — out of scope).

## Passives / on-attack

Extra Attack, Sneak Attack, Divine Smite, Reckless Attack, TWF fighting style hook, Unarmored Defense, Evasion (rogue), Channel Divinity (Turn Undead, Preserve Life).

## Out of scope

**Feats and Fighting Styles** are not on the roadmap (seed may list descriptively). TWF modifier is incidental, not a general feat system.

## Related

- [[concepts/combat-model]]
- [[entities/conditions-registry]] — Grapple, prone, etc.
- [[concepts/spell-system]] — cast spell action
