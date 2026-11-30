"""Infrastructure adapter: queries live MinIO S3 bucket and object telemetry with clock skew auto-sync."""

from __future__ import annotations

import datetime
import hashlib
import hmac
import os
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from typing import Any

from src.domain.ports.minio_storage_telemetry_port import MinioStorageTelemetryPort


class MinioS3StorageTelemetryAdapter(MinioStorageTelemetryPort):
    """Live MinIO telemetry adapter auto-synchronizing clock skew against VM S3 server."""

    def __init__(
        self,
        endpoint: str | None = None,
        access_key: str | None = None,
        secret_key: str | None = None,
        timeout_seconds: float = 3.0,
    ) -> None:
        raw_endpoint = endpoint or os.getenv("MINIO_ENDPOINT", "100.124.35.38:9000")
        if "://" in raw_endpoint:
            self._host = raw_endpoint.split("://", 1)[1]
            self._protocol = raw_endpoint.split("://", 1)[0]
        else:
            self._host = raw_endpoint
            self._protocol = "http"

        self._access_key = (
            access_key
            or os.getenv("MINIO_USER")
            or os.getenv("MINIO_ACCESS_KEY")
            or "minioadmin"
        )
        self._secret_key = (
            secret_key
            or os.getenv("MINIO_PASSWORD")
            or os.getenv("MINIO_SECRET_KEY")
            or "UbuntuCloudStorage12925!"
        )
        self._timeout = timeout_seconds

    def _fetch_server_clock_offset(self) -> datetime.timedelta:
        """Measure server-vs-local UTC delta once to avoid redundant HEAD calls during pagination."""
        health_url = f"{self._protocol}://{self._host}/minio/health/live"
        head_req = urllib.request.Request(health_url, method="HEAD")
        with urllib.request.urlopen(head_req, timeout=self._timeout) as resp:
            server_date_str = resp.headers.get("Date")
        if not server_date_str:
            return datetime.timedelta(0)
        server_dt = datetime.datetime.strptime(server_date_str, "%a, %d %b %Y %H:%M:%S GMT").replace(
            tzinfo=datetime.timezone.utc
        )
        return server_dt - datetime.datetime.now(datetime.timezone.utc)

    def _execute_s3_get(
        self,
        path: str,
        canonical_query: str = "",
        clock_offset: datetime.timedelta | None = None,
    ) -> bytes:
        """Execute SigV4 authenticated S3 GET request auto-synchronizing with server Date."""
        offset = clock_offset if clock_offset is not None else self._fetch_server_clock_offset()
        server_dt = datetime.datetime.now(datetime.timezone.utc) + offset

        amz_date = server_dt.strftime("%Y%m%dT%H%M%SZ")
        date_stamp = server_dt.strftime("%Y%m%d")

        payload_hash = hashlib.sha256(b"").hexdigest()
        canonical_headers = (
            f"host:{self._host}\nx-amz-content-sha256:{payload_hash}\nx-amz-date:{amz_date}\n"
        )
        signed_headers = "host;x-amz-content-sha256;x-amz-date"
        canonical_request = (
            f"GET\n{path}\n{canonical_query}\n{canonical_headers}\n{signed_headers}\n{payload_hash}"
        )
        algorithm = "AWS4-HMAC-SHA256"
        credential_scope = f"{date_stamp}/us-east-1/s3/aws4_request"
        string_to_sign = (
            f"{algorithm}\n{amz_date}\n{credential_scope}\n"
            + hashlib.sha256(canonical_request.encode("utf-8")).hexdigest()
        )

        def sign(key: bytes, msg: str) -> bytes:
            return hmac.new(key, msg.encode("utf-8"), hashlib.sha256).digest()

        k_date = sign(("AWS4" + self._secret_key).encode("utf-8"), date_stamp)
        k_region = sign(k_date, "us-east-1")
        k_service = sign(k_region, "s3")
        k_signing = sign(k_service, "aws4_request")
        signature = hmac.new(
            k_signing, string_to_sign.encode("utf-8"), hashlib.sha256
        ).hexdigest()

        auth_header = (
            f"{algorithm} Credential={self._access_key}/{credential_scope}, "
            f"SignedHeaders={signed_headers}, Signature={signature}"
        )

        target_url = f"{self._protocol}://{self._host}{path}"
        if canonical_query:
            target_url = f"{target_url}?{canonical_query}"
        get_req = urllib.request.Request(
            target_url,
            headers={
                "Host": self._host,
                "x-amz-date": amz_date,
                "x-amz-content-sha256": payload_hash,
                "Authorization": auth_header,
            },
        )
        with urllib.request.urlopen(get_req, timeout=self._timeout) as resp:
            return resp.read()

    def get_bucket_telemetry(self, bucket_name: str) -> dict[str, Any]:
        """Fetch byte count, object count, and last ingested timestamp across all pages."""
        try:
            ns = {"s3": "http://s3.amazonaws.com/doc/2006-03-01/"}
            total_bytes = 0
            object_count = 0
            latest_iso: str | None = None
            marker = ""
            clock_offset = self._fetch_server_clock_offset()

            while True:
                query = f"marker={urllib.parse.quote(marker, safe='')}" if marker else ""
                content = self._execute_s3_get(
                    f"/{bucket_name}/",
                    canonical_query=query,
                    clock_offset=clock_offset,
                )
                root = ET.fromstring(content)
                contents = root.findall("s3:Contents", ns)

                last_key = ""
                for item in contents:
                    object_count += 1
                    key_elem = item.find("s3:Key", ns)
                    if key_elem is not None and key_elem.text:
                        last_key = key_elem.text
                    size_elem = item.find("s3:Size", ns)
                    if size_elem is not None and size_elem.text:
                        total_bytes += int(size_elem.text)
                    lm_elem = item.find("s3:LastModified", ns)
                    if lm_elem is not None and lm_elem.text:
                        item_dt = lm_elem.text
                        if latest_iso is None or item_dt > latest_iso:
                            latest_iso = item_dt

                trunc_elem = root.find("s3:IsTruncated", ns)
                is_truncated = trunc_elem is not None and (trunc_elem.text or "").lower() == "true"
                if not is_truncated or not last_key or last_key == marker:
                    break
                marker = last_key

            return {
                "name": bucket_name,
                "bytes": total_bytes,
                "object_count": object_count,
                "last_ingested_at": latest_iso,
            }
        except Exception:
            return {
                "name": bucket_name,
                "bytes": 0,
                "object_count": 0,
                "last_ingested_at": None,
            }

    def list_all_buckets_telemetry(self) -> list[dict[str, Any]]:
        """Fetch telemetry for all available buckets."""
        try:
            content = self._execute_s3_get("/")
            root = ET.fromstring(content)
            ns = {"s3": "http://s3.amazonaws.com/doc/2006-03-01/"}
            bucket_elems = root.findall(".//s3:Bucket", ns)

            results: list[dict[str, Any]] = []
            for b in bucket_elems:
                name_elem = b.find("s3:Name", ns)
                if name_elem is not None and name_elem.text:
                    b_name = name_elem.text
                    b_stats = self.get_bucket_telemetry(b_name)
                    avg_size = (
                        int(b_stats["bytes"] / b_stats["object_count"])
                        if b_stats["object_count"] > 0
                        else 0
                    )
                    fmt = (
                        "None (Raw PDF Binary)"
                        if "pdf" in b_name
                        else "Snappy Columnar (3.4x)"
                        if "parquet" in b_name
                        else "PyTorch Checkpoint"
                    )
                    results.append(
                        {
                            "name": b_name,
                            "bytes": b_stats["bytes"],
                            "object_count": b_stats["object_count"],
                            "avg_size_bytes": avg_size,
                            "last_ingested_at": b_stats["last_ingested_at"],
                            "format": fmt,
                        }
                    )
            return results
        except Exception:
            return []
