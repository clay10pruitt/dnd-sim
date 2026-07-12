# Wiki log

Append-only timeline of ingests, queries, and lint passes.

```bash
grep "^## \[" log.md | tail -5   # last 5 entries
```

## [2026-07-11] ingest | Todo roadmap rewrite

- **Sources:** `raw/todo.md` (full rewrite), codebase audit (damage paths, save_dc, xfails, unused run history)
- **Updated:** `backlog/open-priorities.md`, `sources/todo-summary.md`, `synthesis.md`
- **Notes:** Replaced sprawling P0–P7 / spell-table backlog with ordered Phase 1–6 product roadmap. Next work: Phase 1.1 damage modifiers on all paths.

## [2026-07-08] ingest | Deep architecture review

- **Sources:** Full codebase read (backend engine, API, models, frontend CombatView/replay modules)
- **Created:** `concepts/system-architecture`, `data-model`, `event-schema`, `frontend-architecture`, `combat-replay-pipeline`, `coupling-and-invariants`, `testing`; `entities/fastapi-layer`, `grid-map`, `features-registry`, `seed-data`
- **Expanded:** `combat-runner`, `action-hierarchy`, `overview`, `synthesis`, `index`, `raw/MANIFEST.md`
- **Notes:** Wiki now suitable as primary onboarding for agents; verify test counts with `pytest` when stale

## [2026-07-08] ingest | Initial bootstrap

- **Sources:** `raw/todo.md`, `raw/dnd-sim.mdc`, `raw/README.md`, `raw/MANIFEST.md`
- **Created:** `index.md`, `overview.md`, `synthesis.md`, all `concepts/*`, `entities/*`, `backlog/open-priorities.md`, `sources/todo-summary.md`, `SCHEMA.md`
- **Notes:** First compile of Karpathy LLM Wiki pattern for dnd-sim. Backlog mirrors `todo.md` as of Jul 2026; re-ingest when root `todo.md` changes materially.
