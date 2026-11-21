import React, { useState } from 'react';
import { SearchMode, SearchAcrossSource, SearchResultItem } from '../types/search.types';
import {
  mockSearchAcrossSources,
  mockPipelineTelemetrySummary,
  mockSearchResults,
  popularSearchQueries,
} from '../mock/mockSearchData';
import { SearchHeroHeader } from '../features/search/SearchHeroHeader';
import { SearchInputCapsule } from '../features/search/SearchInputCapsule';
import { SearchModePills } from '../features/search/SearchModePills';
import { SearchAcrossMatrix } from '../features/search/SearchAcrossMatrix';
import { SearchPipelineTelemetry } from '../features/search/SearchPipelineTelemetry';
import { SearchResultCard } from '../features/search/SearchResultCard';
import { PaperDetailModal } from '../features/search/PaperDetailModal';
import { Sparkles, RotateCcw, CheckCircle2 } from 'lucide-react';

export const SearchEnginePage: React.FC = () => {
  const [query, setQuery] = useState('');
  const [activeMode, setActiveMode] = useState<SearchMode>('popular');
  const [sources, setSources] = useState<SearchAcrossSource[]>(mockSearchAcrossSources);
  const [isSearching, setIsSearching] = useState(false);
  const [hasSearched, setHasSearched] = useState(false);
  const [results, setResults] = useState<SearchResultItem[]>([]);
  const [selectedPaper, setSelectedPaper] = useState<SearchResultItem | null>(null);
  const [downloadToast, setDownloadToast] = useState<string | null>(null);

  // Toggle active data source in the "Search Across" card
  const handleToggleSource = (id: string) => {
    setSources((prev) =>
      prev.map((src) => (src.id === id ? { ...src, active: !src.active } : src))
    );
  };

  // Execute Search Simulation
  const handleExecuteSearch = (customQuery?: string) => {
    const q = (customQuery ?? query).trim();
    if (!q) return;

    if (customQuery) {
      setQuery(customQuery);
    }

    setIsSearching(true);
    setHasSearched(true);

    // Simulate multi-vector retrieval delay
    setTimeout(() => {
      // Filter or rank based on query term
      const lower = q.toLowerCase();
      const filtered = mockSearchResults.filter(
        (p) =>
          p.title.toLowerCase().includes(lower) ||
          p.abstract.toLowerCase().includes(lower) ||
          p.matchedSnippet.toLowerCase().includes(lower) ||
          lower.includes('transformer') ||
          lower.includes('vector') ||
          lower.includes('search') ||
          lower.includes('specter')
      );

      setResults(filtered.length > 0 ? filtered : mockSearchResults);
      setIsSearching(false);
    }, 450);
  };

  // Handle clicking a popular mode pill or popular search tag
  const handleSelectMode = (mode: SearchMode) => {
    setActiveMode(mode);
    if (mode === 'popular') {
      // Auto-trigger the first popular query if query is empty
      const sample = popularSearchQueries[0];
      setQuery(sample);
      handleExecuteSearch(sample);
    }
  };

  // Reset to initial hero view
  const handleResetSearch = () => {
    setQuery('');
    setHasSearched(false);
    setResults([]);
  };

  // Download PDF Action
  const handleDownloadPdf = (item: SearchResultItem) => {
    setDownloadToast(`Initiating MinIO stream for ${item.pdfMinioKey}...`);
    setTimeout(() => {
      setDownloadToast(`Successfully downloaded arXiv:${item.arxivId} from raw-arxiv-pdfs!`);
      setTimeout(() => setDownloadToast(null), 3500);
    }, 1200);
  };

  return (
    <div className="relative min-h-[calc(100vh-4rem)] p-6 md:p-10 flex flex-col justify-start overflow-hidden">
      {/* Ambient Neon Cyan/Blue Mesh Aura in Background */}
      <div className="absolute top-0 left-1/2 -translate-x-1/2 w-[1000px] h-[550px] bg-[radial-gradient(ellipse_70%_50%_at_50%_0%,rgba(6,182,212,0.14),rgba(59,130,246,0.08),transparent_70%)] pointer-events-none" />

      {/* Download Notification Toast */}
      {downloadToast && (
        <div className="fixed bottom-6 right-6 z-50 flex items-center gap-2.5 px-4 py-3 rounded-xl bg-[#111C2E] border border-cyan-400 text-cyan-300 shadow-2xl shadow-cyan-500/20 text-xs font-mono font-medium animate-bounce">
          <CheckCircle2 className="w-4 h-4 text-accent-green" />
          <span>{downloadToast}</span>
        </div>
      )}

      {/* Main Container */}
      <div className="relative z-10 w-full max-w-5xl mx-auto space-y-8">
        {/* ========================================================= */}
        {/* State A: Idle State (Matches ui-figures/search-page.png)    */}
        {/* ========================================================= */}
        {!hasSearched && (
          <div className="pt-8 md:pt-14 space-y-8 animate-fadeIn">
            {/* 1. Hero Header (Icon + Multi-Vector Search Gradient Title + Subtitle) */}
            <SearchHeroHeader />

            {/* 2. Capsule Search Input Bar */}
            <SearchInputCapsule
              query={query}
              onChangeQuery={setQuery}
              onExecuteSearch={() => handleExecuteSearch()}
              isSearching={isSearching}
            />

            {/* 3. Search Mode Selector Pills (Popular, Vector, Semantic, Hybrid) */}
            <SearchModePills
              activeMode={activeMode}
              onSelectMode={handleSelectMode}
            />

            {/* Popular Query Suggestion Chips */}
            <div className="flex flex-wrap items-center justify-center gap-2 text-xs font-mono text-text-muted select-none">
              <span className="flex items-center gap-1 text-cyan-400">
                <Sparkles className="w-3.5 h-3.5 inline" /> Suggestions:
              </span>
              {popularSearchQueries.slice(0, 3).map((pq) => (
                <button
                  key={pq}
                  type="button"
                  onClick={() => handleExecuteSearch(pq)}
                  className="px-2.5 py-1 rounded-md bg-surface-elevated/60 hover:bg-surface-elevated border border-border-subtle/70 hover:border-accent-blue/50 text-text-secondary hover:text-text-primary transition-colors cursor-pointer"
                >
                  "{pq}"
                </button>
              ))}
            </div>

            {/* 4. "Search Across" 4-Source Lakehouse Matrix Card + Cluster Status */}
            <div className="pt-4">
              <SearchAcrossMatrix
                sources={sources}
                onToggleSource={handleToggleSource}
                clusterReady={true}
              />
            </div>
          </div>
        )}

        {/* ========================================================= */}
        {/* State B: Executing / Results State                         */}
        {/* ========================================================= */}
        {hasSearched && (
          <div className="space-y-6 animate-fadeIn">
            {/* Top Compact Bar & Query Controls */}
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-2 border-b border-border-subtle/80">
              <div className="flex-1 max-w-2xl">
                <SearchInputCapsule
                  query={query}
                  onChangeQuery={setQuery}
                  onExecuteSearch={() => handleExecuteSearch()}
                  isSearching={isSearching}
                />
              </div>

              <div className="flex items-center gap-3 justify-end flex-shrink-0">
                <SearchModePills
                  activeMode={activeMode}
                  onSelectMode={handleSelectMode}
                />

                <button
                  type="button"
                  onClick={handleResetSearch}
                  title="Reset to Hero View"
                  className="p-2.5 rounded-full bg-surface-elevated border border-border-subtle hover:border-accent-blue text-text-secondary hover:text-text-primary transition-colors cursor-pointer"
                >
                  <RotateCcw className="w-4 h-4" />
                </button>
              </div>
            </div>

            {/* Pipeline Execution Telemetry Drawer */}
            <SearchPipelineTelemetry
              telemetry={mockPipelineTelemetrySummary}
              isExecuting={isSearching}
            />

            {/* Results Header */}
            <div className="flex items-center justify-between pt-2">
              <div className="text-xs font-mono text-text-muted">
                Showing <strong className="text-cyan-400">{results.length}</strong> Ranked Papers for query{' '}
                <span className="text-text-primary font-bold">"{query}"</span>
              </div>
              <div className="text-xs font-mono text-text-muted">
                Algorithm: <strong className="text-accent-teal">SPECTER2 + HNSW + BM25 + RRF (k=60) + Cross-Encoder</strong>
              </div>
            </div>

            {/* Results List */}
            <div className="space-y-4">
              {results.map((paper, idx) => (
                <SearchResultCard
                  key={paper.id}
                  item={paper}
                  rankIndex={idx + 1}
                  onSelectPaper={(p) => setSelectedPaper(p)}
                  onDownloadPdf={handleDownloadPdf}
                />
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Paper Inspection Modal */}
      <PaperDetailModal
        paper={selectedPaper}
        isOpen={Boolean(selectedPaper)}
        onClose={() => setSelectedPaper(null)}
        onDownloadPdf={handleDownloadPdf}
      />
    </div>
  );
};
