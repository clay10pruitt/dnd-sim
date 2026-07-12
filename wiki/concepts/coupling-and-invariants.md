---
type: concept
title: Coupling and invariants
description: Rules agents must not break when changing combat or replay
tags: [architecture, invariants, agents]
updated: 2026-07-11
sources: [codebase, todo.md]
---

# Coupling and invariants

Quick reference for agents before editing combat, events, or replay.

## Must preserve

1. **Placement ID everywhere in combat** — events, `CreatureState`, frontend maps all use `EncounterCreature.id`.
2. **Event details channels** — use `events.subject_state()` / `actor_state()`; never ad-hoc `target_hp`.
3. **Replay fold is pure** — `replayState.ts` functions must stay deterministic from `(run, round, turn, cursor)`.
4. **Combat log ↔ canvas honesty** — sidebar log and map/HP fold the same scrubbed `run.events`. For every damaging (or healing) event: `description` numbers must match `details.damage` / healing; `details.subject_hp` / death flags must match the HP the canvas shows after that event; prefer noting modifiers in text (`resisted`, `vulnerable`, `immune`, Uncanny Dodge `halved`, …). Log visibility uses the same round/turn/animation cursor as the web view (`filterVisibleLogEvents`).
5. **Seeded reproducibility** — all rolls through `SeededRoller`; same seed + encounter → same events.
6. **Batch sim contract** — `POST /runs` returns complete fight; no partial run API without frontend rewrite.
7. **Spell preload** — spells in `creature.spell_list` must be in `CombatState.spells` before cast.

## High-coupling edit zones

| If you change… | Also update… |
|----------------|--------------|
| New `event_type` or `details` keys | `events.py`, `api/types.ts`, `replayState.ts`, tests |
| Condition behavior | `conditions.py`, `roll_modifiers.py`, possibly AI + spell apply |
| New Action class | `actions/__init__.py` factory, AI `decide_turn`, `test_execute_turn.py` |
| Spell effect type | `combat.py` `_handle_special_effects`, seed `effects` JSON, coverage tests |
| Grid/pathfinding | `grid.py`, AI `_choose_move`, `spell_targeting.py` |
| Seed encounter/map | `seed.py --reset`, possibly frontend tier docs |
| Schema/migration | `seed.py --reset`, CI smoke path |

## Known architectural debt

- **Spell logic on runner** — `CastSpellAction` delegates to `CombatRunner` private methods; large `combat.py` (~1940 lines).
- **Sync run in HTTP** — no job queue; 100-round cap masks stalemates.
- **create_all on startup** — prototype; production needs Alembic baseline.
- **AI dict legacy** — `action_from_dict` for backward compat; prefer `Action` objects.
- **Frontend monolith** — `CombatView.tsx` ~2600 lines; replay logic extracted but canvas effect is dense.

## Reseed triggers

Run `python seed.py --reset` after: `seed.py`, seeded encounters/maps, Alembic model changes affecting seeded tables. Mention in PR/summary if user must restart uvicorn.

## Related

- [[concepts/system-architecture]]
- [[concepts/event-schema]]
- [[concepts/dev-workflow]]
