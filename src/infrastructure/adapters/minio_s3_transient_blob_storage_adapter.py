"""Infrastructure adapter: MinIO S3 ephemeral blob staging with atomic Drop-and-Burn."""

from __future__ import annotations

import io
from minio import Minio
from minio.error import S3Error

from src.domain.ports.transient_blob_storage_port import TransientBlobStoragePort


class MinioS3TransientBlobStorageAdapter(TransientBlobStoragePort):
    """Adapter managing raw PDF staging and instant Drop-and-Burn in MinIO."""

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

    def put_blob(self, bucket: str, key: str, data: bytes) -> str:
        """Upload raw binary bytes to MinIO ephemeral staging."""
        data_stream = io.BytesIO(data)
        self._client.put_object(
            bucket_name=bucket,
            object_name=key,
            data=data_stream,
            length=len(data),
            content_type="application/pdf",
        )
        return f"{bucket}/{key}"

    def get_blob_bytes(self, bucket: str, key: str) -> bytes:
        """Fetch raw binary bytes from MinIO."""
        response = self._client.get_object(bucket, key)
        try:
            return response.read()
        finally:
            response.close()
            response.release_conn()

    def burn_blob(self, bucket: str, key: str) -> bool:
        """Permanently delete raw binary from MinIO (Drop-and-Burn)."""
        try:
            self._client.remove_object(bucket, key)
            return True
        except S3Error:
            return False

    def blob_exists(self, bucket: str, key: str) -> bool:
        """Check if blob exists in staging."""
        try:
            self._client.stat_object(bucket, key)
            return True
        except S3Error:
            return False
