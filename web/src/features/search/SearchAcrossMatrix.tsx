import React from 'react';
import { Server, Database, HardDrive, Cpu } from 'lucide-react';
import { SearchServiceStatusItem } from '../../types/search.types';

interface SearchAcrossMatrixProps {
  services: SearchServiceStatusItem[];
  clusterReady: boolean;
  isLoading: boolean;
  isApiConnected: boolean;
}

export const SearchAcrossMatrix: React.FC<SearchAcrossMatrixProps> = ({
  services,
  clusterReady,
  isLoading,
  isApiConnected,
}) => {
  const renderIcon = (id: SearchServiceStatusItem['id']) => {
    switch (id) {
      case 'fastapi':
        return <Server className="w-4 h-4 text-accent-blue" />;
      case 'pgvector':
        return <Database className="w-4 h-4 text-accent-purple" />;
      case 'minio':
        return <HardDrive className="w-4 h-4 text-accent-teal" />;
      case 'specter2':
        return <Cpu className="w-4 h-4 text-accent-green" />;
    }
  };

  return (
    <div className="w-full max-w-4xl mx-auto mt-5 p-4 rounded-xl bg-surface/60 border border-border-subtle/80 backdrop-blur-sm">
      <div className="flex flex-col md:flex-row items-center justify-between gap-4">
        <div className="flex-1 w-full">
          <div className="text-[11px] font-semibold uppercase tracking-wider text-text-muted mb-2.5 flex items-center justify-between">
            <span>Search Across — Live Service Health</span>
            {isLoading && <span className="font-mono text-[10px]">Probing nodes...</span>}
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
            {services.map((svc) => {
              const isUp = svc.status === 'UP';
              const isDown = svc.status === 'DOWN';
              return (
                <div
                  key={svc.id}
                  className={`flex items-center gap-2.5 px-3 py-2.5 rounded-lg border text-left ${
                    isUp
                      ? 'bg-surface-elevated/80 border-border-subtle text-text-primary'
                      : isDown
                      ? 'bg-accent-red/10 border-accent-red/30 text-text-primary'
                      : 'bg-surface-elevated/30 border-border-subtle/40 text-text-muted'
                  }`}
                >
                  <div className="p-1.5 rounded-md bg-canvas/80 border border-border-subtle/60 shrink-0">
                    {renderIcon(svc.id)}
                  </div>
                  <div className="min-w-0 flex-1">
                    <div className="text-xs font-semibold truncate">{svc.name}</div>
                    <div className="text-[10px] text-text-muted font-mono truncate">
                      {svc.nodeLabel}
                    </div>
                  </div>
                  <div className="text-right shrink-0 font-mono">
                    <div
                      className={`text-[10px] font-bold flex items-center justify-end gap-1 ${
                        isUp
                          ? 'text-accent-green'
                          : isDown
                          ? 'text-accent-red'
                          : 'text-text-muted'
                      }`}
                    >
                      <span
                        className={`w-1.5 h-1.5 rounded-full ${
                          isUp
                            ? 'bg-accent-green'
                            : isDown
                            ? 'bg-accent-red'
                            : 'bg-text-muted'
                        }`}
                      />
                      {svc.status}
                    </div>
                    <div className="text-[10px] text-text-muted tabular-nums">
                      {svc.latencyMs !== null ? `${svc.latencyMs.toFixed(1)}ms` : '—'}
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Right: Real-Time Search Readiness */}
        <div className="w-full md:w-auto flex flex-col items-start md:items-end justify-center pl-0 md:pl-6 md:border-l border-border-subtle/60 pt-2 md:pt-0">
          <div className="text-[10px] font-semibold uppercase tracking-wider text-text-muted mb-1">
            Search Pipeline
          </div>
          <div className="flex items-center gap-2">
            <span
              className={`w-2 h-2 rounded-full ${
                !isApiConnected || !clusterReady
                  ? 'bg-accent-red'
                  : 'bg-accent-green animate-pulse'
              }`}
            />
            <span
              className={`text-xs font-bold font-mono ${
                !isApiConnected || !clusterReady
                  ? 'text-accent-red'
                  : 'text-accent-green'
              }`}
            >
              {!isApiConnected ? 'API Not Connected' : clusterReady ? 'Ready' : 'Unavailable'}
            </span>
          </div>
          <div className="text-[10px] text-text-muted mt-0.5 font-mono">
            {!isApiConnected
              ? 'Backend unreachable'
              : clusterReady
              ? 'pgvector + SPECTER2 online'
              : 'Critical search service down'}
          </div>
        </div>
      </div>
    </div>
  );
};
