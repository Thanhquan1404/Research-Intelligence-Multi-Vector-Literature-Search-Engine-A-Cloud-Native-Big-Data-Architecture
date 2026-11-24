import React from 'react';
import { Heart, Database, Layers, Clock } from 'lucide-react';
import { Card, CardHeader, CardTitle, CardContent } from '../../components/ui/Card';
import { AirflowSystemStatus } from '../../types/airflow.types';
import { AirflowPinwheelLogo } from './AirflowPinwheelLogo';

interface AirflowSystemStatusCardProps {
  status: AirflowSystemStatus;
}

export const AirflowSystemStatusCard: React.FC<AirflowSystemStatusCardProps> = ({ status }) => {
  return (
    <Card className="flex flex-col justify-start">
      <CardHeader className="flex flex-row items-center justify-between pb-3">
        <CardTitle className="flex items-center gap-2">
          <Heart className="w-4 h-4 text-accent-green" />
          <span>Airflow System Status</span>
        </CardTitle>
        <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-accent-green/15 text-accent-green border border-accent-green/30 font-mono">
          Healthy
        </span>
      </CardHeader>

      <CardContent className="grid grid-cols-2 gap-3 pt-1">
        {/* Tile 1: Scheduler */}
        <div className="p-3 rounded-lg bg-surface-elevated/50 border border-border-subtle/70 flex flex-col items-center justify-center text-center space-y-1">
          <div className="w-8 h-8 rounded-lg bg-accent-teal/15 flex items-center justify-center mb-0.5">
            <AirflowPinwheelLogo className="w-5 h-5" />
          </div>
          <div className="text-xs font-semibold text-text-primary">Scheduler</div>
          <div className="flex items-center gap-1.5 text-[11px] font-mono text-accent-green font-medium">
            <span className="w-1.5 h-1.5 rounded-full bg-accent-green inline-block animate-pulse" />
            <span>{status.schedulerStatus}</span>
          </div>
        </div>

        {/* Tile 2: Database Metastore */}
        <div className="p-3 rounded-lg bg-surface-elevated/50 border border-border-subtle/70 flex flex-col items-center justify-center text-center space-y-1">
          <div className="w-8 h-8 rounded-lg bg-accent-blue/15 flex items-center justify-center mb-0.5">
            <Database className="w-5 h-5 text-accent-blue" />
          </div>
          <div className="text-xs font-semibold text-text-primary">Database</div>
          <div className="flex items-center gap-1.5 text-[11px] font-mono text-accent-green font-medium">
            <span className="w-1.5 h-1.5 rounded-full bg-accent-green inline-block animate-pulse" />
            <span>{status.databaseStatus}</span>
          </div>
          <div className="text-[9px] font-mono text-text-muted truncate max-w-full">
            Node B (5432)
          </div>
        </div>

        {/* Tile 3: Executor */}
        <div className="p-3 rounded-lg bg-surface-elevated/50 border border-border-subtle/70 flex flex-col items-center justify-center text-center space-y-1">
          <div className="w-8 h-8 rounded-lg bg-accent-purple/15 flex items-center justify-center mb-0.5">
            <Layers className="w-5 h-5 text-accent-purple" />
          </div>
          <div className="text-xs font-semibold text-text-primary">Executor</div>
          <div className="text-[11px] font-mono text-text-secondary font-medium">
            {status.executorType}
          </div>
          <div className="text-[9px] font-mono text-text-muted truncate max-w-full">
            {status.executorHost}
          </div>
        </div>

        {/* Tile 4: Latest Heartbeat */}
        <div className="p-3 rounded-lg bg-surface-elevated/50 border border-border-subtle/70 flex flex-col items-center justify-center text-center space-y-1">
          <div className="w-8 h-8 rounded-lg bg-accent-green/15 flex items-center justify-center mb-0.5">
            <Clock className="w-5 h-5 text-accent-green" />
          </div>
          <div className="text-xs font-semibold text-text-primary">Latest Heartbeat</div>
          <div className="text-[11px] font-mono text-text-secondary font-medium">
            {status.latestHeartbeat}
          </div>
        </div>
      </CardContent>
    </Card>
  );
};
