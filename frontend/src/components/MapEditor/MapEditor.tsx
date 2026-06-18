import { useRef, useState, useEffect, useCallback } from 'react';
import { useMutation } from '@tanstack/react-query';
import { createMap, updateMap } from '../../api/client';
import type { GameMap, MapCreate } from '../../api/types';

const CELL = 32; // pixels per cell

type DrawMode = 'object' | 'terrain' | 'erase';
type CellState = 'empty' | 'object' | 'passable_object' | 'terrain';

interface DraftObject {
  x: number; y: number;
  cell_width: number; cell_height: number;
  label: string;
  blocks_movement: boolean;
  is_difficult_terrain: boolean;
}

interface Props {
  existing?: GameMap;
  onSave: () => void;
  onCancel: () => void;
}

export default function MapEditor({ existing, onSave, onCancel }: Props) {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  const [name, setName] = useState(existing?.name ?? 'New Map');
  const [cols, setCols] = useState(existing?.width ?? 20);
  const [rows, setRows] = useState(existing?.height ?? 20);
  const [mode, setMode] = useState<DrawMode>('object');

  // Objects on the map (mutable during editing)
  const [objects, setObjects] = useState<DraftObject[]>(
    existing?.objects.map(o => ({
      x: o.x, y: o.y,
      cell_width: o.cell_width, cell_height: o.cell_height,
      label: o.label ?? '',
      blocks_movement: o.blocks_movement,
      is_difficult_terrain: o.is_difficult_terrain,
    })) ?? []
  );

  // Terrain cells as a Set of "x,y" strings
  const [terrain, setTerrain] = useState<Set<string>>(
    new Set(existing?.terrain_cells.filter(t => t.is_difficult_terrain).map(t => `${t.x},${t.y}`) ?? [])
  );

  // Object being placed (drag preview)
  const [drag, setDrag] = useState<{ startX: number; startY: number; endX: number; endY: number } | null>(null);
  const [newObjProps, setNewObjProps] = useState({ label: '', blocks_movement: true, is_difficult_terrain: false });

  // Selected object for editing
  const [selectedIdx, setSelectedIdx] = useState<number | null>(null);

  const mut = useMutation({
    mutationFn: (data: MapCreate) =>
      existing ? updateMap(existing.id, data) : createMap(data),
    onSuccess: onSave,
  });

  // Build a cell-state lookup for rendering
  const cellState = useCallback((): Map<string, CellState> => {
    const map = new Map<string, CellState>();
    for (const key of terrain) map.set(key, 'terrain');
    for (const obj of objects) {
      const state: CellState = obj.blocks_movement ? 'object' : 'passable_object';
      for (let dy = 0; dy < obj.cell_height; dy++) {
        for (let dx = 0; dx < obj.cell_width; dx++) {
          map.set(`${obj.x + dx},${obj.y + dy}`, state);
        }
      }
    }
    return map;
  }, [objects, terrain]);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    canvas.width = cols * CELL;
    canvas.height = rows * CELL;
    const ctx = canvas.getContext('2d')!;
    const states = cellState();

    ctx.clearRect(0, 0, canvas.width, canvas.height);

    // Background
    ctx.fillStyle = '#1f2937';
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    // Cells
    for (let y = 0; y < rows; y++) {
      for (let x = 0; x < cols; x++) {
        const key = `${x},${y}`;
        const state = states.get(key);
        if (state === 'object') {
          ctx.fillStyle = '#374151';
        } else if (state === 'passable_object') {
          ctx.fillStyle = '#1e3a5f';
        } else if (state === 'terrain') {
          ctx.fillStyle = '#3b2a0f';
        } else {
          ctx.fillStyle = '#1f2937';
        }
        ctx.fillRect(x * CELL, y * CELL, CELL, CELL);
      }
    }

    // Object labels
    ctx.fillStyle = '#d1d5db';
    ctx.font = '9px sans-serif';
    ctx.textAlign = 'center';
    for (const obj of objects) {
      if (obj.label) {
        ctx.fillText(
          obj.label.slice(0, 8),
          (obj.x + obj.cell_width / 2) * CELL,
          (obj.y + obj.cell_height / 2) * CELL + 4,
        );
      }
    }

    // Drag preview
    if (drag) {
      const x1 = Math.min(drag.startX, drag.endX);
      const y1 = Math.min(drag.startY, drag.endY);
      const x2 = Math.max(drag.startX, drag.endX);
      const y2 = Math.max(drag.startY, drag.endY);
      if (mode === 'object') {
        ctx.fillStyle = 'rgba(251, 191, 36, 0.3)';
      } else if (mode === 'terrain') {
        ctx.fillStyle = 'rgba(180, 120, 20, 0.4)';
      } else {
        ctx.fillStyle = 'transparent';
      }
      if (mode === 'object' || mode === 'terrain') {
        ctx.fillRect(x1 * CELL, y1 * CELL, (x2 - x1 + 1) * CELL, (y2 - y1 + 1) * CELL);
      }
    }

    // Grid lines
    ctx.strokeStyle = '#374151';
    ctx.lineWidth = 0.5;
    for (let x = 0; x <= cols; x++) {
      ctx.beginPath(); ctx.moveTo(x * CELL, 0); ctx.lineTo(x * CELL, rows * CELL); ctx.stroke();
    }
    for (let y = 0; y <= rows; y++) {
      ctx.beginPath(); ctx.moveTo(0, y * CELL); ctx.lineTo(cols * CELL, y * CELL); ctx.stroke();
    }

    // Selected object highlight
    if (selectedIdx !== null && objects[selectedIdx]) {
      const obj = objects[selectedIdx];
      ctx.strokeStyle = '#fbbf24';
      ctx.lineWidth = 2;
      ctx.strokeRect(obj.x * CELL, obj.y * CELL, obj.cell_width * CELL, obj.cell_height * CELL);
    }

    // Coordinate labels (every 5 cells)
    ctx.fillStyle = '#6b7280';
    ctx.font = '8px sans-serif';
    ctx.textAlign = 'left';
    for (let x = 0; x < cols; x += 5) {
      for (let y = 0; y < rows; y += 5) {
        ctx.fillText(`${x},${y}`, x * CELL + 2, y * CELL + 10);
      }
    }
  }, [cols, rows, objects, terrain, drag, selectedIdx, mode, cellState]);

  function cellAt(e: React.MouseEvent<HTMLCanvasElement>): [number, number] {
    const rect = canvasRef.current!.getBoundingClientRect();
    const x = Math.floor((e.clientX - rect.left) / CELL);
    const y = Math.floor((e.clientY - rect.top) / CELL);
    return [Math.max(0, Math.min(cols - 1, x)), Math.max(0, Math.min(rows - 1, y))];
  }

  function objectAt(x: number, y: number): number {
    return objects.findIndex(obj =>
      x >= obj.x && x < obj.x + obj.cell_width &&
      y >= obj.y && y < obj.y + obj.cell_height
    );
  }

  function handleMouseDown(e: React.MouseEvent<HTMLCanvasElement>) {
    const [x, y] = cellAt(e);
    if (mode === 'object') {
      // If clicking on an existing object, select it — don't start a drag
      const idx = objectAt(x, y);
      if (idx >= 0) {
        setSelectedIdx(idx);
        return;
      }
      // Otherwise deselect and start a drag for a new object
      setSelectedIdx(null);
      setDrag({ startX: x, startY: y, endX: x, endY: y });
    } else if (mode === 'terrain') {
      // Start a drag for rectangle terrain fill
      setDrag({ startX: x, startY: y, endX: x, endY: y });
    } else if (mode === 'erase') {
      setObjects(prev => prev.filter(obj =>
        !(x >= obj.x && x < obj.x + obj.cell_width && y >= obj.y && y < obj.y + obj.cell_height)
      ));
      setTerrain(prev => {
        const next = new Set(prev);
        next.delete(`${x},${y}`);
        return next;
      });
      setSelectedIdx(null);
    }
  }

  function handleMouseMove(e: React.MouseEvent<HTMLCanvasElement>) {
    if (!drag) return;
    const [x, y] = cellAt(e);
    setDrag(prev => prev ? { ...prev, endX: x, endY: y } : null);

    // Erase mode: also erase cells dragged over
    if (mode === 'erase') {
      setObjects(prev => prev.filter(obj =>
        !(x >= obj.x && x < obj.x + obj.cell_width && y >= obj.y && y < obj.y + obj.cell_height)
      ));
      setTerrain(prev => { const next = new Set(prev); next.delete(`${x},${y}`); return next; });
    }
  }

  function handleMouseUp() {
    if (drag && mode === 'object') {
      // Only create a new object if the drag covers more than a single click (moved at least one cell)
      const movedX = drag.endX !== drag.startX;
      const movedY = drag.endY !== drag.startY;
      if (movedX || movedY) {
        const x1 = Math.min(drag.startX, drag.endX);
        const y1 = Math.min(drag.startY, drag.endY);
        const x2 = Math.max(drag.startX, drag.endX);
        const y2 = Math.max(drag.startY, drag.endY);
        const newObj: DraftObject = {
          x: x1, y: y1,
          cell_width: x2 - x1 + 1,
          cell_height: y2 - y1 + 1,
          label: newObjProps.label,
          blocks_movement: newObjProps.blocks_movement,
          is_difficult_terrain: newObjProps.is_difficult_terrain,
        };
        // Use a callback so we get the current length before update
        setObjects(prev => {
          setSelectedIdx(prev.length); // select the newly added object
          return [...prev, newObj];
        });
      }
      // Single-click on empty space: deselect (already handled in mouseDown)
    } else if (drag && mode === 'terrain') {
      // Fill the rectangle with difficult terrain
      const x1 = Math.min(drag.startX, drag.endX);
      const y1 = Math.min(drag.startY, drag.endY);
      const x2 = Math.max(drag.startX, drag.endX);
      const y2 = Math.max(drag.startY, drag.endY);
      setTerrain(prev => {
        const next = new Set(prev);
        for (let y = y1; y <= y2; y++) {
          for (let x = x1; x <= x2; x++) {
            next.add(`${x},${y}`);
          }
        }
        return next;
      });
    }
    setDrag(null);
  }

  function handleSave() {
    const data: MapCreate = {
      name,
      width: cols,
      height: rows,
      objects: objects.map(o => ({
        x: o.x, y: o.y,
        cell_width: o.cell_width, cell_height: o.cell_height,
        label: o.label || undefined,
        blocks_movement: o.blocks_movement,
        is_difficult_terrain: o.is_difficult_terrain,
      })),
      terrain_cells: Array.from(terrain).map(key => {
        const [x, y] = key.split(',').map(Number);
        return { x, y, is_difficult_terrain: true };
      }),
    };
    mut.mutate(data);
  }

  const MODES: { id: DrawMode; label: string; color: string }[] = [
    { id: 'object', label: '⬛ Place Object', color: 'bg-gray-600' },
    { id: 'terrain', label: '🟫 Difficult Terrain', color: 'bg-yellow-800' },
    { id: 'erase', label: '🧹 Erase', color: 'bg-red-900' },
  ];

  return (
    <div className="p-4 flex flex-col gap-4">
      {/* Header */}
      <div className="flex items-center justify-between">
        <h2 className="text-xl font-bold text-amber-200">
          {existing ? `Edit Map: ${existing.name}` : 'New Map'}
        </h2>
        <button onClick={onCancel} className="text-gray-400 hover:text-white text-sm">✕ Cancel</button>
      </div>

      {/* Controls row */}
      <div className="flex flex-wrap gap-4 items-end">
        <div>
          <label className="block text-xs text-gray-400 mb-1">Map Name</label>
          <input
            className="bg-gray-900 border border-gray-700 rounded px-2 py-1 text-white text-sm outline-none focus:border-amber-500 w-48"
            value={name} onChange={e => setName(e.target.value)}
          />
        </div>
        <div>
          <label className="block text-xs text-gray-400 mb-1">Columns</label>
          <input
            type="number" min={5} max={60}
            className="bg-gray-900 border border-gray-700 rounded px-2 py-1 text-white text-sm outline-none w-20"
            value={cols} onChange={e => setCols(Number(e.target.value))}
          />
        </div>
        <div>
          <label className="block text-xs text-gray-400 mb-1">Rows</label>
          <input
            type="number" min={5} max={60}
            className="bg-gray-900 border border-gray-700 rounded px-2 py-1 text-white text-sm outline-none w-20"
            value={rows} onChange={e => setRows(Number(e.target.value))}
          />
        </div>
        <div className="flex gap-2">
          {MODES.map(m => (
            <button
              key={m.id}
              onClick={() => setMode(m.id)}
              className={`px-3 py-1.5 text-xs rounded font-medium transition-opacity ${m.color} ${mode === m.id ? 'opacity-100 ring-2 ring-amber-400' : 'opacity-50 hover:opacity-75'}`}
            >
              {m.label}
            </button>
          ))}
        </div>
      </div>

      {/* Object placement props (shown when in object mode) */}
      {mode === 'object' && (
        <div className="flex gap-4 items-center bg-gray-800 rounded px-4 py-2 text-sm">
          <span className="text-gray-400 text-xs">New object:</span>
          <input
            className="bg-gray-900 border border-gray-700 rounded px-2 py-1 text-white text-xs w-32"
            placeholder="Label (optional)"
            value={newObjProps.label}
            onChange={e => setNewObjProps(p => ({ ...p, label: e.target.value }))}
          />
          <label className="flex items-center gap-1 text-xs text-gray-300">
            <input
              type="checkbox"
              checked={newObjProps.blocks_movement}
              onChange={e => setNewObjProps(p => ({ ...p, blocks_movement: e.target.checked }))}
            />
            Blocks movement
          </label>
          <label className="flex items-center gap-1 text-xs text-gray-300">
            <input
              type="checkbox"
              checked={newObjProps.is_difficult_terrain}
              onChange={e => setNewObjProps(p => ({ ...p, is_difficult_terrain: e.target.checked }))}
            />
            Difficult terrain
          </label>
        </div>
      )}

      <div className="flex gap-4">
        {/* Canvas */}
        <div className="overflow-auto border border-gray-700 rounded">
          <canvas
            ref={canvasRef}
            style={{ cursor: mode === 'erase' ? 'crosshair' : 'cell' }}
            onMouseDown={handleMouseDown}
            onMouseMove={handleMouseMove}
            onMouseUp={handleMouseUp}
          />
        </div>

        {/* Selected object properties panel */}
        {selectedIdx !== null && objects[selectedIdx] && (
          <div className="w-56 bg-gray-800 rounded p-4 border border-gray-700 text-sm space-y-3 self-start">
            <h3 className="text-amber-300 font-semibold text-xs uppercase tracking-wide">Object Properties</h3>
            <div>
              <label className="block text-xs text-gray-400 mb-1">Label</label>
              <input
                className="w-full bg-gray-900 border border-gray-700 rounded px-2 py-1 text-white text-xs"
                value={objects[selectedIdx].label}
                onChange={e => setObjects(prev => prev.map((o, i) => i === selectedIdx ? { ...o, label: e.target.value } : o))}
              />
            </div>
            <div className="text-xs text-gray-400">
              Position: ({objects[selectedIdx].x}, {objects[selectedIdx].y})<br />
              Size: {objects[selectedIdx].cell_width}×{objects[selectedIdx].cell_height} cells
            </div>
            <label className="flex items-center gap-2 text-xs text-gray-300">
              <input
                type="checkbox"
                checked={objects[selectedIdx].blocks_movement}
                onChange={e => setObjects(prev => prev.map((o, i) => i === selectedIdx ? { ...o, blocks_movement: e.target.checked } : o))}
              />
              Blocks movement
            </label>
            <label className="flex items-center gap-2 text-xs text-gray-300">
              <input
                type="checkbox"
                checked={objects[selectedIdx].is_difficult_terrain}
                onChange={e => setObjects(prev => prev.map((o, i) => i === selectedIdx ? { ...o, is_difficult_terrain: e.target.checked } : o))}
              />
              Difficult terrain
            </label>
            <button
              onClick={() => { setObjects(prev => prev.filter((_, i) => i !== selectedIdx)); setSelectedIdx(null); }}
              className="text-xs px-2 py-1 bg-red-900 hover:bg-red-800 rounded w-full"
            >
              Delete Object
            </button>
          </div>
        )}
      </div>

      {/* Legend */}
      <div className="flex gap-4 text-xs text-gray-500">
        <span><span className="inline-block w-3 h-3 bg-gray-600 mr-1 align-middle" />Blocking object</span>
        <span><span className="inline-block w-3 h-3 bg-blue-900 mr-1 align-middle" />Passable object</span>
        <span><span className="inline-block w-3 h-3 bg-yellow-900 mr-1 align-middle" />Difficult terrain</span>
      </div>

      <div className="flex justify-end gap-3">
        <button onClick={onCancel} className="px-4 py-2 text-sm text-gray-400 hover:text-white">Cancel</button>
        <button
          onClick={handleSave}
          disabled={mut.isPending}
          className="px-6 py-2 bg-green-700 hover:bg-green-600 disabled:opacity-50 rounded text-white font-medium text-sm"
        >
          {mut.isPending ? 'Saving…' : 'Save Map'}
        </button>
      </div>
      {mut.isError && <p className="text-red-400 text-sm">Error saving map.</p>}
    </div>
  );
}
