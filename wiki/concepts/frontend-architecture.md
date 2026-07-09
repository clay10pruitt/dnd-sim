---
type: concept
title: Frontend architecture
description: React app structure, routing, state, API integration
tags: [frontend, react, api]
updated: 2026-07-08
sources: [codebase]
---

# Frontend architecture

## Bootstrap

- `frontend/index.html` → `src/main.tsx` → `App.tsx`
- Vite dev server proxies `/api` → `localhost:8000` (`vite.config.ts`)
- Stack: React 19, TypeScript, Tailwind 4, React Router 7, TanStack Query 5, Axios

## Routing (`App.tsx`)

| Route | Page | Pattern |
|-------|------|---------|
| `/`, `/encounters` | EncountersPage | list → create/edit → **run** (CombatView) |
| `/creatures` | CreaturesPage | list → create/edit PC or monster |
| `/maps` | MapsPage | list → create/edit map |

Fixed sidebar nav. **No nested routes** — each page uses local `view` state enum.

## API layer

`src/api/client.ts` — Axios `baseURL: '/api'`, thin wrappers (no auth/interceptors).

`src/api/types.ts` — TypeScript mirrors of backend models; documents `subject_*` / `actor_*` convention on `CombatEventDetails`.

### React Query keys

```
['creatures']  ['maps']  ['encounters']
['map', mapId]  ['spells']  ['run', runId]
```

Delete mutations use optimistic cache update + rollback on all list pages.

## Component map

| Component | Path | Role |
|-----------|------|------|
| PCSheet / MonsterSheet | `CreatureSheet/` | Full stat-block forms; `ListEditor` for JSON arrays |
| MapEditor | `MapEditor/` | Canvas grid: objects, terrain, erase |
| EncounterSetup | `EncounterSetup/` | Place creatures on map with team |
| CombatView | `CombatView/CombatView.tsx` | Run config, scrubber, canvas, log, initiative (~2600 lines) |
| CreatureCard | `CombatView/CreatureCard.tsx` | Hover detail: resources, spells, conditions |
| InitiativeEntry | `CombatView/InitiativeEntry.tsx` | Sidebar row + HP bar + death saves |

## State management

- **No Redux/Zustand** — React Query for server state, `useState` for UI
- **CombatView** splits:
  - React: queries, `viewRound`/`viewTurn`, derived `useMemo` replay
  - Canvas: `useEffect` + `requestAnimationFrame`, refs (`phaseRef`, `replayControllerRef`) to avoid stale closures during animation

## Combat run flow

```
EncountersPage → CombatView(encounter)
  → configure seed + difficulty
  → POST /api/runs → setRunId
  → useQuery(['run', runId])
  → parallel: map, creatures, spells
  → replay pipeline (see [[concepts/combat-replay-pipeline]])
```

`getRunsForEncounter` exists in client but **unused** — no run history UI yet.

## Vitest coverage

Config: `vitest.config.ts` (`environment: 'node'`). Tests colocated in `CombatView/*.test.ts` — replay pure functions only. **No component tests.**

See [[concepts/testing#Frontend]].

## Related

- [[concepts/combat-replay-pipeline]]
- [[concepts/event-schema]]
- [[concepts/frontend-replay]] — UX feature checklist
- [[entities/fastapi-layer]]
