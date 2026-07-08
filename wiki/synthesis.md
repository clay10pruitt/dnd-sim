---
type: synthesis
title: Project synthesis
description: Cross-cutting current state (Jul 2026)
tags: [synthesis, status]
updated: 2026-07-08
sources: [todo.md, dnd-sim.mdc]
---

# Project synthesis

Compiled snapshot of where the simulator stands. For prioritized open work, see [[backlog/open-priorities]] and `raw/todo.md`.

## Done (prototype goals)

- Full creature CRUD (PC sheets + monsters), maps, encounters, seeded combat runs
- Turn-by-turn log + grid replay with animations
- Two AI difficulties (Simple / Tactical); Manual and Full5e removed
- 75 spells, action/bonus/reaction loop, resource-pool class features, conditions registry (steps 1–2)
- CI: backend-unit, backend-lint, backend-smoke, frontend

## Combat engine (high level)

- **Dispatch:** `_execute_turn` runs `for action in ai.decide_turn(): action.execute(ctx)` — see [[entities/action-hierarchy]].
- **Damage / death:** Centralized in `combat_damage.py`; PCs get death saves; monsters die at 0 HP.
- **Conditions:** Registry in `conditions.py` — attack rolls, turn-skip, movement gates, charm puppet (Dominate uses SimpleAI team override). **Partial:** Slow 1-action cap deferred.
- **Spells:** Attack, heal, AoE, persistent zones, concentration. Many stored effects and special spells still stubbed — see [[concepts/spell-system]].
- **Reactions:** OA, Shield, Uncanny Dodge, Deflect Attack. Not Counterspell, Hellish Rebuke, legendary actions.

## Frontend replay

Move/attack/save animations, zoom, queued labels, OA mid-movement, zone overlays, spell slot replay, death save UI. Bonus actions and many `use_feature` events are log-only on canvas — see [[concepts/frontend-replay]].

## Test suite (snapshot)

~1229+ passed, 12 xfailed (spell coverage stubs). Run `pytest` in `backend/` for current count.

## Top open themes (from todo)

1. **P2–P3 depth** — full reactions catalog, legendary actions, monster save actions, resist/immunity, flanking advantage
2. **Spells** — special effects (Magic Missile, Misty Step, multi_ray), Wall of Ice barrier, dominate puppet polish
3. **P4 pathfinding** — hallway clogging, ally squeeze, strict diagonals
4. **P5 UX** — run history, encounter validation, map editor gaps
5. **P6–P7** — integration tests, coverage threshold, Docker/PostgreSQL deferred

## Contradictions / watch

- Wiki test counts are point-in-time; `todo.md` sections may cite different branch snapshots — trust `pytest` and git `main` when they disagree.
- `dnd-sim.mdc` is the short ops card; this page is the navigable synthesis.
