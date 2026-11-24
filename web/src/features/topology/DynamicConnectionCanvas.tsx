import React from 'react';
import { CalculatedConnectionPath } from './useDynamicConnections';

export interface DynamicConnectionCanvasProps {
  paths: CalculatedConnectionPath[];
  selectedConnectionId?: string;
  onSelectConnection?: (id: string) => void;
}

export const DynamicConnectionCanvas: React.FC<DynamicConnectionCanvasProps> = ({
  paths,
  selectedConnectionId,
}) => {
  return (
    <svg
      className="absolute inset-0 w-full h-full pointer-events-none z-10 overflow-visible"
      xmlns="http://www.w3.org/2000/svg"
    >
      <defs>
        {/* Arrow Marker: Connected (Green) */}
        <marker
          id="arrow-connected"
          viewBox="0 0 10 10"
          refX="8"
          refY="5"
          markerWidth="7"
          markerHeight="7"
          orient="auto"
        >
          <path d="M 0 1.5 L 8 5 L 0 8.5 z" fill="#10B981" />
        </marker>

        {/* Arrow Marker: Degraded (Amber) */}
        <marker
          id="arrow-degraded"
          viewBox="0 0 10 10"
          refX="8"
          refY="5"
          markerWidth="7"
          markerHeight="7"
          orient="auto"
        >
          <path d="M 0 1.5 L 8 5 L 0 8.5 z" fill="#F59E0B" />
        </marker>

        {/* Arrow Marker: Disconnected (Red) */}
        <marker
          id="arrow-disconnected"
          viewBox="0 0 10 10"
          refX="8"
          refY="5"
          markerWidth="7"
          markerHeight="7"
          orient="auto"
        >
          <path d="M 0 1.5 L 8 5 L 0 8.5 z" fill="#EF4444" />
        </marker>

        {/* Arrow Marker: Highlighted/Selected (Blue) */}
        <marker
          id="arrow-selected"
          viewBox="0 0 10 10"
          refX="8"
          refY="5"
          markerWidth="8"
          markerHeight="8"
          orient="auto"
        >
          <path d="M 0 1.5 L 8 5 L 0 8.5 z" fill="#3B82F6" />
        </marker>

        {/* Glow Filters with userSpaceOnUse */}
        <filter id="glow-green-strong" filterUnits="userSpaceOnUse" x="-100" y="-100" width="4000" height="4000">
          <feGaussianBlur stdDeviation="3" result="blur" />
          <feComposite in="SourceGraphic" in2="blur" operator="over" />
        </filter>
        <filter id="glow-blue-strong" filterUnits="userSpaceOnUse" x="-100" y="-100" width="4000" height="4000">
          <feGaussianBlur stdDeviation="4" result="blur" />
          <feComposite in="SourceGraphic" in2="blur" operator="over" />
        </filter>
        <filter id="glow-red-strong" filterUnits="userSpaceOnUse" x="-100" y="-100" width="4000" height="4000">
          <feGaussianBlur stdDeviation="3" result="blur" />
          <feComposite in="SourceGraphic" in2="blur" operator="over" />
        </filter>
      </defs>

      {paths.map((p) => {
        const isSelected = p.id === selectedConnectionId;
        const isDisconnected = p.status === 'DISCONNECTED';
        const isDegraded = p.status === 'DEGRADED';
        const isDashed = p.lineStyle === 'dashed';

        const strokeColor = isSelected
          ? '#3B82F6'
          : isDisconnected
          ? '#EF4444'
          : isDegraded
          ? '#F59E0B'
          : '#10B981';

        const markerId = isSelected
          ? 'url(#arrow-selected)'
          : isDisconnected
          ? 'url(#arrow-disconnected)'
          : isDegraded
          ? 'url(#arrow-degraded)'
          : 'url(#arrow-connected)';

        // Prominent stroke with high contrast
        const strokeWidth = isSelected ? '4.5' : isDashed ? '3.8' : '4.0';

        return (
          <g key={p.id} className="pointer-events-none">
            {/* Subtle ambient glow track for high visibility against dark canvas */}
            <path
              d={p.pathData}
              fill="none"
              stroke={strokeColor}
              strokeWidth="6.5"
              strokeOpacity="0.15"
            />

            {/* Glowing pulse aura on matrix selection */}
            {isSelected && (
              <path
                d={p.pathData}
                fill="none"
                stroke="#3B82F6"
                strokeWidth="7"
                strokeOpacity="0.4"
                filter="url(#glow-blue-strong)"
              />
            )}

            {/* Main Connection Path (clean line without label or hover box) */}
            <path
              d={p.pathData}
              fill="none"
              stroke={strokeColor}
              strokeWidth={strokeWidth}
              strokeDasharray={isDashed ? '8 6' : 'none'}
              className={isDashed && !isDisconnected ? 'animate-dash' : ''}
              markerEnd={markerId}
            />
          </g>
        );
      })}
    </svg>
  );
};
