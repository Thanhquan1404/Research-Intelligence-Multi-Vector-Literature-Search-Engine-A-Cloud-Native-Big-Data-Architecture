import React, { useState } from 'react';
import {
  Settings,
  Clock,
  Calendar,
  Check,
  Play,
  FileText,
  Minus,
  Plus,
} from 'lucide-react';
import { Card, CardHeader, CardTitle, CardContent } from '../../components/ui/Card';
import { AirflowScheduleInterval } from '../../types/airflow.types';

interface AirflowExecutionSettingsCardProps {
  currentInterval: AirflowScheduleInterval;
  currentBatchSize: number;
  nextRunTime: string;
  onApplySettings: (interval: AirflowScheduleInterval, batchSize: number) => void;
  onTriggerRunNow: () => void;
  isTriggering?: boolean;
}

const INTERVAL_OPTIONS: Array<{ value: AirflowScheduleInterval; label: string }> = [
  { value: '15m', label: '15 minutes' },
  { value: '30m', label: '30 minutes' },
  { value: '1h', label: '1 hour' },
  { value: '2h', label: '2 hours' },
  { value: '6h', label: '6 hours' },
  { value: '12h', label: '12 hours' },
  { value: '24h', label: '24 hours' },
];

export const AirflowExecutionSettingsCard: React.FC<AirflowExecutionSettingsCardProps> = ({
  currentInterval,
  currentBatchSize,
  nextRunTime,
  onApplySettings,
  onTriggerRunNow,
  isTriggering = false,
}) => {
  const [selectedInterval, setSelectedInterval] = useState<AirflowScheduleInterval>(currentInterval);
  const [batchSize, setBatchSize] = useState<number>(currentBatchSize);
  const [isSaved, setIsSaved] = useState<boolean>(false);

  const handleDecreaseBatch = () => {
    setBatchSize((prev) => Math.max(5, prev - 5));
    setIsSaved(false);
  };

  const handleIncreaseBatch = () => {
    setBatchSize((prev) => Math.min(100, prev + 5));
    setIsSaved(false);
  };

  const handleApply = () => {
    onApplySettings(selectedInterval, batchSize);
    setIsSaved(true);
    setTimeout(() => setIsSaved(false), 2500);
  };

  return (
    <Card className="h-full flex flex-col justify-between">
      <div>
        <CardHeader className="pb-3">
          <CardTitle className="flex items-center gap-2">
            <Settings className="w-4 h-4 text-accent-blue" />
            <span>Execution Settings</span>
          </CardTitle>
          <div className="text-xs text-text-muted">
            Configure Airflow DAG scheduling & ingestion limits
          </div>
        </CardHeader>

        <CardContent className="space-y-4 pt-1">
          {/* Setting 1: Default Schedule Interval */}
          <div className="flex items-center justify-between gap-3 p-2.5 rounded-lg bg-surface-elevated/40 border border-border-subtle/60">
            <div className="flex items-center gap-2.5">
              <Clock className="w-4 h-4 text-text-muted flex-shrink-0" />
              <div>
                <div className="text-xs font-semibold text-text-primary">Default Schedule Interval</div>
                <div className="text-[10px] text-text-muted">Loop trigger frequency</div>
              </div>
            </div>
            <select
              value={selectedInterval}
              onChange={(e) => {
                setSelectedInterval(e.target.value as AirflowScheduleInterval);
                setIsSaved(false);
              }}
              className="bg-surface-elevated border border-border-subtle text-text-primary text-xs font-medium rounded-md px-3 py-1.5 focus:outline-none focus:border-accent-blue cursor-pointer"
            >
              {INTERVAL_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>

          {/* Setting 2: Papers per Run (Batch Size Stepper) */}
          <div className="flex items-center justify-between gap-3 p-2.5 rounded-lg bg-surface-elevated/40 border border-border-subtle/60">
            <div className="flex items-center gap-2.5">
              <FileText className="w-4 h-4 text-accent-teal flex-shrink-0" />
              <div>
                <div className="text-xs font-semibold text-text-primary">Batch Size (Papers / Run)</div>
                <div className="text-[10px] text-text-muted">Polite download rate limit</div>
              </div>
            </div>
            <div className="flex items-center gap-1.5 bg-surface-elevated border border-border-subtle rounded-md p-0.5">
              <button
                type="button"
                onClick={handleDecreaseBatch}
                disabled={batchSize <= 5}
                className="w-6 h-6 flex items-center justify-center rounded text-text-muted hover:text-text-primary hover:bg-surface disabled:opacity-30 disabled:cursor-not-allowed transition-colors"
                title="Decrease 5 papers"
              >
                <Minus className="w-3 h-3" />
              </button>
              <span className="w-10 text-center font-mono font-bold text-xs text-text-primary">
                {batchSize}
              </span>
              <button
                type="button"
                onClick={handleIncreaseBatch}
                disabled={batchSize >= 100}
                className="w-6 h-6 flex items-center justify-center rounded text-text-muted hover:text-text-primary hover:bg-surface disabled:opacity-30 disabled:cursor-not-allowed transition-colors"
                title="Increase 5 papers"
              >
                <Plus className="w-3 h-3" />
              </button>
            </div>
          </div>

          {/* Next Run Display */}
          <div className="flex items-center justify-between gap-3 p-2.5 rounded-lg bg-surface-elevated/40 border border-border-subtle/60">
            <div className="flex items-center gap-2.5">
              <Calendar className="w-4 h-4 text-text-muted flex-shrink-0" />
              <span className="text-xs font-semibold text-text-primary">Next Run</span>
            </div>
            <div className="px-3 py-1 rounded bg-accent-blue/15 border border-accent-blue/30 text-accent-blue font-mono text-xs font-semibold">
              {nextRunTime}
            </div>
          </div>
        </CardContent>
      </div>

      {/* Action Buttons */}
      <div className="p-4 pt-0 space-y-2">
        <button
          type="button"
          onClick={handleApply}
          className={`w-full py-2.5 px-4 rounded-lg text-xs font-semibold transition-all flex items-center justify-center gap-2 ${
            isSaved
              ? 'bg-accent-green text-surface font-bold shadow-lg shadow-accent-green/20'
              : 'bg-accent-blue hover:bg-accent-blue/90 text-white shadow-lg shadow-accent-blue/20'
          }`}
        >
          <Check className="w-4 h-4" />
          <span>{isSaved ? 'Changes Applied!' : 'Apply Changes'}</span>
        </button>

        <button
          type="button"
          onClick={onTriggerRunNow}
          disabled={isTriggering}
          className="w-full py-2 px-4 rounded-lg bg-surface-elevated hover:bg-surface-elevated/80 border border-border-subtle text-text-primary text-xs font-semibold flex items-center justify-center gap-2 disabled:opacity-50 transition-colors"
        >
          <Play className={`w-3.5 h-3.5 text-accent-green fill-accent-green/20 ${isTriggering ? 'animate-spin' : ''}`} />
          <span>{isTriggering ? 'Triggering Ingestion...' : 'Trigger Run Now'}</span>
        </button>
      </div>
    </Card>
  );
};
