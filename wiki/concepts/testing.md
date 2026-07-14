---
type: concept
title: Testing guide
description: Backend pytest and frontend Vitest organization
tags: [testing, ci, pytest]
updated: 2026-07-14
sources: [codebase]
---

# Testing guide

## Backend (`backend/tests/`)

Run: `cd backend && source .venv/bin/activate && pytest`

### Fixtures (`conftest.py`)

- `make_creature_raw`, `make_creature_state`, `open_grid`, `combat_state`
- `make_action_ctx`, `execute_spell/attack/move` — drive Actions without AI

### File map

| File | Domain |
|------|--------|
| `test_combat.py` | CombatState, combat end, spell apply, event HP keys |
| `test_execute_turn.py` | Turn loop integration, Extra Attack, Action Surge, `from_dict` |
| `test_action_economy.py` | Action/bonus/reaction guards |
| `test_condition_action_economy.py` | Conditions blocking actions |
| `test_conditions.py` | ConditionDef + integration |
| `test_roll_modifiers.py` | Adv/dis cancellation, `resolve_attack_roll` |
| `test_death_saves.py` | Downed PCs, `resolve_death_save` |
| `test_dice.py` | `SeededRoller` reproducibility |
| `test_grid.py` | Pathfinding, LOS, AoE cells |
| `test_spells_engine.py` | Spellcasting, healing, concentration |
| `test_spells_coverage.py` | Parametrized per-spell (12 xfail stubs) |
| `test_spell_targeting.py` | AoE placement, ally safety |
| `test_persistent_zones.py` | Zone ticks, log order |
| `test_spells_api.py` | Spell CRUD API |
| `test_catalogue_integrity.py` | Seed catalogue counts |
| `test_ai.py` | Simple/Tactical decisions |
| `test_threat.py` | Threat scoring |
| `test_class_features.py` | Feature → Action dispatch |
| `test_feature_scaling.py` | Passive level tables |
| `test_resource_features.py` | Pools, Second Wind |
| `test_transformations.py` | Rage, transformation ticks |
| `test_seed_class_scaling.py` | Seeded party levels |
| `test_event_schema.py` | `events.py` conventions |

### Patterns

1. **Unit** — in-memory `CombatState`, no DB
2. **Integration** — mock `CombatRunner` / `db`
3. **API** — test session + real routes (`test_spells_api.py`)
4. **Spells** — often via `execute_spell()` helper or legacy dict path

### CI

Four jobs: `backend-unit`, `backend-lint`, `backend-smoke`, `frontend`. Smoke: `seed.py --reset` + `alembic stamp head`. Coverage threshold currently 0 (`--cov-fail-under=0`).

## Frontend

Run: `cd frontend && npm test`

| File | Covers |
|------|--------|
| `replayState.test.ts` | Zone fold, aura cells, zone channel |
| `replayCreatureStats.test.ts` | Scrub filter, HP, deferred death, damage drain |
| `turnReplaySequence.test.ts` | Turn blocks, log visibility, cast context, death saves |

**Gaps:** No component tests, no API client tests, no E2E.

## When to add tests

- Engine logic changes → pytest in matching domain file
- Event schema changes → `test_event_schema.py` + frontend replay tests
- New Action → `test_execute_turn.py` or `test_action_economy.py`

## Related

- [[concepts/coupling-and-invariants]]
- [[concepts/dev-workflow]]
- [[backlog/open-priorities#Prototype phases]] (Phase 7 — local quality / CI)
