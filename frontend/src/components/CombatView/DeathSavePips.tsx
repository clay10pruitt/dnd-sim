type Props = {
  successes: number;
  failures: number;
  layout?: 'horizontal' | 'stacked';
  size?: 'sm' | 'md';
};

function pipRow(filled: number, empty: number): string {
  return `${'●'.repeat(filled)}${'○'.repeat(Math.max(0, empty))}`;
}

export function DeathSavePips({
  successes,
  failures,
  layout = 'horizontal',
  size = 'md',
}: Props) {
  const textClass = size === 'md' ? 'text-sm tracking-widest' : 'text-xs tracking-wide';

  if (layout === 'stacked') {
    const gapClass = size === 'md' ? 'gap-1' : 'gap-0.5';
    return (
      <div className={`mt-1 flex flex-col ${gapClass} ${textClass} font-mono leading-none`}>
        <span className="text-emerald-400" title="Death save successes">
          S {pipRow(successes, 3 - successes)}
        </span>
        <span className="text-rose-400" title="Death save failures">
          F {pipRow(failures, 3 - failures)}
        </span>
      </div>
    );
  }

  return (
    <div className={`mt-1 flex gap-3 ${textClass} font-mono leading-none`}>
      <span className="text-emerald-400" title="Death save successes">
        S {pipRow(successes, 3 - successes)}
      </span>
      <span className="text-rose-400" title="Death save failures">
        F {pipRow(failures, 3 - failures)}
      </span>
    </div>
  );
}

/** Canvas label fragments for map tokens (success above failure). */
export function deathSavePipLabels(successes: number, failures: number): {
  success: string;
  failure: string;
} {
  return {
    success: `S ${pipRow(successes, 3 - successes)}`,
    failure: `F ${pipRow(failures, 3 - failures)}`,
  };
}
