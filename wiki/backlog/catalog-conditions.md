---
type: backlog
title: Catalog — conditions
description: PHB 2024 combat conditions + exhaustion vs engine registry
tags: [backlog, rules-coverage, conditions]
updated: 2026-07-14
sources: [todo.md]
---

# Catalog — conditions

PHB 2024 Rules Glossary conditions that matter in combat, plus engine-only combat stances. Map to `backend/engine/conditions.py`.  
**Status** / **Feasibility** → [[rules-coverage]].

## Official conditions

| Name | Status | Needs | Feasibility | Notes |
|---|---|---|---|---|
| Blinded | Done | — | — | Registry |
| Charmed | Partial | `cap.conditions_full` | Easy | Blocks attacks on charmer; Dominate puppet is separate (`cap.dominate` / Dominate Person) |
| Deafened | Missing | `cap.conditions_full` | Easy | Not in registry |
| Exhaustion | Missing | `cap.conditions_full` | Easy | `exhaustion_level` on model; not in registry |
| Frightened | Done | — | — | Forced movement + attack dis |
| Grappled | Done | — | — | Speed multiplier |
| Incapacitated | Done | — | — | Skip turn + block reactions |
| Invisible | Done | — | — |  |
| Paralyzed | Done | — | — | Auto-crit / skip / saves |
| Petrified | Missing | `cap.conditions_full` | Easy | Flesh to Stone path |
| Poisoned | Done | — | — |  |
| Prone | Done | — | — |  |
| Restrained | Done | — | — |  |
| Stunned | Done | — | — |  |
| Unconscious | Done | — | — | Death saves for PCs |

## Spell / engine extended conditions

| Name | Status | Needs | Feasibility | Notes |
|---|---|---|---|---|
| Banished | Stub | `cap.conditions_full` | Easy | Applied by Banishment; no ConditionDef |
| Confused | Stub | `cap.conditions_full` | Easy | Confusion spell |
| Cursed | Stub | `cap.conditions_full` | Easy | Bestow Curse |
| Heavily obscured | Partial | `cap.map_environment` | Easy | Registry + Fog Cloud zone; true cell vision → P6 |
| Slowed | Partial | `cap.slow_action_cap` | Easy | Speed/effects Partial; 1-action cap Missing |
| Turned | Done | — | — | Turn Undead flee |
| Dodging | Done | — | — | Dodge action |
| Hidden | Done | — | — | Hide |
| Reckless attacking | Done | — | — | Reckless Attack stance |

## Related

- [[rules-coverage]]
- [[engine-capabilities]]
- [[entities/conditions-registry]]
- [[concepts/spell-system]]
