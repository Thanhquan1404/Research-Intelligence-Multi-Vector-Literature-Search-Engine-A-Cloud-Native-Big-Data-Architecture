import React from 'react';
import {
  LayoutDashboard,
  HardDrive,
  Server,
  Trash2,
  Cpu,
  Network,
  Search,
  Settings,
  DatabaseZap,
} from 'lucide-react';
import { useNodeHealthContext } from '../../contexts/NodeHealthContext';
// [ARCHIVED: Apache Airflow Deactivated]
// import { AirflowPinwheelLogo } from '../../features/airflow/AirflowPinwheelLogo';

export type PageId =
  | 'overview'
  | 'storage'
  | 'nodes'
  | 'topology'
  | 'search'
  // | 'airflow'
  | 'ingestion'
  | 'purge'
  | 'settings';

export interface SidebarProps {
  activePage: PageId;
  onPageSelect: (page: PageId) => void;
  storageWarningCount?: number;
}

export const Sidebar: React.FC<SidebarProps> = ({
  activePage,
  onPageSelect,
  storageWarningCount = 1,
}) => {
  const { nodes, isInitialLoading, isApiConnected, errorMessage } = useNodeHealthContext();

  const CANONICAL_NODE_NAMES: Record<string, string> = {
    'node-a': 'Node A (macOS M3)',
    'node-b': 'Node B (Ubuntu VM)',
    'node-c': 'Node C (Windows GPU)',
  };

  const renderNodeStatusStyle = (status: string) => {
    const normalized = status.toUpperCase();
    if (normalized === 'HEALTHY') {
      return { dot: 'bg-accent-green', text: 'text-accent-green', label: 'Healthy' };
    }
    if (normalized === 'DEGRADED') {
      return { dot: 'bg-accent-amber', text: 'text-accent-amber', label: 'Degraded' };
    }
    if (normalized === 'OFFLINE') {
      return { dot: 'bg-accent-red', text: 'text-accent-red', label: 'Offline' };
    }
    return { dot: 'bg-text-muted', text: 'text-text-muted', label: status };
  };
  const navItems = [
    {
      id: 'overview' as PageId,
      label: 'Overview',
      description: 'System health & gauges',
      icon: <LayoutDashboard className="w-4 h-4" />,
    },
    {
      id: 'storage' as PageId,
      label: 'Storage Details',
      description: 'MinIO & pgvector analytics',
      icon: <HardDrive className="w-4 h-4" />,
    },
    {
      id: 'nodes' as PageId,
      label: 'Node Health',
      description: 'Distributed mesh topology',
      icon: <Server className="w-4 h-4" />,
    },
    {
      id: 'topology' as PageId,
      label: 'System Topology',
      description: 'Live connection matrix',
      icon: <Network className="w-4 h-4" />,
    },
    {
      id: 'search' as PageId,
      label: 'Search',
      description: 'Multi-vector AI engine',
      icon: <Search className="w-4 h-4" />,
    },
    // [ARCHIVED: Airflow Management renamed to Data Ingestion Management]
    // {
    //   id: 'airflow' as PageId,
    //   label: 'Airflow Management',
    //   description: 'Workflows & DAG schedule',
    //   icon: <AirflowPinwheelLogo className="w-4 h-4" />,
    // },
    {
      id: 'ingestion' as PageId,
      label: 'Worker Management',
      description: 'Worker & pipeline schedule',
      icon: <DatabaseZap className="w-4 h-4" />,
    },
    {
      id: 'purge' as PageId,
      label: 'Sysusr Purge',
      description: 'Privileged data cleanup',
      icon: <Trash2 className="w-4 h-4" />,
      badge: storageWarningCount > 0 ? 'ACTION' : undefined,
    },
    {
      id: 'settings' as PageId,
      label: 'Settings',
      description: 'Engine configurations',
      icon: <Settings className="w-4 h-4" />,
    },
  ];

  return (
    <aside className="w-60 bg-sidebar border-r border-border-subtle flex flex-col shrink-0 select-none min-h-screen">
      {/* Brand Header */}
      <div className="h-16 px-5 border-b border-border-subtle/80 flex items-center gap-3">
        <div className="w-8 h-8 rounded-lg bg-accent-blue/15 border border-accent-blue/40 flex items-center justify-center text-accent-blue font-bold">
          <Cpu className="w-4 h-4" />
        </div>
        <div>
          <h1 className="text-sm font-bold text-text-primary tracking-tight">
            arXiv Lakehouse
          </h1>
          <p className="text-[10px] text-text-muted uppercase font-mono tracking-wider">
            Enterprise Monitor
          </p>
        </div>
      </div>

      {/* Navigation Section */}
      <div className="p-3 space-y-1">
        <div className="px-3 py-1.5 text-[10px] font-semibold text-text-muted uppercase tracking-wider">
          Primary Navigation
        </div>
        {navItems.map((item) => {
          const isActive = activePage === item.id;
          return (
            <button
              key={item.id}
              onClick={() => onPageSelect(item.id)}
              className={`w-full flex items-center justify-between px-3 py-2.5 rounded-lg text-sm transition-all duration-150 ${
                isActive
                  ? 'bg-accent-blue text-white font-semibold shadow-sm shadow-blue-500/20'
                  : 'text-text-secondary hover:text-text-primary hover:bg-surface'
              }`}
            >
              <div className="flex items-center gap-3">
                <span className={isActive ? 'text-white' : 'text-text-muted'}>
                  {item.icon}
                </span>
                <span className="truncate">{item.label}</span>
              </div>
              {item.badge && (
                <span
                  className={`text-[10px] px-1.5 py-0.5 rounded-md font-bold uppercase tracking-wider ${
                    isActive
                      ? 'bg-white text-accent-blue'
                      : 'bg-accent-red/20 text-accent-red border border-accent-red/30'
                  }`}
                >
                  {item.badge}
                </span>
              )}
            </button>
          );
        })}
      </div>

      {/* Cluster Node Summary Footer (Aligned Live with Node Health) */}
      <div className="mt-auto p-4 border-t border-border-subtle/80 bg-black/10">
        <div className="text-[10px] font-semibold text-text-muted uppercase tracking-wider mb-2">
          CLUSTER STATUS
        </div>
        {isInitialLoading ? (
          <div className="text-[11px] font-mono text-text-muted">Connecting...</div>
        ) : errorMessage || !isApiConnected ? (
          <div className="flex items-center justify-between text-xs font-mono">
            <span className="flex items-center gap-1.5 text-text-secondary">
              <span className="w-1.5 h-1.5 rounded-full bg-accent-red" />
              Cluster Telemetry
            </span>
            <span className="text-[11px] text-accent-red font-semibold">API Not Connected</span>
          </div>
        ) : (
          <div className="space-y-1.5 text-xs font-mono">
            {nodes.map((node) => {
              const st = renderNodeStatusStyle(node.status);
              const label = CANONICAL_NODE_NAMES[node.id] || node.name;
              return (
                <div key={node.id} className="flex items-center justify-between gap-2">
                  <span className="flex items-center gap-1.5 text-text-secondary truncate">
                    <span className={`w-1.5 h-1.5 rounded-full shrink-0 ${st.dot}`} />
                    <span className="truncate">{label}</span>
                  </span>
                  <span className={`text-[11px] font-semibold shrink-0 ${st.text}`}>
                    {st.label}
                  </span>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </aside>
  );
};
