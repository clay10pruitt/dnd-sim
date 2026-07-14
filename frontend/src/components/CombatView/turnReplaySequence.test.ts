import { describe, expect, it } from 'vitest';
import type { CombatEvent } from '../../api/types';
import {
  buildCastVisualContext,
  buildMonsterSaveVisualContext,
  deathSaveLabelColor,
  deathSaveOverlayFromEvent,
  filterVisibleLogEvents,
  formatDeathSaveLabel,
  formatD20RollLabel,
  getMonsterSaveEventForFeature,
  getSaveEventsForCast,
  getTurnEvents,
  getTurnReplayEffectAction,
  getTurnReplaySkipAction,
  isMonsterSaveFeatureEvent,
  isStealthCheckEvent,
  movementBlockEndIndex,
  needsAttackAnimation,
  needsBriefPause,
  needsDeathSaveAnimation,
  needsMonsterSaveAnimation,
  bundledZoneCreatedEventId,
  revealUpToEventIdFor,
} from './turnReplaySequence';

function evt(
  id: number,
  round: number,
  turn: number | null,
  type: string,
  details: Record<string, unknown> = {},
): CombatEvent {
  return {
    id,
    round_number: round,
    turn_order: turn,
    event_type: type,
    description: '',
    details,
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

  it('keeps post-move attacks outside the movement block', () => {
    const turnEvents = [
      evt(1, 1, 1, 'opportunity_attack'),
      evt(2, 1, 1, 'move'),
      evt(3, 1, 1, 'attack'),
      evt(4, 1, 1, 'attack'),
    ];
    expect(movementBlockEndIndex(turnEvents, 0)).toBe(2);
    expect(getTurnEvents(turnEvents, 1, 1).map((e) => e.id)).toEqual([1, 2, 3, 4]);
  });
});

describe('getTurnReplayEffectAction', () => {
  it('syncs without restart while replay is in progress for the same turn', () => {
    expect(
      getTurnReplayEffectAction('1:3', false, { turnKey: '1:3', inProgress: true }),
    ).toBe('sync_only');
  });

  it('starts replay for a new turn', () => {
    expect(
      getTurnReplayEffectAction('1:4', false, { turnKey: '1:3', inProgress: false }),
    ).toBe('start');
  });

  it('redraws idle when settled without restarting', () => {
    expect(
      getTurnReplayEffectAction('1:3', true, { turnKey: '1:3', inProgress: false }),
    ).toBe('redraw_idle');
  });

  it('starts replay when settled flag is stale for another turn key', () => {
    expect(
      getTurnReplayEffectAction('1:4', true, { turnKey: '1:3', inProgress: false }),
    ).toBe('start');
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

describe('getSaveEventsForCast', () => {
  it('returns saves until the next animated action', () => {
    const turnEvents = [
      evt(1, 1, 1, 'spell_cast', { spell_kind: 'save' }),
      evt(2, 1, 1, 'saving_throw'),
      evt(3, 1, 1, 'saving_throw'),
      evt(4, 1, 1, 'spell_cast', { spell_kind: 'teleport' }),
      evt(5, 1, 1, 'move'),
    ];
    expect(getSaveEventsForCast(turnEvents, 0).map((e) => e.id)).toEqual([2, 3]);
    expect(getSaveEventsForCast(turnEvents, 3).map((e) => e.id)).toEqual([]);
  });
});

describe('buildCastVisualContext', () => {
  it('scopes save events to the active spell cast', () => {
    const turnEvents = [
      evt(10, 1, 1, 'spell_cast', {
        spell_kind: 'save',
        affected_cells: [[1, 1]],
        damage_type: 'fire',
      }),
      evt(11, 1, 1, 'saving_throw'),
      evt(12, 1, 1, 'saving_throw'),
      evt(13, 1, 1, 'spell_cast', { spell_kind: 'teleport' }),
    ];
    const fireball = buildCastVisualContext(turnEvents[0], turnEvents, 500, 3000);
    const mistyStep = buildCastVisualContext(turnEvents[3], turnEvents, 500, 3000);

    expect(fireball?.saveEvents.map((e) => e.id)).toEqual([11, 12]);
    expect(fireball?.aoeAffectedCells).toEqual([[1, 1]]);
    expect(mistyStep?.saveEvents).toEqual([]);
    expect(mistyStep?.spellKind).toBe('teleport');
  });
});

describe('event animation classification', () => {
  it('treats attacks and features differently', () => {
    expect(needsAttackAnimation(evt(1, 1, 1, 'attack'))).toBe(true);
    expect(needsAttackAnimation(evt(2, 1, 1, 'use_feature'))).toBe(false);
    expect(needsBriefPause(evt(2, 1, 1, 'use_feature'))).toBe(true);
    expect(needsBriefPause(evt(3, 1, 1, 'death'))).toBe(false);
  });

  it('animates monster save use_feature instead of a brief pause', () => {
    const panache = evt(2, 1, 1, 'use_feature', {
      feature: 'Enthralling Panache',
      grants: 'monster_save',
    });
    expect(isMonsterSaveFeatureEvent(panache)).toBe(true);
    expect(needsMonsterSaveAnimation(panache)).toBe(true);
    expect(needsBriefPause(panache)).toBe(false);
    expect(needsAttackAnimation(panache)).toBe(false);
  });

  it('animates stealth hide but not non-roll bonus actions', () => {
    const hideEvt = {
      ...evt(4, 1, 1, 'bonus_action'),
      details: { skill: 'stealth', roll: 12, skill_modifier: 7, total: 19 },
    } as CombatEvent;
    const dashEvt = {
      ...evt(5, 1, 1, 'bonus_action'),
      details: { bonus_action: 'Cunning Action: Dash' },
    } as CombatEvent;

    expect(isStealthCheckEvent(hideEvt)).toBe(true);
    expect(needsAttackAnimation(hideEvt)).toBe(true);
    expect(needsAttackAnimation(dashEvt)).toBe(false);
    expect(needsAttackAnimation(evt(6, 1, 1, 'hide'))).toBe(true);
  });
});

describe('formatD20RollLabel', () => {
  it('formats positive and negative modifiers like attack labels', () => {
    expect(formatD20RollLabel(7, 19)).toBe('1d20 + 7 = 19');
    expect(formatD20RollLabel(-1, 14)).toBe('1d20 - 1 = 14');
    expect(formatD20RollLabel(0, 12)).toBe('1d20 + 0 = 12');
  });
});

describe('death save replay animation', () => {
  it('detects death_save events with rolls for animation', () => {
    const saveEvt = {
      ...evt(1, 2, 3, 'death_save', { roll: 14, outcome: 'success' }),
      actor_id: 5,
    } as CombatEvent;
    expect(needsDeathSaveAnimation(saveEvt)).toBe(true);
    expect(needsBriefPause(saveEvt)).toBe(false);
    expect(deathSaveOverlayFromEvent(saveEvt)).toEqual({
      actorId: 5,
      roll: 14,
      outcome: 'success',
    });
  });

  it('formats labels and colors by outcome', () => {
    expect(formatDeathSaveLabel(14, 'success')).toBe('Death Save 14 — SUCCESS');
    expect(formatDeathSaveLabel(3, 'failure')).toBe('Death Save 3 — FAIL');
    expect(formatDeathSaveLabel(20, 'critical_success')).toBe(
      'Death Save 20 — CRITICAL SUCCESS',
    );
    expect(deathSaveLabelColor('success')).toBe('#86efac');
    expect(deathSaveLabelColor('failure')).toBe('#fca5a5');
    expect(deathSaveLabelColor('critical_failure')).toBe('#ef4444');
  });
});

describe('monster save replay animation', () => {
  it('pairs use_feature with the next saving_throw', () => {
    const turnEvents = [
      evt(1, 1, 5, 'use_feature', { feature: 'Enthralling Panache', grants: 'monster_save' }),
      evt(2, 1, 5, 'saving_throw', {
        save_roll: 8,
        dc: 14,
        saved: false,
        save_ability: 'wisdom',
        damage: 0,
      }),
      evt(3, 1, 5, 'attack'),
    ];
    expect(getMonsterSaveEventForFeature(turnEvents, 0)?.id).toBe(2);
    expect(getMonsterSaveEventForFeature(turnEvents, 2)).toBeNull();
  });

  it('builds save cast visual from feature + save events', () => {
    const featureEvt = evt(1, 1, 5, 'use_feature', {
      feature: 'Dreadful Glare',
      grants: 'monster_save',
    });
    const saveEvt = {
      ...evt(2, 1, 5, 'saving_throw', {
        save_roll: 6,
        dc: 11,
        saved: false,
        save_ability: 'wisdom',
        damage: 10,
        damage_type: 'psychic',
      }),
      actor_id: 20,
    } as CombatEvent;
    const visual = buildMonsterSaveVisualContext(featureEvt, saveEvt, 500, 3000);
    expect(visual?.featureName).toBe('Dreadful Glare');
    expect(visual?.spellKind).toBe('save');
    expect(visual?.saveEvents.map((e) => e.id)).toEqual([2]);
    expect(visual?.combatTargetId).toBe(20);
    expect(visual?.spellDamageType).toBe('psychic');
  });
});

describe('bundledZoneCreatedEventId', () => {
  it('returns zone_created immediately after spell_cast', () => {
    const turnEvents = [
      evt(10, 1, 5, 'spell_cast', { spell_kind: 'save' }),
      evt(11, 1, 5, 'zone_created', { zone_id: 1 }),
      evt(12, 1, 5, 'saving_throw', {}),
    ];
    expect(bundledZoneCreatedEventId(turnEvents, turnEvents[0])).toBe(11);
  });

  it('skips over saving_throw events between cast and zone', () => {
    const turnEvents = [
      evt(10, 1, 5, 'spell_cast'),
      evt(11, 1, 5, 'saving_throw', {}),
      evt(12, 1, 5, 'zone_created', { zone_id: 2 }),
    ];
    expect(bundledZoneCreatedEventId(turnEvents, turnEvents[0])).toBe(12);
  });
});

describe('revealUpToEventIdFor', () => {
  it('bundles zone_created when revealing spell_cast', () => {
    const turnEvents = [
      evt(10, 1, 5, 'spell_cast'),
      evt(11, 1, 5, 'zone_created', { zone_id: 1 }),
    ];
    expect(revealUpToEventIdFor(turnEvents, turnEvents[0], -1)).toBe(11);
  });
});
