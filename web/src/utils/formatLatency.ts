export function formatLatency(ms?: number | null): string {
  if (ms === null || ms === undefined || isNaN(ms)) return '—';
  if (ms < 1) return '< 1 ms';
  if (ms < 1000) return `${ms.toFixed(1)} ms`;
  return `${(ms / 1000).toFixed(2)} s`;
}
