import React from 'react';
import { Search } from 'lucide-react';

export const SearchHeroHeader: React.FC = () => {
  return (
    <div className="flex flex-col items-center text-center space-y-4 select-none">
      {/* Illuminated Glassmorphic Squircle App Icon */}
      <div className="relative group">
        {/* Ambient Radial Glow Aura */}
        <div className="absolute -inset-2 bg-gradient-to-tr from-accent-blue/30 via-cyan-500/30 to-accent-teal/20 rounded-3xl blur-xl opacity-75 group-hover:opacity-100 transition duration-500" />

        {/* Outer Squircle Container */}
        <div className="relative w-20 h-20 rounded-2xl bg-[#111C2E]/90 border border-accent-blue/50 shadow-[0_0_35px_rgba(59,130,246,0.35)] backdrop-blur-md flex items-center justify-center transform transition duration-300 group-hover:scale-105">
          {/* Inner Glowing Gradient Ring */}
          <div className="w-14 h-14 rounded-xl bg-gradient-to-br from-accent-blue/30 to-cyan-500/10 border border-accent-blue/40 flex items-center justify-center">
            <Search className="w-7 h-7 text-cyan-400 drop-shadow-[0_0_12px_rgba(6,182,212,0.8)]" />
          </div>
        </div>
      </div>

      {/* Main Heading: "Multi-Vector Search" */}
      <h1 className="text-4xl md:text-5xl font-extrabold tracking-tight">
        <span className="text-[#F1F5F9]">Multi-Vector </span>
        <span className="bg-gradient-to-r from-cyan-400 via-accent-blue to-accent-teal bg-clip-text text-transparent drop-shadow-[0_0_25px_rgba(6,182,212,0.3)]">
          Search
        </span>
      </h1>

      {/* Subtitle */}
      <p className="text-sm md:text-base text-text-secondary max-w-lg font-normal leading-relaxed">
        Search across multiple data sources with AI-powered intelligence
      </p>
    </div>
  );
};
