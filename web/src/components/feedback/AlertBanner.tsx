import React from 'react';
import { AlertTriangle, AlertCircle, ArrowRight } from 'lucide-react';
import { Button } from '../ui/Button';

export interface AlertBannerProps {
  maxUsagePct: number;
  onPurgeActionClick?: () => void;
}

export const AlertBanner: React.FC<AlertBannerProps> = ({
  maxUsagePct,
  onPurgeActionClick,
}) => {
  if (maxUsagePct < 70) return null;

  const isCritical = maxUsagePct >= 85;

  return (
    <div
      className={`w-full px-5 py-3 border-b flex items-center justify-between gap-4 transition-all duration-300 ${
        isCritical
          ? 'bg-accent-red/20 border-accent-red/40 text-red-200'
          : 'bg-accent-amber/15 border-accent-amber/30 text-amber-200'
      }`}
    >
      <div className="flex items-center gap-3 text-sm">
        {isCritical ? (
          <AlertCircle className="w-5 h-5 text-accent-red shrink-0 animate-pulse" />
        ) : (
          <AlertTriangle className="w-5 h-5 text-accent-amber shrink-0" />
        )}
        <div>
          <span className="font-semibold uppercase tracking-wider text-xs mr-2">
            {isCritical ? 'Critical Storage Warning' : 'Storage Headroom Notice'}:
          </span>
          <span className="text-xs md:text-sm">
            {isCritical
              ? `MinIO storage capacity has reached ${maxUsagePct.toFixed(1)}%! Immediate sysusr force-purge recommended to protect Ubuntu VM disk.`
              : `Storage capacity reached ${maxUsagePct.toFixed(1)}%. Consider pruning raw PDFs soon.`}
          </span>
        </div>
      </div>

      {onPurgeActionClick && (
        <Button
          size="sm"
          variant={isCritical ? 'destructive' : 'secondary'}
          onClick={onPurgeActionClick}
          className="shrink-0 text-xs py-1"
          icon={<ArrowRight className="w-3.5 h-3.5" />}
        >
          {isCritical ? 'Purge Raw PDFs Now' : 'Review Storage'}
        </Button>
      )}
    </div>
  );
};
