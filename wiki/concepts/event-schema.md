---
type: concept
title: Event schema contract
description: CombatEvent details — backend producers and frontend replay
tags: [events, replay, contract]
updated: 2026-07-13
sources: [events.py, api/types.ts, replayState.ts]
---

# Event schema contract

The combat log is the **replay API** between backend and frontend. Breaking `details` shape or channel semantics requires coordinated changes in `backend/engine/events.py`, action/spell producers, and `frontend/src/components/CombatView/replayState.ts`.

**Honesty:** `description` and `details.damage` / `subject_hp` must agree with canvas HP and floating damage at the current scrub — see [[concepts/coupling-and-invariants]] (combat log ↔ canvas).

## Two-channel state mutation

Defined in `backend/engine/events.py`:

| Channel | Keys | Applies to |
|---------|------|------------|
| **subject_** | `subject_id`, `subject_hp`, `subject_dead`, `subject_conditions_*` | Creature acted upon |
| **actor_** | `actor_hp`, `actor_conditions_*` | Event's `actor_id` (self-effects) |

Helpers: `subject_state()`, `actor_state()`, `death_details()`.

**Rule:** Producers must use helpers — prevents "condition logged on attacker instead of target" bugs.

AoE spells: one `subject_*` block per target inside `details.results[]`.

## Frontend fold (`replayState.ts`)

`replayState(run, displayRound, displayTurn, options)`:

1. Seed from `run.initial_state.creatures`
2. Apply filtered events in sequence order
3. Output: positions, per-creature state, dead set, active zones

`shouldApplyReplayEvent` — round/turn ceiling; optional partial current-turn cursor (`currentTurnUpToEventId`) for mid-animation scrub.

## Event types (referenced in replay)

| Type | Replay impact |
|------|---------------|
| `initiative` | Labels only |
| `move` | Position; uses `path` (display) + `walk_path` (OA steps) |
| `attack`, `opportunity_attack` | subject HP; animation triggers |
| `spell_cast` | Caster resources; may bundle zone reveal |
| `saving_throw` | Per-target save labels; subject HP in results |
| `zone_created`, `zone_removed` | Persistent AoE overlay |
| `concentration_break` | Log + condition cleanup |
| `death_save` | successes/failures/stable |
| `death` | Dead set (deferred visually until hit frame) |
| `condition_expired` | Subject condition removal via `subject_conditions_removed` (canvas chips) |
| `bonus_action`, `use_feature`, `dodge`, `dash`, `disengage`, `hide`, `skip` | Mostly log; few canvas anims |
| `combat_end` | Round -1 tab |

## Critical `details` fields

| Category | Fields |
|----------|--------|
| Rolls | `roll`, `total`, `attack_bonus`, `hit`, `crit`, `fumble`, `roll_mode`, `d20_rolls` |
| Damage | `damage`, `healing`, `damage_type`, `target_hp` |
| Movement | `from`, `to`, `path`, `walk_path`, `mover_from`, `mover_to` |
| Spells | `spell_kind` (`attack`/`save`/`heal`/`auto_hit`/`utility`), `affected_cells`, `aoe_origin`, `save_roll`, `dc`, `saved`, `resource_delta`, `auto_hit` |
| Zones | `zone_id`, `cells`, `source_actor_id`, `is_aura`, `aoe_size_ft` |
| Resources | `resource_delta.spell_slots`, class feature uses, pools |

## `initial_state.creatures[]`

Per placement: `id`, `position`, `current_hp`, `max_hp`, `ac`, `conditions`, `spell_slots`, `class_feature_uses`, `feature_limits`, `hp_pools`, `point_pools`, `inspiration_pool`.

## Log ordering conventions

- `spell_cast` before bundled `zone_created` (Spirit Guardians)
- `concentration_break` before `zone_removed` / fade messages (cause before effect)
- Zone reveal cursor extends through post-cast `zone_created` so auras stay visible during turn anim

## Tests

- Backend: `backend/tests/test_event_schema.py`
- Frontend: `replayState.test.ts`, `replayCreatureStats.test.ts`, `turnReplaySequence.test.ts`

## Related

- [[concepts/combat-replay-pipeline]]
- [[concepts/frontend-architecture]]
- [[entities/combat-runner]]
