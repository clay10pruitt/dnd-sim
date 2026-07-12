---
type: entity
title: CombatRunner
description: backend/engine/combat.py — batch combat orchestrator
tags: [combat, engine]
updated: 2026-07-08
sources: [combat.py, combat_damage.py]
---

# CombatRunner

**Path:** `backend/engine/combat.py` (~1940 lines)

Central orchestrator. Still owns most spell resolution, zones, concentration, reactions — actions delegate back via `ActionContext.runner`.

## Runtime types

### CreatureState (dataclass)

Per-placement combat actor. Key fields:

- `raw: Creature` ORM, `id` (placement), `team`, `position`
- Action economy: `movement_remaining`, `action_used`, `bonus_action_used`, `reaction_used`, `attacks_this_action`, `disengaged`
- Combat: HP, `conditions`, death save counters, `concentrating_on`, `active_effects`, `spell_slots`, pools
- AI: `target_id`, `last_attacker_id`, `ai_intent` (multi-turn spell pursuit)
- `speed = raw.speed // 5` (cells)

### CombatState

- `grid: GridMap`, `creatures: dict[id, CreatureState]`, `round_number`
- `global_effects` — persistent AoE zones
- `threat: ThreatLedger` — damage dealt + recent kills for [[concepts/ai-and-targeting]]
- `spells: dict[int, Spell]` — preloaded from creature spell lists

### ThreatLedger

Per-attacker damage map; kill list `(killer, victim, team, round)` for threat scoring.

## execute() loop

1. Load encounter → `GridMap.from_map_model()`
2. Build `CreatureState` per placement; suffix duplicate names (`A`, `B`, …)
3. Preload spells referenced in `spell_list`
4. Snapshot `initial_state` if null
5. Roll initiative → sorted order
6. Rounds 1..100 (`_MAX_ROUNDS`):
   - `_begin_turn` — reset action economy, tick transformations, clear Dodge, etc.
   - Death saves at turn start (`combat_damage.resolve_death_save`)
   - Zone ticks + condition turn-skip check
   - `_execute_turn`
   - Team wipe / single-team end checks
7. Log `combat_end`

## _execute_turn

```python
for action in ai.decide_turn():
    action.execute(ctx)
```

- Builds `ActionContext(run, state, actor, round, turn_pos, runner)`
- `_get_ai`: difficulty 1 → SimpleAI, 2 → TacticalAI
- **Dominate puppet:** charmed + dominated → force SimpleAI + temporary team swap on actor

## Major runner services (called by actions)

| Area | Methods |
|------|---------|
| Reactions | `_check_opportunity_attacks`, `_try_shield_reaction` |
| Spells | `_gather_spell_targets`, `_resolve_spell_on_target`, `_roll_save`, `_handle_special_effects` |
| Zones | `_zone_cell_set`, `_tick_active_effects`, `_check_zone_enter_on_move`, `_log_zone_*` |
| Concentration | `_try_concentration_break`, `_break_concentration` |
| Damage | `_deal_damage` → `combat_damage.apply_damage` |
| Class riders | Sneak Attack, Divine Smite, Hunter's Mark, Uncanny Dodge, Evasion, Deflect |
| Logging | `_log_event` → `CombatEvent` ORM row |

`SPELLCASTING_STATS`: class name → casting ability.

## Collaborators

| Module | Role |
|--------|------|
| `combat_damage.py` | HP, unconscious, death saves, healing |
| `combat_helpers.py` | Attack mode, TWF, unarmored defense, resist/vuln |
| `events.py` | `subject_state` / `actor_state` builders |
| `transformations.py` | Rage, Sacred Weapon, duration ticks |
| `conditions.py` | Registry hooks |
| `dice.py` | `SeededRoller` |

## Related

- [[entities/action-hierarchy]]
- [[concepts/combat-model]]
- [[concepts/event-schema]]
- [[entities/spell-targeting]]
