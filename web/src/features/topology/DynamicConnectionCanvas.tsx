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
  onSelectConnection,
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
          markerWidth="6"
          markerHeight="6"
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
          markerWidth="6"
          markerHeight="6"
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
          markerWidth="6"
          markerHeight="6"
          orient="auto"
        >
          <path d="M 0 1.5 L 8 5 L 0 8.5 z" fill="#EF4444" />
        </marker>

        {/* Arrow Marker: Highlighted (Blue) */}
        <marker
          id="arrow-selected"
          viewBox="0 0 10 10"
          refX="8"
          refY="5"
          markerWidth="6"
          markerHeight="6"
          orient="auto"
        >
          <path d="M 0 1.5 L 8 5 L 0 8.5 z" fill="#3B82F6" />
        </marker>

        {/* Glow Filters with userSpaceOnUse to prevent 0-dimension bounding box collapse */}
        <filter id="glow-green" filterUnits="userSpaceOnUse" x="-100" y="-100" width="3000" height="3000">
          <feGaussianBlur stdDeviation="2.5" result="blur" />
          <feComposite in="SourceGraphic" in2="blur" operator="over" />
        </filter>
        <filter id="glow-blue" filterUnits="userSpaceOnUse" x="-100" y="-100" width="3000" height="3000">
          <feGaussianBlur stdDeviation="3.5" result="blur" />
          <feComposite in="SourceGraphic" in2="blur" operator="over" />
        </filter>
        <filter id="glow-red" filterUnits="userSpaceOnUse" x="-100" y="-100" width="3000" height="3000">
          <feGaussianBlur stdDeviation="2.5" result="blur" />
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

        return (
          <g key={p.id} className="pointer-events-auto group cursor-pointer">
            {/* Wider transparent stroke for hit target */}
            <path
              d={p.pathData}
              fill="none"
              stroke="transparent"
              strokeWidth="20"
              onClick={() => onSelectConnection?.(p.id)}
            />

            {/* Selection highlight glow */}
            {isSelected && (
              <path
                d={p.pathData}
                fill="none"
                stroke="#3B82F6"
                strokeWidth="5"
                strokeOpacity="0.4"
              />
            )}

            {/* Main Connection Path: Dashed for Inter-Machine, Solid Dense for Inner-Machine */}
            <path
              d={p.pathData}
              fill="none"
              stroke={strokeColor}
              strokeWidth={isSelected ? '2.8' : isDashed ? '2' : '2.4'}
              strokeDasharray={isDashed ? '6 4' : 'none'}
              className={isDashed && !isDisconnected ? 'animate-dash' : ''}
              markerEnd={markerId}
              onClick={() => onSelectConnection?.(p.id)}
            />

            {/* Floating Label Pill (Only rendered when showDiagramLabel is true) */}
            {p.showDiagramLabel && p.label && (
              <foreignObject
                x={p.midX - 65}
                y={p.midY - 12}
                width="130"
                height="26"
                className="overflow-visible pointer-events-auto"
                onClick={() => onSelectConnection?.(p.id)}
              >
                <div
                  className={`px-2.5 py-0.5 rounded-full border text-[10px] font-mono font-medium text-center shadow-lg transition-all transform hover:scale-105 whitespace-nowrap cursor-pointer select-none ${
                    isSelected
                      ? 'bg-accent-blue/20 border-accent-blue text-accent-blue shadow-blue-500/20'
                      : isDisconnected
                      ? 'bg-accent-red/20 border-accent-red/60 text-accent-red shadow-red-500/20'
                      : 'bg-surface-elevated/95 border-border-subtle text-text-primary shadow-black/50 hover:border-accent-green hover:text-accent-green'
                  }`}
                >
                  {p.label}
                </div>
              </foreignObject>
            )}
          </g>
        );
      })}
    </svg>
  );
};
