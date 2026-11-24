import React from 'react';
import { Wifi, ShieldCheck, Clock } from 'lucide-react';
import { Badge } from '../ui/Badge';

export interface TopHeaderProps {
  pageTitle: string;
  isMockMode?: boolean;
  isSysusrAuthenticated?: boolean;
  lastUpdated?: string;
}

export const TopHeader: React.FC<TopHeaderProps> = ({
  pageTitle,
  isMockMode = true,
  isSysusrAuthenticated = false,
  lastUpdated,
}) => {
  return (
    <header className="h-16 px-6 bg-canvas border-b border-border-subtle flex items-center justify-between gap-4 sticky top-0 z-30">
      {/* Page Title & Breadcrumb */}
      <div>
        <h2 className="text-base font-bold text-text-primary flex items-center gap-2">
          {pageTitle}
        </h2>
      </div>

      {/* Status Indicators & Metadata */}
      <div className="flex items-center gap-3">
        {/* Mock Data Indicator */}
        {isMockMode && (
          <Badge variant="purple" size="sm">
            Mock Simulation Mode
          </Badge>
        )}

        {/* Live Stream Pulse */}
        <div className="flex items-center gap-2 px-2.5 py-1 rounded-md bg-surface border border-border-subtle text-xs text-text-secondary font-mono">
          <span className="relative flex h-2 w-2">
            <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-accent-green opacity-75"></span>
            <span className="relative inline-flex rounded-full h-2 w-2 bg-accent-green"></span>
          </span>
          <Wifi className="w-3.5 h-3.5 text-accent-green" />
          <span className="hidden sm:inline">Telemetry Active (2s)</span>
        </div>

        {/* Sysusr Status Pill */}
        <div className="flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-surface border border-border-subtle text-xs font-mono">
          <ShieldCheck className={`w-3.5 h-3.5 ${isSysusrAuthenticated ? 'text-accent-green' : 'text-text-muted'}`} />
          <span className={isSysusrAuthenticated ? 'text-accent-green font-semibold' : 'text-text-muted'}>
            {isSysusrAuthenticated ? 'sysusr: Auth' : 'sysusr: Locked'}
          </span>
        </div>

        {/* Clock */}
        {lastUpdated && (
          <div className="hidden lg:flex items-center gap-1.5 text-xs text-text-muted font-mono">
            <Clock className="w-3.5 h-3.5" />
            <span className="tabular-nums">{lastUpdated}</span>
          </div>
        )}
      </div>
    </header>
  );
};
