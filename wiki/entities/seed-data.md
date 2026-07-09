---
type: entity
title: Seed data
description: Demo spells, parties, maps, and tiered encounters
tags: [seed, content]
updated: 2026-07-08
sources: [seed.py, seed_classes.py]
---

# Seed data

**Path:** `backend/seed.py` (~1900 lines), `backend/seed_classes.py`

## Commands

```bash
python seed.py          # idempotent if Tier I exists
python seed.py --reset  # drop all tables, recreate, full seed
```

Agents run `--reset` after seed/schema changes (see [[concepts/dev-workflow]]).

## Content created

| Asset | Detail |
|-------|--------|
| Spells | ~75 PHB 2024 combat spells in `SPELL_CATALOGUE` → `Spell` rows |
| Parties | 4 tiered PC rosters: L1, L5, L9, L13 via `_build_party` + class templates |
| Monsters | Goblins, pirates, cultists, mummy lord templates |
| Maps | Open Field, Dungeon Corridors, Castle Gate, Chaotic Cavern |
| Encounters | Tier I–IV + **Class Roster Test** (11 PCs vs 26 enemies) |

## Tier encounters (default scenarios)

| Tier | Level | Enemies | Map |
|------|-------|---------|-----|
| I | 1 | Goblins | Open Field |
| II | 5 | Pirates | Dungeon Corridors |
| III | 9 | Cultists | Castle Gate |
| IV | 13 | Mummy Lord | Chaotic Cavern |

Many stat-block abilities are **seeded but not engine-enforced** — see [[backlog/open-priorities#Tiered default encounters]].

## Coupling

- `creature.spell_list` holds `Spell.id` integers — changing catalogue requires reseed
- Placement positions via `_scatter_placements`
- CI smoke assumes seeded DB after reset

## Headless runs

```bash
python run_sim.py -e "Tier III" -s 42 -d 2
```

Lists encounters, runs by name/ID, prints event log.

## Related

- [[concepts/data-model]]
- [[concepts/spell-system]]
- [[entities/fastapi-layer]]
