import React, { useState } from 'react';
import { PageId } from '../components/navigation/Sidebar';
import { DashboardLayout } from '../layouts/DashboardLayout';
import { OverviewPage } from '../pages/OverviewPage';
import { StorageDetailsPage } from '../pages/StorageDetailsPage';
import { NodeHealthPage } from '../pages/NodeHealthPage';
import { SystemTopologyPage } from '../pages/SystemTopologyPage';
import { SysusrPurgePage } from '../pages/SysusrPurgePage';
import { useTelemetry } from '../hooks/useTelemetry';

export const App: React.FC = () => {
  const [activePage, setActivePage] = useState<PageId>('overview');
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
      case 'purge':
        return 'Sysusr Force-Delete Console';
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

      {activePage === 'purge' && (
        <SysusrPurgePage onPurgeExecuted={(tier) => purgeMockStorage(tier)} />
      )}
    </DashboardLayout>
  );
};

export default App;
