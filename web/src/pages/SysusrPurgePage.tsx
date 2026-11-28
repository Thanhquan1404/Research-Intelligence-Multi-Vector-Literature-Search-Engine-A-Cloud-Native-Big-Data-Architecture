import React from 'react';
import { usePurgeOperation } from '../hooks/usePurgeOperation';
import { mockPurgeTiers } from '../mock/mockPurgeData';
import { AdminAuthGate } from '../features/purge/AdminAuthGate';
import { PurgeTierSelector } from '../features/purge/PurgeTierSelector';
import { DryRunSummaryPanel } from '../features/purge/DryRunSummaryPanel';
import { PurgeConfirmModal } from '../features/purge/PurgeConfirmModal';
import { PurgeResultBanner } from '../features/purge/PurgeResultBanner';
import { Button } from '../components/ui/Button';
import { Calculator } from 'lucide-react';
import { formatBytes } from '../utils/formatBytes';

export interface SysusrPurgePageProps {
  onPurgeExecuted: (tier: string) => void;
}

export const SysusrPurgePage: React.FC<SysusrPurgePageProps> = ({ onPurgeExecuted }) => {
  const {
    isAuthenticated,
    authenticate,
    lockSession,
    selectedTier,
    setSelectedTier,
    isCalculating,
    dryRunEstimate,
    calculateDryRun,
    isConfirmModalOpen,
    setIsConfirmModalOpen,
    isExecuting,
    executePurge,
    executionResult,
    setExecutionResult,
  } = usePurgeOperation((tier) => onPurgeExecuted(tier));

  return (
    <div className="space-y-6 max-w-5xl mx-auto">
      {/* Page Title */}
      <div>
        <h2 className="text-xl font-bold text-text-primary tracking-tight">
          System User (sysusr) Force-Delete Console
        </h2>
        <p className="text-xs text-text-secondary mt-0.5">
          Privileged data pruning and emergency capacity recovery. Clean up raw PDFs, parquet tables, or vector databases.
        </p>
      </div>

      {/* Execution Result Banner */}
      {executionResult && (
        <PurgeResultBanner
          result={executionResult}
          onDismiss={() => setExecutionResult(null)}
        />
      )}

      {/* 1. Admin Authentication Gate */}
      <AdminAuthGate
        isAuthenticated={isAuthenticated}
        onAuthenticate={authenticate}
        onLock={lockSession}
      />

      {/* 2. Purge Tier Selector */}
      <div className={!isAuthenticated ? 'opacity-60 pointer-events-none' : ''}>
        <PurgeTierSelector
          tiers={mockPurgeTiers}
          selectedTier={selectedTier}
          onSelectTier={(tier) => {
            setSelectedTier(tier);
          }}
          disabled={!isAuthenticated}
        />
      </div>

      {/* 3. Dry-Run Trigger Button */}
      {isAuthenticated && (
        <div className="flex items-center justify-between p-4 rounded-xl bg-surface border border-border-subtle">
          <div>
            <h4 className="text-sm font-semibold text-text-primary">
              Calculate Reclaimable Space (Dry-Run)
            </h4>
            <p className="text-xs text-text-secondary">
              Simulate object counts and storage headroom gain for tier <strong className="text-accent-teal">{selectedTier}</strong> without modifying data.
            </p>
          </div>

          <Button
            variant="primary"
            onClick={() => calculateDryRun(selectedTier)}
            isLoading={isCalculating}
            icon={<Calculator className="w-4 h-4" />}
          >
            Run Dry-Run Calculation
          </Button>
        </div>
      )}

      {/* 4. Dry-Run Space Estimation Panel */}
      {dryRunEstimate && (
        <DryRunSummaryPanel
          estimate={dryRunEstimate}
          onInitiatePurge={() => setIsConfirmModalOpen(true)}
          isLoading={isExecuting}
        />
      )}

      {/* 5. Safety Confirmation Modal */}
      {dryRunEstimate && (
        <PurgeConfirmModal
          isOpen={isConfirmModalOpen}
          tier={selectedTier}
          reclaimBytesText={formatBytes(dryRunEstimate.reclaimableBytes)}
          onClose={() => setIsConfirmModalOpen(false)}
          onConfirm={executePurge}
          isExecuting={isExecuting}
        />
      )}
    </div>
  );
};
