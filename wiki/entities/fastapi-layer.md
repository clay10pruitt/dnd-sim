---
type: entity
title: FastAPI layer
description: HTTP routers and combat run endpoint
tags: [api, fastapi]
updated: 2026-07-08
sources: [main.py, api/]
---

# FastAPI layer

**Entry:** `backend/main.py` — CORS for `localhost:5173`, `create_all` on startup, `GET /api/health`.

## Routers

| File | Prefix | Endpoints | Engine |
|------|--------|-----------|--------|
| `api/creatures.py` | `/creatures` | PC/monster CRUD | — |
| `api/maps.py` | `/maps` | Map + objects + terrain CRUD | — |
| `api/encounters.py` | — | `/encounters`, `/runs`, `/encounters/{id}/runs` | **CombatRunner** |
| `api/spells.py` | `/spells` | Spell catalogue CRUD | — |

All use `DbDep = Depends(get_db)` from `database.py`.

## Combat run (`POST /api/runs`)

Body: `CombatRunCreate` — `encounter_id`, optional `seed`, `difficulty` (1–2).

1. Insert `CombatRun` (`status=pending`)
2. `CombatRunner(db, run).execute()` **synchronously**
3. On exception: rollback → HTTP 500
4. Return `CombatRunResponse` with ordered `events`

Same code path as `run_sim.py` CLI.

## Spell API guard

2024 PHB spells (`source="2024_PHB"`) are read-only for update/delete — tested in `test_spells_api.py`.

## Related

- [[concepts/data-model]]
- [[entities/combat-runner]]
- [[concepts/system-architecture]]
