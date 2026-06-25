import type { Creature } from '../../api/types';
import { formatPreparedSpell, type PreparedSpellDisplay } from './preparedSpells';
import type { ReplayCreatureState, ResourceRow } from './replayCreatureState';
import { hpBarColor } from './replayCreatureStats';

const ABILITIES = ['strength', 'dexterity', 'constitution', 'intelligence', 'wisdom', 'charisma'] as const;

function mod(score: number): string {
  const m = Math.floor((score - 10) / 2);
  return m >= 0 ? `+${m}` : `${m}`;
}

type Props = {
  creature: Creature;
  placementName: string;
  replayState: ReplayCreatureState;
  resourceRows: ResourceRow[];
  preparedSpells?: PreparedSpellDisplay[];
};

export function CreatureCard({
  creature,
  placementName,
  replayState,
  resourceRows,
  preparedSpells = [],
}: Props) {
  const hpRatio = replayState.hp.max > 0 ? replayState.hp.current / replayState.hp.max : 0;
  const conditions = replayState.conditions;

  return (
    <div className="w-64 shrink-0 border border-gray-600 rounded-lg bg-gray-800 p-3 text-sm overflow-y-auto max-h-full">
      <div className="flex items-center gap-2 mb-2">
        <div
          className={`w-10 h-10 rounded-full flex items-center justify-center text-lg font-bold ${
            creature.creature_type === 'pc' ? 'bg-blue-900 text-blue-200' : 'bg-red-900 text-red-200'
          }`}
        >
          {placementName.charAt(0)}
        </div>
        <div className="min-w-0">
          <div className="font-semibold truncate">{placementName}</div>
          {creature.creature_type === 'pc' && creature.pc_class && (
            <div className="text-xs text-gray-400">
              {creature.pc_class}
              {creature.level != null ? ` L${creature.level}` : ''}
            </div>
          )}
          {creature.creature_type === 'monster' && creature.challenge_rating != null && (
            <div className="text-xs text-gray-400">CR {creature.challenge_rating}</div>
          )}
        </div>
      </div>

      <div className="mb-3">
        <div className="flex justify-between text-xs text-gray-400 mb-1">
          <span>HP</span>
          <span>
            {replayState.hp.current}/{replayState.hp.max} · AC {replayState.hp.ac}
          </span>
        </div>
        <div className="h-2 bg-gray-700 rounded-full overflow-hidden">
          <div
            className={`h-full ${hpBarColor(hpRatio)}`}
            style={{ width: `${hpRatio * 100}%` }}
          />
        </div>
      </div>

      <div className="mb-3">
        <div className="text-xs font-semibold text-gray-400 mb-1">Attributes</div>
        <div className="grid grid-cols-3 gap-1 text-xs">
          {ABILITIES.map((ab) => (
            <div key={ab} className="bg-gray-700/50 rounded px-1 py-0.5 text-center">
              <div className="text-gray-500 uppercase text-[10px]">{ab.slice(0, 3)}</div>
              <div>
                {creature[ab]} ({mod(creature[ab])})
              </div>
            </div>
          ))}
        </div>
      </div>

      {resourceRows.length > 0 && (
        <div className="mb-3">
          <div className="text-xs font-semibold text-gray-400 mb-1">Resources</div>
          <div className="space-y-1">
            {resourceRows.map((r) => (
              <div key={r.label} className="flex justify-between text-xs bg-gray-700/40 rounded px-2 py-1">
                <span className="text-gray-300">{r.label}</span>
                <span className="text-amber-300 font-mono">{r.value}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {preparedSpells.length > 0 && (
        <div className="mb-3">
          <div className="text-xs font-semibold text-gray-400 mb-1">Prepared Spells</div>
          <ul className="text-xs text-gray-300 space-y-0.5">
            {preparedSpells.map((spell) => (
              <li key={`${spell.level}-${spell.name}`}>{formatPreparedSpell(spell)}</li>
            ))}
          </ul>
        </div>
      )}

      {(creature.equipment?.length ?? 0) > 0 && (
        <div className="mb-3">
          <div className="text-xs font-semibold text-gray-400 mb-1">Equipment</div>
          <ul className="text-xs text-gray-300 space-y-0.5">
            {(creature.equipment ?? [])
              .filter((e) => e.equipped)
              .map((e, i) => (
                <li key={i}>{e.name as string}</li>
              ))}
          </ul>
        </div>
      )}

      {conditions.length > 0 && (
        <div className="mb-3">
          <div className="text-xs font-semibold text-gray-400 mb-1">Conditions</div>
          <div className="flex flex-wrap gap-1">
            {conditions.map((c) => (
              <span key={c} className="text-[10px] bg-purple-900/60 text-purple-200 px-1.5 py-0.5 rounded">
                {c}
              </span>
            ))}
          </div>
        </div>
      )}

      {creature.creature_type === 'pc' &&
        replayState.conditions.includes('unconscious') &&
        replayState.hp.current <= 0 &&
        !replayState.isStable && (
          <div className="mb-3">
            <div className="text-xs font-semibold text-gray-400 mb-1">Death Saves</div>
            <div className="flex gap-4 text-xs font-mono">
              <span className="text-emerald-400">
                Successes {'●'.repeat(replayState.deathSaveSuccesses)}
                {'○'.repeat(Math.max(0, 3 - replayState.deathSaveSuccesses))}
              </span>
              <span className="text-rose-400">
                Failures {'●'.repeat(replayState.deathSaveFailures)}
                {'○'.repeat(Math.max(0, 3 - replayState.deathSaveFailures))}
              </span>
            </div>
          </div>
        )}

      {replayState.isStable && replayState.hp.current <= 0 && (
        <div className="mb-3 text-xs text-teal-400">Stable at 0 HP</div>
      )}
    </div>
  );
}
