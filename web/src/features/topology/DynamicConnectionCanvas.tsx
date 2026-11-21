import React, { useState } from 'react';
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
  const [hoveredId, setHoveredId] = useState<string | null>(null);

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

        {/* Arrow Marker: Highlighted (Blue) */}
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
        const isHovered = p.id === hoveredId;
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

        // 4.0px prominent stroke with high contrast
        const strokeWidth = isSelected || isHovered ? '4.5' : isDashed ? '3.8' : '4.0';

        return (
          <g
            key={p.id}
            className="pointer-events-auto group cursor-pointer"
            onMouseEnter={() => setHoveredId(p.id)}
            onMouseLeave={() => setHoveredId(null)}
          >
            {/* Wide transparent hit area for easy hover/click */}
            <path
              d={p.pathData}
              fill="none"
              stroke="transparent"
              strokeWidth="24"
              onClick={() => onSelectConnection?.(p.id)}
            />

            {/* Subtle ambient glow track for high visibility against dark canvas */}
            <path
              d={p.pathData}
              fill="none"
              stroke={strokeColor}
              strokeWidth="6.5"
              strokeOpacity="0.15"
            />

            {/* Glowing pulse aura on selection or hover */}
            {(isSelected || isHovered) && (
              <path
                d={p.pathData}
                fill="none"
                stroke={isSelected ? '#3B82F6' : strokeColor}
                strokeWidth="7"
                strokeOpacity="0.35"
                filter={isSelected ? 'url(#glow-blue-strong)' : 'url(#glow-green-strong)'}
              />
            )}

            {/* Main Connection Path (4.0px bold) */}
            <path
              d={p.pathData}
              fill="none"
              stroke={strokeColor}
              strokeWidth={strokeWidth}
              strokeDasharray={isDashed ? '8 6' : 'none'}
              className={isDashed && !isDisconnected ? 'animate-dash' : ''}
              markerEnd={markerId}
              onClick={() => onSelectConnection?.(p.id)}
            />

            {/* Interactive Hover/Selection Diagnostic Badge (Clean Canvas Invariant: visible ONLY on hover or selection) */}
            {(isHovered || isSelected) && p.label && (
              <foreignObject
                x={p.midX - 70}
                y={p.midY - 16}
                width="140"
                height="32"
                className="overflow-visible pointer-events-auto"
                onClick={() => onSelectConnection?.(p.id)}
              >
                <div
                  className={`px-3 py-1 rounded-full border text-[11px] font-mono font-semibold text-center shadow-2xl transition-all duration-150 transform scale-105 whitespace-nowrap cursor-pointer select-none ${
                    isSelected
                      ? 'bg-accent-blue/30 border-accent-blue text-accent-blue shadow-blue-500/40 ring-2 ring-accent-blue'
                      : isDisconnected
                      ? 'bg-accent-red/30 border-accent-red text-accent-red shadow-red-500/40 ring-1 ring-accent-red'
                      : isDegraded
                      ? 'bg-accent-amber/30 border-accent-amber text-accent-amber shadow-amber-500/40 ring-1 ring-accent-amber'
                      : 'bg-[#111C2E]/95 border-accent-green text-accent-green shadow-green-500/30 ring-1 ring-accent-green'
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
