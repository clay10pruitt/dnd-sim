# LLM Wiki schema — D&D Combat Simulator

Pattern: [Karpathy LLM Wiki](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f) (April 2026).

## Three layers

| Layer | Path | Owner |
|-------|------|-------|
| Raw sources | `raw/` | Human + repo (immutable) |
| Wiki | `wiki/` | LLM agent (read + write) |
| Schema | `wiki/SCHEMA.md` (this file) | Human + LLM co-evolve |

Cursor agents also load `.cursor/rules/llm-wiki.mdc` and `.cursor/rules/dnd-sim.mdc`.

## Page types

| Type | Directory | When to create |
|------|-----------|----------------|
| `overview` | `wiki/overview.md` | Single project entry point |
| `synthesis` | `wiki/synthesis.md` | Cross-cutting current-state summary |
| `concept` | `wiki/concepts/` | Topic spanning multiple files (combat model, spells, AI) |
| `entity` | `wiki/entities/` | One subsystem or module worth linking to |
| `backlog` | `wiki/backlog/` | Compiled priorities from `raw/todo.md` |
| `source` | `wiki/sources/` | One summary page per ingested raw document |

## Conventions

- **Links:** Obsidian-style `[[path/to/page]]` or relative markdown links.
- **Frontmatter:** YAML with `type`, `title`, `description`, `tags`, `updated` (ISO date), `sources` (raw filenames).
- **Claims:** Implementation facts cite `path:line` or say "see source" with file path.
- **New vs edit:** New page when a distinct concept/entity would be linked from elsewhere; edit in place for attribute updates.
- **Answers:** Valuable query results may be filed as new wiki pages and linked from [[synthesis]].

## Operations

### Ingest

1. Read changed raw source(s) in `raw/` (especially `todo.md`).
2. Update `wiki/sources/*` summary for that source.
3. Touch all affected concept, entity, and backlog pages (typically 5–15 files).
4. Update [[index]] and append to [[log]].
5. Revise [[synthesis]] if cross-cutting state changed.

Entry format for `log.md`:

```markdown
## [YYYY-MM-DD] ingest | Source Title
- Updated: list of wiki pages
- Notes: contradictions, emphasis, follow-ups
```

### Query

1. Read `wiki/index.md` first.
2. Open only relevant pages (do not load entire wiki).
3. Synthesize with citations to wiki pages and code paths.
4. Optionally file the answer as a new wiki page.

### Lint

Periodically (or when asked):

- Contradictions between wiki pages or vs `raw/todo.md`
- Stale backlog vs root `todo.md`
- Orphan pages (no inbound links)
- Concepts mentioned but lacking a page
- `overview.md` / `synthesis.md` older than latest ingest

Log lint passes to `log.md`. Do not delete pages without user approval.

## Automatic updates (agents)

Agents **must** update the wiki in the same session as implementation work — see `.cursor/rules/llm-wiki.mdc`. Append `log.md` every time; refresh `backlog/open-priorities.md` whenever `todo.md` changes.

## Domain-specific rules

- **`todo.md` is source of truth for backlog.** Wiki `backlog/` pages are compiled views; on conflict, `raw/todo.md` wins — re-ingest.
- **Do not duplicate `dnd-sim.mdc` wholesale.** Wiki adds synthesis and backlog navigation; the Cursor rule stays the short operational reference.
- **Test counts and PR numbers** in wiki are snapshots; verify with `pytest` when making claims about current suite size.
