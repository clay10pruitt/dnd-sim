---
type: concept
title: Frontend replay
description: CombatView scrubber, animations, HP and zones
tags: [frontend, replay, ui]
updated: 2026-07-08
sources: [todo.md]
---

# Frontend replay

Primary UI: `frontend/src/components/CombatView/CombatView.tsx`.

## Model

No live combat — UI replays precomputed `run.events` by round/turn. State helpers:

- `replayCreatureStats.ts` — HP from combat events
- `replayState.ts` — zones, animation pipeline
- `turnReplaySequence.ts` — turn ordering

## Implemented UX

- Move (600ms spline), attack/save animations, initiative floating labels
- Zoom 50–200% (redraw without restarting anims)
- Queued floating labels (stack above prior popups)
- OA interrupts movement (attacker lunge → mover damage mid-path)
- Deferred death on token; turn-start HP sync; post-move position hold
- Spell slot replay via `resource_delta` on `spell_cast`
- Persistent AoE overlay (`zone_created` / `zone_removed`); concentration log order fixed
- Death save pips (initiative + creature card); unconscious vs dead
- Creature card docked beside map; initiative hover shows resources/prepared spells

## Log-only on canvas

Most bonus actions and `use_feature` (Cunning Action Hide, Channel Divinity, Grapple, etc.) — movement + attack/save/OA animated.

## Open (P5)

- Weapon attack floating labels polish
- Bonus-action / feature canvas animations
- Run history UI (`initialRunId` unused)
- PC spell editor flags for Tactical AI
- Shortbow preset bug (`ranged` string vs boolean)
- Encounter overlap validation; map editor move/resize
- Legacy difficulty display cleanup

## Related

- [[concepts/combat-model]] — event types
- [[backlog/open-priorities#P5 — Frontend / UX]]
