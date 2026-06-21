import type { Creature } from '../api/types';

/** Parse a D&D challenge rating string to a numeric value. */
export function parseChallengeRating(cr: string): number {
  const trimmed = cr.trim();
  if (!trimmed) return 0;
  if (trimmed.includes('/')) {
    const [num, den] = trimmed.split('/').map((s) => Number(s.trim()));
    if (!den) return 0;
    return num / den;
  }
  const n = Number(trimmed);
  return Number.isFinite(n) ? n : 0;
}

/** Display level for initiative UI: PC level, or monster CR rounded up (0 stays 0). */
export function getDisplayLevel(creature: Creature): number | null {
  if (creature.creature_type === 'pc') {
    return creature.level ?? null;
  }
  if (creature.creature_type === 'monster' && creature.challenge_rating != null) {
    const parsed = parseChallengeRating(creature.challenge_rating);
    if (parsed === 0) return 0;
    return Math.ceil(parsed);
  }
  return null;
}
