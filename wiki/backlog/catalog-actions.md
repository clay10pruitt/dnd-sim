---
type: backlog
title: Catalog — PHB 2024 actions
description: Standard actions, movement, and combat action economy vs engine
tags: [backlog, rules-coverage, actions, phb2024]
updated: 2026-07-14
sources: [todo.md, engine/actions/]
---

# Catalog — PHB 2024 actions

PHB 2024 **Action** table plus engine-adjacent economy (Move, Grapple, Shove). Code map: [[entities/action-hierarchy]] · [[concepts/action-economy]].

**Status** is the implementation signal; **Feasibility** ranks difficulty — see [[rules-coverage]]. Implement only combat-applicable parts; bounded redesigns beat forever-`Impossible`.

## PHB 2024 — Action table

| Name | Status | Needs | Feasibility | Notes |
|------|--------|-------|-------------|-------|
| Attack | Done | — | — | `AttackAction`; Extra Attack; Grapple/Shove via unarmed options below |
| Magic | Partial | `cap.magic_items` | Moderate | `CastSpellAction`, `UseFeatureAction`; magic-item activation mostly Missing (Phase 5.12) |
| Dash | Done | — | — | `DashAction`; Cunning Action / Step of the Wind BA variants |
| Disengage | Done | — | — | `DisengageAction`; BA via Cunning Action, Nimble Escape |
| Dodge | Done | — | — | `DodgeAction`; dodging condition |
| Help | Missing | `cap.combat_actions` | Easy | Aid ally attack or ability check; administer first aid (Stabilize adjacency) |
| Hide | Done | — | — | `HideAction`; Stealth vs passive; Hidden condition |
| Influence | OOS | — | Impossible | Social attitude change — prototype is combat-only; combat urge ≈ Command spell |
| Ready | OOS | — | — | Deferred; held-action triggers rare in AI sim — not prototype scope |
| Search | Partial | `cap.combat_actions` | Easy | `SearchAction` today: WIS(Perception) vs Hidden only — expand to Insight/Medicine/Survival per PHB |
| Study | Missing | `cap.combat_actions` | Moderate | INT skill checks; feeds `cap.dynamic_hostility` disguise recognition (5.8); dismiss bounded illusions; Keen Mind recall |
| Utilize | Missing | `cap.combat_actions` | Easy | Second object interact in combat; richer map interactables when editor ships (Phase 6) |

## Movement & unarmed (not separate Action rows in PHB table)

| Name | Status | Needs | Feasibility | Notes |
|------|--------|-------|-------------|-------|
| Move | Done | — | — | `MoveAction`; OAs; zone enter |
| Grapple | Done | — | — | `GrappleAction`; ATH contest; applies Grappled |
| Shove | Done | — | — | `ShoveAction`; prone or 5 ft push |
| Escape | Missing | `cap.combat_actions` | Easy | Break Grappled via action — grapple apply exists; explicit Escape contest not wired |

## Class / monster actions (not PHB Action table)

| Name | Status | Needs | Feasibility | Notes |
|------|--------|-------|-------------|-------|
| Reckless Attack | Done | — | — | `RecklessAttackAction` (Barbarian) |
| Monster save action | Done | `cap.monster_save_actions` | — | `MonsterSaveAction` |
| Use feature | Partial | `cap.subclass_kits` | Moderate | `UseFeatureAction` + registry; many kits Missing |
| Opportunity attack | Done | — | — | Reaction; Disengage blocks |
| Cast spell (BA) | Partial | — | Easy | `CastSpellAction(is_bonus_action=True)`; Healing Word etc. |

## Blocked by this catalog

- [[catalog-features-feats]] — Skilled, Skill Expert, Keen Mind, Observant (Search/Study skill hooks)
- [[catalog-spells]] — Disguise Self, Phantasmal Force (Study to reveal/dismiss)
- [[engine-capabilities]] — `cap.dynamic_hostility` (Study reveals disguise)

## Roadmap

- **todo 4.7** ([#133](https://github.com/clay10pruitt/dnd-sim/issues/133)) — PHB 2024 action parity → `cap.combat_actions` (Study, Utilize, Help; expand Search)

## Related

- [[rules-coverage]]
- [[concepts/action-economy]]
- [[entities/action-hierarchy]]
