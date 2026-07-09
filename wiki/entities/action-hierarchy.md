---
type: entity
title: Action hierarchy
description: backend/engine/actions/ — Action ABC and execute flow
tags: [actions, refactor]
updated: 2026-07-08
sources: [actions/]
---

# Action hierarchy

**Path:** `backend/engine/actions/`

Refactor (Jun 2026): `_execute_turn` is dispatch-free; AI returns `list[Action]`.

## Protocol (`base.py`)

```python
@dataclass
class ActionContext:
    run, state, actor, round_num, turn_pos, runner
    def log(event_type, description, details, ...)  # → runner._log_event

class Action(ABC):
    def execute(self, ctx: ActionContext) -> None: ...
    @classmethod
    def from_dict(cls, d: dict) -> Action: ...  # legacy / tests
```

## Factory (`__init__.py`)

`action_from_dict` maps `{"type": ...}` → concrete class. Unknown → `SkipAction`.

## Action catalogue

| Module | Classes | Economy |
|--------|---------|---------|
| `move.py` | `MoveAction` | Movement; OAs + zone enter |
| `attack.py` | `AttackAction` | Action; Extra Attack budget |
| `spell.py` | `CastSpellAction` | Action or BA (`is_bonus_action`) |
| `standard.py` | Reckless, Dodge, Dash, Disengage, Grapple, Shove, Hide, Search, Skip | Mostly action |
| `bonus.py` | OffHand, DisengageBA, CunningAction, MartialArts, SecondWind, LayOnHands, Ki suite, HuntersMark, GenericBonus | `bonus_action_used` guard |
| `feature.py` | ActionSurge, TurnUndead, PreserveLife, Rage, BardicInspiration, SacredWeapon, Indomitable, StunningStrike, … | `class_feature_uses` |

## execute() pattern

1. **Guard** — economy flags, range, LOS
2. **Resolve** — via `ctx.runner` private methods or shared helpers
3. **Log** — `ctx.log()` with `events.subject_state` / `actor_state` fragments
4. **Set flags** — `action_used`, `bonus_action_used`, etc.

`UseFeatureAction`: increment `class_feature_uses` before `_apply()`.

## AI output

| AI | Returns |
|----|---------|
| SimpleAI | Forced flee → heal features → spell → move → attacks → Action Surge → TWF/bonus → disengage BA |
| TacticalAI | Flee → heal → Rage → heal spells → control AoE → threat target → planner intent → damage spells → features → move+attack → bonus |

Class features via `class_features.suggest_class_features` + `feature_to_action`.

## Coupling

Actions call many `CombatRunner` private methods — runner is the shared service layer. Spell logic still largely on runner, not `CastSpellAction`.

## Tests

`test_action_economy.py`, `test_class_features.py`, `test_execute_turn.py` (42 integration tests)

## Related

- [[entities/combat-runner]]
- [[entities/features-registry]]
- [[concepts/action-economy]]
- [[concepts/ai-and-targeting]]
