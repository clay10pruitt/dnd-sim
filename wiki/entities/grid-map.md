---
type: entity
title: GridMap
description: Pathfinding, LOS, AoE geometry on 5 ft cells
tags: [grid, movement, pathfinding]
updated: 2026-07-08
sources: [grid.py]
---

# GridMap

**Path:** `backend/engine/grid.py`

## Model

- 5 ft per cell; Chebyshev distance (optional `strict_diagonals` — exists but **not wired** from map model)
- Built via `GridMap.from_map_model(map)` — blocked cells from `MapObject`, difficult from objects + `TerrainCell`

## Key methods

| Method | Use |
|--------|-----|
| `find_path` | A* pathfinding |
| `reachable_cells` | Dijkstra reach within movement budget |
| `smooth_path` | Display path for frontend `path` field |
| `has_line_of_sight` | Bresenham LOS for ranged attacks and spells |
| `cells_in_sphere/cube/cone/line` | AoE geometry for [[entities/spell-targeting]] |
| `adjacent`, `distance` | Melee reach, flanking candidates |

## AI movement

`BaseAI._choose_move` — candidate pool: direct adjacent, A* guide steps, Dijkstra top-5, flee/ranged weighting. Allies **hard-block** in `reachable_cells` (no squeeze/wait — open P4).

TacticalAI adds flanking candidate injection (`_FLANK_RADIUS = 4`) — affects movement only today; attack advantage not implemented.

## Opportunity attacks

Movement uses `walk_path` (per-cell) for OA checks; `path` is smooth display-only. See [[concepts/action-economy#Reactions]].

## Tests

`test_grid.py`

## Related

- [[concepts/spell-system]]
- [[backlog/open-priorities#P4 — Pathfinding & movement]]
