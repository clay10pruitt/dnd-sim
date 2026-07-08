# Wiki log

Append-only timeline of ingests, queries, and lint passes.

```bash
grep "^## \[" log.md | tail -5   # last 5 entries
```

## [2026-07-08] ingest | Initial bootstrap

- **Sources:** `raw/todo.md`, `raw/dnd-sim.mdc`, `raw/README.md`, `raw/MANIFEST.md`
- **Created:** `index.md`, `overview.md`, `synthesis.md`, all `concepts/*`, `entities/*`, `backlog/open-priorities.md`, `sources/todo-summary.md`, `SCHEMA.md`
- **Notes:** First compile of Karpathy LLM Wiki pattern for dnd-sim. Backlog mirrors `todo.md` as of Jul 2026; re-ingest when root `todo.md` changes materially.
