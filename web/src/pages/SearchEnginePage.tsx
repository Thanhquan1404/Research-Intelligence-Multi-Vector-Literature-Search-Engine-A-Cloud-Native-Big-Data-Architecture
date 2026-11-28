import React, { useMemo, useState } from 'react';
import { AlertCircle, AlertTriangle, Search } from 'lucide-react';
import { useNodeHealthContext } from '../contexts/NodeHealthContext';
import { searchApiClient } from '../api/searchApiClient';
import {
  MultiVectorSearchResponse,
  SearchResultItem,
  SearchServiceStatusItem,
} from '../types/search.types';
import { ConnectionStatusBadge } from '../components/ui/ConnectionStatusBadge';
import { SearchHeroHeader } from '../features/search/SearchHeroHeader';
import { SearchInputCapsule } from '../features/search/SearchInputCapsule';
import { SearchAcrossMatrix } from '../features/search/SearchAcrossMatrix';
import { SearchResultCard } from '../features/search/SearchResultCard';
import { PaperDetailModal } from '../features/search/PaperDetailModal';

export const SearchEnginePage: React.FC = () => {
  const { nodes, isInitialLoading: isHealthLoading, isApiConnected, errorMessage: healthError } =
    useNodeHealthContext();

  const [query, setQuery] = useState<string>('');
  const [hasSearched, setHasSearched] = useState<boolean>(false);
  const [isSearching, setIsSearching] = useState<boolean>(false);
  const [searchError, setSearchError] = useState<string | null>(null);
  const [searchResponse, setSearchResponse] = useState<MultiVectorSearchResponse | null>(null);
  const [selectedPaper, setSelectedPaper] = useState<SearchResultItem | null>(null);

  const searchServices = useMemo<SearchServiceStatusItem[]>(() => {
    const nodeA = nodes.find((n) => n.id === 'node-a');
    const nodeB = nodes.find((n) => n.id === 'node-b');
    const nodeC = nodes.find((n) => n.id === 'node-c');

    const findService = (
      node: typeof nodeA,
      matcher: (name: string) => boolean
    ): { status: 'UP' | 'DOWN' | 'UNKNOWN'; latencyMs: number | null } => {
      if (!node) return { status: 'UNKNOWN', latencyMs: null };
      const svc = node.services.find((s) => matcher(s.name.toLowerCase()));
      if (!svc) return { status: 'UNKNOWN', latencyMs: null };
      return {
        status: svc.status === 'UP' ? 'UP' : 'DOWN',
        latencyMs: svc.latencyMs ?? null,
      };
    };

    const fastapi = findService(nodeA, (n) => n.includes('fastapi'));
    const pgvector = findService(nodeB, (n) => n.includes('postgres') || n.includes('pgbouncer'));
    const minio = findService(nodeB, (n) => n.includes('minio'));
    const specter2 = findService(nodeC, (n) => n.includes('specter2'));

    return [
      {
        id: 'fastapi',
        name: 'FastAPI Search',
        nodeLabel: 'Node A (macOS M3)',
        status: fastapi.status,
        latencyMs: fastapi.latencyMs,
        critical: true,
      },
      {
        id: 'pgvector',
        name: 'PostgreSQL pgvector',
        nodeLabel: 'Node B (Ubuntu VM)',
        status: pgvector.status,
        latencyMs: pgvector.latencyMs,
        critical: true,
      },
      {
        id: 'minio',
        name: 'MinIO S3 Lake',
        nodeLabel: 'Node B (Ubuntu VM)',
        status: minio.status,
        latencyMs: minio.latencyMs,
        critical: false,
      },
      {
        id: 'specter2',
        name: 'SPECTER2 GPU',
        nodeLabel: 'Node C (Windows GPU)',
        status: specter2.status,
        latencyMs: specter2.latencyMs,
        critical: true,
      },
    ];
  }, [nodes]);

  const criticalDownServices = searchServices.filter(
    (s) => s.critical && s.status !== 'UP'
  );
  const clusterReady = isApiConnected && criticalDownServices.length === 0;

  const handleExecuteSearch = async (searchQueryText?: string) => {
    const q = (searchQueryText !== undefined ? searchQueryText : query).trim();
    if (q.length < 3) {
      setSearchError('Please enter at least 3 characters to search.');
      return;
    }
    if (!clusterReady) {
      const downNames = criticalDownServices.map((s) => s.name).join(', ');
      setSearchError(
        !isApiConnected
          ? 'Search blocked: Backend API is not connected.'
          : `Search blocked: Required service(s) unavailable (${downNames}).`
      );
      return;
    }

    setSearchError(null);
    setIsSearching(true);
    setHasSearched(true);

    try {
      const response = await searchApiClient.searchMultiVector(q, 10, false);
      setSearchResponse(response);
    } catch (err) {
      setSearchResponse(null);
      setSearchError(err instanceof Error ? err.message : 'Multi-vector search failed.');
    } finally {
      setIsSearching(false);
    }
  };

  const results = searchResponse?.results ?? [];

  return (
    <div className="min-h-[calc(100vh-8rem)] flex flex-col justify-between pb-8">
      {/* Top Bar: Standardized 2-State Connection Status */}
      <div className="flex items-center justify-end pb-2">
        <ConnectionStatusBadge isConnected={isApiConnected} />
      </div>

      {/* Fail-Closed Readiness Warning Banner */}
      {!isHealthLoading && !clusterReady && (
        <div className="max-w-4xl mx-auto w-full mb-4 p-3 rounded-xl bg-accent-amber/10 border border-accent-amber/40 text-accent-amber text-xs font-mono flex items-start gap-2.5">
          <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
          <div>
            <div className="font-bold">Search Pipeline Unavailable</div>
            <div className="text-text-secondary mt-0.5">
              {healthError ||
                `Critical search service(s) offline: ${criticalDownServices
                  .map((s) => s.name)
                  .join(', ')}.`}
            </div>
          </div>
        </div>
      )}

      {/* Search Error Notification */}
      {searchError && (
        <div className="max-w-4xl mx-auto w-full mb-4 p-3 rounded-xl bg-accent-red/10 border border-accent-red/40 text-accent-red text-xs font-mono flex items-center gap-2.5">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{searchError}</span>
        </div>
      )}

      {!hasSearched ? (
        /* IDLE STATE */
        <div className="flex-1 flex flex-col items-center justify-center py-6 space-y-6">
          <SearchHeroHeader />

          <div className="w-full">
            <SearchInputCapsule
              query={query}
              onChangeQuery={setQuery}
              onExecuteSearch={() => handleExecuteSearch()}
              isSearching={isSearching}
              placeholder="Search arXiv papers by concept, methodology, or equation..."
            />

            <SearchAcrossMatrix
              services={searchServices}
              clusterReady={clusterReady}
              isLoading={isHealthLoading}
              isApiConnected={isApiConnected}
            />
          </div>
        </div>
      ) : (
        /* RESULTS STATE */
        <div className="max-w-5xl mx-auto w-full space-y-6 pt-2">
          <div className="space-y-4 pb-4 border-b border-border-subtle/60">
            <SearchInputCapsule
              query={query}
              onChangeQuery={setQuery}
              onExecuteSearch={() => handleExecuteSearch()}
              isSearching={isSearching}
            />

            <SearchAcrossMatrix
              services={searchServices}
              clusterReady={clusterReady}
              isLoading={isHealthLoading}
              isApiConnected={isApiConnected}
            />
          </div>

          <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-text-secondary font-mono">
            <div>
              {isSearching ? (
                <span>Executing multi-vector retrieval &amp; Cross-Encoder reranking...</span>
              ) : (
                <span>
                  Showing <strong className="text-text-primary">{results.length}</strong> ranked
                  results for &ldquo;<strong className="text-accent-blue">{searchResponse?.query ?? query}</strong>&rdquo;
                  {searchResponse && (
                    <span className="text-text-muted">
                      {' '}
                      • {searchResponse.candidatesEvaluated} evaluated •{' '}
                      {(searchResponse.timingsMs.total_ms ?? 0).toFixed(1)} ms
                    </span>
                  )}
                </span>
              )}
            </div>

            <button
              type="button"
              onClick={() => {
                setHasSearched(false);
                setQuery('');
                setSearchResponse(null);
                setSearchError(null);
              }}
              className="text-text-muted hover:text-text-primary underline transition-colors"
            >
              Reset Search
            </button>
          </div>

          {!isSearching && results.length === 0 && !searchError ? (
            <div className="p-10 rounded-xl bg-surface/60 border border-border-subtle text-center space-y-2">
              <Search className="w-7 h-7 text-text-muted mx-auto" />
              <div className="text-sm font-semibold text-text-primary">No Matching Papers Found</div>
              <p className="text-xs text-text-muted">
                No indexed vectors in PostgreSQL pgvector matched your query.
              </p>
            </div>
          ) : (
            <div className="space-y-4">
              {results.map((paper) => (
                <SearchResultCard
                  key={paper.arxivId}
                  item={paper}
                  onInspect={(p) => setSelectedPaper(p)}
                />
              ))}
            </div>
          )}
        </div>
      )}

      <PaperDetailModal
        paper={selectedPaper}
        onClose={() => setSelectedPaper(null)}
      />
    </div>
  );
};

export default SearchEnginePage;
