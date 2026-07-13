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

export type DeathSaveOverlay = {
  actorId: number;
  roll: number;
  outcome: string;
};

export function needsDeathSaveAnimation(evt: CombatEvent): boolean {
  return evt.event_type === 'death_save' && evt.details?.roll != null;
}

export function deathSaveOverlayFromEvent(evt: CombatEvent): DeathSaveOverlay | null {
  if (!needsDeathSaveAnimation(evt) || evt.actor_id == null) return null;
  return {
    actorId: evt.actor_id,
    roll: evt.details!.roll as number,
    outcome: (evt.details?.outcome as string | undefined) ?? 'failure',
  };
}

const DEATH_SAVE_OUTCOME_LABELS: Record<string, string> = {
  critical_success: 'CRITICAL SUCCESS',
  success: 'SUCCESS',
  failure: 'FAIL',
  critical_failure: 'CRITICAL FAIL',
  stable: 'STABLE',
  died: 'DIED',
};

export function formatDeathSaveLabel(roll: number, outcome: string): string {
  const label = DEATH_SAVE_OUTCOME_LABELS[outcome] ?? outcome.toUpperCase();
  return `Death Save ${roll} — ${label}`;
}

export function deathSaveLabelColor(outcome: string): string {
  switch (outcome) {
    case 'critical_success':
      return '#fbbf24';
    case 'success':
      return '#86efac';
    case 'stable':
      return '#2dd4bf';
    case 'critical_failure':
    case 'died':
      return '#ef4444';
    case 'failure':
    default:
      return '#fca5a5';
  }
}

export function deathSaveLabelBold(outcome: string): boolean {
  return (
    outcome === 'critical_success' ||
    outcome === 'critical_failure' ||
    outcome === 'died'
  );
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
  if (needsDeathSaveAnimation(evt)) return false;
  if (needsMonsterSaveAnimation(evt)) return false;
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

export type TurnReplayControllerState = {
  turnKey: string | null;
  inProgress: boolean;
};

export type TurnReplayEffectAction = 'start' | 'redraw_idle' | 'sync_only';

/** Decide whether the canvas effect should start, sync, or idle-redraw turn replay. */
export function getTurnReplayEffectAction(
  animTurnKey: string | null,
  turnReplaySettled: boolean,
  controller: TurnReplayControllerState,
): TurnReplayEffectAction {
  if (animTurnKey == null) return 'sync_only';
  if (controller.inProgress && controller.turnKey === animTurnKey) return 'sync_only';
  if (turnReplaySettled && controller.turnKey === animTurnKey) return 'redraw_idle';
  return 'start';
}

/** @deprecated use getTurnReplayEffectAction */
export function getTurnReplaySkipAction(
  animTurnKey: string | null,
  turnReplaySettled: boolean,
): 'restart' | 'redraw_idle' {
  if (animTurnKey != null && turnReplaySettled) return 'redraw_idle';
  return 'restart';
}

export type SpellTargetResult = {
  subject_id: number;
  save_roll?: number;
  dc?: number;
  saved?: boolean;
  damage?: number;
  healing?: number;
  subject_dead?: boolean;
};

export type CastVisualContext = {
  isSpell: boolean;
  spellKind: string;
  aoeAffectedCells: [number, number][];
  aoeOrigin?: [number, number];
  spellDamageType: string;
  saveEvents: CombatEvent[];
  saveSequenceMs: number;
  spellTargetResults: SpellTargetResult[];
  saveRoll: number | null;
  saveDc: number | null;
  saveSucceeded: boolean;
  saveAbility: string;
  combatTargetId: number | null;
  combatDamage: number;
  combatHealing: number;
  /** Monster save `use_feature` name (Enthralling Panache, Dreadful Glare, …). */
  featureName?: string;
};

export function isMonsterSaveFeatureEvent(evt: CombatEvent): boolean {
  return evt.event_type === 'use_feature' && evt.details?.grants === 'monster_save';
}

/** `saving_throw` immediately following a monster-save `use_feature`, if any. */
export function getMonsterSaveEventForFeature(
  turnEvents: CombatEvent[],
  featureIndex: number,
): CombatEvent | null {
  const next = turnEvents[featureIndex + 1];
  return next?.event_type === 'saving_throw' ? next : null;
}

export function needsMonsterSaveAnimation(evt: CombatEvent): boolean {
  return isMonsterSaveFeatureEvent(evt);
}

export function buildMonsterSaveVisualContext(
  featureEvt: CombatEvent,
  saveEvt: CombatEvent | null,
  labelStaggerMs: number,
  labelLingerMs: number,
): CastVisualContext | null {
  if (!isMonsterSaveFeatureEvent(featureEvt)) return null;
  const saveEvents = saveEvt ? [saveEvt] : [];
  const saveSequenceMs =
    saveEvents.length > 1
      ? labelStaggerMs * (saveEvents.length - 1) + labelLingerMs
      : labelLingerMs;
  return {
    isSpell: false,
    spellKind: 'save',
    aoeAffectedCells: [],
    spellDamageType: (saveEvt?.details?.damage_type as string | undefined) ?? '',
    saveEvents,
    saveSequenceMs,
    spellTargetResults: [],
    saveRoll: (saveEvt?.details?.save_roll as number | undefined) ?? null,
    saveDc: (saveEvt?.details?.dc as number | undefined) ?? null,
    saveSucceeded: (saveEvt?.details?.saved as boolean | undefined) ?? false,
    saveAbility: (saveEvt?.details?.save_ability as string | undefined) ?? '',
    combatTargetId: saveEvt?.actor_id ?? null,
    combatDamage: (saveEvt?.details?.damage as number | undefined) ?? 0,
    combatHealing: 0,
    featureName: (featureEvt.details?.feature as string | undefined) ?? 'Save',
  };
}

/** Saving throws logged immediately after a spell cast, before the next animated action. */
export function getSaveEventsForCast(turnEvents: CombatEvent[], castIndex: number): CombatEvent[] {
  const saves: CombatEvent[] = [];
  for (let i = castIndex + 1; i < turnEvents.length; i++) {
    const e = turnEvents[i];
    if (e.event_type === 'saving_throw') {
      saves.push(e);
    } else if (needsAttackAnimation(e) || isMovementPhaseEvent(e)) {
      break;
    }
  }
  return saves;
}

export function buildCastVisualContext(
  evt: CombatEvent,
  turnEvents: CombatEvent[],
  labelStaggerMs: number,
  labelLingerMs: number,
): CastVisualContext | null {
  if (evt.event_type !== 'spell_cast') return null;

  const castIndex = turnEvents.findIndex((e) => e.id === evt.id);
  const saveEvents = castIndex >= 0 ? getSaveEventsForCast(turnEvents, castIndex) : [];
  const saveSequenceMs =
    saveEvents.length > 1
      ? labelStaggerMs * (saveEvents.length - 1) + labelLingerMs
      : labelLingerMs;

  const spellKind = (evt.details?.spell_kind as string | undefined) ?? '';
  const combatTargetId = (evt.details?.subject_id as number | undefined) ?? null;
  const saveRoll = (evt.details?.save_roll as number | undefined) ?? null;
  const saveDc = (evt.details?.dc as number | undefined) ?? null;
  const saveSucceeded = (evt.details?.saved as boolean | undefined) ?? false;
  const saveAbility = (evt.details?.save_ability as string | undefined) ?? '';
  const combatDamage = (evt.details?.damage as number | undefined) ?? 0;
  const combatHealing = (evt.details?.healing as number | undefined) ?? 0;

  const rawResults = evt.details?.results;
  const spellTargetResults: SpellTargetResult[] = Array.isArray(rawResults)
    ? (rawResults as SpellTargetResult[])
    : combatTargetId != null && (saveRoll != null || combatDamage > 0 || combatHealing > 0)
      ? [
          {
            subject_id: combatTargetId,
            save_roll: saveRoll ?? undefined,
            dc: saveDc ?? undefined,
            saved: saveSucceeded,
            damage: combatDamage || undefined,
            healing: combatHealing || undefined,
            subject_dead: (evt.details?.subject_dead as boolean | undefined) ?? false,
          },
        ]
      : [];

  const aoeAffectedCells: [number, number][] = Array.isArray(evt.details?.affected_cells)
    ? (evt.details!.affected_cells as [number, number][])
    : [];

  return {
    isSpell: true,
    spellKind,
    aoeAffectedCells,
    aoeOrigin: evt.details?.aoe_origin as [number, number] | undefined,
    spellDamageType: (evt.details?.damage_type as string | undefined) ?? '',
    saveEvents,
    saveSequenceMs,
    spellTargetResults,
    saveRoll,
    saveDc,
    saveSucceeded,
    saveAbility,
    combatTargetId,
    combatDamage,
    combatHealing,
  };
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

/**
 * When revealing a spell_cast during turn replay, also reveal an immediately
 * following zone_created so the persistent overlay stays visible through the
 * cast animation (avoids gap after the temporary AoE flash).
 */
export function bundledZoneCreatedEventId(
  turnEvents: CombatEvent[],
  spellCastEvent: CombatEvent,
): number | null {
  if (spellCastEvent.event_type !== 'spell_cast') return null;
  const castIdx = turnEvents.findIndex((e) => e.id === spellCastEvent.id);
  if (castIdx < 0) return null;
  for (let i = castIdx + 1; i < turnEvents.length; i++) {
    const next = turnEvents[i];
    if (next.event_type === 'zone_created') return next.id;
    if (needsAttackAnimation(next) || isMovementPhaseEvent(next)) break;
  }
  return null;
}

/** Highest event id to reveal when processing evt during sequential replay. */
export function revealUpToEventIdFor(
  turnEvents: CombatEvent[],
  evt: CombatEvent,
  currentRevealedUpTo: number,
): number {
  let upTo = Math.max(currentRevealedUpTo, evt.id);
  const zoneId = bundledZoneCreatedEventId(turnEvents, evt);
  if (zoneId != null) upTo = Math.max(upTo, zoneId);
  return upTo;
}
