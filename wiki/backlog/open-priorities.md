---
type: backlog
title: Open priorities
description: Ordered roadmap compiled from todo.md (Jul 2026 rewrite)
tags: [backlog, priorities]
updated: 2026-07-11
sources: [todo.md]
---

# Open priorities

**Source of truth:** `raw/todo.md`. Work **top to bottom**. This page is a short compile — details and exit criteria live in `todo.md`.

## Phase 1 — Correctness

Seeded fights lie without these.

1. Damage resist/immunity/vulnerability on **all** damage paths (not just weapons)
2. Monster `save_dc` actions (Panache, Dreadful Glare) + AI selection
3. Spell stubs: Magic Missile, multi_ray, Thunderwave push, Misty Step, Sleep/Fog Cloud
4. Wire stored debuffs (`speed_reduction_ft`, `prevent_healing`, penalty dice, …)

## Phase 2 — Control depth

1. End-of-turn repeat saves for concentration control
2. Slow 1-action cap
3. Registry for banished / confused / cursed / heavily_obscured
4. Hellish Rebuke reaction
5. Dominate Person full duration puppet

## Phase 3 — Encounter identity

Pack Tactics + flanking advantage · Goblin Boss Redirect · Pact Axe fire rider · Mummy legendary loop · Magic Resistance · weapon max range

## Phase 4 — Trustworthy UX

Shortbow `ranged: true` · weapon floating labels · run history (`getRunsForEncounter`) · placement validation · map editor basics · BA/feature feedback

## Phase 5 — Engine polish

Event logging review · remaining special-effect stubs · pathfinding · stalemate handling · Bardic Inspiration spend · AI self-harm trade-offs

## Phase 6 — Hardening / post-prototype

Integration tests · TestClient · coverage gate · README · Docker/Postgres · optional E2E

## Out of scope

Feats, full PHB catalogue, Haste/Polymorph/Wild Shape/Metamagic, Manual AI, Counterspell catalogue (until Rebuke), Creature Strategies UI.

## Next PR

**Phase 1.1** — `apply_damage_modifiers` on spell/zone/OA paths.

## Related

- [[sources/todo-summary]]
- [[synthesis]]
- [[concepts/spell-system]]
- [[concepts/coupling-and-invariants]]
