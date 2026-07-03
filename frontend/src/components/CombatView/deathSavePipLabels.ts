function pipRow(filled: number, empty: number): string {
  return `${'●'.repeat(filled)}${'○'.repeat(Math.max(0, empty))}`;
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

export function formatDeathSavePipRow(filled: number, empty: number): string {
  return pipRow(filled, empty);
}
