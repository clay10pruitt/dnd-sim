import { describe, expect, it } from 'vitest';
import type { CombatEvent } from '../../api/types';
import {
  filterVisibleLogEvents,
  getTurnEvents,
  getTurnReplaySkipAction,
  movementBlockEndIndex,
  needsAttackAnimation,
  needsBriefPause,
} from './turnReplaySequence';

function evt(
  id: number,
  round: number,
  turn: number | null,
  type: string,
): CombatEvent {
  return {
    id,
    round_number: round,
    turn_order: turn,
    event_type: type,
    description: '',
    details: {},
  } as CombatEvent;
}

describe('getTurnEvents', () => {
  it('returns events for the requested turn in order', () => {
    const events = [
      evt(1, 1, 4, 'attack'),
      evt(2, 1, 5, 'attack'),
      evt(3, 1, 5, 'use_feature'),
      evt(4, 1, 5, 'attack'),
    ];
    expect(getTurnEvents(events, 1, 5).map((e) => e.id)).toEqual([2, 3, 4]);
  });
});

describe('filterVisibleLogEvents', () => {
  const events = [
    evt(1, 1, 4, 'attack'),
    evt(2, 1, 5, 'attack'),
    evt(3, 1, 5, 'use_feature'),
    evt(4, 1, 5, 'attack'),
    evt(5, 1, 6, 'attack'),
  ];

  it('shows prior turns fully and gates the current turn by reveal progress', () => {
    expect(filterVisibleLogEvents(events, 1, 5, false, -1).map((e) => e.id)).toEqual([1]);
    expect(filterVisibleLogEvents(events, 1, 5, false, 2).map((e) => e.id)).toEqual([1, 2]);
    expect(filterVisibleLogEvents(events, 1, 5, false, 3).map((e) => e.id)).toEqual([1, 2, 3]);
    expect(filterVisibleLogEvents(events, 1, 5, true, -1).map((e) => e.id)).toEqual([
      1, 2, 3, 4,
    ]);
  });
});

describe('movementBlockEndIndex', () => {
  it('groups contiguous move and opportunity_attack events', () => {
    const turnEvents = [
      evt(1, 1, 1, 'opportunity_attack'),
      evt(2, 1, 1, 'move'),
      evt(3, 1, 1, 'attack'),
    ];
    expect(movementBlockEndIndex(turnEvents, 0)).toBe(2);
  });
});

describe('getTurnReplaySkipAction', () => {
  it('redraws idle once settled instead of restarting', () => {
    expect(getTurnReplaySkipAction('1:5', true)).toBe('redraw_idle');
  });

  it('restarts while the turn is still animating', () => {
    expect(getTurnReplaySkipAction('1:5', false)).toBe('restart');
    expect(getTurnReplaySkipAction(null, false)).toBe('restart');
  });
});

describe('event animation classification', () => {
  it('treats attacks and features differently', () => {
    expect(needsAttackAnimation(evt(1, 1, 1, 'attack'))).toBe(true);
    expect(needsAttackAnimation(evt(2, 1, 1, 'use_feature'))).toBe(false);
    expect(needsBriefPause(evt(2, 1, 1, 'use_feature'))).toBe(true);
    expect(needsBriefPause(evt(3, 1, 1, 'death'))).toBe(false);
  });
});
