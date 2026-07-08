---
type: entity
title: Action hierarchy
description: backend/engine/actions/ Action ABC and modules
tags: [actions, refactor]
updated: 2026-07-08
sources: [todo.md]
---

# Action hierarchy

**Path:** `backend/engine/actions/`

## Structure

- `base.py` — `Action` ABC, `ActionContext`
- `move.py`, `attack.py`, `spell.py`, `bonus.py`, `feature.py`, `standard.py`

## Contract

AI `decide_turn()` returns `list[Action]`. Each action implements `execute(ctx)`. No giant switch in `_execute_turn`.

## Tests

- `test_action_economy.py`, `test_class_features.py` — construct Action objects directly
- `test_execute_turn.py` — integration + round-trip (42 tests added in refactor)

## Related

- [[entities/combat-runner]]
- [[concepts/action-economy]]
- [[concepts/ai-and-targeting]]
