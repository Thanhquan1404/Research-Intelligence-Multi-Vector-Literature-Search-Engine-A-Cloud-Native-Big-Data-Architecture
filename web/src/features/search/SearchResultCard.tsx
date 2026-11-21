import React from 'react';
import { SearchResultItem } from '../../types/search.types';
import { Badge } from '../../components/ui/Badge';
import { FileText, Download, Code2, Calendar, User, ExternalLink } from 'lucide-react';
import { formatBytes } from '../../utils/formatBytes';

export interface SearchResultCardProps {
  item: SearchResultItem;
  rankIndex: number;
  onSelectPaper: (item: SearchResultItem) => void;
  onDownloadPdf: (item: SearchResultItem) => void;
}

export const SearchResultCard: React.FC<SearchResultCardProps> = ({
  item,
  rankIndex,
  onSelectPaper,
  onDownloadPdf,
}) => {
  const matchPct = (item.similarityScore * 100).toFixed(1);

  return (
    <div className="w-full rounded-xl bg-[#111C2E]/80 border border-border-subtle/80 hover:border-accent-blue/60 p-5 backdrop-blur-md shadow-md transition-all duration-200 space-y-3.5 group">
      {/* Top Header: Rank, Match Score Badge, and IMRaD Section Match */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <span className="w-6 h-6 rounded-md bg-accent-blue/15 border border-accent-blue/30 text-accent-blue font-mono font-bold text-xs flex items-center justify-center flex-shrink-0">
            #{rankIndex}
          </span>
          <span className="text-xs font-mono font-bold text-cyan-400 bg-cyan-500/10 px-2 py-0.5 rounded border border-cyan-500/20">
            arXiv:{item.arxivId}
          </span>
          <span className="text-xs font-mono text-text-muted">
            [{item.primaryCategory}]
          </span>
        </div>

        <div className="flex items-center gap-2">
          {/* IMRaD Section Matched Badge */}
          <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-accent-purple/15 text-accent-purple border border-accent-purple/30 font-semibold">
            Section: {item.imradSectionMatched}
          </span>

          {/* Match Score */}
          <Badge variant="normal" size="sm">
            {matchPct}% Match
          </Badge>
        </div>
      </div>

      {/* Title */}
      <h3
        onClick={() => onSelectPaper(item)}
        className="text-base font-bold text-[#F1F5F9] group-hover:text-cyan-400 cursor-pointer transition-colors leading-snug"
      >
        {item.title}
      </h3>

      {/* Authors & Publication Date */}
      <div className="flex flex-wrap items-center gap-4 text-xs text-text-muted font-mono">
        <div className="flex items-center gap-1.5">
          <User className="w-3.5 h-3.5 text-text-secondary" />
          <span className="text-text-secondary truncate max-w-sm">
            {item.authors.slice(0, 3).join(', ')}
            {item.authors.length > 3 ? ` +${item.authors.length - 3} more` : ''}
          </span>
        </div>
        <div className="flex items-center gap-1.5">
          <Calendar className="w-3.5 h-3.5 text-text-secondary" />
          <span>{item.publishedDate}</span>
        </div>
      </div>

      {/* Matched Snippet Box */}
      <div className="p-3 rounded-lg bg-black/30 border border-border-subtle/50 text-xs text-text-secondary leading-relaxed font-sans">
        <div className="text-[10px] font-mono font-bold uppercase tracking-wider text-cyan-400/90 mb-1 flex items-center gap-1">
          <FileText className="w-3 h-3 inline" />
          <span>Relevant Matched Passage ({item.imradSectionMatched})</span>
        </div>
        <p className="italic text-text-primary/90">
          "{item.matchedSnippet}"
        </p>
      </div>

      {/* Bottom Footer: Ranks & Quick Action Buttons */}
      <div className="flex flex-wrap items-center justify-between gap-3 pt-2 border-t border-border-subtle/50 text-xs font-mono">
        {/* Retrieval Ranks Breakdown */}
        <div className="flex items-center gap-3 text-[11px] text-text-muted">
          <span>
            Dense Rank: <strong className="text-cyan-400">#{item.denseRank}</strong>
          </span>
          <span>•</span>
          <span>
            Sparse Rank: <strong className="text-accent-teal">#{item.sparseRank}</strong>
          </span>
          <span>•</span>
          <span>
            RRF Score: <strong className="text-accent-amber">{item.rrfScore.toFixed(3)}</strong>
          </span>
        </div>

        {/* Action Buttons */}
        <div className="flex items-center gap-2">
          {/* Download PDF Button */}
          <button
            type="button"
            onClick={() => onDownloadPdf(item)}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-surface-elevated border border-border-subtle hover:border-cyan-400 text-text-primary text-xs font-semibold transition-all hover:bg-surface-elevated/80 cursor-pointer"
            title={`Download raw PDF from MinIO (${formatBytes(item.pdfSizeBytes)})`}
          >
            <Download className="w-3.5 h-3.5 text-cyan-400" />
            <span>PDF ({formatBytes(item.pdfSizeBytes)})</span>
          </button>

          {/* Inspect Details / Structured Parquet Button */}
          <button
            type="button"
            onClick={() => onSelectPaper(item)}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-accent-blue/15 border border-accent-blue/40 text-accent-blue hover:bg-accent-blue/25 text-xs font-semibold transition-all cursor-pointer"
          >
            <Code2 className="w-3.5 h-3.5" />
            <span>Inspect JSON</span>
            <ExternalLink className="w-3 h-3 ml-0.5" />
          </button>
        </div>
      </div>
    </div>
  );
};
