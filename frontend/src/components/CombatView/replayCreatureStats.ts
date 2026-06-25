import type { CombatEvent, CombatRun } from '../../api/types';

export type CreatureStats = {
  current: number;
  max: number;
  ac: number;
};

export type ReplayOptions = {
  /** When false, omit events on the current turn (turn-start snapshot). Default true. */
  includeCurrentTurn?: boolean;
  /** During sequential replay, apply only current-turn events with id <= this value. */
  currentTurnUpToEventId?: number;
};

/** Whether a replay event should be applied at the given scrub position. */
export function shouldApplyReplayEvent(
  evt: CombatEvent,
  displayRound: number,
  displayTurn: number | null,
  includeCurrentTurn = true,
  currentTurnUpToEventId?: number,
): boolean {
  if (displayRound !== -1) {
    if (evt.round_number === -1) return false;
    if (evt.round_number > displayRound) return false;
    if (
      evt.round_number === displayRound &&
      evt.turn_order != null &&
      displayTurn != null
    ) {
      if (evt.turn_order > displayTurn) return false;
      if (evt.turn_order === displayTurn) {
        if (currentTurnUpToEventId != null) {
          if (evt.id > currentTurnUpToEventId) return false;
        } else if (!includeCurrentTurn) {
          return false;
        }
      }
    }
  }
  return true;
}

function applyTargetHp(
  stats: Map<number, CreatureStats>,
  targetId: number,
  targetHp: number,
): void {
  const existing = stats.get(targetId);
  if (existing) {
    stats.set(targetId, { ...existing, current: targetHp });
  }
}

function replayEvents(
  events: CombatEvent[],
  stats: Map<number, CreatureStats>,
  displayRound: number,
  displayTurn: number | null,
  includeCurrentTurn: boolean,
  currentTurnUpToEventId?: number,
): void {
  for (const evt of events) {
    if (
      !shouldApplyReplayEvent(
        evt,
        displayRound,
        displayTurn,
        includeCurrentTurn,
        currentTurnUpToEventId,
      )
    ) {
      if (displayRound !== -1 && evt.round_number != null && evt.round_number > displayRound) {
        break;
      }
      continue;
    }

    if (
      (evt.event_type === 'attack' ||
        evt.event_type === 'spell_cast' ||
        evt.event_type === 'bonus_action' ||
        evt.event_type === 'opportunity_attack') &&
      evt.details?.target_id != null &&
      evt.details?.target_hp != null
    ) {
      applyTargetHp(
        stats,
        evt.details.target_id as number,
        evt.details.target_hp as number,
      );
    }

    if (evt.event_type === 'spell_cast' && Array.isArray(evt.details?.results)) {
      for (const r of evt.details.results as { target_id?: number; target_hp?: number }[]) {
        if (r.target_id != null && r.target_hp != null) {
          applyTargetHp(stats, r.target_id, r.target_hp);
        }
      }
    }

    if (
      evt.event_type === 'saving_throw' &&
      evt.actor_id != null &&
      evt.details?.target_hp != null
    ) {
      applyTargetHp(stats, evt.actor_id, evt.details.target_hp as number);
    }

    if (
      evt.event_type === 'aoe_damage' &&
      evt.actor_id != null &&
      evt.details?.target_hp != null
    ) {
      applyTargetHp(stats, evt.actor_id, evt.details.target_hp as number);
    }

    if (
      evt.event_type === 'death_save' &&
      evt.actor_id != null &&
      evt.details?.target_hp != null
    ) {
      applyTargetHp(stats, evt.actor_id, evt.details.target_hp as number);
    }
  }
}

export function replayCreatureStats(
  run: CombatRun | undefined,
  displayRound: number,
  displayTurn: number | null,
  options: ReplayOptions = {},
): Map<number, CreatureStats> {
  const stats = new Map<number, CreatureStats>();
  const includeCurrentTurn = options.includeCurrentTurn ?? true;
  const currentTurnUpToEventId = options.currentTurnUpToEventId;

  if (!run) return stats;

  if (run.initial_state?.creatures) {
    for (const c of run.initial_state.creatures as {
      id: number;
      current_hp: number;
      max_hp: number;
      ac: number;
    }[]) {
      stats.set(c.id, { current: c.current_hp, max: c.max_hp, ac: c.ac });
    }
  }

  replayEvents(
    run.events,
    stats,
    displayRound,
    displayTurn,
    includeCurrentTurn,
    currentTurnUpToEventId,
  );
  return stats;
}

/** Placement IDs that have a `death` event applied at the scrub position. */
export function replayDeadPlacementIds(
  run: CombatRun | undefined,
  displayRound: number,
  displayTurn: number | null,
  options: ReplayOptions = {},
): Set<number> {
  const dead = new Set<number>();
  if (!run?.events) return dead;
  const includeCurrentTurn = options.includeCurrentTurn ?? true;
  const currentTurnUpToEventId = options.currentTurnUpToEventId;
  for (const evt of run.events) {
    if (
      !shouldApplyReplayEvent(
        evt,
        displayRound,
        displayTurn,
        includeCurrentTurn,
        currentTurnUpToEventId,
      )
    ) {
      if (displayRound !== -1 && evt.round_number != null && evt.round_number > displayRound) {
        break;
      }
      continue;
    }
    if (evt.event_type === 'death' && evt.details?.victim_id != null) {
      dead.add(evt.details.victim_id as number);
    }
  }
  return dead;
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
      evt.details?.target_dead === true &&
      evt.details?.target_id != null
    ) {
      byPlacement.set(evt.details.target_id as number, evt.id);
    }

    if (evt.event_type === 'spell_cast' && Array.isArray(evt.details?.results)) {
      for (const r of evt.details.results as { target_id?: number; target_dead?: boolean }[]) {
        if (r.target_dead && r.target_id != null && !byPlacement.has(r.target_id)) {
          byPlacement.set(r.target_id, evt.id);
        }
      }
    }
  }

  for (const evt of turnEvents) {
    if (
      evt.event_type === 'saving_throw' &&
      evt.actor_id != null &&
      evt.details?.target_dead === true
    ) {
      byPlacement.set(evt.actor_id, evt.id);
    }
  }

  for (const evt of turnEvents) {
    if (evt.event_type !== 'death' || evt.details?.victim_id == null) continue;
    const victimId = evt.details.victim_id as number;
    if (byPlacement.has(victimId)) continue;

    const idx = turnEvents.findIndex((e) => e.id === evt.id);
    for (let i = idx - 1; i >= 0; i--) {
      const prev = turnEvents[i];
      if (prev.event_type === 'saving_throw' && prev.actor_id === victimId) {
        byPlacement.set(victimId, prev.id);
        break;
      }
      if (DAMAGE_EVENT_TYPES.has(prev.event_type) && prev.details?.target_id === victimId) {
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
  spellTargetResults?: { target_id: number; target_dead?: boolean }[];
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
        (r) => r.target_id === placementId && r.target_dead,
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
      evt.details?.target_id === targetId &&
      evt.details?.hit === true
    ) {
      total += (evt.details.damage as number | undefined) ?? 0;
    }

    if (evt.event_type === 'spell_cast' && Array.isArray(evt.details?.results)) {
      for (const r of evt.details.results as {
        target_id?: number;
        damage?: number;
      }[]) {
        if (r.target_id === targetId && r.damage && r.damage > 0) {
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
