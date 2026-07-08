# Raw source manifest

Immutable sources for the [[../wiki/index|LLM Wiki]]. Agents **read** these files; they are never modified by ingest. Canonical copies live at the paths below.

| Source | Path | Role |
|--------|------|------|
| Project backlog | [`todo.md`](todo.md) → `../todo.md` | Prioritized open work, spell/action state, exclusions |
| Agent architecture rule | [`dnd-sim.mdc`](dnd-sim.mdc) → `../.cursor/rules/dnd-sim.mdc` | Stack, key paths, combat model, dev workflow |
| README | [`README.md`](README.md) → `../README.md` | Quick start, features, configuration |

## Code sources (read on demand)

These are not copied into `raw/`; cite `file:line` when wiki pages claim implementation details.

| Area | Path |
|------|------|
| Combat loop | `backend/engine/combat.py` |
| Actions | `backend/engine/actions/` |
| AI | `backend/engine/ai/` |
| Conditions | `backend/engine/conditions.py` |
| Spells / targeting | `backend/engine/spell_targeting.py` |
| Combat UI | `frontend/src/components/CombatView/` |
| Seed data | `backend/seed.py` |
| Headless CLI | `backend/run_sim.py` |

When `todo.md` or `dnd-sim.mdc` changes at the repo root, re-ingest from `raw/` symlinks — do not edit symlinks.
