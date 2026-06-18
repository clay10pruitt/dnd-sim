import { useState } from 'react';
import { useMutation } from '@tanstack/react-query';
import { createMonster, updateMonster } from '../../api/client';
import type { Creature } from '../../api/types';

const ABILITIES = ['strength', 'dexterity', 'constitution', 'intelligence', 'wisdom', 'charisma'] as const;
const SIZES = ['Tiny', 'Small', 'Medium', 'Large', 'Huge', 'Gargantuan'];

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

function JsonEditor({
  label, value, onChange, placeholder,
}: {
  label: string;
  value: unknown;
  onChange: (v: Record<string, unknown>[]) => void;
  placeholder?: string;
}) {
  const [text, setText] = useState(JSON.stringify(value, null, 2));
  const [err, setErr] = useState('');

  function handleBlur() {
    try {
      onChange(JSON.parse(text));
      setErr('');
    } catch {
      setErr('Invalid JSON');
    }
  }

  return (
    <div>
      <label className="block text-xs text-gray-400 mb-1">{label}</label>
      <textarea
        className={`w-full bg-gray-900 border ${err ? 'border-red-500' : 'border-gray-700'} rounded px-2 py-2 text-white text-xs font-mono outline-none focus:border-red-500 h-40 resize-y`}
        value={text}
        onChange={e => setText(e.target.value)}
        onBlur={handleBlur}
        placeholder={placeholder}
      />
      {err && <p className="text-red-400 text-xs mt-1">{err}</p>}
    </div>
  );
}

export default function MonsterSheet({ existing, onSave, onCancel }: Props) {
  const [form, setForm] = useState(existing ? {
    creature_type: 'monster' as const,
    name: existing.name,
    max_hp: existing.max_hp, ac: existing.ac, speed: existing.speed,
    strength: existing.strength, dexterity: existing.dexterity, constitution: existing.constitution,
    intelligence: existing.intelligence, wisdom: existing.wisdom, charisma: existing.charisma,
    proficiency_bonus: existing.proficiency_bonus,
    saving_throw_proficiencies: existing.saving_throw_proficiencies ?? [],
    skill_proficiencies: existing.skill_proficiencies ?? {},
    reactions: existing.reactions ?? [],
    bonus_actions: existing.bonus_actions ?? [],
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
    actions: existing.actions ?? [],
    legendary_actions: existing.legendary_actions ?? {},
    traits: existing.traits ?? [],
  } : blankMonster());

  const mut = useMutation({
    mutationFn: existing
      ? (data: typeof form) => updateMonster(existing.id, data)
      : (data: typeof form) => createMonster(data),
    onSuccess: onSave,
  });

  function set<K extends keyof typeof form>(k: K, v: (typeof form)[K]) {
    setForm(f => ({ ...f, [k]: v }));
  }

  function abilityMod(score: number) {
    const m = Math.floor((score - 10) / 2);
    return m >= 0 ? `+${m}` : `${m}`;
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
            <input className={input} type="number" min={0} value={form.experience_points ?? 0} onChange={e => set('experience_points', Number(e.target.value))} />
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
          {([ ['damage_resistances', 'Resistances'], ['damage_immunities', 'Immunities'], ['damage_vulnerabilities', 'Vulnerabilities'], ['condition_immunities', 'Condition Immunities'] ] as const).map(([field, label]) => (
            <Field key={field} label={`${label} (comma-separated)`}>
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

        {/* JSON Fields */}
        <div className="grid grid-cols-1 gap-4">
          <JsonEditor
            label="Actions (JSON)"
            value={form.actions}
            onChange={v => set('actions', v)}
            placeholder={`[{"name": "Bite", "attack_bonus": 4, "damage_dice": "1d6+2", "damage_type": "piercing", "range": "5ft"}]`}
          />
          <JsonEditor
            label="Bonus Actions (JSON)"
            value={form.bonus_actions}
            onChange={v => set('bonus_actions', v)}
            placeholder={`[{"name": "Nimble Escape", "description": "..."}]`}
          />
          <JsonEditor
            label="Reactions (JSON)"
            value={form.reactions}
            onChange={v => set('reactions', v)}
            placeholder={`[{"name": "Parry", "description": "..."}]`}
          />
          <JsonEditor
            label="Traits (JSON)"
            value={form.traits}
            onChange={v => set('traits', v)}
            placeholder={`[{"name": "Multiattack", "description": "The creature makes two attacks."}, {"name": "Pack Tactics", "description": "..."}]`}
          />
          <JsonEditor
            label="Legendary Actions (JSON)"
            value={form.legendary_actions}
            onChange={v => set('legendary_actions', v as unknown as Record<string, unknown>)}
            placeholder={`{"actions_per_round": 3, "list": [{"name": "Cantrip", "cost": 1, "description": "..."}]}`}
          />
        </div>
      </div>

      <div className="flex justify-end gap-3 mt-8">
        <button onClick={onCancel} className="px-4 py-2 text-sm text-gray-400 hover:text-white">Cancel</button>
        <button
          onClick={() => mut.mutate(form)}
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
