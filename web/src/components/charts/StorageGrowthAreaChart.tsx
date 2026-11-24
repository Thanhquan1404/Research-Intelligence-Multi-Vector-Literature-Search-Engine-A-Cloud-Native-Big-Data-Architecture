import React from 'react';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
} from 'recharts';
import { StorageGrowthUnit } from '../../types/storage.types';

export interface StorageGrowthChartPoint {
  time: string;
  rawPdfGb: number;
  totalGb: number;
  timestamp?: string;
}

export interface StorageGrowthAreaChartProps {
  data: StorageGrowthChartPoint[];
  unit?: StorageGrowthUnit;
  height?: number;
}

export const StorageGrowthAreaChart: React.FC<StorageGrowthAreaChartProps> = ({
  data,
  unit = 'hours',
  height = 240,
}) => {
  const formatOxTick = (val: string) => {
    if (!val) return '';
    const d = new Date(val);
    if (isNaN(d.getTime())) return val;

    if (unit === '6h') {
      return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', hour12: false });
    } else if (unit === 'hours') {
      return `${d.toLocaleDateString([], { weekday: 'short' })} ${d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', hour12: false })}`;
    } else if (unit === 'weeks') {
      return d.toLocaleDateString([], { month: 'short', day: 'numeric' });
    } else if (unit === 'months') {
      return d.toLocaleDateString([], { month: 'short', year: '2-digit' });
    } else if (unit === 'years') {
      return d.getFullYear().toString();
    }
    return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  };

  const formatTooltipLabel = (label: string) => {
    const d = new Date(label);
    if (isNaN(d.getTime())) return label;
    return d.toLocaleString([], {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  };

  if (!data || data.length === 0) {
    return (
      <div
        className="w-full flex items-center justify-center text-xs text-text-muted font-mono border border-dashed border-border-subtle/60 rounded-lg"
        style={{ height }}
      >
        <span>Accumulating temporal data. No snapshots recorded for this timeframe yet.</span>
      </div>
    );
  }

  return (
    <div className="w-full" style={{ height }}>
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={data} margin={{ top: 10, right: 10, left: -15, bottom: 0 }}>
          <defs>
            {/* Teal gradient for Raw PDFs */}
            <linearGradient id="colorRawPdf" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#14B8A6" stopOpacity={0.4} />
              <stop offset="95%" stopColor="#14B8A6" stopOpacity={0.0} />
            </linearGradient>
            {/* Blue gradient for Total Storage */}
            <linearGradient id="colorTotal" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#3B82F6" stopOpacity={0.5} />
              <stop offset="95%" stopColor="#3B82F6" stopOpacity={0.0} />
            </linearGradient>
          </defs>

          <XAxis
            dataKey="time"
            stroke="#64748B"
            fontSize={11}
            tickLine={false}
            axisLine={{ stroke: '#2A3B53' }}
            tickFormatter={formatOxTick}
          />
          <YAxis
            stroke="#64748B"
            fontSize={11}
            tickLine={false}
            axisLine={{ stroke: '#2A3B53' }}
            tickFormatter={(val) => `${val}G`}
          />

          <Tooltip
            contentStyle={{
              backgroundColor: '#1D2D45',
              borderColor: '#2A3B53',
              borderRadius: '8px',
              color: '#F1F5F9',
              fontSize: '12px',
              boxShadow: '0 10px 15px -3px rgba(0, 0, 0, 0.5)',
            }}
            labelStyle={{ color: '#94A3B8', fontWeight: 600, marginBottom: '4px' }}
            labelFormatter={formatTooltipLabel}
            formatter={(value: any, name: any) => {
              if (name === 'totalGb') return [`${value} GB`, 'Total Lake Storage'];
              if (name === 'rawPdfGb') return [`${value} GB`, 'Raw PDFs Bucket'];
              return [value, name];
            }}
          />

          <Area
            type="monotone"
            dataKey="totalGb"
            stroke="#3B82F6"
            strokeWidth={2}
            fillOpacity={1}
            fill="url(#colorTotal)"
            name="totalGb"
          />
          <Area
            type="monotone"
            dataKey="rawPdfGb"
            stroke="#14B8A6"
            strokeWidth={1.5}
            fillOpacity={1}
            fill="url(#colorRawPdf)"
            name="rawPdfGb"
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
};
