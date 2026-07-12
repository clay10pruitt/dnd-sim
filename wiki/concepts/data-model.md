---
type: concept
title: Data model
description: ORM tables, API schemas, and ID semantics
tags: [database, orm, api]
updated: 2026-07-08
sources: [codebase]
---

# Data model

## ORM tables (`backend/models/`)

### Creature (polymorphic single table)

`creature_type`: `"pc"` | `"monster"`.

| Field group | PC | Monster |
|-------------|-----|---------|
| Combat | max_hp, ac, speed, abilities, saves/skills JSON | same + hit_dice |
| PC-only | class, level, spell_slots, spell_list (Spell IDs), class_features, equipment | — |
| Monster-only | — | CR, XP, size, actions, legendary_actions, traits |

**No FK** from Creature to encounters — link only via placements.

### Encounter graph

```
Encounter
  ├── map_id → Map
  ├── creature_placements[] → EncounterCreature
  │     ├── creature_id → Creature (template)
  │     ├── start_x, start_y
  │     └── team (players | monsters | neutral | null)
  └── combat_runs[] → CombatRun
        └── events[] → CombatEvent (ordered by sequence)
```

### CombatRun

| Field | Role |
|-------|------|
| `seed` | RNG seed for reproducibility |
| `difficulty` | 1 = Simple, 2 = Tactical |
| `status` | pending → complete |
| `initial_state` | JSON snapshot of creatures at fight start (replay seed) |
| `events` | Full combat log |

### CombatEvent

| Field | Role |
|-------|------|
| `sequence` | Global order |
| `round_number` | 0 / 1..N / -1 |
| `turn_order` | Initiative index in round |
| `actor_id` | **Placement ID** |
| `event_type` | `attack`, `move`, `spell_cast`, … |
| `description` | Human log line |
| `details` | JSON — see [[concepts/event-schema]] |

### Map

`Map` → `MapObject` (rect obstacles, blocks_movement, difficult_terrain) + `TerrainCell` (per-cell difficult).

### Spell

~75 PHB 2024 combat spells. Rich columns: range, target, save, damage/healing dice, AoE geometry, concentration, `effects` JSON (data-driven), `tags` (AI hints), `source` (`2024_PHB` | `custom`).

## API schemas (`backend/schemas/`)

Pydantic v2 mirrors ORM for I/O. Engine reads **ORM objects directly**, not Pydantic.

| Router | Create/Update | Response |
|--------|---------------|----------|
| `api/creatures.py` | PCCreate/Update, MonsterCreate/Update | CreatureResponse |
| `api/maps.py` | MapCreate/Update + nested objects/terrain | MapResponse |
| `api/encounters.py` | EncounterCreate + placements | EncounterResponse, CombatRunResponse |
| `api/spells.py` | SpellCreate/Update | SpellResponse (PHB read-only guard) |

## Runtime-only types (not persisted)

Defined in `backend/engine/combat.py`:

- **`CreatureState`** — per-placement combat state (HP, conditions, action economy, pools, `ai_intent`, …)
- **`CombatState`** — grid, creatures dict, `global_effects` (zones), `ThreatLedger`, spell cache
- **`ThreatLedger`** — damage dealt per attacker, recent kills for threat AI

## ID cheat sheet

| ID | Meaning | Used in |
|----|---------|---------|
| `Creature.id` | Template | CRUD, `EncounterCreature.creature_id` |
| `EncounterCreature.id` | Placement | `actor_id`, `CreatureState.id`, replay keys |
| `Spell.id` | Catalogue row | `creature.spell_list`, `CombatState.spells` |

Frontend maps: `encounter.creature_placements[].id` → events; `.creature_id` → creature template lookup.

## Database config

- `backend/database.py` — SessionLocal, `get_db()` dependency, SQLite WAL + foreign keys
- `backend/config.py` — `DATABASE_URL`, `DEBUG` from `.env`

## Related

- [[concepts/system-architecture]]
- [[entities/seed-data]]
- [[entities/fastapi-layer]]
