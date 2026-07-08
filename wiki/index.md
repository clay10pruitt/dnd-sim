# Wiki index

Catalog of compiled project knowledge. Read this first before drilling into pages.

**Pattern:** [LLM Wiki](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f) · **Schema:** [[SCHEMA]] · **Log:** [[log]]

## Entry points

| Page | Summary |
|------|---------|
| [[overview]] | What the app is, stack, how combat runs |
| [[synthesis]] | Current-state snapshot across subsystems |
| [[backlog/open-priorities]] | Open work compiled from `todo.md` |

## Concepts

| Page | Summary |
|------|---------|
| [[concepts/combat-model]] | Batch sim, events, rounds, placement IDs |
| [[concepts/spell-system]] | 75 spells, AoE, zones, concentration, gaps |
| [[concepts/action-economy]] | Actions, bonus actions, reactions, class features |
| [[concepts/ai-and-targeting]] | Simple vs Tactical AI, threat, planner |
| [[concepts/frontend-replay]] | Scrubber, animations, HP replay, zones |
| [[concepts/dev-workflow]] | Venv, seed, uvicorn, CI, branching |

## Entities

| Page | Summary |
|------|---------|
| [[entities/combat-runner]] | `CombatRunner.execute()` and combat loop |
| [[entities/action-hierarchy]] | `backend/engine/actions/` package |
| [[entities/conditions-registry]] | `conditions.py` step 1–2 behavior |
| [[entities/spell-targeting]] | Templates, LOS, persistent zones |

## Sources (ingested raw)

| Page | Raw source | Summary |
|------|------------|---------|
| [[sources/todo-summary]] | `raw/todo.md` | Backlog structure and priority sections |
| — | `raw/dnd-sim.mdc` | Summarized in [[overview]] + concepts (no duplicate page) |
| — | `raw/README.md` | Summarized in [[overview]] |

## Raw manifest

See `raw/MANIFEST.md` for immutable source list and on-demand code paths.
