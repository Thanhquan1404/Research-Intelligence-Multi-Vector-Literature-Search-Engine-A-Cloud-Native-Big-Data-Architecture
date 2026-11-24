import { Play, CheckCircle2, Clock, AlertTriangle } from 'lucide-react';
import { AirflowKpiMetrics } from '../../types/airflow.types';

interface AirflowHeroKpiStripProps {
  metrics: AirflowKpiMetrics;
}

import React, { useId } from 'react';


interface AirflowHeroKpiStripProps {
  metrics: AirflowKpiMetrics;
}

const Sparkline: React.FC<{ data: number[]; color: string }> = ({ data, color }) => {
  const gradientId = useId();

  if (!data || data.length < 2) return null;
  const width = 80;
  const height = 32;
  const paddingX = 4;
  const paddingY = 4;
  const min = Math.min(...data);
  const max = Math.max(...data);
  const range = max - min || 1;

  const coords = data.map((val, idx) => {
    const x = (idx / (data.length - 1)) * (width - paddingX * 2) + paddingX;
    const y = height - paddingY - ((val - min) / range) * (height - paddingY * 2);
    return { x, y };
  });

  const linePoints = coords.map((p) => `${p.x},${p.y}`).join(' ');

  // Close the polygon along the bottom edge (y = height) for the area fill
  const firstX = coords[0].x;
  const lastX = coords[coords.length - 1].x;
  const areaPoints = `${firstX},${height} ${linePoints} ${lastX},${height}`;

  return (
    <svg width={width} height={height} className="overflow-visible flex-shrink-0">
      <defs>
        <linearGradient id={gradientId} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor={color} stopOpacity={0.35} />
          <stop offset="100%" stopColor={color} stopOpacity={0} />
        </linearGradient>
      </defs>

      {/* Blurred / faded area under the line */}
      <polygon fill={`url(#${gradientId})`} points={areaPoints} />

      {/* Crisp sparkline stroke */}
      <polyline
        fill="none"
        stroke={color}
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
        points={linePoints}
      />
    </svg>
  );
};

export const AirflowHeroKpiStrip: React.FC<AirflowHeroKpiStripProps> = ({ metrics }) => {
  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
      {/* Card 1: Workflows */}
      <div className="p-4 rounded-xl bg-surface-elevated/60 border border-border-subtle/80 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-accent-teal/15 border border-accent-teal/30 flex items-center justify-center flex-shrink-0">
            <Play className="w-5 h-5 text-accent-teal fill-accent-teal/20" />
          </div>
          <div>
            <div className="text-xs text-text-muted font-medium">Workflows</div>
            <div className="text-2xl font-bold font-mono text-text-primary tracking-tight">
              {metrics.totalWorkflows}
            </div>
            <div className="text-[11px] text-accent-green font-medium flex items-center gap-1">
              <span>{metrics.workflowsDelta}</span>
            </div>
          </div>
        </div>
        <Sparkline data={metrics.workflowsTrend} color="#10B981" />
      </div>

      {/* Card 2: Success Rate */}
      <div className="p-4 rounded-xl bg-surface-elevated/60 border border-border-subtle/80 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-accent-green/15 border border-accent-green/30 flex items-center justify-center flex-shrink-0">
            <CheckCircle2 className="w-5 h-5 text-accent-green" />
          </div>
          <div>
            <div className="text-xs text-text-muted font-medium">Success Rate</div>
            <div className="text-2xl font-bold font-mono text-text-primary tracking-tight">
              {metrics.successRatePct.toFixed(1)}%
            </div>
            <div className="text-[11px] text-accent-green font-medium flex items-center gap-1">
              <span>{metrics.successRateDelta}</span>
            </div>
          </div>
        </div>
        <Sparkline data={metrics.successRateTrend} color="#10B981" />
      </div>

      {/* Card 3: Avg. Duration */}
      <div className="p-4 rounded-xl bg-surface-elevated/60 border border-border-subtle/80 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-accent-blue/15 border border-accent-blue/30 flex items-center justify-center flex-shrink-0">
            <Clock className="w-5 h-5 text-accent-blue" />
          </div>
          <div>
            <div className="text-xs text-text-muted font-medium">Avg. Duration</div>
            <div className="text-2xl font-bold font-mono text-text-primary tracking-tight">
              {metrics.avgDurationMin.toFixed(1)} <span className="text-sm font-normal text-text-muted">min</span>
            </div>
            <div className="text-[11px] text-accent-blue font-medium flex items-center gap-1">
              <span>{metrics.avgDurationDelta}</span>
            </div>
          </div>
        </div>
        <Sparkline data={metrics.avgDurationTrend} color="#3B82F6" />
      </div>

      {/* Card 4: Failures */}
      <div className="p-4 rounded-xl bg-surface-elevated/60 border border-border-subtle/80 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-accent-red/15 border border-accent-red/30 flex items-center justify-center flex-shrink-0">
            <AlertTriangle className="w-5 h-5 text-accent-red" />
          </div>
          <div>
            <div className="text-xs text-text-muted font-medium">Failures</div>
            <div className="text-2xl font-bold font-mono text-text-primary tracking-tight">
              {metrics.failuresCount}
            </div>
            <div className="text-[11px] text-text-muted font-medium flex items-center gap-1">
              <span>{metrics.failuresDelta}</span>
            </div>
          </div>
        </div>
        <Sparkline data={metrics.failuresTrend} color="#EF4444" />
      </div>
    </div>
  );
};
