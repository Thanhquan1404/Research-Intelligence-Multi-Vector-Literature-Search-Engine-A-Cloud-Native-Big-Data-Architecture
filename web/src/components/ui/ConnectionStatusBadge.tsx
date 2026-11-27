import React from 'react';
import { Badge } from './Badge';

export interface ConnectionStatusBadgeProps {
  isConnected: boolean;
}

export const ConnectionStatusBadge: React.FC<ConnectionStatusBadgeProps> = ({
  isConnected,
}) => {
  return (
    <Badge variant={isConnected ? 'normal' : 'critical'} size="sm">
      <span className="flex items-center gap-1.5 font-mono">
        <span
          className={`w-2 h-2 rounded-full ${
            isConnected ? 'bg-accent-green animate-pulse' : 'bg-accent-red'
          }`}
        />
        {isConnected ? 'API Connected' : 'API Not Connected'}
      </span>
    </Badge>
  );
};
