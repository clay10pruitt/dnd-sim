import type { CombatEvent, CombatRun, Creature } from '../../api/types';
import {
  replayCreatureStats,
  shouldApplyReplayEvent,
  type CreatureStats,
  type ReplayOptions,
} from './replayCreatureStats';

export type ReplayCreatureState = {
  hp: CreatureStats;
  classFeatureUses: Record<string, { used: number; max: number | null }>;
  hpPools: Record<string, number>;
  pointPools: Record<string, number>;
  spellSlots: Record<string, { current: number; max: number }>;
  conditions: string[];
  inspiration?: { remaining: number; die: string };
  deathSaveSuccesses: number;
  deathSaveFailures: number;
  isStable: boolean;
};

type InitialCreature = {
  id: number;
  class_feature_uses?: Record<string, number>;
  feature_limits?: Record<string, number>;
  hp_pools?: Record<string, number>;
  point_pools?: Record<string, number>;
  spell_slots?: Record<string, { max: number; current: number }>;
  conditions?: string[];
  inspiration_pool?: { remaining: number; die: string };
};

function applyResourceDelta(
  state: ReplayCreatureState,
  delta: Record<string, unknown> | undefined,
): void {
  if (!delta) return;
  const cf = delta.class_feature_uses as Record<string, number> | undefined;
  if (cf) {
    for (const [name, inc] of Object.entries(cf)) {
      const row = state.classFeatureUses[name] ?? { used: 0, max: null };
      row.used += inc;
      state.classFeatureUses[name] = row;
    }
  }
  const hp = delta.hp_pools as Record<string, number> | undefined;
  if (hp) {
    for (const [name, change] of Object.entries(hp)) {
      state.hpPools[name] = (state.hpPools[name] ?? 0) + change;
    }
  }
  const ki = delta.point_pools as Record<string, number> | undefined;
  if (ki) {
    for (const [name, change] of Object.entries(ki)) {
      state.pointPools[name] = (state.pointPools[name] ?? 0) + change;
    }
  }
  const slots = delta.spell_slots as Record<string, { current: number }> | undefined;
  if (slots) {
    for (const [lvl, slot] of Object.entries(slots)) {
      if (state.spellSlots[lvl]) {
        state.spellSlots[lvl].current = slot.current;
      }
    }
  }
  const insp = delta.inspiration_pool as { remaining: number } | undefined;
  if (insp && state.inspiration) {
    state.inspiration.remaining += insp.remaining;
  }
}

function replayResourceEvents(
  events: CombatEvent[],
  states: Map<number, ReplayCreatureState>,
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

    const actorId = evt.actor_id;
    if (actorId == null) continue;
    const st = states.get(actorId);
    if (!st) continue;

    applyResourceDelta(st, evt.details?.resource_delta as Record<string, unknown> | undefined);

    // Actor-side conditions (e.g. concentrating, dodging — applied to the actor)
    const added = evt.details?.conditions_added as string[] | undefined;
    if (added) {
      for (const c of added) {
        if (!st.conditions.includes(c)) st.conditions.push(c);
      }
    }
    const removed = evt.details?.conditions_removed as string[] | undefined;
    if (removed) {
      st.conditions = st.conditions.filter((c) => !removed.includes(c));
    }

    // Target-side conditions (e.g. unconscious from dropping to 0 HP — applied to the target)
    const targetId = evt.details?.target_id as number | undefined;
    if (targetId != null) {
      const targetSt = states.get(targetId);
      if (targetSt) {
        const targetAdded = evt.details?.target_conditions_added as string[] | undefined;
        if (targetAdded) {
          for (const c of targetAdded) {
            if (!targetSt.conditions.includes(c)) targetSt.conditions.push(c);
          }
        }
        const targetRemoved = evt.details?.target_conditions_removed as string[] | undefined;
        if (targetRemoved) {
          targetSt.conditions = targetSt.conditions.filter((c) => !targetRemoved.includes(c));
        }
      }
    }

    if (evt.details?.actor_hp != null && states.has(actorId)) {
      st.hp.current = evt.details.actor_hp as number;
    }

    if (evt.event_type === 'death_save' && evt.details) {
      const d = evt.details;
      if (d.successes != null) st.deathSaveSuccesses = d.successes as number;
      if (d.failures != null) st.deathSaveFailures = d.failures as number;
      const outcome = d.outcome as string | undefined;
      if (outcome === 'stable') st.isStable = true;
      if (outcome === 'critical_success' || outcome === 'stable') {
        st.isStable = outcome === 'stable' || st.isStable;
      }
      if (d.target_hp != null) {
        st.hp.current = d.target_hp as number;
      }
    }
  }
}

export function replayCreatureState(
  run: CombatRun | undefined,
  displayRound: number,
  displayTurn: number | null,
  options: ReplayOptions = {},
): Map<number, ReplayCreatureState> {
  const includeCurrentTurn = options.includeCurrentTurn ?? true;
  const currentTurnUpToEventId = options.currentTurnUpToEventId;
  const hpStats = replayCreatureStats(run, displayRound, displayTurn, options);
  const states = new Map<number, ReplayCreatureState>();

  if (!run?.initial_state?.creatures) return states;

  for (const c of run.initial_state.creatures as InitialCreature[]) {
    const hp = hpStats.get(c.id) ?? { current: 0, max: 0, ac: 0 };
    const classFeatureUses: ReplayCreatureState['classFeatureUses'] = {};
    const limits = c.feature_limits ?? {};
    if (c.class_feature_uses) {
      for (const [name, used] of Object.entries(c.class_feature_uses)) {
        classFeatureUses[name] = {
          used,
          max: limits[name] ?? null,
        };
      }
    }
    for (const [name, max] of Object.entries(limits)) {
      if (!classFeatureUses[name]) {
        classFeatureUses[name] = { used: 0, max };
      }
    }
    states.set(c.id, {
      hp,
      classFeatureUses,
      hpPools: { ...(c.hp_pools ?? {}) },
      pointPools: { ...(c.point_pools ?? {}) },
      spellSlots: { ...(c.spell_slots ?? {}) },
      conditions: [...(c.conditions ?? [])],
      inspiration: c.inspiration_pool ? { ...c.inspiration_pool } : undefined,
      deathSaveSuccesses: 0,
      deathSaveFailures: 0,
      isStable: false,
    });
  }

  if (run.events) {
    replayResourceEvents(
      run.events,
      states,
      displayRound,
      displayTurn,
      includeCurrentTurn,
      currentTurnUpToEventId,
    );
  }

  return states;
}

export type ResourceRow = { label: string; value: string };

export function getResourceRows(
  _creature: Creature | undefined,
  state: ReplayCreatureState | undefined,
): ResourceRow[] {
  if (!state) return [];
  const rows: ResourceRow[] = [];

  for (const [name, row] of Object.entries(state.classFeatureUses)) {
    if (row.max != null) {
      const remaining = Math.max(0, row.max - row.used);
      rows.push({ label: name, value: `${remaining}/${row.max}` });
    }
  }

  for (const [name, amount] of Object.entries(state.hpPools)) {
    if (amount > 0) rows.push({ label: name, value: `${amount} HP` });
  }
  for (const [name, amount] of Object.entries(state.pointPools)) {
    if (amount > 0) rows.push({ label: name, value: `${amount}` });
  }
  if (state.inspiration) {
    rows.push({
      label: 'Bardic Inspiration',
      value: `${state.inspiration.remaining}× ${state.inspiration.die}`,
    });
  }

  const slots = state.spellSlots;
  for (const lvl of Object.keys(slots).sort((a, b) => Number(a) - Number(b))) {
    const s = slots[lvl];
    if (s.max > 0) rows.push({ label: `Spell L${lvl}`, value: `${s.current}/${s.max}` });
  }

  return rows;
}

export function formatEventDescription(evt: CombatEvent): string {
  const d = evt.details;
  if (!d?.roll_mode || d.roll_mode === 'normal') return evt.description;
  const mode = d.roll_mode === 'advantage' ? '(advantage)' : '(disadvantage)';
  const syntax = d.roll_syntax as string | undefined;
  const rolls = d.d20_rolls as number[] | undefined;
  const kept = d.roll_kept as number | undefined;
  if (syntax && rolls && kept != null) {
    return evt.description.replace(
      /\(advantage:.*?\)|\(disadvantage:.*?\)/,
      `${mode} ${syntax} [${rolls.join(', ')}] → ${kept}`,
    );
  }
  return `${mode} ${evt.description}`;
}

export function replayPositions(
  run: CombatRun | undefined,
  displayRound: number,
  displayTurn: number | null,
  placements: { id: number; start_x: number; start_y: number }[],
  options: ReplayOptions = {},
): Map<number, [number, number]> {
  const includeCurrentTurn = options.includeCurrentTurn ?? true;
  const currentTurnUpToEventId = options.currentTurnUpToEventId;
  const positions = new Map<number, [number, number]>();
  for (const cp of placements) {
    positions.set(cp.id, [cp.start_x, cp.start_y]);
  }
  if (run?.initial_state?.creatures) {
    for (const c of run.initial_state.creatures as { id: number; position: [number, number] }[]) {
      positions.set(c.id, c.position);
    }
  }
  if (!run) return positions;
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
    if (evt.event_type === 'move' && evt.actor_id && evt.details?.to) {
      positions.set(evt.actor_id, evt.details.to as [number, number]);
    }
  }
  return positions;
}
