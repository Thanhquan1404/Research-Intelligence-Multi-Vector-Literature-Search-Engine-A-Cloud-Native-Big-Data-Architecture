import React from 'react';
import { X, ExternalLink, FileText, Layers, Sparkles, Database } from 'lucide-react';
import { SearchResultItem } from '../../types/search.types';

interface PaperDetailModalProps {
  paper: SearchResultItem | null;
  onClose: () => void;
}

export const PaperDetailModal: React.FC<PaperDetailModalProps> = ({
  paper,
  onClose,
}) => {
  if (!paper) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 backdrop-blur-sm p-4 animate-in fade-in duration-150">
      <div className="w-full max-w-3xl bg-surface border border-border-subtle rounded-2xl shadow-2xl overflow-hidden flex flex-col max-h-[90vh]">
        {/* Modal Header */}
        <div className="px-6 py-4 bg-surface-elevated/80 border-b border-border-subtle flex items-start justify-between gap-4">
          <div className="space-y-1.5">
            <div className="flex flex-wrap items-center gap-2">
              <span className="px-2 py-0.5 rounded bg-accent-blue/15 text-accent-blue border border-accent-blue/30 font-mono text-xs font-bold">
                #{paper.finalRank}
              </span>
              <span className="font-mono text-xs font-bold text-accent-teal">
                arXiv:{paper.arxivId}
              </span>
              <span className="px-2 py-0.5 rounded bg-canvas border border-border-subtle text-text-secondary font-mono text-[10px]">
                {paper.primaryCategory}
              </span>
              {paper.ingestedAtUtc && (
                <span className="text-[11px] text-text-muted font-mono">
                  Indexed: {new Date(paper.ingestedAtUtc).toLocaleDateString()}
                </span>
              )}
            </div>
            <h2 className="text-lg font-bold text-text-primary leading-snug">
              {paper.title}
            </h2>
          </div>

          <button
            type="button"
            onClick={onClose}
            className="p-1.5 rounded-lg text-text-muted hover:text-text-primary hover:bg-surface transition-colors"
            aria-label="Close modal"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Modal Body */}
        <div className="p-6 overflow-y-auto space-y-5 text-xs">
          {/* Full Abstract */}
          <div className="space-y-2">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-text-muted flex items-center gap-1.5">
              <FileText className="w-3.5 h-3.5 text-accent-blue" />
              <span>Abstract</span>
            </div>
            <div className="p-4 rounded-xl bg-canvas/60 border border-border-subtle/70 text-text-secondary leading-relaxed text-[13px]">
              {paper.abstractText || 'No abstract text stored for this paper.'}
            </div>
          </div>

          {/* Multi-Vector Score & Rank Breakdown */}
          {/* <div className="space-y-2">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-text-muted flex items-center gap-1.5">
              <Sparkles className="w-3.5 h-3.5 text-accent-purple" />
              <span>Multi-Vector Retrieval &amp; Reranking Telemetry</span>
            </div>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 font-mono">
              <div className="p-3 rounded-lg bg-surface-elevated/50 border border-border-subtle/70">
                <div className="text-[10px] text-text-muted">Dense Abstract Rank</div>
                <div className="text-sm font-bold text-text-primary mt-0.5">
                  {paper.denseAbstractRank !== null ? `#${paper.denseAbstractRank}` : '—'}
                </div>
              </div>
              <div className="p-3 rounded-lg bg-surface-elevated/50 border border-border-subtle/70">
                <div className="text-[10px] text-text-muted">Dense Method Rank</div>
                <div className="text-sm font-bold text-text-primary mt-0.5">
                  {paper.denseMethodRank !== null ? `#${paper.denseMethodRank}` : '—'}
                </div>
              </div>
              <div className="p-3 rounded-lg bg-surface-elevated/50 border border-border-subtle/70">
                <div className="text-[10px] text-text-muted">Sparse BM25 Rank</div>
                <div className="text-sm font-bold text-text-primary mt-0.5">
                  {paper.sparseRank !== null ? `#${paper.sparseRank}` : '—'}
                </div>
              </div>
              <div className="p-3 rounded-lg bg-surface-elevated/50 border border-border-subtle/70">
                <div className="text-[10px] text-text-muted">Cosine Similarity</div>
                <div className="text-sm font-bold text-accent-green mt-0.5">
                  {paper.similarityScore !== null
                    ? `${(paper.similarityScore * 100).toFixed(1)}%`
                    : '—'}
                </div>
              </div>
              <div className="p-3 rounded-lg bg-surface-elevated/50 border border-border-subtle/70">
                <div className="text-[10px] text-text-muted">Weighted RRF Score</div>
                <div className="text-sm font-bold text-accent-blue mt-0.5 tabular-nums">
                  {paper.denseRrfScore.toFixed(4)}
                </div>
              </div>
              <div className="p-3 rounded-lg bg-surface-elevated/50 border border-border-subtle/70">
                <div className="text-[10px] text-text-muted">Sparse Score</div>
                <div className="text-sm font-bold text-text-primary mt-0.5 tabular-nums">
                  {paper.sparseScore.toFixed(4)}
                </div>
              </div>
              <div className="p-3 rounded-lg bg-surface-elevated/50 border border-border-subtle/70">
                <div className="text-[10px] text-text-muted">Cross-Encoder Score</div>
                <div className="text-sm font-bold text-accent-purple mt-0.5 tabular-nums">
                  {paper.crossEncoderScore.toFixed(3)}
                </div>
              </div>
              <div className="p-3 rounded-lg bg-surface-elevated/50 border border-border-subtle/70">
                <div className="text-[10px] text-text-muted flex items-center gap-1">
                  <Database className="w-3 h-3 text-accent-teal" />
                  <span>Indexed Chunks</span>
                </div>
                <div className="text-sm font-bold text-text-primary mt-0.5 tabular-nums">
                  {paper.chunkCount}
                </div>
              </div>
            </div>
          </div> */}
        </div>

        {/* Modal Footer */}
        <div className="px-6 py-4 bg-surface-elevated/60 border-t border-border-subtle flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2 text-xs text-text-muted font-mono">
            <Layers className="w-3.5 h-3.5 text-accent-teal" />
            <span>PostgreSQL pgvector • SPECTER2 768-dim</span>
          </div>

          <div className="flex items-center gap-2.5">
            <a
              href={`https://arxiv.org/abs/${paper.arxivId}`}
              target="_blank"
              rel="noopener noreferrer"
              className="px-3.5 py-2 rounded-lg bg-surface hover:bg-surface-elevated border border-border-subtle text-text-primary text-xs font-semibold inline-flex items-center gap-1.5 transition-colors"
            >
              <ExternalLink className="w-3.5 h-3.5 text-accent-teal" />
              <span>arXiv Abstract</span>
            </a>
            <a
              href={`/api/v1/search/papers/${encodeURIComponent(paper.arxivId)}/pdf`}
              target="_blank"
              rel="noopener noreferrer"
              className="px-3.5 py-2 rounded-lg bg-accent-blue hover:bg-accent-blue/90 text-white text-xs font-semibold inline-flex items-center gap-1.5 transition-colors"
            >
              <ExternalLink className="w-3.5 h-3.5" />
              <span>Download PDF (MinIO)</span>
            </a>
          </div>
        </div>
      </div>
    </div>
  );
};
