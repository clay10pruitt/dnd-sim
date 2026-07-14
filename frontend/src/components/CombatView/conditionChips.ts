/** Conditions omitted from canvas chips (hidden mechanics or redundant UI). */
const CANVAS_SKIP_CONDITIONS = new Set(['hidden', 'unconscious']);

export function formatConditionChipLabel(conditionId: string): string {
  return conditionId
    .split('_')
    .map((word) => (word ? word.charAt(0).toUpperCase() + word.slice(1) : ''))
    .join(' ');
}

export function conditionsForCanvasChips(
  conditions: string[],
  opts: { isDead: boolean },
): string[] {
  if (opts.isDead) return [];
  return conditions.filter((c) => !CANVAS_SKIP_CONDITIONS.has(c));
}

export type ConditionChipLayout = {
  label: string;
  centerY: number;
};

export function layoutConditionChips(
  cy: number,
  tokenRadius: number,
  conditions: string[],
  cellSize: number,
  flipAbove: boolean,
  statsBlockHeight: number,
): ConditionChipLayout[] {
  if (conditions.length === 0) return [];

  const chipH = Math.max(10, Math.floor(cellSize * 0.22));
  const gap = 2;
  const paddingAboveToken = 4;

  const stackBottom = flipAbove
    ? cy - tokenRadius - statsBlockHeight - paddingAboveToken
    : cy - tokenRadius - paddingAboveToken;

  return conditions.map((conditionId, index) => ({
    label: formatConditionChipLabel(conditionId),
    centerY: stackBottom - chipH / 2 - index * (chipH + gap),
  }));
}

export function drawConditionChip(
  ctx: CanvasRenderingContext2D,
  cx: number,
  centerY: number,
  label: string,
  cellSize: number,
): void {
  const fs = Math.max(8, Math.floor(cellSize * 0.17));
  const padX = 4;
  const padY = 2;

  ctx.save();
  ctx.font = `600 ${fs}px sans-serif`;
  const textW = ctx.measureText(label).width;
  const chipW = textW + padX * 2;
  const chipH = fs + padY * 2;
  const x = cx - chipW / 2;
  const y = centerY - chipH / 2;
  const radius = 3;

  ctx.fillStyle = 'rgba(55, 65, 81, 0.92)';
  ctx.strokeStyle = 'rgba(251, 191, 36, 0.55)';
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.roundRect(x, y, chipW, chipH, radius);
  ctx.fill();
  ctx.stroke();

  ctx.fillStyle = '#fcd34d';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText(label, cx, centerY);
  ctx.restore();
}
