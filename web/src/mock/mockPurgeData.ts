import { PurgeTierInfo, DryRunEstimate } from '../types/purge.types';

export const mockPurgeTiers: PurgeTierInfo[] = [
  {
    tier: 'raw_pdfs',
    title: 'Tier 1 — Raw PDF Binaries Only',
    scopeDescription: "Empties S3 bucket 'raw-arxiv-pdfs' and flushes local 'data/raw_responses/*.pdf'.",
    estimatedReclaimBytes: 14_680_000_000, // 14.68 GB
    itemCount: 3512,
    safetyLevel: 'SAFE',
    recommendationTag: 'Recommended for Storage Relief',
  },
  {
    tier: 'parquet',
    title: 'Tier 2 — Parquet Structured Lake Only',
    scopeDescription: "Empties S3 bucket 'arxiv-parquet-lake' containing compressed IMRaD tables.",
    estimatedReclaimBytes: 438_000_000, // 438 MB
    itemCount: 3512,
    safetyLevel: 'WARNING',
  },
  {
    tier: 'vectors',
    title: 'Tier 3 — PostgreSQL Vector Database Only',
    scopeDescription: 'Executes TRUNCATE TABLE arxiv_paper_chunks, arxiv_paper_embeddings CASCADE followed by VACUUM FULL.',
    estimatedReclaimBytes: 828_000_000, // 828 MB
    itemCount: 17560,
    safetyLevel: 'DESTRUCTIVE',
  },
  {
    tier: 'local_staging',
    title: 'Tier 4 — Local macOS Staging Caches',
    scopeDescription: "Clears local uncommitted files in 'data/arxiv_processing/' and rotated event logs.",
    estimatedReclaimBytes: 147_500_000, // 147.5 MB
    itemCount: 3512,
    safetyLevel: 'SAFE',
    recommendationTag: 'Safe Local Headroom Recovery',
  },
  {
    tier: 'all',
    title: 'Tier 5 — Nuclear Reset (All Components)',
    scopeDescription: 'Completely purges all S3 buckets, truncates all PostgreSQL tables, and cleans local caches back to pristine zero state.',
    estimatedReclaimBytes: 16_093_500_000, // ~16.1 GB
    itemCount: 28096,
    safetyLevel: 'NUCLEAR',
    recommendationTag: 'Destructive • Extreme Caution',
  },
];

export const mockDryRunEstimates: Record<string, DryRunEstimate> = {
  raw_pdfs: {
    tier: 'raw_pdfs',
    reclaimableBytes: 14_680_000_000,
    objectCount: 3512,
    headroomGainGb: 14.68,
    estimatedDurationMs: 1450,
    affectedComponents: [
      "MinIO S3 bucket: 'raw-arxiv-pdfs' (3,512 objects)",
      "Local staging: 'data/raw_responses/' (3,512 cached files)",
    ],
  },
  parquet: {
    tier: 'parquet',
    reclaimableBytes: 438_000_000,
    objectCount: 3512,
    headroomGainGb: 0.44,
    estimatedDurationMs: 820,
    affectedComponents: [
      "MinIO S3 bucket: 'arxiv-parquet-lake' (3,512 parquet files)",
    ],
  },
  vectors: {
    tier: 'vectors',
    reclaimableBytes: 828_000_000,
    objectCount: 17560,
    headroomGainGb: 0.83,
    estimatedDurationMs: 2100,
    affectedComponents: [
      'PostgreSQL table: arxiv_paper_embeddings (3,512 rows)',
      'PostgreSQL table: arxiv_paper_chunks (14,048 rows)',
      '11 Memory-Mapped HNSW and GIN Indexes (reclaimed via VACUUM FULL)',
    ],
  },
  local_staging: {
    tier: 'local_staging',
    reclaimableBytes: 147_500_000,
    objectCount: 3512,
    headroomGainGb: 0.15,
    estimatedDurationMs: 250,
    affectedComponents: [
      "Local staging folder: 'data/arxiv_processing/'",
      "Local rotating events folder: 'data/events/'",
    ],
  },
  all: {
    tier: 'all',
    reclaimableBytes: 16_093_500_000,
    objectCount: 28096,
    headroomGainGb: 16.09,
    estimatedDurationMs: 3800,
    affectedComponents: [
      "MinIO bucket: 'raw-arxiv-pdfs'",
      "MinIO bucket: 'arxiv-parquet-lake'",
      'PostgreSQL: arxiv_paper_embeddings & arxiv_paper_chunks',
      'Local staging: raw responses, processing JSONs, event logs',
    ],
  },
};
