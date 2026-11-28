import React from 'react';
import { Play, CheckCircle2, Clock, AlertTriangle } from 'lucide-react';
import { WorkerKpiAggregates } from '../../types/ingestionWorker.types';

interface IngestionHeroKpiStripProps {
  kpis: WorkerKpiAggregates | null;
}

function formatDurationSeconds(seconds: number | null): string {
  if (seconds === null) return '—';
  if (seconds < 60) return `${seconds.toFixed(1)}s`;
  const mins = Math.floor(seconds / 60);
  const rem = Math.round(seconds % 60);
  return `${mins}m ${rem}s`;
}

export const IngestionHeroKpiStrip: React.FC<IngestionHeroKpiStripProps> = ({ kpis }) => {
  const totalCycles = kpis ? String(kpis.totalCycles) : '—';
  const successRate =
    kpis && kpis.successRatePct !== null ? `${kpis.successRatePct.toFixed(1)}%` : '—';
  const avgDuration = kpis ? formatDurationSeconds(kpis.avgDurationSeconds) : '—';
  const failuresAndBlocked = kpis ? String(kpis.failedCycles + kpis.blockedCycles) : '—';

  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
      <div className="p-4 rounded-xl bg-surface-elevated/60 border border-border-subtle/80 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-accent-teal/15 border border-accent-teal/30 flex items-center justify-center flex-shrink-0">
            <Play className="w-5 h-5 text-accent-teal" />
          </div>
          <div>
            <div className="text-xs text-text-muted font-medium">Ingestion Cycles</div>
            <div className="text-2xl font-bold font-mono tabular-nums text-text-primary tracking-tight">
              {totalCycles}
            </div>
            <div className="text-[11px] text-text-muted font-mono">
              {kpis ? `${kpis.totalPapersDownloaded} PDFs • ${kpis.totalPapersVectorized} vectors` : 'Awaiting live telemetry'}
            </div>
          </div>
        </div>
      </div>

      <div className="p-4 rounded-xl bg-surface-elevated/60 border border-border-subtle/80 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-accent-green/15 border border-accent-green/30 flex items-center justify-center flex-shrink-0">
            <CheckCircle2 className="w-5 h-5 text-accent-green" />
          </div>
          <div>
            <div className="text-xs text-text-muted font-medium">Success Rate</div>
            <div className="text-2xl font-bold font-mono tabular-nums text-text-primary tracking-tight">
              {successRate}
            </div>
            <div className="text-[11px] text-text-muted font-mono">
              {kpis ? `${kpis.successCycles} succeeded` : 'No cycle history'}
            </div>
          </div>
        </div>
      </div>

      <div className="p-4 rounded-xl bg-surface-elevated/60 border border-border-subtle/80 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-accent-blue/15 border border-accent-blue/30 flex items-center justify-center flex-shrink-0">
            <Clock className="w-5 h-5 text-accent-blue" />
          </div>
          <div>
            <div className="text-xs text-text-muted font-medium">Avg. Cycle Duration</div>
            <div className="text-2xl font-bold font-mono tabular-nums text-text-primary tracking-tight">
              {avgDuration}
            </div>
            <div className="text-[11px] text-text-muted font-mono">
              {kpis ? `${kpis.totalPapersStructured} JSON/Parquet structured` : 'Unmeasured'}
            </div>
          </div>
        </div>
      </div>

      <div className="p-4 rounded-xl bg-surface-elevated/60 border border-border-subtle/80 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-accent-red/15 border border-accent-red/30 flex items-center justify-center flex-shrink-0">
            <AlertTriangle className="w-5 h-5 text-accent-red" />
          </div>
          <div>
            <div className="text-xs text-text-muted font-medium">Failed / Blocked</div>
            <div className="text-2xl font-bold font-mono tabular-nums text-text-primary tracking-tight">
              {failuresAndBlocked}
            </div>
            <div className="text-[11px] text-text-muted font-mono">
              {kpis ? `${kpis.failedCycles} failed • ${kpis.blockedCycles} blocked` : 'Fail-closed gate active'}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
