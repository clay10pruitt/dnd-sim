---
type: concept
title: Combat model
description: Batch simulation, events, rounds, placement IDs
tags: [combat, events, architecture]
updated: 2026-07-08
sources: [dnd-sim.mdc, todo.md]
---

# Combat model

## Batch simulation

[[entities/combat-runner]] runs the entire encounter in one call. There is **no** server-side step-by-step combat API. All events are persisted on the run; the UI is a replay client.

## Identity: placement vs template

`actor_id` in events is the **encounter placement ID** (`EncounterCreature.id`), not the creature template `creature_id`. Duplicate names get suffixes ("Goblin A/B").

## Rounds

| Round | Meaning |
|-------|---------|
| `0` | Initiative |
| `1..N` | Combat turns |
| `-1` | End (synthetic `combat_end`) |

Frontend filters `run.events` by `displayRound` / `displayTurn`.

## Event contract (replay)

- Move events: `walk_path` (OA steps) + `path` (smooth display)
- HP replay: `attack`, `spell_cast`, `bonus_action`, `opportunity_attack`, `saving_throw` — see [[concepts/frontend-replay]]
- Zones: `zone_created` / `zone_removed`; concentration: `concentration_break`
- Spell slots: `spell_cast` may include `resource_delta.spell_slots`

## Combat end

Combat ends when one team remains (or all teams `None` — fixed P0 bug). Stalemates hit `_MAX_ROUNDS = 100` (open: remove cap).

## Related

- [[entities/action-hierarchy]] — turn execution
- [[entities/conditions-registry]] — conditions during combat
- [[concepts/action-economy]] — what actors can do per turn
