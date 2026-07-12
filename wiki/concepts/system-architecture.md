---
type: concept
title: System architecture
description: Full-stack layout, data flow, and design invariants
tags: [architecture, stack, overview]
updated: 2026-07-08
sources: [README.md, dnd-sim.mdc, codebase]
---

# System architecture

## Stack

| Layer | Technology | Path |
|-------|------------|------|
| API | FastAPI | `backend/main.py` |
| ORM | SQLAlchemy 2.0 | `backend/models/`, `backend/database.py` |
| DB | SQLite (prototype) | `backend/dnd_sim.db` via `backend/config.py` |
| Combat engine | Python batch sim | `backend/engine/` |
| UI | React 19 + Vite + Tailwind 4 | `frontend/src/` |
| Server cache | TanStack React Query | pages + CombatView |

## End-to-end data flow

```mermaid
flowchart LR
  subgraph GUI["Browser"]
    Pages[Creatures / Maps / Encounters]
    CV[CombatView replay]
  end
  subgraph API["FastAPI /api"]
    CRUD[creatures maps encounters spells]
    Runs[POST /runs]
  end
  subgraph Engine["Combat engine"]
    CR[CombatRunner.execute]
    EV[CombatEvent log]
  end
  DB[(SQLite)]

  Pages --> CRUD --> DB
  Pages --> Runs --> CR
  CR --> EV --> DB
  Runs --> CV
  EV --> CV
```

1. **Authoring:** CRUD persists creatures, maps, encounters (placements reference creature templates).
2. **Run:** `POST /api/runs` creates `CombatRun`, **synchronously** runs `CombatRunner.execute()`, returns full `events[]`.
3. **Replay:** Frontend never steps the engine — it folds `run.events` + `initial_state` by round/turn.

## Core invariants (do not break)

| Invariant | Detail |
|-----------|--------|
| Placement ID | `CombatEvent.actor_id` and `CreatureState.id` = `EncounterCreature.id`, **not** `Creature.id` |
| Batch sim | No server-side per-turn API; entire fight in one `execute()` |
| Seeded RNG | `SeededRoller(run.seed)` — all combat randomness |
| Speed units | `CreatureState.speed = raw.speed // 5` (cells, 5 ft each) |
| Event channels | State mutations use `subject_*` / `actor_*` in `details` — see [[concepts/event-schema]] |
| Difficulty | `1` → SimpleAI, `2` → TacticalAI (no `ai_mode` column) |
| Rounds | `0` init, `1..N` combat, `-1` end |

## Backend package map

```
backend/
├── main.py              # FastAPI app, create_all on startup
├── api/                 # HTTP routers → ORM → optional CombatRunner
├── models/              # SQLAlchemy tables
├── schemas/             # Pydantic request/response (API only)
├── engine/
│   ├── combat.py        # CombatRunner, CreatureState, spell/zone/reaction services
│   ├── combat_damage.py # HP, death saves
│   ├── combat_helpers.py
│   ├── events.py        # Event details builders
│   ├── actions/         # Action.execute() hierarchy
│   ├── ai/              # SimpleAI, TacticalAI, planner, threat, class_features
│   ├── features/        # Registry, scaling, passives
│   ├── conditions.py
│   ├── roll_modifiers.py
│   ├── spell_targeting.py
│   ├── grid.py
│   ├── dice.py
│   └── transformations.py
├── seed.py              # Demo content (~75 spells, 4 tiers)
└── run_sim.py           # Headless CLI (same engine path as API)
```

## Frontend package map

```
frontend/src/
├── App.tsx              # Router: /creatures, /maps, /encounters
├── api/client.ts        # Axios → /api
├── api/types.ts         # Mirrors backend shapes + event details
├── pages/               # List ↔ editor ↔ (combat) pattern
└── components/
    ├── CreatureSheet/   # PC + monster forms
    ├── MapEditor/       # Canvas grid editor
    ├── EncounterSetup/  # Placement canvas
    └── CombatView/      # Replay UI + pure replay modules
```

## Prototype vs production DB

- **Today:** `main.py` calls `Base.metadata.create_all()`; `seed.py --reset` drops/recreates + seeds.
- **Alembic:** Three migrations (drop ai_mode, spells table, encounter description). CI smoke uses `alembic stamp head` after reset, not `upgrade head` alone.
- **Post-prototype:** Docker + PostgreSQL, baseline migration, background worker for long runs — see [[backlog/open-priorities#P7]].

## Coupling hotspots

| From | To | Risk |
|------|-----|------|
| `api/encounters.py` | `CombatRunner` | Sync in request thread — long fights block HTTP |
| `actions/*` | `CombatRunner` private methods | Spell logic still largely on runner |
| `CombatView` | `events.py` key conventions | Schema drift breaks replay |
| `seed.py` | Spell IDs in `creature.spell_list` | Reseed required after catalogue changes |
| `features.registry` | `actions.feature` | Lazy imports to avoid cycles |

## Related

- [[concepts/data-model]]
- [[concepts/combat-model]]
- [[concepts/event-schema]]
- [[concepts/frontend-architecture]]
- [[concepts/coupling-and-invariants]]
