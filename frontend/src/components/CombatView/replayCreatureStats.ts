import type { CombatEvent, CombatRun } from '../../api/types';
import {
  replayState,
  type CreatureStats,
  type ReplayOptions,
} from './replayState';

export type { CreatureStats, ReplayOptions } from './replayState';
export { shouldApplyReplayEvent } from './replayState';

/** HP/AC per creature at the scrub position — a thin selector over `replayState`. */
export function replayCreatureStats(
  run: CombatRun | undefined,
  displayRound: number,
  displayTurn: number | null,
  options: ReplayOptions = {},
): Map<number, CreatureStats> {
  const stats = new Map<number, CreatureStats>();
  const { creatures } = replayState(run, displayRound, displayTurn, options);
  for (const [id, st] of creatures) stats.set(id, st.hp);
  return stats;
}

/** Placement IDs that have a `death` event applied at the scrub position. */
export function replayDeadPlacementIds(
  run: CombatRun | undefined,
  displayRound: number,
  displayTurn: number | null,
  options: ReplayOptions = {},
): Set<number> {
  return replayState(run, displayRound, displayTurn, options).dead;
}

/** Active persistent AoE zones at the scrub position. */
export function replayZones(
  run: CombatRun | undefined,
  displayRound: number,
  displayTurn: number | null,
  options: ReplayOptions = {},
  zoneOptions?: ReplayOptions,
) {
  return replayState(run, displayRound, displayTurn, options, zoneOptions).zones;
}

export function hpBarColor(ratio: number): string {
  if (ratio > 0.5) return 'bg-green-500';
  if (ratio > 0.25) return 'bg-yellow-500';
  return 'bg-red-500';
}

/** Normalized attack-phase time when damage labels and HP drain begin. */
export const ATTACK_HIT_FRAME_T = 0.25;

const easeInOut = (t: number) => (t < 0.5 ? 2 * t * t : -1 + (4 - 2 * t) * t);

/** 0 before the hit frame, then 0–1 eased progress through the remainder of the attack phase. */
export function damageDrainFraction(phaseT: number): number {
  if (phaseT <= ATTACK_HIT_FRAME_T) return 0;
  return easeInOut((phaseT - ATTACK_HIT_FRAME_T) / (1 - ATTACK_HIT_FRAME_T));
}

const DAMAGE_EVENT_TYPES = new Set([
  'attack',
  'opportunity_attack',
  'bonus_action',
  'spell_cast',
]);

/** Per-placement killing event id for deaths deferred until that event's hit frame. */
export function collectDeferredDeathEventIds(
  events: CombatEvent[],
  displayRound: number,
  displayTurn: number | null,
): Map<number, number> {
  const byPlacement = new Map<number, number>();
  if (displayTurn == null) return byPlacement;

  const turnEvents = events.filter(
    (e) => e.round_number === displayRound && e.turn_order === displayTurn,
  );

  for (const evt of turnEvents) {
    if (
      DAMAGE_EVENT_TYPES.has(evt.event_type) &&
      evt.details?.subject_dead === true &&
      evt.details?.subject_id != null
    ) {
      byPlacement.set(evt.details.subject_id, evt.id);
    }

    if (Array.isArray(evt.details?.results)) {
      for (const r of evt.details.results) {
        if (r.subject_dead && r.subject_id != null && !byPlacement.has(r.subject_id)) {
          byPlacement.set(r.subject_id, evt.id);
        }
      }
    }
  }

  for (const evt of turnEvents) {
    if (
      evt.event_type === 'saving_throw' &&
      evt.actor_id != null &&
      evt.details?.subject_dead === true
    ) {
      byPlacement.set(evt.actor_id, evt.id);
    }
  }

  for (const evt of turnEvents) {
    if (evt.event_type !== 'death' || evt.details?.subject_id == null) continue;
    const victimId = evt.details.subject_id;
    if (byPlacement.has(victimId)) continue;

    const idx = turnEvents.findIndex((e) => e.id === evt.id);
    for (let i = idx - 1; i >= 0; i--) {
      const prev = turnEvents[i];
      if (prev.event_type === 'saving_throw' && prev.actor_id === victimId) {
        byPlacement.set(victimId, prev.id);
        break;
      }
      if (DAMAGE_EVENT_TYPES.has(prev.event_type) && prev.details?.subject_id === victimId) {
        byPlacement.set(victimId, prev.id);
        break;
      }
    }
    if (!byPlacement.has(victimId)) {
      byPlacement.set(victimId, evt.id);
    }
  }

  return byPlacement;
}

/** Placement IDs that die on this turn — defer map death until the killing moment animates. */
export function collectDeferredDeathIds(
  events: CombatEvent[],
  displayRound: number,
  displayTurn: number | null,
): Set<number> {
  return new Set(collectDeferredDeathEventIds(events, displayRound, displayTurn).keys());
}

export function saveStaggerPhaseT(
  saveIndex: number,
  saveCount: number,
  phaseT: number,
  staggerMs: number,
  attackDurationMs: number,
): number {
  const staggerFrac =
    saveIndex > 0 && saveCount > 1
      ? (saveIndex / (saveCount - 1)) * (staggerMs / attackDurationMs)
      : 0;
  const remaining = Math.max(0.001, 1 - staggerFrac);
  return Math.min(1, (phaseT - staggerFrac) / remaining);
}

export type DeferredDeathVisibilityContext = {
  turnReplaySettled: boolean;
  revealedUpToEventId: number;
  phaseKind: string;
  phaseT: number;
  attackEventId?: number;
  saveEvents?: CombatEvent[];
  spellTargetResults?: { subject_id: number; subject_dead?: boolean }[];
  overlayTargetId?: number | null;
  overlayTargetDead?: boolean;
  labelStaggerMs: number;
  attackDurationMs: number;
};

/** Whether a deferred death visual (opacity, skull) should show at the current replay frame. */
export function isDeferredDeathVisible(
  placementId: number,
  killingEventId: number,
  ctx: DeferredDeathVisibilityContext,
): boolean {
  if (ctx.turnReplaySettled) return true;

  if (ctx.phaseKind === 'attacking') {
    if (ctx.saveEvents && ctx.saveEvents.length > 0 && ctx.attackEventId != null) {
      const saveIdx = ctx.saveEvents.findIndex(
        (e) => e.id === killingEventId && e.actor_id === placementId,
      );
      if (saveIdx >= 0) {
        const localT = saveStaggerPhaseT(
          saveIdx,
          ctx.saveEvents.length,
          ctx.phaseT,
          ctx.labelStaggerMs,
          ctx.attackDurationMs,
        );
        return damageDrainFraction(localT) > 0;
      }
    }

    if (ctx.attackEventId === killingEventId) {
      if (ctx.overlayTargetId === placementId && ctx.overlayTargetDead) {
        return damageDrainFraction(ctx.phaseT) > 0;
      }
      const embeddedKill = ctx.spellTargetResults?.some(
        (r) => r.subject_id === placementId && r.subject_dead,
      );
      if (embeddedKill) {
        return damageDrainFraction(ctx.phaseT) > 0;
      }
    }
  }

  return ctx.revealedUpToEventId >= killingEventId;
}

/** Sum hit damage applied to a target on this turn before a specific event id. */
export function sumTurnDamageBeforeEvent(
  events: CombatEvent[],
  displayRound: number,
  displayTurn: number | null,
  targetId: number,
  beforeEventId: number,
): number {
  if (displayTurn == null) return 0;

  let total = 0;
  for (const evt of events) {
    if (evt.round_number !== displayRound || evt.turn_order !== displayTurn) continue;
    if (evt.id >= beforeEventId) break;

    if (
      DAMAGE_EVENT_TYPES.has(evt.event_type) &&
      evt.details?.subject_id === targetId &&
      evt.details?.hit === true
    ) {
      total += (evt.details.damage as number | undefined) ?? 0;
    }

    if (Array.isArray(evt.details?.results)) {
      for (const r of evt.details.results) {
        if (r.subject_id === targetId && r.damage && r.damage > 0) {
          total += r.damage;
        }
      }
    }

    if (evt.event_type === 'saving_throw' && evt.actor_id === targetId) {
      total += (evt.details?.damage as number | undefined) ?? 0;
    }
  }

  return total;
}
