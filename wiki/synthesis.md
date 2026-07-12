---
type: synthesis
title: Project synthesis
description: Cross-cutting current state (Jul 2026)
tags: [synthesis, status]
updated: 2026-07-12
sources: [todo.md, codebase]
---

# Project synthesis

Backlog source of truth: `raw/todo.md` → [[backlog/open-priorities]].

## Product scope

**Prototype:** full **D&D 5e 2024 combat** fidelity + usable local app (SQLite). Social/exploration out of scope. Documented streamlining exceptions OK.

**Post-prototype only:** Docker, PostgreSQL, background workers, deploy/CD — after local combat is complete.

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
| Spells (75) + zones + concentration | Broad; special/utility stubs remain (Magic Missile `auto_hit` done) |
| Conditions registry | Step 1–2 done; Slow cap + repeat saves open |
| Damage resist/immunity | All HP damage paths (`_deal_damage`, OA, bonus, weapons) — Phase 1.1 done; verify via **Damage Modifiers Lab** seed encounter |
| Monster `save_dc` actions | Seeded, not resolved — Phase 1.2 |
| Legendary / Pack Tactics / Rebuke | Seeded, non-mechanical — Phase 2–3 |

## Frontend

CRUD complete. CombatView replay rich. Gaps: run history UI unused API, shortbow `ranged` string bug, weapon labels weaker than spells — Phase 4.

## Roadmap north star (prototype)

1. Correctness → 2. Control → 3. Encounter identity → 4. Engine polish → **5. Full 2024 combat** → 6. Local UX → 7. Local quality  

**After prototype:** Docker / Postgres / workers / deploy.

## Related

- [[overview]]
- [[backlog/open-priorities]]
- [[concepts/system-architecture]]
