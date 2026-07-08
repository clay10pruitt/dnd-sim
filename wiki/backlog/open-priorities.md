---
type: backlog
title: Open priorities
description: Compiled open work from todo.md (Jul 2026)
tags: [backlog, priorities]
updated: 2026-07-08
sources: [todo.md]
---

# Open priorities

**Source of truth:** `raw/todo.md` (symlink to repo root). Re-ingest when that file changes. This page is a navigable compile.

## P2 — Core 5E mechanics

- [ ] **Reactions (full)** — OA/Shield/Uncanny Dodge/Deflect done; missing Counterspell, Hellish Rebuke, monster reactions, Fire Shield
- [ ] **Legendary actions** — in monster data, not engine

## P3 — Combat engine depth

- [ ] Monster action saves (`save_dc` on stat-block actions)
- [ ] Damage resist / immunity / vulnerability (fields exist, unused)
- [ ] Combat event logging architecture review (ordering, replay contract)
- [ ] Weapon max-range enforcement
- [ ] Flanking attack advantage (movement only today)
- [ ] Inspiration / exhaustion (stored, unused)
- [ ] Monster traits (Pack Tactics, Magic Resistance — descriptive)
- [ ] 100-round cap; synchronous runs (no background worker)

### Tier encounter gaps (seeded, not enforced)

- Goblin Pack Tactics; Goblin Boss Redirect Attack
- Pirate Enthralling Panache / Captain's Charm
- Fiend Cultist Hellish Rebuke, Pact Axe fire rider; Hierophant spell stand-ins
- Mummy Lord Dreadful Glare, legendary actions, Whirlwind of Sand, traits, spell stand-ins, resist/immunity

## Spells — next priorities

1. P2 conditions global hooks for stored effects
2. Special effects: Magic Missile, Misty Step, Thunderwave, `multi_ray`
3. Shield `ac_bonus` AC window
4. Dominate Person controlled-ally AI
5. Wall of Ice `wall_barrier`
6. Haste / Polymorph (large)

See [[concepts/spell-system]] and `todo.md` **Spell system backlog — 2024 PHB exclusions**.

## P4 — Pathfinding & movement

Clogged hallways, tier-2 guide path, ally squeeze/wait, difficult terrain edges, strict diagonals unwired.

## P5 — Frontend / UX

Weapon label polish; BA/feature canvas anims; run history UI; PC spell editor flags; shortbow preset bug; encounter validation; map editor gaps; legacy difficulty display.

## P6 — Testing & CI

CombatRunner integration test; FastAPI TestClient; coverage threshold; alembic upgrade path in CI; optional Vitest/Playwright.

## P7 — Infrastructure (post-prototype)

Docker/PostgreSQL, baseline migration, background queue, README gaps, deploy/CD.

## Excluded class features

Wild Shape, Metamagic, Mystic Arcanum, Font of Magic, auras, exploration features, etc. — full table in `todo.md` **Excluded class features**.

## AI — deferred

Suboptimal self-harm AoE, skip Disengage when worth it, concentration tanking, resource burn for kills. Creature Strategies config — future.

## Obsolete / won't do

Manual AI, Full5e mode, 4-tier difficulty, feats/fighting styles (out of scope).

## Related

- [[sources/todo-summary]] — how `todo.md` is organized
- [[synthesis]]
