---
type: concept
title: AI and targeting
description: SimpleAI, TacticalAI, threat, planner
tags: [ai, targeting, tactical]
updated: 2026-07-08
sources: [dnd-sim.mdc, todo.md]
---

# AI and targeting

## Routing

| `difficulty` | Class | Behavior |
|--------------|-------|----------|
| 1 | `SimpleAI` | Move toward target, attack, bonus action; class features use ASAP |
| 2 | `TacticalAI` | Spells, features, threat targeting, flanking movement, survivability |

Files: `backend/engine/ai/{simple,tactical,base,threat,planner,class_features}.py`.

## Tactical highlights

- **Threat scoring** (PR #11) for target selection; persistent targets across turns
- **ActionPlanner** — move+cast, LOS pursuit for spells
- **AoE placement** — `find_best_aoe_placement` avoids allies and caster for point-origin blasts
- **Reach / OA / Disengage** — BA Disengage prepended when OA risk
- **Class features** — phased suggestions; Action Surge timing; Sneak Attack setup (Hide first)

## Spell casting gates

`can_cast_spell_at` filters blocked spells. Healing spells supported in tactical path after P0 fix.

## Deferred: suboptimal tactical trade-offs

Tactical AI **avoids** self/ally damage in AoE when any legal alternative exists. Future: accept Fireball self-damage, skip Disengage when action preservation wins, tank concentration hits, burn last resources for kills. See `todo.md` **AI — deferred tactical trade-offs**.

## Creature Strategies (future)

Per-creature config for when to spend resources — not implemented.

## Dominate / charm

Charmed targets with Dominate use SimpleAI with caster team override (partial puppet). Full "fight for caster" behavior incomplete — see [[concepts/spell-system#Control spells]].

## Related

- [[concepts/action-economy]]
- [[entities/action-hierarchy]]
- [[concepts/spell-system]]
