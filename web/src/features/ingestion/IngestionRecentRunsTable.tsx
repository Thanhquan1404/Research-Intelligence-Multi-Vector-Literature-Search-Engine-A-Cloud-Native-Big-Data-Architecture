import React, { useState } from 'react';
import {
  Layers,
  ChevronDown,
  ChevronUp,
  CheckCircle2,
  XCircle,
  AlertTriangle,
} from 'lucide-react';
import { Card, CardHeader, CardTitle, CardContent } from '../../components/ui/Card';
import { EmptyState } from '../../components/ui/EmptyState';
import { WorkerCycleRun } from '../../types/ingestionWorker.types';

interface IngestionRecentRunsTableProps {
  runs: WorkerCycleRun[];
  isOffline: boolean;
}

function formatDuration(seconds: number | null): string {
  if (seconds === null) return '—';
  if (seconds < 60) return `${seconds.toFixed(1)}s`;
  const mins = Math.floor(seconds / 60);
  const rem = Math.round(seconds % 60);
  return `${mins}m ${rem}s`;
}

export const IngestionRecentRunsTable: React.FC<IngestionRecentRunsTableProps> = ({
  runs,
  isOffline,
}) => {
  const [expandedId, setExpandedId] = useState<string | null>(null);

  return (
    <Card className="h-full">
      <CardHeader className="pb-3">
        <CardTitle className="flex items-center gap-2">
          <Layers className="w-4 h-4 text-accent-teal" />
          <span>Recent Ingestion Cycles</span>
        </CardTitle>
        <div className="text-xs text-text-muted">
          Persisted cycle execution history from data/worker/worker_run_history.json (click row to inspect stations)
        </div>
      </CardHeader>

      <CardContent className="p-0">
        {isOffline ? (
          <div className="p-8">
            <EmptyState
              title="Run History Unavailable"
              description="FastAPI worker endpoint is offline. No synthetic runs are displayed."
            />
          </div>
        ) : runs.length === 0 ? (
          <div className="p-8">
            <EmptyState
              title="No Ingestion Cycles Recorded"
              description="Start scripts/run_worker.py and execute a cycle to view live station breakdowns."
            />
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-surface-elevated/80 border-y border-border-subtle/80 text-text-muted font-medium uppercase text-[10px] tracking-wider font-mono">
                <tr>
                  <th className="py-2.5 px-4">Cycle ID</th>
                  <th className="py-2.5 px-4">Started (Local)</th>
                  <th className="py-2.5 px-4">Status</th>
                  <th className="py-2.5 px-4">Papers</th>
                  <th className="py-2.5 px-4">Duration</th>
                  <th className="py-2.5 px-4 text-right">Details</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border-subtle/40">
                {runs.map((run) => {
                  const isExpanded = expandedId === run.cycleId;
                  const statusBadge =
                    run.status === 'SUCCESS'
                      ? 'bg-accent-green/15 text-accent-green border-accent-green/30'
                      : run.status === 'BLOCKED'
                      ? 'bg-accent-amber/15 text-accent-amber border-accent-amber/30'
                      : 'bg-accent-red/15 text-accent-red border-accent-red/30';

                  return (
                    <React.Fragment key={run.cycleId}>
                      <tr
                        onClick={() =>
                          setExpandedId((prev) => (prev === run.cycleId ? null : run.cycleId))
                        }
                        className="cursor-pointer transition-colors hover:bg-surface-elevated/60"
                      >
                        <td className="py-3 px-4 font-mono font-semibold text-text-primary">
                          <div>{run.cycleId}</div>
                          <div className="text-[10px] text-text-muted font-normal">
                            {run.triggerSource} • {run.categories.join(', ')}
                          </div>
                        </td>
                        <td className="py-3 px-4 font-mono tabular-nums text-text-secondary">
                          {new Date(run.startedAtUtc).toLocaleString()}
                        </td>
                        <td className="py-3 px-4">
                          <span
                            className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-semibold font-mono border ${statusBadge}`}
                          >
                            {run.status}
                          </span>
                        </td>
                        <td className="py-3 px-4 font-mono tabular-nums text-text-secondary">
                          {run.downloadedCount}/{run.paperLimitRequested} PDFs • {run.vectorizedCount} vec
                        </td>
                        <td className="py-3 px-4 font-mono tabular-nums text-text-secondary">
                          {formatDuration(run.durationSeconds)}
                        </td>
                        <td className="py-3 px-4 text-right text-text-muted">
                          {isExpanded ? (
                            <ChevronUp className="w-4 h-4 inline text-text-primary" />
                          ) : (
                            <ChevronDown className="w-4 h-4 inline" />
                          )}
                        </td>
                      </tr>

                      {isExpanded && (
                        <tr className="bg-surface/90 border-b border-border-subtle">
                          <td colSpan={6} className="p-4 space-y-3">
                            {run.errorMessage && (
                              <div className="p-2.5 rounded-lg bg-accent-red/10 border border-accent-red/30 text-accent-red text-xs font-mono">
                                {run.errorMessage}
                              </div>
                            )}

                            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2.5">
                              {run.stations.map((st, idx) => (
                                <div
                                  key={`${run.cycleId}-${st.stationId}-${idx}`}
                                  className="p-2.5 rounded-lg bg-surface-elevated/70 border border-border-subtle/80 space-y-1"
                                >
                                  <div className="flex items-center justify-between text-[11px] font-mono">
                                    <span className="font-semibold text-text-primary">
                                      {st.stationId}
                                    </span>
                                    <span className="inline-flex items-center gap-1">
                                      {st.status === 'OK' ? (
                                        <CheckCircle2 className="w-3.5 h-3.5 text-accent-green" />
                                      ) : st.status === 'FAIL' ? (
                                        <XCircle className="w-3.5 h-3.5 text-accent-red" />
                                      ) : (
                                        <AlertTriangle className="w-3.5 h-3.5 text-accent-amber" />
                                      )}
                                      <span className="text-text-secondary">{st.status}</span>
                                    </span>
                                  </div>
                                  <div className="text-[10px] font-mono text-text-muted">
                                    Items: {st.itemsProcessed ?? '—'} • Duration:{' '}
                                    {formatDuration(st.durationSeconds)}
                                  </div>
                                  {st.errorMessage && (
                                    <div className="text-[10px] font-mono text-accent-red truncate">
                                      {st.errorMessage}
                                    </div>
                                  )}
                                </div>
                              ))}
                            </div>
                          </td>
                        </tr>
                      )}
                    </React.Fragment>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </CardContent>
    </Card>
  );
};
