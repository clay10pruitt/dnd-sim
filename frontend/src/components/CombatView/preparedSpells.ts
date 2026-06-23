import type { Creature, Spell } from '../../api/types';

export type PreparedSpellDisplay = { name: string; level: number };

/** Resolve a PC's spell_list (spell IDs or legacy dict entries) for card display. */
export function resolvePreparedSpells(
  creature: Creature,
  spellById: Map<number, Spell>,
): PreparedSpellDisplay[] {
  if (creature.creature_type !== 'pc') return [];

  const result: PreparedSpellDisplay[] = [];
  for (const item of creature.spell_list ?? []) {
    if (typeof item === 'number') {
      const spell = spellById.get(item);
      if (spell) result.push({ name: spell.name, level: spell.level });
    } else if (item && typeof item === 'object') {
      const rec = item as Record<string, unknown>;
      const name = typeof rec.name === 'string' ? rec.name : null;
      if (!name) continue;
      const level = typeof rec.level === 'number' ? rec.level : 0;
      result.push({ name, level });
    }
  }

  result.sort((a, b) => a.level - b.level || a.name.localeCompare(b.name));
  return result;
}

export function formatPreparedSpell(spell: PreparedSpellDisplay): string {
  const lvl = spell.level === 0 ? 'Cantrip' : `L${spell.level}`;
  return `${spell.name} (${lvl})`;
}
