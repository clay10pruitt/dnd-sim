import { describe, expect, it } from 'vitest';
import type { CombatEvent, CombatRun } from '../../api/types';
import {
  collectDeferredDeathEventIds,
  collectDeferredDeathIds,
  damageDrainFraction,
  isDeferredDeathVisible,
  replayCreatureStats,
  replayDeadPlacementIds,
  shouldApplyReplayEvent,
  sumTurnDamageBeforeEvent,
  ATTACK_HIT_FRAME_T,
} from './replayCreatureStats';
import { replayCreatureState } from './replayCreatureState';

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
        subject_id: 13,
        subject_hp: 30,
        hit: true,
        damage: 14,
      }),
      evt(11, 1, 5, 'attack', {
        subject_id: 13,
        subject_hp: 0,
        hit: true,
        damage: 30,
        subject_dead: true,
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
          subject_id: 13,
          subject_hp: 39,
          hit: true,
          damage: 5,
        }, 20),
        evt(11, 1, 5, 'attack', {
          subject_id: 20,
          subject_hp: 20,
          hit: true,
          damage: 10,
        }, 13),
        evt(12, 1, 5, 'attack', {
          subject_id: 20,
          subject_hp: 10,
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
      evt(10, 1, 5, 'attack', { subject_id: 13, subject_dead: false, hit: true, damage: 14 }),
      evt(11, 1, 5, 'attack', { subject_id: 13, subject_dead: true, hit: true, damage: 16 }),
      evt(12, 1, 5, 'death', { subject_id: 13 }),
    ];
    const ids = collectDeferredDeathIds(events, 1, 5);
    expect([...ids]).toEqual([13]);
  });
});

describe('collectDeferredDeathEventIds', () => {
  it('maps saving_throw kills to the save event id', () => {
    const events = [
      evt(10, 1, 5, 'spell_cast', {
        spell_kind: 'save',
        results: [
          { subject_id: 20, subject_dead: true },
          { subject_id: 21, subject_dead: true },
        ],
      }),
      evt(11, 1, 5, 'saving_throw', { subject_dead: true, damage: 18, subject_hp: 0 }, 20),
      evt(12, 1, 5, 'saving_throw', { subject_dead: true, damage: 22, subject_hp: 0 }, 21),
      evt(13, 1, 5, 'death', { subject_id: 20 }),
      evt(14, 1, 5, 'death', { subject_id: 21 }),
    ];
    const byPlacement = collectDeferredDeathEventIds(events, 1, 5);
    expect(byPlacement.get(20)).toBe(11);
    expect(byPlacement.get(21)).toBe(12);
  });

  it('maps attack kills to the attack event id', () => {
    const events = [
      evt(11, 1, 5, 'attack', { subject_id: 13, subject_dead: true, hit: true, damage: 16 }),
      evt(12, 1, 5, 'death', { subject_id: 13 }),
    ];
    const byPlacement = collectDeferredDeathEventIds(events, 1, 5);
    expect(byPlacement.get(13)).toBe(11);
  });
});

describe('isDeferredDeathVisible', () => {
  const attackDurationMs = 400;
  const labelStaggerMs = 500;

  it('reveals death at the save hit frame during a multi-target spell cast', () => {
    const saveEvents = [
      evt(11, 1, 5, 'saving_throw', { subject_dead: true, damage: 18 }, 20),
      evt(12, 1, 5, 'saving_throw', { subject_dead: true, damage: 22 }, 21),
    ];
    const beforeHit = {
      turnReplaySettled: false,
      revealedUpToEventId: 10,
      phaseKind: 'attacking',
      phaseT: 0.1,
      attackEventId: 10,
      saveEvents,
      labelStaggerMs,
      attackDurationMs,
    };
    expect(isDeferredDeathVisible(20, 11, beforeHit)).toBe(false);

    expect(
      isDeferredDeathVisible(20, 11, { ...beforeHit, phaseT: ATTACK_HIT_FRAME_T + 0.01 }),
    ).toBe(true);
    expect(
      isDeferredDeathVisible(21, 12, { ...beforeHit, phaseT: ATTACK_HIT_FRAME_T + 0.01 }),
    ).toBe(false);
  });

  it('stays dead after the killing event is revealed during later actions', () => {
    expect(
      isDeferredDeathVisible(20, 11, {
        turnReplaySettled: false,
        revealedUpToEventId: 15,
        phaseKind: 'attacking',
        phaseT: 0.1,
        attackEventId: 15,
        labelStaggerMs,
        attackDurationMs,
      }),
    ).toBe(true);
  });

  it('reveals attack kills at the hit frame', () => {
    const beforeHit = {
      turnReplaySettled: false,
      revealedUpToEventId: 11,
      phaseKind: 'attacking',
      phaseT: ATTACK_HIT_FRAME_T,
      attackEventId: 11,
      overlayTargetId: 13,
      overlayTargetDead: true,
      labelStaggerMs,
      attackDurationMs,
    };
    expect(isDeferredDeathVisible(13, 11, beforeHit)).toBe(false);
    expect(
      isDeferredDeathVisible(13, 11, {
        ...beforeHit,
        phaseT: ATTACK_HIT_FRAME_T + 0.01,
      }),
    ).toBe(true);
  });
});

describe('sumTurnDamageBeforeEvent', () => {
  it('sums earlier attack damage on the same target', () => {
    const events = [
      evt(10, 1, 5, 'attack', { subject_id: 13, hit: true, damage: 14 }),
      evt(11, 1, 5, 'attack', { subject_id: 13, hit: true, damage: 14 }),
      evt(12, 1, 5, 'attack', { subject_id: 13, hit: true, damage: 16 }),
    ];
    expect(sumTurnDamageBeforeEvent(events, 1, 5, 13, 11)).toBe(14);
    expect(sumTurnDamageBeforeEvent(events, 1, 5, 13, 12)).toBe(28);
  });

  it('includes saving_throw damage before a later event', () => {
    const events = [
      evt(10, 1, 5, 'spell_cast', { subject_id: 13 }),
      evt(11, 1, 5, 'saving_throw', { damage: 18 }, 13),
      evt(12, 1, 5, 'saving_throw', { damage: 9 }, 14),
    ];
    expect(sumTurnDamageBeforeEvent(events, 1, 5, 13, 12)).toBe(18);
    expect(sumTurnDamageBeforeEvent(events, 1, 5, 14, 12)).toBe(0);
  });

  it('counts OA damage only against the OA victim, not the attacker', () => {
    const events = [
      evt(10, 1, 5, 'opportunity_attack', { subject_id: 13, hit: true, damage: 5 }, 20),
      evt(11, 1, 5, 'attack', { subject_id: 20, hit: true, damage: 10 }, 13),
      evt(12, 1, 5, 'attack', { subject_id: 20, hit: true, damage: 10 }, 13),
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

describe('replayDeadPlacementIds', () => {
  it('only marks creatures with death events, not unconscious at 0 HP', () => {
    const run = {
      initial_state: {
        creatures: [
          { id: 1, current_hp: 20, max_hp: 20, ac: 15 },
          { id: 2, current_hp: 0, max_hp: 20, ac: 15, conditions: ['unconscious'] },
        ],
      },
      events: [
        evt(10, 1, 0, 'attack', {
          subject_id: 2,
          subject_hp: 0,
          subject_dead: false,
          subject_conditions_added: ['unconscious'],
        }),
        evt(11, 1, 1, 'death_save', {
          subject_id: 2,
          successes: 0,
          failures: 1,
          outcome: 'failure',
          subject_hp: 0,
        }, 2),
      ],
    } as unknown as CombatRun;
    const dead = replayDeadPlacementIds(run, 1, 1);
    expect(dead.has(2)).toBe(false);
  });

  it('includes placement after death event', () => {
    const run = {
      initial_state: { creatures: [{ id: 2, current_hp: 10, max_hp: 10, ac: 12 }] },
      events: [evt(20, 1, 2, 'death', { subject_id: 2 })],
    } as unknown as CombatRun;
    expect(replayDeadPlacementIds(run, 1, 2).has(2)).toBe(true);
  });
});

describe('death save replay', () => {
  it('updates save counts and nat-20 HP from death_save events', () => {
    const run = {
      initial_state: {
        creatures: [{ id: 5, current_hp: 0, max_hp: 30, ac: 16, conditions: ['unconscious'] }],
      },
      events: [
        evt(1, 1, 0, 'death_save', {
          subject_id: 5,
          successes: 0,
          failures: 1,
          outcome: 'failure',
          subject_hp: 0,
        }, 5),
        evt(2, 1, 1, 'death_save', {
          subject_id: 5,
          successes: 1,
          failures: 1,
          outcome: 'critical_success',
          subject_hp: 1,
          subject_conditions_removed: ['unconscious'],
        }, 5),
      ],
    } as unknown as CombatRun;

    const afterFirst = replayCreatureState(run, 1, 0);
    expect(afterFirst.get(5)?.deathSaveFailures).toBe(1);

    const afterWake = replayCreatureState(run, 1, 1);
    expect(afterWake.get(5)?.deathSaveSuccesses).toBe(1);
    expect(afterWake.get(5)?.hp.current).toBe(1);
    expect(afterWake.get(5)?.conditions).not.toContain('unconscious');

    const stats = replayCreatureStats(run, 1, 1);
    expect(stats.get(5)?.current).toBe(1);
  });
});
