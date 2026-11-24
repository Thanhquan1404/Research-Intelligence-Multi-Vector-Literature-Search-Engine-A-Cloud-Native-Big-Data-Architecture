import React from 'react';
import { Inbox } from 'lucide-react';

export interface EmptyStateProps {
  title: string;
  description?: string;
  icon?: React.ReactNode;
  action?: React.ReactNode;
}

export const EmptyState: React.FC<EmptyStateProps> = ({
  title,
  description,
  icon = <Inbox className="w-10 h-10 text-text-muted" />,
  action,
}) => {
  return (
    <div className="flex flex-col items-center justify-center p-8 text-center rounded-card bg-surface/50 border border-border-subtle/50">
      <div className="mb-3">{icon}</div>
      <h4 className="text-sm font-semibold text-text-primary">{title}</h4>
      {description && <p className="text-xs text-text-muted max-w-sm mt-1">{description}</p>}
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
};
