"""Idempotent MinIO bucket provisioning script."""

from __future__ import annotations

import sys
import time
from minio import Minio


def provision_buckets(endpoint: str = "localhost:9000") -> None:
    """Ensure raw-arxiv-pdfs and arxiv-parquet-lake buckets exist."""
    client = Minio(
        endpoint,
        access_key="minioadmin",
        secret_key="minioadmin",
        secure=False,
    )
    buckets = ["raw-arxiv-pdfs", "arxiv-parquet-lake"]
    for attempt in range(1, 31):
        try:
            for bucket in buckets:
                if not client.bucket_exists(bucket):
                    client.make_bucket(bucket)
                    print(f"Created MinIO bucket: {bucket}")
                else:
                    print(f"MinIO bucket already exists: {bucket}")
            print("MinIO buckets provisioned successfully.")
            return
        except Exception as exc:
            if attempt == 30:
                print(f"Failed to connect to MinIO after 30 attempts: {exc}", file=sys.stderr)
                sys.exit(1)
            time.sleep(1)


if __name__ == "__main__":
    endpoint_arg = sys.argv[1] if len(sys.argv) > 1 else "localhost:9000"
    provision_buckets(endpoint_arg)
