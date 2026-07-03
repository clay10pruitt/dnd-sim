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

/**
 * Everything the UI needs to render a scrub position, folded from `run.events`
 * in a single pass. The per-function selectors in `replayCreatureStats` /
 * `replayCreatureState` are thin wrappers over this.
 */
export type ReplayState = {
  creatures: Map<number, ReplayCreatureState>;
  positions: Map<number, [number, number]>;
  /** Placement IDs with a `death` event applied at the scrub position. */
  dead: Set<number>;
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

type InitialCreature = {
  id: number;
  current_hp?: number;
  max_hp?: number;
  ac?: number;
  position?: [number, number];
  class_feature_uses?: Record<string, number>;
  feature_limits?: Record<string, number>;
  hp_pools?: Record<string, number>;
  point_pools?: Record<string, number>;
  spell_slots?: Record<string, { max: number; current: number }>;
  conditions?: string[];
  inspiration_pool?: { remaining: number; die: string };
};

function initCreature(c: InitialCreature): ReplayCreatureState {
  const classFeatureUses: ReplayCreatureState['classFeatureUses'] = {};
  const limits = c.feature_limits ?? {};
  if (c.class_feature_uses) {
    for (const [name, used] of Object.entries(c.class_feature_uses)) {
      classFeatureUses[name] = { used, max: limits[name] ?? null };
    }
  }
  for (const [name, max] of Object.entries(limits)) {
    if (!classFeatureUses[name]) classFeatureUses[name] = { used: 0, max };
  }
  return {
    hp: { current: c.current_hp ?? 0, max: c.max_hp ?? 0, ac: c.ac ?? 0 },
    classFeatureUses,
    hpPools: { ...(c.hp_pools ?? {}) },
    pointPools: { ...(c.point_pools ?? {}) },
    spellSlots: { ...(c.spell_slots ?? {}) },
    conditions: [...(c.conditions ?? [])],
    inspiration: c.inspiration_pool ? { ...c.inspiration_pool } : undefined,
    deathSaveSuccesses: 0,
    deathSaveFailures: 0,
    isStable: false,
  };
}

function applyResourceDelta(
  st: ReplayCreatureState,
  delta: Record<string, unknown> | undefined,
): void {
  if (!delta) return;
  const cf = delta.class_feature_uses as Record<string, number> | undefined;
  if (cf) {
    for (const [name, inc] of Object.entries(cf)) {
      const row = st.classFeatureUses[name] ?? { used: 0, max: null };
      row.used += inc;
      st.classFeatureUses[name] = row;
    }
  }
  const hp = delta.hp_pools as Record<string, number> | undefined;
  if (hp) {
    for (const [name, change] of Object.entries(hp)) {
      st.hpPools[name] = (st.hpPools[name] ?? 0) + change;
    }
  }
  const pts = delta.point_pools as Record<string, number> | undefined;
  if (pts) {
    for (const [name, change] of Object.entries(pts)) {
      st.pointPools[name] = (st.pointPools[name] ?? 0) + change;
    }
  }
  const slots = delta.spell_slots as Record<string, { current: number }> | undefined;
  if (slots) {
    for (const [lvl, slot] of Object.entries(slots)) {
      if (st.spellSlots[lvl]) st.spellSlots[lvl].current = slot.current;
    }
  }
  const insp = delta.inspiration_pool as { remaining: number } | undefined;
  if (insp && st.inspiration) st.inspiration.remaining += insp.remaining;
}

function addConditions(st: ReplayCreatureState, conds: string[] | undefined): void {
  if (!conds) return;
  for (const c of conds) if (!st.conditions.includes(c)) st.conditions.push(c);
}

function removeConditions(st: ReplayCreatureState, conds: string[] | undefined): void {
  if (!conds) return;
  st.conditions = st.conditions.filter((c) => !conds.includes(c));
}

function setHp(
  creatures: Map<number, ReplayCreatureState>,
  id: number | undefined,
  hp: number | undefined,
): void {
  if (id == null || hp == null) return;
  const st = creatures.get(id);
  if (st) st.hp = { ...st.hp, current: hp };
}

/**
 * Fold `run.events` once into the full replay state at the given scrub
 * position, applying the backend subject_ / actor_ state-mutation contract.
 */
export function replayState(
  run: CombatRun | undefined,
  displayRound: number,
  displayTurn: number | null,
  options: ReplayOptions = {},
): ReplayState {
  const creatures = new Map<number, ReplayCreatureState>();
  const positions = new Map<number, [number, number]>();
  const dead = new Set<number>();
  const includeCurrentTurn = options.includeCurrentTurn ?? true;
  const currentTurnUpToEventId = options.currentTurnUpToEventId;

  if (!run) return { creatures, positions, dead };

  const initial = (run.initial_state?.creatures as InitialCreature[] | undefined) ?? [];
  for (const c of initial) {
    creatures.set(c.id, initCreature(c));
    if (c.position) positions.set(c.id, c.position);
  }

  for (const evt of run.events ?? []) {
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

    const d = evt.details;
    const actorId = evt.actor_id;

    // Positions.
    if (evt.event_type === 'move' && actorId != null && d?.to) {
      positions.set(actorId, d.to);
    }

    if (!d) continue;

    // Subject channel (creature acted upon).
    setHp(creatures, d.subject_id, d.subject_hp);
    const subjectSt = d.subject_id != null ? creatures.get(d.subject_id) : undefined;
    if (subjectSt) {
      addConditions(subjectSt, d.subject_conditions_added);
      removeConditions(subjectSt, d.subject_conditions_removed);
    }

    // AoE per-target results.
    if (Array.isArray(d.results)) {
      for (const r of d.results) {
        setHp(creatures, r.subject_id, r.subject_hp);
        const rSt = r.subject_id != null ? creatures.get(r.subject_id) : undefined;
        if (rSt) {
          addConditions(rSt, r.subject_conditions_added);
          removeConditions(rSt, r.subject_conditions_removed);
        }
      }
    }

    // Actor channel (self-effects on the acting creature).
    if (actorId != null) {
      const actorSt = creatures.get(actorId);
      if (actorSt) {
        setHp(creatures, actorId, d.actor_hp);
        addConditions(actorSt, d.actor_conditions_added);
        removeConditions(actorSt, d.actor_conditions_removed);
        applyResourceDelta(actorSt, d.resource_delta);
      }
    }

    // Death saves.
    if (evt.event_type === 'death_save' && d.subject_id != null) {
      const st = creatures.get(d.subject_id);
      if (st) {
        if (d.successes != null) st.deathSaveSuccesses = d.successes;
        if (d.failures != null) st.deathSaveFailures = d.failures;
        if (d.outcome === 'stable') st.isStable = true;
      }
    }

    // Permanent death.
    if (evt.event_type === 'death' && d.subject_id != null) {
      dead.add(d.subject_id);
    }
  }

  return { creatures, positions, dead };
}
