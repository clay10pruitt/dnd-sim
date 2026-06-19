import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { getMaps, deleteMap } from '../api/client';
import type { GameMap } from '../api/types';
import MapEditor from '../components/MapEditor/MapEditor';

type View = 'list' | 'create' | 'edit';

export default function MapsPage() {
  const qc = useQueryClient();
  const [view, setView] = useState<View>('list');
  const [editing, setEditing] = useState<GameMap | null>(null);

  const { data: maps = [], isLoading } = useQuery({
    queryKey: ['maps'],
    queryFn: getMaps,
  });

  const deleteMut = useMutation({
    mutationFn: deleteMap,
    onMutate: async (id) => {
      await qc.cancelQueries({ queryKey: ['maps'] });
      const previous = qc.getQueryData<GameMap[]>(['maps']);
      qc.setQueryData<GameMap[]>(['maps'], old => (old ?? []).filter(m => m.id !== id));
      return { previous };
    },
    onError: (_err, _id, context) => {
      if (context?.previous) qc.setQueryData(['maps'], context.previous);
    },
    onSettled: () => qc.invalidateQueries({ queryKey: ['maps'] }),
  });

  if (view === 'create') {
    return (
      <MapEditor
        onSave={() => { qc.invalidateQueries({ queryKey: ['maps'] }); setView('list'); }}
        onCancel={() => setView('list')}
      />
    );
  }
  if (view === 'edit' && editing) {
    return (
      <MapEditor
        existing={editing}
        onSave={() => { qc.invalidateQueries({ queryKey: ['maps'] }); setView('list'); }}
        onCancel={() => setView('list')}
      />
    );
  }

  return (
    <div className="p-6">
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold text-amber-200">Maps</h1>
        <button
          onClick={() => setView('create')}
          className="px-4 py-2 bg-green-700 hover:bg-green-600 rounded text-white text-sm font-medium"
        >
          + New Map
        </button>
      </div>

      {isLoading && <p className="text-gray-400">Loading…</p>}
      {maps.length === 0 && !isLoading && (
        <p className="text-gray-500 italic">No maps yet. Create one above.</p>
      )}

      <div className="grid gap-3">
        {maps.map(m => (
          <div key={m.id} className="flex items-center justify-between bg-gray-800 rounded-lg px-4 py-3 border border-gray-700">
            <div>
              <p className="font-semibold text-white">{m.name}</p>
              <p className="text-xs text-gray-400">
                {m.width}×{m.height} grid · {m.objects.length} object{m.objects.length !== 1 ? 's' : ''} · {m.terrain_cells.length} difficult terrain cell{m.terrain_cells.length !== 1 ? 's' : ''}
              </p>
            </div>
            <div className="flex gap-2">
              <button
                onClick={() => { setEditing(m); setView('edit'); }}
                className="text-xs px-3 py-1 bg-gray-600 hover:bg-gray-500 rounded"
              >
                Edit
              </button>
              <button
                onClick={() => { if (confirm(`Delete map "${m.name}"?`)) deleteMut.mutate(m.id); }}
                className="text-xs px-3 py-1 bg-red-900 hover:bg-red-800 rounded"
              >
                Delete
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
