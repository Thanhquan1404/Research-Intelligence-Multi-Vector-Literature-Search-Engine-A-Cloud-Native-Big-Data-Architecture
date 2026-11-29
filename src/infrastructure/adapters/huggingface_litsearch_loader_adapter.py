"""Infrastructure adapter streaming princeton-nlp/LitSearch Parquet shards via HuggingFace Hub."""

from __future__ import annotations

import io
import logging
from typing import Any, Iterator

import pyarrow.parquet as pq
import requests
from huggingface_hub import HfApi, hf_hub_url

from src.domain.ports.litsearch_dataset_port import LitSearchDatasetPort

logger = logging.getLogger(__name__)


class HuggingFaceLitSearchLoaderAdapter(LitSearchDatasetPort):
    """Streams princeton-nlp/LitSearch Parquet shards in memory without filling local disk cache."""

    def __init__(
        self,
        repo_id: str = "princeton-nlp/LitSearch",
        timeout_seconds: float = 120.0,
    ) -> None:
        self._repo_id = repo_id
        self._timeout = timeout_seconds

    def _list_shard_paths(self, prefix: str) -> list[str]:
        api = HfApi()
        info = api.dataset_info(self._repo_id)
        shards = sorted(
            s.rfilename
            for s in info.siblings
            if s.rfilename.startswith(f"{prefix}/") and s.rfilename.endswith(".parquet")
        )
        return shards

    def _download_shard_bytes(self, rfilename: str) -> bytes:
        url = hf_hub_url(repo_id=self._repo_id, filename=rfilename, repo_type="dataset")
        resp = requests.get(url, timeout=self._timeout)
        resp.raise_for_status()
        return resp.content

    def load_queries(self) -> list[dict[str, Any]]:
        """Download and parse the query split (~50KB, 597 queries), normalizing corpusids -> paper_id."""
        shards = self._list_shard_paths("query")
        if not shards:
            raise RuntimeError(f"No query Parquet shards found in {self._repo_id}")

        results: list[dict[str, Any]] = []
        idx = 0
        for rfilename in shards:
            raw = self._download_shard_bytes(rfilename)
            table = pq.read_table(io.BytesIO(raw))
            cols = table.to_pydict()
            num_rows = table.num_rows
            for i in range(num_rows):
                gold_ids = [str(cid) for cid in (cols["corpusids"][i] or [])]
                results.append(
                    {
                        "query_id": idx,
                        "query": str(cols["query"][i] or "").strip(),
                        "paper_id": gold_ids,
                        "query_set": str(cols["query_set"][i] or ""),
                        "specificity": int(cols["specificity"][i] or 0),
                        "quality": int(cols["quality"][i] or 0),
                    }
                )
                idx += 1
        return results

    def iter_corpus_clean(self) -> Iterator[dict[str, Any]]:
        """Stream all 6 corpus_clean shards one shard buffer at a time (~0 MB persistent cache)."""
        shards = self._list_shard_paths("corpus_clean")
        if not shards:
            raise RuntimeError(f"No corpus_clean Parquet shards found in {self._repo_id}")

        for shard_idx, rfilename in enumerate(shards, start=1):
            logger.info("Streaming LitSearch shard [%d/%d]: %s", shard_idx, len(shards), rfilename)
            raw = self._download_shard_bytes(rfilename)
            pf = pq.ParquetFile(io.BytesIO(raw))
            for batch in pf.iter_batches(
                batch_size=256,
                columns=["corpusid", "title", "abstract", "citations", "full_paper"],
            ):
                d = batch.to_pydict()
                n = len(d["corpusid"])
                for i in range(n):
                    yield {
                        "paper_id": str(d["corpusid"][i]),
                        "title": str(d["title"][i] or ""),
                        "abstract": str(d["abstract"][i] or ""),
                        "citations": d["citations"][i] or [],
                        "full_paper": str(d["full_paper"][i] or ""),
                    }
            del raw
