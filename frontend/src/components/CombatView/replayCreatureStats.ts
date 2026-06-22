import type { CombatEvent, CombatRun } from '../../api/types';

export type CreatureStats = {
  current: number;
  max: number;
  ac: number;
};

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
): void {
  for (const evt of events) {
    if (displayRound !== -1) {
      if (evt.round_number === -1) continue;
      if (evt.round_number > displayRound) break;
      if (
        evt.round_number === displayRound &&
        evt.turn_order != null &&
        displayTurn != null &&
        evt.turn_order > displayTurn
      ) {
        continue;
      }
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
  }
}

export function replayCreatureStats(
  run: CombatRun | undefined,
  displayRound: number,
  displayTurn: number | null,
): Map<number, CreatureStats> {
  const stats = new Map<number, CreatureStats>();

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

  replayEvents(run.events, stats, displayRound, displayTurn);
  return stats;
}

export function hpBarColor(ratio: number): string {
  if (ratio > 0.5) return 'bg-green-500';
  if (ratio > 0.25) return 'bg-yellow-500';
  return 'bg-red-500';
}
