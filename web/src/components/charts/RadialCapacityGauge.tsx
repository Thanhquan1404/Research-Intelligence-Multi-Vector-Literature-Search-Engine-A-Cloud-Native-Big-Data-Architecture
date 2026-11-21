import React from 'react';
import { getPercentageStatus, getStatusColorHex } from '../../utils/statusColors';

export interface RadialCapacityGaugeProps {
  percentage: number;
  size?: number;
  strokeWidth?: number;
  label?: string;
  sublabel?: string;
}

export const RadialCapacityGauge: React.FC<RadialCapacityGaugeProps> = ({
  percentage,
  size = 130,
  strokeWidth = 10,
  label,
  sublabel,
}) => {
  const safePct = Math.min(Math.max(percentage, 0), 100);
  const status = getPercentageStatus(safePct);
  const color = getStatusColorHex(status);

  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const strokeDashoffset = circumference - (safePct / 100) * circumference;

  return (
    <div className="flex flex-col items-center justify-center">
      <div className="relative flex items-center justify-center" style={{ width: size, height: size }}>
        <svg width={size} height={size} className="rotate-[-90deg]">
          {/* Background Ring */}
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            stroke="#1D2D45"
            strokeWidth={strokeWidth}
            fill="transparent"
          />
          {/* Progress Ring */}
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            stroke={color}
            strokeWidth={strokeWidth}
            strokeDasharray={circumference}
            strokeDashoffset={strokeDashoffset}
            strokeLinecap="round"
            fill="transparent"
            className="transition-all duration-700 ease-out"
          />
        </svg>

        {/* Center Label */}
        <div className="absolute inset-0 flex flex-col items-center justify-center text-center">
          <span className="text-xl font-bold font-mono tracking-tight text-text-primary tabular-nums">
            {safePct.toFixed(1)}%
          </span>
          {sublabel && (
            <span className="text-[10px] font-medium text-text-muted mt-0.5 uppercase tracking-wider">
              {sublabel}
            </span>
          )}
        </div>
      </div>
      {label && (
        <span className="text-xs font-medium text-text-secondary mt-2 text-center">
          {label}
        </span>
      )}
    </div>
  );
};
