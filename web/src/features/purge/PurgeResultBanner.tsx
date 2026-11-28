import React from 'react';
import { PurgeExecutionResult } from '../../types/purge.types';
import { CheckCircle2, RotateCcw } from 'lucide-react';
import { formatBytes } from '../../utils/formatBytes';
import { Button } from '../../components/ui/Button';

export interface PurgeResultBannerProps {
  result: PurgeExecutionResult;
  onDismiss: () => void;
}

export const PurgeResultBanner: React.FC<PurgeResultBannerProps> = ({
  result,
  onDismiss,
}) => {
  return (
    <div className="p-4 rounded-xl bg-accent-green/15 border border-accent-green/30 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
      <div className="flex items-center gap-3">
        <CheckCircle2 className="w-6 h-6 text-accent-green shrink-0" />
        <div>
          <h4 className="text-sm font-bold text-text-primary">
            Purge Successfully Executed ({result.tier})
          </h4>
          <p className="text-xs text-text-secondary font-mono mt-0.5">
            Reclaimed <strong className="text-accent-teal tabular-nums">{formatBytes(result.bytesReclaimed)}</strong> across{' '}
            <strong className="text-white tabular-nums">{result.itemsDeleted.toLocaleString()}</strong> items in{' '}
            <span className="text-accent-blue tabular-nums">{result.durationMs} ms</span>.
          </p>
        </div>
      </div>

      <Button
        size="sm"
        variant="secondary"
        onClick={onDismiss}
        icon={<RotateCcw className="w-3.5 h-3.5" />}
      >
        Dismiss Summary
      </Button>
    </div>
  );
};
