---
type: concept
title: Frontend replay
description: CombatView scrubber, animations, HP and zones
tags: [frontend, replay, ui]
updated: 2026-07-13
---

# Frontend replay

Primary UI: `frontend/src/components/CombatView/CombatView.tsx`.

## Model

No live combat — UI replays precomputed `run.events` by round/turn. State helpers:

- `replayCreatureStats.ts` — HP from combat events
- `replayState.ts` — zones, animation pipeline
- `turnReplaySequence.ts` — turn ordering

The sidebar combat log (`filterVisibleLogEvents`) and the canvas share the same scrub/animation cursor. Event text and `details` must stay honest with what the map shows — [[concepts/coupling-and-invariants]].

## Implemented UX

- Move (600ms spline), attack/save animations, initiative floating labels
- **Monster save actions** (`use_feature` + `grants: monster_save`): caster ranged pulse, feature name label, target save roll + damage labels (bundled `saving_throw`; turn stays on caster)
- Zoom 50–200% (redraw without restarting anims)
- Queued floating labels (stack above prior popups)
- OA interrupts movement (attacker lunge → mover damage mid-path)
- Deferred death on token; turn-start HP sync; post-move position hold
- Spell slot replay via `resource_delta` on `spell_cast`
- Persistent AoE overlay (`zone_created` / `zone_removed`); concentration log order fixed
- Death save pips (initiative + creature card); unconscious vs dead
- Creature card docked beside map; initiative hover shows resources/prepared spells
- **Condition effect chips** above tokens (`conditionChips.ts`): replayed `conditions` at scrub position; gray/amber compact pills stacked vertically; hidden/unconscious omitted on canvas; draw order tokens → chips → floating roll labels

## Log-only on canvas

Most bonus actions and non-save `use_feature` (Cunning Action Hide, Channel Divinity, Grapple, etc.) — movement + attack/save/OA + monster-save animated.

## Open (P5)

- Weapon attack floating labels polish
- Bonus-action / feature canvas animations (non-save features)
- Run history UI (`initialRunId` unused)
- PC spell editor flags for Tactical AI
- Initiative tracker tie order — list must match combat turn order when totals tie (todo **6.7**)
- Shortbow preset bug (`ranged` string vs boolean)
- Encounter overlap validation; map editor move/resize
- Legacy difficulty display cleanup

## Related

- [[concepts/combat-model]] — event types
- [[concepts/coupling-and-invariants]] — log ↔ canvas honesty
- [[backlog/open-priorities]]
