import { describe, expect, it } from 'vitest';
import type { CombatEvent, CombatRun } from '../../api/types';
import {
  collectDeferredDeathIds,
  damageDrainFraction,
  replayCreatureStats,
  shouldApplyReplayEvent,
  sumTurnDamageBeforeEvent,
  ATTACK_HIT_FRAME_T,
} from './replayCreatureStats';

function evt(
  id: number,
  round: number,
  turn: number | null,
  type: string,
  details: Record<string, unknown> = {},
  actorId?: number,
): CombatEvent {
  return {
    id,
    round_number: round,
    turn_order: turn,
    event_type: type,
    description: '',
    details,
    actor_id: actorId ?? (details.actor_id as number | undefined),
  } as CombatEvent;
}

describe('shouldApplyReplayEvent', () => {
  it('omits current-turn events when includeCurrentTurn is false', () => {
    const e = evt(1, 1, 5, 'attack');
    expect(shouldApplyReplayEvent(e, 1, 5, false)).toBe(false);
    expect(shouldApplyReplayEvent(e, 1, 5, true)).toBe(true);
  });

  it('includes prior turns and excludes future turns', () => {
    expect(shouldApplyReplayEvent(evt(1, 1, 4, 'attack'), 1, 5, false)).toBe(true);
    expect(shouldApplyReplayEvent(evt(2, 1, 6, 'attack'), 1, 5, false)).toBe(false);
  });

  it('applies partial current turn when currentTurnUpToEventId is set', () => {
    const early = evt(10, 1, 5, 'attack');
    const late = evt(11, 1, 5, 'attack');
    expect(shouldApplyReplayEvent(early, 1, 5, false, 10)).toBe(true);
    expect(shouldApplyReplayEvent(late, 1, 5, false, 10)).toBe(false);
  });
});

describe('replayCreatureStats', () => {
  const run = {
    initial_state: {
      creatures: [{ id: 13, current_hp: 44, max_hp: 44, ac: 16 }],
    },
    events: [
      evt(10, 1, 5, 'attack', {
        target_id: 13,
        target_hp: 30,
        hit: true,
        damage: 14,
      }),
      evt(11, 1, 5, 'attack', {
        target_id: 13,
        target_hp: 0,
        hit: true,
        damage: 30,
        target_dead: true,
      }),
    ],
  } as unknown as CombatRun;

  it('turn-start snapshot omits current-turn damage', () => {
    const stats = replayCreatureStats(run, 1, 5, { includeCurrentTurn: false });
    expect(stats.get(13)?.current).toBe(44);
  });

  it('full replay applies all damage on the current turn', () => {
    const stats = replayCreatureStats(run, 1, 5, { includeCurrentTurn: true });
    expect(stats.get(13)?.current).toBe(0);
  });

  it('partial replay applies only revealed current-turn events', () => {
    const stats = replayCreatureStats(run, 1, 5, {
      includeCurrentTurn: false,
      currentTurnUpToEventId: 10,
    });
    expect(stats.get(13)?.current).toBe(30);
  });

  it('partial replay after OA leaves the OA attacker unchanged', () => {
    const oaRun = {
      initial_state: {
        creatures: [
          { id: 13, current_hp: 44, max_hp: 44, ac: 16 },
          { id: 20, current_hp: 30, max_hp: 30, ac: 14 },
        ],
      },
      events: [
        evt(10, 1, 5, 'opportunity_attack', {
          target_id: 13,
          target_hp: 39,
          hit: true,
          damage: 5,
        }, 20),
        evt(11, 1, 5, 'attack', {
          target_id: 20,
          target_hp: 20,
          hit: true,
          damage: 10,
        }, 13),
        evt(12, 1, 5, 'attack', {
          target_id: 20,
          target_hp: 10,
          hit: true,
          damage: 10,
        }, 13),
      ],
    } as unknown as CombatRun;

    const afterOa = replayCreatureStats(oaRun, 1, 5, {
      includeCurrentTurn: false,
      currentTurnUpToEventId: 10,
    });
    expect(afterOa.get(13)?.current).toBe(39);
    expect(afterOa.get(20)?.current).toBe(30);

    const afterFirstAttack = replayCreatureStats(oaRun, 1, 5, {
      includeCurrentTurn: false,
      currentTurnUpToEventId: 11,
    });
    expect(afterFirstAttack.get(13)?.current).toBe(39);
    expect(afterFirstAttack.get(20)?.current).toBe(20);
  });
});

describe('collectDeferredDeathIds', () => {
  it('collects victims from death events and killing attacks on the turn', () => {
    const events = [
      evt(10, 1, 5, 'attack', { target_id: 13, target_dead: false, hit: true, damage: 14 }),
      evt(11, 1, 5, 'attack', { target_id: 13, target_dead: true, hit: true, damage: 16 }),
      evt(12, 1, 5, 'death', { victim_id: 13 }),
    ];
    const ids = collectDeferredDeathIds(events, 1, 5);
    expect([...ids]).toEqual([13]);
  });
});

describe('sumTurnDamageBeforeEvent', () => {
  it('sums earlier attack damage on the same target', () => {
    const events = [
      evt(10, 1, 5, 'attack', { target_id: 13, hit: true, damage: 14 }),
      evt(11, 1, 5, 'attack', { target_id: 13, hit: true, damage: 14 }),
      evt(12, 1, 5, 'attack', { target_id: 13, hit: true, damage: 16 }),
    ];
    expect(sumTurnDamageBeforeEvent(events, 1, 5, 13, 11)).toBe(14);
    expect(sumTurnDamageBeforeEvent(events, 1, 5, 13, 12)).toBe(28);
  });

  it('includes saving_throw damage before a later event', () => {
    const events = [
      evt(10, 1, 5, 'spell_cast', { target_id: 13 }),
      evt(11, 1, 5, 'saving_throw', { damage: 18 }, 13),
      evt(12, 1, 5, 'saving_throw', { damage: 9 }, 14),
    ];
    expect(sumTurnDamageBeforeEvent(events, 1, 5, 13, 12)).toBe(18);
    expect(sumTurnDamageBeforeEvent(events, 1, 5, 14, 12)).toBe(0);
  });

  it('counts OA damage only against the OA victim, not the attacker', () => {
    const events = [
      evt(10, 1, 5, 'opportunity_attack', { target_id: 13, hit: true, damage: 5 }, 20),
      evt(11, 1, 5, 'attack', { target_id: 20, hit: true, damage: 10 }, 13),
      evt(12, 1, 5, 'attack', { target_id: 20, hit: true, damage: 10 }, 13),
    ];
    expect(sumTurnDamageBeforeEvent(events, 1, 5, 13, 11)).toBe(5);
    expect(sumTurnDamageBeforeEvent(events, 1, 5, 20, 11)).toBe(0);
    expect(sumTurnDamageBeforeEvent(events, 1, 5, 20, 12)).toBe(10);
  });
});

describe('damageDrainFraction', () => {
  it('stays at zero until the hit frame', () => {
    expect(damageDrainFraction(0)).toBe(0);
    expect(damageDrainFraction(ATTACK_HIT_FRAME_T)).toBe(0);
    expect(damageDrainFraction(ATTACK_HIT_FRAME_T + 0.001)).toBeGreaterThan(0);
  });

  it('reaches one at the end of the attack phase', () => {
    expect(damageDrainFraction(1)).toBe(1);
  });
});
