import React, { useEffect, useState } from 'react';
import {
  Settings,
  Clock,
  Check,
  Play,
  FileText,
  Minus,
  Plus,
  RotateCcw,
  Pause,
  AlertOctagon,
} from 'lucide-react';
import { Card, CardHeader, CardTitle, CardContent } from '../../components/ui/Card';
import {
  WorkerExecutionSettings,
  WorkerSettingsUpdatePayload,
  WorkerStatusSnapshot,
} from '../../types/ingestionWorker.types';

interface IngestionExecutionSettingsCardProps {
  settings: WorkerExecutionSettings | null;
  status: WorkerStatusSnapshot | null;
  isOffline: boolean;
  isTriggering: boolean;
  onApplySettings: (payload: WorkerSettingsUpdatePayload) => Promise<void>;
  onResetSettings: () => Promise<void>;
  onTriggerRunNow: () => Promise<void>;
  onPauseResume: (pause: boolean) => Promise<void>;
}

const INTERVAL_PRESETS: Array<{ seconds: number; label: string }> = [
  { seconds: 60, label: '1 minute (60s)' },
  { seconds: 300, label: '5 minutes (300s)' },
  { seconds: 900, label: '15 minutes' },
  { seconds: 1800, label: '30 minutes' },
  { seconds: 3600, label: '1 hour' },
  { seconds: 7200, label: '2 hours' },
  { seconds: 21600, label: '6 hours' },
  { seconds: 43200, label: '12 hours' },
  { seconds: 86400, label: '24 hours' },
];

export const IngestionExecutionSettingsCard: React.FC<IngestionExecutionSettingsCardProps> = ({
  settings,
  status,
  isOffline,
  isTriggering,
  onApplySettings,
  onResetSettings,
  onTriggerRunNow,
  onPauseResume,
}) => {
  const [intervalSeconds, setIntervalSeconds] = useState<number>(3600);
  const [paperLimit, setPaperLimit] = useState<number>(25);
  const [categoriesText, setCategoriesText] = useState<string>('cs.AI, cs.LG, cs.CL');
  const [runVectorization, setRunVectorization] = useState<boolean>(true);
  const [isDirty, setIsDirty] = useState<boolean>(false);
  const [isSaving, setIsSaving] = useState<boolean>(false);
  const [isSaved, setIsSaved] = useState<boolean>(false);

  useEffect(() => {
    if (!settings || isDirty) return;
    setIntervalSeconds(settings.loopIntervalSeconds);
    setPaperLimit(settings.paperLimit);
    setCategoriesText(settings.categories.join(', '));
    setRunVectorization(settings.runVectorization);
  }, [settings, isDirty]);

  const canTrigger = Boolean(status?.canTrigger) && !isOffline && !isTriggering;
  const workerOnline = Boolean(status?.runtime.workerOnline) && !isOffline;
  const isPaused = status?.runtime.lifecycleStatus === 'PAUSED';

  const handleApply = async () => {
    setIsSaving(true);
    try {
      const parsedCats = categoriesText
        .split(',')
        .map((c) => c.trim())
        .filter(Boolean);
      await onApplySettings({
        loopIntervalSeconds: intervalSeconds,
        paperLimit,
        categories: parsedCats.length > 0 ? parsedCats : ['cs.AI'],
        runVectorization,
      });
      setIsDirty(false);
      setIsSaved(true);
      setTimeout(() => setIsSaved(false), 2500);
    } finally {
      setIsSaving(false);
    }
  };

  const handleReset = async () => {
    setIsDirty(false);
    setIsSaved(false);
    await onResetSettings();
  };

  const nextRunDisplay = status?.runtime.nextScheduledRunAtUtc
    ? new Date(status.runtime.nextScheduledRunAtUtc).toLocaleTimeString('en-US', {
        hour12: false,
      })
    : workerOnline
    ? isPaused
      ? 'Paused'
      : 'Awaiting schedule'
    : 'Worker Offline';

  return (
    <Card className="h-full flex flex-col justify-between">
      <div>
        <CardHeader className="pb-3">
          <div className="flex items-center justify-between gap-2">
            <CardTitle className="flex items-center gap-2">
              <Settings className="w-4 h-4 text-accent-blue" />
              <span>Worker Configuration</span>
            </CardTitle>
            {settings && (
              <span className="px-2 py-0.5 rounded text-[10px] font-mono uppercase bg-surface-elevated border border-border-subtle text-text-muted">
                {settings.configSource === 'env' ? 'Default' : 'Custom'}
              </span>
            )}
          </div>
          <div className="text-xs text-text-muted">
            Configure cycle interval, fetch limits, and embedding options
          </div>
        </CardHeader>

        <CardContent className="space-y-3 pt-1">
          {/* Loop Interval */}
          <div className="flex items-center justify-between gap-3 p-2.5 rounded-lg bg-surface-elevated/40 border border-border-subtle/60">
            <div className="flex items-center gap-2">
              <Clock className="w-4 h-4 text-text-muted flex-shrink-0" />
              <div>
                <div className="text-xs font-semibold text-text-primary">Loop Interval</div>
                <div className="text-[10px] text-text-muted">Cycle frequency</div>
              </div>
            </div>
            <select
              value={intervalSeconds}
              disabled={isOffline || !settings}
              onChange={(e) => {
                setIntervalSeconds(Number(e.target.value));
                setIsDirty(true);
                setIsSaved(false);
              }}
              className="bg-surface-elevated border border-border-subtle text-text-primary text-xs font-mono rounded-md px-2.5 py-1.5 focus:outline-none focus:border-accent-blue disabled:opacity-40"
            >
              {!INTERVAL_PRESETS.some((p) => p.seconds === intervalSeconds) && (
                <option value={intervalSeconds}>{intervalSeconds}s (custom)</option>
              )}
              {INTERVAL_PRESETS.map((opt) => (
                <option key={opt.seconds} value={opt.seconds}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>

          {/* Paper Fetch Limit */}
          <div className="flex items-center justify-between gap-3 p-2.5 rounded-lg bg-surface-elevated/40 border border-border-subtle/60">
            <div className="flex items-center gap-2">
              <FileText className="w-4 h-4 text-accent-teal flex-shrink-0" />
              <div>
                <div className="text-xs font-semibold text-text-primary">Papers / Cycle</div>
                <div className="text-[10px] text-text-muted">Polite fetch limit (1–200)</div>
              </div>
            </div>
            <div className="flex items-center gap-1 bg-surface-elevated border border-border-subtle rounded-md p-0.5">
              <button
                type="button"
                disabled={isOffline || !settings || paperLimit <= 1}
                onClick={() => {
                  setPaperLimit((p) => Math.max(1, p - 5));
                  setIsDirty(true);
                  setIsSaved(false);
                }}
                className="w-6 h-6 flex items-center justify-center rounded text-text-muted hover:text-text-primary hover:bg-surface disabled:opacity-30"
              >
                <Minus className="w-3 h-3" />
              </button>
              <span className="w-10 text-center font-mono tabular-nums font-bold text-xs text-text-primary">
                {settings ? paperLimit : '—'}
              </span>
              <button
                type="button"
                disabled={isOffline || !settings || paperLimit >= 200}
                onClick={() => {
                  setPaperLimit((p) => Math.min(200, p + 5));
                  setIsDirty(true);
                  setIsSaved(false);
                }}
                className="w-6 h-6 flex items-center justify-center rounded text-text-muted hover:text-text-primary hover:bg-surface disabled:opacity-30"
              >
                <Plus className="w-3 h-3" />
              </button>
            </div>
          </div>

          {/* Categories */}
          <div className="p-2.5 rounded-lg bg-surface-elevated/40 border border-border-subtle/60 space-y-1.5">
            <div className="text-xs font-semibold text-text-primary">arXiv Categories</div>
            <input
              type="text"
              value={categoriesText}
              disabled={isOffline || !settings}
              onChange={(e) => {
                setCategoriesText(e.target.value);
                setIsDirty(true);
                setIsSaved(false);
              }}
              placeholder="cs.AI, cs.LG, cs.CL"
              className="w-full bg-surface-elevated border border-border-subtle text-text-primary text-xs font-mono rounded-md px-2.5 py-1.5 focus:outline-none focus:border-accent-blue disabled:opacity-40"
            />
          </div>

          {/* Vectorization Toggle & Next Scheduled Run */}
          <div className="flex items-center justify-between gap-3 p-2.5 rounded-lg bg-surface-elevated/40 border border-border-subtle/60">
            <label className="flex items-center gap-2 cursor-pointer text-xs text-text-primary">
              <input
                type="checkbox"
                checked={runVectorization}
                disabled={isOffline || !settings}
                onChange={(e) => {
                  setRunVectorization(e.target.checked);
                  setIsDirty(true);
                  setIsSaved(false);
                }}
                className="rounded border-border-subtle accent-accent-blue"
              />
              <span>Chain SPECTER2 Embedding</span>
            </label>
            <span className="text-[11px] font-mono tabular-nums text-accent-blue">
              Next: {nextRunDisplay}
            </span>
          </div>
        </CardContent>
      </div>

      {/* Action Buttons */}
      <div className="p-4 pt-2 space-y-2">
        <div className="grid grid-cols-2 gap-2">
          <button
            type="button"
            disabled={isOffline || !settings || isSaving}
            onClick={handleApply}
            className={`py-2 px-3 rounded-lg text-xs font-semibold transition-all flex items-center justify-center gap-1.5 disabled:opacity-40 disabled:cursor-not-allowed ${
              isSaved
                ? 'bg-accent-green text-surface font-bold'
                : 'bg-accent-blue hover:bg-accent-blue/90 text-white'
            }`}
          >
            <Check className="w-3.5 h-3.5" />
            <span>{isSaved ? 'Saved!' : isSaving ? 'Saving...' : 'Apply Changes'}</span>
          </button>

          <button
            type="button"
            disabled={isOffline || !settings}
            onClick={handleReset}
            className="py-2 px-3 rounded-lg bg-surface-elevated hover:bg-surface-elevated/80 border border-border-subtle text-text-secondary hover:text-text-primary text-xs font-semibold flex items-center justify-center gap-1.5 disabled:opacity-40 disabled:cursor-not-allowed"
            title="Restore initial default configuration"
          >
            <RotateCcw className="w-3.5 h-3.5" />
            <span>Reset Defaults</span>
          </button>
        </div>

        {/* Trigger Button — Strictly Disabled when any pipeline stage is down or worker offline */}
        <button
          type="button"
          onClick={onTriggerRunNow}
          disabled={!canTrigger}
          title={status?.triggerBlockReason ?? 'Trigger an immediate ingestion cycle'}
          className={`w-full py-2.5 px-4 rounded-lg border text-xs font-semibold flex items-center justify-center gap-2 transition-colors ${
            canTrigger
              ? 'bg-accent-green/15 hover:bg-accent-green/25 border-accent-green/40 text-accent-green cursor-pointer'
              : 'bg-surface-elevated/40 border-accent-red/30 text-text-muted opacity-60 cursor-not-allowed'
          }`}
        >
          {canTrigger ? (
            <Play className="w-3.5 h-3.5 text-accent-green" />
          ) : (
            <AlertOctagon className="w-3.5 h-3.5 text-accent-red" />
          )}
          <span>
            {isTriggering
              ? 'Triggering Cycle...'
              : canTrigger
              ? 'Trigger Run Now'
              : 'Trigger Locked (Pipeline Stage / Worker Offline)'}
          </span>
        </button>

        {workerOnline && (
          <button
            type="button"
            onClick={() => onPauseResume(!isPaused)}
            className="w-full py-1.5 px-3 rounded-lg bg-surface-elevated hover:bg-surface-elevated/80 border border-border-subtle text-text-secondary text-xs font-medium flex items-center justify-center gap-1.5"
          >
            <Pause className="w-3.5 h-3.5" />
            <span>{isPaused ? 'Resume Scheduled Loop' : 'Pause Scheduled Loop'}</span>
          </button>
        )}
      </div>
    </Card>
  );
};
