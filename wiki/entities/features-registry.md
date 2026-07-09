---
type: entity
title: Features registry
description: Class feature scaling, pools, and Action dispatch wiring
tags: [features, class-features]
updated: 2026-07-08
sources: [features/]
---

# Features registry

**Path:** `backend/engine/features/`

## Modules

| File | Role |
|------|------|
| `registry.py` | Dispatch: `max_uses`, `init_pools`, `build_feature_limits`, `extra_attacks_for`, feature → Action class name |
| `passives.py` | Level tables: Extra Attack, Sneak Attack dice, Channel Divinity uses, Ki pool |
| `scaling.py` | `pc_level(actor)` helpers |

## Init flow

`combat_helpers.init_creature_resources` → `registry.init_pools`:

- Lay on Hands HP pool
- Ki points (`point_pools["Ki"]`)
- Bardic Inspiration dice (`inspiration_pool`)
- `feature_limits` snapshot on `CreatureState`

## AI integration

`engine/ai/class_features.py`:

- `feature_to_action()` — maps seed feature dicts to Action classes
- `suggest_class_features(actor, state, mode, phase)` — phased: `self_heal`, `pre_engage`, `bonus`, `action`
- `integrate_action_surge()` — inserts attacks after first Extra Attack batch

Uses `registry.max_uses` for availability.

## Pattern

- **Scaling** in `passives.py` (stateless tables)
- **Consumption** in Action classes (`UseFeatureAction`, bonus actions)
- **Registry** wires at creature init; avoids circular imports via lazy imports to `actions.feature`

## Tests

`test_feature_scaling.py`, `test_resource_features.py`, `test_class_features.py`, `test_seed_class_scaling.py`

## Related

- [[concepts/action-economy]]
- [[concepts/ai-and-targeting]]
- [[entities/action-hierarchy]]
