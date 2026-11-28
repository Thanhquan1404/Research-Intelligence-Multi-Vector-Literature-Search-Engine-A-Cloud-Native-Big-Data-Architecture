import React, { useState } from 'react';
import { PageId } from '../components/navigation/Sidebar';
import { DashboardLayout } from '../layouts/DashboardLayout';
import { OverviewPage } from '../pages/OverviewPage';
import { StorageDetailsPage } from '../pages/StorageDetailsPage';
import { NodeHealthPage } from '../pages/NodeHealthPage';
import { SystemTopologyPage } from '../pages/SystemTopologyPage';
import { SysusrPurgePage } from '../pages/SysusrPurgePage';
import { SearchEnginePage } from '../pages/SearchEnginePage';
// [ARCHIVED: Apache Airflow Deactivated — Replaced by DataIngestionManagementPage]
// import { AirflowManagementPage } from '../pages/AirflowManagementPage';
import { DataIngestionManagementPage } from '../pages/DataIngestionManagementPage';
import { useOverviewData } from '../hooks/useOverviewData';
import { NodeHealthProvider } from '../contexts/NodeHealthContext';

export const App: React.FC = () => {
  const [activePage, setActivePage] = useState<PageId>('search');
  const { domainData, errorMessage: overviewError, lastSyncedAt } = useOverviewData();

  const getPageTitle = (page: PageId): string => {
    switch (page) {
      case 'overview':
        return 'System Overview & Capacity';
      case 'storage':
        return 'Storage Analytics & Resource Allocation';
      case 'nodes':
        return 'Distributed Node Health & Mesh Connectivity';
      case 'topology':
        return 'System Topology & Service Connectivity';
      case 'search':
        return 'Multi-Vector Search Engine';
      // case 'airflow':
      //   return 'Airflow Workflow Orchestration & DAG Scheduling';
      case 'ingestion':
        return 'Data Ingestion Management';
      case 'purge':
        return 'Sysusr Force-Delete Console';
      case 'settings':
        return 'Cluster & Engine Settings';
      default:
        return 'arXiv Lakehouse Dashboard';
    }
  };

  const maxUsagePct = domainData?.vm_host_disk?.used_pct ?? 0;
  const isExemptMockPage = activePage === 'purge';
  const isApiConnected = !overviewError && domainData !== null;

  return (
    <NodeHealthProvider>
      <DashboardLayout
        activePage={activePage}
        onPageSelect={setActivePage}
        pageTitle={getPageTitle(activePage)}
        maxUsagePct={maxUsagePct}
        isMockMode={isExemptMockPage}
        isApiConnected={isApiConnected}
        lastUpdated={lastSyncedAt}
      >
      {activePage === 'overview' && (
        <OverviewPage
          onNavigateToPurge={() => setActivePage('purge')}
        />
      )}

      {activePage === 'storage' && (
        <StorageDetailsPage />
      )}

      {activePage === 'nodes' && (
        <NodeHealthPage />
      )}

      {activePage === 'topology' && (
        <SystemTopologyPage
          onNavigateToStorage={() => setActivePage('storage')}
          lastUpdated={lastSyncedAt ?? undefined}
        />
      )}

      {activePage === 'search' && <SearchEnginePage />}

      {/* [ARCHIVED: AirflowManagementPage replaced by DataIngestionManagementPage] */}
      {/* {activePage === 'airflow' && <AirflowManagementPage />} */}
      {activePage === 'ingestion' && <DataIngestionManagementPage />}

      {activePage === 'purge' && <SysusrPurgePage onPurgeExecuted={() => {}} />}

      {activePage === 'settings' && (
        <div className="p-8 max-w-2xl mx-auto text-center space-y-3">
          <div className="text-lg font-bold text-text-primary">Cluster & Engine Configuration</div>
          <div className="text-xs text-text-muted font-mono">
            SPECTER2 Daemon: 100.110.42.27:9555 • PgBouncer Pool: 100.124.35.38:6432 • MinIO S3: 100.124.35.38:9000
          </div>
        </div>
      )}
      </DashboardLayout>
    </NodeHealthProvider>
  );
};

export default App;
