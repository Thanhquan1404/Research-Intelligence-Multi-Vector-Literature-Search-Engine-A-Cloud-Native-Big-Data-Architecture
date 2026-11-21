import React from 'react';
import { DryRunEstimate } from '../../types/purge.types';
import { Card, CardHeader, CardTitle, CardContent } from '../../components/ui/Card';
import { Calculator, ArrowRight, ShieldAlert } from 'lucide-react';
import { Button } from '../../components/ui/Button';
import { formatBytes } from '../../utils/formatBytes';

export interface DryRunSummaryPanelProps {
  estimate: DryRunEstimate;
  onInitiatePurge: () => void;
  isLoading?: boolean;
}

export const DryRunSummaryPanel: React.FC<DryRunSummaryPanelProps> = ({
  estimate,
  onInitiatePurge,
  isLoading = false,
}) => {
  return (
    <Card className="border-accent-blue/30 bg-surface-elevated">
      <CardHeader>
        <CardTitle>
          <Calculator className="w-4 h-4 text-accent-blue" />
          <span>Dry-Run Space Estimation Breakdown</span>
        </CardTitle>
        <span className="text-xs text-accent-green font-mono font-medium">
          Non-Destructive Simulation Complete
        </span>
      </CardHeader>
      <CardContent className="space-y-5">
        {/* Metric Summary Grid */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div className="p-3.5 rounded-lg bg-black/20 border border-border-subtle/40">
            <span className="text-[11px] text-text-muted uppercase font-mono block">
              Reclaimable Storage
            </span>
            <span className="text-xl font-bold font-mono text-accent-teal tabular-nums">
              {formatBytes(estimate.reclaimableBytes)}
            </span>
          </div>

          <div className="p-3.5 rounded-lg bg-black/20 border border-border-subtle/40">
            <span className="text-[11px] text-text-muted uppercase font-mono block">
              Objects to Delete
            </span>
            <span className="text-xl font-bold font-mono text-text-primary tabular-nums">
              {estimate.objectCount.toLocaleString()} items
            </span>
          </div>

          <div className="p-3.5 rounded-lg bg-black/20 border border-border-subtle/40">
            <span className="text-[11px] text-text-muted uppercase font-mono block">
              VM Headroom Gain
            </span>
            <span className="text-xl font-bold font-mono text-accent-green tabular-nums">
              +{estimate.headroomGainGb.toFixed(2)} GB
            </span>
          </div>
        </div>

        {/* Target Components */}
        <div className="space-y-2">
          <span className="text-xs font-semibold text-text-secondary block">
            Affected Storage Targets:
          </span>
          <ul className="space-y-1.5 text-xs font-mono text-text-secondary pl-2">
            {estimate.affectedComponents.map((c, i) => (
              <li key={i} className="flex items-center gap-2">
                <span className="w-1.5 h-1.5 rounded-full bg-accent-blue"></span>
                <span>{c}</span>
              </li>
            ))}
          </ul>
        </div>

        {/* Action Trigger */}
        <div className="pt-2 flex flex-col sm:flex-row items-center justify-between gap-4 border-t border-border-subtle/60">
          <div className="flex items-center gap-2 text-xs text-text-muted">
            <ShieldAlert className="w-4 h-4 text-accent-amber shrink-0" />
            <span>Execution requires entering the exact safety confirmation phrase.</span>
          </div>

          <Button
            variant="destructive"
            onClick={onInitiatePurge}
            isLoading={isLoading}
            icon={<ArrowRight className="w-4 h-4" />}
          >
            Proceed to Confirmation
          </Button>
        </div>
      </CardContent>
    </Card>
  );
};
