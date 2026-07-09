---
type: synthesis
title: Project synthesis
description: Cross-cutting current state (Jul 2026)
tags: [synthesis, status]
updated: 2026-07-08
sources: [todo.md, codebase]
---

# Project synthesis

Compiled snapshot after deep architecture review. Backlog source of truth: `raw/todo.md` → [[backlog/open-priorities]].

## Architecture summary

**Batch combat simulator** with SQLite catalogue and React replay client.

```
CRUD (FastAPI) → SQLite
POST /runs → CombatRunner.execute() → CombatEvent[]
CombatView → replayState fold → canvas + log
```

Key invariant: **placement IDs** everywhere in combat (`EncounterCreature.id`). See [[concepts/system-architecture]] and [[concepts/coupling-and-invariants]].

## Backend (engine)

| Subsystem | Location | Maturity |
|-----------|----------|----------|
| Turn loop | `combat.py` CombatRunner | Solid; 100-round cap |
| Actions | `engine/actions/` | Clean dispatch; spells still on runner |
| AI | Simple + Tactical + planner + threat | Good; suboptimal trade-offs deferred |
| Spells | 75 seeded; `_apply_spell` + targeting | Broad; 12 xfail special effects |
| Conditions | `conditions.py` registry step 1–2 | Partial Slow cap |
| Features | `features/registry` + class_features AI | Many pools implemented |
| Grid | `grid.py` A*/Dijkstra/LOS | P4 hallway issues remain |
| Events | `events.py` two-channel schema | Contract with frontend replay |

## Frontend

| Area | Maturity |
|------|----------|
| CRUD pages | Complete |
| CombatView replay | Rich animations; bonus/features mostly log-only |
| Replay modules | Well-tested pure functions |
| Component tests | None |
| Run history UI | API exists, UI missing |

## Data

- Single SQLite file; `create_all` + `seed.py --reset` prototype workflow
- 4 tiered encounters + Class Roster Test; many monster abilities descriptive only
- Spell catalogue locked for PHB rows in API

## Test posture

~1229+ backend tests, 12 xfail spell stubs; 3 frontend Vitest files on replay helpers. No E2E. CI 4 jobs.

## Top open themes

1. **Engine depth** — resist/immunity, monster saves, legendary actions, full reaction catalog
2. **Spells** — special effects, multi_ray, Wall of Ice barrier, dominate puppet polish
3. **Pathfinding** — multi-round hallway routing, ally squeeze
4. **UX** — run history, encounter validation, weapon label polish
5. **Infra** — Docker/PostgreSQL, coverage threshold, background runs

## Wiki depth (this ingest)

Added architecture concepts (system, data model, event schema, frontend, replay pipeline, coupling, testing) and entities (FastAPI, grid, features registry, seed data). Expanded combat-runner and action-hierarchy.

## Related

- [[overview]]
- [[backlog/open-priorities]]
- [[concepts/system-architecture]]
