---
type: entity
title: Conditions registry
description: engine/conditions.py unified condition behavior
tags: [conditions, combat]
updated: 2026-07-13
sources: [conditions.py, todo.md]
---

# Conditions registry

**Path:** `backend/engine/conditions.py`

## Step 1 (attack rolls)

`ConditionDef` registry: `attack_roll_contributions`, `melee_auto_crit` (paralyzed), `reveal_attacker_on_attack` (hidden). Unified across weapon, spell, and OA via `resolve_attack_roll` in `roll_modifiers.py`.

## Step 2 (turn / movement / saves)

- Turn-skip: `stunned`, `incapacitated`, `paralyzed`, `unconscious`
- Movement: `grappled` half speed, `restrained`/Web zero, frightened no-closer
- Saves: modifiers + auto-fail; charm blocks + Dominate puppet
- Writers: `add_condition` / `remove_condition` / `expire_source_turn_start_effects`
- HP at zero centralized in `combat_damage.py`

## Duration clocks (`active_effects`)

| Field | Meaning |
|-------|---------|
| `duration_rounds > 0` | Ticks down at **bearer’s** turn start (`_tick_active_effects`) |
| `expires: "source_turn_start"` | Clears at **source actor’s** next turn start (Panache, Ray of Frost rider, Shield AC, …) |
| `duration_rounds: -1` + `concentration` | Until concentration breaks |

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
