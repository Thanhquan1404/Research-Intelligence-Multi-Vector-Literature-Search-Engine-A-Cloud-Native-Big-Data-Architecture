import React, { createContext, useContext } from 'react';
import { useNodeHealth, UseNodeHealthReturn } from '../hooks/useNodeHealth';

const NodeHealthContext = createContext<UseNodeHealthReturn | null>(null);

export const NodeHealthProvider: React.FC<{ children: React.ReactNode }> = ({
  children,
}) => {
  const nodeHealth = useNodeHealth(3000);
  return (
    <NodeHealthContext.Provider value={nodeHealth}>
      {children}
    </NodeHealthContext.Provider>
  );
};

export function useNodeHealthContext(): UseNodeHealthReturn {
  const ctx = useContext(NodeHealthContext);
  if (!ctx) {
    throw new Error('useNodeHealthContext must be used within a NodeHealthProvider');
  }
  return ctx;
}
