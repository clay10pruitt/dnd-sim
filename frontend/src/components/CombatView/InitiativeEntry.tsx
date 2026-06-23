import type { Creature } from '../../api/types';
import type { ReplayCreatureState } from './replayCreatureState';
import { getResourceRows } from './replayCreatureState';
import { hpBarColor } from './replayCreatureStats';

type Props = {
  placementId: number;
  name: string;
  initiativeTotal: number;
  displayLevel: number | null;
  isActive: boolean;
  isDead: boolean;
  creature: Creature | undefined;
  replayState: ReplayCreatureState | undefined;
  expanded: boolean;
  onHover: (id: number | null) => void;
};

export function InitiativeEntry({
  placementId,
  name,
  initiativeTotal,
  displayLevel,
  isActive,
  isDead,
  creature,
  replayState,
  expanded,
  onHover,
}: Props) {
  const stats = replayState?.hp;
  const hpRatio = stats && stats.max > 0 ? stats.current / stats.max : 1;
  const resourceRows = getResourceRows(creature, replayState);

  return (
    <div
      className={`rounded px-2 py-1 transition-colors ${
        isDead
          ? 'opacity-30 line-through bg-gray-700'
          : isActive
            ? 'bg-amber-900/50 ring-2 ring-amber-400 font-semibold'
            : expanded
              ? 'bg-gray-600 ring-1 ring-gray-500'
              : 'bg-gray-700'
      }`}
      onMouseEnter={() => onHover(placementId)}
      onMouseLeave={() => onHover(null)}
    >
      <div className="flex justify-between text-xs gap-2">
        <span className="truncate">
          {name}
          {displayLevel != null && (
            <span className="ml-1.5 text-gray-400 font-normal">Lv {displayLevel}</span>
          )}
        </span>
        <span className="text-amber-300 font-mono shrink-0">{initiativeTotal}</span>
      </div>
      {stats && (
        <div className="mt-1 flex items-center gap-2">
          <div className="flex-1 min-w-0">
            <div className="h-1 bg-gray-600 rounded-full overflow-hidden">
              <div
                className={`h-full rounded-full ${hpBarColor(hpRatio)}`}
                style={{ width: `${hpRatio * 100}%` }}
              />
            </div>
          </div>
          <span className="text-[10px] text-gray-400 whitespace-nowrap">
            {stats.current}/{stats.max}
          </span>
          <span className="text-[10px] text-gray-400 whitespace-nowrap">AC {stats.ac}</span>
        </div>
      )}
      {expanded && resourceRows.length > 0 && (
        <div className="mt-2 pt-2 border-t border-gray-600 space-y-1">
          {resourceRows.map((r) => (
            <div key={r.label} className="flex justify-between text-[10px]">
              <span className="text-gray-400">{r.label}</span>
              <span className="text-amber-300 font-mono">{r.value}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
