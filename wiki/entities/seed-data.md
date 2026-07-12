---
type: entity
title: Seed data
description: Demo spells, parties, maps, and tiered encounters
tags: [seed, content]
updated: 2026-07-12
sources: [seed.py, seed_classes.py]
---

# Seed data

**Path:** `backend/seed.py` (~2000 lines), `backend/seed_classes.py`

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
| Lab | **Damage Modifiers Lab** — Lab Caster + Ember/Ashen dummies |
| Maps | Open Field, Dungeon Corridors, Castle Gate, Chaotic Cavern, **Lab Floor** (8×8) |
| Encounters | Tier I–IV, Class Roster Test, **Damage Modifiers Lab** |

## Tier encounters (default scenarios)

| Tier | Level | Enemies | Map |
|------|-------|---------|-----|
| I | 1 | Goblins | Open Field |
| II | 5 | Pirates | Dungeon Corridors |
| III | 9 | Cultists | Castle Gate |
| IV | 13 | Mummy Lord | Chaotic Cavern |

Many stat-block abilities are **seeded but not engine-enforced** — see [[backlog/open-priorities#Tiered default encounters]].

## Damage Modifiers Lab

Short Phase 1.1 verification fight (immobile dummies, fixed placements):

| Creature | Role |
|----------|------|
| Lab Caster | Wizard-style caster: Scorching Ray, Ray of Sickness, Magic Missile, Fire Bolt, Chill Touch |
| Ember Dummy | Fire **resistance**; poison / necrotic / force **immunity** |
| Ashen Dummy | Fire **vulnerability** |

```bash
python run_sim.py -e "Damage Modifiers Lab" -s 40 -d 2
```

Look for `resisted` / `vulnerable` / `immune` in spell log text and `damage_breakdown`. Magic Missile auto-hits for force (Ember Dummy immune). Seed `42` is a good default smoke. See [[concepts/seed-test-encounters]] to add more labs.

## Coupling

- `creature.spell_list` holds `Spell.id` integers — changing catalogue requires reseed
- Placement positions via `_scatter_placements` or fixed `_add_placements`
- CI smoke assumes seeded DB after reset

## Headless runs

```bash
python run_sim.py -e "Tier III" -s 42 -d 2
```

Lists encounters, runs by name/ID, prints event log.

## Related

- [[concepts/seed-test-encounters]]
- [[concepts/data-model]]
- [[concepts/spell-system]]
- [[entities/fastapi-layer]]
