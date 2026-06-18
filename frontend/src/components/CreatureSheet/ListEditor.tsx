/**
 * ListEditor — reusable component for editing a list of JSON objects via
 * structured form fields instead of raw JSON.
 *
 * Shows a list of existing entries (with Edit/Remove), an "Add" button that
 * expands an inline form, optional preset buttons, and a collapsed
 * "Edit as JSON" toggle for power users.
 */
import { useState } from 'react';

export interface FieldDef {
  key: string;
  label: string;
  type: 'text' | 'number' | 'select' | 'boolean' | 'textarea';
  options?: string[];       // for 'select'
  optional?: boolean;
  placeholder?: string;
  defaultValue?: unknown;
}

export interface Preset {
  label: string;
  value: Record<string, unknown>;
}

interface Props {
  label: string;
  value: Record<string, unknown>[];
  onChange: (v: Record<string, unknown>[]) => void;
  fields: FieldDef[];
  presets?: Preset[];
  /** Renders a one-line summary of an entry for the list view */
  renderSummary?: (entry: Record<string, unknown>) => string;
}

function blankEntry(fields: FieldDef[]): Record<string, unknown> {
  const entry: Record<string, unknown> = {};
  for (const f of fields) {
    entry[f.key] = f.defaultValue ?? (
      f.type === 'number' ? 0
        : f.type === 'boolean' ? false
        : ''
    );
  }
  return entry;
}

const inp = "w-full bg-gray-900 border border-gray-700 rounded px-2 py-1 text-white text-xs outline-none focus:border-amber-500";

export default function ListEditor({ label, value, onChange, fields, presets, renderSummary }: Props) {
  const [expanded, setExpanded] = useState(false);       // show Add form
  const [editIdx, setEditIdx] = useState<number | null>(null); // editing existing
  const [draft, setDraft] = useState<Record<string, unknown>>(blankEntry(fields));
  const [showJson, setShowJson] = useState(false);
  const [jsonText, setJsonText] = useState('');
  const [jsonErr, setJsonErr] = useState('');

  function openAdd() {
    setEditIdx(null);
    setDraft(blankEntry(fields));
    setExpanded(true);
  }

  function openEdit(idx: number) {
    setEditIdx(idx);
    setDraft({ ...value[idx] });
    setExpanded(true);
  }

  function applyPreset(preset: Preset) {
    setDraft({ ...blankEntry(fields), ...preset.value });
    setEditIdx(null);
    setExpanded(true);
  }

  function commit() {
    if (editIdx !== null) {
      onChange(value.map((v, i) => (i === editIdx ? draft : v)));
    } else {
      onChange([...value, draft]);
    }
    setExpanded(false);
    setDraft(blankEntry(fields));
    setEditIdx(null);
  }

  function remove(idx: number) {
    onChange(value.filter((_, i) => i !== idx));
    if (editIdx === idx) { setExpanded(false); setEditIdx(null); }
  }

  function openJson() {
    setJsonText(JSON.stringify(value, null, 2));
    setJsonErr('');
    setShowJson(true);
  }

  function applyJson() {
    try {
      const parsed = JSON.parse(jsonText);
      onChange(parsed);
      setShowJson(false);
      setJsonErr('');
    } catch {
      setJsonErr('Invalid JSON');
    }
  }

  const defaultSummary = (entry: Record<string, unknown>) =>
    String(entry[fields[0]?.key] ?? '(unnamed)');

  return (
    <div className="border border-gray-700 rounded-lg overflow-hidden">
      {/* Header */}
      <div className="flex items-center justify-between bg-gray-800 px-3 py-2">
        <span className="text-xs font-semibold text-gray-300 uppercase tracking-wide">{label}</span>
        <div className="flex gap-2">
          <button
            type="button"
            onClick={openAdd}
            className="text-xs px-2 py-0.5 bg-amber-700 hover:bg-amber-600 rounded text-white"
          >
            + Add
          </button>
          <button
            type="button"
            onClick={openJson}
            className="text-xs px-2 py-0.5 bg-gray-600 hover:bg-gray-500 rounded text-gray-300"
          >
            JSON
          </button>
        </div>
      </div>

      {/* Presets */}
      {presets && presets.length > 0 && (
        <div className="flex flex-wrap gap-1.5 px-3 py-2 border-b border-gray-700 bg-gray-850">
          <span className="text-xs text-gray-500 self-center">Presets:</span>
          {presets.map(p => (
            <button
              key={p.label}
              type="button"
              onClick={() => applyPreset(p)}
              className="text-xs px-2 py-0.5 bg-gray-700 hover:bg-gray-600 border border-gray-600 rounded text-gray-200"
            >
              {p.label}
            </button>
          ))}
        </div>
      )}

      {/* Entry list */}
      {value.length > 0 && (
        <ul className="divide-y divide-gray-700">
          {value.map((entry, i) => (
            <li key={i} className="flex items-center justify-between px-3 py-1.5 bg-gray-900 text-xs">
              <span className="text-gray-300 truncate max-w-xs">
                {renderSummary ? renderSummary(entry) : defaultSummary(entry)}
              </span>
              <div className="flex gap-1.5 shrink-0 ml-2">
                <button
                  type="button"
                  onClick={() => openEdit(i)}
                  className="px-2 py-0.5 bg-gray-700 hover:bg-gray-600 rounded"
                >
                  Edit
                </button>
                <button
                  type="button"
                  onClick={() => remove(i)}
                  className="px-2 py-0.5 bg-red-900 hover:bg-red-800 rounded text-red-200"
                >
                  Remove
                </button>
              </div>
            </li>
          ))}
        </ul>
      )}

      {value.length === 0 && !expanded && (
        <p className="text-xs text-gray-600 italic px-3 py-2">None yet.</p>
      )}

      {/* Inline add/edit form */}
      {expanded && (
        <div className="border-t border-amber-700 bg-gray-900 p-3 space-y-2">
          <p className="text-xs text-amber-400 font-medium">{editIdx !== null ? 'Edit entry' : 'New entry'}</p>
          <div className="grid grid-cols-2 gap-2">
            {fields.map(f => (
              <div key={f.key} className={f.type === 'textarea' ? 'col-span-2' : ''}>
                <label className="block text-xs text-gray-400 mb-0.5">
                  {f.label}{f.optional && <span className="text-gray-600 ml-1">(optional)</span>}
                </label>
                {f.type === 'select' ? (
                  <select
                    className={inp}
                    value={String(draft[f.key] ?? '')}
                    onChange={e => setDraft(d => ({ ...d, [f.key]: e.target.value }))}
                  >
                    {f.optional && <option value="">—</option>}
                    {f.options?.map(o => <option key={o} value={o}>{o}</option>)}
                  </select>
                ) : f.type === 'boolean' ? (
                  <label className="flex items-center gap-2 text-xs text-gray-300 mt-1">
                    <input
                      type="checkbox"
                      checked={Boolean(draft[f.key])}
                      onChange={e => setDraft(d => ({ ...d, [f.key]: e.target.checked }))}
                    />
                    {f.label}
                  </label>
                ) : f.type === 'textarea' ? (
                  <textarea
                    className={`${inp} h-16 resize-none`}
                    value={String(draft[f.key] ?? '')}
                    placeholder={f.placeholder}
                    onChange={e => setDraft(d => ({ ...d, [f.key]: e.target.value }))}
                  />
                ) : (
                  <input
                    className={inp}
                    type={f.type}
                    value={String(draft[f.key] ?? '')}
                    placeholder={f.placeholder}
                    onChange={e => setDraft(d => ({
                      ...d,
                      [f.key]: f.type === 'number' ? (e.target.value === '' ? '' : Number(e.target.value)) : e.target.value,
                    }))}
                  />
                )}
              </div>
            ))}
          </div>
          <div className="flex gap-2 justify-end pt-1">
            <button
              type="button"
              onClick={() => { setExpanded(false); setEditIdx(null); }}
              className="text-xs px-3 py-1 text-gray-400 hover:text-white"
            >
              Cancel
            </button>
            <button
              type="button"
              onClick={commit}
              className="text-xs px-3 py-1 bg-amber-700 hover:bg-amber-600 rounded text-white"
            >
              {editIdx !== null ? 'Update' : 'Add'}
            </button>
          </div>
        </div>
      )}

      {/* JSON editor modal */}
      {showJson && (
        <div className="border-t border-gray-600 bg-gray-900 p-3 space-y-2">
          <p className="text-xs text-gray-400 font-medium">Edit as JSON</p>
          <textarea
            className={`w-full bg-gray-950 border ${jsonErr ? 'border-red-500' : 'border-gray-700'} rounded px-2 py-2 text-white text-xs font-mono outline-none h-36 resize-y`}
            value={jsonText}
            onChange={e => setJsonText(e.target.value)}
          />
          {jsonErr && <p className="text-red-400 text-xs">{jsonErr}</p>}
          <div className="flex gap-2 justify-end">
            <button type="button" onClick={() => setShowJson(false)} className="text-xs px-3 py-1 text-gray-400 hover:text-white">Cancel</button>
            <button type="button" onClick={applyJson} className="text-xs px-3 py-1 bg-gray-600 hover:bg-gray-500 rounded text-white">Apply JSON</button>
          </div>
        </div>
      )}
    </div>
  );
}
