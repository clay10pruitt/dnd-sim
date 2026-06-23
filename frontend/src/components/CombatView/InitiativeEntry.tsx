import type { ReplayCreatureState } from './replayCreatureState';
import { hpBarColor } from './replayCreatureStats';

type Props = {
  placementId: number;
  name: string;
  initiativeTotal: number;
  displayLevel: number | null;
  isActive: boolean;
  isDead: boolean;
  isFocused: boolean;
  replayState: ReplayCreatureState | undefined;
  onHover: (id: number | null) => void;
};

export function InitiativeEntry({
  placementId,
  name,
  initiativeTotal,
  displayLevel,
  isActive,
  isDead,
  isFocused,
  replayState,
  onHover,
}: Props) {
  const stats = replayState?.hp;
  const hpRatio = stats && stats.max > 0 ? stats.current / stats.max : 1;

  return (
    <div
      className={`rounded px-2 py-1 transition-colors ${
        isDead
          ? 'opacity-30 line-through bg-gray-700'
          : isActive
            ? 'bg-amber-900/50 ring-2 ring-amber-400 font-semibold'
            : isFocused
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
    </div>
  );
}
