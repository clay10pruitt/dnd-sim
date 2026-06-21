import { useRef, useEffect, useState } from 'react';
import { useQuery, useMutation } from '@tanstack/react-query';
import { getMaps, getCreatures, createEncounter, updateEncounter } from '../../api/client';
import type { Encounter, EncounterCreate, GameMap, Creature } from '../../api/types';

const CELL = 36;

interface Placement {
  creature_id: number;
  start_x: number;
  start_y: number;
  team: string;
}

interface Props {
  existing?: Encounter;
  onSave: () => void;
  onCancel: () => void;
}

export default function EncounterSetup({ existing, onSave, onCancel }: Props) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [name, setName] = useState(existing?.name ?? 'New Encounter');
  const [description, setDescription] = useState(existing?.description ?? '');
  const [selectedMapId, setSelectedMapId] = useState<number | null>(existing?.map_id ?? null);
  const [placements, setPlacements] = useState<Placement[]>(
    existing?.creature_placements.map(cp => ({
      creature_id: cp.creature_id,
      start_x: cp.start_x,
      start_y: cp.start_y,
      team: cp.team ?? '',
    })) ?? []
  );
  const [draggingCreatureId, setDraggingCreatureId] = useState<number | null>(null);
  const [selectedPlacementIdx, setSelectedPlacementIdx] = useState<number | null>(null);

  const { data: maps = [] } = useQuery({ queryKey: ['maps'], queryFn: getMaps });
  const { data: creatures = [] } = useQuery({ queryKey: ['creatures'], queryFn: () => getCreatures() });

  const map: GameMap | undefined = maps.find(m => m.id === selectedMapId);

  const mut = useMutation({
    mutationFn: (data: EncounterCreate) =>
      existing ? updateEncounter(existing.id, data) : createEncounter(data),
    onSuccess: onSave,
  });

  const creatureById = (id: number): Creature | undefined =>
    creatures.find(c => c.id === id);

  // Draw the map + placements
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas || !map) return;
    canvas.width = map.width * CELL;
    canvas.height = map.height * CELL;
    const ctx = canvas.getContext('2d')!;

    ctx.fillStyle = '#1f2937';
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    // Terrain cells
    for (const tc of map.terrain_cells) {
      if (tc.is_difficult_terrain) {
        ctx.fillStyle = '#3b2a0f';
        ctx.fillRect(tc.x * CELL, tc.y * CELL, CELL, CELL);
      }
    }

    // Objects
    for (const obj of map.objects) {
      ctx.fillStyle = obj.blocks_movement ? '#374151' : '#1e3a5f';
      ctx.fillRect(obj.x * CELL, obj.y * CELL, obj.cell_width * CELL, obj.cell_height * CELL);
      if (obj.label) {
        ctx.fillStyle = '#9ca3af';
        ctx.font = '9px sans-serif';
        ctx.textAlign = 'center';
        ctx.fillText(
          obj.label.slice(0, 8),
          (obj.x + obj.cell_width / 2) * CELL,
          (obj.y + obj.cell_height / 2) * CELL + 4,
        );
      }
    }

    // Grid
    ctx.strokeStyle = '#374151';
    ctx.lineWidth = 0.5;
    for (let x = 0; x <= map.width; x++) {
      ctx.beginPath(); ctx.moveTo(x * CELL, 0); ctx.lineTo(x * CELL, map.height * CELL); ctx.stroke();
    }
    for (let y = 0; y <= map.height; y++) {
      ctx.beginPath(); ctx.moveTo(0, y * CELL); ctx.lineTo(map.width * CELL, y * CELL); ctx.stroke();
    }

    // Creature tokens
    const TEAM_COLORS: Record<string, string> = {
      players: '#3b82f6',
      monsters: '#ef4444',
      neutral: '#a78bfa',
      '': '#6b7280',
    };

    for (let i = 0; i < placements.length; i++) {
      const p = placements[i];
      const creature = creatureById(p.creature_id);
      const color = TEAM_COLORS[p.team] ?? TEAM_COLORS[''];
      const cx = p.start_x * CELL + CELL / 2;
      const cy = p.start_y * CELL + CELL / 2;
      const r = CELL / 2 - 3;

      ctx.beginPath();
      ctx.arc(cx, cy, r, 0, Math.PI * 2);
      ctx.fillStyle = i === selectedPlacementIdx ? color : color + '99';
      ctx.fill();
      ctx.strokeStyle = i === selectedPlacementIdx ? '#fbbf24' : '#ffffff33';
      ctx.lineWidth = i === selectedPlacementIdx ? 2 : 1;
      ctx.stroke();

      if (creature) {
        ctx.fillStyle = '#fff';
        ctx.font = `bold ${Math.floor(CELL * 0.35)}px sans-serif`;
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillText(creature.name.slice(0, 2).toUpperCase(), cx, cy);
      }
    }
  }, [map, placements, selectedPlacementIdx]);

  function cellAt(e: React.MouseEvent<HTMLCanvasElement>): [number, number] {
    const rect = canvasRef.current!.getBoundingClientRect();
    return [
      Math.floor((e.clientX - rect.left) / CELL),
      Math.floor((e.clientY - rect.top) / CELL),
    ];
  }

  function handleCanvasClick(e: React.MouseEvent<HTMLCanvasElement>) {
    const [x, y] = cellAt(e);

    // If dragging a creature from the sidebar, place it
    if (draggingCreatureId !== null) {
      setPlacements(prev => [...prev, {
        creature_id: draggingCreatureId,
        start_x: x,
        start_y: y,
        team: 'monsters',
      }]);
      setDraggingCreatureId(null);
      return;
    }

    // Otherwise, select/deselect an existing placement
    const idx = placements.findIndex(p => p.start_x === x && p.start_y === y);
    setSelectedPlacementIdx(idx >= 0 ? idx : null);
  }

  const TEAMS = ['players', 'monsters', 'neutral', ''];

  return (
    <div className="p-4 flex flex-col gap-4">
      <div className="flex items-center justify-between">
        <h2 className="text-xl font-bold text-amber-200">
          {existing ? `Edit: ${existing.name}` : 'New Encounter'}
        </h2>
        <button onClick={onCancel} className="text-gray-400 hover:text-white text-sm">✕ Cancel</button>
      </div>

      <div className="flex gap-4 flex-wrap items-end">
        <div>
          <label className="block text-xs text-gray-400 mb-1">Encounter Name</label>
          <input
            className="bg-gray-900 border border-gray-700 rounded px-2 py-1 text-white text-sm outline-none w-48"
            value={name} onChange={e => setName(e.target.value)}
          />
        </div>
        <div>
          <label className="block text-xs text-gray-400 mb-1">Map</label>
          <select
            className="bg-gray-900 border border-gray-700 rounded px-2 py-1 text-white text-sm outline-none"
            value={selectedMapId ?? ''}
            onChange={e => setSelectedMapId(Number(e.target.value))}
          >
            <option value="">— Select Map —</option>
            {maps.map(m => <option key={m.id} value={m.id}>{m.name} ({m.width}×{m.height})</option>)}
          </select>
        </div>
        <div className="flex-1 min-w-64">
          <label className="block text-xs text-gray-400 mb-1">Description (optional)</label>
          <textarea
            className="bg-gray-900 border border-gray-700 rounded px-2 py-1 text-white text-sm outline-none w-full resize-y min-h-[3rem]"
            value={description}
            onChange={e => setDescription(e.target.value)}
            placeholder="Tier of play, enemies, scenario notes…"
          />
        </div>
      </div>

      {selectedMapId && (
        <div className="flex gap-4">
          {/* Canvas */}
          <div className="overflow-auto border border-gray-700 rounded">
            <canvas
              ref={canvasRef}
              style={{ cursor: draggingCreatureId ? 'copy' : 'default' }}
              onClick={handleCanvasClick}
            />
          </div>

          <div className="flex flex-col gap-4 min-w-52">
            {/* Creature sidebar */}
            <div className="bg-gray-800 rounded p-3 border border-gray-700">
              <h3 className="text-xs font-semibold text-gray-400 uppercase tracking-wide mb-2">
                {draggingCreatureId ? '🎯 Click map to place' : 'Click creature to place'}
              </h3>
              <div className="space-y-1 max-h-60 overflow-y-auto">
                {creatures.map(c => (
                  <button
                    key={c.id}
                    onClick={() => setDraggingCreatureId(draggingCreatureId === c.id ? null : c.id)}
                    className={`w-full text-left text-xs px-2 py-1.5 rounded transition-colors flex items-center gap-2 ${
                      draggingCreatureId === c.id
                        ? 'bg-amber-600 text-white'
                        : 'bg-gray-700 hover:bg-gray-600 text-gray-200'
                    }`}
                  >
                    <span className={`text-xs font-bold px-1 rounded ${c.creature_type === 'pc' ? 'bg-blue-700' : 'bg-red-800'}`}>
                      {c.creature_type === 'pc' ? 'PC' : 'M'}
                    </span>
                    {c.name}
                  </button>
                ))}
              </div>
            </div>

            {/* Selected placement editor */}
            {selectedPlacementIdx !== null && placements[selectedPlacementIdx] && (
              <div className="bg-gray-800 rounded p-3 border border-amber-600 text-sm space-y-2">
                <h3 className="text-amber-300 text-xs font-semibold uppercase tracking-wide">
                  {creatureById(placements[selectedPlacementIdx].creature_id)?.name ?? 'Creature'}
                </h3>
                <div>
                  <label className="block text-xs text-gray-400 mb-1">Team</label>
                  <select
                    className="w-full bg-gray-900 border border-gray-700 rounded px-2 py-1 text-white text-xs"
                    value={placements[selectedPlacementIdx].team}
                    onChange={e => setPlacements(prev => prev.map((p, i) =>
                      i === selectedPlacementIdx ? { ...p, team: e.target.value } : p
                    ))}
                  >
                    {TEAMS.map(t => <option key={t} value={t}>{t || '(none)'}</option>)}
                  </select>
                </div>
                <div className="text-xs text-gray-400">
                  Position: ({placements[selectedPlacementIdx].start_x}, {placements[selectedPlacementIdx].start_y})
                </div>
                <button
                  onClick={() => { setPlacements(prev => prev.filter((_, i) => i !== selectedPlacementIdx)); setSelectedPlacementIdx(null); }}
                  className="w-full text-xs px-2 py-1 bg-red-900 hover:bg-red-800 rounded"
                >
                  Remove
                </button>
              </div>
            )}

            {/* Placements list */}
            <div className="bg-gray-800 rounded p-3 border border-gray-700">
              <h3 className="text-xs font-semibold text-gray-400 uppercase tracking-wide mb-2">Creatures ({placements.length})</h3>
              <div className="space-y-1 max-h-48 overflow-y-auto">
                {placements.map((p, i) => {
                  const c = creatureById(p.creature_id);
                  return (
                    <div
                      key={i}
                      onClick={() => setSelectedPlacementIdx(i === selectedPlacementIdx ? null : i)}
                      className={`text-xs px-2 py-1 rounded cursor-pointer flex justify-between ${i === selectedPlacementIdx ? 'bg-amber-800' : 'bg-gray-700 hover:bg-gray-600'}`}
                    >
                      <span>{c?.name ?? `#${p.creature_id}`}</span>
                      <span className="text-gray-400">({p.start_x},{p.start_y}) {p.team}</span>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>
        </div>
      )}

      <div className="flex justify-end gap-3">
        <button onClick={onCancel} className="px-4 py-2 text-sm text-gray-400 hover:text-white">Cancel</button>
        <button
          onClick={() => {
            if (!selectedMapId) return;
            mut.mutate({
              name,
              description: description.trim() || null,
              map_id: selectedMapId,
              creature_placements: placements.map(p => ({
                creature_id: p.creature_id,
                start_x: p.start_x,
                start_y: p.start_y,
                team: p.team || undefined,
              })),
            });
          }}
          disabled={mut.isPending || !selectedMapId}
          className="px-6 py-2 bg-purple-700 hover:bg-purple-600 disabled:opacity-50 rounded text-white font-medium text-sm"
        >
          {mut.isPending ? 'Saving…' : 'Save Encounter'}
        </button>
      </div>
      {mut.isError && <p className="text-red-400 text-sm">Error saving encounter.</p>}
    </div>
  );
}
