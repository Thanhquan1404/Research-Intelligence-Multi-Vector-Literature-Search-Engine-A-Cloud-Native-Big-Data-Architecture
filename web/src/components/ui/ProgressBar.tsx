import React from 'react';
import { clsx } from 'clsx';
import { getPercentageStatus } from '../../utils/statusColors';

export interface ProgressBarProps {
  value: number; // Percentage (0 - 100)
  max?: number;
  showLabel?: boolean;
  size?: 'sm' | 'md' | 'lg';
  className?: string;
}

export const ProgressBar: React.FC<ProgressBarProps> = ({
  value,
  max = 100,
  showLabel = false,
  size = 'md',
  className,
}) => {
  const percentage = Math.min(Math.max((value / max) * 100, 0), 100);
  const status = getPercentageStatus(percentage);

  const heightClasses = {
    sm: 'h-1.5',
    md: 'h-2.5',
    lg: 'h-3.5',
  };

  const barColor =
    status === 'critical'
      ? 'bg-accent-red'
      : status === 'warning'
      ? 'bg-accent-amber'
      : 'bg-accent-green';

  return (
    <div className={clsx('w-full', className)}>
      {showLabel && (
        <div className="flex justify-between items-center text-xs font-mono text-text-secondary mb-1.5">
          <span>Capacity Utilization</span>
          <span className="font-semibold text-text-primary tabular-nums">
            {percentage.toFixed(1)}%
          </span>
        </div>
      )}
      <div className={clsx('w-full bg-slate-800/80 rounded-full overflow-hidden border border-border-subtle/40', heightClasses[size])}>
        <div
          className={clsx('h-full transition-all duration-500 ease-out rounded-full', barColor)}
          style={{ width: `${percentage}%` }}
        />
      </div>
    </div>
  );
};
