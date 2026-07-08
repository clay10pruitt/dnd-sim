---
type: overview
title: D&D Combat Simulator
description: Browser GUI for seeded AI-vs-AI 5E combat
tags: [overview, architecture]
updated: 2026-07-08
sources: [README.md, dnd-sim.mdc, todo.md]
---

# D&D Combat Simulator

Browser GUI for creatures, maps, and encounters. Combat is **seeded AI-vs-AI**: the backend simulates a full fight, logs events, and the frontend replays them with a round/turn scrubber.

## Stack

| Layer | Tech |
|-------|------|
| Backend | Python, FastAPI, SQLAlchemy, SQLite (`backend/dnd_sim.db`) |
| Frontend | React, TypeScript, Vite, Tailwind — dev proxies `/api` → `localhost:8000` |
| Venv | `backend/.venv` |

## Core flow

1. User creates creatures, maps, encounters in the GUI (or uses seed data).
2. Starting a run calls `CombatRunner.execute()` — **full fight in one batch** (no server-side step API).
3. Frontend replays `run.events` filtered by `displayRound` / `displayTurn`.

See [[concepts/combat-model]] for rounds, IDs, and event contract.

## AI

| `difficulty` | AI |
|--------------|-----|
| 1 | [[concepts/ai-and-targeting#SimpleAI\|SimpleAI]] — move, attack |
| 2 | [[concepts/ai-and-targeting#TacticalAI\|TacticalAI]] — spells, features, threat targeting |

## Where to go next

- **Current state:** [[synthesis]]
- **Open work:** [[backlog/open-priorities]]
- **Spells:** [[concepts/spell-system]]
- **Actions / reactions:** [[concepts/action-economy]]
- **Dev setup:** [[concepts/dev-workflow]]

## Related rules

- `.cursor/rules/dnd-sim.mdc` — short agent operational reference
- `.cursor/rules/llm-wiki.mdc` — wiki ingest/query/lint workflows
