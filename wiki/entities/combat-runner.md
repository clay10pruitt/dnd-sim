---
type: entity
title: CombatRunner
description: backend/engine/combat.py batch combat loop
tags: [combat, engine]
updated: 2026-07-08
sources: [dnd-sim.mdc]
---

# CombatRunner

**Path:** `backend/engine/combat.py`

## Role

Orchestrates full encounter simulation: initiative, round loop, team victory, event logging. Public entry: `CombatRunner.execute()`.

## Turn execution

`_execute_turn` is a dispatch-free loop:

```python
for action in ai.decide_turn():
    action.execute(ctx)
```

See [[entities/action-hierarchy]].

## Key collaborators

| Module | Role |
|--------|------|
| `combat_damage.py` | HP changes, death saves |
| `combat_helpers.py` | Shared utilities |
| `conditions.py` | Condition registry hooks |
| `roll_modifiers.py` | Attack/save modifiers |
| `spell_targeting.py` | AoE/LOS |
| `grid.py` | Pathfinding, reach |

## Helpers extracted

Action-class refactor removed 9 unused `_apply_*` wrappers from this file; logic lives in `backend/engine/actions/`.

## Related

- [[concepts/combat-model]]
- [[concepts/action-economy]]
