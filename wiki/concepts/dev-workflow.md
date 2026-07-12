---
type: concept
title: Dev workflow
description: Local setup, seed, CI, conventions
tags: [dev, ci, workflow]
updated: 2026-07-12
sources: [dnd-sim.mdc, pre-merge-review.mdc, README.md]
---

# Dev workflow

## Local backend

```bash
cd backend && source .venv/bin/activate
python seed.py --reset    # after seed/schema changes
uvicorn main:app --reload
python run_sim.py -e "Tier III" -s 42 -d 2
```

## Frontend

```bash
cd frontend && npm install && npm run dev
```

Vite proxies `/api` → `localhost:8000`.

## Config

Copy `backend/.env.example` → `backend/.env`. Default: SQLite `backend/dnd_sim.db`.

## Reseed responsibility

Agents run `python seed.py --reset` after changes to `seed.py`, encounter/map defaults, or migrations affecting seeded tables — do not wait for user prompt. Prototype uses full reset, not `alembic upgrade head` alone.

For a **new verification encounter** (mechanic lab), follow [[concepts/seed-test-encounters]].

## CI (4 jobs)

`backend-unit`, `backend-lint`, `backend-smoke`, `frontend`. Smoke: `alembic stamp head` after `seed.py --reset`.

## Conventions

- Minimal diffs; match existing style
- Pytest for engine changes
- Branch `cursor/*`; PR for CI/review
- **Before merge:** Bugbot + architecture review agents (`.cursor/rules/pre-merge-review.mdc`) — not required when only opening a PR
- **After merge:** checkout `main` + `git pull` (`.cursor/rules/post-merge-sync.mdc`)
- Commits: user-requested only (see user rules); workspace rule allows agent commits during implementation

## Wiki maintenance

When `todo.md` or architecture changes materially, re-ingest per [[SCHEMA#Ingest]].

## Related

- [[overview]]
- [[concepts/coupling-and-invariants]]
- `.cursor/rules/dnd-sim.mdc`
- `.cursor/rules/pre-merge-review.mdc`
