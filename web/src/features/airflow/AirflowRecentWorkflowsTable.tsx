import React, { useState } from 'react';
import {
  Layers,
  ChevronDown,
  ChevronUp,
  BarChart2,
  CheckCircle2,
  Clock,
  Server,
  HardDrive,
  FileText,
} from 'lucide-react';
import { Card, CardHeader, CardTitle, CardContent } from '../../components/ui/Card';
import { AirflowWorkflowRun } from '../../types/airflow.types';

interface AirflowRecentWorkflowsTableProps {
  workflows: AirflowWorkflowRun[];
}

export const AirflowRecentWorkflowsTable: React.FC<AirflowRecentWorkflowsTableProps> = ({
  workflows,
}) => {
  const [expandedId, setExpandedId] = useState<string | null>(workflows[0]?.id ?? null);

  const toggleExpand = (id: string) => {
    setExpandedId((prev) => (prev === id ? null : id));
  };

  return (
    <Card className="h-full">
      <CardHeader className="pb-3">
        <CardTitle className="flex items-center gap-2">
          <Layers className="w-4 h-4 text-accent-teal" />
          <span>Recent Workflows</span>
        </CardTitle>
        <div className="text-xs text-text-muted">
          Active DAG execution instances & task station graphs (click row to expand task breakdown)
        </div>
      </CardHeader>

      <CardContent className="p-0">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-surface-elevated/80 border-y border-border-subtle/80 text-text-muted font-medium uppercase text-[10px] tracking-wider font-mono">
              <tr>
                <th className="py-2.5 px-4">Workflow</th>
                <th className="py-2.5 px-4">Last Run</th>
                <th className="py-2.5 px-4">Status</th>
                <th className="py-2.5 px-4">Duration</th>
                <th className="py-2.5 px-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border-subtle/40">
              {workflows.map((wf) => {
                const isExpanded = expandedId === wf.id;
                return (
                  <React.Fragment key={wf.id}>
                    <tr
                      onClick={() => toggleExpand(wf.id)}
                      className={`cursor-pointer transition-colors hover:bg-surface-elevated/60 ${
                        isExpanded ? 'bg-surface-elevated/40' : ''
                      }`}
                    >
                      <td className="py-3 px-4">
                        <div className="font-mono font-semibold text-text-primary text-xs flex items-center gap-2">
                          <span>{wf.workflowName}</span>
                        </div>
                        <div className="text-[11px] text-text-muted line-clamp-1">
                          {wf.description}
                        </div>
                      </td>

                      <td className="py-3 px-4 text-text-secondary font-mono text-[11px]">
                        {wf.lastRun}
                      </td>

                      <td className="py-3 px-4">
                        <span className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded-full text-[10px] font-semibold bg-accent-green/15 text-accent-green border border-accent-green/30 font-mono">
                          <span className="w-1.5 h-1.5 rounded-full bg-accent-green inline-block animate-pulse" />
                          <span>{wf.status}</span>
                        </span>
                      </td>

                      <td className="py-3 px-4 text-text-secondary font-mono text-[11px]">
                        {wf.duration}
                      </td>

                      <td className="py-3 px-4 text-right">
                        <div className="flex items-center justify-end gap-2 text-text-muted">
                          <BarChart2 className="w-4 h-4 text-accent-blue" />
                          {isExpanded ? (
                            <ChevronUp className="w-4 h-4 text-text-primary" />
                          ) : (
                            <ChevronDown className="w-4 h-4 text-text-muted" />
                          )}
                        </div>
                      </td>
                    </tr>

                    {/* Expandable Accordion Drawer */}
                    {isExpanded && (
                      <tr className="bg-surface/90 border-b border-border-subtle">
                        <td colSpan={5} className="p-4 space-y-4">
                          {/* Station Tasks Pipeline */}
                          <div>
                            <div className="text-[11px] font-semibold uppercase tracking-wider text-text-muted mb-2 font-mono flex items-center gap-1.5">
                              <span>Station Execution Graph</span>
                              <span className="text-[10px] text-text-secondary font-normal">
                                ({wf.tasks.length} task stages passed)
                              </span>
                            </div>

                            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2.5">
                              {wf.tasks.map((task, idx) => (
                                <div
                                  key={task.id}
                                  className="p-2.5 rounded-lg bg-surface-elevated/70 border border-border-subtle/80 flex flex-col justify-between space-y-1.5"
                                >
                                  <div className="flex items-center justify-between">
                                    <span className="text-[10px] font-mono font-bold text-accent-teal">
                                      Stage {idx + 1}
                                    </span>
                                    <span className="inline-flex items-center gap-1 text-[10px] text-accent-green font-semibold">
                                      <CheckCircle2 className="w-3 h-3" />
                                      <span>{task.duration}</span>
                                    </span>
                                  </div>

                                  <div className="font-mono text-xs font-semibold text-text-primary truncate">
                                    {task.taskName}
                                  </div>

                                  <div className="text-[10px] text-text-muted truncate">
                                    {task.stationRole}
                                  </div>

                                  {task.details && (
                                    <div className="text-[10px] text-text-secondary font-mono bg-surface p-1.5 rounded border border-border-subtle/50 text-[9px] line-clamp-2">
                                      {task.details}
                                    </div>
                                  )}
                                </div>
                              ))}
                            </div>
                          </div>

                          {/* Execution Parameters Summary */}
                          <div className="flex flex-wrap items-center gap-4 pt-2 border-t border-border-subtle/60 text-[11px] font-mono text-text-muted">
                            <span className="flex items-center gap-1.5">
                              <FileText className="w-3.5 h-3.5 text-accent-teal" />
                              <span>Batch Size: <strong className="text-text-primary">{wf.parameters.batchSize} papers</strong></span>
                            </span>

                            <span className="flex items-center gap-1.5">
                              <Clock className="w-3.5 h-3.5 text-accent-blue" />
                              <span>Interval: <strong className="text-text-primary">{wf.parameters.interval}</strong></span>
                            </span>

                            <span className="flex items-center gap-1.5">
                              <Server className="w-3.5 h-3.5 text-accent-purple" />
                              <span>Host: <strong className="text-text-primary">{wf.parameters.targetHost}</strong></span>
                            </span>

                            <span className="flex items-center gap-1.5">
                              <HardDrive className="w-3.5 h-3.5 text-accent-green" />
                              <span>Target Store: <strong className="text-text-primary">{wf.parameters.targetBucket}</strong></span>
                            </span>
                          </div>
                        </td>
                      </tr>
                    )}
                  </React.Fragment>
                );
              })}
            </tbody>
          </table>
        </div>
      </CardContent>
    </Card>
  );
};
