---
type: concept
title: Action economy
description: Standard actions, bonus actions, reactions, class features
tags: [actions, combat, 5e]
updated: 2026-07-14
sources: [todo.md]
---

# Action economy

Engine: `_execute_turn` dispatches `list[Action]` from AI — see [[entities/action-hierarchy]]. AI class features: `backend/engine/ai/class_features.py`.

Roadmap for missing styles/feats/masteries/metamagic: `todo.md` Phase **5.9–5.11** · catalogs [[backlog/catalog-features-feats]] · [[backlog/catalog-classes]] · capabilities [[backlog/engine-capabilities]].

## Standard actions — inventory

Full PHB 2024 table: [[backlog/catalog-actions]]. Summary of what ships today:

Attack (Extra Attack), Cast spell / Magic features, Move, Dash, Disengage, Dodge, Grapple, Shove, Hide, Search (Perception vs Hidden only), Use feature, Skip.

**Open (Phase 4.7 / `cap.combat_actions`):** Study, Utilize, Help; expand Search skill coverage. Ready is OOS (deferred).

## Bonus actions — implemented

TWF off-hand, Cunning Action (Rogue), Nimble Escape (Goblin), Martial Arts (Monk), BA spells (Healing Word), Second Wind, Lay on Hands, Monk ki, Hunter's Mark.

## Resource-pool features — implemented (Jun 2026)

Second Wind, Action Surge, Indomitable, Rage, Bardic Inspiration, Lay on Hands, Sacred Weapon, Hunter's Mark, Monk ki suite, Stroke of Luck, Innate Sorcery, Magical Cunning. Scaling: `backend/engine/features/`.

**AI:** `feature_to_action()` + `suggest_class_features()` — Simple uses ASAP; Tactical uses gates (Action Surge after first Extra Attack batch; rogue Hide before Sneak Attack setup).

**Not implemented yet (Phase 5):** Metamagic, Mystic Arcanum, Wild Shape, Weapon Mastery, general Fighting Styles, combat feats — tracked in catalogs (not “out of scope”).

## Reactions — implemented

Opportunity attack, Shield, Uncanny Dodge, Deflect Attack. `reaction_used` resets at turn start.

**Open:** Counterspell, Hellish Rebuke, monster reactions, Fire Shield, Protection fighting style — Phase 5.6 / 5.10 (`cap.reaction_spells`, `cap.fighting_styles`).

## Passives / on-attack

Extra Attack, Sneak Attack, Divine Smite, Reckless Attack, TWF fighting style hook, Unarmored Defense, Evasion (rogue), Channel Divinity (Turn Undead, Preserve Life).

## Related

- [[concepts/combat-model]]
- [[entities/conditions-registry]] — Grapple, prone, etc.
- [[concepts/spell-system]] — cast spell action
- [[backlog/rules-coverage]]
