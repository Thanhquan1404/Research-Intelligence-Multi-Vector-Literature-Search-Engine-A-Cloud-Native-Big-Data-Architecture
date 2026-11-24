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
import { AirflowTrendPoint } from '../../types/airflow.types';

interface AirflowExecutionTrendChartProps {
  data: AirflowTrendPoint[];
}

interface CustomTooltipProps {
  active?: boolean;
  payload?: Array<{
    name: string;
    value: number;
    color: string;
  }>;
  label?: string;
}

const CustomTooltip: React.FC<CustomTooltipProps> = ({ active, payload, label }) => {
  if (active && payload && payload.length) {
    return (
      <div className="bg-surface-elevated/95 border border-border-subtle p-3 rounded-lg shadow-xl backdrop-blur-md text-xs font-mono">
        <div className="text-text-primary font-semibold mb-2">{label}</div>
        <div className="space-y-1">
          {payload.map((entry, index) => (
            <div key={`item-${index}`} className="flex items-center justify-between gap-4">
              <span className="flex items-center gap-1.5" style={{ color: entry.color }}>
                <span
                  className="w-2 h-2 rounded-full inline-block"
                  style={{ backgroundColor: entry.color }}
                />
                <span className="capitalize">{entry.name}:</span>
              </span>
              <span className="font-bold text-text-primary">{entry.value}</span>
            </div>
          ))}
        </div>
      </div>
    );
  }
  return null;
};

export const AirflowExecutionTrendChart: React.FC<AirflowExecutionTrendChartProps> = ({ data }) => {
  return (
    <Card className="h-full flex flex-col justify-between">
      <CardHeader className="flex flex-row items-center justify-between pb-2">
        <CardTitle className="flex items-center gap-2">
          <TrendingUp className="w-4 h-4 text-accent-blue" />
          <span>Execution Trend</span>
        </CardTitle>
        <div className="flex items-center gap-4 text-xs font-medium">
          <span className="flex items-center gap-1.5 text-text-muted">
            <span className="w-2 h-2 rounded-full bg-accent-green inline-block" />
            <span className="text-text-secondary">Success</span>
          </span>
          <span className="flex items-center gap-1.5 text-text-muted">
            <span className="w-2 h-2 rounded-full bg-accent-red inline-block" />
            <span className="text-text-secondary">Failed</span>
          </span>
          <span className="flex items-center gap-1.5 text-text-muted">
            <span className="w-2 h-2 rounded-full bg-accent-blue inline-block" />
            <span className="text-text-secondary">Running</span>
          </span>
        </div>
      </CardHeader>
      <CardContent className="pt-2 flex-1 min-h-[220px]">
        <ResponsiveContainer width="100%" height={220}>
          <AreaChart data={data} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
            <defs>
              <linearGradient id="successGradient" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#10B981" stopOpacity={0.3} />
                <stop offset="95%" stopColor="#10B981" stopOpacity={0} />
              </linearGradient>
              <linearGradient id="runningGradient" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#3B82F6" stopOpacity={0.3} />
                <stop offset="95%" stopColor="#3B82F6" stopOpacity={0} />
              </linearGradient>
              <linearGradient id="failedGradient" x1="0" y1="0" x2="0" y2="1">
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
              stroke="#64748B"
              fontSize={11}
              tickLine={false}
              axisLine={false}
              domain={[0, 100]}
              ticks={[0, 25, 50, 75, 100]}
            />
            <Tooltip content={<CustomTooltip />} />

            <Area
              type="monotone"
              dataKey="success"
              name="success"
              stroke="#10B981"
              strokeWidth={2}
              fillOpacity={1}
              fill="url(#successGradient)"
              dot={{ r: 3, fill: '#10B981', stroke: '#0F172A', strokeWidth: 1.5 }}
              activeDot={{ r: 5 }}
            />
            <Area
              type="monotone"
              dataKey="running"
              name="running"
              stroke="#3B82F6"
              strokeWidth={2}
              fillOpacity={1}
              fill="url(#runningGradient)"
              dot={{ r: 3, fill: '#3B82F6', stroke: '#0F172A', strokeWidth: 1.5 }}
              activeDot={{ r: 5 }}
            />
            <Area
              type="monotone"
              dataKey="failed"
              name="failed"
              stroke="#EF4444"
              strokeWidth={2}
              fillOpacity={1}
              fill="url(#failedGradient)"
              dot={{ r: 3, fill: '#EF4444', stroke: '#0F172A', strokeWidth: 1.5 }}
              activeDot={{ r: 5 }}
            />
          </AreaChart>
        </ResponsiveContainer>
      </CardContent>
    </Card>
  );
};