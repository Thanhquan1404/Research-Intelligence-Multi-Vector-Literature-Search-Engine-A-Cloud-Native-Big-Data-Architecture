"""Infrastructure adapter: MinIO S3 columnar Parquet analytical data lake storage."""

from __future__ import annotations

import io
from minio import Minio
from minio.error import S3Error

from src.domain.ports.parquet_data_lake_storage_port import ParquetDataLakeStoragePort


class MinioS3ParquetDataLakeAdapter(ParquetDataLakeStoragePort):
    """Adapter persisting columnar Parquet tables to MinIO data lake."""

    def __init__(
        self,
        endpoint_url: str = "localhost:9000",
        access_key: str = "minioadmin",
        secret_key: str = "minioadmin",
        secure: bool = False,
    ) -> None:
        self._client = Minio(
            endpoint_url,
            access_key=access_key,
            secret_key=secret_key,
            secure=secure,
        )

    def store_parquet(self, bucket: str, key: str, parquet_bytes: bytes) -> str:
        """Write compressed Parquet buffer to MinIO data lake."""
        stream = io.BytesIO(parquet_bytes)
        self._client.put_object(
            bucket_name=bucket,
            object_name=key,
            data=stream,
            length=len(parquet_bytes),
            content_type="application/vnd.apache.parquet",
        )
        return f"{bucket}/{key}"

    def read_parquet(self, bucket: str, key: str) -> bytes:
        """Read Parquet buffer from lake."""
        response = self._client.get_object(bucket, key)
        try:
            return response.read()
        finally:
            response.close()
            response.release_conn()

    def parquet_exists(self, bucket: str, key: str) -> bool:
        """Check if Parquet object exists in data lake."""
        try:
            self._client.stat_object(bucket, key)
            return True
        except S3Error:
            return False

    def delete_parquet(self, bucket: str, key: str) -> bool:
        """Delete Parquet object from data lake (rollback on embedding rejection)."""
        try:
            self._client.remove_object(bucket, key)
            return True
        except S3Error:
            return False
