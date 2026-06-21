import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { getEncounters, deleteEncounter } from '../api/client';
import type { Encounter } from '../api/types';
import EncounterSetup from '../components/EncounterSetup/EncounterSetup';
import CombatView from '../components/CombatView/CombatView';

type View = 'list' | 'create' | 'edit' | 'run';

export default function EncountersPage() {
  const qc = useQueryClient();
  const [view, setView] = useState<View>('list');
  const [active, setActive] = useState<Encounter | null>(null);
  const [runId, setRunId] = useState<number | null>(null);

  const { data: encounters = [], isLoading } = useQuery({
    queryKey: ['encounters'],
    queryFn: getEncounters,
  });

  const deleteMut = useMutation({
    mutationFn: deleteEncounter,
    onMutate: async (id) => {
      await qc.cancelQueries({ queryKey: ['encounters'] });
      const previous = qc.getQueryData<Encounter[]>(['encounters']);
      qc.setQueryData<Encounter[]>(['encounters'], old => (old ?? []).filter(e => e.id !== id));
      return { previous };
    },
    onError: (_err, _id, context) => {
      if (context?.previous) qc.setQueryData(['encounters'], context.previous);
    },
    onSettled: () => qc.invalidateQueries({ queryKey: ['encounters'] }),
  });

  if (view === 'create') {
    return (
      <EncounterSetup
        onSave={() => { qc.invalidateQueries({ queryKey: ['encounters'] }); setView('list'); }}
        onCancel={() => setView('list')}
      />
    );
  }
  if (view === 'edit' && active) {
    return (
      <EncounterSetup
        existing={active}
        onSave={() => { qc.invalidateQueries({ queryKey: ['encounters'] }); setView('list'); }}
        onCancel={() => setView('list')}
      />
    );
  }
  if (view === 'run' && active) {
    return (
      <CombatView
        encounter={active}
        initialRunId={runId}
        onBack={() => { setView('list'); setRunId(null); }}
      />
    );
  }

  return (
    <div className="p-6">
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold text-amber-200">Encounters</h1>
        <button
          onClick={() => setView('create')}
          className="px-4 py-2 bg-purple-700 hover:bg-purple-600 rounded text-white text-sm font-medium"
        >
          + New Encounter
        </button>
      </div>

      {isLoading && <p className="text-gray-400">Loading…</p>}
      {encounters.length === 0 && !isLoading && (
        <p className="text-gray-500 italic">No encounters yet. Create one above.</p>
      )}

      <div className="grid gap-3">
        {encounters.map(enc => (
          <div key={enc.id} className="flex items-center justify-between bg-gray-800 rounded-lg px-4 py-3 border border-gray-700">
            <div>
              <p className="font-semibold text-white">{enc.name}</p>
              {enc.description && (
                <p className="text-sm text-gray-300 mt-0.5">{enc.description}</p>
              )}
              <p className="text-xs text-gray-400 mt-1">
                Map #{enc.map_id} · {enc.creature_placements.length} creature{enc.creature_placements.length !== 1 ? 's' : ''} · Created {new Date(enc.created_at).toLocaleDateString()}
              </p>
            </div>
            <div className="flex gap-2">
              <button
                onClick={() => { setActive(enc); setRunId(null); setView('run'); }}
                className="text-xs px-3 py-1 bg-green-800 hover:bg-green-700 rounded text-green-200 font-medium"
              >
                ▶ Run
              </button>
              <button
                onClick={() => { setActive(enc); setView('edit'); }}
                className="text-xs px-3 py-1 bg-gray-600 hover:bg-gray-500 rounded"
              >
                Edit
              </button>
              <button
                onClick={() => { if (confirm(`Delete "${enc.name}"?`)) deleteMut.mutate(enc.id); }}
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
