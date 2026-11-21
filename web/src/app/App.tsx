import React, { useState } from 'react';
import { PageId } from '../components/navigation/Sidebar';
import { DashboardLayout } from '../layouts/DashboardLayout';
import { OverviewPage } from '../pages/OverviewPage';
import { StorageDetailsPage } from '../pages/StorageDetailsPage';
import { NodeHealthPage } from '../pages/NodeHealthPage';
import { SystemTopologyPage } from '../pages/SystemTopologyPage';
import { SysusrPurgePage } from '../pages/SysusrPurgePage';
import { SearchEnginePage } from '../pages/SearchEnginePage';
import { useTelemetry } from '../hooks/useTelemetry';

export const App: React.FC = () => {
  const [activePage, setActivePage] = useState<PageId>('search');
  const { snapshot, purgeMockStorage } = useTelemetry(2500);

  const getPageTitle = (page: PageId): string => {
    switch (page) {
      case 'overview':
        return 'System Overview & Capacity';
      case 'storage':
        return 'Storage Analytics & Buckets';
      case 'nodes':
        return 'Distributed Node Health';
      case 'topology':
        return 'System Topology & Service Connectivity';
      case 'search':
        return 'Multi-Vector Search Engine';
      case 'purge':
        return 'Sysusr Force-Delete Console';
      case 'settings':
        return 'Cluster & Engine Settings';
      default:
        return 'arXiv Lakehouse Dashboard';
    }
  };

  const maxUsagePct = Math.max(
    snapshot.storage.rawPdfBucket.usagePct,
    snapshot.storage.vmHeadroom.usedPct
  );

  return (
    <DashboardLayout
      activePage={activePage}
      onPageSelect={setActivePage}
      pageTitle={getPageTitle(activePage)}
      maxUsagePct={maxUsagePct}
      lastUpdated={snapshot.timestamp}
    >
      {activePage === 'overview' && (
        <OverviewPage
          snapshot={snapshot}
          onNavigateToPurge={() => setActivePage('purge')}
        />
      )}

      {activePage === 'storage' && (
        <StorageDetailsPage storage={snapshot.storage} />
      )}

      {activePage === 'nodes' && (
        <NodeHealthPage nodes={snapshot.nodes} />
      )}

      {activePage === 'topology' && (
        <SystemTopologyPage
          onNavigateToStorage={() => setActivePage('storage')}
          lastUpdated={snapshot.timestamp}
        />
      )}

      {activePage === 'search' && <SearchEnginePage />}

      {activePage === 'purge' && (
        <SysusrPurgePage onPurgeExecuted={(tier) => purgeMockStorage(tier)} />
      )}

      {activePage === 'settings' && (
        <div className="p-8 max-w-2xl mx-auto text-center space-y-3">
          <div className="text-lg font-bold text-text-primary">Cluster & Engine Configuration</div>
          <div className="text-xs text-text-muted font-mono">
            SPECTER2 Daemon: 100.110.42.27:9555 • PgBouncer Pool: 100.124.35.38:6432 • MinIO S3: 100.124.35.38:9000
          </div>
        </div>
      )}
    </DashboardLayout>
  );
};

export default App;
