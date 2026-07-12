---
type: backlog
title: Catalog — conditions
description: PHB 2024 combat conditions + exhaustion vs engine registry
tags: [backlog, rules-coverage, conditions]
updated: 2026-07-12
sources: [todo.md]
---

# Catalog — conditions

PHB 2024 Rules Glossary conditions that matter in combat, plus engine-only combat stances. Map to `backend/engine/conditions.py`.

## Official conditions

| Name | Status | Needs | Notes |
|------|--------|-------|-------|
| Blinded | Done | — | Registry |
| Charmed | Partial | `cap.dominate` | Blocks some attacks; Dominate puppet Incomplete |
| Deafened | Missing | `cap.conditions_full` | Not in registry |
| Exhaustion | Missing | `cap.conditions_full` | `exhaustion_level` on model; not in registry |
| Frightened | Done | — | Forced movement + attack dis |
| Grappled | Done | — | Speed multiplier |
| Incapacitated | Done | — | Skip turn + block reactions |
| Invisible | Done | — | |
| Paralyzed | Done | — | Auto-crit / skip / saves |
| Petrified | Missing | `cap.conditions_full` | Flesh to Stone path |
| Poisoned | Done | — | |
| Prone | Done | — | |
| Restrained | Done | — | |
| Stunned | Done | — | |
| Unconscious | Done | — | Death saves for PCs |

## Spell / engine extended conditions

| Name | Status | Needs | Notes |
|------|--------|-------|-------|
| Banished | Stub | `cap.conditions_full` | Applied by Banishment; no ConditionDef |
| Confused | Stub | `cap.conditions_full` | Confusion spell |
| Cursed | Stub | `cap.conditions_full` | Bestow Curse |
| Heavily obscured | Stub | `cap.conditions_full` | Fog Cloud |
| Slowed | Partial | `cap.slow_action_cap` | Speed/effects Partial; 1-action cap Missing |
| Turned | Done | — | Turn Undead flee |
| Dodging | Done | — | Dodge action |
| Hidden | Done | — | Hide |
| Reckless attacking | Done | — | Reckless Attack stance |

## Related

- [[rules-coverage]]
- [[engine-capabilities]]
- [[entities/conditions-registry]]
- [[concepts/spell-system]]
