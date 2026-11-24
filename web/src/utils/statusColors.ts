export function getPercentageStatus(pct: number): 'normal' | 'warning' | 'critical' {
  if (pct >= 85) return 'critical';
  if (pct >= 70) return 'warning';
  return 'normal';
}

export function getStatusColorHex(status: 'normal' | 'warning' | 'critical'): string {
  switch (status) {
    case 'critical':
      return '#EF4444'; // Red
    case 'warning':
      return '#F59E0B'; // Amber
    case 'normal':
    default:
      return '#22C55E'; // Green
  }
}

export function getStatusBadgeClasses(status: 'normal' | 'warning' | 'critical'): string {
  switch (status) {
    case 'critical':
      return 'bg-accent-red/15 text-accent-red border-accent-red/30';
    case 'warning':
      return 'bg-accent-amber/15 text-accent-amber border-accent-amber/30';
    case 'normal':
    default:
      return 'bg-accent-green/15 text-accent-green border-accent-green/30';
  }
}
