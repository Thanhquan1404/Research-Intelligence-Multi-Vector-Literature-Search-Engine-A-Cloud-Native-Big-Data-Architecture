"""Infrastructure adapter: PySpark & PyArrow reader for MinIO Parquet lake."""

from __future__ import annotations

import io
from typing import Any

from src.domain.ports.paper_lake_reader_port import PaperLakeReaderPort


class PySparkMinioParquetReaderAdapter(PaperLakeReaderPort):
    """Reads structured Parquet documents from the MinIO S3A data lake."""

    def __init__(
        self,
        endpoint_url: str = "http://localhost:9000",
        access_key: str = "minioadmin",
        secret_key: str = "minioadmin",
        lake_bucket: str = "arxiv-parquet-lake",
        secure: bool = False,
    ) -> None:
        self._endpoint_url = endpoint_url
        self._access_key = access_key
        self._secret_key = secret_key
        self._lake_bucket = lake_bucket
        self._secure = secure

    def read_paper_records(
        self,
        limit: int | None = None,
        skip_arxiv_ids: set[str] | None = None,
    ) -> list[dict[str, Any]]:
        """Read Parquet documents from MinIO, skipping already-embedded arXiv IDs when given."""
        try:
            from minio import Minio
            import pyarrow.parquet as pq

            clean_endpoint = (
                self._endpoint_url.replace("http://", "").replace("https://", "")
            )
            client = Minio(
                clean_endpoint,
                access_key=self._access_key,
                secret_key=self._secret_key,
                secure=self._secure,
            )

            if not client.bucket_exists(self._lake_bucket):
                return []

            objects = client.list_objects(self._lake_bucket, recursive=True)
            records: list[dict[str, Any]] = []
            skip_set = skip_arxiv_ids or set()

            for obj in objects:
                if not obj.object_name.endswith(".parquet"):
                    continue
                inferred_id = obj.object_name.rsplit("/", 1)[-1]
                if inferred_id.endswith(".parquet"):
                    inferred_id = inferred_id[: -len(".parquet")]
                if inferred_id in skip_set:
                    continue
                resp = client.get_object(self._lake_bucket, obj.object_name)
                try:
                    parquet_bytes = resp.read()
                    table = pq.read_table(io.BytesIO(parquet_bytes))
                    dict_data = table.to_pydict()
                    first_row = {k: v[0] for k, v in dict_data.items()}
                    if not first_row.get("arxiv_id"):
                        first_row["arxiv_id"] = inferred_id
                    first_row["_lake_object_key"] = obj.object_name
                    records.append(first_row)
                    if limit and len(records) >= limit:
                        break
                finally:
                    resp.close()
                    resp.release_conn()

            return records
        except Exception:
            return []
