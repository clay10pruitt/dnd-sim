---
type: concept
title: Spell system
description: Catalogue, engine paths, gaps, priorities
tags: [spells, magic, combat]
updated: 2026-07-14
sources: [todo.md, wiki/backlog/catalog-spells.md]
---

# Spell system

Post PR #27 architecture. Entry: `_apply_spell` in `backend/engine/combat.py`. Targeting: [[entities/spell-targeting]]. Tactical planning: `backend/engine/ai/planner.py`.

## Scale

- **75 spells** seeded in `backend/seed.py`
- Tests: `test_spells_coverage.py` (parametrized), `test_spells_engine.py`, `test_spell_targeting.py`, `test_persistent_zones.py`, `test_magic_missile.py`

## Implemented end-to-end

| Category | Notes |
|----------|-------|
| Attack + damage | Rolls, saves, half-on-save, crit/fumble, damage breakdown; **resist/vuln/immune** via `apply_damage_modifiers` |
| Healing | Cure Wounds, Healing Word, Heal, Mass Cure Wounds |
| Immediate AoE | Templates, LOS, per-target `saving_throw` events |
| Persistent zones | Wall of Fire, Spirit Guardians, etc. — `global_effects`, turn-start + enter ticks; damage modifiers applied |
| Concentration | One active spell per caster; CON save on damage; cleanup |

## Stored effects — partial mechanical application

Examples: Bless/Bane (attacks & saves), Faerie Fire/Guiding Bolt (advantage vs target). **Stored only:** Greater Invisibility, Ray of Frost speed, Chill Touch anti-heal, many penalty dice. **Shield:** reaction +5 AC works; passive `ac_bonus` in `active_effects` unused.

## Special effects — Phase 1.3 Done

`multi_ray` (Eldritch Blast, Scorching Ray), `push` (Thunderwave), `teleport` (Misty Step), `sleep_hp_pool` (Sleep), Fog Cloud `aoe_condition_while_inside` + `heavily_obscured` registry. Shared `assign_bolt_targets` + optional `CastSpellAction.ray_targets` for `multi_ray` and Magic Missile `auto_hit` dart split. Engine: `backend/engine/spell_effects.py`; cast paths in `CastSpellAction.execute`.

**Exception:** Fog Cloud uses blinded-like `heavily_obscured` while inside zone — true cell vision / adv-dis cancel at fog edge → post-prototype `cap.map_environment` (P6). Per-ray EV target scoring → Phase **4.6** (`cap.ai_tradeoffs`).

**Still stub / xfail (Phase 4.2):** Witch Bolt (`ongoing_damage`), Chain Lightning, Harm max-HP, Irresistible Dance, Disintegrate, Sunbeam refire, **Wall of Ice** (`wall_barrier`).

## Control spells — conditions without full behavior

Save-based control applies conditions + concentration. Gaps: forced flee, Slow action economy, Web/Entangle movement, **Dominate Person** puppet (partial — charmed + SimpleAI override exists; full caster-team fight not complete).

## Not seeded (2024 PHB backlog)

Full name checklist: [[backlog/catalog-spells]]. Priority examples: Haste, Polymorph, Hex, smites, summons, Counterspell, Absorb Elements. Pure social/exploration → `OOS` in that catalog.

## Roadmap placement

Near-term: Phases **1–4**. Full combat catalogue is **prototype Phase 5** (systems 5.1–5.8, seeding 5.13) — in scope before Docker/infra. Engine blockers: [[backlog/engine-capabilities]].

## Related

- [[concepts/action-economy]] — cast spell as action/BA
- [[concepts/ai-and-targeting]] — `can_cast_spell_at`, AoE placement
- [[backlog/catalog-spells]]
- [[backlog/rules-coverage]]
- [[backlog/open-priorities]]
