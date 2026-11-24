import React, { useRef } from 'react';
import { useDynamicConnections } from './useDynamicConnections';
import { DynamicConnectionCanvas } from './DynamicConnectionCanvas';
import { TopologyConnection } from '../../types/topology.types';
import {
  Monitor,
  Globe,
  Server,
  Zap,
  Radio,
  Database,
  Shield,
  Layers,
  HardDrive,
  Cpu,
  Boxes,
  CheckCircle2,
  Workflow,
} from 'lucide-react';
import { Badge } from '../../components/ui/Badge';

export interface TopologyDiagramProps {
  connections: TopologyConnection[];
  selectedConnectionId?: string;
  onSelectConnection?: (id: string) => void;
}

export const TopologyDiagram: React.FC<TopologyDiagramProps> = ({
  connections,
  selectedConnectionId,
  onSelectConnection,
}) => {
  const containerRef = useRef<HTMLDivElement>(null);
  const { paths } = useDynamicConnections(containerRef, connections);

  return (
    <div className="w-full overflow-x-auto pb-4">
      <div
        ref={containerRef}
        className="relative min-w-[1580px] w-full rounded-xl bg-surface-base border border-border-subtle p-7 overflow-hidden shadow-2xl"
        style={{ minHeight: '880px' }}
      >
        {/* Dynamic SVG Layer for 3.5px Inter-Machine & Inner-Machine Connections */}
        <DynamicConnectionCanvas
          paths={paths}
          selectedConnectionId={selectedConnectionId}
          onSelectConnection={onSelectConnection}
        />

        {/* 3 Main Machine Columns with fixed proportions: Client (240px), Node A (520px), Node B/C (480px) */}
        <div className="relative z-0 flex items-stretch gap-12 justify-between">
          {/* ========================================================= */}
          {/* Column 1: Client & Gateway (240px)                        */}
          {/* ========================================================= */}
          <div className="w-[240px] flex-shrink-0 rounded-xl bg-surface-elevated/40 border border-border-subtle p-5 flex flex-col justify-between shadow-sm min-h-[790px]">
            <div>
              <div className="flex items-center gap-2 text-xs font-semibold text-text-primary tracking-wide mb-6">
                <Monitor className="w-4 h-4 text-accent-blue" />
                <span>Client & Gateway</span>
              </div>

              {/* Browser Box (Top) */}
              <div className="relative">
                <div
                  className="p-4 rounded-lg bg-surface-base/90 border border-border-subtle hover:border-accent-blue/60 transition-all flex items-center gap-3 cursor-pointer shadow-sm"
                >
                  <div className="w-10 h-10 rounded-lg bg-accent-blue/10 border border-accent-blue/30 flex items-center justify-center flex-shrink-0">
                    <Globe className="w-5 h-5 text-accent-blue" />
                  </div>
                  <div>
                    <div className="text-xs font-bold text-text-primary">Browser</div>
                    <div className="text-[11px] text-text-muted">React 19 + Vite SPA</div>
                  </div>
                </div>

                {/* Bottom Anchor for Browser */}
                <div
                  data-anchor="anchor-browser"
                  className="absolute -bottom-1 left-1/2 transform -translate-x-1/2 w-4 h-2 pointer-events-none"
                />
              </div>
            </div>

            {/* Nginx Gateway Box (Bottom) - separated by generous Oy vertical distance */}
            <div className="relative mt-auto">
              {/* Top Anchor for Nginx In */}
              <div
                data-anchor="anchor-nginx-in"
                className="absolute -top-1 left-1/2 transform -translate-x-1/2 w-4 h-2 pointer-events-none"
              />

              <div
                className="p-4 rounded-lg bg-surface-base/90 border border-border-subtle hover:border-accent-teal/60 transition-all space-y-3 cursor-pointer shadow-sm"
              >
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <Server className="w-4 h-4 text-accent-teal" />
                    <span className="text-xs font-bold text-text-primary">Nginx Gateway</span>
                  </div>
                  <span className="text-[11px] font-mono font-bold text-accent-teal">:8080</span>
                </div>

                <div className="space-y-1.5 text-[11px] text-text-muted font-mono">
                  <div className="flex items-center gap-1.5 text-accent-green">
                    <CheckCircle2 className="w-3.5 h-3.5 text-accent-green" />
                    <span>Static SPA Routing</span>
                  </div>
                  <div className="flex items-center gap-1.5 text-accent-green">
                    <CheckCircle2 className="w-3.5 h-3.5 text-accent-green" />
                    <span>REST Proxy /api/v1/</span>
                  </div>
                  <div className="flex items-center gap-1.5 text-accent-green">
                    <CheckCircle2 className="w-3.5 h-3.5 text-accent-green" />
                    <span>WebSocket Proxy /ws/</span>
                  </div>
                </div>
              </div>

              {/* Exit Anchor to FastAPI ASGI */}
              <div
                data-anchor="anchor-nginx-out"
                className="absolute top-1/2 -right-1 transform -translate-y-1/2 w-2 h-4 pointer-events-none"
              />
            </div>
          </div>

          {/* ========================================================= */}
          {/* Column 2: Node A — macOS M3 (520px)                       */}
          {/* ========================================================= */}
          <div className="w-[520px] flex-shrink-0 rounded-xl bg-surface-elevated/40 border border-border-subtle p-5 flex flex-col justify-between shadow-sm min-h-[790px] space-y-6">
            {/* Node Header */}
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2 text-xs font-semibold text-text-primary tracking-wide">
                <span className="text-text-secondary font-bold"></span>
                <span>Node A — macOS M3 | Application & Orchestration</span>
              </div>
              <Badge variant="normal" size="sm">
                Healthy
              </Badge>
            </div>

            {/* Section 1: Ingress & Control Plane (FastAPI + Handlers) */}
            <div className="grid grid-cols-12 gap-3.5 items-stretch">
              {/* FastAPI ASGI */}
              <div className="col-span-5 relative">
                {/* Left anchor from Nginx */}
                <div
                  data-anchor="anchor-fastapi-in"
                  className="absolute top-1/2 -left-1 transform -translate-y-1/2 w-2 h-4 pointer-events-none"
                />

                <div
                  className="h-full p-4 rounded-lg bg-surface-base/90 border border-border-subtle hover:border-accent-blue/60 transition-all flex flex-col justify-between shadow-sm"
                >
                  <div className="flex items-center gap-2.5">
                    <Zap className="w-5 h-5 text-accent-blue flex-shrink-0" />
                    <div>
                      <div className="text-xs font-bold text-text-primary">FastAPI ASGI</div>
                      <div className="text-[11px] font-mono text-accent-blue font-bold">:8000</div>
                    </div>
                  </div>
                  <div className="mt-3 text-[10px] text-text-muted font-mono leading-tight">
                    Single Worker • Uvicorn Event Loop
                  </div>
                </div>

                {/* Bottom anchor from FastAPI to Application Section */}
                <div
                  data-anchor="anchor-fastapi-bottom"
                  className="absolute -bottom-1 left-1/2 transform -translate-x-1/2 w-4 h-2 pointer-events-none"
                />
              </div>

              {/* Control Plane & Handlers (Spacious layout, no truncation) */}
              <div className="col-span-7 p-3 rounded-lg bg-accent-blue/5 border border-accent-blue/20 space-y-2">
                <div className="text-[10px] uppercase font-mono font-bold text-accent-blue tracking-wider flex items-center gap-1.5">
                  <Radio className="w-3.5 h-3.5" />
                  <span>Control Plane & Handlers</span>
                </div>

                {/* WebSocket Connection Manager */}
                <div className="p-2 rounded bg-surface-base/80 border border-border-subtle/70 flex items-center gap-2">
                  <Radio className="w-3.5 h-3.5 text-accent-blue flex-shrink-0" />
                  <div className="min-w-0">
                    <div className="text-[10.5px] font-bold text-text-primary whitespace-nowrap">
                      WebSocket Connection Manager
                    </div>
                    <div className="text-[10px] font-mono text-accent-teal">
                      /ws/telemetry
                    </div>
                  </div>
                </div>

                {/* StorageCapacityQueryHandler */}
                <div className="p-2 rounded bg-surface-base/80 border border-border-subtle/70 flex items-center gap-2">
                  <Database className="w-3.5 h-3.5 text-accent-purple flex-shrink-0" />
                  <div className="text-[10.5px] font-bold text-text-primary whitespace-nowrap">
                    StorageCapacityQueryHandler
                  </div>
                </div>

                {/* DataPurgeCommandHandler */}
                <div className="p-2 rounded bg-surface-base/80 border border-border-subtle/70 flex items-center gap-2">
                  <Shield className="w-3.5 h-3.5 text-accent-green flex-shrink-0" />
                  <div>
                    <div className="text-[10.5px] font-bold text-text-primary whitespace-nowrap">
                      DataPurgeCommandHandler
                    </div>
                    <div className="text-[9.5px] text-text-muted">
                      (Sysusr Auth Gate)
                    </div>
                  </div>
                </div>
              </div>
            </div>

            {/* Section 2: Application Section (Streaming & Search Pipeline) */}
            <div className="relative rounded-xl bg-surface-base/95 border border-accent-blue/40 p-4 space-y-4 shadow-md mt-auto">
              {/* Top Anchor receiving internal line from FastAPI (aligned with FastAPI center x ~20.8%) */}
              <div
                data-anchor="anchor-app-section-in"
                className="absolute -top-1 left-[20.8%] transform -translate-x-1/2 w-4 h-2 pointer-events-none"
              />

              {/* Header Badge */}
              <div className="flex items-center justify-between border-b border-border-subtle/60 pb-2">
                <div className="flex items-center gap-2 text-xs font-bold text-accent-blue">
                  <Workflow className="w-4 h-4 text-accent-blue" />
                  <span>Application Section | Streaming & Search Engine</span>
                </div>
                <Badge variant="info" size="sm">
                  Internal Pipeline
                </Badge>
              </div>

              {/* Sub-block 1: Kafka Event Broker with 3 Topics */}
              <div className="p-3.5 rounded-lg bg-surface-elevated/50 border border-border-subtle/70 space-y-3">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <Layers className="w-4 h-4 text-accent-teal" />
                    <span className="text-xs font-bold text-text-primary">Kafka Event Broker</span>
                  </div>
                  <span className="text-[11px] font-mono font-bold text-accent-teal">:9092</span>
                </div>

                {/* Kafka Internal Bus with 3 Right-Angle Output Lines to Topics (Self-contained arrowheads) */}
                <div className="grid grid-cols-12 gap-2.5 items-center">
                  {/* KRaft Core Box */}
                  <div className="col-span-4 p-2.5 rounded bg-black/40 border border-accent-teal/40 text-center space-y-1">
                    <div className="text-[11px] font-bold text-accent-teal">KRaft Broker</div>
                    <div className="text-[9px] text-text-muted font-mono">Single-Node</div>
                  </div>

                  {/* SVG Right-Angle Bus Lines with Explicit Polygons */}
                  <div className="col-span-2 flex items-center justify-center">
                    <svg className="w-full h-24" viewBox="0 0 54 74" fill="none">
                      {/* Horizontal trunk from KRaft */}
                      <path d="M 0 37 L 22 37" stroke="#14B8A6" strokeWidth="3.2" strokeLinecap="round" />
                      {/* Vertical spine */}
                      <path d="M 22 13 L 22 61" stroke="#14B8A6" strokeWidth="3.2" strokeLinecap="round" />
                      {/* Branch 1 to arvix-urls */}
                      <path d="M 22 13 L 44 13" stroke="#14B8A6" strokeWidth="3.2" />
                      <polygon points="43,9 52,13 43,17" fill="#14B8A6" />
                      {/* Branch 2 to pdf-ready */}
                      <path d="M 22 37 L 44 37" stroke="#14B8A6" strokeWidth="3.2" />
                      <polygon points="43,33 52,37 43,41" fill="#14B8A6" />
                      {/* Branch 3 to json-extracted */}
                      <path d="M 22 61 L 44 61" stroke="#14B8A6" strokeWidth="3.2" />
                      <polygon points="43,57 52,61 43,65" fill="#14B8A6" />
                    </svg>
                  </div>

                  {/* 3 Topics Stacked */}
                  <div className="col-span-6 space-y-1.5 font-mono text-[10px]">
                    <div className="px-2.5 py-1.5 rounded bg-black/30 border border-border-subtle/50 flex items-center justify-between">
                      <span className="text-accent-teal font-semibold">arvix-urls</span>
                      <span className="text-[9px] text-text-muted">Discovery Queue</span>
                    </div>
                    <div className="px-2.5 py-1.5 rounded bg-black/30 border border-border-subtle/50 flex items-center justify-between">
                      <span className="text-accent-green font-semibold">pdf-ready</span>
                      <span className="text-[9px] text-text-muted">Ingestion Stream</span>
                    </div>
                    <div className="px-2.5 py-1.5 rounded bg-black/30 border border-border-subtle/50 flex items-center justify-between">
                      <span className="text-accent-purple font-semibold">json-extracted</span>
                      <span className="text-[9px] text-text-muted">Lakefeed Stream</span>
                    </div>
                  </div>
                </div>
              </div>

              {/* Sub-block 2: PySpark Multi-Vector Retrieval Pipeline */}
              <div className="p-3.5 rounded-lg bg-surface-elevated/50 border border-border-subtle/70 space-y-3">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <Boxes className="w-4 h-4 text-accent-purple" />
                    <span className="text-xs font-bold text-text-primary">PySpark Multi-Vector Retrieval</span>
                  </div>
                  <span className="text-[10px] font-mono text-accent-purple">In-Memory Engine</span>
                </div>

                {/* Pipeline Stages connected by 24px prominent internal arrows */}
                <div className="flex items-center justify-between gap-1 text-[9px] font-mono">
                  {/* Stage 1: Dense Search */}
                  <div className="flex-1 p-2 rounded bg-black/30 border border-border-subtle/50 text-center">
                    <div className="text-accent-blue font-bold">Dense Search</div>
                    <div className="text-text-muted text-[8px]">768-dim Vectors</div>
                  </div>

                  {/* Connector Arrow 1 */}
                  <svg className="w-6 h-5 flex-shrink-0" viewBox="0 0 24 16" fill="none">
                    <path d="M 0 8 L 15 8" stroke="#10B981" strokeWidth="3.2" strokeLinecap="round" />
                    <polygon points="14,4 23,8 14,12" fill="#10B981" />
                  </svg>

                  {/* Stage 2: Sparse Search */}
                  <div className="flex-1 p-2 rounded bg-black/30 border border-border-subtle/50 text-center">
                    <div className="text-accent-teal font-bold">Sparse Search</div>
                    <div className="text-text-muted text-[8px]">Postgres BM25</div>
                  </div>

                  {/* Connector Arrow 2 */}
                  <svg className="w-6 h-5 flex-shrink-0" viewBox="0 0 24 16" fill="none">
                    <path d="M 0 8 L 15 8" stroke="#10B981" strokeWidth="3.2" strokeLinecap="round" />
                    <polygon points="14,4 23,8 14,12" fill="#10B981" />
                  </svg>

                  {/* Stage 3: Weighted RRF */}
                  <div className="flex-1 p-2 rounded bg-black/30 border border-accent-amber/40 text-center bg-accent-amber/5">
                    <div className="text-accent-amber font-bold">Weighted RRF</div>
                    <div className="text-text-muted text-[8px]">Fusion k=60</div>
                  </div>

                  {/* Connector Arrow 3 */}
                  <svg className="w-6 h-5 flex-shrink-0" viewBox="0 0 24 16" fill="none">
                    <path d="M 0 8 L 15 8" stroke="#10B981" strokeWidth="3.2" strokeLinecap="round" />
                    <polygon points="14,4 23,8 14,12" fill="#10B981" />
                  </svg>

                  {/* Stage 4: Cross-Encoder */}
                  <div className="flex-1 p-2 rounded bg-black/30 border border-accent-green/40 text-center bg-accent-green/5">
                    <div className="text-accent-green font-bold">Cross-Encoder</div>
                    <div className="text-text-muted text-[8px]">ms-marco Rerank</div>
                  </div>
                </div>
              </div>

              {/* Application Section External Exit Anchors (Right Edge) */}
              <div
                data-anchor="anchor-app-minio"
                className="absolute top-6 -right-1 w-2 h-4 pointer-events-none"
              />
              <div
                data-anchor="anchor-app-pgbouncer"
                className="absolute bottom-20 -right-1 w-2 h-4 pointer-events-none"
              />
              <div
                data-anchor="anchor-app-specter"
                className="absolute bottom-14 -right-1 w-2 h-4 pointer-events-none"
              />
            </div>
          </div>

          {/* ========================================================= */}
          {/* Column 3: Node B (Top) & Node C (Bottom) (480px)          */}
          {/* ========================================================= */}
          <div className="w-[480px] flex-shrink-0 flex flex-col justify-between shadow-sm min-h-[790px] space-y-8">
            {/* Node B — Ubuntu Linux VM (2-Tier Restructured Layout) */}
            <div className="rounded-xl bg-surface-elevated/40 border border-border-subtle p-5 space-y-4 shadow-sm">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2 text-xs font-semibold text-text-primary tracking-wide">
                  <span className="text-accent-yellow font-bold">🐧</span>
                  <span>Node B — Ubuntu Linux VM | Storage & Database</span>
                </div>
                <Badge variant="normal" size="sm">
                  Healthy
                </Badge>
              </div>

              {/* Tier 1: MinIO S3 (Spans Full Width across Node B) */}
              <div className="relative">
                {/* Left anchor for MinIO */}
                <div
                  data-anchor="anchor-minio-in"
                  className="absolute top-1/2 -left-1 transform -translate-y-1/2 w-2 h-4 pointer-events-none"
                />

                <div className="w-full p-4 rounded-lg bg-surface-base/90 border border-border-subtle hover:border-accent-teal/60 transition-all space-y-2 shadow-sm">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <HardDrive className="w-4 h-4 text-accent-teal" />
                      <span className="text-xs font-bold text-text-primary">MinIO S3 Object Storage</span>
                    </div>
                    <span className="text-[11px] font-mono font-bold text-accent-teal">:9000</span>
                  </div>
                  <div className="grid grid-cols-2 gap-3 text-[11px] text-text-muted font-mono pt-1">
                    <div className="flex items-center gap-2 p-1.5 rounded bg-black/20 border border-border-subtle/40">
                      <span className="text-accent-teal">●</span>
                      <span className="font-semibold text-text-primary">raw-arxiv-pdfs</span>
                    </div>
                    <div className="flex items-center gap-2 p-1.5 rounded bg-black/20 border border-border-subtle/40">
                      <span className="text-accent-teal">●</span>
                      <span className="font-semibold text-text-primary">arxiv-parquet-lake</span>
                    </div>
                  </div>
                </div>
              </div>

              {/* Tier 2: PgBouncer (Left) and PostgreSQL 17 (Right) Side-by-Side with Ample Room */}
              <div className="grid grid-cols-2 gap-20 items-stretch">
                {/* PgBouncer (with Left In Anchor for clean Under-MinIO routing) */}
                <div className="relative">
                  <div className="h-full p-3.5 rounded-lg bg-surface-base/90 border border-border-subtle hover:border-accent-blue/60 transition-all space-y-2 flex flex-col justify-between shadow-sm">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-1.5">
                        <Database className="w-4 h-4 text-accent-blue" />
                        <span className="text-xs font-bold text-text-primary">PgBouncer</span>
                      </div>
                      <span className="text-[11px] font-mono font-bold text-accent-blue">:6432</span>
                    </div>
                    <div className="text-[10px] text-text-muted font-mono leading-tight">
                      Transaction Pool Mode • 14 Conns
                    </div>
                  </div>

                  {/* Left anchor for PgBouncer In (wire attaches to the left of PgBouncer) */}
                  <div
                    data-anchor="anchor-pgbouncer-in"
                    className="absolute top-1/2 -left-1 transform -translate-y-1/2 w-2 h-4 pointer-events-none"
                  />

                  {/* Right anchor to PostgreSQL 17 */}
                  <div
                    data-anchor="anchor-pgbouncer-out"
                    className="absolute top-1/2 -right-1 transform -translate-y-1/2 w-2 h-4 pointer-events-none"
                  />
                </div>

                {/* PostgreSQL 17 + pgvector */}
                <div className="relative">
                  {/* Left anchor for PostgreSQL In */}
                  <div
                    data-anchor="anchor-postgres-in"
                    className="absolute top-1/2 -left-1 transform -translate-y-1/2 w-2 h-4 pointer-events-none"
                  />

                  <div className="h-full p-3.5 rounded-lg bg-surface-base/90 border border-border-subtle hover:border-accent-purple/60 transition-all space-y-2 shadow-sm">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-1.5">
                        <Database className="w-4 h-4 text-accent-purple" />
                        <span className="text-xs font-bold text-text-primary">PostgreSQL 17</span>
                      </div>
                      <span className="text-[11px] font-mono font-bold text-accent-purple">:5432</span>
                    </div>
                    <div className="space-y-1 text-[10px] text-text-muted font-mono">
                      <div className="flex items-center gap-1.5">
                        <span className="text-accent-green">●</span>
                        <span className="truncate">arxiv_paper_embeddings</span>
                      </div>
                      <div className="flex items-center gap-1.5">
                        <span className="text-accent-green">●</span>
                        <span className="truncate">arxiv_paper_chunks</span>
                      </div>
                      <div className="flex items-center gap-1.5">
                        <span className="text-accent-green">●</span>
                        <span className="truncate">HNSW / GIN Indexes</span>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>

            {/* Node C — Windows Dedicated Machine (Spacious 480px width) */}
            <div className="rounded-xl bg-surface-elevated/40 border border-border-subtle p-5 space-y-4 shadow-sm mt-auto">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2 text-xs font-semibold text-text-primary tracking-wide">
                  <span className="text-accent-blue font-bold">⊞</span>
                  <span>Node C — Windows Dedicated Machine | Inference</span>
                </div>
                <Badge variant="normal" size="sm">
                  Healthy
                </Badge>
              </div>

              {/* SPECTER2 TCP Daemon */}
              <div className="relative">
                {/* Left anchor for SPECTER2 In */}
                <div
                  data-anchor="anchor-specter-in"
                  className="absolute top-1/2 -left-1 transform -translate-y-1/2 w-2 h-4 pointer-events-none"
                />

                <div className="p-4 rounded-lg bg-surface-base/90 border border-border-subtle hover:border-accent-purple/60 transition-all space-y-3 shadow-sm">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2.5">
                      <div className="w-9 h-9 rounded-lg bg-accent-purple/10 border border-accent-purple/30 flex items-center justify-center">
                        <Cpu className="w-5 h-5 text-accent-purple" />
                      </div>
                      <div>
                        <div className="text-xs font-bold text-text-primary">
                          SPECTER2 TCP Daemon
                        </div>
                        <div className="text-[11px] text-text-muted">
                          NVIDIA GeForce RTX 4070 (12 GB VRAM)
                        </div>
                      </div>
                    </div>
                    <span className="text-xs font-mono font-bold text-accent-purple">:9555</span>
                  </div>

                  <div className="grid grid-cols-2 gap-3 text-[11px] font-mono text-text-muted pt-2 border-t border-border-subtle/50">
                    <div className="flex items-center gap-1.5 text-text-secondary">
                      <span className="text-accent-purple font-bold">●</span>
                      <span>768-dim embedding inference</span>
                    </div>
                    <div className="flex items-center gap-1.5 text-text-secondary">
                      <span className="text-accent-green font-bold">●</span>
                      <span>TCP auth handshake / heartbeat</span>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
