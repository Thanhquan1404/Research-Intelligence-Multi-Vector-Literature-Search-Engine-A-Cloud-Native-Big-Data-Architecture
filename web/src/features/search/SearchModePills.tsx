import React from 'react';
import { SearchMode } from '../../types/search.types';
import { Flame, GitFork, Brain, Layers } from 'lucide-react';

export interface SearchModePillsProps {
  activeMode: SearchMode;
  onSelectMode: (mode: SearchMode) => void;
}

interface ModeConfig {
  id: SearchMode;
  label: string;
  icon: React.ReactNode;
  description: string;
}

export const SearchModePills: React.FC<SearchModePillsProps> = ({
  activeMode,
  onSelectMode,
}) => {
  const modes: ModeConfig[] = [
    {
      id: 'popular',
      label: 'Popular',
      icon: <Flame className="w-3.5 h-3.5" />,
      description: 'Frequently searched topics & benchmarks',
    },
    {
      id: 'vector',
      label: 'Vector Search',
      icon: <GitFork className="w-3.5 h-3.5" />,
      description: 'Dense 768-dim SPECTER2 embedding search',
    },
    {
      id: 'semantic',
      label: 'Semantic Search',
      icon: <Brain className="w-3.5 h-3.5" />,
      description: 'Cross-Encoder deep neural reranker',
    },
    {
      id: 'hybrid',
      label: 'Hybrid Search',
      icon: <Layers className="w-3.5 h-3.5" />,
      description: 'Weighted RRF fusion (Dense HNSW + Sparse BM25)',
    },
  ];

  return (
    <div className="flex flex-wrap items-center justify-center gap-2.5 select-none">
      {modes.map((mode) => {
        const isSelected = activeMode === mode.id;

        return (
          <button
            key={mode.id}
            type="button"
            onClick={() => onSelectMode(mode.id)}
            title={mode.description}
            className={`flex items-center gap-2 px-4 py-2 rounded-full text-xs font-medium transition-all duration-150 cursor-pointer ${
              isSelected
                ? 'bg-accent-blue text-white shadow-lg shadow-blue-500/25 border border-accent-blue scale-105'
                : 'bg-[#111C2E]/80 border border-border-subtle hover:border-accent-blue/50 text-text-secondary hover:text-text-primary hover:bg-[#17263B]'
            }`}
          >
            <span className={isSelected ? 'text-white' : 'text-cyan-400'}>
              {mode.icon}
            </span>
            <span>{mode.label}</span>
          </button>
        );
      })}
    </div>
  );
};
