import React from 'react';
import { PurgeTier, PurgeTierInfo } from '../../types/purge.types';
import { formatBytes } from '../../utils/formatBytes';
import { Badge } from '../../components/ui/Badge';
import { CheckCircle2 } from 'lucide-react';

export interface PurgeTierSelectorProps {
  tiers: PurgeTierInfo[];
  selectedTier: PurgeTier;
  onSelectTier: (tier: PurgeTier) => void;
  disabled?: boolean;
}

export const PurgeTierSelector: React.FC<PurgeTierSelectorProps> = ({
  tiers,
  selectedTier,
  onSelectTier,
  disabled = false,
}) => {
  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-semibold text-text-primary">
          Select Data Purge Tier
        </h3>
        <span className="text-xs text-text-muted">
          Choose target storage domain to prune
        </span>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-3.5">
        {tiers.map((t) => {
          const isSelected = selectedTier === t.tier;
          const isNuclear = t.tier === 'all';

          return (
            <div
              key={t.tier}
              onClick={() => !disabled && onSelectTier(t.tier)}
              className={`p-4 rounded-xl border text-left transition-all duration-150 cursor-pointer flex flex-col justify-between ${
                disabled
                  ? 'opacity-50 cursor-not-allowed bg-surface/50 border-border-subtle/50'
                  : isSelected
                  ? isNuclear
                    ? 'bg-accent-red/10 border-accent-red shadow-sm'
                    : 'bg-accent-blue/10 border-accent-blue shadow-sm'
                  : 'bg-surface border-border-subtle hover:border-slate-500 hover:bg-surface-elevated/40'
              }`}
            >
              <div className="space-y-2">
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <div
                      className={`w-4 h-4 rounded-full border flex items-center justify-center shrink-0 ${
                        isSelected
                          ? isNuclear
                            ? 'border-accent-red bg-accent-red text-white'
                            : 'border-accent-blue bg-accent-blue text-white'
                          : 'border-border-subtle'
                      }`}
                    >
                      {isSelected && <CheckCircle2 className="w-3.5 h-3.5" />}
                    </div>
                    <span className="text-xs font-bold text-text-primary">
                      {t.title}
                    </span>
                  </div>

                  <Badge
                    variant={
                      t.safetyLevel === 'SAFE'
                        ? 'normal'
                        : t.safetyLevel === 'WARNING'
                        ? 'warning'
                        : 'critical'
                    }
                    size="sm"
                  >
                    {t.safetyLevel}
                  </Badge>
                </div>

                <p className="text-xs text-text-secondary leading-relaxed pl-6">
                  {t.scopeDescription}
                </p>
              </div>

              <div className="mt-4 pt-3 border-t border-border-subtle/60 flex items-center justify-between text-xs font-mono pl-6">
                <span className="text-text-muted">
                  Reclaimable: <strong className="text-accent-teal tabular-nums">{formatBytes(t.estimatedReclaimBytes)}</strong>
                </span>
                <span className="text-text-muted">
                  {t.itemCount.toLocaleString()} items
                </span>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};
