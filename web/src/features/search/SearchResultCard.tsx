import React from 'react';
import { ExternalLink, Layers, Sparkles, Database } from 'lucide-react';
import { SearchResultItem } from '../../types/search.types';

interface SearchResultCardProps {
  item: SearchResultItem;
  onInspect: (item: SearchResultItem) => void;
}

export const SearchResultCard: React.FC<SearchResultCardProps> = ({
  item,
  onInspect,
}) => {
  const matchBadge =
    item.similarityScore !== null
      ? `${(item.similarityScore * 100).toFixed(1)}% Match`
      : 'Sparse Match';

  return (
    <div
      onClick={() => onInspect(item)}
      className="group p-5 rounded-xl bg-surface/80 hover:bg-surface-elevated/90 border border-border-subtle hover:border-accent-blue/50 transition-all cursor-pointer shadow-sm hover:shadow-md space-y-3"
    >
      {/* Top Row: Rank, arXiv ID, Category, Cosine Similarity */}
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <span className="px-2 py-0.5 rounded bg-accent-blue/15 text-accent-blue border border-accent-blue/30 font-mono text-xs font-bold tabular-nums">
            #{item.finalRank}
          </span>
          <span className="font-mono text-xs font-semibold text-accent-teal">
            arXiv:{item.arxivId}
          </span>
          <span className="px-2 py-0.5 rounded bg-surface-elevated border border-border-subtle text-text-secondary font-mono text-[10px]">
            {item.primaryCategory}
          </span>
        </div>

        {/* <span
          className={`px-2.5 py-0.5 rounded-full text-[11px] font-mono font-bold border ${
            item.similarityScore !== null
              ? 'bg-accent-green/15 text-accent-green border-accent-green/30'
              : 'bg-accent-blue/15 text-accent-blue border-accent-blue/30'
          }`}
        >
          {matchBadge}
        </span> */}
      </div>

      {/* Title */}
      <h3 className="text-base font-bold text-text-primary group-hover:text-accent-blue transition-colors leading-snug">
        {item.title}
      </h3>

      {/* Abstract Snippet */}
      {item.abstractSnippet && (
        <p className="text-xs text-text-secondary leading-relaxed line-clamp-3">
          {item.abstractSnippet}
        </p>
      )}

      {/* Footer: Multi-Vector Ranks, Scores, Chunks & External arXiv PDF */}
      <div className="flex flex-wrap items-center justify-between gap-3 pt-2 border-t border-border-subtle/60 text-[11px] font-mono text-text-muted">
        <div className="flex flex-wrap items-center gap-4">
          <span className="flex items-center gap-1">
            <Layers className="w-3.5 h-3.5 text-accent-blue" />
            Abs:{' '}
            <strong className="text-text-primary">
              {item.denseAbstractRank !== null ? `#${item.denseAbstractRank}` : '—'}
            </strong>
            {' / '}Meth:{' '}
            <strong className="text-text-primary">
              {item.denseMethodRank !== null ? `#${item.denseMethodRank}` : '—'}
            </strong>
          </span>

          {/* <span>
            Sparse:{' '}
            <strong className="text-text-primary">
              {item.sparseRank !== null ? `#${item.sparseRank}` : '—'}
            </strong>
          </span> */}

          {/* <span className="flex items-center gap-1">
            <Sparkles className="w-3.5 h-3.5 text-accent-purple" />
            RRF: <strong className="text-text-primary tabular-nums">{item.denseRrfScore.toFixed(4)}</strong>
          </span>

          <span>
            CE: <strong className="text-text-primary tabular-nums">{item.crossEncoderScore.toFixed(3)}</strong>
          </span>

          <span className="flex items-center gap-1">
            <Database className="w-3.5 h-3.5 text-accent-teal" />
            <strong className="text-text-primary tabular-nums">{item.chunkCount}</strong> chunks
          </span> */}
        </div>

        <a
          href={`/api/v1/search/papers/${encodeURIComponent(item.arxivId)}/pdf`}
          target="_blank"
          rel="noopener noreferrer"
          onClick={(e) => e.stopPropagation()}
          className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-surface-elevated hover:bg-accent-blue/20 border border-border-subtle hover:border-accent-blue/40 text-text-primary text-[11px] font-semibold transition-colors"
        >
          <ExternalLink className="w-3 h-3 text-accent-blue" />
          <span>MinIO PDF</span>
        </a>
      </div>
    </div>
  );
};
