import { describe, expect, it } from 'vitest';
import type { CombatEvent, CombatRun } from '../../api/types';
import {
  cellsInSphere,
  replayState,
  resolveZoneCells,
  zoneReplayOptions,
  type ReplayZone,
} from './replayState';
import { replayZones } from './replayCreatureStats';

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

function runWithEvents(events: CombatEvent[]): CombatRun {
  return {
    initial_state: {
      creatures: [
        { id: 1, current_hp: 40, max_hp: 40, ac: 14, position: [5, 5] as [number, number] },
      ],
    },
    events,
  } as unknown as CombatRun;
}

describe('replayZones', () => {
  it('folds zone_created and zone_removed in event order', () => {
    const run = runWithEvents([
      evt(10, 1, 3, 'zone_created', {
        zone_id: 7,
        cells: [[5, 5], [5, 6]],
        damage_type: 'fire',
        spell_name: 'Wall of Fire',
      }),
      evt(20, 2, 1, 'zone_removed', { zone_id: 7 }),
    ]);

    const active = replayZones(run, 1, 3);
    expect(active.size).toBe(1);
    expect(active.get(7)?.spellName).toBe('Wall of Fire');

    const afterRemoval = replayZones(run, 2, 1);
    expect(afterRemoval.size).toBe(0);
  });

  it('keeps zone visible through later current-turn animation reveals', () => {
    const run = runWithEvents([
      evt(10, 1, 5, 'spell_cast', { spell_kind: 'save' }),
      evt(11, 1, 5, 'zone_created', {
        zone_id: 3,
        cells: [[4, 4]],
        damage_type: 'radiant',
        spell_name: 'Spirit Guardians',
        source_actor_id: 1,
        is_aura: true,
        aoe_size_ft: 15,
      }),
      evt(12, 1, 5, 'saving_throw', { subject_id: 2 }),
      evt(13, 1, 5, 'attack', { subject_id: 2 }),
    ]);

    const atZoneCreated = replayZones(run, 1, 5, {
      includeCurrentTurn: false,
      currentTurnUpToEventId: 11,
    });
    expect(atZoneCreated.size).toBe(1);

    const midTurnLaterEvent = replayZones(run, 1, 5, {
      includeCurrentTurn: false,
      currentTurnUpToEventId: 13,
    });
    expect(midTurnLaterEvent.size).toBe(1);

    const nextTurn = replayZones(run, 1, 6, { includeCurrentTurn: false });
    expect(nextTurn.size).toBe(1);
  });

  it('zoneReplayOptions extends cursor through zone_created when spell_cast is revealed', () => {
    const events = [
      evt(10, 1, 5, 'spell_cast', { spell_kind: 'save' }),
      evt(11, 1, 5, 'saving_throw', { subject_id: 2 }),
      evt(12, 1, 5, 'zone_created', {
        zone_id: 3,
        cells: [[5, 5]],
        source_actor_id: 1,
        is_aura: true,
        aoe_size_ft: 15,
      }),
      evt(13, 1, 5, 'attack', {}),
    ];
    const run = runWithEvents(events);

    const creatureOpts = { includeCurrentTurn: false, currentTurnUpToEventId: 10 };
    const zoneOpts = zoneReplayOptions(events, 1, 5, false, 10);

    expect(replayZones(run, 1, 5, creatureOpts, zoneOpts).size).toBe(1);
    expect(replayZones(run, 1, 5, creatureOpts).size).toBe(0);
  });
});

describe('resolveZoneCells', () => {
  it('follows caster position for aura zones', () => {
    const zone: ReplayZone = {
      zoneId: 1,
      cells: [[0, 0]],
      isAura: true,
      aoeSizeFt: 10,
      sourceActorId: 1,
    };
    const positions = new Map<number, [number, number]>([[1, [8, 8]]]);
    const cells = resolveZoneCells(zone, positions, 20, 20);
    expect(cells).toEqual(cellsInSphere([8, 8], 2, 20, 20));
  });

  it('uses stored cells for fixed geometry zones', () => {
    const zone: ReplayZone = {
      zoneId: 2,
      cells: [[1, 1], [2, 1]],
      isAura: false,
    };
    const cells = resolveZoneCells(zone, new Map(), 20, 20);
    expect(cells).toEqual([[1, 1], [2, 1]]);
  });
});

describe('replayState zones channel', () => {
  it('includes zones in the unified replay fold', () => {
    const run = runWithEvents([
      evt(5, 1, 2, 'zone_created', { zone_id: 9, cells: [[3, 3]] }),
    ]);
    const state = replayState(run, 1, 2);
    expect(state.zones.size).toBe(1);
    expect(state.zones.get(9)?.cells).toEqual([[3, 3]]);
  });
});

describe('replayState condition expiry', () => {
  it('removes conditions via subject_conditions_removed on condition_expired', () => {
    const run = runWithEvents([
      evt(1, 1, 1, 'saving_throw', {
        subject_id: 1,
        subject_conditions_added: ['charmed'],
      }),
      evt(2, 1, 2, 'condition_expired', {
        subject_id: 1,
        subject_conditions_removed: ['charmed'],
        condition: 'charmed',
      }),
    ]);

    const afterCharm = replayState(run, 1, 1);
    expect(afterCharm.creatures.get(1)?.conditions).toContain('charmed');

    const afterExpiry = replayState(run, 1, 2);
    expect(afterExpiry.creatures.get(1)?.conditions).not.toContain('charmed');
  });
});
