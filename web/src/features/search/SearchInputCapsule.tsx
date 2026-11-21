import React, { useRef } from 'react';
import { Search, SlidersHorizontal, ArrowRight, Loader2 } from 'lucide-react';

export interface SearchInputCapsuleProps {
  query: string;
  onChangeQuery: (val: string) => void;
  onExecuteSearch: () => void;
  isSearching?: boolean;
  placeholder?: string;
  onToggleFilterDrawer?: () => void;
  isFiltersActive?: boolean;
}

export const SearchInputCapsule: React.FC<SearchInputCapsuleProps> = ({
  query,
  onChangeQuery,
  onExecuteSearch,
  isSearching = false,
  placeholder = 'Ask anything... (e.g. "Find documents about vector database")',
  onToggleFilterDrawer,
  isFiltersActive = false,
}) => {
  const inputRef = useRef<HTMLInputElement>(null);

  const handleKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Enter' && !isSearching) {
      e.preventDefault();
      onExecuteSearch();
    }
  };

  return (
    <div className="w-full max-w-3xl relative mx-auto">
      {/* Ambient Electric-Blue Glow Rim */}
      <div className="absolute -inset-1 bg-gradient-to-r from-accent-blue/30 via-cyan-500/20 to-accent-teal/30 rounded-full blur-md opacity-60 pointer-events-none transition duration-300" />

      {/* Main Rounded Capsule Container */}
      <div className="relative flex items-center gap-3 bg-[#111C2E]/95 border border-accent-blue/50 focus-within:border-cyan-400 focus-within:ring-2 focus-within:ring-cyan-500/30 rounded-full py-2 pl-5 pr-2.5 shadow-2xl backdrop-blur-md transition-all duration-200">
        {/* Left Search Prefix Icon */}
        <Search className="w-5 h-5 text-text-muted flex-shrink-0" />

        {/* Text Input */}
        <input
          ref={inputRef}
          type="text"
          value={query}
          onChange={(e) => onChangeQuery(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder={placeholder}
          disabled={isSearching}
          className="w-full bg-transparent text-sm text-[#F1F5F9] placeholder:text-text-muted/70 focus:outline-none font-normal"
        />

        {/* Right Query Tuning Sliders Icon Button */}
        {onToggleFilterDrawer && (
          <button
            type="button"
            onClick={onToggleFilterDrawer}
            title="Query Tuning & Filters"
            className={`p-2 rounded-full transition-colors flex-shrink-0 cursor-pointer ${
              isFiltersActive
                ? 'text-cyan-400 bg-cyan-500/10'
                : 'text-text-muted hover:text-text-primary hover:bg-surface-elevated'
            }`}
          >
            <SlidersHorizontal className="w-4 h-4" />
          </button>
        )}

        {/* Vibrant Gradient "Search >" Pill Button */}
        <button
          type="button"
          onClick={onExecuteSearch}
          disabled={isSearching || !query.trim()}
          className="flex-shrink-0 flex items-center gap-1.5 px-6 py-2.5 rounded-full bg-gradient-to-r from-accent-blue to-cyan-500 hover:from-blue-600 hover:to-cyan-400 text-white font-semibold text-xs md:text-sm shadow-md shadow-blue-500/30 hover:shadow-cyan-500/40 active:scale-95 transition-all duration-150 disabled:opacity-40 disabled:pointer-events-none cursor-pointer"
        >
          {isSearching ? (
            <>
              <Loader2 className="w-4 h-4 animate-spin text-white" />
              <span>Searching...</span>
            </>
          ) : (
            <>
              <span>Search</span>
              <ArrowRight className="w-4 h-4 text-white" />
            </>
          )}
        </button>
      </div>
    </div>
  );
};
