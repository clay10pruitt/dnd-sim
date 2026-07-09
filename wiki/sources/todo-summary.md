---
type: source
title: todo.md summary
description: Structure and role of the project backlog source
tags:
  - source
  - backlog
  - todo
updated: 2026-07-08
sources:
  - todo.md
---

# Source: todo.md

**Raw path:** `raw/todo.md` → `../todo.md`

## Role

Single source of truth for prioritized backlog, subsystem state tables, and agent handoff context. Agents should read this (or [[backlog/open-priorities]]) before picking combat work.

## Major sections

| Section | Contents |
|---------|----------|
| Vision | Initial prompt goals vs status |
| Spell system — current state | Implemented / partial / stub / not seeded |
| Action economy — current state | Actions, BA, reactions, resource pools, frontend replay checklist |
| P0 | Correctness fixes (all done) |
| P1 | Repo hygiene (done) |
| P2–P7 | Open prioritized work |
| Spell backlog — 2024 PHB exclusions | Reaction spells, smites, summons, complex spells |
| Tiered encounters | Per-encounter ability gaps |
| Excluded class features | Out-of-scope resource features |
| AI — deferred | Tactical trade-offs, Creature Strategies |
| Completed | Reference archive |

## Wiki compile

- Open items → [[backlog/open-priorities]]
- Spell state → [[concepts/spell-system]]
- Action state → [[concepts/action-economy]]
- Cross-cutting → [[synthesis]]

## Ingest trigger

Re-ingest when:

- Checkboxes or priority sections change
- New "current state" snapshots added
- Test counts or branch names updated in headers

## Related

- [[SCHEMA#Ingest]]
- `.cursor/rules/dnd-sim.mdc` points here for known bugs
