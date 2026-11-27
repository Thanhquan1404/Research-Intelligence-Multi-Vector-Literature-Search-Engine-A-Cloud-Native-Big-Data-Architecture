import React from 'react';
import { ShieldCheck, Clock } from 'lucide-react';
import { Badge } from '../ui/Badge';
import { ConnectionStatusBadge } from '../ui/ConnectionStatusBadge';

export interface TopHeaderProps {
  pageTitle: string;
  isMockMode?: boolean;
  isApiConnected?: boolean;
  isSysusrAuthenticated?: boolean;
  lastUpdated?: string | null;
}

export const TopHeader: React.FC<TopHeaderProps> = ({
  pageTitle,
  isMockMode = false,
  isApiConnected = true,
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
