import React from 'react';
import { Sidebar, PageId } from '../components/navigation/Sidebar';
import { TopHeader } from '../components/navigation/TopHeader';
import { AlertBanner } from '../components/feedback/AlertBanner';

export interface DashboardLayoutProps {
  activePage: PageId;
  onPageSelect: (page: PageId) => void;
  pageTitle: string;
  maxUsagePct: number;
  isMockMode?: boolean;
  isApiConnected?: boolean;
  isSysusrAuthenticated?: boolean;
  lastUpdated?: string | null;
  children: React.ReactNode;
}

export const DashboardLayout: React.FC<DashboardLayoutProps> = ({
  activePage,
  onPageSelect,
  pageTitle,
  maxUsagePct,
  isMockMode = false,
  isApiConnected = true,
  isSysusrAuthenticated = false,
  lastUpdated,
  children,
}) => {
  return (
    <div className="flex h-screen w-screen overflow-hidden bg-canvas text-text-primary">
      {/* 240px Persistent Sidebar */}
      <Sidebar
        activePage={activePage}
        onPageSelect={onPageSelect}
        storageWarningCount={maxUsagePct >= 70 ? 1 : 0}
      />

      {/* Main Workspace */}
      <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
        {/* Top Header */}
        <TopHeader
          pageTitle={pageTitle}
          isMockMode={isMockMode}
          isApiConnected={isApiConnected}
          isSysusrAuthenticated={isSysusrAuthenticated}
          lastUpdated={lastUpdated}
        />

        {/* Global Warning Banner */}
        <AlertBanner
          maxUsagePct={maxUsagePct}
          onPurgeActionClick={() => onPageSelect('purge')}
        />

        {/* Content Body */}
        <main className="flex-1 overflow-y-auto p-6 space-y-6">
          {children}
        </main>
      </div>
    </div>
  );
};
