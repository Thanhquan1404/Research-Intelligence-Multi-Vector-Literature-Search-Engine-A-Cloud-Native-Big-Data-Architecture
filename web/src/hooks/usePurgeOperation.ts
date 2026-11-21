import { useState } from 'react';
import { PurgeTier, DryRunEstimate, PurgeExecutionResult } from '../types/purge.types';
import { mockDryRunEstimates } from '../mock/mockPurgeData';

export function usePurgeOperation(onSuccessPurge: (tier: PurgeTier) => void) {
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [selectedTier, setSelectedTier] = useState<PurgeTier>('raw_pdfs');
  const [isCalculating, setIsCalculating] = useState(false);
  const [dryRunEstimate, setDryRunEstimate] = useState<DryRunEstimate | null>(null);
  const [isConfirmModalOpen, setIsConfirmModalOpen] = useState(false);
  const [isExecuting, setIsExecuting] = useState(false);
  const [executionResult, setExecutionResult] = useState<PurgeExecutionResult | null>(null);

  const authenticate = (secret: string): boolean => {
    // Accepts standard mock admin secret or any test secret
    if (secret === 'sysusr_admin_secret_key_2026' || secret === 'admin') {
      setIsAuthenticated(true);
      return true;
    }
    return false;
  };

  const lockSession = () => {
    setIsAuthenticated(false);
    setDryRunEstimate(null);
    setExecutionResult(null);
  };

  const calculateDryRun = (tier: PurgeTier) => {
    setIsCalculating(true);
    setExecutionResult(null);
    setTimeout(() => {
      const estimate = mockDryRunEstimates[tier] || mockDryRunEstimates['raw_pdfs'];
      setDryRunEstimate(estimate);
      setIsCalculating(false);
    }, 400);
  };

  const executePurge = () => {
    setIsExecuting(true);
    setTimeout(() => {
      const estimate = dryRunEstimate || mockDryRunEstimates[selectedTier];
      const result: PurgeExecutionResult = {
        status: 'SUCCESS',
        tier: selectedTier,
        bytesReclaimed: estimate.reclaimableBytes,
        itemsDeleted: estimate.objectCount,
        durationMs: estimate.estimatedDurationMs,
        timestamp: new Date().toLocaleTimeString(),
      };
      setExecutionResult(result);
      setIsExecuting(false);
      setIsConfirmModalOpen(false);
      setDryRunEstimate(null);
      onSuccessPurge(selectedTier);
    }, 1200);
  };

  return {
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
  };
}
