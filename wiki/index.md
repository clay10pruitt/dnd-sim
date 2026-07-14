# Wiki index

Catalog of compiled project knowledge. **Read this first**, then open only relevant pages.

**Pattern:** [LLM Wiki](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f) · **Schema:** [[SCHEMA]] · **Log:** [[log]]

## Entry points

| Page | Summary |
|------|---------|
| [[overview]] | What the app is; where to start |
| [[synthesis]] | Current-state snapshot across subsystems |
| [[backlog/open-priorities]] | Open work compiled from `todo.md` |
| [[backlog/rules-coverage]] | PHB/DMG/MM combat inventory hub (Phase 5) |
| [[concepts/coupling-and-invariants]] | Rules agents must not break |

## Rules coverage (Phase 5 catalogs)

Open **hub + one catalog** when doing catalogue work — not all at once.

| Page | Summary |
|------|---------|
| [[backlog/rules-coverage]] | Hub, status vocab, coverage bar |
| [[backlog/engine-capabilities]] | Systems matrix + feasibility |
| [[backlog/catalog-classes]] | 12 classes × 48 subclasses |
| [[backlog/catalog-spells]] | Combat spells vs seed/stubs |
| [[backlog/catalog-features-feats]] | Masteries, styles, combat feats |
| [[backlog/catalog-actions]] | PHB 2024 standard actions vs engine |
| [[backlog/catalog-conditions]] | Conditions + exhaustion |
| [[backlog/catalog-monsters]] | MM 2025 patterns + checklists |
| [[backlog/catalog-items]] | DMG combat magic items |

## Architecture

| Page | Summary |
|------|---------|
| [[concepts/system-architecture]] | Full-stack flow, package map, invariants |
| [[concepts/data-model]] | ORM tables, schemas, ID semantics |
| [[concepts/event-schema]] | CombatEvent details contract (backend ↔ frontend) |
| [[concepts/frontend-architecture]] | React app, routing, React Query |
| [[concepts/combat-replay-pipeline]] | replayState fold + turn animation sequence |
| [[concepts/testing]] | pytest + Vitest file map |

## Combat & rules

| Page | Summary |
|------|---------|
| [[concepts/combat-model]] | Batch sim, rounds, placement IDs |
| [[concepts/spell-system]] | 75 spells, gaps, priorities |
| [[concepts/action-economy]] | Actions, BA, reactions, features |
| [[concepts/ai-and-targeting]] | Simple vs Tactical, threat, planner |
| [[concepts/frontend-replay]] | CombatView UX checklist |
| [[concepts/dev-workflow]] | Venv, seed, CI, reseed |
| [[concepts/seed-test-encounters]] | How to add a CombatView verification encounter |

## Entities (subsystems)

| Page | Summary |
|------|---------|
| [[entities/combat-runner]] | `CombatRunner`, CreatureState, execute loop |
| [[entities/action-hierarchy]] | `Action.execute()` package |
| [[entities/conditions-registry]] | `conditions.py` behavior |
| [[entities/spell-targeting]] | AoE, LOS, zones |
| [[entities/fastapi-layer]] | Routers, `POST /runs` |
| [[entities/grid-map]] | Pathfinding, LOS, movement |
| [[entities/features-registry]] | Class features, pools, scaling |
| [[entities/seed-data]] | Tiers, maps, labs, `seed.py --reset` |

## Sources (ingested raw)

| Page | Raw source | Summary |
|------|------------|---------|
| [[sources/todo-summary]] | `raw/todo.md` | Backlog structure and sections |
| — | `raw/dnd-sim.mdc` | Ops card; concepts duplicate minimally |
| — | `raw/README.md` | Summarized in [[overview]] |
| — | Codebase | On-demand per `raw/MANIFEST.md` |

## Raw manifest

`raw/MANIFEST.md` — immutable sources + code paths for ingest.
