---
type: concept
title: Seeding test encounters
description: How to add a small seeded encounter for CombatView / headless verification
tags: [seed, testing, workflow]
updated: 2026-07-12
sources: [seed.py, run_sim.py]
---

# Seeding test encounters

Use a **dedicated seeded encounter** when a rules path is easier to verify in CombatView (log + HP scrub) than in unit tests alone — e.g. resist / vuln / immune notes, zone ticks, or a new spell family.

## Checklist

1. **Templates** — Add minimal PC/monster `Creature(...)` builders in `backend/seed.py` (or reuse tier templates). Prefer low HP, weak melee, and clear names that encode the mechanic (`Ember Dummy (Resist Fire)`).
2. **Spells** — Point `spell_list` at catalogue names via the local `spell_id("Fire Bolt")` helper after spells are flushed. Prefer **levelled** damage spells for Tactical AI; cantrips score 1.5 and lose to adjacent melee. Magic Missile (`auto_hit`) deals force damage without an attack roll.
3. **Map** — Prefer a small empty map (see `Lab Floor` 8×8) over scattering on Open Field. Lab targets often use `speed=0` so the caster stays at range.
4. **Encounter** — `Encounter(name=..., description=..., map_id=...)` then `_add_placements(...)` with **fixed** `(creature, x, y, team)` so range and LOS are deterministic.
5. **Wire in `_seed`** — Create templates after parties/maps exist (same pattern as Class Roster Test / Damage Modifiers Lab). Update the seed docstring + end-of-seed print lines.
6. **Reseed** — `cd backend && source .venv/bin/activate && python seed.py --reset`
7. **Smoke** — `python run_sim.py -e "<Encounter Name>" -s 42 -d 2` and confirm event descriptions / `details` notes. Then start the same encounter from the UI and scrub HP vs log.

## Naming

Use an obvious test name (`Damage Modifiers Lab`, `Tier 0 — …`) so it does not look like a default tier fight. Put the verification goal in `Encounter.description`.

## Fixed placements vs scatter

| Mode | When |
|------|------|
| `_add_placements` fixed coords | Lab / mechanic demos (range-sensitive cantrips, adjacency) |
| `_scatter_placements` | Large tier fights where exact starts do not matter |

Teams are `"players"` / `"monsters"`. Placement IDs in combat events are `EncounterCreature.id`, not template `creature_id` — see [[concepts/coupling-and-invariants]].

## What not to do

- Do not edit `raw/` for seed content.
- Do not rely on `alembic upgrade head` alone after seed changes — full `--reset` is the prototype path ([[concepts/dev-workflow]]).
- Do not check off Phase backlog items just because a lab encounter exists.

## Example in-repo

**Damage Modifiers Lab** — Lab Caster (`Scorching Ray`, `Ray of Sickness`, `Magic Missile`, `Fire Bolt`, `Chill Touch`) vs Ember Dummy (resist fire + immune poison/necrotic/force) and Ashen Dummy (vuln fire) on Lab Floor. Prefer `python run_sim.py -e "Damage Modifiers Lab" -s 42 -d 2` and scrub for `resisted` / `vulnerable` / `immune` (Magic Missile → force immune). See [[entities/seed-data]].

**Note:** Tactical AI scores cantrips at 1.5 (planner floor) and adds +0.25 for `auto_hit` spells so Magic Missile beats same-level attack rolls; lab dummies use `speed=0` at long range.

## Related

- [[entities/seed-data]]
- [[concepts/dev-workflow]]
- [[concepts/testing]]
- [[concepts/event-schema]]
