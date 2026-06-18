import { useState } from 'react';
import { useMutation } from '@tanstack/react-query';
import { createPC, updatePC } from '../../api/client';
import type { Creature } from '../../api/types';

const ABILITIES = ['strength', 'dexterity', 'constitution', 'intelligence', 'wisdom', 'charisma'] as const;
const SKILLS = [
  'acrobatics', 'animal_handling', 'arcana', 'athletics', 'deception',
  'history', 'insight', 'intimidation', 'investigation', 'medicine',
  'nature', 'perception', 'performance', 'persuasion', 'religion',
  'sleight_of_hand', 'stealth', 'survival',
];
const ALIGNMENTS = [
  'Lawful Good', 'Neutral Good', 'Chaotic Good',
  'Lawful Neutral', 'True Neutral', 'Chaotic Neutral',
  'Lawful Evil', 'Neutral Evil', 'Chaotic Evil',
];
const CLASSES = [
  'Artificer', 'Barbarian', 'Bard', 'Cleric', 'Druid',
  'Fighter', 'Monk', 'Paladin', 'Ranger', 'Rogue',
  'Sorcerer', 'Warlock', 'Wizard',
];

type Tab = 'core' | 'personality' | 'spells' | 'equipment' | 'features';

interface Props {
  existing?: Creature;
  onSave: () => void;
  onCancel: () => void;
}

function blankPC() {
  return {
    creature_type: 'pc' as const,
    name: '', pc_class: '', pc_subclass: '', level: 1,
    race: '', background: '', alignment: 'True Neutral',
    max_hp: 10, ac: 10, speed: 30,
    strength: 10, dexterity: 10, constitution: 10,
    intelligence: 10, wisdom: 10, charisma: 10,
    proficiency_bonus: 2,
    saving_throw_proficiencies: [] as string[],
    skill_proficiencies: {} as Record<string, string>,
    reactions: [], bonus_actions: [],
    condition_immunities: [], damage_resistances: [],
    damage_immunities: [], damage_vulnerabilities: [],
    senses: {}, languages: [],
    personality_traits: '', ideals: '', bonds: '', flaws: '',
    spell_slots: {} as Record<string, { max: number; current: number }>,
    spell_list: [] as Record<string, unknown>[],
    equipment: [] as Record<string, unknown>[],
    class_features: [] as Record<string, unknown>[],
    inspiration: false, exhaustion_level: 0,
  };
}

export default function PCSheet({ existing, onSave, onCancel }: Props) {
  const [tab, setTab] = useState<Tab>('core');
  const [form, setForm] = useState(existing ? {
    creature_type: 'pc' as const,
    name: existing.name,
    pc_class: existing.pc_class ?? '',
    pc_subclass: existing.pc_subclass ?? '',
    level: existing.level ?? 1,
    race: existing.race ?? '',
    background: existing.background ?? '',
    alignment: existing.alignment ?? 'True Neutral',
    max_hp: existing.max_hp,
    ac: existing.ac,
    speed: existing.speed,
    strength: existing.strength,
    dexterity: existing.dexterity,
    constitution: existing.constitution,
    intelligence: existing.intelligence,
    wisdom: existing.wisdom,
    charisma: existing.charisma,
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
    personality_traits: existing.personality_traits ?? '',
    ideals: existing.ideals ?? '',
    bonds: existing.bonds ?? '',
    flaws: existing.flaws ?? '',
    spell_slots: (existing.spell_slots ?? {}) as Record<string, { max: number; current: number }>,
    spell_list: existing.spell_list ?? [],
    equipment: existing.equipment ?? [],
    class_features: existing.class_features ?? [],
    inspiration: existing.inspiration ?? false,
    exhaustion_level: existing.exhaustion_level ?? 0,
  } : blankPC());

  const mut = useMutation({
    mutationFn: existing
      ? (data: typeof form) => updatePC(existing.id, data)
      : (data: typeof form) => createPC(data),
    onSuccess: onSave,
  });

  function set<K extends keyof typeof form>(k: K, v: (typeof form)[K]) {
    setForm(f => ({ ...f, [k]: v }));
  }

  function abilityMod(score: number) {
    const m = Math.floor((score - 10) / 2);
    return m >= 0 ? `+${m}` : `${m}`;
  }

  function toggleSavingThrow(ab: string) {
    const cur = form.saving_throw_proficiencies;
    set('saving_throw_proficiencies', cur.includes(ab) ? cur.filter(x => x !== ab) : [...cur, ab]);
  }

  function toggleSkill(skill: string) {
    const cur = form.skill_proficiencies[skill];
    const next = { ...form.skill_proficiencies };
    if (!cur) next[skill] = 'proficient';
    else if (cur === 'proficient') next[skill] = 'expert';
    else delete next[skill];
    set('skill_proficiencies', next);
  }

  const tabs: { id: Tab; label: string }[] = [
    { id: 'core', label: 'Core Stats' },
    { id: 'personality', label: 'Personality' },
    { id: 'spells', label: 'Spells' },
    { id: 'equipment', label: 'Equipment' },
    { id: 'features', label: 'Features' },
  ];

  return (
    <div className="p-6 max-w-4xl mx-auto">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-xl font-bold text-amber-200">
          {existing ? `Edit PC: ${existing.name}` : 'New Player Character'}
        </h2>
        <button onClick={onCancel} className="text-gray-400 hover:text-white text-sm">✕ Cancel</button>
      </div>

      {/* Tabs */}
      <div className="flex gap-1 mb-6 border-b border-gray-700">
        {tabs.map(t => (
          <button
            key={t.id}
            onClick={() => setTab(t.id)}
            className={`px-4 py-2 text-sm font-medium rounded-t transition-colors ${
              tab === t.id
                ? 'bg-gray-800 text-amber-300 border-b-2 border-amber-400'
                : 'text-gray-400 hover:text-white'
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {/* Core Stats Tab */}
      {tab === 'core' && (
        <div className="space-y-6">
          {/* Identity */}
          <div className="grid grid-cols-2 gap-4">
            <Field label="Name">
              <input className={input} value={form.name} onChange={e => set('name', e.target.value)} />
            </Field>
            <Field label="Race">
              <input className={input} value={form.race} onChange={e => set('race', e.target.value)} />
            </Field>
            <Field label="Class">
              <select className={input} value={form.pc_class} onChange={e => set('pc_class', e.target.value)}>
                <option value="">— Select —</option>
                {CLASSES.map(c => <option key={c}>{c}</option>)}
              </select>
            </Field>
            <Field label="Subclass">
              <input className={input} value={form.pc_subclass} onChange={e => set('pc_subclass', e.target.value)} placeholder="e.g. Way of the Open Hand" />
            </Field>
            <Field label="Level">
              <input className={input} type="number" min={1} max={20} value={form.level} onChange={e => set('level', Number(e.target.value))} />
            </Field>
            <Field label="Background">
              <input className={input} value={form.background} onChange={e => set('background', e.target.value)} />
            </Field>
            <Field label="Alignment">
              <select className={input} value={form.alignment} onChange={e => set('alignment', e.target.value)}>
                {ALIGNMENTS.map(a => <option key={a}>{a}</option>)}
              </select>
            </Field>
            <Field label="Proficiency Bonus">
              <input className={input} type="number" min={2} max={6} value={form.proficiency_bonus} onChange={e => set('proficiency_bonus', Number(e.target.value))} />
            </Field>
          </div>

          {/* Combat Stats */}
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
                  <span className="text-sm text-amber-300 mt-1">{abilityMod(form[ab])}</span>
                  <label className="flex items-center gap-1 mt-2 text-xs text-gray-500">
                    <input
                      type="checkbox"
                      checked={form.saving_throw_proficiencies.includes(ab)}
                      onChange={() => toggleSavingThrow(ab)}
                    />
                    Save
                  </label>
                </div>
              ))}
            </div>
          </div>

          {/* Skills */}
          <div>
            <h3 className="text-sm font-semibold text-gray-400 uppercase tracking-wide mb-3">Skills <span className="text-gray-600 normal-case font-normal text-xs">(click to cycle: none → prof → expert)</span></h3>
            <div className="grid grid-cols-3 gap-2">
              {SKILLS.map(skill => {
                const prof = form.skill_proficiencies[skill];
                return (
                  <button
                    key={skill}
                    type="button"
                    onClick={() => toggleSkill(skill)}
                    className={`text-left text-xs px-3 py-1.5 rounded border transition-colors ${
                      prof === 'expert' ? 'border-amber-400 bg-amber-900/30 text-amber-200'
                        : prof === 'proficient' ? 'border-blue-500 bg-blue-900/30 text-blue-200'
                        : 'border-gray-700 text-gray-400 hover:border-gray-500'
                    }`}
                  >
                    {prof === 'expert' ? '★ ' : prof === 'proficient' ? '● ' : '○ '}
                    {skill.replace(/_/g, ' ')}
                  </button>
                );
              })}
            </div>
          </div>
        </div>
      )}

      {/* Personality Tab */}
      {tab === 'personality' && (
        <div className="grid grid-cols-2 gap-4">
          {(['personality_traits', 'ideals', 'bonds', 'flaws'] as const).map(field => (
            <Field key={field} label={field.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase())}>
              <textarea
                className={`${input} h-24 resize-none`}
                value={form[field]}
                onChange={e => set(field, e.target.value)}
              />
            </Field>
          ))}
          <Field label="Inspiration">
            <label className="flex items-center gap-2 mt-2">
              <input type="checkbox" checked={form.inspiration} onChange={e => set('inspiration', e.target.checked)} />
              <span className="text-sm text-gray-300">Has Inspiration</span>
            </label>
          </Field>
          <Field label="Exhaustion Level (0–6)">
            <input className={input} type="number" min={0} max={6} value={form.exhaustion_level} onChange={e => set('exhaustion_level', Number(e.target.value))} />
          </Field>
        </div>
      )}

      {/* Spells Tab */}
      {tab === 'spells' && (
        <div className="space-y-4">
          <p className="text-gray-400 text-sm">Spell slots per level (max and current):</p>
          <div className="grid grid-cols-5 gap-3">
            {[1,2,3,4,5,6,7,8,9].map(lvl => {
              const slot = form.spell_slots[String(lvl)] ?? { max: 0, current: 0 };
              return (
                <div key={lvl} className="bg-gray-800 rounded p-3 border border-gray-700">
                  <div className="text-xs text-gray-400 mb-2">Level {lvl}</div>
                  <Field label="Max">
                    <input className={input} type="number" min={0} value={slot.max}
                      onChange={e => set('spell_slots', { ...form.spell_slots, [lvl]: { ...slot, max: Number(e.target.value) } })} />
                  </Field>
                  <Field label="Current">
                    <input className={input} type="number" min={0} value={slot.current}
                      onChange={e => set('spell_slots', { ...form.spell_slots, [lvl]: { ...slot, current: Number(e.target.value) } })} />
                  </Field>
                </div>
              );
            })}
          </div>
          <JsonEditor
            label="Spell List (JSON)"
            value={form.spell_list}
            onChange={v => set('spell_list', v)}
            placeholder={`[{"name": "Fireball", "level": 3, "damage_dice": "8d6", "damage_type": "fire", "concentration": false}]`}
          />
        </div>
      )}

      {/* Equipment Tab */}
      {tab === 'equipment' && (
        <JsonEditor
          label="Equipment (JSON)"
          value={form.equipment}
          onChange={v => set('equipment', v)}
          placeholder={`[{"name": "Longsword", "type": "weapon", "equipped": true, "damage_dice": "1d8", "damage_type": "slashing", "properties": ["versatile"]}]`}
        />
      )}

      {/* Features Tab */}
      {tab === 'features' && (
        <div className="space-y-4">
          <JsonEditor
            label="Class Features (JSON)"
            value={form.class_features}
            onChange={v => set('class_features', v)}
            placeholder={`[{"name": "Action Surge", "description": "...", "action_type": "action", "uses_per_rest": 1, "current_uses": 0}]`}
          />
          <JsonEditor
            label="Bonus Actions (JSON)"
            value={form.bonus_actions}
            onChange={v => set('bonus_actions', v)}
            placeholder={`[{"name": "Cunning Action", "description": "..."}]`}
          />
          <JsonEditor
            label="Reactions (JSON)"
            value={form.reactions}
            onChange={v => set('reactions', v)}
            placeholder={`[{"name": "Uncanny Dodge", "description": "..."}]`}
          />
        </div>
      )}

      <div className="flex justify-end gap-3 mt-8">
        <button onClick={onCancel} className="px-4 py-2 text-sm text-gray-400 hover:text-white">Cancel</button>
        <button
          onClick={() => mut.mutate(form)}
          disabled={mut.isPending}
          className="px-6 py-2 bg-amber-600 hover:bg-amber-500 disabled:opacity-50 rounded text-white font-medium text-sm"
        >
          {mut.isPending ? 'Saving…' : 'Save Character'}
        </button>
      </div>
      {mut.isError && <p className="text-red-400 text-sm mt-2">Error saving character.</p>}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Small helpers
// ---------------------------------------------------------------------------

const input = "w-full bg-gray-900 border border-gray-700 rounded px-2 py-1 text-white text-sm outline-none focus:border-amber-500";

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
      const parsed = JSON.parse(text);
      onChange(parsed);
      setErr('');
    } catch (e) {
      setErr('Invalid JSON');
    }
  }

  return (
    <div>
      <label className="block text-xs text-gray-400 mb-1">{label}</label>
      <textarea
        className={`w-full bg-gray-900 border ${err ? 'border-red-500' : 'border-gray-700'} rounded px-2 py-2 text-white text-xs font-mono outline-none focus:border-amber-500 h-48 resize-y`}
        value={text}
        onChange={e => setText(e.target.value)}
        onBlur={handleBlur}
        placeholder={placeholder}
      />
      {err && <p className="text-red-400 text-xs mt-1">{err}</p>}
    </div>
  );
}
