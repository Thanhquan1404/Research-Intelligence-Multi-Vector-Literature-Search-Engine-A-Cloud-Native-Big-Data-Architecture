import React from 'react';
import { SearchResultItem } from '../../types/search.types';
import { Modal } from '../../components/ui/Modal';
import { Badge } from '../../components/ui/Badge';
import { Download, Database, Layers, Cpu, ShieldCheck } from 'lucide-react';
import { formatBytes } from '../../utils/formatBytes';

export interface PaperDetailModalProps {
  paper: SearchResultItem | null;
  isOpen: boolean;
  onClose: () => void;
  onDownloadPdf: (paper: SearchResultItem) => void;
}

export const PaperDetailModal: React.FC<PaperDetailModalProps> = ({
  paper,
  isOpen,
  onClose,
  onDownloadPdf,
}) => {
  if (!paper) return null;

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={`arXiv:${paper.arxivId} — Structured Paper Inspection`}
      maxWidth="xl"
    >
      <div className="space-y-5 text-sm">
        {/* Paper Header */}
        <div className="space-y-2">
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-xs font-mono font-bold text-cyan-400 bg-cyan-500/10 px-2 py-0.5 rounded border border-cyan-500/20">
              arXiv:{paper.arxivId}
            </span>
            <span className="text-xs font-mono text-text-muted">
              [{paper.primaryCategory}]
            </span>
            <Badge variant="normal" size="sm">
              {(paper.similarityScore * 100).toFixed(1)}% Relevance Match
            </Badge>
            <span className="text-xs font-mono px-2 py-0.5 rounded bg-accent-purple/15 text-accent-purple border border-accent-purple/30">
              Matched in {paper.imradSectionMatched}
            </span>
          </div>

          <h2 className="text-lg font-bold text-[#F1F5F9] leading-snug">
            {paper.title}
          </h2>

          <div className="text-xs text-text-muted font-mono">
            <strong>Authors:</strong> {paper.authors.join(', ')} • <strong>Published:</strong> {paper.publishedDate}
          </div>
        </div>

        {/* Abstract */}
        <div className="p-3.5 rounded-lg bg-surface-elevated/50 border border-border-subtle/80 space-y-1.5">
          <div className="text-xs font-bold text-text-primary uppercase tracking-wider font-mono">
            Abstract
          </div>
          <p className="text-xs text-text-secondary leading-relaxed">
            {paper.abstract}
          </p>
        </div>

        {/* Retrieval & Scoring Mechanics */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
          <div className="p-2.5 rounded-lg bg-black/30 border border-border-subtle/60 text-center space-y-1">
            <div className="flex items-center justify-center gap-1 text-[11px] font-bold text-cyan-400">
              <Cpu className="w-3.5 h-3.5" />
              <span>Dense Rank</span>
            </div>
            <div className="text-base font-bold font-mono text-text-primary">
              #{paper.denseRank}
            </div>
          </div>

          <div className="p-2.5 rounded-lg bg-black/30 border border-border-subtle/60 text-center space-y-1">
            <div className="flex items-center justify-center gap-1 text-[11px] font-bold text-accent-teal">
              <Database className="w-3.5 h-3.5" />
              <span>Sparse Rank</span>
            </div>
            <div className="text-base font-bold font-mono text-text-primary">
              #{paper.sparseRank}
            </div>
          </div>

          <div className="p-2.5 rounded-lg bg-black/30 border border-border-subtle/60 text-center space-y-1">
            <div className="flex items-center justify-center gap-1 text-[11px] font-bold text-accent-amber">
              <Layers className="w-3.5 h-3.5" />
              <span>RRF Score</span>
            </div>
            <div className="text-base font-bold font-mono text-accent-amber">
              {paper.rrfScore.toFixed(3)}
            </div>
          </div>

          <div className="p-2.5 rounded-lg bg-black/30 border border-border-subtle/60 text-center space-y-1">
            <div className="flex items-center justify-center gap-1 text-[11px] font-bold text-accent-green">
              <ShieldCheck className="w-3.5 h-3.5" />
              <span>Cross-Encoder</span>
            </div>
            <div className="text-base font-bold font-mono text-accent-green">
              {paper.crossEncoderScore.toFixed(3)}
            </div>
          </div>
        </div>

        {/* Lakehouse Storage Pointers */}
        <div className="p-3.5 rounded-lg bg-black/40 border border-border-subtle space-y-2 text-xs font-mono">
          <div className="text-[11px] font-bold uppercase tracking-wider text-text-primary">
            Lakehouse Storage Pointers
          </div>
          <div className="space-y-1 text-text-muted">
            <div className="flex items-center justify-between">
              <span>MinIO Raw PDF Key:</span>
              <span className="text-cyan-400 select-all">{paper.pdfMinioKey}</span>
            </div>
            <div className="flex items-center justify-between">
              <span>Structured Parquet:</span>
              <span className="text-accent-teal select-all">{paper.structuredParquetKey}</span>
            </div>
            <div className="flex items-center justify-between">
              <span>Total Extracted Chunks:</span>
              <span className="text-text-primary">{paper.chunkCount} chunks</span>
            </div>
          </div>
        </div>

        {/* Modal Actions */}
        <div className="flex items-center justify-end gap-3 pt-3 border-t border-border-subtle">
          <button
            type="button"
            onClick={onClose}
            className="px-4 py-2 rounded-lg bg-surface-elevated hover:bg-surface border border-border-subtle text-text-secondary hover:text-text-primary text-xs font-semibold cursor-pointer"
          >
            Close
          </button>
          <button
            type="button"
            onClick={() => onDownloadPdf(paper)}
            className="flex items-center gap-2 px-4 py-2 rounded-lg bg-accent-blue hover:bg-blue-600 text-white text-xs font-semibold shadow-md shadow-blue-500/20 cursor-pointer"
          >
            <Download className="w-3.5 h-3.5" />
            <span>Download PDF ({formatBytes(paper.pdfSizeBytes)})</span>
          </button>
        </div>
      </div>
    </Modal>
  );
};
