import { useRef, useEffect, useState } from 'react';
import { useMutation, useQuery } from '@tanstack/react-query';
import { createRun, getRun, getMap, getCreatures, patchRun } from '../../api/client';
import type { AiMode, Encounter } from '../../api/types';

const CELL = 32;

const EVENT_COLORS: Record<string, string> = {
  round_start: 'text-amber-400 font-semibold',
  initiative: 'text-blue-400',
  move: 'text-green-400',
  attack: 'text-orange-300',
  damage: 'text-red-400',
  death: 'text-red-600 font-bold',
  spell_cast: 'text-purple-400',
  bonus_action: 'text-cyan-400',
  use_feature: 'text-yellow-300',
  disengage: 'text-teal-400',
  dodge: 'text-teal-400',
  dash: 'text-teal-400',
  skip: 'text-gray-500 italic',
  waiting_for_input: 'text-amber-300 animate-pulse',
  combat_end: 'text-amber-200 font-bold text-lg',
};

interface Props {
  encounter: Encounter;
  initialRunId: number | null;
  onBack: () => void;
}

export default function CombatView({ encounter, initialRunId, onBack }: Props) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const logRef = useRef<HTMLDivElement>(null);

  const [seed, setSeed] = useState<string>('');
  const [aiMode, setAiMode] = useState<AiMode>('simple');
  const [runId, setRunId] = useState<number | null>(initialRunId);
  const [viewRound, setViewRound] = useState<number | null>(null);
  const [manualAction, setManualAction] = useState('');

  const { data: mapData } = useQuery({
    queryKey: ['map', encounter.map_id],
    queryFn: () => getMap(encounter.map_id),
  });
  const { data: creatures = [] } = useQuery({
    queryKey: ['creatures'],
    queryFn: () => getCreatures(),
  });
  const { data: run, refetch: refetchRun } = useQuery({
    queryKey: ['run', runId],
    queryFn: () => getRun(runId!),
    enabled: runId !== null,
  });

  const startMut = useMutation({
    mutationFn: () => createRun({
      encounter_id: encounter.id,
      seed: seed ? Number(seed) : undefined,
      ai_mode: aiMode,
    }),
    onSuccess: (data) => setRunId(data.id),
  });

  const patchMut = useMutation({
    mutationFn: (data: Parameters<typeof patchRun>[1]) => patchRun(runId!, data),
    onSuccess: () => refetchRun(),
  });

  // Auto-scroll log to bottom
  useEffect(() => {
    if (logRef.current) {
      logRef.current.scrollTop = logRef.current.scrollHeight;
    }
  }, [run?.events]);

  // Draw the combat grid showing positions for a given round
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas || !mapData) return;
    canvas.width = mapData.width * CELL;
    canvas.height = mapData.height * CELL;
    const ctx = canvas.getContext('2d')!;

    ctx.fillStyle = '#1f2937';
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    // Terrain
    for (const tc of mapData.terrain_cells) {
      ctx.fillStyle = '#3b2a0f';
      ctx.fillRect(tc.x * CELL, tc.y * CELL, CELL, CELL);
    }

    // Objects
    for (const obj of mapData.objects) {
      ctx.fillStyle = obj.blocks_movement ? '#374151' : '#1e3a5f';
      ctx.fillRect(obj.x * CELL, obj.y * CELL, obj.cell_width * CELL, obj.cell_height * CELL);
    }

    // Grid lines
    ctx.strokeStyle = '#374151';
    ctx.lineWidth = 0.5;
    for (let x = 0; x <= mapData.width; x++) {
      ctx.beginPath(); ctx.moveTo(x * CELL, 0); ctx.lineTo(x * CELL, mapData.height * CELL); ctx.stroke();
    }
    for (let y = 0; y <= mapData.height; y++) {
      ctx.beginPath(); ctx.moveTo(0, y * CELL); ctx.lineTo(mapData.width * CELL, y * CELL); ctx.stroke();
    }

    if (!run) return;

    // Reconstruct creature positions from events up to the selected round
    const positions = new Map<number, [number, number]>();
    const dead = new Set<number>();

    // Start with initial positions from encounter
    for (const cp of encounter.creature_placements) {
      positions.set(cp.creature_id, [cp.start_x, cp.start_y]);
    }

    if (run.initial_state?.creatures) {
      for (const c of run.initial_state.creatures as { id: number; position: [number, number] }[]) {
        positions.set(c.id, c.position);
      }
    }

    const targetRound = viewRound ?? (run.events.length > 0 ? Math.max(...run.events.map(e => e.round_number)) : 0);

    for (const evt of run.events) {
      if (evt.round_number > targetRound) break;
      if (evt.event_type === 'move' && evt.details?.to) {
        const to = evt.details.to as [number, number];
        if (evt.actor_id) positions.set(evt.actor_id, to);
      }
      if (evt.event_type === 'death' && evt.details?.victim_id) {
        dead.add(evt.details.victim_id as number);
      }
    }

    const TEAM_COLORS: Record<string, string> = {
      players: '#3b82f6',
      monsters: '#ef4444',
      neutral: '#a78bfa',
      '': '#6b7280',
    };
    const placementTeam: Record<number, string> = {};
    for (const cp of encounter.creature_placements) {
      placementTeam[cp.creature_id] = cp.team ?? '';
    }

    for (const [cid, [x, y]] of positions) {
      const creature = creatures.find(c => c.id === cid);
      const team = placementTeam[cid] ?? '';
      const color = TEAM_COLORS[team] ?? TEAM_COLORS[''];
      const isDead = dead.has(cid);

      const cx = x * CELL + CELL / 2;
      const cy = y * CELL + CELL / 2;
      const r = CELL / 2 - 3;

      ctx.globalAlpha = isDead ? 0.3 : 1.0;
      ctx.beginPath();
      ctx.arc(cx, cy, r, 0, Math.PI * 2);
      ctx.fillStyle = color;
      ctx.fill();
      ctx.strokeStyle = '#ffffff44';
      ctx.lineWidth = 1;
      ctx.stroke();

      ctx.fillStyle = '#fff';
      ctx.font = `bold ${Math.floor(CELL * 0.3)}px sans-serif`;
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText(creature?.name.slice(0, 2).toUpperCase() ?? '??', cx, cy);
      ctx.globalAlpha = 1.0;
    }
  }, [mapData, run, viewRound, encounter, creatures]);

  const rounds = run ? [...new Set(run.events.map(e => e.round_number))].sort((a, b) => a - b) : [];
  const displayRound = viewRound ?? (rounds.at(-1) ?? 0);
  const visibleEvents = run?.events.filter(e => e.round_number <= displayRound) ?? [];

  const isPaused = run?.status === 'paused';
  const isComplete = run?.status === 'complete';

  return (
    <div className="flex flex-col h-screen bg-gray-900 text-white">
      {/* Header */}
      <div className="flex items-center justify-between px-6 py-3 border-b border-gray-700 bg-gray-800">
        <div className="flex items-center gap-3">
          <button onClick={onBack} className="text-gray-400 hover:text-white text-sm">← Back</button>
          <h1 className="text-lg font-bold text-amber-200">{encounter.name}</h1>
          {run && (
            <span className={`text-xs px-2 py-0.5 rounded font-medium ${
              isComplete ? 'bg-green-800 text-green-200' :
              isPaused ? 'bg-yellow-800 text-yellow-200' :
              run.status === 'running' ? 'bg-blue-800 text-blue-200' :
              'bg-gray-700 text-gray-300'
            }`}>
              {run.status.toUpperCase()}
            </span>
          )}
        </div>

        {run && !isComplete && (
          <div className="flex items-center gap-3">
            <label className="text-xs text-gray-400">AI Mode:</label>
            <select
              className="bg-gray-900 border border-gray-700 rounded px-2 py-1 text-white text-xs"
              value={run.ai_mode}
              onChange={e => patchMut.mutate({ ai_mode: e.target.value as AiMode })}
            >
              <option value="simple">Simple</option>
              <option value="full_5e">Full 5E</option>
              <option value="manual">Manual</option>
            </select>
          </div>
        )}
      </div>

      <div className="flex flex-1 overflow-hidden">
        {/* Left: Grid */}
        <div className="flex flex-col flex-1 overflow-auto p-4 gap-3">
          {!run ? (
            /* Run configuration */
            <div className="flex flex-col items-center justify-center h-full gap-6">
              <div className="bg-gray-800 rounded-xl p-6 border border-gray-700 w-80 space-y-4">
                <h2 className="text-center text-amber-300 font-semibold">Configure Run</h2>
                <div>
                  <label className="block text-xs text-gray-400 mb-1">Seed (optional — leave blank for random)</label>
                  <input
                    className="w-full bg-gray-900 border border-gray-700 rounded px-2 py-1 text-white text-sm"
                    type="number"
                    placeholder="e.g. 42"
                    value={seed}
                    onChange={e => setSeed(e.target.value)}
                  />
                </div>
                <div>
                  <label className="block text-xs text-gray-400 mb-1">AI Mode</label>
                  <select
                    className="w-full bg-gray-900 border border-gray-700 rounded px-2 py-1 text-white text-sm"
                    value={aiMode}
                    onChange={e => setAiMode(e.target.value as AiMode)}
                  >
                    <option value="simple">Simple (auto)</option>
                    <option value="full_5e">Full 5E (auto)</option>
                    <option value="manual">Manual (you decide each action)</option>
                  </select>
                </div>
                <button
                  onClick={() => startMut.mutate()}
                  disabled={startMut.isPending}
                  className="w-full py-2 bg-green-700 hover:bg-green-600 disabled:opacity-50 rounded font-medium"
                >
                  {startMut.isPending ? 'Running…' : '▶ Run Encounter'}
                </button>
                {startMut.isError && (
                  <p className="text-red-400 text-xs text-center">
                    Error: {(startMut.error as { response?: { data?: { detail?: string } } })?.response?.data?.detail ?? 'Unknown error starting run.'}
                  </p>
                )}
              </div>
              {/* Map preview */}
              {mapData && (
                <div className="overflow-auto border border-gray-700 rounded">
                  <canvas ref={canvasRef} />
                </div>
              )}
            </div>
          ) : (
            <>
              {/* Round scrubber */}
              {rounds.length > 0 && (
                <div className="flex items-center gap-3 text-sm">
                  <span className="text-gray-400 text-xs">Round:</span>
                  {rounds.map(r => (
                    <button
                      key={r}
                      onClick={() => setViewRound(r === (rounds.at(-1) ?? 0) ? null : r)}
                      className={`px-2 py-0.5 rounded text-xs transition-colors ${
                        r === displayRound ? 'bg-amber-600 text-white' : 'bg-gray-700 text-gray-300 hover:bg-gray-600'
                      }`}
                    >
                      {r === 0 ? 'Init' : r}
                    </button>
                  ))}
                  <span className="text-gray-500 text-xs ml-2">Seed: {run.seed ?? '—'}</span>
                </div>
              )}
              <div className="overflow-auto border border-gray-700 rounded">
                <canvas ref={canvasRef} />
              </div>

              {/* Manual action input */}
              {isPaused && run.ai_mode === 'manual' && (
                <div className="bg-gray-800 border border-amber-600 rounded p-4 space-y-2">
                  <p className="text-amber-300 text-sm font-medium">Waiting for your action (JSON):</p>
                  <textarea
                    className="w-full bg-gray-900 border border-gray-700 rounded px-2 py-1 text-white text-xs font-mono h-20 resize-none"
                    value={manualAction}
                    onChange={e => setManualAction(e.target.value)}
                    placeholder={`{"type": "attack", "target_id": 2, "attack": {"source": "unarmed"}}`}
                  />
                  <button
                    onClick={() => {
                      try {
                        const action = JSON.parse(manualAction);
                        const actorEvent = run.events.findLast(e => e.event_type === 'waiting_for_input');
                        patchMut.mutate({ pending_action: { ...action, actor_id: actorEvent?.actor_id } });
                        setManualAction('');
                      } catch {
                        alert('Invalid JSON');
                      }
                    }}
                    className="px-4 py-1.5 bg-amber-600 hover:bg-amber-500 rounded text-sm font-medium"
                  >
                    Submit Action
                  </button>
                </div>
              )}
            </>
          )}
        </div>

        {/* Right: Combat log + initiative */}
        {run && (
          <div className="w-96 flex flex-col border-l border-gray-700">
            {/* Initiative order (derived from initiative events) */}
            <div className="p-3 border-b border-gray-700 bg-gray-800">
              <h3 className="text-xs font-semibold text-gray-400 uppercase tracking-wide mb-2">Initiative Order</h3>
              <div className="space-y-1">
                {run.events
                  .filter(e => e.event_type === 'initiative')
                  .sort((a, b) => (b.details?.total as number ?? 0) - (a.details?.total as number ?? 0))
                  .map(e => {
                    const isDead = run.events.some(ev =>
                      ev.event_type === 'death' && ev.details?.victim_id === e.actor_id
                    );
                    return (
                      <div key={e.id} className={`flex justify-between text-xs px-2 py-1 rounded ${isDead ? 'opacity-30 line-through' : 'bg-gray-700'}`}>
                        <span>{e.actor_name}</span>
                        <span className="text-amber-300 font-mono">{e.details?.total as number}</span>
                      </div>
                    );
                  })}
              </div>
            </div>

            {/* Combat log */}
            <div ref={logRef} className="flex-1 overflow-y-auto p-3 space-y-1 text-xs">
              {visibleEvents.map(evt => (
                <div key={evt.id} className={`leading-relaxed ${EVENT_COLORS[evt.event_type] ?? 'text-gray-300'}`}>
                  {evt.event_type === 'round_start' && evt.round_number > 0
                    ? <div className="border-t border-gray-700 pt-1 mt-1">{evt.description}</div>
                    : evt.description
                  }
                </div>
              ))}
              {isComplete && (
                <div className="border-t border-gray-600 pt-2 mt-2 text-center text-amber-300 font-semibold">
                  ⚔ Combat Complete
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
