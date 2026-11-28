import React from 'react';
import { Card, CardHeader, CardTitle, CardContent } from '../../components/ui/Card';
import { RadialCapacityGauge } from '../../components/charts/RadialCapacityGauge';
import { Badge } from '../../components/ui/Badge';
import { getPercentageStatus } from '../../utils/statusColors';

export interface StorageMetricCardProps {
  title: string;
  icon?: React.ReactNode;
  consumedText: string;
  quotaText?: string;
  percentage?: number;
  itemCountText?: string;
  tagText?: string;
}

export const StorageMetricCard: React.FC<StorageMetricCardProps> = ({
  title,
  icon,
  consumedText,
  quotaText,
  percentage,
  itemCountText,
  tagText,
}) => {
  const hasQuota = percentage !== undefined && percentage !== null;
  const status = hasQuota ? getPercentageStatus(percentage) : 'normal';

  return (
    <Card className="flex flex-col justify-between">
      <CardHeader>
        <CardTitle>
          {icon}
          <span>{title}</span>
        </CardTitle>
        <Badge
          variant={
            !hasQuota
              ? 'info'
              : status === 'critical'
              ? 'critical'
              : status === 'warning'
              ? 'warning'
              : 'normal'
          }
          size="sm"
        >
          {hasQuota ? `${Math.round(percentage)}%` : 'ACTIVE'}
        </Badge>
      </CardHeader>
      <CardContent className="flex items-center justify-between gap-4 pt-2">
        <div className="space-y-2">
          <div>
            <div className="text-2xl font-bold font-mono text-text-primary tracking-tight tabular-nums">
              {consumedText}
            </div>
            {quotaText && (
              <div className="text-xs text-text-muted font-mono">
                Quota: {quotaText}
              </div>
            )}
          </div>
          {itemCountText && (
            <div className="text-xs text-text-secondary flex items-center gap-1.5 font-medium">
              <span className="w-1.5 h-1.5 rounded-full bg-accent-teal"></span>
              {itemCountText}
            </div>
          )}
          {tagText && (
            <div className="text-[11px] text-text-muted">
              {tagText}
            </div>
          )}
        </div>

        {/* Circular Gauge when quota exists */}
        {hasQuota && (
          <RadialCapacityGauge
            percentage={percentage}
            size={84}
            strokeWidth={8}
          />
        )}
      </CardContent>
    </Card>
  );
};
