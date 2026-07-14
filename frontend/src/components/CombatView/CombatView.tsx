import { useRef, useEffect, useLayoutEffect, useState, useMemo } from 'react';
import { useMutation, useQuery } from '@tanstack/react-query';
import { createRun, getRun, getMap, getCreatures, getSpells } from '../../api/client';
import type { Encounter, Creature, CombatEvent } from '../../api/types';
import {
  collectDeferredDeathEventIds,
  isDeferredDeathVisible,
  damageDrainFraction,
  replayCreatureStats,
  replayDeadPlacementIds,
  replayZones,
  shouldApplyReplayEvent,
  sumTurnDamageBeforeEvent,
} from './replayCreatureStats';
import { resolveZoneCells, zoneReplayOptions } from './replayState';
import {
  formatEventDescription,
  getResourceRows,
  replayCreatureState,
  replayPositions,
} from './replayCreatureState';
import { CreatureCard } from './CreatureCard';
import {
  conditionsForCanvasChips,
  drawConditionChip,
  layoutConditionChips,
} from './conditionChips';
import { deathSavePipLabels } from './deathSavePipLabels';
import { resolvePreparedSpells } from './preparedSpells';
import { InitiativeEntry } from './InitiativeEntry';
import { getDisplayLevel } from '../../utils/displayLevel';
import {
  buildCastVisualContext,
  buildMonsterSaveVisualContext,
  type CastVisualContext,
  type DeathSaveOverlay,
  deathSaveLabelBold,
  deathSaveLabelColor,
  deathSaveOverlayFromEvent,
  filterVisibleLogEvents,
  formatDeathSaveLabel,
  formatD20RollLabel,
  getMonsterSaveEventForFeature,
  getTurnEvents,
  getTurnReplayEffectAction,
  isMonsterSaveFeatureEvent,
  isMovementPhaseEvent,
  isStealthCheckEvent,
  movementBlockEndIndex,
  needsAttackAnimation,
  needsBriefPause,
  needsDeathSaveAnimation,
  needsMonsterSaveAnimation,
  revealUpToEventIdFor,
} from './turnReplaySequence';

const GUTTER = 20; // px reserved along the top and left for grid labels
const BASE_CELL_SIZE = 56;
/** Zoom steps as percentages of BASE_CELL_SIZE (100% = default). */
const ZOOM_LEVELS = [50, 67, 75, 89, 100, 125, 150, 175, 200];

const EVENT_EMOJIS: Record<string, string> = {
  round_start: '🔔',
  initiative: '🎲',
  move: '🏃',
  attack: '⚔️',
  opportunity_attack: '⚡',
  death: '💀',
  death_save: '🩸',
  spell_cast: '✨',
  saving_throw: '🛡️',
  zone_created: '🔥',
  zone_removed: '💨',
  concentration_break: '💫',
  bonus_action: '🗡️',
  use_feature: '⭐',
  disengage: '🚶',
  dodge: '🛡️',
  dash: '💨',
  skip: '💤',
  combat_end: '🏁',
};

const EVENT_COLORS: Record<string, string> = {
  round_start: 'text-amber-400 font-semibold',
  initiative: 'text-blue-400',
  move: 'text-green-400',
  attack: 'text-orange-300',
  opportunity_attack: 'text-yellow-300',
  damage: 'text-red-400',
  death: 'text-red-600 font-bold',
  death_save: 'text-rose-400',
  spell_cast: 'text-purple-400',
  saving_throw: 'text-rose-300',
  zone_created: 'text-orange-400',
  zone_removed: 'text-gray-500',
  concentration_break: 'text-violet-300',
  bonus_action: 'text-cyan-400',
  use_feature: 'text-yellow-300',
  disengage: 'text-teal-400',
  dodge: 'text-teal-400',
  dash: 'text-teal-400',
  skip: 'text-gray-500 italic',
  combat_end: 'text-amber-200 font-bold text-lg',
};

const DIFFICULTY_LABELS: Record<number, string> = {
  1: 'Simple',
  2: 'Tactical',
  // legacy values from the old 4-tier scale
  3: 'Tactical',
  4: 'Tactical',
};

const DIFFICULTY_DESCRIPTIONS: Record<number, string> = {
  1: 'Move toward nearest enemy and attack.',
  2: 'Full tactics: threat targeting, spells, class features, flanking, survivability-aware.',
};

function difficultyLabel(d: number): string {
  return DIFFICULTY_LABELS[d] ?? 'Simple';
}

// ---------------------------------------------------------------------------
// Animation helpers
// ---------------------------------------------------------------------------

const easeInOut = (t: number) => (t < 0.5 ? 2 * t * t : -1 + (4 - 2 * t) * t);

/** Catmull-Rom spline: smooth interpolation through p1→p2 given neighbours p0, p3. */
const catmullRom = (
  p0: [number, number],
  p1: [number, number],
  p2: [number, number],
  p3: [number, number],
  t: number,
): [number, number] => {
  const t2 = t * t;
  const t3 = t2 * t;
  return [
    0.5 * (2 * p1[0] + (-p0[0] + p2[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3),
    0.5 * (2 * p1[1] + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3),
  ];
};

type AnimPhase =
  | { kind: 'idle' }
  | { kind: 'initiative'; t: number }
  | { kind: 'moving'; t: number; segStart?: number; segEnd?: number }
  | {
      kind: 'moving-hit';
      t: number;
      segStart: number;
      segEnd: number;
      damageTargetId: number;
      damageAmount: number;
    }
  | { kind: 'pausing'; t: number }
  | {
      kind: 'death_save';
      elapsedSec: number;
      overlay: DeathSaveOverlay;
      eventId?: number;
    }
  | { kind: 'attacking'; t: number; overlay?: CombatOverlay; attackEventId?: number; castVisual?: CastVisualContext | null };

type CombatOverlay = {
  actorId: number;
  targetId: number | null;
  hit: boolean;
  crit: boolean;
  fumble: boolean;
  attackBonus: number;
  skillCheck: string | null;
  skillModifier: number;
  total: number;
  damage: number;
  healing: number;
  targetDead: boolean;
  isSpell: boolean;
  isRanged: boolean;
  moverHoldCell?: [number, number];
};

function cellsEqual(a: [number, number], b: [number, number]): boolean {
  return a[0] === b[0] && a[1] === b[1];
}

function findPathIndex(path: [number, number][], cell: [number, number]): number {
  const idx = path.findIndex((p) => cellsEqual(p, cell));
  return idx >= 0 ? idx : path.length - 1;
}

/** Actions that belong to the creature whose initiative turn it is (not reactions). */
const TURN_OWNER_ACTIONS = new Set([
  'move',
  'attack',
  'spell_cast',
  'bonus_action',
  'dodge',
  'dash',
  'disengage',
  'skip',
  'use_feature',
  'hide',
  'search',
  'grapple',
  'shove',
  'death_save',
]);

function resolveTurnOwnerId(
  run: { events: CombatEvent[] },
  displayRound: number,
  displayTurn: number,
): number | null {
  const onTurn = run.events.filter(
    (e) => e.round_number === displayRound && e.turn_order === displayTurn,
  );
  const primary = onTurn.find(
    (e) => e.actor_id != null && TURN_OWNER_ACTIONS.has(e.event_type),
  );
  if (primary?.actor_id != null) return primary.actor_id;

  // Opportunity attacks are logged before the mover's move event on the same turn.
  const oa = onTurn.find((e) => e.event_type === 'opportunity_attack');
  if (oa?.details?.subject_id != null) return oa.details.subject_id as number;

  const saveEvt = onTurn.find((e) => e.event_type === 'saving_throw');
  const casterId = saveEvt?.details?.caster_id as number | undefined;
  if (casterId != null) return casterId;

  return onTurn.find((e) => e.actor_id != null)?.actor_id ?? null;
}

function overlayFromEvent(evt: CombatEvent): CombatOverlay {
  const skillCheck = isStealthCheckEvent(evt)
    ? ((evt.details?.skill as string | undefined) ?? 'stealth')
    : null;
  const roll = (evt.details?.roll as number | undefined) ?? 0;
  const stealthTotal = evt.details?.stealth_roll as number | undefined;
  const total =
    (evt.details?.total as number | undefined) ??
    stealthTotal ??
    0;
  const skillModifier =
    (evt.details?.skill_modifier as number | undefined) ??
    (skillCheck != null && roll > 0 ? total - roll : 0);
  const isSpell = evt.event_type === 'spell_cast';
  const attackMode = (evt.details?.attack_mode as string | undefined) ?? 'melee';
  const spellKind = (evt.details?.spell_kind as string | undefined) ?? '';
  const moverFrom = evt.details?.mover_from as [number, number] | undefined;
  return {
    actorId: evt.actor_id!,
    targetId: (evt.details?.subject_id as number | undefined) ?? null,
    hit: evt.details?.hit === true,
    crit: (evt.details?.crit as boolean | undefined) ?? false,
    fumble: (evt.details?.fumble as boolean | undefined) ?? false,
    attackBonus: skillCheck
      ? skillModifier
      : (evt.details?.attack_bonus as number | undefined) ?? total - roll,
    skillCheck,
    skillModifier,
    total,
    damage: (evt.details?.damage as number | undefined) ?? 0,
    healing: (evt.details?.healing as number | undefined) ?? 0,
    targetDead: (evt.details?.subject_dead as boolean | undefined) ?? false,
    isSpell,
    isRanged:
      attackMode === 'ranged' ||
      attackMode === 'thrown' ||
      (isSpell && (spellKind === 'attack' || spellKind === 'auto_hit')),
    moverHoldCell: evt.event_type === 'opportunity_attack' ? moverFrom : undefined,
  };
}

function overlayFromMonsterSaveFeature(
  featureEvt: CombatEvent,
  saveEvt: CombatEvent | null,
): CombatOverlay {
  const saved = (saveEvt?.details?.saved as boolean | undefined) ?? true;
  const damage = (saveEvt?.details?.damage as number | undefined) ?? 0;
  return {
    actorId: featureEvt.actor_id!,
    targetId: saveEvt?.actor_id ?? null,
    hit: !saved,
    crit: false,
    fumble: false,
    attackBonus: 0,
    skillCheck: null,
    skillModifier: 0,
    total: 0,
    damage,
    healing: 0,
    targetDead: (saveEvt?.details?.subject_dead as boolean | undefined) ?? false,
    isSpell: false,
    isRanged: true,
  };
}

const LABEL_LINGER_MS = 3000;
const LABEL_STAGGER_MS = 500;
const MOVE_DURATION_MS = 600;
const PAUSE_DURATION_MS = 500;
const EVENT_PAUSE_MS = 400;
const ATTACK_DURATION_MS = 400;
const INITIATIVE_DURATION_MS = LABEL_STAGGER_MS + LABEL_LINGER_MS;

/** Vertical float offset: fast rise for 0.5s, then smooth deceleration into a moderate drift. */
function labelFloatOffset(elapsedSec: number): number {
  const FAST_END = 0.5;
  const FAST_DIST = 14;
  const SLOW_RATE = 8;
  if (elapsedSec <= FAST_END) {
    const t = elapsedSec / FAST_END;
    const eased = 1 - Math.pow(1 - t, 3);
    return -FAST_DIST * eased;
  }
  const slowElapsed = elapsedSec - FAST_END;
  const blend = Math.min(1, slowElapsed / 0.3);
  const slowDist = SLOW_RATE * slowElapsed * (0.3 + 0.7 * blend);
  return -FAST_DIST - slowDist;
}

/** Alpha for a floating label: fade in quickly, hold, fade out at end of linger window. */
function labelAlpha(elapsedSec: number, lingerSec: number = LABEL_LINGER_MS / 1000): number {
  const FADE_IN = 0.12;
  const FADE_OUT = 0.35;
  if (elapsedSec < FADE_IN) return elapsedSec / FADE_IN;
  if (elapsedSec > lingerSec - FADE_OUT) return Math.max(0, (lingerSec - elapsedSec) / FADE_OUT);
  return 1;
}

function aoeColorForDamageType(damageType: string | undefined, alpha: number): string {
  if (damageType === 'fire') return `rgba(251, 146, 60, ${alpha})`;
  if (damageType === 'cold') return `rgba(147, 197, 253, ${alpha})`;
  if (damageType === 'lightning') return `rgba(250, 204, 21, ${alpha})`;
  return `rgba(167, 139, 250, ${alpha})`;
}

// ---------------------------------------------------------------------------
// Canvas helpers
// ---------------------------------------------------------------------------

/** Draw a creature's name inside a clipped circle, scaling font to fit. */
function drawCreatureLabel(
  ctx: CanvasRenderingContext2D,
  name: string,
  cx: number,
  cy: number,
  radius: number,
  cellSize: number,
) {
  const maxW = radius * 1.6;
  const words = name.split(' ');

  ctx.save();
  ctx.beginPath();
  ctx.arc(cx, cy, radius, 0, Math.PI * 2);
  ctx.clip();
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillStyle = '#fff';

  // Try single line, shrink font until it fits (min 6 px)
  let fs = Math.floor(cellSize * 0.28);
  ctx.font = `bold ${fs}px sans-serif`;
  while (fs > 6 && ctx.measureText(name).width > maxW) {
    fs--;
    ctx.font = `bold ${fs}px sans-serif`;
  }

  if (ctx.measureText(name).width <= maxW) {
    ctx.fillText(name, cx, cy);
  } else if (words.length > 1) {
    const mid = Math.ceil(words.length / 2);
    const l1 = words.slice(0, mid).join(' ');
    const l2 = words.slice(mid).join(' ');
    fs = Math.floor(cellSize * 0.22);
    ctx.font = `bold ${fs}px sans-serif`;
    while (fs > 5 && (ctx.measureText(l1).width > maxW || ctx.measureText(l2).width > maxW)) {
      fs--;
      ctx.font = `bold ${fs}px sans-serif`;
    }
    ctx.fillText(l1, cx, cy - fs * 0.7);
    ctx.fillText(l2, cx, cy + fs * 0.7);
  } else {
    ctx.fillText(name, cx, cy);
  }
  ctx.restore();
}

/** Draw a floating text label above a canvas position with a drop-shadow. */
function drawFloatingLabel(
  ctx: CanvasRenderingContext2D,
  text: string,
  cx: number,
  cy: number,
  alpha: number,
  color: string,
  fontSize: number,
  bold: boolean = false,
) {
  if (alpha <= 0) return;
  ctx.save();
  ctx.globalAlpha = Math.min(1, alpha);
  ctx.font = `${bold ? 'bold ' : ''}${fontSize}px sans-serif`;
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.shadowColor = '#000';
  ctx.shadowBlur = 5;
  ctx.fillStyle = color;
  ctx.fillText(text, cx, cy);
  ctx.restore();
}

type FloatingLabelSpec = {
  anchorKey: string;
  cx: number;
  baseY: number;
  startSec: number;
  lingerSec: number;
  text: string;
  color: string;
  fontSize: number;
  bold: boolean;
};

const LABEL_STACK_GAP = 18;
const DEFAULT_LABEL_LINGER_SEC = LABEL_LINGER_MS / 1000;

function labelAnchorKey(
  actorId: number | null | undefined,
  cx: number,
  baseY: number,
): string {
  if (actorId != null) return `a:${actorId}`;
  return `p:${Math.round(cx)}:${Math.round(baseY)}`;
}

/** Stack labels per anchor; new labels appear above, snap down when earlier ones expire. */
function drawQueuedFloatingLabels(
  ctx: CanvasRenderingContext2D,
  specs: FloatingLabelSpec[],
  currentSec: number,
) {
  const byAnchor = new Map<string, FloatingLabelSpec[]>();
  for (const spec of specs) {
    const list = byAnchor.get(spec.anchorKey) ?? [];
    list.push(spec);
    byAnchor.set(spec.anchorKey, list);
  }

  for (const group of byAnchor.values()) {
    const active = group
      .filter((spec) => {
        const elapsed = currentSec - spec.startSec;
        return elapsed > 0 && labelAlpha(elapsed, spec.lingerSec) > 0;
      })
      .sort((a, b) => a.startSec - b.startSec);

    active.forEach((spec, slot) => {
      const elapsed = currentSec - spec.startSec;
      const alpha = labelAlpha(elapsed, spec.lingerSec);
      const floatY = spec.baseY + labelFloatOffset(elapsed) - slot * LABEL_STACK_GAP;
      drawFloatingLabel(ctx, spec.text, spec.cx, floatY, alpha, spec.color, spec.fontSize, spec.bold);
    });
  }
}

// ---------------------------------------------------------------------------
// Component
// ---------------------------------------------------------------------------

interface Props {
  encounter: Encounter;
  initialRunId: number | null;
  onBack: () => void;
}

export default function CombatView({ encounter, initialRunId, onBack }: Props) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const logRef = useRef<HTMLDivElement>(null);
  const rafRef = useRef<number>(0);
  const cellSizeRef = useRef(BASE_CELL_SIZE);
  const phaseRef = useRef<AnimPhase>({ kind: 'idle' });
  const renderFrameRef = useRef<((phase: AnimPhase) => void) | null>(null);
  const attackOverlayStartMsRef = useRef<number | null>(null);
  /** Path index (0..pathEndIdx) for the active creature's in-progress movement. */
  const movementCursorRef = useRef(0);
  /** `${round}:${turn}` when movement+OA sequence finished; attack-only on effect re-run. */
  const movementCompleteKeyRef = useRef<string | null>(null);
  /** `${round}:${turn}` when attack animation + label linger finished. */
  const attackAnimCompleteKeyRef = useRef<string | null>(null);
  /** Placement IDs whose opportunity-attack damage has been animated this turn. */
  const lastAnimTurnKeyRef = useRef<string | null>(null);
  const replayControllerRef = useRef<{ turnKey: string | null; inProgress: boolean }>({
    turnKey: null,
    inProgress: false,
  });
  /** `${round}:${turn}` when the initiative animation finished. */
  const initiativeAnimCompleteKeyRef = useRef<string | null>(null);
  /** Initiative/card replay includes current-turn events only after turn animation settles. */
  const [turnReplaySettled, setTurnReplaySettled] = useState(false);
  const [revealedUpToEventId, setRevealedUpToEventId] = useState(-1);
  const revealedUpToEventIdRef = useRef(-1);
  const markTurnReplaySettledRef = useRef<(settled: boolean) => void>(() => {});

  const [seed, setSeed] = useState<string>('');
  const [difficulty, setDifficulty] = useState<number>(1);
  const [runId, setRunId] = useState<number | null>(initialRunId);
  const [viewRound, setViewRound] = useState<number | null>(null);
  const [viewTurn, setViewTurn] = useState<number | null>(null);
  const [zoomPercent, setZoomPercent] = useState(100);
  const [focusedPlacementId, setFocusedPlacementId] = useState<number | null>(null);

  const cellSize = Math.round((BASE_CELL_SIZE * zoomPercent) / 100);

  useEffect(() => {
    cellSizeRef.current = cellSize;
  }, [cellSize]);

  const { data: mapData } = useQuery({
    queryKey: ['map', encounter.map_id],
    queryFn: () => getMap(encounter.map_id),
  });
  const { data: creatures = [] } = useQuery({
    queryKey: ['creatures'],
    queryFn: () => getCreatures(),
  });
  const { data: spells = [] } = useQuery({
    queryKey: ['spells'],
    queryFn: () => getSpells(),
  });
  const { data: run } = useQuery({
    queryKey: ['run', runId],
    queryFn: () => getRun(runId!),
    enabled: runId !== null,
  });

  const startMut = useMutation({
    mutationFn: () =>
      createRun({
        encounter_id: encounter.id,
        seed: seed ? Number(seed) : undefined,
        difficulty,
      }),
    onSuccess: (data) => {
      setRunId(data.id);
      setViewRound(null);
      setViewTurn(null);
    },
  });

  const isComplete = run?.status === 'complete';

  // ---------------------------------------------------------------------------
  // Derived navigation state
  // ---------------------------------------------------------------------------

  // rounds = [0, 1, 2, ...] — excludes the synthetic End round (-1)
  const rounds = run
    ? [...new Set(run.events.map((e) => e.round_number).filter((r) => r >= 0))].sort(
        (a, b) => a - b,
      )
    : [];
  // Show "End" tab when the run is complete and a combat_end event exists at round -1
  const hasEndRound =
    isComplete && (run?.events.some((e) => e.round_number === -1) ?? false);

  const displayRound = viewRound ?? (rounds.at(0) ?? 0);

  const turnsInDisplayRound = run
    ? [
        ...new Set(
          run.events
            .filter((e) => e.round_number === displayRound && e.turn_order != null)
            .map((e) => e.turn_order!),
        ),
      ].sort((a, b) => a - b)
    : [];

  const displayTurn = viewTurn ?? turnsInDisplayRound.at(0) ?? null;
  const animTurnKey =
    displayRound != null && displayTurn != null ? `${displayRound}:${displayTurn}` : null;

  const [prevRunId, setPrevRunId] = useState(runId);
  if (runId !== prevRunId) {
    setPrevRunId(runId);
    setRevealedUpToEventId(-1);
    setTurnReplaySettled(false);
  }

  const [prevAnimTurnKey, setPrevAnimTurnKey] = useState<string | null>(animTurnKey);
  if (animTurnKey != null && animTurnKey !== prevAnimTurnKey) {
    setPrevAnimTurnKey(animTurnKey);
    setRevealedUpToEventId(-1);
    setTurnReplaySettled(false);
  }

  useEffect(() => {
    movementCursorRef.current = 0;
    movementCompleteKeyRef.current = null;
    attackAnimCompleteKeyRef.current = null;
    initiativeAnimCompleteKeyRef.current = null;
    lastAnimTurnKeyRef.current = null;
    replayControllerRef.current = { turnKey: null, inProgress: false };
    revealedUpToEventIdRef.current = -1;
  }, [runId]);

  useEffect(() => {
    if (animTurnKey != null && lastAnimTurnKeyRef.current !== animTurnKey) {
      movementCursorRef.current = 0;
      movementCompleteKeyRef.current = null;
      attackAnimCompleteKeyRef.current = null;
      initiativeAnimCompleteKeyRef.current = null;
      lastAnimTurnKeyRef.current = animTurnKey;
      replayControllerRef.current = { turnKey: null, inProgress: false };
      revealedUpToEventIdRef.current = -1;
    }
  }, [animTurnKey]);

  const isLastTurn =
    turnsInDisplayRound.length === 0 || displayTurn === turnsInDisplayRound.at(-1);
  const isFirstTurn =
    turnsInDisplayRound.length === 0 || displayTurn === turnsInDisplayRound.at(0);
  const isLastRound = displayRound === rounds.at(-1);
  const isFirstRound = displayRound === rounds.at(0);
  // atEnd: reached the last navigable position (End round, or last turn if no End round)
  const atEnd =
    displayRound === -1 || (isLastTurn && isLastRound && !hasEndRound);
  const atStart = isFirstTurn && isFirstRound && displayRound !== -1;

  const visibleEvents = useMemo(
    () =>
      run
        ? filterVisibleLogEvents(
            run.events,
            displayRound,
            displayTurn,
            turnReplaySettled,
            revealedUpToEventId,
          )
        : [],
    [run, displayRound, displayTurn, turnReplaySettled, revealedUpToEventId],
  );

  const replayProgressOptions = useMemo(
    () =>
      turnReplaySettled
        ? { includeCurrentTurn: true as const }
        : {
            includeCurrentTurn: false as const,
            currentTurnUpToEventId: revealedUpToEventId,
          },
    [turnReplaySettled, revealedUpToEventId],
  );

  const activePlacementId = useMemo(() => {
    if (!run || displayTurn == null) return null;
    return resolveTurnOwnerId(run, displayRound, displayTurn);
  }, [run, displayRound, displayTurn]);

  const creatureStats = useMemo(
    () => replayCreatureStats(run, displayRound, displayTurn),
    [run, displayRound, displayTurn],
  );

  const turnStartCreatureStats = useMemo(
    () =>
      replayCreatureStats(run, displayRound, displayTurn, { includeCurrentTurn: false }),
    [run, displayRound, displayTurn],
  );

  const replayProgressCreatureStats = useMemo(
    () => replayCreatureStats(run, displayRound, displayTurn, replayProgressOptions),
    [run, displayRound, displayTurn, replayProgressOptions],
  );

  const displayHpStats = replayProgressCreatureStats;

  const replayStateByPlacement = useMemo(
    () => replayCreatureState(run, displayRound, displayTurn, replayProgressOptions),
    [run, displayRound, displayTurn, replayProgressOptions],
  );

  const replayDeadIds = useMemo(
    () => replayDeadPlacementIds(run, displayRound, displayTurn, replayProgressOptions),
    [run, displayRound, displayTurn, replayProgressOptions],
  );

  const placementPositions = useMemo(
    () =>
      replayPositions(
        run,
        displayRound,
        displayTurn,
        encounter.creature_placements,
        replayProgressOptions,
      ),
    [run, displayRound, displayTurn, encounter.creature_placements, replayProgressOptions],
  );

  const creatureByPlacementId = useMemo(() => {
    const byTemplate = new Map(creatures.map((c) => [c.id, c]));
    const map = new Map<number, Creature>();
    for (const cp of encounter.creature_placements) {
      const template = byTemplate.get(cp.creature_id);
      if (template) map.set(cp.id, template);
    }
    return map;
  }, [creatures, encounter.creature_placements]);

  const runRef = useRef(run);
  const displayRoundRef = useRef(displayRound);
  const displayTurnRef = useRef(displayTurn);
  const turnReplaySettledRef = useRef(turnReplaySettled);
  const creatureStatsRef = useRef(creatureStats);
  const turnStartCreatureStatsRef = useRef(turnStartCreatureStats);
  const replayProgressCreatureStatsRef = useRef(replayProgressCreatureStats);
  const creatureByPlacementIdRef = useRef(creatureByPlacementId);
  const creaturePlacementsRef = useRef(encounter.creature_placements);

  const replayStateByPlacementRef = useRef(replayStateByPlacement);
  const replayDeadIdsRef = useRef(replayDeadIds);

  useLayoutEffect(() => {
    markTurnReplaySettledRef.current = setTurnReplaySettled;
    runRef.current = run;
    displayRoundRef.current = displayRound;
    displayTurnRef.current = displayTurn;
    turnReplaySettledRef.current = turnReplaySettled;
    creatureStatsRef.current = creatureStats;
    turnStartCreatureStatsRef.current = turnStartCreatureStats;
    replayProgressCreatureStatsRef.current = replayProgressCreatureStats;
    creatureByPlacementIdRef.current = creatureByPlacementId;
    creaturePlacementsRef.current = encounter.creature_placements;
    replayStateByPlacementRef.current = replayStateByPlacement;
    replayDeadIdsRef.current = replayDeadIds;
  }, [
    setTurnReplaySettled,
    run,
    displayRound,
    displayTurn,
    turnReplaySettled,
    creatureStats,
    turnStartCreatureStats,
    replayProgressCreatureStats,
    creatureByPlacementId,
    encounter.creature_placements,
    replayStateByPlacement,
    replayDeadIds,
  ]);

  const runEventCount = run?.events?.length ?? 0;

  const spellById = useMemo(() => new Map(spells.map((s) => [s.id, s])), [spells]);

  // ---------------------------------------------------------------------------
  // Navigation handlers
  // ---------------------------------------------------------------------------

  const goToRound = (r: number) => {
    setViewRound(r);
    setViewTurn(null);
  };

  const handleNext = () => {
    if (displayRound === -1) return; // already at End
    if (!isLastTurn) {
      const idx = turnsInDisplayRound.indexOf(displayTurn!);
      setViewTurn(turnsInDisplayRound[idx + 1]);
    } else if (!isLastRound) {
      const nextRound = rounds[rounds.indexOf(displayRound) + 1];
      setViewRound(nextRound);
      setViewTurn(null);
    } else if (hasEndRound) {
      setViewRound(-1);
      setViewTurn(null);
    }
  };

  const handlePrev = () => {
    // Coming back from End round: jump to last turn of last combat round
    if (displayRound === -1 && run) {
      const lastCombatRound = rounds.at(-1);
      if (lastCombatRound != null) {
        const prevTurns = [
          ...new Set(
            run.events
              .filter((e) => e.round_number === lastCombatRound && e.turn_order != null)
              .map((e) => e.turn_order!),
          ),
        ].sort((a, b) => a - b);
        setViewRound(lastCombatRound);
        setViewTurn(prevTurns.at(-1) ?? null);
      }
      return;
    }
    if (!isFirstTurn && displayTurn != null) {
      const idx = turnsInDisplayRound.indexOf(displayTurn);
      setViewTurn(turnsInDisplayRound[idx - 1]);
    } else if (!isFirstRound && run) {
      const prevRound = rounds[rounds.indexOf(displayRound) - 1];
      const prevRoundTurns = [
        ...new Set(
          run.events
            .filter((e) => e.round_number === prevRound && e.turn_order != null)
            .map((e) => e.turn_order!),
        ),
      ].sort((a, b) => a - b);
      setViewRound(prevRound);
      setViewTurn(prevRoundTurns.at(-1) ?? null);
    }
  };

  const zoomOut = () => {
    const idx = ZOOM_LEVELS.indexOf(zoomPercent);
    if (idx > 0) setZoomPercent(ZOOM_LEVELS[idx - 1]);
  };
  const zoomIn = () => {
    const idx = ZOOM_LEVELS.indexOf(zoomPercent);
    if (idx < ZOOM_LEVELS.length - 1) setZoomPercent(ZOOM_LEVELS[idx + 1]);
  };

  // ---------------------------------------------------------------------------
  // Auto-scroll log when the visible turn changes
  // ---------------------------------------------------------------------------

  useEffect(() => {
    if (logRef.current) {
      logRef.current.scrollTop = logRef.current.scrollHeight;
    }
  }, [displayRound, viewTurn, revealedUpToEventId, turnReplaySettled]);

  // Redraw at new scale without restarting turn animations.
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas || !mapData) return;
    canvas.width = mapData.width * cellSize + GUTTER;
    canvas.height = mapData.height * cellSize + GUTTER;
    renderFrameRef.current?.(phaseRef.current);
  }, [cellSize, mapData]);

  // Redraw when creature templates load (pre-run labels otherwise show "??").
  useEffect(() => {
    if (!mapData) return;
    renderFrameRef.current?.(phaseRef.current);
  }, [creatureByPlacementId, mapData]);

  // Redraw when replay scrub advances so zone overlays stay in sync with animations.
  useEffect(() => {
    if (!mapData) return;
    renderFrameRef.current?.(phaseRef.current);
  }, [turnReplaySettled, revealedUpToEventId, mapData]);

  // ---------------------------------------------------------------------------
  // Canvas: draw grid + tokens + animations
  // ---------------------------------------------------------------------------

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas || !mapData) return;

    const run = runRef.current;
    const displayRound = displayRoundRef.current;
    const displayTurn = displayTurnRef.current;
    const turnReplaySettled = turnReplaySettledRef.current;
    const creatureStats = creatureStatsRef.current;
    const turnStartCreatureStats = turnStartCreatureStatsRef.current;
    const replayProgressCreatureStats = replayProgressCreatureStatsRef.current;
    const creatureByPlacementId = creatureByPlacementIdRef.current;
    const creaturePlacements = creaturePlacementsRef.current;

    canvas.width = mapData.width * cellSizeRef.current + GUTTER;
    canvas.height = mapData.height * cellSizeRef.current + GUTTER;
    const ctx = canvas.getContext('2d')!;
    const markTurnSettled = () => {
      turnReplaySettledRef.current = true;
      markTurnReplaySettledRef.current(true);
    };

    // -------------------------------------------------------------------------
    // Build base scene state by replaying events up to current view position
    // -------------------------------------------------------------------------

    const positions = new Map<number, [number, number]>();
    const dead = new Set<number>();
    const hp = new Map<number, { current: number; max: number }>();
    const acMap = new Map<number, number>();
    const placementName: Record<number, string> = {};
    const placementTeam: Record<number, string> = {};
    const placementCreature: Record<number, number> = {};

    for (const cp of creaturePlacements) {
      positions.set(cp.id, [cp.start_x, cp.start_y]);
      placementTeam[cp.id] = cp.team ?? '';
      placementCreature[cp.id] = cp.creature_id;
    }

    if (run?.initial_state?.creatures) {
      for (const c of run.initial_state.creatures as {
        id: number;
        position: [number, number];
        name: string;
      }[]) {
        positions.set(c.id, c.position);
        placementName[c.id] = c.name;
      }
    }

    const hpSourceStats = turnReplaySettled ? creatureStats : replayProgressCreatureStats;
    for (const [id, stats] of hpSourceStats) {
      hp.set(id, { current: stats.current, max: stats.max });
      acMap.set(id, stats.ac);
    }

    if (run) {
      for (const evt of run.events) {
        const isMoveOrDeath =
          evt.event_type === 'move' || evt.event_type === 'death';
        const includeEvt = isMoveOrDeath
          ? shouldApplyReplayEvent(
              evt,
              displayRound,
              displayTurn,
              turnReplaySettled,
              turnReplaySettled ? undefined : revealedUpToEventIdRef.current,
            )
          : false;

        if (!includeEvt) {
          if (displayRound !== -1 && evt.round_number != null && evt.round_number > displayRound) {
            break;
          }
          continue;
        }

        if (evt.event_type === 'move' && evt.details?.to) {
          if (evt.actor_id) positions.set(evt.actor_id, evt.details.to as [number, number]);
        }
        if (evt.event_type === 'death' && evt.details?.subject_id) {
          dead.add(evt.details.subject_id as number);
        }
      }
    }

    // -------------------------------------------------------------------------
    // Identify animation targets for the current turn
    // -------------------------------------------------------------------------

    // activePlacementId is computed at component level

    // Collect all move events this turn for the active creature (may be multiple)
    const moveEventsThisTurn = (run?.events ?? []).filter(
      (e) =>
        e.round_number === displayRound &&
        e.turn_order === displayTurn &&
        e.event_type === 'move' &&
        e.actor_id === activePlacementId,
    );

    // Build trail waypoints.
    // If the backend logged an A* path, use it so the trail respects blocking
    // terrain (curves around walls).  Otherwise fall back to [from, to].
    // Multiple move events per turn are stitched together end-to-end.
    const trailPath: [number, number][] = [];
    for (let i = 0; i < moveEventsThisTurn.length; i++) {
      const evt = moveEventsThisTurn[i];
      const evtPath = evt.details?.path as [number, number][] | undefined;
      if (evtPath && evtPath.length >= 2) {
        if (i === 0) {
          trailPath.push(...evtPath);
        } else {
          trailPath.push(...evtPath.slice(1)); // skip duplicate start
        }
      } else {
        // Fallback for older events that pre-date path logging
        if (i === 0) trailPath.push(evt.details?.from as [number, number]);
        trailPath.push(evt.details?.to as [number, number]);
      }
    }

    const oaEventsThisTurn = (run?.events ?? []).filter(
      (e) =>
        e.round_number === displayRound &&
        e.turn_order === displayTurn &&
        e.event_type === 'opportunity_attack' &&
        (activePlacementId == null || e.details?.subject_id === activePlacementId),
    );

    // Full walk path for step-accurate OA timing; smooth trail path otherwise.
    let animPath: [number, number][] = trailPath;
    if (oaEventsThisTurn.length > 0 && moveEventsThisTurn.length > 0) {
      const walkPath = moveEventsThisTurn[0]?.details?.walk_path as
        | [number, number][]
        | undefined;
      if (walkPath && walkPath.length >= 2) {
        animPath = walkPath;
      }
    }

    const turnEvents = getTurnEvents(run?.events ?? [], displayRound, displayTurn);

    const deferredDeathEventIds = collectDeferredDeathEventIds(
      run?.events ?? [],
      displayRound,
      displayTurn,
    );
    const deferredDeadIds = new Set(deferredDeathEventIds.keys());

    // Initiative events for Init round animation (event order = roll order)
    const initiativeEvents = (run?.events ?? []).filter(
      (e) => e.round_number === 0 && e.event_type === 'initiative' && e.actor_id != null,
    );

    // Living creatures per cell — used to hide dead icons under occupants
    const livingAtCell = new Map<string, number>();
    for (const [cid, [gx, gy]] of positions) {
      const isPermaDead = dead.has(cid) && !deferredDeadIds.has(cid);
      if (!isPermaDead) {
        livingAtCell.set(`${gx},${gy}`, cid);
      }
    }

    const TEAM_COLORS: Record<string, string> = {
      players: '#3b82f6',
      monsters: '#ef4444',
      neutral: '#a78bfa',
      '': '#6b7280',
    };

    // -------------------------------------------------------------------------
    // renderFrame — draws the complete scene for a given animation phase
    // -------------------------------------------------------------------------

    const renderFrame = (phase: AnimPhase) => {
      phaseRef.current = phase;
      const cellSize = cellSizeRef.current;
      const settled = turnReplaySettledRef.current;
      const revealedUpTo = revealedUpToEventIdRef.current;
      const frameProgressStats = settled
        ? creatureStats
        : replayCreatureStats(run ?? undefined, displayRound, displayTurn, {
            includeCurrentTurn: false,
            currentTurnUpToEventId: revealedUpTo,
          });
      const activeZones = replayZones(
        run ?? undefined,
        displayRound,
        displayTurn,
        {
          includeCurrentTurn: settled,
          currentTurnUpToEventId: settled ? undefined : revealedUpTo,
        },
        zoneReplayOptions(
          run?.events ?? [],
          displayRound,
          displayTurn,
          settled,
          revealedUpTo,
        ),
      );
      // Background + gutter
      ctx.fillStyle = '#111827';
      ctx.fillRect(0, 0, canvas.width, canvas.height);

      // Map area
      ctx.fillStyle = '#1f2937';
      ctx.fillRect(GUTTER, GUTTER, mapData.width * cellSize, mapData.height * cellSize);

      // Terrain cells
      for (const tc of mapData.terrain_cells) {
        ctx.fillStyle = '#3b2a0f';
        ctx.fillRect(GUTTER + tc.x * cellSize, GUTTER + tc.y * cellSize, cellSize, cellSize);
      }

      // Map objects
      for (const obj of mapData.objects) {
        ctx.fillStyle = obj.blocks_movement ? '#374151' : '#1e3a5f';
        ctx.fillRect(
          GUTTER + obj.x * cellSize,
          GUTTER + obj.y * cellSize,
          obj.cell_width * cellSize,
          obj.cell_height * cellSize,
        );
      }

      // Grid lines
      ctx.strokeStyle = '#374151';
      ctx.lineWidth = 0.5;
      for (let x = 0; x <= mapData.width; x++) {
        ctx.beginPath();
        ctx.moveTo(GUTTER + x * cellSize, GUTTER);
        ctx.lineTo(GUTTER + x * cellSize, GUTTER + mapData.height * cellSize);
        ctx.stroke();
      }
      for (let y = 0; y <= mapData.height; y++) {
        ctx.beginPath();
        ctx.moveTo(GUTTER, GUTTER + y * cellSize);
        ctx.lineTo(GUTTER + mapData.width * cellSize, GUTTER + y * cellSize);
        ctx.stroke();
      }

      // Column letters (A–T)
      ctx.fillStyle = '#9ca3af';
      ctx.font = `bold ${Math.floor(GUTTER * 0.65)}px sans-serif`;
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      for (let x = 0; x < mapData.width; x++) {
        ctx.fillText(
          String.fromCharCode(65 + x),
          GUTTER + x * cellSize + cellSize / 2,
          GUTTER / 2,
        );
      }

      // Row numbers (1–20)
      ctx.textAlign = 'right';
      for (let y = 0; y < mapData.height; y++) {
        ctx.fillText(String(y + 1), GUTTER - 3, GUTTER + y * cellSize + cellSize / 2);
      }

      // Persistent zone overlay (Wall of Fire, Spirit Guardians, etc.)
      for (const zone of activeZones.values()) {
        const zoneCells = resolveZoneCells(
          zone,
          positions,
          mapData.width,
          mapData.height,
        );
        const zoneAlpha = 0.22;
        const zoneColor = aoeColorForDamageType(zone.damageType, zoneAlpha);
        ctx.fillStyle = zoneColor;
        for (const [gx, gy] of zoneCells) {
          ctx.fillRect(
            GUTTER + gx * cellSize,
            GUTTER + gy * cellSize,
            cellSize,
            cellSize,
          );
        }
        ctx.strokeStyle = aoeColorForDamageType(zone.damageType, 0.45);
        ctx.lineWidth = 1;
        ctx.setLineDash([3, 3]);
        for (const [gx, gy] of zoneCells) {
          ctx.strokeRect(
            GUTTER + gx * cellSize + 1,
            GUTTER + gy * cellSize + 1,
            cellSize - 2,
            cellSize - 2,
          );
        }
        ctx.setLineDash([]);
      }

      // Spell AoE overlay (during cast animation + label linger)
      const activeCastVisual =
        phase.kind === 'attacking' ? phase.castVisual ?? null : null;
      const activeOverlay =
        phase.kind === 'attacking' ? phase.overlay ?? null : null;
      const showAoe =
        activeCastVisual != null &&
        activeCastVisual.aoeAffectedCells.length > 0 &&
        (phase.kind === 'attacking' ||
          (phase.kind === 'idle' && attackOverlayStartMsRef.current != null));
      if (showAoe && activeCastVisual) {
        const aoeAlpha =
          phase.kind === 'attacking'
            ? Math.min(0.42, 0.12 + phase.t * 0.5)
            : 0.35;
        const aoeColor = aoeColorForDamageType(activeCastVisual.spellDamageType, aoeAlpha);
        for (const [gx, gy] of activeCastVisual.aoeAffectedCells) {
          ctx.fillStyle = aoeColor;
          ctx.fillRect(
            GUTTER + gx * cellSize,
            GUTTER + gy * cellSize,
            cellSize,
            cellSize,
          );
        }
        const aoeOrigin = activeCastVisual.aoeOrigin;
        const combatActorId = activeOverlay?.actorId ?? null;
        if (aoeOrigin && combatActorId != null) {
          const casterPos = positions.get(combatActorId);
          if (casterPos && (casterPos[0] !== aoeOrigin[0] || casterPos[1] !== aoeOrigin[1])) {
            const x1 = GUTTER + casterPos[0] * cellSize + cellSize / 2;
            const y1 = GUTTER + casterPos[1] * cellSize + cellSize / 2;
            const x2 = GUTTER + aoeOrigin[0] * cellSize + cellSize / 2;
            const y2 = GUTTER + aoeOrigin[1] * cellSize + cellSize / 2;
            ctx.strokeStyle = `rgba(196, 181, 253, ${aoeAlpha + 0.15})`;
            ctx.lineWidth = 2;
            ctx.setLineDash([4, 4]);
            ctx.beginPath();
            ctx.moveTo(x1, y1);
            ctx.lineTo(x2, y2);
            ctx.stroke();
            ctx.setLineDash([]);
          }
        }
      }

      // -----------------------------------------------------------------------
      // Movement trail + animated creature position
      // -----------------------------------------------------------------------

      let movingPixelPos: [number, number] | null = null;
      let moverHoldPixelPos: [number, number] | null = null;

      const pathEndIdx = animPath.length - 1;

      if (animPath.length >= 2) {
        const pixels = animPath.map(([gx, gy]): [number, number] => [
          GUTTER + gx * cellSize + cellSize / 2,
          GUTTER + gy * cellSize + cellSize / 2,
        ]);

        const pts: [number, number][] = [pixels[0], ...pixels, pixels[pixels.length - 1]];
        const totalSegs = pixels.length - 1;

        let globalT: number;
        if (phase.kind === 'moving' || phase.kind === 'moving-hit') {
          const segFrom = phase.segStart ?? 0;
          const segTo = phase.segEnd ?? pathEndIdx;
          globalT = segFrom + easeInOut(phase.t) * (segTo - segFrom);
        } else if (phase.kind === 'attacking' && activeOverlay?.moverHoldCell) {
          globalT = findPathIndex(animPath, activeOverlay.moverHoldCell);
        } else {
          globalT = pathEndIdx;
        }

        const segIdx = Math.min(Math.floor(globalT), totalSegs - 1);
        const withinT = globalT - segIdx;
        const [curX, curY] = catmullRom(
          pts[segIdx],
          pts[segIdx + 1],
          pts[segIdx + 2],
          pts[segIdx + 3],
          withinT,
        );

        if (phase.kind === 'moving' || phase.kind === 'moving-hit') {
          movingPixelPos = [curX, curY];
        }
        if (phase.kind === 'attacking' && activeOverlay?.moverHoldCell) {
          const [hx, hy] = activeOverlay.moverHoldCell;
          moverHoldPixelPos = [
            GUTTER + hx * cellSize + cellSize / 2,
            GUTTER + hy * cellSize + cellSize / 2,
          ];
        }

        // Mid-path hold: replay grid is already at move destination, but animation
        // may still be en route (e.g. between OA segments or during OA linger).
        if (
          activePlacementId != null &&
          movementCompleteKeyRef.current !== animTurnKey &&
          movementCursorRef.current < pathEndIdx &&
          phase.kind !== 'moving' &&
          phase.kind !== 'moving-hit' &&
          !(phase.kind === 'attacking' && activeOverlay?.moverHoldCell)
        ) {
          const holdIdx = Math.min(Math.floor(movementCursorRef.current), totalSegs - 1);
          const holdWithin = movementCursorRef.current - holdIdx;
          const [hx, hy] = catmullRom(
            pts[holdIdx],
            pts[holdIdx + 1],
            pts[holdIdx + 2],
            pts[holdIdx + 3],
            holdWithin,
          );
          if (phase.kind === 'attacking' || phase.kind === 'pausing' || phase.kind === 'idle') {
            movingPixelPos = [hx, hy];
          }
        }

        const SAMPLES_PER_SEG = 8;
        const totalSamples = Math.max(1, Math.ceil(globalT * SAMPLES_PER_SEG));

        ctx.save();
        ctx.setLineDash([5, 4]);
        ctx.strokeStyle = '#fbbf2499';
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.moveTo(pixels[0][0], pixels[0][1]);
        for (let s = 1; s <= totalSamples; s++) {
          const st = (s / totalSamples) * globalT;
          const si = Math.min(Math.floor(st), totalSegs - 1);
          const [px, py] = catmullRom(pts[si], pts[si + 1], pts[si + 2], pts[si + 3], st - si);
          ctx.lineTo(px, py);
        }
        ctx.stroke();
        ctx.setLineDash([]);

        const [prevX, prevY] = pts[segIdx + 1];
        if (Math.hypot(curX - prevX, curY - prevY) > 2) {
          const angle = Math.atan2(curY - prevY, curX - prevX);
          const hl = 8;
          ctx.fillStyle = '#fbbf24cc';
          ctx.beginPath();
          ctx.moveTo(curX, curY);
          ctx.lineTo(
            curX - hl * Math.cos(angle - Math.PI / 6),
            curY - hl * Math.sin(angle - Math.PI / 6),
          );
          ctx.lineTo(
            curX - hl * Math.cos(angle + Math.PI / 6),
            curY - hl * Math.sin(angle + Math.PI / 6),
          );
          ctx.closePath();
          ctx.fill();
        }
        ctx.restore();
      }

      // -----------------------------------------------------------------------
      // Attack phase: pixel deltas for lunge and shake
      // -----------------------------------------------------------------------

      const pixelDelta = new Map<number, [number, number]>();

      if (phase.kind === 'moving-hit') {
        const st = phase.t;
        pixelDelta.set(phase.damageTargetId, [
          Math.sin(st * 8 * Math.PI) * 5 * (1 - st),
          0,
        ]);
      } else if (phase.kind === 'attacking' && activeOverlay && activeOverlay.targetId != null) {
        const combatActorId = activeOverlay.actorId;
        const combatTargetId = activeOverlay.targetId;
        // Use path endpoint so the lunge thrusts in the correct direction after movement.
        let attackerGridPos: [number, number] | undefined = positions.get(combatActorId);
        if (combatActorId === activePlacementId && animPath.length >= 2) {
          attackerGridPos = animPath[pathEndIdx];
        }
        let targetGridPos = positions.get(combatTargetId);
        if (activeOverlay.moverHoldCell && combatTargetId === activePlacementId) {
          targetGridPos = activeOverlay.moverHoldCell;
        }

        if (attackerGridPos && targetGridPos) {
          const aCx = GUTTER + attackerGridPos[0] * cellSize + cellSize / 2;
          const aCy = GUTTER + attackerGridPos[1] * cellSize + cellSize / 2;
          const tCx = GUTTER + targetGridPos[0] * cellSize + cellSize / 2;
          const tCy = GUTTER + targetGridPos[1] * cellSize + cellSize / 2;

          const t = phase.t;
          const overlayRanged = activeOverlay.isRanged;

          if (!overlayRanged) {
            let lungeFraction: number;
            if (t <= 0.3) {
              lungeFraction = t / 0.3;
            } else if (t <= 0.4) {
              lungeFraction = (0.4 - t) / 0.1;
            } else {
              lungeFraction = 0;
            }
            const MAX_LUNGE = 0.3;
            pixelDelta.set(combatActorId, [
              (tCx - aCx) * lungeFraction * MAX_LUNGE,
              (tCy - aCy) * lungeFraction * MAX_LUNGE,
            ]);
          } else {
            let pulse: number;
            if (t <= 0.2) {
              pulse = t / 0.2;
            } else if (t <= 0.35) {
              pulse = (0.35 - t) / 0.15;
            } else {
              pulse = 0;
            }
            pixelDelta.set(combatActorId, [
              (tCx - aCx) * pulse * 0.12,
              (tCy - aCy) * pulse * 0.12,
            ]);
          }

          if (t > 0.25 && activeOverlay.hit && activeOverlay.damage > 0) {
            const st = (t - 0.25) / 0.75;
            pixelDelta.set(combatTargetId, [Math.sin(st * 8 * Math.PI) * 5 * (1 - st), 0]);
          }
        }
      }

      // -----------------------------------------------------------------------
      // Draw tokens
      // -----------------------------------------------------------------------

      const conditionChipTargets: {
        cx: number;
        cy: number;
        tokenRadius: number;
        flipAbove: boolean;
        statsBlockHeight: number;
        conditions: string[];
      }[] = [];

      for (const [cid, [gx, gy]] of positions) {
        const creature = creatureByPlacementId.get(cid);
        const team = placementTeam[cid] ?? '';
        const color = TEAM_COLORS[team] ?? TEAM_COLORS[''];

        // Defer death visual until the attack animation hits the kill moment
        const isPermaDead = dead.has(cid) && !deferredDeadIds.has(cid);
        const isDeferred = deferredDeadIds.has(cid);

        // Hide dead icon when a living creature occupies the same cell
        if (isPermaDead && !isDeferred) {
          const occupant = livingAtCell.get(`${gx},${gy}`);
          if (occupant != null && occupant !== cid) continue;
        }

        let isDead: boolean;
        if (isDeferred) {
          const killingEventId = deferredDeathEventIds.get(cid);
          isDead =
            killingEventId != null &&
            isDeferredDeathVisible(cid, killingEventId, {
              turnReplaySettled,
              revealedUpToEventId: revealedUpToEventIdRef.current,
              phaseKind: phase.kind,
              phaseT: phase.kind === 'attacking' ? phase.t : 0,
              attackEventId: phase.kind === 'attacking' ? phase.attackEventId : undefined,
              saveEvents:
                phase.kind === 'attacking' ? phase.castVisual?.saveEvents : undefined,
              spellTargetResults:
                phase.kind === 'attacking'
                  ? phase.castVisual?.spellTargetResults
                  : undefined,
              overlayTargetId:
                phase.kind === 'attacking' ? phase.overlay?.targetId : undefined,
              overlayTargetDead:
                phase.kind === 'attacking' ? phase.overlay?.targetDead : undefined,
              labelStaggerMs: LABEL_STAGGER_MS,
              attackDurationMs: ATTACK_DURATION_MS,
            });
        } else {
          isDead = isPermaDead;
        }

        const replayState = replayStateByPlacementRef.current.get(cid);
        const isUnconscious =
          !isDead &&
          (replayState?.conditions.includes('unconscious') ?? false) &&
          (hp.get(cid)?.current ?? 1) <= 0 &&
          !replayState?.isStable;

        // Pixel centre — override for the actively moving creature
        let cx: number;
        let cy: number;
        if (phase.kind === 'attacking' && cid === activePlacementId && moverHoldPixelPos) {
          [cx, cy] = moverHoldPixelPos;
        } else if (cid === activePlacementId && movingPixelPos) {
          [cx, cy] = movingPixelPos;
        } else if (
          cid === activePlacementId &&
          animPath.length >= 2 &&
          movementCompleteKeyRef.current === animTurnKey &&
          !turnReplaySettled
        ) {
          const [endGx, endGy] = animPath[pathEndIdx];
          cx = GUTTER + endGx * cellSize + cellSize / 2;
          cy = GUTTER + endGy * cellSize + cellSize / 2;
        } else {
          cx = GUTTER + gx * cellSize + cellSize / 2;
          cy = GUTTER + gy * cellSize + cellSize / 2;
        }

        // Apply attack animation delta
        const delta = pixelDelta.get(cid);
        if (delta) {
          cx += delta[0];
          cy += delta[1];
        }

        const r = cellSize / 2 - 3;
        const flipAbove = gy >= mapData.height - 2;
        ctx.globalAlpha = isDead ? 0.3 : isUnconscious ? 0.55 : 1.0;

        // Gold glow ring for the active creature
        if (cid === activePlacementId && !isDead) {
          ctx.save();
          ctx.beginPath();
          ctx.arc(cx, cy, r + 4, 0, Math.PI * 2);
          ctx.strokeStyle = '#fbbf24';
          ctx.lineWidth = 2.5;
          ctx.shadowColor = '#fbbf24';
          ctx.shadowBlur = 12;
          ctx.stroke();
          ctx.shadowBlur = 0;
          ctx.restore();
        }

        // Token circle
        ctx.beginPath();
        ctx.arc(cx, cy, r, 0, Math.PI * 2);
        ctx.fillStyle = color;
        ctx.fill();
        ctx.strokeStyle = '#ffffff44';
        ctx.lineWidth = 1;
        ctx.stroke();

        // Name label
        const displayName = placementName[cid] ?? creature?.name ?? '??';
        drawCreatureLabel(ctx, displayName, cx, cy, r, cellSize);

        // HP bar — replay progress baseline; drain only on the active damage target
        const hpBase = hp.get(cid);
        const progressCurrent = frameProgressStats.get(cid)?.current ?? hpBase?.current ?? 0;
        let hpCurrent = progressCurrent;
        const hpMax = hpBase?.max ?? 1;

        if (
          !turnReplaySettled &&
          phase.kind === 'moving-hit' &&
          cid === phase.damageTargetId &&
          phase.damageAmount > 0
        ) {
          const turnStartCurrent = turnStartCreatureStats.get(cid)?.current ?? progressCurrent;
          const t = damageDrainFraction(phase.t);
          hpCurrent = Math.round(turnStartCurrent - phase.damageAmount * t);
        } else if (
          !turnReplaySettled &&
          phase.kind === 'attacking' &&
          activeOverlay &&
          activeOverlay.targetId === cid &&
          activeOverlay.hit &&
          activeOverlay.damage > 0 &&
          phase.attackEventId != null
        ) {
          const turnStartCurrent = turnStartCreatureStats.get(cid)?.current ?? progressCurrent;
          const damageBefore = sumTurnDamageBeforeEvent(
            run?.events ?? [],
            displayRound,
            displayTurn,
            cid,
            phase.attackEventId,
          );
          const preAttack = turnStartCurrent - damageBefore;
          const t = damageDrainFraction(phase.t);
          hpCurrent = Math.round(preAttack - activeOverlay.damage * t);
        } else if (
          !turnReplaySettled &&
          phase.kind === 'attacking' &&
          phase.attackEventId != null &&
          activeCastVisual &&
          activeCastVisual.spellKind === 'save' &&
          (activeCastVisual.saveEvents.length === 0 ||
            activeCastVisual.saveEvents.some((e) => e.actor_id === cid))
        ) {
          const saveIdx = activeCastVisual.saveEvents.findIndex((e) => e.actor_id === cid);
          const saveDmg =
            saveIdx >= 0
              ? ((activeCastVisual.saveEvents[saveIdx].details?.damage as number | undefined) ?? 0)
              : 0;
          if (saveDmg > 0) {
            const turnStartCurrent = turnStartCreatureStats.get(cid)?.current ?? progressCurrent;
            const damageBefore = sumTurnDamageBeforeEvent(
              run?.events ?? [],
              displayRound,
              displayTurn,
              cid,
              phase.attackEventId,
            );
            const preSave = turnStartCurrent - damageBefore;
            const staggerFrac =
              saveIdx > 0 && activeCastVisual.saveEvents.length > 1
                ? (saveIdx / (activeCastVisual.saveEvents.length - 1)) *
                  (LABEL_STAGGER_MS / ATTACK_DURATION_MS)
                : 0;
            const remaining = Math.max(0.001, 1 - staggerFrac);
            const t = damageDrainFraction(Math.min(1, (phase.t - staggerFrac) / remaining));
            hpCurrent = Math.round(preSave - saveDmg * t);
          }
        } else if (
          !turnReplaySettled &&
          phase.kind === 'attacking' &&
          activeOverlay &&
          activeOverlay.targetId === cid &&
          activeOverlay.healing > 0 &&
          phase.attackEventId != null
        ) {
          const turnStartCurrent = turnStartCreatureStats.get(cid)?.current ?? progressCurrent;
          const t = damageDrainFraction(phase.t);
          hpCurrent = Math.round(turnStartCurrent + activeOverlay.healing * t);
        }
        let statsBlockHeight = 0;
        if (hpBase && !isDead && !isUnconscious) {
          const ratio = Math.max(0, hpCurrent / hpMax);
          const barW = cellSize - 6;
          const barX = cx - barW / 2;
          const barH = 4;
          const statFs = Math.max(7, Math.floor(cellSize * 0.17));
          const statsBlockH = barH + statFs + 2;
          statsBlockHeight = statsBlockH;
          const barY = flipAbove
            ? cy - r - 3 - statsBlockH
            : cy + r + 3;
          ctx.fillStyle = '#374151';
          ctx.fillRect(barX, barY, barW, barH);
          ctx.fillStyle =
            ratio > 0.5 ? '#22c55e' : ratio > 0.25 ? '#eab308' : '#ef4444';
          ctx.fillRect(barX, barY, barW * ratio, barH);

          ctx.save();
          ctx.font = `${statFs}px sans-serif`;
          ctx.fillStyle = '#d1d5db';
          ctx.textBaseline = 'top';
          ctx.textAlign = 'left';
          const textY = barY + barH + 1;
          ctx.fillText(`${hpCurrent}/${hpMax}`, barX, textY);
          const acVal = acMap.get(cid);
          if (acVal != null) {
            ctx.textAlign = 'right';
            ctx.fillText(`AC: ${acVal}`, barX + barW, textY);
          }
          ctx.restore();
        } else if (isUnconscious && replayState) {
          const pipFs = Math.max(11, Math.floor(cellSize * 0.24));
          const lineGap = 3;
          const pipsBlockH = pipFs * 2 + lineGap;
          statsBlockHeight = pipsBlockH;
          const blockTop = flipAbove
            ? cy - r - 3 - pipsBlockH
            : cy + r + 3;
          const { success, failure } = deathSavePipLabels(
            replayState.deathSaveSuccesses,
            replayState.deathSaveFailures,
          );
          ctx.save();
          ctx.font = `bold ${pipFs}px monospace`;
          ctx.textBaseline = 'top';
          ctx.textAlign = 'center';
          ctx.fillStyle = '#34d399';
          ctx.fillText(success, cx, blockTop);
          ctx.fillStyle = '#fb7185';
          ctx.fillText(failure, cx, blockTop + pipFs + lineGap);
          ctx.restore();
        }

        // Skull emoji above dead tokens
        if (isDead) {
          ctx.save();
          ctx.globalAlpha = 1.0;
          ctx.font = `${Math.max(10, cellSize * 0.35)}px sans-serif`;
          ctx.textAlign = 'center';
          ctx.textBaseline = 'middle';
          ctx.fillText('💀', cx, cy - r - 10);
          ctx.restore();
        }

        const canvasConditions = conditionsForCanvasChips(replayState?.conditions ?? [], {
          isDead,
        });
        if (canvasConditions.length > 0) {
          conditionChipTargets.push({
            cx,
            cy,
            tokenRadius: r,
            flipAbove,
            statsBlockHeight,
            conditions: canvasConditions,
          });
        }

        ctx.globalAlpha = 1.0;
      }

      // -----------------------------------------------------------------------
      // Condition effect chips (above tokens, below floating roll labels)
      // -----------------------------------------------------------------------

      for (const target of conditionChipTargets) {
        const layouts = layoutConditionChips(
          target.cy,
          target.tokenRadius,
          target.conditions,
          cellSize,
          target.flipAbove,
          target.statsBlockHeight,
        );
        for (const chip of layouts) {
          drawConditionChip(ctx, target.cx, chip.centerY, chip.label, cellSize);
        }
      }

      // -----------------------------------------------------------------------
      // Floating labels + crit/fumble burst (drawn after chips, on top)
      // -----------------------------------------------------------------------

      const drawCombatOverlays = (elapsedSec: number, animPhase: AnimPhase) => {
        const ov =
          animPhase.kind === 'attacking' ? animPhase.overlay ?? null : null;
        if (!ov) return;
        const castVisual =
          animPhase.kind === 'attacking' ? animPhase.castVisual ?? null : null;
        const spellKind = castVisual?.spellKind ?? '';
        const saveEventsThisTurn = castVisual?.saveEvents ?? [];
        const saveSequenceMs = castVisual?.saveSequenceMs ?? LABEL_LINGER_MS;
        const spellTargetResults = castVisual?.spellTargetResults ?? [];
        const saveAbility = castVisual?.saveAbility ?? '';
        const saveRoll = castVisual?.saveRoll ?? null;
        const saveDc = castVisual?.saveDc ?? null;
        const saveSucceeded = castVisual?.saveSucceeded ?? false;
        const combatTargetId = castVisual?.combatTargetId ?? ov.targetId;
        const combatDamage = castVisual?.combatDamage ?? ov.damage;
        const combatHealing = castVisual?.combatHealing ?? ov.healing;
        const isSpellCombat = castVisual?.isSpell ?? ov.isSpell;
        const actorId = ov.actorId;
        const targetId = ov.targetId;
        // Use the path endpoint as attacker position after movement so labels
        // originate from the post-move cell, not the pre-turn starting cell.
        let attackerPos: [number, number] | undefined = positions.get(actorId);
        if (actorId === activePlacementId && animPath.length >= 2) {
          attackerPos = animPath[pathEndIdx];
        }
        let targetPos = targetId != null ? positions.get(targetId) : null;
        if (ov.moverHoldCell && targetId === activePlacementId) {
          targetPos = ov.moverHoldCell;
        }
        const specs: FloatingLabelSpec[] = [];
        const lingerSec = DEFAULT_LABEL_LINGER_SEC;

        if (animPhase.kind === 'attacking' && (ov.crit || ov.fumble)) {
          const t = animPhase.t;
          if (t >= 0.15 && t <= 0.65) {
            const burstT = (t - 0.15) / 0.5;
            const ringAlpha = 1 - burstT;
            if (attackerPos) {
              const aCx =
                GUTTER + attackerPos[0] * cellSize + cellSize / 2 +
                (pixelDelta.get(actorId)?.[0] ?? 0);
              const aCy =
                GUTTER + attackerPos[1] * cellSize + cellSize / 2 +
                (pixelDelta.get(actorId)?.[1] ?? 0);
              const ringR = cellSize / 2 - 3;
              ctx.save();
              ctx.globalAlpha = ringAlpha;
              ctx.beginPath();
              ctx.arc(aCx, aCy, ringR + 4 + burstT * 16, 0, Math.PI * 2);
              ctx.strokeStyle = ov.crit ? '#fbbf24' : '#ef4444';
              ctx.lineWidth = 3;
              ctx.shadowColor = ov.crit ? '#fbbf24' : '#ef4444';
              ctx.shadowBlur = 20;
              ctx.stroke();
              ctx.restore();
            }
          }
        }

        const pushLabel = (
          actorId: number | null | undefined,
          cx: number,
          cy: number,
          tokenR: number,
          startSec: number,
          text: string,
          color: string,
          fontSize: number,
          bold: boolean,
          labelLingerSec: number = lingerSec,
        ) => {
          const baseY = cy - tokenR - 14;
          specs.push({
            anchorKey: labelAnchorKey(actorId, cx, baseY),
            cx,
            baseY,
            startSec,
            lingerSec: labelLingerSec,
            text,
            color,
            fontSize,
            bold,
          });
        };

        // Attack-roll label above caster (weapon attacks + opportunity attacks)
        if (attackerPos && elapsedSec > 0 && castVisual?.featureName) {
          const aCx = GUTTER + attackerPos[0] * cellSize + cellSize / 2;
          const aCy = GUTTER + attackerPos[1] * cellSize + cellSize / 2;
          const tokenR = cellSize / 2 - 3;
          pushLabel(
            actorId,
            aCx,
            aCy,
            tokenR,
            0,
            castVisual.featureName,
            '#fcd34d',
            Math.max(9, cellSize * 0.2),
            true,
          );
        } else if (attackerPos && elapsedSec > 0 && ov.skillCheck) {
          const aCx = GUTTER + attackerPos[0] * cellSize + cellSize / 2;
          const aCy = GUTTER + attackerPos[1] * cellSize + cellSize / 2;
          const tokenR = cellSize / 2 - 3;
          const rollLabel = formatD20RollLabel(ov.skillModifier, ov.total);
          pushLabel(actorId, aCx, aCy, tokenR, 0, rollLabel, '#86efac', Math.max(9, cellSize * 0.2), false);
        } else if (attackerPos && elapsedSec > 0 && !ov.isSpell) {
          const aCx = GUTTER + attackerPos[0] * cellSize + cellSize / 2;
          const aCy = GUTTER + attackerPos[1] * cellSize + cellSize / 2;
          const tokenR = cellSize / 2 - 3;
          const rollLabel = formatD20RollLabel(ov.attackBonus, ov.total);
          const labelColor = ov.crit ? '#fbbf24' : ov.fumble ? '#ef4444' : '#e5e7eb';
          pushLabel(actorId, aCx, aCy, tokenR, 0, rollLabel, labelColor, Math.max(9, cellSize * 0.2), ov.crit || ov.fumble);
        }
        if (attackerPos && elapsedSec > 0 && ov.isSpell && spellKind === 'attack') {
          const aCx = GUTTER + attackerPos[0] * cellSize + cellSize / 2;
          const aCy = GUTTER + attackerPos[1] * cellSize + cellSize / 2;
          const tokenR = cellSize / 2 - 3;
          const rollLabel = formatD20RollLabel(ov.attackBonus, ov.total);
          const labelColor = ov.crit ? '#fbbf24' : ov.fumble ? '#ef4444' : '#c4b5fd';
          pushLabel(actorId, aCx, aCy, tokenR, 0, rollLabel, labelColor, Math.max(9, cellSize * 0.2), ov.crit || ov.fumble);
        }

        const damageStartSec = 0.12;
        if (targetPos && elapsedSec > damageStartSec && !ov.isSpell) {
          const tCx = GUTTER + targetPos[0] * cellSize + cellSize / 2;
          const tCy = GUTTER + targetPos[1] * cellSize + cellSize / 2;
          const tokenR = cellSize / 2 - 3;
          if (ov.hit && ov.damage > 0) {
            pushLabel(targetId, tCx, tCy, tokenR, damageStartSec, `-${ov.damage}`, '#f87171', Math.max(11, cellSize * 0.26), true);
          } else if (!ov.hit) {
            pushLabel(targetId, tCx, tCy, tokenR, damageStartSec, 'MISS', '#9ca3af', Math.max(9, cellSize * 0.2), false);
          }
        }

        if (targetPos && elapsedSec > damageStartSec && ov.isSpell && (spellKind === 'attack' || spellKind === 'auto_hit')) {
          const tCx = GUTTER + targetPos[0] * cellSize + cellSize / 2;
          const tCy = GUTTER + targetPos[1] * cellSize + cellSize / 2;
          const tokenR = cellSize / 2 - 3;
          if (ov.hit && ov.damage > 0) {
            pushLabel(targetId, tCx, tCy, tokenR, damageStartSec, `-${ov.damage}`, '#f87171', Math.max(11, cellSize * 0.26), true);
          } else if (!ov.hit && spellKind === 'attack') {
            pushLabel(targetId, tCx, tCy, tokenR, damageStartSec, 'MISS', '#9ca3af', Math.max(9, cellSize * 0.2), false);
          } else if (ov.hit && ov.damage === 0 && spellKind === 'auto_hit') {
            pushLabel(targetId, tCx, tCy, tokenR, damageStartSec, '0', '#9ca3af', Math.max(9, cellSize * 0.2), false);
          }
        }

        // Saving throw labels — staggered like initiative rolls (spell + monster save)
        if (spellKind === 'save' && saveEventsThisTurn.length > 0) {
          const saveLingerSec = saveSequenceMs / 1000;
          for (let i = 0; i < saveEventsThisTurn.length; i++) {
            const evt = saveEventsThisTurn[i];
            const actorId = evt.actor_id;
            if (actorId == null) continue;
            const stagger =
              saveEventsThisTurn.length > 1
                ? (i / (saveEventsThisTurn.length - 1)) * LABEL_STAGGER_MS
                : 0;
            const startSec = stagger / 1000;

            const pos = positions.get(actorId);
            if (!pos) continue;
            const saveRoll = evt.details?.save_roll as number | undefined;
            const dc = evt.details?.dc as number | undefined;
            const saved = evt.details?.saved as boolean | undefined;
            const damage = evt.details?.damage as number | undefined;
            const ability = (
              (evt.details?.save_ability as string | undefined) ?? saveAbility
            ).slice(0, 3).toUpperCase();

            const tCx = GUTTER + pos[0] * cellSize + cellSize / 2;
            const tCy = GUTTER + pos[1] * cellSize + cellSize / 2;
            const tokenR = cellSize / 2 - 3;

            if (saveRoll != null && dc != null) {
              const outcome = saved ? 'SUCCESS' : 'FAIL';
              const rollLabel = `${ability} ${saveRoll} vs ${dc} — ${outcome}`;
              const labelColor = saved ? '#86efac' : '#fca5a5';
              pushLabel(actorId, tCx, tCy, tokenR, startSec, rollLabel, labelColor, Math.max(8, cellSize * 0.18), !saved, saveLingerSec);
            }

            if (damage != null && damage > 0) {
              pushLabel(actorId, tCx, tCy, tokenR, startSec + 0.2, `-${damage}`, '#f87171', Math.max(11, cellSize * 0.26), true, saveLingerSec);
            }
          }
        }

        if (isSpellCombat && spellKind === 'save' && saveEventsThisTurn.length === 0) {
          for (const r of spellTargetResults) {
            if (r.save_roll == null || r.dc == null) continue;
            const pos = positions.get(r.subject_id);
            if (!pos) continue;
            const tCx = GUTTER + pos[0] * cellSize + cellSize / 2;
            const tCy = GUTTER + pos[1] * cellSize + cellSize / 2;
            const tokenR = cellSize / 2 - 3;
            const abbr = saveAbility ? saveAbility.slice(0, 3).toUpperCase() : 'SAVE';
            const outcome = r.saved ? 'SUCCESS' : 'FAIL';
            const rollLabel = `${abbr} ${r.save_roll} vs ${r.dc} — ${outcome}`;
            const labelColor = r.saved ? '#86efac' : '#fca5a5';
            pushLabel(r.subject_id, tCx, tCy, tokenR, 0, rollLabel, labelColor, Math.max(8, cellSize * 0.18), !r.saved);
          }
        }

        if (isSpellCombat && spellKind === 'save' && saveEventsThisTurn.length === 0 && elapsedSec > damageStartSec) {
          for (const r of spellTargetResults) {
            if (!r.damage || r.damage <= 0) continue;
            const pos = positions.get(r.subject_id);
            if (!pos) continue;
            const tCx = GUTTER + pos[0] * cellSize + cellSize / 2;
            const tCy = GUTTER + pos[1] * cellSize + cellSize / 2;
            const tokenR = cellSize / 2 - 3;
            pushLabel(r.subject_id, tCx, tCy, tokenR, damageStartSec, `-${r.damage}`, '#f87171', Math.max(11, cellSize * 0.26), true);
          }
        }

        if (
          targetPos &&
          elapsedSec > 0 &&
          isSpellCombat &&
          spellKind === 'save' &&
          saveRoll != null &&
          saveDc != null &&
          spellTargetResults.length === 0
        ) {
          const tCx = GUTTER + targetPos[0] * cellSize + cellSize / 2;
          const tCy = GUTTER + targetPos[1] * cellSize + cellSize / 2;
          const tokenR = cellSize / 2 - 3;
          const abbr = saveAbility ? saveAbility.slice(0, 3).toUpperCase() : 'SAVE';
          const outcome = saveSucceeded ? 'SUCCESS' : 'FAIL';
          const rollLabel = `${abbr} ${saveRoll} vs ${saveDc} — ${outcome}`;
          const labelColor = saveSucceeded ? '#86efac' : '#fca5a5';
          pushLabel(combatTargetId, tCx, tCy, tokenR, 0, rollLabel, labelColor, Math.max(8, cellSize * 0.18), !saveSucceeded);
        }

        if (
          targetPos &&
          elapsedSec > damageStartSec &&
          isSpellCombat &&
          spellKind === 'save' &&
          combatDamage > 0 &&
          spellTargetResults.length === 0
        ) {
          const tCx = GUTTER + targetPos[0] * cellSize + cellSize / 2;
          const tCy = GUTTER + targetPos[1] * cellSize + cellSize / 2;
          const tokenR = cellSize / 2 - 3;
          pushLabel(combatTargetId, tCx, tCy, tokenR, damageStartSec, `-${combatDamage}`, '#f87171', Math.max(11, cellSize * 0.26), true);
        }

        if (
          targetPos &&
          elapsedSec > damageStartSec &&
          isSpellCombat &&
          spellKind === 'heal' &&
          combatHealing > 0
        ) {
          const tCx = GUTTER + targetPos[0] * cellSize + cellSize / 2;
          const tCy = GUTTER + targetPos[1] * cellSize + cellSize / 2;
          const tokenR = cellSize / 2 - 3;
          pushLabel(combatTargetId, tCx, tCy, tokenR, damageStartSec, `+${combatHealing}`, '#4ade80', Math.max(11, cellSize * 0.26), true);
        }

        if (ov.targetDead && targetPos) {
          const tCx = GUTTER + targetPos[0] * cellSize + cellSize / 2;
          const tCy = GUTTER + targetPos[1] * cellSize + cellSize / 2;
          const tokenR = cellSize / 2 - 3;
          const skullBaseY = tCy - tokenR - 12;
          specs.push({
            anchorKey: labelAnchorKey(combatTargetId, tCx, skullBaseY),
            cx: tCx,
            baseY: skullBaseY,
            startSec: 0.26,
            lingerSec: 1.5,
            text: '💀',
            color: '#ffffff',
            fontSize: Math.max(10, cellSize * 0.38),
            bold: false,
          });
        }

        drawQueuedFloatingLabels(ctx, specs, elapsedSec);
      };

      if (attackOverlayStartMsRef.current != null && activeOverlay) {
        const overlayElapsed = (performance.now() - attackOverlayStartMsRef.current) / 1000;
        if (overlayElapsed < LABEL_LINGER_MS / 1000) {
          drawCombatOverlays(overlayElapsed, phase);
        }
      }

      // ── Initiative roll labels on Init round ──
      if (phase.kind === 'initiative' && initiativeEvents.length > 0) {
        const elapsedMs = phase.t * INITIATIVE_DURATION_MS;
        const currentSec = elapsedMs / 1000;
        const initSpecs: FloatingLabelSpec[] = [];
        for (let i = 0; i < initiativeEvents.length; i++) {
          const evt = initiativeEvents[i];
          const actorId = evt.actor_id!;
          const stagger =
            initiativeEvents.length > 1
              ? (i / (initiativeEvents.length - 1)) * LABEL_STAGGER_MS
              : 0;
          const startSec = stagger / 1000;

          const pos = positions.get(actorId);
          if (!pos) continue;
          const dexMod = (evt.details?.dex_mod as number | undefined) ?? 0;
          const total = (evt.details?.total as number | undefined) ?? 0;
          const cx = GUTTER + pos[0] * cellSize + cellSize / 2;
          const cy = GUTTER + pos[1] * cellSize + cellSize / 2;
          const r = cellSize / 2 - 3;
          const baseY = cy - r - 14;
          initSpecs.push({
            anchorKey: labelAnchorKey(actorId, cx, baseY),
            cx,
            baseY,
            startSec,
            lingerSec: DEFAULT_LABEL_LINGER_SEC,
            text: formatD20RollLabel(dexMod, total),
            color: '#93c5fd',
            fontSize: Math.max(9, cellSize * 0.2),
            bold: false,
          });
        }
        drawQueuedFloatingLabels(ctx, initSpecs, currentSec);
      }

      // ── Death save roll label above dying PC ──
      if (phase.kind === 'death_save') {
        const ov = phase.overlay;
        const pos = positions.get(ov.actorId);
        if (pos) {
          const cx = GUTTER + pos[0] * cellSize + cellSize / 2;
          const cy = GUTTER + pos[1] * cellSize + cellSize / 2;
          const r = cellSize / 2 - 3;
          const baseY = cy - r - 14;
          drawQueuedFloatingLabels(
            ctx,
            [
              {
                anchorKey: labelAnchorKey(ov.actorId, cx, baseY),
                cx,
                baseY,
                startSec: 0,
                lingerSec: DEFAULT_LABEL_LINGER_SEC,
                text: formatDeathSaveLabel(ov.roll, ov.outcome),
                color: deathSaveLabelColor(ov.outcome),
                fontSize: Math.max(10, cellSize * 0.22),
                bold: deathSaveLabelBold(ov.outcome),
              },
            ],
            phase.elapsedSec,
          );
        }
      }
    };
    renderFrameRef.current = renderFrame;

    // -------------------------------------------------------------------------
    // Animation sequencing: move → pause → attack, or initiative on Init round
    // -------------------------------------------------------------------------

    const replayAction = getTurnReplayEffectAction(
      animTurnKey,
      turnReplaySettled,
      replayControllerRef.current,
    );

    if (replayAction === 'sync_only') {
      renderFrame(phaseRef.current);
      return;
    }

    if (replayAction === 'redraw_idle') {
      cancelAnimationFrame(rafRef.current);
      renderFrame({ kind: 'idle' });
      return () => cancelAnimationFrame(rafRef.current);
    }

    cancelAnimationFrame(rafRef.current);
    replayControllerRef.current = { turnKey: animTurnKey, inProgress: true };
    attackOverlayStartMsRef.current = null;

    const hasInitiative = displayRound === 0 && initiativeEvents.length > 0;
    const pathEndIdx = animPath.length - 1;

    const segmentDuration = (fromIdx: number, toIdx: number) => {
      const span = Math.max(1, toIdx - fromIdx);
      const total = Math.max(1, pathEndIdx);
      return MOVE_DURATION_MS * (span / total);
    };

    const runAttackPhase = (
      startMs: number,
      evt: CombatEvent,
      overlay?: CombatOverlay,
      attackEventId?: number,
      onDone?: () => void,
      castVisualOverride?: CastVisualContext | null,
    ) => {
      const castVisual =
        castVisualOverride !== undefined
          ? castVisualOverride
          : buildCastVisualContext(evt, turnEvents, LABEL_STAGGER_MS, LABEL_LINGER_MS);
      attackOverlayStartMsRef.current = startMs;
      const overlayLingerMs =
        castVisual && castVisual.spellKind === 'save' && castVisual.saveEvents.length > 0
          ? castVisual.saveSequenceMs
          : LABEL_LINGER_MS;
      const lingerEndMs = startMs + overlayLingerMs;
      const loop = (now: number) => {
        const t = Math.min((now - startMs) / ATTACK_DURATION_MS, 1);
        renderFrame({ kind: 'attacking', t, overlay, attackEventId, castVisual });
        if (t < 1) {
          rafRef.current = requestAnimationFrame(loop);
        } else {
          const lingerLoop = (lingerNow: number) => {
            renderFrame({ kind: 'attacking', t: 1, overlay, attackEventId, castVisual });
            if (lingerNow < lingerEndMs) {
              rafRef.current = requestAnimationFrame(lingerLoop);
            } else {
              attackOverlayStartMsRef.current = null;
              if (onDone) {
                onDone();
              } else {
                replayControllerRef.current = { turnKey: animTurnKey, inProgress: false };
                attackAnimCompleteKeyRef.current = animTurnKey;
                markTurnSettled();
                renderFrame({ kind: 'idle' });
              }
            }
          };
          rafRef.current = requestAnimationFrame(lingerLoop);
        }
      };
      rafRef.current = requestAnimationFrame(loop);
    };

    const runDeathSavePhase = (
      startMs: number,
      overlay: DeathSaveOverlay,
      eventId: number | undefined,
      onDone: () => void,
    ) => {
      attackOverlayStartMsRef.current = startMs;
      const lingerEndMs = startMs + LABEL_LINGER_MS;
      const loop = (now: number) => {
        const elapsedSec = (now - startMs) / 1000;
        renderFrame({ kind: 'death_save', elapsedSec, overlay, eventId });
        if (now < lingerEndMs) {
          rafRef.current = requestAnimationFrame(loop);
        } else {
          attackOverlayStartMsRef.current = null;
          onDone();
        }
      };
      rafRef.current = requestAnimationFrame(loop);
    };

    const revealEvent = (evt: CombatEvent) => {
      revealedUpToEventIdRef.current = revealUpToEventIdFor(
        turnEvents,
        evt,
        revealedUpToEventIdRef.current,
      );
      setRevealedUpToEventId(revealedUpToEventIdRef.current);
    };

    const finishTurn = () => {
      replayControllerRef.current = { turnKey: animTurnKey, inProgress: false };
      attackAnimCompleteKeyRef.current = animTurnKey;
      markTurnSettled();
      renderFrame({ kind: 'idle' });
    };

    const runEventPause = (onDone: () => void) => {
      const startMs = performance.now();
      const loop = (now: number) => {
        const t = Math.min((now - startMs) / EVENT_PAUSE_MS, 1);
        renderFrame({ kind: 'pausing', t });
        if (t < 1) {
          rafRef.current = requestAnimationFrame(loop);
        } else {
          onDone();
        }
      };
      rafRef.current = requestAnimationFrame(loop);
    };

    const runOaAttackPhase = (oaEvt: CombatEvent, onDone: () => void) => {
      revealEvent(oaEvt);
      const overlay = overlayFromEvent(oaEvt);
      const moverFrom = oaEvt.details?.mover_from as [number, number] | undefined;
      if (moverFrom && animPath.length >= 2) {
        movementCursorRef.current = findPathIndex(animPath, moverFrom);
      }
      const startMs = performance.now();
      attackOverlayStartMsRef.current = startMs;
      const lingerEndMs = startMs + LABEL_LINGER_MS;
      const loop = (now: number) => {
        const t = Math.min((now - startMs) / ATTACK_DURATION_MS, 1);
        renderFrame({ kind: 'attacking', t, overlay, attackEventId: oaEvt.id });
        if (t < 1) {
          rafRef.current = requestAnimationFrame(loop);
        } else {
          const lingerLoop = (lingerNow: number) => {
            renderFrame({ kind: 'attacking', t: 1, overlay, attackEventId: oaEvt.id });
            if (lingerNow < lingerEndMs) {
              rafRef.current = requestAnimationFrame(lingerLoop);
            } else {
              attackOverlayStartMsRef.current = null;
              onDone();
            }
          };
          rafRef.current = requestAnimationFrame(lingerLoop);
        }
      };
      rafRef.current = requestAnimationFrame(loop);
    };

    const runMovementWithOAs = (
      cursor: number,
      oaIndex: number,
      onDone: () => void,
    ) => {
      movementCursorRef.current = cursor;
      if (oaIndex >= oaEventsThisTurn.length) {
        if (cursor < pathEndIdx) {
          runMoveSegment(cursor, pathEndIdx, undefined, () => {
            movementCursorRef.current = pathEndIdx;
            movementCompleteKeyRef.current = animTurnKey;
            runPausePhase(onDone);
          });
        } else {
          movementCompleteKeyRef.current = animTurnKey;
          onDone();
        }
        return;
      }

      const oa = oaEventsThisTurn[oaIndex];
      const moverFrom = oa.details?.mover_from as [number, number] | undefined;
      const fromIdx = moverFrom ? findPathIndex(animPath, moverFrom) : cursor;

      const afterApproach = () => {
        runOaAttackPhase(oa, () => {
          const nextOa = oaEventsThisTurn[oaIndex + 1];
          const nextFromIdx = nextOa?.details?.mover_from
            ? findPathIndex(animPath, nextOa.details.mover_from as [number, number])
            : pathEndIdx;
          const segEnd = Math.max(fromIdx, nextFromIdx);

          runMoveSegment(fromIdx, segEnd, undefined, () => {
            runMovementWithOAs(segEnd, oaIndex + 1, onDone);
          });
        });
      };

      if (fromIdx > cursor) {
        runMoveSegment(cursor, fromIdx, undefined, afterApproach);
      } else {
        afterApproach();
      }
    };

    const processTurnFrom = (index: number) => {
      if (index >= turnEvents.length) {
        finishTurn();
        return;
      }

      const evt = turnEvents[index];

      if (isMovementPhaseEvent(evt)) {
        const blockEnd = movementBlockEndIndex(turnEvents, index);
        for (let i = index; i < blockEnd; i++) {
          if (turnEvents[i].event_type === 'move') {
            revealEvent(turnEvents[i]);
          }
        }
        const afterMovement = () => processTurnFrom(blockEnd);

        if (animPath.length >= 2) {
          if (oaEventsThisTurn.length > 0) {
            runMovementWithOAs(0, 0, afterMovement);
          } else {
            const startMs = performance.now();
            const loop = (now: number) => {
              const t = Math.min((now - startMs) / MOVE_DURATION_MS, 1);
              renderFrame({ kind: 'moving', t, segStart: 0, segEnd: pathEndIdx });
              if (t < 1) {
                rafRef.current = requestAnimationFrame(loop);
              } else {
                movementCursorRef.current = pathEndIdx;
                movementCompleteKeyRef.current = animTurnKey;
                runPausePhase(afterMovement);
              }
            };
            rafRef.current = requestAnimationFrame(loop);
          }
        } else {
          const processOaOnly = (oaIdx: number) => {
            if (oaIdx >= blockEnd) {
              processTurnFrom(blockEnd);
              return;
            }
            const oaEvt = turnEvents[oaIdx];
            if (oaEvt.event_type === 'opportunity_attack') {
              runOaAttackPhase(oaEvt, () => processOaOnly(oaIdx + 1));
            } else {
              processOaOnly(oaIdx + 1);
            }
          };
          processOaOnly(index);
        }
        return;
      }

      revealEvent(evt);

      if (
        evt.event_type === 'saving_throw' &&
        index > 0 &&
        isMonsterSaveFeatureEvent(turnEvents[index - 1])
      ) {
        processTurnFrom(index + 1);
        return;
      }

      if (needsDeathSaveAnimation(evt)) {
        const overlay = deathSaveOverlayFromEvent(evt);
        if (overlay) {
          runDeathSavePhase(
            performance.now(),
            overlay,
            evt.id,
            () => processTurnFrom(index + 1),
          );
          return;
        }
      }

      if (needsMonsterSaveAnimation(evt)) {
        const saveEvt = getMonsterSaveEventForFeature(turnEvents, index);
        if (saveEvt) {
          revealEvent(saveEvt);
        }
        runAttackPhase(
          performance.now(),
          evt,
          overlayFromMonsterSaveFeature(evt, saveEvt),
          evt.id,
          () => processTurnFrom(index + (saveEvt ? 2 : 1)),
          buildMonsterSaveVisualContext(evt, saveEvt, LABEL_STAGGER_MS, LABEL_LINGER_MS),
        );
        return;
      }

      if (needsAttackAnimation(evt)) {
        runAttackPhase(
          performance.now(),
          evt,
          overlayFromEvent(evt),
          evt.id,
          () => processTurnFrom(index + 1),
        );
        return;
      }

      if (needsBriefPause(evt)) {
        runEventPause(() => processTurnFrom(index + 1));
        return;
      }

      processTurnFrom(index + 1);
    };

    const runMoveSegment = (
      segStart: number,
      segEnd: number,
      hitDamage?: { damageTargetId: number; damageAmount: number },
      onDone?: () => void,
    ) => {
      const startMs = performance.now();
      const duration = segmentDuration(segStart, segEnd);
      const loop = (now: number) => {
        const t = Math.min((now - startMs) / duration, 1);
        movementCursorRef.current = segStart + easeInOut(t) * (segEnd - segStart);
        if (hitDamage) {
          renderFrame({
            kind: 'moving-hit',
            t,
            segStart,
            segEnd,
            damageTargetId: hitDamage.damageTargetId,
            damageAmount: hitDamage.damageAmount,
          });
        } else {
          renderFrame({ kind: 'moving', t, segStart, segEnd });
        }
        if (t < 1) {
          rafRef.current = requestAnimationFrame(loop);
        } else {
          movementCursorRef.current = segEnd;
          if (onDone) {
            onDone();
          } else {
            renderFrame({ kind: 'idle' });
          }
        }
      };
      rafRef.current = requestAnimationFrame(loop);
    };

    const runPausePhase = (onDone: () => void) => {
      const startMs = performance.now();
      const loop = (now: number) => {
        const t = Math.min((now - startMs) / PAUSE_DURATION_MS, 1);
        renderFrame({ kind: 'pausing', t });
        if (t < 1) {
          rafRef.current = requestAnimationFrame(loop);
        } else {
          onDone();
        }
      };
      rafRef.current = requestAnimationFrame(loop);
    };

    const runInitiativePhase = (startMs: number) => {
      const loop = (now: number) => {
        const t = Math.min((now - startMs) / INITIATIVE_DURATION_MS, 1);
        renderFrame({ kind: 'initiative', t });
        if (t < 1) {
          rafRef.current = requestAnimationFrame(loop);
        } else {
          replayControllerRef.current = { turnKey: animTurnKey, inProgress: false };
          initiativeAnimCompleteKeyRef.current = animTurnKey;
          markTurnSettled();
          renderFrame({ kind: 'idle' });
        }
      };
      rafRef.current = requestAnimationFrame(loop);
    };

    if (hasInitiative) {
      for (const e of initiativeEvents) {
        revealEvent(e);
      }
      runInitiativePhase(performance.now());
    } else if (turnEvents.length > 0) {
      processTurnFrom(0);
    } else {
      replayControllerRef.current = { turnKey: animTurnKey, inProgress: false };
      markTurnSettled();
      renderFrame({ kind: 'idle' });
    }

    return () => {
      if (!replayControllerRef.current.inProgress) {
        cancelAnimationFrame(rafRef.current);
      }
    };
  }, [mapData, animTurnKey, runId, runEventCount]);

  // ---------------------------------------------------------------------------
  // Render
  // ---------------------------------------------------------------------------

  return (
    <div className="flex flex-col h-screen bg-gray-900 text-white">
      {/* Header */}
      <div className="flex items-center justify-between px-6 py-3 border-b border-gray-700 bg-gray-800">
        <div className="flex items-center gap-3">
          <button onClick={onBack} className="text-gray-400 hover:text-white text-sm">
            ← Back
          </button>
          <h1 className="text-lg font-bold text-amber-200">{encounter.name}</h1>
          {encounter.description && (
            <p className="text-xs text-gray-400 max-w-xl">{encounter.description}</p>
          )}
          {run && (
            <>
              <span
                className={`text-xs px-2 py-0.5 rounded font-medium ${
                  isComplete
                    ? 'bg-green-800 text-green-200'
                    : run.status === 'running'
                    ? 'bg-blue-800 text-blue-200'
                    : 'bg-gray-700 text-gray-300'
                }`}
              >
                {run.status.toUpperCase()}
              </span>
              <span className="text-xs px-2 py-0.5 rounded bg-gray-700 text-amber-300 font-medium">
                {difficultyLabel(run.difficulty ?? 1)}
              </span>
            </>
          )}
        </div>

        
      </div>

      <div className="flex flex-1 overflow-hidden">
        {/* Left: Configure Run (pre-run) or combat log + initiative (during run) */}
        <div className="w-96 flex flex-col border-r border-gray-700 flex-shrink-0 min-h-0">
          {!run ? (
            <div className="p-4 overflow-y-auto">
              <div className="bg-gray-800 rounded-xl p-6 border border-gray-700 space-y-4">
                <h2 className="text-amber-300 font-semibold">Configure Run</h2>
                <div>
                  <label className="block text-xs text-gray-400 mb-1">
                    Seed (optional — leave blank for random)
                  </label>
                  <input
                    className="w-full bg-gray-900 border border-gray-700 rounded px-2 py-1 text-white text-sm"
                    type="number"
                    placeholder="e.g. 42"
                    value={seed}
                    onChange={(e) => setSeed(e.target.value)}
                  />
                </div>
                <div>
                  <label className="block text-xs text-gray-400 mb-2">AI Difficulty</label>
                  <div className="flex gap-2">
                    {([1, 2] as const).map((d) => (
                      <button
                        key={d}
                        type="button"
                        onClick={() => setDifficulty(d)}
                        className={`flex-1 py-1.5 rounded border text-sm font-medium transition-colors ${
                          difficulty === d
                            ? 'border-amber-500 bg-amber-900/40 text-amber-300'
                            : 'border-gray-700 bg-gray-900 text-gray-400 hover:border-gray-500 hover:text-gray-200'
                        }`}
                      >
                        {DIFFICULTY_LABELS[d]}
                      </button>
                    ))}
                  </div>
                  <p className="text-xs text-gray-500 mt-1.5">{DIFFICULTY_DESCRIPTIONS[difficulty]}</p>
                </div>
                <button
                  onClick={() => startMut.mutate()}
                  disabled={startMut.isPending}
                  className="w-full py-2 bg-green-700 hover:bg-green-600 disabled:opacity-50 rounded font-medium"
                >
                  {startMut.isPending ? 'Running…' : '▶ Run Encounter'}
                </button>
                {startMut.isError && (
                  <p className="text-red-400 text-xs">
                    Error:{' '}
                    {(startMut.error as { response?: { data?: { detail?: string } } })?.response
                      ?.data?.detail ?? 'Unknown error starting run.'}
                  </p>
                )}
              </div>
            </div>
          ) : (
            <>
            {/* Initiative order */}
            <div className="flex flex-col flex-shrink-0 max-h-[45%] min-h-0 p-3 border-b border-gray-700 bg-gray-800">
              <h3 className="flex-shrink-0 text-xs font-semibold text-gray-400 uppercase tracking-wide mb-2">
                Initiative Order
              </h3>
              <div className="overflow-y-auto min-h-0 space-y-1">
                {run.events
                  .filter((e) => e.event_type === 'initiative')
                  .sort(
                    (a, b) =>
                      (b.details?.total as number ?? 0) - (a.details?.total as number ?? 0),
                  )
                  .map((e) => {
                    const actorId = e.actor_id;
                    if (actorId == null) return null;
                    const replayHp = displayHpStats.get(actorId);
                    const replayState = replayStateByPlacement.get(actorId);
                    const isDead = replayDeadIds.has(actorId);
                    const isUnconscious =
                      !isDead &&
                      (replayState?.conditions.includes('unconscious') ?? false) &&
                      (replayHp?.current ?? 1) <= 0;
                    const isStable = replayState?.isStable ?? false;
                    const displayReplayState =
                      replayState && replayHp ? { ...replayState, hp: replayHp } : replayState;
                    const isActive =
                      displayRound > 0 && e.actor_id === activePlacementId;
                    const templateCreature = creatureByPlacementId.get(actorId);
                    const displayLevel = templateCreature
                      ? getDisplayLevel(templateCreature)
                      : null;
                    return (
                      <InitiativeEntry
                        key={e.id}
                        placementId={actorId}
                        name={e.actor_name ?? 'Unknown'}
                        initiativeTotal={e.details?.total as number}
                        displayLevel={displayLevel}
                        isActive={isActive}
                        isDead={isDead}
                        isUnconscious={isUnconscious}
                        isStable={isStable}
                        isFocused={focusedPlacementId === actorId}
                        replayState={displayReplayState}
                        onHover={setFocusedPlacementId}
                      />
                    );
                  })}
              </div>
            </div>

            {/* Combat log */}
            <div ref={logRef} className="flex-1 overflow-y-auto p-3 space-y-1 text-xs">
              {visibleEvents.map((evt) => (
                <div
                  key={evt.id}
                  className={`leading-relaxed ${EVENT_COLORS[evt.event_type] ?? 'text-gray-300'}`}
                >
                  {evt.event_type === 'round_start' && evt.round_number > 0 ? (
                    <div className="border-t border-gray-700 pt-1 mt-1">{`${EVENT_EMOJIS[evt.event_type] ?? ''} ${formatEventDescription(evt)}`}</div>
                  ) : (
                    `${EVENT_EMOJIS[evt.event_type] ?? ''} ${formatEventDescription(evt)}`
                  )}
                </div>
              ))}
            </div>
            </>
          )}
        </div>

        {/* Right: Grid + controls */}
        <div className="flex flex-col flex-1 overflow-auto p-4 gap-3 min-h-0">
          {!run ? (
            mapData && (
              <div className="overflow-auto border border-gray-700 rounded">
                <canvas ref={canvasRef} />
              </div>
            )
          ) : (
            <>
              {/* Toolbar: nav buttons + round scrubber + zoom */}
              {rounds.length > 0 && (
                <div className="flex items-center gap-2 flex-wrap">
                  {/* PREV */}
                  <button
                    onClick={handlePrev}
                    disabled={atStart}
                    className="px-3 py-1 rounded text-xs font-semibold transition-colors bg-gray-700 hover:bg-gray-600 disabled:opacity-40 disabled:cursor-not-allowed text-white"
                  >
                    {displayRound === -1 ? '‹ PREV ROUND' : isFirstTurn ? '‹ PREV ROUND' : '‹ PREV TURN'}
                  </button>

                  {/* NEXT */}
                  <button
                    onClick={handleNext}
                    disabled={atEnd}
                    className="px-3 py-1 rounded text-xs font-semibold transition-colors bg-blue-700 hover:bg-blue-600 disabled:opacity-40 disabled:cursor-not-allowed text-white"
                  >
                    {displayRound === -1
                      ? '› NEXT TURN'
                      : isLastTurn && isLastRound && hasEndRound
                        ? '› END'
                        : isLastTurn
                          ? '› NEXT ROUND'
                          : '› NEXT TURN'}
                  </button>

                  <span className="text-gray-400 text-xs ml-1">Round:</span>
                  {rounds.map((r) => (
                    <button
                      key={r}
                      onClick={() => goToRound(r)}
                      className={`px-2 py-0.5 rounded text-xs transition-colors ${
                        r === displayRound
                          ? 'bg-amber-600 text-white'
                          : 'bg-gray-700 text-gray-300 hover:bg-gray-600'
                      }`}
                    >
                      {r === 0 ? 'Init' : r}
                    </button>
                  ))}
                  {hasEndRound && (
                    <button
                      onClick={() => goToRound(-1)}
                      className={`px-2 py-0.5 rounded text-xs transition-colors ${
                        displayRound === -1
                          ? 'bg-amber-600 text-white'
                          : 'bg-gray-700 text-gray-300 hover:bg-gray-600'
                      }`}
                    >
                      End
                    </button>
                  )}

                  {/* Zoom controls */}
                  <div className="flex items-center gap-1 ml-auto border border-gray-700 rounded overflow-hidden">
                    <button
                      onClick={zoomOut}
                      disabled={zoomPercent === ZOOM_LEVELS[0]}
                      className="px-2 py-0.5 text-xs bg-gray-700 hover:bg-gray-600 disabled:opacity-40 disabled:cursor-not-allowed"
                    >
                      −
                    </button>
                    <span className="px-2 text-xs text-gray-400 select-none">{zoomPercent}%</span>
                    <button
                      onClick={zoomIn}
                      disabled={zoomPercent === ZOOM_LEVELS[ZOOM_LEVELS.length - 1]}
                      className="px-2 py-0.5 text-xs bg-gray-700 hover:bg-gray-600 disabled:opacity-40 disabled:cursor-not-allowed"
                    >
                      +
                    </button>
                  </div>
                  <span className="text-gray-500 text-xs">
                    Seed: {run.seed ?? '—'} · {difficultyLabel(run.difficulty ?? 1)}
                  </span>
                </div>
              )}
              <div className="flex gap-3 items-start w-fit max-w-full min-h-0">
              <div className="overflow-auto border border-gray-700 rounded shrink-0 w-fit">
                <canvas
                  ref={canvasRef}
                  onMouseMove={(ev) => {
                    if (!mapData || !run) return;
                    const canvas = canvasRef.current;
                    if (!canvas) return;
                    const rect = canvas.getBoundingClientRect();
                    const cellSize = (BASE_CELL_SIZE * zoomPercent) / 100;
                    const gx = Math.floor((ev.clientX - rect.left - GUTTER) / cellSize);
                    const gy = Math.floor((ev.clientY - rect.top - GUTTER) / cellSize);
                    let hit: number | null = null;
                    for (const [id, pos] of placementPositions) {
                      if (pos[0] === gx && pos[1] === gy) {
                        hit = id;
                        break;
                      }
                    }
                    setFocusedPlacementId(hit);
                  }}
                  onMouseLeave={() => setFocusedPlacementId(null)}
                />
              </div>
              {focusedPlacementId != null && (() => {
                const template = creatureByPlacementId.get(focusedPlacementId);
                const rs = replayStateByPlacement.get(focusedPlacementId);
                const cardHp = displayHpStats.get(focusedPlacementId);
                const initEvt = run.events.find(
                  (e) => e.event_type === 'initiative' && e.actor_id === focusedPlacementId,
                );
                if (!template || !rs || !cardHp) return null;
                const cardState = { ...rs, hp: cardHp };
                return (
                  <CreatureCard
                    creature={template}
                    placementName={initEvt?.actor_name ?? template.name}
                    replayState={cardState}
                    resourceRows={getResourceRows(template, cardState)}
                    preparedSpells={resolvePreparedSpells(template, spellById)}
                  />
                );
              })()}
              </div>

              
            </>
          )}
        </div>
      </div>
    </div>
  );
}
