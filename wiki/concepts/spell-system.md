---
type: concept
title: Spell system
description: Catalogue, engine paths, gaps, priorities
tags: [spells, magic, combat]
updated: 2026-07-08
sources: [todo.md]
---

# Spell system

Post PR #27 architecture. Entry: `_apply_spell` in `backend/engine/combat.py`. Targeting: [[entities/spell-targeting]]. Tactical planning: `backend/engine/ai/planner.py`.

## Scale

- **75 spells** seeded in `backend/seed.py`
- Tests: `test_spells_coverage.py` (parametrized), `test_spells_engine.py`, `test_spell_targeting.py`, `test_persistent_zones.py`

## Implemented end-to-end

| Category | Notes |
|----------|-------|
| Attack + damage | Rolls, saves, half-on-save, crit/fumble, damage breakdown in logs |
| Healing | Cure Wounds, Healing Word, Heal, Mass Cure Wounds |
| Immediate AoE | Templates, LOS, per-target `saving_throw` events |
| Persistent zones | Wall of Fire, Spirit Guardians, etc. — `global_effects`, turn-start + enter ticks |
| Concentration | One active spell per caster; CON save on damage; cleanup |

## Stored effects — partial mechanical application

Examples: Bless/Bane (attacks & saves), Faerie Fire/Guiding Bolt (advantage vs target). **Stored only:** Greater Invisibility, Ray of Frost speed, Chill Touch anti-heal, many penalty dice. **Shield:** reaction +5 AC works; passive `ac_bonus` in `active_effects` unused.

## Special effects — stub / xfail (12 tests)

Magic Missile (`auto_hit`), Misty Step (`teleport`), Thunderwave (`push`), Witch Bolt (`ongoing_damage`), Sleep (`sleep_hp_pool`), Chain Lightning, Harm max-HP, Irresistible Dance, Disintegrate, Sunbeam refire, **Wall of Ice** (`wall_barrier` — no movement block).

## Control spells — conditions without full behavior

Save-based control applies conditions + concentration. Gaps: forced flee, Slow action economy, Web/Entangle movement, **Dominate Person** puppet (partial — charmed + SimpleAI override exists; full caster-team fight not complete).

## Not seeded (2024 PHB backlog)

Haste, Polymorph, Hex, smites, summons, Counterspell, Absorb Elements, etc. — see `todo.md` **Spell system backlog — 2024 PHB exclusions**.

## Suggested next priorities (from todo)

1. P2 conditions — global save/movement/action effects for stored conditions
2. Special effects — Magic Missile, Misty Step, Thunderwave, `multi_ray`
3. Shield `ac_bonus` during AC window
4. Dominate Person controlled-ally AI
5. Wall of Ice `wall_barrier`
6. Haste / Polymorph (large)

## Related

- [[concepts/action-economy]] — cast spell as action/BA
- [[concepts/ai-and-targeting]] — `can_cast_spell_at`, AoE placement
- [[backlog/open-priorities#Spells]]
