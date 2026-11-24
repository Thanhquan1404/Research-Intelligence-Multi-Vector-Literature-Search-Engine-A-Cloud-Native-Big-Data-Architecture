import React from 'react';
import { SearchAcrossSource } from '../../types/search.types';
import { Zap, FileText, Database, HardDrive, Code2, CheckCircle2 } from 'lucide-react';

export interface SearchAcrossMatrixProps {
  sources: SearchAcrossSource[];
  onToggleSource?: (id: string) => void;
  clusterReady?: boolean;
}

export const SearchAcrossMatrix: React.FC<SearchAcrossMatrixProps> = ({
  sources,
  onToggleSource,
  clusterReady = true,
}) => {
  const getSourceIcon = (iconType: string) => {
    switch (iconType) {
      case 'document':
        return <FileText className="w-4 h-4 text-accent-blue" />;
      case 'database':
        return <Database className="w-4 h-4 text-accent-blue" />;
      case 'storage':
        return <HardDrive className="w-4 h-4 text-accent-blue" />;
      case 'code':
        return <Code2 className="w-4 h-4 text-accent-blue" />;
      default:
        return <FileText className="w-4 h-4 text-accent-blue" />;
    }
  };

  return (
    <div className="w-full max-w-4xl mx-auto rounded-2xl bg-[#111C2E]/80 border border-border-subtle/80 p-5 backdrop-blur-md shadow-xl select-none">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-5">
        {/* Left Section: "Search Across" Categories */}
        <div className="space-y-3">
          {/* Section Header */}
          <div className="flex items-center gap-2 text-xs font-bold text-text-primary uppercase tracking-wider">
            <Zap className="w-4 h-4 text-accent-amber fill-accent-amber/20" />
            <span>Search Across</span>
          </div>

          {/* 4 Connected Source Cards */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
            {sources.map((src) => {
              const isActive = src.active !== false;

              return (
                <div
                  key={src.id}
                  onClick={() => onToggleSource?.(src.id)}
                  title={`Indexed items: ${src.indexedCount.toLocaleString()}`}
                  className={`flex items-center gap-2.5 p-2.5 rounded-xl border transition-all duration-150 cursor-pointer ${
                    isActive
                      ? 'bg-surface-elevated/70 border-border-subtle hover:border-accent-blue/50'
                      : 'bg-black/20 border-border-subtle/40 opacity-50 hover:opacity-80'
                  }`}
                >
                  {/* Icon Squircle */}
                  <div className="w-8 h-8 rounded-lg bg-accent-blue/15 border border-accent-blue/30 flex items-center justify-center flex-shrink-0">
                    {getSourceIcon(src.icon)}
                  </div>

                  {/* Text Labels */}
                  <div className="min-w-0">
                    <div className="text-xs font-semibold text-text-primary truncate">
                      {src.name}
                    </div>
                    {src.subtext && (
                      <div className="text-[10px] text-text-muted truncate">
                        {src.subtext}
                      </div>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Right Section: Cluster Status Indicator */}
        <div className="flex md:flex-col md:items-end justify-between md:justify-center pt-3 md:pt-0 border-t md:border-t-0 md:border-l border-border-subtle/60 md:pl-6 flex-shrink-0 space-y-1">
          <div className="flex items-center gap-2">
            <span className="relative flex h-2.5 w-2.5">
              {clusterReady && (
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-accent-green opacity-75" />
              )}
              <span
                className={`relative inline-flex rounded-full h-2.5 w-2.5 ${
                  clusterReady ? 'bg-accent-green' : 'bg-accent-amber'
                }`}
              />
            </span>
            <span className="text-xs font-bold text-accent-green tracking-wide">
              {clusterReady ? 'Ready' : 'Degraded'}
            </span>
          </div>

          <div className="text-[11px] font-mono text-text-muted flex items-center gap-1">
            <CheckCircle2 className="w-3 h-3 text-accent-green/80 inline" />
            <span>All systems operational</span>
          </div>
        </div>
      </div>
    </div>
  );
};
