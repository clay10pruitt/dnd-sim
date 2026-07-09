# Raw source manifest

Immutable sources for the [[../wiki/index|LLM Wiki]]. Agents **read** these files; they are never modified by ingest. Canonical copies live at the paths below.

| Source | Path | Role |
|--------|------|------|
| Project backlog | [`todo.md`](todo.md) → `../todo.md` | Prioritized open work, spell/action state, exclusions |
| Agent architecture rule | [`dnd-sim.mdc`](dnd-sim.mdc) → `../.cursor/rules/dnd-sim.mdc` | Stack, key paths, combat model, dev workflow |
| README | [`README.md`](README.md) → `../README.md` | Quick start, features, configuration |

## Code sources (read on demand)

These are not copied into `raw/`; cite `file:line` when wiki pages claim implementation details. Deep compiles live under `wiki/concepts/` and `wiki/entities/`.

| Area | Path | Wiki page |
|------|------|-----------|
| API layer | `backend/main.py`, `backend/api/` | [[entities/fastapi-layer]] |
| Data model | `backend/models/`, `backend/schemas/` | [[concepts/data-model]] |
| Combat loop | `backend/engine/combat.py` | [[entities/combat-runner]] |
| Event contract | `backend/engine/events.py` | [[concepts/event-schema]] |
| Actions | `backend/engine/actions/` | [[entities/action-hierarchy]] |
| AI | `backend/engine/ai/` | [[concepts/ai-and-targeting]] |
| Features | `backend/engine/features/` | [[entities/features-registry]] |
| Conditions | `backend/engine/conditions.py` | [[entities/conditions-registry]] |
| Spells / targeting | `backend/engine/spell_targeting.py` | [[entities/spell-targeting]] |
| Grid | `backend/engine/grid.py` | [[entities/grid-map]] |
| Seed | `backend/seed.py` | [[entities/seed-data]] |
| Frontend | `frontend/src/` | [[concepts/frontend-architecture]] |
| Replay | `frontend/src/components/CombatView/replayState.ts` | [[concepts/combat-replay-pipeline]] |
| Tests | `backend/tests/`, `frontend/**/*.test.ts` | [[concepts/testing]] |

When `todo.md` or `dnd-sim.mdc` changes at the repo root, re-ingest from `raw/` symlinks — do not edit symlinks.
