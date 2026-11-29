"""Pure domain calculator for Retrieval Recall@K, MRR@10, and latency percentiles."""

from __future__ import annotations

import math
from typing import Any, Sequence


def _percentile(sorted_vals: Sequence[float], pct: float) -> float:
    """Compute linear-interpolated percentile on sorted values."""
    if not sorted_vals:
        return 0.0
    if len(sorted_vals) == 1:
        return float(sorted_vals[0])
    idx = (len(sorted_vals) - 1) * (pct / 100.0)
    lo = int(math.floor(idx))
    hi = min(lo + 1, len(sorted_vals) - 1)
    frac = idx - lo
    return float(sorted_vals[lo] + frac * (sorted_vals[hi] - sorted_vals[lo]))


class RetrievalRecallMetricsCalculator:
    """Evaluates Recall@K (K in [5, 10, 25, 50, 100]), HitRate@K, MRR@10, and latency stats."""

    DEFAULT_KS: tuple[int, ...] = (5, 10, 25, 50, 100)

    def evaluate_query(
        self,
        *,
        retrieved_ids: Sequence[str],
        gold_ids: Sequence[str],
        ks: Sequence[int] = DEFAULT_KS,
    ) -> dict[str, Any]:
        """Compute per-query Recall@K, Hit@K, and Reciprocal Rank@10."""
        gold_set = {str(gid) for gid in gold_ids if str(gid).strip()}
        if not gold_set:
            return {"recall_at_k": {f"recall@{k}": 0.0 for k in ks}, "hit_at_k": {f"hit@{k}": 0.0 for k in ks}, "rr_at_10": 0.0}

        recall_map: dict[str, float] = {}
        hit_map: dict[str, float] = {}
        for k in ks:
            top_slice = [str(rid) for rid in retrieved_ids[:k]]
            hits = sum(1 for gid in gold_set if gid in top_slice)
            recall_map[f"recall@{k}"] = hits / len(gold_set)
            hit_map[f"hit@{k}"] = 1.0 if hits > 0 else 0.0

        rr_at_10 = 0.0
        for rank, rid in enumerate(retrieved_ids[:10], start=1):
            if str(rid) in gold_set:
                rr_at_10 = 1.0 / rank
                break

        return {
            "recall_at_k": recall_map,
            "hit_at_k": hit_map,
            "rr_at_10": rr_at_10,
        }

    def summarize_latency_ms(self, values: Sequence[float]) -> dict[str, float]:
        """Compute mean and p50/p90/p95/p99 percentiles in milliseconds."""
        if not values:
            return {"mean_ms": 0.0, "p50_ms": 0.0, "p90_ms": 0.0, "p95_ms": 0.0, "p99_ms": 0.0}
        ordered = sorted(float(v) for v in values)
        return {
            "mean_ms": round(sum(ordered) / len(ordered), 2),
            "p50_ms": round(_percentile(ordered, 50.0), 2),
            "p90_ms": round(_percentile(ordered, 90.0), 2),
            "p95_ms": round(_percentile(ordered, 95.0), 2),
            "p99_ms": round(_percentile(ordered, 99.0), 2),
        }

    def aggregate_results(
        self,
        query_records: Sequence[dict[str, Any]],
        ks: Sequence[int] = DEFAULT_KS,
    ) -> dict[str, Any]:
        """Aggregate per-query Recall@K, HitRate@K, MRR@10, subgroup metrics, and latencies."""
        n = len(query_records)
        if n == 0:
            return {
                "queries_evaluated": 0,
                "recall_at_k": {f"recall@{k}": 0.0 for k in ks},
                "hit_rate_at_k": {f"hit@{k}": 0.0 for k in ks},
                "mrr_at_10": 0.0,
                "by_query_set": {},
                "latency_ms": {},
            }

        recall_avg = {
            f"recall@{k}": round(sum(r["recall_at_k"][f"recall@{k}"] for r in query_records) / n, 4)
            for k in ks
        }
        hit_avg = {
            f"hit@{k}": round(sum(r["hit_at_k"][f"hit@{k}"] for r in query_records) / n, 4)
            for k in ks
        }
        mrr_10 = round(sum(r["rr_at_10"] for r in query_records) / n, 4)

        by_query_set: dict[str, Any] = {}
        grouped: dict[str, list[dict[str, Any]]] = {}
        for rec in query_records:
            qs = str(rec.get("query_set") or "unknown")
            grouped.setdefault(qs, []).append(rec)
        for qs, items in sorted(grouped.items()):
            cnt = len(items)
            by_query_set[qs] = {
                "count": cnt,
                "recall_at_k": {
                    f"recall@{k}": round(sum(x["recall_at_k"][f"recall@{k}"] for x in items) / cnt, 4)
                    for k in ks
                },
                "mrr_at_10": round(sum(x["rr_at_10"] for x in items) / cnt, 4),
            }

        stage_keys = ("query_embedding_ms", "dense_retrieval_ms", "sparse_retrieval_ms", "rrf_fusion_ms", "cross_encoder_ms", "total_ms")
        latency_summary: dict[str, dict[str, float]] = {}
        for key in stage_keys:
            vals = [float(r["timings_ms"][key]) for r in query_records if key in r.get("timings_ms", {})]
            if vals:
                latency_summary[key] = self.summarize_latency_ms(vals)

        return {
            "queries_evaluated": n,
            "recall_at_k": recall_avg,
            "hit_rate_at_k": hit_avg,
            "mrr_at_10": mrr_10,
            "by_query_set": by_query_set,
            "latency_ms": latency_summary,
        }
