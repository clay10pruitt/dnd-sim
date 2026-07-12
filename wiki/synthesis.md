---
type: synthesis
title: Project synthesis
description: Cross-cutting current state (Jul 2026)
tags: [synthesis, status]
updated: 2026-07-11
sources: [todo.md, codebase]
---

# Project synthesis

Backlog source of truth: `raw/todo.md` → [[backlog/open-priorities]] (ordered Phase 1–6 roadmap, rewritten Jul 2026).

## Architecture summary

**Batch combat simulator** with SQLite catalogue and React replay client.

```
CRUD (FastAPI) → SQLite
POST /runs → CombatRunner.execute() → CombatEvent[]
CombatView → replayState fold → canvas + log
```

Key invariant: **placement IDs** everywhere in combat (`EncounterCreature.id`). See [[concepts/system-architecture]] and [[concepts/coupling-and-invariants]].

## Backend (engine)

| Subsystem | Maturity |
|-----------|----------|
| Turn loop / actions / AI | Solid |
| Spells (75) + zones + concentration | Broad; ~12 xfail special/utility stubs |
| Conditions registry | Step 1–2 done; Slow cap + repeat saves open |
| Damage resist/immunity | **Weapon attacks only** — Phase 1.1 |
| Monster `save_dc` actions | Seeded, not resolved — Phase 1.2 |
| Legendary / Pack Tactics / Rebuke | Seeded, non-mechanical — Phase 2–3 |

## Frontend

CRUD complete. CombatView replay rich. Gaps: run history UI unused API, shortbow `ranged` string bug, weapon labels weaker than spells — Phase 4.

## Roadmap north star

1. **Correctness** — seeded sheets match engine (damage types, saves, common spell stubs)
2. **Control depth** — control lasts and reactions fire
3. **Encounter identity** — tier signatures matter
4. **UX trust** — resume runs, clear labels, safe placement
5. **Polish** — logging, pathfinding, stalemates, AI trade-offs
6. **Hardening** — tests, Docker, coverage

## Related

- [[overview]]
- [[backlog/open-priorities]]
- [[concepts/system-architecture]]
