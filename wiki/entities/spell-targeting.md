---
type: entity
title: Spell targeting
description: Templates, LOS, persistent zone geometry
tags: [spells, grid, aoe]
updated: 2026-07-08
sources: [todo.md]
---

# Spell targeting

**Path:** `backend/engine/spell_targeting.py`

## Responsibilities

- AoE templates: sphere, cube, line, cone
- Line-of-sight occlusion for targets
- Per-target saving throw event generation
- Persistent zone cell geometry stored in `global_effects`

## Persistent zones

Wall of Fire, Spirit Guardians, Cloud of Daggers, Cloudkill, Flaming Sphere, Black Tentacles, Blade Barrier. Turn-start and enter-on-move ticks; `zone_created` / `zone_removed` for map overlay.

## Known simplifications

- Wall of Fire: in-wall cells only (no 10ft heated adjacent side)
- Zone direction fixed at cast (`aoe_direction` on action)
- Wall of Ice: zone exists but `wall_barrier` does not block movement

## Tests

`test_spell_targeting.py`, `test_persistent_zones.py`

## Related

- [[concepts/spell-system]]
- [[concepts/ai-and-targeting]] — planner placement
- [[concepts/frontend-replay]] — zone overlay replay
