import React from 'react';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
} from 'recharts';
import { TrendingUp } from 'lucide-react';
import { Card, CardHeader, CardTitle, CardContent } from '../../components/ui/Card';
import { EmptyState } from '../../components/ui/EmptyState';
import { WorkerTrendPoint } from '../../types/ingestionWorker.types';

interface IngestionExecutionTrendChartProps {
  data: WorkerTrendPoint[];
  isOffline: boolean;
}

export const IngestionExecutionTrendChart: React.FC<IngestionExecutionTrendChartProps> = ({
  data,
  isOffline,
}) => {
  return (
    <Card className="h-full flex flex-col justify-between">
      <CardHeader className="flex flex-row items-center justify-between pb-2">
        <CardTitle className="flex items-center gap-2">
          <TrendingUp className="w-4 h-4 text-accent-blue" />
          <span>Cycle Execution Trend</span>
        </CardTitle>
        <div className="flex items-center gap-4 text-xs font-medium">
          <span className="flex items-center gap-1.5 text-text-secondary">
            <span className="w-2 h-2 rounded-full bg-accent-green inline-block" />
            Success
          </span>
          <span className="flex items-center gap-1.5 text-text-secondary">
            <span className="w-2 h-2 rounded-full bg-accent-amber inline-block" />
            Blocked
          </span>
          <span className="flex items-center gap-1.5 text-text-secondary">
            <span className="w-2 h-2 rounded-full bg-accent-red inline-block" />
            Failed
          </span>
        </div>
      </CardHeader>
      <CardContent className="pt-2 flex-1 min-h-[220px] flex items-center justify-center">
        {isOffline ? (
          <EmptyState
            title="Telemetry Offline"
            description="Cannot load execution trend while /api/v1/worker/overview is unreachable. Zero mock fallback is active."
          />
        ) : data.length === 0 ? (
          <EmptyState
            title="No Executed Cycles Yet"
            description="Run your first ingestion cycle via scripts/run_worker.py or Trigger Run Now to populate live trend metrics."
          />
        ) : (
          <ResponsiveContainer width="100%" height={220}>
            <AreaChart data={data} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
              <defs>
                <linearGradient id="workerSuccessGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#22C55E" stopOpacity={0.3} />
                  <stop offset="95%" stopColor="#22C55E" stopOpacity={0} />
                </linearGradient>
                <linearGradient id="workerBlockedGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#F59E0B" stopOpacity={0.3} />
                  <stop offset="95%" stopColor="#F59E0B" stopOpacity={0} />
                </linearGradient>
                <linearGradient id="workerFailedGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#EF4444" stopOpacity={0.3} />
                  <stop offset="95%" stopColor="#EF4444" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" vertical={false} />
              <XAxis
                dataKey="displayTime"
                stroke="#64748B"
                fontSize={11}
                tickLine={false}
                axisLine={{ stroke: '#334155' }}
              />
              <YAxis
                allowDecimals={false}
                stroke="#64748B"
                fontSize={11}
                tickLine={false}
                axisLine={false}
              />
              <Tooltip
                contentStyle={{
                  backgroundColor: '#1D2D45',
                  borderColor: '#2A3B53',
                  borderRadius: '8px',
                  fontSize: '12px',
                }}
              />
              <Area
                type="monotone"
                dataKey="success"
                name="Success"
                stroke="#22C55E"
                strokeWidth={2}
                fillOpacity={1}
                fill="url(#workerSuccessGrad)"
              />
              <Area
                type="monotone"
                dataKey="blocked"
                name="Blocked"
                stroke="#F59E0B"
                strokeWidth={2}
                fillOpacity={1}
                fill="url(#workerBlockedGrad)"
              />
              <Area
                type="monotone"
                dataKey="failed"
                name="Failed"
                stroke="#EF4444"
                strokeWidth={2}
                fillOpacity={1}
                fill="url(#workerFailedGrad)"
              />
            </AreaChart>
          </ResponsiveContainer>
        )}
      </CardContent>
    </Card>
  );
};
