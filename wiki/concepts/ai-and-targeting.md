---
type: concept
title: AI and targeting
description: SimpleAI, TacticalAI, threat, planner
tags: [ai, targeting, tactical]
updated: 2026-07-13
sources: [dnd-sim.mdc, todo.md]
---

# AI and targeting

## Routing

| `difficulty` | Class | Behavior |
|--------------|-------|----------|
| 1 | `SimpleAI` | Move toward target, attack, bonus action; class features use ASAP |
| 2 | `TacticalAI` | Spells, features, threat targeting, flanking movement, survivability |

Files: `backend/engine/ai/{simple,tactical,base,threat,planner,class_features,monster_actions}.py`.

### Monster save actions (`monster_actions.py`)

`is_save_action`, `choose_save_action`, `save_action_viable`, `build_multiattack_with_save` — used by SimpleAI, TacticalAI, and ActionPlanner. Pure save actions (`save_dc` set) are excluded from `_choose_attack`. Multiattack traits that name a save action (e.g. Mummy Lord + Dreadful Glare) emit attack + `MonsterSaveAction` with `consume_action=False` on the save when paired after a weapon hit. Pure saves at range; adjacent + viable weapon → fall through to attacks. Planner condition-save score **2.3** (adjacent attack ~2.5 wins; ranged save beats base attack ~2.0).

### BaseAI shared helpers (`base.py`)

- `_choose_move` — candidate pool (adjacent, A* guide, Dijkstra top-5, flee/ranged weights)
- `_pick_target` / `_refresh_target` — closest enemy, persist target, last attacker
- `_maybe_prepend_disengage_ba` — BA Disengage when movement provokes OA
- `_try_forced_flee` — frightened/turned condition movement

### Threat scoring (`threat.py`)

`compute_threat_score(actor, enemy, state)` — weighted: proximity (3.0), low HP (1.0), damage dealt (2.0), revenge for ally kills (2.5, decays ~6 rounds). Uses `CombatState.threat` ledger filled by `combat_damage.apply_damage`.

### ActionPlanner (`planner.py`)

TacticalAI only. Multi-turn spell pursuit via `actor.ai_intent`. `generate_plans` / `pick_best` scores move+cast and AoE hit counts. `DELAY_PENALTY = 3.0` for deferred casts. `best_move_toward_spell_los` for LOS pursuit.

### Class features (`class_features.py`)

See [[entities/features-registry]]. Phased suggestions integrated into both AIs' turn plans.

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
