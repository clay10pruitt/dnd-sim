---
type: overview
title: D&D Combat Simulator
description: Browser GUI for seeded AI-vs-AI 5E combat
tags: [overview, architecture]
updated: 2026-07-11
sources: [README.md, dnd-sim.mdc, todo.md, codebase]
---

# D&D Combat Simulator

Browser GUI for creatures, maps, and encounters. Combat is **seeded AI-vs-AI** under **D&D 5e 2024 combat rules** (battle simulator only): the backend simulates a full fight, logs events, and the frontend replays them with a round/turn scrubber.

## Start here

| Question | Page |
|----------|------|
| How does the whole system fit together? | [[concepts/system-architecture]] |
| What's the current state / open work? | [[synthesis]] · [[backlog/open-priorities]] |
| How do I run locally? | [[concepts/dev-workflow]] |
| What must I not break? | [[concepts/coupling-and-invariants]] |
| How does replay work? | [[concepts/combat-replay-pipeline]] · [[concepts/event-schema]] |

## Stack

| Layer | Tech |
|-------|------|
| Backend | Python, FastAPI, SQLAlchemy, SQLite (`backend/dnd_sim.db`) |
| Frontend | React 19, TypeScript, Vite, Tailwind — `/api` → `localhost:8000` |
| Venv | `backend/.venv` |

## Core flow

1. CRUD: creatures, maps, encounters (placements on grid).
2. `POST /api/runs` → `CombatRunner.execute()` — **entire fight, one batch**.
3. Frontend folds `run.events` by round/turn — no live engine.

## AI

| `difficulty` | AI |
|--------------|-----|
| 1 | SimpleAI — move, attack, basic features |
| 2 | TacticalAI — spells, threat targeting, planner, flanking movement |

## Wiki map

- **Concepts** — cross-cutting topics (architecture, data model, spells, replay, testing)
- **Entities** — subsystems (`combat-runner`, `grid-map`, `fastapi-layer`, …)
- **Backlog** — compiled from `raw/todo.md`
- **Sources** — per-raw-document summaries

## Agent rules

- `.cursor/rules/dnd-sim.mdc` — ops reference
- `.cursor/rules/llm-wiki.mdc` — auto-update wiki on implementation work
- `wiki/SCHEMA.md` — ingest/query/lint workflows
