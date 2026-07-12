---
type: backlog
title: Open priorities
description: Prototype = full combat locally; infra after
tags: [backlog, priorities]
updated: 2026-07-12
sources: [todo.md]
---

# Open priorities

**Source of truth:** `raw/todo.md`. Work **top to bottom**.

## Staging

| Stage | Focus |
|-------|--------|
| **Prototype** | Full **5e 2024 combat** + usable local UX (SQLite). Phases 1–7. |
| **Post-prototype** | Docker, Postgres, workers, deploy — **only after** local combat is complete. |

## Prototype phases

1. **Correctness** — resist/vuln all paths; monster saves; spell stubs; stored debuffs  
2. **Control** — repeat saves; Slow; conditions; Rebuke; Dominate  
3. **Encounter identity** — Pack Tactics/flank; Redirect; Pact Axe; legendary; Magic Resistance; weapon range  
4. **Engine polish** — event logging; remaining stubs; pathfinding; stalemates; Bardic Inspiration; AI trade-offs  
5. **Full 2024 combat** — reaction spells, smites/Haste/summons, Metamagic, styles, feats, legendary/AI  
6. **Local UX** — shortbow, labels, run history, placement, map editor, BA feedback  
7. **Local quality** — integration tests, TestClient, coverage, README (no Docker)

## Post-prototype

Docker · PostgreSQL · Alembic baseline · background queue · deploy/CD

## Next PR

**Phase 1.2** — monster save actions (`save_dc` / `save_ability`) + AI selection.

**Partial on 1.3:** Magic Missile (`auto_hit`) done; other high-frequency stubs remain.

## Related

- [[sources/todo-summary]]
- [[synthesis]]
- [[concepts/seed-test-encounters]]
