import type { CombatEvent, CombatRun, Creature } from '../../api/types';
import { replayState, type ReplayCreatureState, type ReplayOptions } from './replayState';

export type { ReplayCreatureState } from './replayState';

/** Full per-creature replay state at the scrub position — a selector over `replayState`. */
export function replayCreatureState(
  run: CombatRun | undefined,
  displayRound: number,
  displayTurn: number | null,
  options: ReplayOptions = {},
): Map<number, ReplayCreatureState> {
  return replayState(run, displayRound, displayTurn, options).creatures;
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

/** Placement positions at the scrub position — a selector over `replayState`. */
export function replayPositions(
  run: CombatRun | undefined,
  displayRound: number,
  displayTurn: number | null,
  placements: { id: number; start_x: number; start_y: number }[],
  options: ReplayOptions = {},
): Map<number, [number, number]> {
  const { positions } = replayState(run, displayRound, displayTurn, options);
  // Seed any placements not present in initial_state (defensive; initial_state
  // normally supplies every creature's starting position).
  for (const cp of placements) {
    if (!positions.has(cp.id)) positions.set(cp.id, [cp.start_x, cp.start_y]);
  }
  return positions;
}
