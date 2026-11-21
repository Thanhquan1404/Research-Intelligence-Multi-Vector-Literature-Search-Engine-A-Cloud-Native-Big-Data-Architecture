import { useState, useEffect, useCallback, RefObject } from 'react';
import { TopologyConnection } from '../../types/topology.types';

export interface CalculatedConnectionPath {
  id: string;
  sourceAnchor: string;
  destinationAnchor: string;
  x1: number;
  y1: number;
  x2: number;
  y2: number;
  midX: number;
  midY: number;
  pathData: string;
  label: string;
  status: 'CONNECTED' | 'DEGRADED' | 'DISCONNECTED';
  protocol: string;
  latencyMs?: number;
  isSimulated?: boolean;
  lineStyle: 'dashed' | 'solid';
  isInterMachine: boolean;
  showDiagramLabel: boolean;
}

export function useDynamicConnections(
  containerRef: RefObject<HTMLDivElement | null>,
  connections: TopologyConnection[]
) {
  const [paths, setPaths] = useState<CalculatedConnectionPath[]>([]);

  const calculatePaths = useCallback(() => {
    if (!containerRef.current) return;
    const containerRect = containerRef.current.getBoundingClientRect();
    if (containerRect.width === 0 || containerRect.height === 0) return;

    const calculated: CalculatedConnectionPath[] = [];

    for (const conn of connections) {
      const sourceEl = containerRef.current.querySelector<HTMLElement>(
        `[data-anchor="${conn.sourceAnchor}"]`
      );
      const destEl = containerRef.current.querySelector<HTMLElement>(
        `[data-anchor="${conn.destinationAnchor}"]`
      );

      if (!sourceEl || !destEl) continue;

      const sourceRect = sourceEl.getBoundingClientRect();
      const destRect = destEl.getBoundingClientRect();

      let x1 = 0;
      let y1 = 0;
      let x2 = 0;
      let y2 = 0;

      // Determine attachment direction from explicit config or automatic detection
      const sourceAttach =
        conn.sourceAttachment ||
        (sourceRect.bottom <= destRect.top + 30 ? 'bottom' : 'right');
      const destAttach =
        conn.destAttachment ||
        (sourceRect.bottom <= destRect.top + 30 ? 'top' : 'left');

      // 1. Calculate Source coordinates
      if (sourceAttach === 'bottom') {
        x1 = sourceRect.left + sourceRect.width / 2 - containerRect.left;
        y1 = sourceRect.bottom - containerRect.top;
      } else if (sourceAttach === 'top') {
        x1 = sourceRect.left + sourceRect.width / 2 - containerRect.left;
        y1 = sourceRect.top - containerRect.top;
      } else if (sourceAttach === 'left') {
        x1 = sourceRect.left - containerRect.left;
        y1 = sourceRect.top + sourceRect.height / 2 - containerRect.top;
      } else {
        // default 'right'
        x1 = sourceRect.right - containerRect.left;
        y1 = sourceRect.top + sourceRect.height / 2 - containerRect.top;
      }

      // 2. Calculate Destination coordinates
      if (destAttach === 'top') {
        x2 = destRect.left + destRect.width / 2 - containerRect.left;
        y2 = destRect.top - containerRect.top;
      } else if (destAttach === 'bottom') {
        x2 = destRect.left + destRect.width / 2 - containerRect.left;
        y2 = destRect.bottom - containerRect.top;
      } else if (destAttach === 'right') {
        x2 = destRect.right - containerRect.left;
        y2 = destRect.top + destRect.height / 2 - containerRect.top;
      } else {
        // default 'left'
        x2 = destRect.left - containerRect.left;
        y2 = destRect.top + destRect.height / 2 - containerRect.top;
      }

      // 3. Generate Right-Angle (Orthogonal) Paths
      let pathData = '';
      let midX = (x1 + x2) / 2;
      let midY = (y1 + y2) / 2;

      if (sourceAttach === 'bottom' && destAttach === 'top') {
        // Vertical connection (e.g. Browser -> Nginx Gateway, or FastAPI -> App Section)
        if (Math.abs(x1 - x2) < 6) {
          pathData = `M ${x1} ${y1} L ${x1} ${y2}`;
          midX = x1;
          midY = (y1 + y2) / 2;
        } else {
          midY = (y1 + y2) / 2;
          pathData = `M ${x1} ${y1} L ${x1} ${midY} L ${x2} ${midY} L ${x2} ${y2}`;
        }
      } else if (sourceAttach === 'right' && destAttach === 'bottom') {
        // Custom route: Application Section -> PgBouncer Bottom
        // The wire must route UNDER MinIO in the open channel between Node B and Node C,
        // then turn 90deg straight UP into PgBouncer bottom!
        const clearGutterY = destRect.bottom - containerRect.top + 28;
        if (Math.abs(y1 - clearGutterY) < 16) {
          pathData = `M ${x1} ${clearGutterY} L ${x2} ${clearGutterY} L ${x2} ${y2}`;
          midX = (x1 + x2) / 2;
          midY = clearGutterY - 14;
        } else {
          const stepX = x1 + 24;
          pathData = `M ${x1} ${y1} L ${stepX} ${y1} L ${stepX} ${clearGutterY} L ${x2} ${clearGutterY} L ${x2} ${y2}`;
          midX = (stepX + x2) / 2;
          midY = clearGutterY - 14;
        }
      } else {
        // Horizontal connection (left to right)
        if (Math.abs(y1 - y2) < 4) {
          pathData = `M ${x1} ${y1} L ${x2} ${y2}`;
          midX = (x1 + x2) / 2;
          midY = y1 - 14; // float slightly above the wire
        } else {
          // Dedicated gutter lanes in channel between Node A and Node B/C to prevent line overlaps
          const stepX =
            conn.id === 'conn-4'
              ? x1 + 16
              : conn.id === 'conn-5'
              ? x1 + 32
              : (x1 + x2) / 2;
          pathData = `M ${x1} ${y1} L ${stepX} ${y1} L ${stepX} ${y2} L ${x2} ${y2}`;
          midX = stepX;
          midY = (y1 + y2) / 2;
        }
      }

      const isInter = conn.isInterMachine ?? true;
      const lineStyle = conn.lineStyle ?? (isInter ? 'dashed' : 'solid');
      const showDiagramLabel = conn.showDiagramLabel !== false;

      calculated.push({
        id: conn.id,
        sourceAnchor: conn.sourceAnchor,
        destinationAnchor: conn.destinationAnchor,
        x1,
        y1,
        x2,
        y2,
        midX,
        midY,
        pathData,
        label: conn.label,
        status: conn.status,
        protocol: conn.protocol,
        latencyMs: conn.latencyMs,
        isSimulated: conn.isSimulated,
        lineStyle,
        isInterMachine: isInter,
        showDiagramLabel,
      });
    }

    setPaths(calculated);
  }, [containerRef, connections]);

  useEffect(() => {
    calculatePaths();

    let observer: ResizeObserver | null = null;
    if (containerRef.current) {
      observer = new ResizeObserver(() => {
        calculatePaths();
      });
      observer.observe(containerRef.current);
    }

    const handleResize = () => calculatePaths();
    window.addEventListener('resize', handleResize);

    const timer = setTimeout(calculatePaths, 80);

    return () => {
      observer?.disconnect();
      window.removeEventListener('resize', handleResize);
      clearTimeout(timer);
    };
  }, [calculatePaths, containerRef]);

  return { paths, recalculate: calculatePaths };
}
