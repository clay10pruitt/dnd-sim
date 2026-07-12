---
type: source
title: todo.md summary
description: Structure of the ordered product roadmap
tags: [source, backlog, todo]
updated: 2026-07-11
sources: [todo.md]
---

# Source: todo.md

**Raw path:** `raw/todo.md` → `../todo.md`

## Role

Single source of truth for **what to build next**. Rewritten Jul 2026 from a sprawling P0–P7 / spell-tables document into an ordered six-phase roadmap.

## Structure

| Section | Contents |
|---------|----------|
| Product goal | One-paragraph north star |
| Already solid | Do-not-re-litigate inventory |
| Phase 1–6 | Ordered work with exit criteria |
| Out of scope | Explicit non-goals |
| Suggested next PR | Phase 1.1 pointer |
| Completed | Pointer only — no archive dump |

## How agents should use it

1. Read Phase headers top-down; pick the first unchecked item you can finish.
2. For *how* the system works, use `wiki/` — not `todo.md`.
3. When closing items, check boxes in `todo.md` and refresh [[backlog/open-priorities]].

## Wiki compile

- Open work → [[backlog/open-priorities]]
- Cross-cutting status → [[synthesis]]
- Spell/action depth → [[concepts/spell-system]], [[concepts/action-economy]]

## Ingest trigger

Re-ingest when phases are reordered, items checked, or exit criteria change.

## Related

- [[SCHEMA#Ingest]]
- `.cursor/rules/dnd-sim.mdc`
