import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { getCreatures, deleteCreature } from '../api/client';
import type { Creature } from '../api/types';
import PCSheet from '../components/CreatureSheet/PCSheet';
import MonsterSheet from '../components/CreatureSheet/MonsterSheet';

type View = 'list' | 'create-pc' | 'create-monster' | 'edit';

export default function CreaturesPage() {
  const qc = useQueryClient();
  const [view, setView] = useState<View>('list');
  const [editing, setEditing] = useState<Creature | null>(null);

  const { data: creatures = [], isLoading } = useQuery({
    queryKey: ['creatures'],
    queryFn: () => getCreatures(),
  });

  const deleteMut = useMutation({
    mutationFn: deleteCreature,
    onMutate: async (id) => {
      await qc.cancelQueries({ queryKey: ['creatures'] });
      const previous = qc.getQueryData<Creature[]>(['creatures']);
      qc.setQueryData<Creature[]>(['creatures'], old => (old ?? []).filter(c => c.id !== id));
      return { previous };
    },
    onError: (_err, _id, context) => {
      if (context?.previous) qc.setQueryData(['creatures'], context.previous);
    },
    onSettled: () => qc.invalidateQueries({ queryKey: ['creatures'] }),
  });

  function abilityMod(score: number) {
    const mod = Math.floor((score - 10) / 2);
    return mod >= 0 ? `+${mod}` : `${mod}`;
  }

  if (view === 'create-pc') {
    return (
      <PCSheet
        onSave={() => { qc.invalidateQueries({ queryKey: ['creatures'] }); setView('list'); }}
        onCancel={() => setView('list')}
      />
    );
  }
  if (view === 'create-monster') {
    return (
      <MonsterSheet
        onSave={() => { qc.invalidateQueries({ queryKey: ['creatures'] }); setView('list'); }}
        onCancel={() => setView('list')}
      />
    );
  }
  if (view === 'edit' && editing) {
    return editing.creature_type === 'pc' ? (
      <PCSheet
        existing={editing}
        onSave={() => { qc.invalidateQueries({ queryKey: ['creatures'] }); setView('list'); }}
        onCancel={() => setView('list')}
      />
    ) : (
      <MonsterSheet
        existing={editing}
        onSave={() => { qc.invalidateQueries({ queryKey: ['creatures'] }); setView('list'); }}
        onCancel={() => setView('list')}
      />
    );
  }

  return (
    <div className="p-6">
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold text-amber-200">Creatures</h1>
        <div className="flex gap-2">
          <button
            onClick={() => setView('create-pc')}
            className="px-4 py-2 bg-blue-600 hover:bg-blue-700 rounded text-white text-sm font-medium"
          >
            + Player Character
          </button>
          <button
            onClick={() => setView('create-monster')}
            className="px-4 py-2 bg-red-700 hover:bg-red-800 rounded text-white text-sm font-medium"
          >
            + Monster
          </button>
        </div>
      </div>

      {isLoading && <p className="text-gray-400">Loading…</p>}

      {creatures.length === 0 && !isLoading && (
        <p className="text-gray-500 italic">No creatures yet. Create a Player Character or Monster above.</p>
      )}

      <div className="grid gap-3">
        {creatures.map(c => (
          <div
            key={c.id}
            className="flex items-center justify-between bg-gray-800 rounded-lg px-4 py-3 border border-gray-700"
          >
            <div className="flex items-center gap-4">
              <span className={`text-xs font-bold px-2 py-0.5 rounded uppercase tracking-wide ${
                c.creature_type === 'pc' ? 'bg-blue-700 text-blue-100' : 'bg-red-800 text-red-100'
              }`}>
                {c.creature_type === 'pc' ? 'PC' : 'Monster'}
              </span>
              <div>
                <p className="font-semibold text-white">{c.name}</p>
                <p className="text-xs text-gray-400">
                  {c.creature_type === 'pc'
                    ? `${c.race ?? ''} ${c.pc_class ?? ''} ${c.level ? `Lv.${c.level}` : ''}`.trim()
                    : `${c.creature_size ?? ''} ${c.creature_subtype ?? ''}`.trim() || 'Monster'}
                </p>
              </div>
            </div>
            <div className="flex items-center gap-6 text-sm text-gray-300">
              <span title="HP">❤ {c.max_hp}</span>
              <span title="AC">🛡 {c.ac}</span>
              <div className="flex gap-1 text-xs text-gray-400">
                {(['strength','dexterity','constitution','intelligence','wisdom','charisma'] as const).map(ab => (
                  <span key={ab} className="text-center w-8">
                    <div className="text-gray-500">{ab.slice(0,3).toUpperCase()}</div>
                    <div className="text-white font-mono">{abilityMod(c[ab])}</div>
                  </span>
                ))}
              </div>
              <div className="flex gap-2">
                <button
                  onClick={() => { setEditing(c); setView('edit'); }}
                  className="text-xs px-3 py-1 bg-gray-600 hover:bg-gray-500 rounded"
                >
                  Edit
                </button>
                <button
                  onClick={() => { if (confirm(`Delete ${c.name}?`)) deleteMut.mutate(c.id); }}
                  className="text-xs px-3 py-1 bg-red-900 hover:bg-red-800 rounded"
                >
                  Delete
                </button>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
