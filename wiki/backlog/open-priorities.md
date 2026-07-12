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

**Full rules inventory:** [[rules-coverage]] (hub) — open only when doing Phase 5 / catalogue work, plus **one** domain catalog.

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
5. **Full 2024 combat** — engine capabilities then content (see below)  
6. **Local UX** — shortbow, labels, run history, placement, map editor, BA feedback  
7. **Local quality** — integration tests, TestClient, coverage, README (no Docker)

### Phase 5 (systems spine)

See `todo.md` Phase 5 and [[engine-capabilities]]. Order: special effects → conditions → traits → monster actions/reactions → legendary/lair → reaction spells → economy transformers → summons/transforms → weapon mastery → styles/feats → subclass kits → magic items → catalog seeding (**5.13**).

Coverage bar: capability matrix `Done`/`Exception`; every PHB class seeded; no silent spell stubs; MM pattern exemplars; representative DMG items.

## Post-prototype

Docker · PostgreSQL · Alembic baseline · background queue · deploy/CD

## Next PR

**Phase 1.2** — monster save actions (`save_dc` / `save_ability`) + AI selection.

**Partial on 1.3:** Magic Missile (`auto_hit`) done; other high-frequency stubs remain.

**Done:** Phase **5.0** rules-coverage catalogs landed (tracking only).

## Related

- [[rules-coverage]]
- [[sources/todo-summary]]
- [[synthesis]]
- [[concepts/seed-test-encounters]]
