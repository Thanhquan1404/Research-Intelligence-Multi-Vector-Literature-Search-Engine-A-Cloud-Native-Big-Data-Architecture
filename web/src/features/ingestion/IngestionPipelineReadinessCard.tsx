import React from 'react';
import { Activity, CheckCircle2, XCircle, MinusCircle, Terminal } from 'lucide-react';
import { Card, CardHeader, CardTitle, CardContent } from '../../components/ui/Card';
import { WorkerStatusSnapshot } from '../../types/ingestionWorker.types';

interface IngestionPipelineReadinessCardProps {
  status: WorkerStatusSnapshot | null;
  isOffline: boolean;
}

const STAGE_LABELS: Record<string, string> = {
  arxiv_api: 'arXiv Atom API',
  kafka: 'Kafka Broker',
  minio: 'MinIO S3 Lake',
  pgvector: 'PgBouncer / pgvector',
  specter2: 'SPECTER2 GPU Daemon',
};

export const IngestionPipelineReadinessCard: React.FC<IngestionPipelineReadinessCardProps> = ({
  status,
  isOffline,
}) => {
  const isReady = Boolean(status?.readiness.isReady) && !isOffline;
  const workerOnline = Boolean(status?.runtime.workerOnline) && !isOffline;

  return (
    <Card className="h-full flex flex-col justify-start">
      <CardHeader className="flex flex-row items-center justify-between pb-3">
        <CardTitle className="flex items-center gap-2">
          <Activity
            className={`w-4 h-4 ${
              isOffline
                ? 'text-accent-red'
                : isReady && workerOnline
                ? 'text-accent-green'
                : 'text-accent-amber'
            }`}
          />
          <span>Pipeline Stage Readiness</span>
        </CardTitle>
        <span
          className={`px-2.5 py-0.5 rounded-full text-[11px] font-semibold font-mono border ${
            isOffline
              ? 'bg-accent-red/15 text-accent-red border-accent-red/30'
              : isReady && workerOnline
              ? 'bg-accent-green/15 text-accent-green border-accent-green/30'
              : 'bg-accent-amber/15 text-accent-amber border-accent-amber/30'
          }`}
        >
          {isOffline ? 'API OFFLINE' : isReady && workerOnline ? 'ALL READY' : 'GATE BLOCKED'}
        </span>
      </CardHeader>

      <CardContent className="space-y-2.5 pt-1">
        {/* Standalone Worker Process Tile */}
        <div className="p-2.5 rounded-lg bg-surface-elevated/50 border border-border-subtle/70 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <Terminal
              className={`w-4 h-4 ${workerOnline ? 'text-accent-green' : 'text-accent-red'}`}
            />
            <div>
              <div className="text-xs font-semibold text-text-primary">
                Standalone Worker Process
              </div>
              <div className="text-[10px] font-mono text-text-muted">
                {workerOnline
                  ? `PID ${status?.runtime.pid} • ${status?.runtime.lifecycleStatus}`
                  : 'Run `python scripts/run_worker.py`'}
              </div>
            </div>
          </div>
          <span
            className={`text-[11px] font-mono font-semibold ${
              workerOnline ? 'text-accent-green' : 'text-accent-red'
            }`}
          >
            {workerOnline ? 'ONLINE' : 'OFFLINE'}
          </span>
        </div>

        {/* 5 Pipeline Stages */}
        {isOffline || !status ? (
          <div className="p-4 rounded-lg bg-surface-elevated/30 border border-border-subtle/60 text-center text-xs text-text-muted font-mono">
            Stage probes unavailable while FastAPI is offline.
          </div>
        ) : (
          <div className="space-y-2">
            {status.readiness.stages.map((stage) => {
              const isUp = stage.status === 'UP';
              const isSkipped = stage.status === 'SKIPPED';
              return (
                <div
                  key={stage.stageId}
                  className={`p-2.5 rounded-lg border flex items-center justify-between gap-2 ${
                    isUp
                      ? 'bg-surface-elevated/40 border-border-subtle/70'
                      : isSkipped
                      ? 'bg-surface-elevated/25 border-border-subtle/50'
                      : 'bg-accent-red/10 border-accent-red/30'
                  }`}
                >
                  <div className="flex items-center gap-2 min-w-0">
                    {isUp ? (
                      <CheckCircle2 className="w-4 h-4 text-accent-green flex-shrink-0" />
                    ) : isSkipped ? (
                      <MinusCircle className="w-4 h-4 text-text-muted flex-shrink-0" />
                    ) : (
                      <XCircle className="w-4 h-4 text-accent-red flex-shrink-0" />
                    )}
                    <div className="min-w-0">
                      <div className="text-xs font-semibold text-text-primary truncate">
                        {STAGE_LABELS[stage.stageId] || stage.stageId}
                      </div>
                      <div className="text-[10px] font-mono text-text-muted truncate">
                        {stage.targetHost}
                        {stage.targetPort ? `:${stage.targetPort}` : ''}
                        {stage.errorCode ? ` • ${stage.errorCode}` : ''}
                      </div>
                    </div>
                  </div>
                  <div className="text-right flex-shrink-0">
                    <div
                      className={`text-[11px] font-mono font-semibold ${
                        isUp
                          ? 'text-accent-green'
                          : isSkipped
                          ? 'text-text-muted'
                          : 'text-accent-red'
                      }`}
                    >
                      {stage.status}
                    </div>
                    <div className="text-[10px] font-mono tabular-nums text-text-muted">
                      {stage.latencyMs !== null ? `${stage.latencyMs.toFixed(1)} ms` : '—'}
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </CardContent>
    </Card>
  );
};
