---
type: entity
title: Conditions registry
description: engine/conditions.py unified condition behavior
tags: [conditions, combat]
updated: 2026-07-08
sources: [todo.md]
---

# Conditions registry

**Path:** `backend/engine/conditions.py`

## Step 1 (attack rolls)

`ConditionDef` registry: `attack_roll_contributions`, `melee_auto_crit` (paralyzed), `reveal_attacker_on_attack` (hidden). Unified across weapon, spell, and OA via `resolve_attack_roll` in `roll_modifiers.py`.

## Step 2 (turn / movement / saves)

- Turn-skip: `stunned`, `incapacitated`, `paralyzed`, `unconscious`
- Movement: `grappled` half speed, `restrained`/Web zero, frightened no-closer
- Saves: modifiers + auto-fail; charm blocks + Dominate puppet
- Writers: `add_condition` / `remove_condition`
- HP at zero centralized in `combat_damage.py`

## Still incomplete

- Slow 1-action cap (attack **or** spell per turn)
- Replay audit for zones/conditions timing on tokens
- Some spell-specific condition writers still raw `.append`

## Tests

`test_conditions.py`, `test_condition_action_economy.py`

## Related

- [[concepts/action-economy]]
- [[concepts/spell-system#Control spells]]
- [[backlog/open-priorities#P2 — Core 5E mechanics]]
