import type { CombatEvent } from '../../api/types';
import { shouldApplyReplayEvent } from './replayCreatureStats';

/** Events on this turn in combat-log order (same order as run.events). */
export function getTurnEvents(
  events: CombatEvent[],
  displayRound: number,
  displayTurn: number | null,
): CombatEvent[] {
  if (displayTurn == null) return [];
  return events.filter(
    (e) => e.round_number === displayRound && e.turn_order === displayTurn,
  );
}

const MOVEMENT_PHASE_TYPES = new Set(['move', 'opportunity_attack']);

export function isMovementPhaseEvent(evt: CombatEvent): boolean {
  return MOVEMENT_PHASE_TYPES.has(evt.event_type);
}

/** Index after the contiguous movement/OA block starting at startIdx. */
export function movementBlockEndIndex(turnEvents: CombatEvent[], startIdx: number): number {
  let i = startIdx;
  while (i < turnEvents.length && isMovementPhaseEvent(turnEvents[i])) {
    i++;
  }
  return i;
}

const ATTACK_ANIM_TYPES = new Set(['attack', 'spell_cast', 'bonus_action', 'hide']);

export function isStealthCheckEvent(evt: CombatEvent): boolean {
  if (evt.event_type === 'hide') return true;
  if (evt.details?.skill === 'stealth') return true;
  return evt.details?.stealth_roll != null;
}

export function formatD20RollLabel(modifier: number, total: number): string {
  const bonusStr = modifier >= 0 ? `+ ${modifier}` : `- ${Math.abs(modifier)}`;
  return `1d20 ${bonusStr} = ${total}`;
}

export function needsAttackAnimation(evt: CombatEvent): boolean {
  if (evt.event_type === 'attack' || evt.event_type === 'opportunity_attack') return true;
  if (evt.event_type === 'hide') return true;
  if (evt.event_type === 'spell_cast') {
    if (evt.details?.blocked) return false;
    return true;
  }
  if (evt.event_type === 'bonus_action') {
    if (isStealthCheckEvent(evt)) return true;
    if (evt.details?.roll != null && evt.details?.total != null) return true;
    return false;
  }
  return ATTACK_ANIM_TYPES.has(evt.event_type);
}

const INSTANT_LOG_TYPES = new Set([
  'turn_start',
  'death',
  'zone_created',
  'zone_removed',
  'concentration_break',
  'saving_throw',
  'aoe_damage',
]);

export function needsBriefPause(evt: CombatEvent): boolean {
  if (INSTANT_LOG_TYPES.has(evt.event_type)) return false;
  if (needsAttackAnimation(evt)) return false;
  if (isMovementPhaseEvent(evt)) return false;
  return true;
}

/** Combat log entries visible at the current scrub position. */
export function filterVisibleLogEvents(
  events: CombatEvent[],
  displayRound: number,
  displayTurn: number | null,
  turnReplaySettled: boolean,
  revealedUpToEventId: number,
): CombatEvent[] {
  return events.filter((e) => {
    if (displayRound === -1) return true;
    if (e.round_number === -1) return false;
    if (e.round_number < displayRound) return true;
    if (e.round_number > displayRound) return false;
    if (e.turn_order == null) return true;
    if (displayTurn != null && e.turn_order < displayTurn) return true;
    if (displayTurn != null && e.turn_order === displayTurn) {
      return turnReplaySettled || e.id <= revealedUpToEventId;
    }
    return false;
  });
}

/** Whether a canvas turn-replay effect re-run should redraw without restarting. */
export function getTurnReplaySkipAction(
  animTurnKey: string | null,
  turnReplaySettled: boolean,
): 'restart' | 'redraw_idle' {
  if (animTurnKey != null && turnReplaySettled) return 'redraw_idle';
  return 'restart';
}

/** Whether a current-turn event should apply to replay state during sequential playback. */
export function shouldApplyCurrentTurnEvent(
  evt: CombatEvent,
  displayRound: number,
  displayTurn: number | null,
  turnReplaySettled: boolean,
  revealedUpToEventId: number,
): boolean {
  if (turnReplaySettled) {
    return shouldApplyReplayEvent(evt, displayRound, displayTurn, true);
  }
  if (evt.round_number !== displayRound || evt.turn_order !== displayTurn) {
    return shouldApplyReplayEvent(evt, displayRound, displayTurn, false);
  }
  return evt.id <= revealedUpToEventId;
}
