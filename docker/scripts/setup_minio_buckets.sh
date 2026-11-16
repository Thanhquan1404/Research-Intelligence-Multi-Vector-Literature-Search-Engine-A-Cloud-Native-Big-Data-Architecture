#!/usr/bin/env sh
set -eu

ENDPOINT="http://minio:9000"
USER="minioadmin"
PASS="minioadmin"

echo "Configuring MinIO client alias for ${ENDPOINT}..."
until /usr/bin/mc alias set myminio "${ENDPOINT}" "${USER}" "${PASS}"; do
  echo "Waiting for MinIO endpoint..."
  sleep 1
done

echo "Idempotently provisioning MinIO buckets..."
/usr/bin/mc mb --ignore-existing myminio/raw-arxiv-pdfs
/usr/bin/mc mb --ignore-existing myminio/arxiv-parquet-lake

echo "Configured MinIO buckets successfully:"
/usr/bin/mc ls myminio
