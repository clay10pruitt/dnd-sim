---
type: concept
title: Combat replay pipeline
description: How CombatView folds events into UI and animation
tags: [replay, frontend, combat]
updated: 2026-07-08
sources: [replayState.ts, turnReplaySequence.ts, CombatView.tsx]
---

# Combat replay pipeline

Backend returns a complete `CombatRun`. Frontend **replays** it — never calls a step API.

## Module responsibilities

| Module | Role |
|--------|------|
| `replayState.ts` | **Central fold** — events → positions, creature state, zones, dead |
| `replayCreatureStats.ts` | HP/AC selectors; deferred death; damage drain animation |
| `replayCreatureState.ts` | Full state map; `getResourceRows`; `formatEventDescription` |
| `turnReplaySequence.ts` | Within-turn animation order; log visibility; cast visuals |
| `preparedSpells.ts` | Resolve PC `spell_list` for creature card |
| `deathSavePipLabels.ts` / `DeathSavePips.tsx` | Save tracker UI |

## Scrubber semantics

- `viewRound` / `viewTurn` — user-selected position (null = auto-first)
- `displayRound` / `displayTurn` — derived ceiling for replay fold
- Round `0` = Init; `-1` = End (`combat_end`)
- Prev/Next walks turns within round, then across rounds

## Two replay modes

| Mode | When | Behavior |
|------|------|----------|
| **Settled** | `turnReplaySettled === true` | Full turn applied to fold |
| **Animating** | Mid-turn playback | Partial fold via `currentTurnUpToEventId`; log gated by `revealedUpToEventId` |

## Turn animation sequence (`turnReplaySequence.ts`)

```
getTurnEvents(round, turn)
  → movement block (move + opportunity_attack interrupts)
  → death_save overlay
  → attack / spell_cast / hide
  → brief pause (use_feature, dodge, …)
  → markTurnSettled
```

- Movement: Catmull-Rom spline ~600ms; OA lunges mid-path
- Attack labels linger ~3s after hit frame
- Deferred death: skull/opacity at hit frame, not event time (`collectDeferredDeathIds`)

## Zone replay

- `zone_created` / `zone_removed` in `replayState` zones channel
- Aura zones (`is_aura`, e.g. Spirit Guardians): `resolveZoneCells` follows caster position via Chebyshev sphere (matches backend)
- `revealUpToEventIdFor` extends reveal through post-`spell_cast` `zone_created` so overlay doesn't flicker mid-turn

## HP display rules

- Sidebar/card HP at **turn entry** until `turnReplaySettled` (not end-of-turn scrub)
- Token HP bar drains during attack animation (`damageDrainFraction`)
- Unconscious (0 HP, no `death` event) ≠ dead — shows save pips

## Canvas vs React

`CombatView.tsx` canvas `useEffect` reads refs synced in `useLayoutEffect`. Zoom (50–200%) redraws via `cellSizeRef` without restarting turn animation (`getTurnReplayEffectAction`).

## Related

- [[concepts/event-schema]]
- [[concepts/frontend-architecture]]
- [[concepts/frontend-replay]]
