#!/usr/bin/env python3
"""Zero-parameter empirical storage measurement and 3,265,407-paper scaling benchmark.

Measures matched arXiv paper pairs present in both MinIO ``raw-arxiv-pdfs`` and
``arxiv-parquet-lake`` (excluding ``category=LitSearch/``), computes exact byte
distributions over the target sample (N = 1,000), inspects live PostgreSQL
pgvector relation/index footprints, projects both Strategy A (Parquet-only)
and Strategy B (Raw PDF + Parquet) to 3,265,407 papers, and writes the full
report to ``benchmark/storage_optimization_1000_report.json``.
"""

from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import json
import math
from pathlib import Path, PurePosixPath
import statistics
import sys
from typing import Any

# Auto-re-exec into .venv if available and not already running inside it
_project_root = Path(__file__).resolve().parent.parent
_venv_python = _project_root / ".venv" / "bin" / "python"
if _venv_python.exists() and sys.prefix != str(_project_root / ".venv"):
    import os

    os.execv(str(_venv_python), [str(_venv_python), *sys.argv])

if __package__ is None:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
import environment_bootstrap  # noqa: E402, F401

from configs.pipeline_dependency_injection_container import (  # noqa: E402
    PipelineDependencyInjectionContainer,
)
from src.infrastructure.adapters.postgresql_storage_telemetry_adapter import (  # noqa: E402
    PostgresqlStorageTelemetryAdapter,
)

DEFAULT_SAMPLE_SIZE = 1000
PROJECTION_CORPUS_SIZE = 3_265_407
DEFAULT_OUTPUT_PATH = _project_root / "benchmark" / "storage_optimization_1000_report.json"


def build_parser() -> argparse.ArgumentParser:
    """Build CLI argument parser with zero-parameter defaults and examples."""
    parser = argparse.ArgumentParser(
        prog="measure_storage_optimization_1000.py",
        description=(
            "Measure empirical MinIO raw PDF vs. Parquet byte distributions across matched "
            "arXiv papers (target N=1,000), inspect PostgreSQL pgvector table/index footprints, "
            "and scale projections to 3,265,407 papers."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python scripts/measure_storage_optimization_1000.py\n"
            "  python scripts/measure_storage_optimization_1000.py --sample-size 1000\n"
            "  python scripts/measure_storage_optimization_1000.py --help\n"
        ),
    )
    parser.add_argument(
        "--sample-size",
        type=int,
        default=DEFAULT_SAMPLE_SIZE,
        help="Target number of paired arXiv papers to include (default: 1000; 0 = use all matched).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT_PATH,
        help="Output JSON report path (default: benchmark/storage_optimization_1000_report.json).",
    )
    return parser


def _percentile(sorted_values: list[float], q: float) -> float:
    """Linearly interpolated percentile (q in [0.0, 1.0]) on a non-empty sorted sequence."""
    if not sorted_values:
        return 0.0
    if len(sorted_values) == 1:
        return float(sorted_values[0])
    pos = (len(sorted_values) - 1) * q
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return float(sorted_values[lo])
    frac = pos - lo
    return float(sorted_values[lo] * (1.0 - frac) + sorted_values[hi] * frac)


def _compute_distribution(values: list[float]) -> dict[str, float]:
    """Compute parametric and order statistics for a non-empty numeric sample."""
    n = len(values)
    if n == 0:
        raise ValueError("Cannot compute distribution over an empty sample.")
    ordered = sorted(float(v) for v in values)
    total = float(sum(ordered))
    mean = total / n
    std = statistics.stdev(ordered) if n > 1 else 0.0
    se = std / math.sqrt(n) if n > 1 else 0.0
    margin_95 = 1.96 * se
    return {
        "count": n,
        "sum": total,
        "mean": mean,
        "std": std,
        "se": se,
        "ci95_low": mean - margin_95,
        "ci95_high": mean + margin_95,
        "min": ordered[0],
        "p05": _percentile(ordered, 0.05),
        "p10": _percentile(ordered, 0.10),
        "p25": _percentile(ordered, 0.25),
        "median": _percentile(ordered, 0.50),
        "p75": _percentile(ordered, 0.75),
        "p90": _percentile(ordered, 0.90),
        "p95": _percentile(ordered, 0.95),
        "max": ordered[-1],
    }


def _bytes_to_units(num_bytes: float) -> dict[str, float]:
    """Convert byte quantities into decimal (KB/MB/GB/TB) and binary (KiB/MiB/GiB/TiB) units."""
    return {
        "bytes": round(num_bytes, 2),
        "kb_decimal": round(num_bytes / 1e3, 4),
        "mb_decimal": round(num_bytes / 1e6, 4),
        "gb_decimal": round(num_bytes / 1e9, 4),
        "tb_decimal": round(num_bytes / 1e12, 4),
        "kib_binary": round(num_bytes / 1024.0, 4),
        "mib_binary": round(num_bytes / (1024.0 ** 2), 4),
        "gib_binary": round(num_bytes / (1024.0 ** 3), 4),
        "tib_binary": round(num_bytes / (1024.0 ** 4), 4),
    }


def _collect_minio_pairs(container: PipelineDependencyInjectionContainer) -> dict[str, Any]:
    """List raw PDF and Parquet objects from MinIO and align on paper ID."""
    client = container.get_transient_blob_storage()._client
    raw_bucket = container.minio_config.raw_staging_bucket
    lake_bucket = container.minio_config.parquet_lake_bucket

    raw_by_id: dict[str, dict[str, Any]] = {}
    for obj in client.list_objects(raw_bucket, recursive=True):
        if not obj.object_name.endswith(".pdf"):
            continue
        paper_id = PurePosixPath(obj.object_name).stem
        raw_by_id[paper_id] = {"key": obj.object_name, "size_bytes": int(obj.size)}

    arxiv_parquet_by_id: dict[str, dict[str, Any]] = {}
    litsearch_count = 0
    litsearch_bytes = 0
    for obj in client.list_objects(lake_bucket, recursive=True):
        if not obj.object_name.endswith(".parquet"):
            continue
        if obj.object_name.startswith("category=LitSearch/"):
            litsearch_count += 1
            litsearch_bytes += int(obj.size)
            continue
        posix_path = PurePosixPath(obj.object_name)
        paper_id = posix_path.stem
        category = posix_path.parent.name.replace("category=", "")
        arxiv_parquet_by_id[paper_id] = {
            "key": obj.object_name,
            "category": category,
            "size_bytes": int(obj.size),
        }

    matched_ids = sorted(set(raw_by_id.keys()) & set(arxiv_parquet_by_id.keys()))
    raw_only_ids = sorted(set(raw_by_id.keys()) - set(arxiv_parquet_by_id.keys()))
    parquet_only_ids = sorted(set(arxiv_parquet_by_id.keys()) - set(raw_by_id.keys()))

    return {
        "raw_bucket": raw_bucket,
        "lake_bucket": lake_bucket,
        "raw_total_count": len(raw_by_id),
        "arxiv_parquet_total_count": len(arxiv_parquet_by_id),
        "litsearch_parquet_count": litsearch_count,
        "litsearch_parquet_bytes": litsearch_bytes,
        "matched_ids": matched_ids,
        "raw_only_ids": raw_only_ids,
        "parquet_only_ids": parquet_only_ids,
        "raw_by_id": raw_by_id,
        "arxiv_parquet_by_id": arxiv_parquet_by_id,
    }


def _collect_pgvector_metrics() -> dict[str, Any]:
    """Query PostgreSQL pgvector relation and index footprints."""
    adapter = PostgresqlStorageTelemetryAdapter()
    domain_summary = adapter.get_pgvector_domain_summary()
    table_footprints = adapter.get_table_footprints()
    index_footprints = adapter.get_vector_index_footprints()

    emb_rows = int(domain_summary.get("embeddings_rows") or 0)
    emb_data_bytes = int(domain_summary.get("embeddings_bytes") or 0)
    chk_rows = int(domain_summary.get("chunks_rows") or 0)
    chk_data_bytes = int(domain_summary.get("chunks_bytes") or 0)
    total_index_bytes = int(domain_summary.get("indexes_bytes") or 0)
    total_pg_bytes = int(domain_summary.get("total_bytes") or 0)

    emb_table_total = next(
        (int(t["total_bytes"]) for t in table_footprints if t.get("table_name") == "arxiv_paper_embeddings"),
        0,
    )
    emb_table_indexes = next(
        (int(t["index_bytes"]) for t in table_footprints if t.get("table_name") == "arxiv_paper_embeddings"),
        0,
    )
    per_paper_emb_total = (emb_table_total / emb_rows) if emb_rows > 0 else 0.0
    per_paper_emb_data = (emb_data_bytes / emb_rows) if emb_rows > 0 else 0.0
    per_paper_emb_indexes = (emb_table_indexes / emb_rows) if emb_rows > 0 else 0.0
    per_paper_combined_total = (total_pg_bytes / emb_rows) if emb_rows > 0 else 0.0

    return {
        "domain_summary": domain_summary,
        "table_footprints": table_footprints,
        "index_footprints": index_footprints,
        "per_embedded_paper_bytes": {
            "embeddings_rows": emb_rows,
            "chunks_rows": chk_rows,
            "data_bytes_per_paper": round(per_paper_emb_data, 2),
            "index_bytes_per_paper": round(per_paper_emb_indexes, 2),
            "total_bytes_per_paper": round(per_paper_emb_total, 2),
            "combined_total_bytes_per_paper": round(per_paper_combined_total, 2),
            "projected_3265407_embeddings_total": _bytes_to_units(per_paper_emb_total * PROJECTION_CORPUS_SIZE),
            "projected_3265407_combined_total": _bytes_to_units(per_paper_combined_total * PROJECTION_CORPUS_SIZE),
            "projected_3265407_embeddings_data": _bytes_to_units(per_paper_emb_data * PROJECTION_CORPUS_SIZE),
            "projected_3265407_embeddings_indexes": _bytes_to_units(per_paper_emb_indexes * PROJECTION_CORPUS_SIZE),
            "raw_chunks_bytes": chk_data_bytes,
            "combined_indexes_bytes": total_index_bytes,
            "combined_total_bytes": total_pg_bytes,
        },
    }


def build_storage_report(sample_size: int = DEFAULT_SAMPLE_SIZE) -> dict[str, Any]:
    """Execute full empirical storage measurement and 3,265,407-paper scaling analysis."""
    container = PipelineDependencyInjectionContainer()
    minio_data = _collect_minio_pairs(container)
    matched_ids: list[str] = minio_data["matched_ids"]

    if not matched_ids:
        raise RuntimeError("No matched raw-PDF/Parquet arXiv paper pairs found in MinIO.")

    if sample_size > 0:
        if len(matched_ids) < sample_size:
            raise RuntimeError(
                f"Expected at least {sample_size} matched pairs, but found only {len(matched_ids)}."
            )
        selected_ids = matched_ids[:sample_size]
    else:
        selected_ids = matched_ids

    raw_sizes: list[float] = []
    parquet_sizes: list[float] = []
    combined_sizes: list[float] = []
    per_paper_ratios: list[float] = []
    per_paper_savings_pct: list[float] = []
    category_counts: Counter[str] = Counter()

    for pid in selected_ids:
        r_bytes = float(minio_data["raw_by_id"][pid]["size_bytes"])
        p_info = minio_data["arxiv_parquet_by_id"][pid]
        p_bytes = float(p_info["size_bytes"])
        raw_sizes.append(r_bytes)
        parquet_sizes.append(p_bytes)
        combined_sizes.append(r_bytes + p_bytes)
        per_paper_ratios.append((r_bytes / p_bytes) if p_bytes > 0 else 0.0)
        per_paper_savings_pct.append(((r_bytes - p_bytes) / r_bytes * 100.0) if r_bytes > 0 else 0.0)
        category_counts[str(p_info["category"])] += 1

    raw_dist = _compute_distribution(raw_sizes)
    parquet_dist = _compute_distribution(parquet_sizes)
    combined_dist = _compute_distribution(combined_sizes)
    ratio_dist = _compute_distribution(per_paper_ratios)
    savings_dist = _compute_distribution(per_paper_savings_pct)

    total_raw_sum = raw_dist["sum"]
    total_parquet_sum = parquet_dist["sum"]
    total_combined_sum = combined_dist["sum"]

    aggregate_raw_to_parquet_ratio = total_raw_sum / total_parquet_sum
    aggregate_combined_to_parquet_ratio = total_combined_sum / total_parquet_sum
    aggregate_savings_raw_vs_parquet_pct = (1.0 - total_parquet_sum / total_raw_sum) * 100.0
    aggregate_savings_strategy_b_vs_a_pct = (1.0 - total_parquet_sum / total_combined_sum) * 100.0

    # Strategy A: Parquet-only in MinIO lake
    strat_a_proj_mean = parquet_dist["mean"] * PROJECTION_CORPUS_SIZE
    strat_a_proj_ci_low = parquet_dist["ci95_low"] * PROJECTION_CORPUS_SIZE
    strat_a_proj_ci_high = parquet_dist["ci95_high"] * PROJECTION_CORPUS_SIZE
    strat_a_proj_median = parquet_dist["median"] * PROJECTION_CORPUS_SIZE

    # Strategy B: Raw PDF + Parquet in MinIO lake
    strat_b_proj_mean = combined_dist["mean"] * PROJECTION_CORPUS_SIZE
    strat_b_proj_ci_low = combined_dist["ci95_low"] * PROJECTION_CORPUS_SIZE
    strat_b_proj_ci_high = combined_dist["ci95_high"] * PROJECTION_CORPUS_SIZE
    strat_b_proj_median = combined_dist["median"] * PROJECTION_CORPUS_SIZE

    saved_proj_mean = strat_b_proj_mean - strat_a_proj_mean

    pgvector_metrics = _collect_pgvector_metrics()
    pg_proj_bytes = float(
        pgvector_metrics["per_embedded_paper_bytes"]["projected_3265407_combined_total"]["bytes"]
    )
    strat_a_full_bytes = strat_a_proj_mean + pg_proj_bytes
    strat_b_full_bytes = strat_b_proj_mean + pg_proj_bytes
    full_stack_ratio = (strat_b_full_bytes / strat_a_full_bytes) if strat_a_full_bytes > 0 else 0.0
    full_stack_savings_pct = (
        (1.0 - strat_a_full_bytes / strat_b_full_bytes) * 100.0 if strat_b_full_bytes > 0 else 0.0
    )

    return {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "sample_parity": {
            "sample_size_measured": len(selected_ids),
            "matched_arxiv_pairs_available": len(matched_ids),
            "raw_bucket_total_objects": minio_data["raw_total_count"],
            "arxiv_parquet_total_objects": minio_data["arxiv_parquet_total_count"],
            "raw_only_orphans_count": len(minio_data["raw_only_ids"]),
            "parquet_only_orphans_count": len(minio_data["parquet_only_ids"]),
            "litsearch_parquet_objects": minio_data["litsearch_parquet_count"],
            "litsearch_parquet_bytes": minio_data["litsearch_parquet_bytes"],
            "category_distribution": dict(sorted(category_counts.items())),
        },
        "empirical_distributions": {
            "raw_pdf_bytes": raw_dist,
            "parquet_bytes": parquet_dist,
            "combined_raw_plus_parquet_bytes": combined_dist,
            "per_paper_raw_to_parquet_ratio": ratio_dist,
            "per_paper_storage_savings_pct": savings_dist,
            "aggregate_ratios": {
                "raw_pdf_total_bytes": int(total_raw_sum),
                "parquet_total_bytes": int(total_parquet_sum),
                "combined_total_bytes": int(total_combined_sum),
                "raw_to_parquet_ratio": round(aggregate_raw_to_parquet_ratio, 4),
                "strategy_b_to_strategy_a_ratio": round(aggregate_combined_to_parquet_ratio, 4),
                "savings_raw_vs_parquet_pct": round(aggregate_savings_raw_vs_parquet_pct, 4),
                "savings_strategy_b_vs_a_pct": round(aggregate_savings_strategy_b_vs_a_pct, 4),
            },
        },
        "projection_3265407_papers": {
            "target_paper_count": PROJECTION_CORPUS_SIZE,
            "strategy_a_parquet_only": {
                "projected_mean": _bytes_to_units(strat_a_proj_mean),
                "projected_ci95_low": _bytes_to_units(strat_a_proj_ci_low),
                "projected_ci95_high": _bytes_to_units(strat_a_proj_ci_high),
                "projected_median": _bytes_to_units(strat_a_proj_median),
            },
            "strategy_b_raw_pdf_and_parquet": {
                "projected_mean": _bytes_to_units(strat_b_proj_mean),
                "projected_ci95_low": _bytes_to_units(strat_b_proj_ci_low),
                "projected_ci95_high": _bytes_to_units(strat_b_proj_ci_high),
                "projected_median": _bytes_to_units(strat_b_proj_median),
            },
            "storage_saved_mean": _bytes_to_units(saved_proj_mean),
            "full_stack_including_pgvector": {
                "strategy_a_full_stack": _bytes_to_units(strat_a_full_bytes),
                "strategy_b_full_stack": _bytes_to_units(strat_b_full_bytes),
                "end_to_end_ratio": round(full_stack_ratio, 4),
                "end_to_end_savings_pct": round(full_stack_savings_pct, 4),
            },
        },
        "pgvector_telemetry": pgvector_metrics,
    }


def main(argv: list[str] | None = None) -> int:
    """Measure N=1,000 paired arXiv storage metrics and write benchmark JSON."""
    args = build_parser().parse_args(argv)
    report = build_storage_report(sample_size=args.sample_size)

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    parity = report["sample_parity"]
    dist = report["empirical_distributions"]
    proj = report["projection_3265407_papers"]
    agg = dist["aggregate_ratios"]

    print(f"Saved report -> {out_path}")
    print(
        f"Matched N={parity['sample_size_measured']} pairs "
        f"(available={parity['matched_arxiv_pairs_available']}, "
        f"raw_orphans={parity['raw_only_orphans_count']}, "
        f"parquet_orphans={parity['parquet_only_orphans_count']})"
    )
    print(
        f"Raw PDF mean: {dist['raw_pdf_bytes']['mean'] / 1e6:.4f} MB "
        f"(median {dist['raw_pdf_bytes']['median'] / 1e6:.4f} MB)"
    )
    print(
        f"Parquet mean: {dist['parquet_bytes']['mean'] / 1e3:.2f} KB "
        f"(median {dist['parquet_bytes']['median'] / 1e3:.2f} KB)"
    )
    print(
        f"Ratio: raw/parquet={agg['raw_to_parquet_ratio']:.2f}x | "
        f"StrategyB/StrategyA={agg['strategy_b_to_strategy_a_ratio']:.2f}x "
        f"(savings={agg['savings_strategy_b_vs_a_pct']:.2f}%)"
    )
    print(
        f"Projected 3,265,407 papers -> "
        f"Strategy A: {proj['strategy_a_parquet_only']['projected_mean']['gb_decimal']:.2f} GB "
        f"({proj['strategy_a_parquet_only']['projected_mean']['gib_binary']:.2f} GiB) | "
        f"Strategy B: {proj['strategy_b_raw_pdf_and_parquet']['projected_mean']['tb_decimal']:.2f} TB "
        f"({proj['strategy_b_raw_pdf_and_parquet']['projected_mean']['tib_binary']:.2f} TiB)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
