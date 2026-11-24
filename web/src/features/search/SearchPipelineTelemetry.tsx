import React from 'react';
import { SearchPipelineTelemetrySummary } from '../../types/search.types';
import { Activity, Zap, Cpu, Database, Layers, ArrowRight } from 'lucide-react';

export interface SearchPipelineTelemetryProps {
  telemetry: SearchPipelineTelemetrySummary;
  isExecuting?: boolean;
}

export const SearchPipelineTelemetry: React.FC<SearchPipelineTelemetryProps> = ({
  telemetry,
  isExecuting = false,
}) => {
  const getStageIcon = (stage: string) => {
    switch (stage) {
      case 'specter2_embedding':
        return <Cpu className="w-3.5 h-3.5 text-accent-purple" />;
      case 'pgvector_hnsw':
        return <Database className="w-3.5 h-3.5 text-accent-blue" />;
      case 'bm25_lexical':
        return <Database className="w-3.5 h-3.5 text-accent-teal" />;
      case 'weighted_rrf':
        return <Layers className="w-3.5 h-3.5 text-accent-amber" />;
      case 'cross_encoder':
        return <Zap className="w-3.5 h-3.5 text-accent-green" />;
      default:
        return <Activity className="w-3.5 h-3.5 text-accent-blue" />;
    }
  };

  return (
    <div className="w-full max-w-4xl mx-auto rounded-xl bg-[#111C2E]/90 border border-border-subtle p-4 backdrop-blur-md shadow-lg select-none space-y-3">
      {/* Top Header: Total Latency & Candidates Pipeline Summary */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border-subtle/70 pb-2.5">
        <div className="flex items-center gap-2">
          <Activity className="w-4 h-4 text-cyan-400" />
          <span className="text-xs font-bold text-text-primary uppercase tracking-wider font-mono">
            Multi-Vector Pipeline Execution
          </span>
          {isExecuting && (
            <span className="text-[10px] px-2 py-0.5 rounded-full bg-cyan-500/20 text-cyan-400 border border-cyan-500/30 font-mono animate-pulse">
              RUNNING
            </span>
          )}
        </div>

        <div className="flex items-center gap-3 text-xs font-mono">
          <span className="text-text-muted">
            Candidates: <strong className="text-text-primary">{telemetry.denseCandidatesRetrieved} Dense</strong> +{' '}
            <strong className="text-text-primary">{telemetry.sparseCandidatesRetrieved} Sparse</strong> →{' '}
            <strong className="text-accent-amber">{telemetry.fusedCandidatesCount} Fused</strong> →{' '}
            <strong className="text-accent-green">{telemetry.rerankedFinalCount} Top Ranked</strong>
          </span>
          <span className="px-2.5 py-0.5 rounded-md bg-accent-green/15 text-accent-green border border-accent-green/30 font-bold">
            ⚡ {telemetry.totalLatencyMs} ms Total
          </span>
        </div>
      </div>

      {/* 5 Pipeline Stages Strip */}
      <div className="grid grid-cols-1 sm:grid-cols-5 gap-2 items-center">
        {telemetry.stages.map((st, idx) => (
          <React.Fragment key={st.stage}>
            <div className="p-2.5 rounded-lg bg-surface-elevated/50 border border-border-subtle/80 space-y-1 hover:border-accent-blue/40 transition-all">
              <div className="flex items-center justify-between text-[11px] font-bold text-text-primary">
                <div className="flex items-center gap-1.5 truncate">
                  {getStageIcon(st.stage)}
                  <span className="truncate">{st.label}</span>
                </div>
                <span className="font-mono text-cyan-400 font-semibold flex-shrink-0">
                  {st.latencyMs} ms
                </span>
              </div>

              <div className="flex items-center justify-between text-[10px] text-text-muted font-mono">
                <span className="truncate">{st.sublabel}</span>
              </div>
            </div>

            {idx < telemetry.stages.length - 1 && (
              <div className="hidden sm:flex items-center justify-center -mx-1 text-border-subtle pointer-events-none">
                <ArrowRight className="w-3.5 h-3.5 text-accent-blue/40" />
              </div>
            )}
          </React.Fragment>
        ))}
      </div>
    </div>
  );
};
