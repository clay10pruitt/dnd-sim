import { useState } from 'react';
import { useMutation } from '@tanstack/react-query';
import { createMonster, updateMonster } from '../../api/client';
import type { Creature } from '../../api/types';
import ListEditor, { type FieldDef, type Preset } from './ListEditor';

const ABILITIES = ['strength', 'dexterity', 'constitution', 'intelligence', 'wisdom', 'charisma'] as const;
const SIZES = ['Tiny', 'Small', 'Medium', 'Large', 'Huge', 'Gargantuan'];
const DAMAGE_TYPES = ['acid', 'bludgeoning', 'cold', 'fire', 'force', 'lightning', 'necrotic', 'piercing', 'poison', 'psychic', 'radiant', 'slashing', 'thunder'];

// ---------------------------------------------------------------------------
// Field definitions for each list section
// ---------------------------------------------------------------------------

const ACTION_FIELDS: FieldDef[] = [
  { key: 'name', label: 'Name', type: 'text', placeholder: 'e.g. Bite' },
  { key: 'attack_bonus', label: 'Attack Bonus', type: 'number', optional: true, defaultValue: '' },
  { key: 'damage_dice', label: 'Damage Dice', type: 'text', placeholder: 'e.g. 1d6+2', optional: true },
  { key: 'damage_type', label: 'Damage Type', type: 'select', options: DAMAGE_TYPES, optional: true },
  { key: 'range', label: 'Range', type: 'text', placeholder: 'e.g. 5ft or 60/240ft', optional: true },
  { key: 'description', label: 'Description', type: 'textarea', optional: true },
];

const ACTION_PRESETS: Preset[] = [
  { label: 'Melee Attack', value: { name: 'Melee Attack', attack_bonus: 4, damage_dice: '1d6+2', damage_type: 'bludgeoning', range: '5ft' } },
  { label: 'Bite', value: { name: 'Bite', attack_bonus: 4, damage_dice: '1d6+2', damage_type: 'piercing', range: '5ft' } },
  { label: 'Claw', value: { name: 'Claw', attack_bonus: 4, damage_dice: '1d4+2', damage_type: 'slashing', range: '5ft' } },
  { label: 'Ranged Attack', value: { name: 'Shortbow', attack_bonus: 4, damage_dice: '1d6+2', damage_type: 'piercing', range: '80/320ft' } },
  { label: 'Scimitar', value: { name: 'Scimitar', attack_bonus: 4, damage_dice: '1d6+2', damage_type: 'slashing', range: '5ft' } },
];

const BONUS_ACTION_FIELDS: FieldDef[] = [
  { key: 'name', label: 'Name', type: 'text' },
  { key: 'description', label: 'Description', type: 'textarea', optional: true },
  { key: 'uses_per_rest', label: 'Uses per Rest', type: 'number', optional: true, defaultValue: '' },
];

const BONUS_ACTION_PRESETS: Preset[] = [
  { label: 'Nimble Escape', value: { name: 'Nimble Escape', description: 'The creature can take the Disengage or Hide action as a bonus action on each of its turns.' } },
  { label: 'Aggressive', value: { name: 'Aggressive', description: 'As a bonus action, the creature can move up to its speed toward a hostile creature that it can see.' } },
];

const REACTION_FIELDS: FieldDef[] = [
  { key: 'name', label: 'Name', type: 'text' },
  { key: 'description', label: 'Description', type: 'textarea', optional: true },
  { key: 'uses_per_rest', label: 'Uses per Rest', type: 'number', optional: true, defaultValue: '' },
];

const REACTION_PRESETS: Preset[] = [
  { label: 'Parry', value: { name: 'Parry', description: 'The creature adds 2 to its AC against one melee attack that would hit it.' } },
  { label: 'Uncanny Dodge', value: { name: 'Uncanny Dodge', description: 'When an attacker hits the creature with an attack, the creature can halve the damage.' } },
];

const TRAIT_FIELDS: FieldDef[] = [
  { key: 'name', label: 'Name', type: 'text' },
  { key: 'description', label: 'Description', type: 'textarea' },
];

const TRAIT_PRESETS: Preset[] = [
  { label: 'Darkvision', value: { name: 'Darkvision', description: 'The creature can see in darkness up to 60ft as if it were dim light.' } },
  { label: 'Pack Tactics', value: { name: 'Pack Tactics', description: 'The creature has advantage on attack rolls against a creature if at least one of its allies is adjacent to the target.' } },
  { label: 'Multiattack', value: { name: 'Multiattack', description: 'The creature makes two attacks on its turn.' } },
  { label: 'Undead Fortitude', value: { name: 'Undead Fortitude', description: 'If damage reduces the zombie to 0 HP, it must make a CON saving throw (DC 5 + damage dealt) unless the damage is radiant or a critical hit. On success, it drops to 1 HP instead.' } },
  { label: 'Keen Senses', value: { name: 'Keen Senses', description: 'The creature has advantage on Perception checks that rely on sight, hearing, or smell.' } },
  { label: 'Magic Resistance', value: { name: 'Magic Resistance', description: 'The creature has advantage on saving throws against spells and other magical effects.' } },
];

const LEG_ACTION_FIELDS: FieldDef[] = [
  { key: 'name', label: 'Name', type: 'text' },
  { key: 'cost', label: 'Cost (actions)', type: 'number', defaultValue: 1 },
  { key: 'description', label: 'Description', type: 'textarea', optional: true },
];

// ---------------------------------------------------------------------------
// Component
// ---------------------------------------------------------------------------

interface Props {
  existing?: Creature;
  onSave: () => void;
  onCancel: () => void;
}

function blankMonster() {
  return {
    creature_type: 'monster' as const,
    name: '',
    max_hp: 10, ac: 12, speed: 30,
    strength: 10, dexterity: 10, constitution: 10,
    intelligence: 10, wisdom: 10, charisma: 10,
    proficiency_bonus: 2,
    saving_throw_proficiencies: [] as string[],
    skill_proficiencies: {} as Record<string, string>,
    reactions: [] as Record<string, unknown>[],
    bonus_actions: [] as Record<string, unknown>[],
    condition_immunities: [] as string[],
    damage_resistances: [] as string[],
    damage_immunities: [] as string[],
    damage_vulnerabilities: [] as string[],
    senses: {} as Record<string, unknown>,
    languages: [] as string[],
    challenge_rating: '1/4',
    experience_points: 50,
    creature_size: 'Medium',
    creature_subtype: '',
    hit_dice: '2d8',
    actions: [] as Record<string, unknown>[],
    legendary_actions: {} as Record<string, unknown>,
    traits: [] as Record<string, unknown>[],
  };
}

const input = "w-full bg-gray-900 border border-gray-700 rounded px-2 py-1 text-white text-sm outline-none focus:border-red-500";

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div>
      <label className="block text-xs text-gray-400 mb-1">{label}</label>
      {children}
    </div>
  );
}

export default function MonsterSheet({ existing, onSave, onCancel }: Props) {
  const [xpText, setXpText] = useState(String(existing?.experience_points ?? 50));

  // Legendary actions: stored as {actions_per_round, list:[...]}
  // We split it into a top-level number + a ListEditor for the list
  const legActionsPerRound = (existing?.legendary_actions as Record<string, unknown>)?.actions_per_round;
  const legList = ((existing?.legendary_actions as Record<string, unknown>)?.list ?? []) as Record<string, unknown>[];

  const [legPerRound, setLegPerRound] = useState<number>(typeof legActionsPerRound === 'number' ? legActionsPerRound : 0);
  const [legActionList, setLegActionList] = useState<Record<string, unknown>[]>(legList);

  const [form, setForm] = useState(existing ? {
    creature_type: 'monster' as const,
    name: existing.name,
    max_hp: existing.max_hp, ac: existing.ac, speed: existing.speed,
    strength: existing.strength, dexterity: existing.dexterity, constitution: existing.constitution,
    intelligence: existing.intelligence, wisdom: existing.wisdom, charisma: existing.charisma,
    proficiency_bonus: existing.proficiency_bonus,
    saving_throw_proficiencies: existing.saving_throw_proficiencies ?? [],
    skill_proficiencies: existing.skill_proficiencies ?? {},
    reactions: (existing.reactions ?? []) as Record<string, unknown>[],
    bonus_actions: (existing.bonus_actions ?? []) as Record<string, unknown>[],
    condition_immunities: existing.condition_immunities ?? [],
    damage_resistances: existing.damage_resistances ?? [],
    damage_immunities: existing.damage_immunities ?? [],
    damage_vulnerabilities: existing.damage_vulnerabilities ?? [],
    senses: existing.senses ?? {},
    languages: existing.languages ?? [],
    challenge_rating: existing.challenge_rating ?? '1/4',
    experience_points: existing.experience_points ?? 0,
    creature_size: existing.creature_size ?? 'Medium',
    creature_subtype: existing.creature_subtype ?? '',
    hit_dice: existing.hit_dice ?? '2d8',
    actions: (existing.actions ?? []) as Record<string, unknown>[],
    legendary_actions: (existing.legendary_actions ?? {}) as Record<string, unknown>,
    traits: (existing.traits ?? []) as Record<string, unknown>[],
  } : blankMonster());

  const mut = useMutation({
    mutationFn: (data: typeof form) =>
      existing ? updateMonster(existing.id, data) : createMonster(data),
    onSuccess: onSave,
  });

  function set<K extends keyof typeof form>(k: K, v: (typeof form)[K]) {
    setForm(f => ({ ...f, [k]: v }));
  }

  function abilityMod(score: number) {
    const m = Math.floor((score - 10) / 2);
    return m >= 0 ? `+${m}` : `${m}`;
  }

  function handleSave() {
    const legendary_actions = legActionList.length > 0 || legPerRound > 0
      ? { actions_per_round: legPerRound, list: legActionList }
      : {};
    mut.mutate({ ...form, legendary_actions });
  }

  return (
    <div className="p-6 max-w-4xl mx-auto">
      <div className="flex items-center justify-between mb-6">
        <h2 className="text-xl font-bold text-red-300">
          {existing ? `Edit Monster: ${existing.name}` : 'New Monster'}
        </h2>
        <button onClick={onCancel} className="text-gray-400 hover:text-white text-sm">✕ Cancel</button>
      </div>

      <div className="space-y-6">
        {/* Identity */}
        <div className="grid grid-cols-3 gap-4">
          <Field label="Name">
            <input className={input} value={form.name} onChange={e => set('name', e.target.value)} />
          </Field>
          <Field label="Size">
            <select className={input} value={form.creature_size} onChange={e => set('creature_size', e.target.value)}>
              {SIZES.map(s => <option key={s}>{s}</option>)}
            </select>
          </Field>
          <Field label="Type (e.g. humanoid (goblinoid))">
            <input className={input} value={form.creature_subtype} onChange={e => set('creature_subtype', e.target.value)} />
          </Field>
          <Field label="Challenge Rating">
            <input className={input} value={form.challenge_rating} onChange={e => set('challenge_rating', e.target.value)} placeholder="e.g. 1/4, 1, 5" />
          </Field>
          <Field label="XP">
            <input
              className={input}
              type="text"
              inputMode="numeric"
              value={xpText}
              onChange={e => setXpText(e.target.value.replace(/[^0-9]/g, ''))}
              onBlur={() => set('experience_points', Number(xpText) || 0)}
            />
          </Field>
          <Field label="Hit Dice">
            <input className={input} value={form.hit_dice} onChange={e => set('hit_dice', e.target.value)} placeholder="e.g. 2d8+2" />
          </Field>
        </div>

        {/* Combat */}
        <div>
          <h3 className="text-sm font-semibold text-gray-400 uppercase tracking-wide mb-3">Combat</h3>
          <div className="grid grid-cols-3 gap-4">
            <Field label="Max HP">
              <input className={input} type="number" min={1} value={form.max_hp} onChange={e => set('max_hp', Number(e.target.value))} />
            </Field>
            <Field label="Armor Class">
              <input className={input} type="number" min={1} value={form.ac} onChange={e => set('ac', Number(e.target.value))} />
            </Field>
            <Field label="Speed (ft)">
              <input className={input} type="number" min={0} step={5} value={form.speed} onChange={e => set('speed', Number(e.target.value))} />
            </Field>
            <Field label="Proficiency Bonus">
              <input className={input} type="number" min={2} max={6} value={form.proficiency_bonus} onChange={e => set('proficiency_bonus', Number(e.target.value))} />
            </Field>
          </div>
        </div>

        {/* Ability Scores */}
        <div>
          <h3 className="text-sm font-semibold text-gray-400 uppercase tracking-wide mb-3">Ability Scores</h3>
          <div className="grid grid-cols-6 gap-3">
            {ABILITIES.map(ab => (
              <div key={ab} className="flex flex-col items-center bg-gray-800 rounded-lg p-3 border border-gray-700">
                <label className="text-xs text-gray-400 uppercase tracking-wide mb-1">{ab.slice(0, 3)}</label>
                <input
                  className="w-full text-center bg-transparent text-white font-bold text-lg border-b border-gray-600 outline-none"
                  type="number" min={1} max={30}
                  value={form[ab]}
                  onChange={e => set(ab, Number(e.target.value))}
                />
                <span className="text-sm text-red-300 mt-1">{abilityMod(form[ab])}</span>
                <label className="flex items-center gap-1 mt-2 text-xs text-gray-500">
                  <input
                    type="checkbox"
                    checked={form.saving_throw_proficiencies.includes(ab)}
                    onChange={() => {
                      const cur = form.saving_throw_proficiencies;
                      set('saving_throw_proficiencies', cur.includes(ab) ? cur.filter(x => x !== ab) : [...cur, ab]);
                    }}
                  />
                  Save
                </label>
              </div>
            ))}
          </div>
        </div>

        {/* Damage Modifiers */}
        <div className="grid grid-cols-2 gap-4">
          {([ ['damage_resistances', 'Resistances'], ['damage_immunities', 'Immunities'], ['damage_vulnerabilities', 'Vulnerabilities'], ['condition_immunities', 'Condition Immunities'] ] as const).map(([field, lbl]) => (
            <Field key={field} label={`${lbl} (comma-separated)`}>
              <input
                className={input}
                value={form[field].join(', ')}
                onChange={e => set(field, e.target.value.split(',').map(s => s.trim()).filter(Boolean))}
              />
            </Field>
          ))}
          <Field label="Languages (comma-separated)">
            <input className={input} value={form.languages.join(', ')} onChange={e => set('languages', e.target.value.split(',').map(s => s.trim()).filter(Boolean))} />
          </Field>
        </div>

        {/* Structured list editors */}
        <ListEditor
          label="Traits"
          value={form.traits}
          onChange={v => set('traits', v)}
          fields={TRAIT_FIELDS}
          presets={TRAIT_PRESETS}
          renderSummary={e => `${e.name}`}
        />

        <ListEditor
          label="Actions"
          value={form.actions}
          onChange={v => set('actions', v)}
          fields={ACTION_FIELDS}
          presets={ACTION_PRESETS}
          renderSummary={e => `${e.name}${e.attack_bonus !== undefined && e.attack_bonus !== '' ? ` (+${e.attack_bonus} to hit)` : ''}${e.damage_dice ? `, ${e.damage_dice} ${e.damage_type ?? ''}` : ''}`}
        />

        <ListEditor
          label="Bonus Actions"
          value={form.bonus_actions}
          onChange={v => set('bonus_actions', v)}
          fields={BONUS_ACTION_FIELDS}
          presets={BONUS_ACTION_PRESETS}
          renderSummary={e => String(e.name)}
        />

        <ListEditor
          label="Reactions"
          value={form.reactions}
          onChange={v => set('reactions', v)}
          fields={REACTION_FIELDS}
          presets={REACTION_PRESETS}
          renderSummary={e => String(e.name)}
        />

        {/* Legendary Actions */}
        <div className="space-y-2">
          <div className="flex items-center gap-4">
            <h3 className="text-sm font-semibold text-gray-400 uppercase tracking-wide">Legendary Actions</h3>
            <div className="flex items-center gap-2">
              <label className="text-xs text-gray-400">Actions/round:</label>
              <input
                className="w-16 bg-gray-900 border border-gray-700 rounded px-2 py-1 text-white text-sm outline-none focus:border-red-500"
                type="number" min={0} max={10}
                value={legPerRound}
                onChange={e => setLegPerRound(Number(e.target.value))}
              />
            </div>
          </div>
          <ListEditor
            label="Legendary Action List"
            value={legActionList}
            onChange={setLegActionList}
            fields={LEG_ACTION_FIELDS}
            renderSummary={e => `[${e.cost ?? 1}] ${e.name}`}
          />
        </div>
      </div>

      <div className="flex justify-end gap-3 mt-8">
        <button onClick={onCancel} className="px-4 py-2 text-sm text-gray-400 hover:text-white">Cancel</button>
        <button
          onClick={handleSave}
          disabled={mut.isPending}
          className="px-6 py-2 bg-red-700 hover:bg-red-600 disabled:opacity-50 rounded text-white font-medium text-sm"
        >
          {mut.isPending ? 'Saving…' : 'Save Monster'}
        </button>
      </div>
      {mut.isError && <p className="text-red-400 text-sm mt-2">Error saving monster.</p>}
    </div>
  );
}
