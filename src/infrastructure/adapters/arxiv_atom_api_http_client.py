"""arXiv Atom XML API adapter for connectivity checks, discovery, and batch metadata."""

from __future__ import annotations

import time
import xml.etree.ElementTree as ET
from typing import Any

import requests

from src.domain.entities.arxiv_paper_metadata import PaperMetadata

_ATOM_NS = {
    "a": "http://www.w3.org/2005/Atom",
    "arxiv": "http://arxiv.org/schemas/atom",
}


class ArxivApiClient:
    """HTTP adapter implementing ArxivApiPort against export.arxiv.org."""

    def __init__(
        self,
        api_url: str = "https://export.arxiv.org/api/query",
        user_agent: str = "AITrendPredictionViaArxivNews/1.0",
        timeout: int = 30,
        arxiv_sleep_seconds: float = 3.0,
        metadata_batch_size: int = 15,
        metadata_max_retries: int = 3,
        metadata_backoff_base: int = 15,
        metadata_inter_batch_sleep: float = 3.0,
        pdf_url_template: str = "https://arxiv.org/pdf/{id}.pdf",
    ) -> None:
        self._api_url = api_url
        self._user_agent = user_agent
        self._timeout = timeout
        self._sleep_seconds = arxiv_sleep_seconds
        self._batch_size = metadata_batch_size
        self._max_retries = metadata_max_retries
        self._backoff_base = metadata_backoff_base
        self._inter_batch_sleep = metadata_inter_batch_sleep
        self._pdf_template = pdf_url_template

    @property
    def _headers(self) -> dict[str, str]:
        return {"User-Agent": self._user_agent}

    def check_connectivity(self) -> dict[str, Any]:
        """Verify reachability of the arXiv Atom query endpoint."""
        started = time.monotonic()
        try:
            resp = requests.get(
                self._api_url,
                params={"search_query": "cat:cs.AI", "max_results": 1},
                timeout=self._timeout,
                headers=self._headers,
            )
            latency_ms = round((time.monotonic() - started) * 1000, 1)
            resp.raise_for_status()
            ok = "<entry>" in resp.text
            return {
                "source": "arxiv",
                "status": "OK" if ok else "FAIL",
                "http": resp.status_code,
                "latency_ms": latency_ms,
                "detail": f"{len(resp.text)} bytes, entry={ok}",
            }
        except Exception as exc:
            latency_ms = round((time.monotonic() - started) * 1000, 1)
            return {
                "source": "arxiv",
                "status": "FAIL",
                "latency_ms": latency_ms,
                "detail": f"{type(exc).__name__}: {exc}",
            }

    def discover_by_category(
        self,
        category: str,
        max_results: int,
        start: int = 0,
    ) -> list[PaperMetadata]:
        """Query recent papers for category sorted by descending submission date."""
        return self._query_atom_search(
            search_query=f"cat:{category}",
            fallback_category=category,
            max_results=max_results,
            start=start,
        )

    def discover_by_category_window(
        self,
        category: str,
        start_date: str,
        end_date: str,
        max_results: int = 200,
        start: int = 0,
    ) -> list[PaperMetadata]:
        """Query papers for category within a submittedDate:[YYYYMMDDHHMM TO YYYYMMDDHHMM] slice."""
        search_query = f"cat:{category} AND submittedDate:[{start_date} TO {end_date}]"
        return self._query_atom_search(
            search_query=search_query,
            fallback_category=category,
            max_results=max_results,
            start=start,
        )

    def _query_atom_search(
        self,
        *,
        search_query: str,
        fallback_category: str,
        max_results: int,
        start: int = 0,
    ) -> list[PaperMetadata]:
        """Execute paginated arXiv Atom search query with polite delay and 429/503 backoff."""
        params = {
            "search_query": search_query,
            "start": max(0, int(start)),
            "max_results": max_results,
            "sortBy": "submittedDate",
            "sortOrder": "descending",
        }
        try:
            for attempt in range(self._max_retries):
                try:
                    resp = requests.get(
                        self._api_url,
                        params=params,
                        timeout=self._timeout,
                        headers=self._headers,
                    )
                    if resp.status_code in (429, 503):
                        wait = self._backoff_base * (2**attempt)
                        print(
                            f"  [retry] arXiv[{fallback_category}] HTTP {resp.status_code} "
                            f"(attempt {attempt + 1}/{self._max_retries}), waiting {wait}s"
                        )
                        time.sleep(wait)
                        continue
                    resp.raise_for_status()
                    return self.parse_atom_feed(resp.text, fallback_category=fallback_category)
                except requests.HTTPError as exc:
                    if attempt == self._max_retries - 1:
                        print(f"  arxiv[{fallback_category}] error: {type(exc).__name__}: {exc}")
                        return []
                    time.sleep(self._backoff_base * (attempt + 1))
                except Exception as exc:
                    print(f"  arxiv[{fallback_category}] error: {type(exc).__name__}: {exc}")
                    return []
            return []
        finally:
            time.sleep(self._sleep_seconds)

    def fetch_metadata_batch(
        self,
        arxiv_ids: list[str],
    ) -> dict[str, PaperMetadata]:
        """Fetch rich Atom metadata for arxiv_ids in polite batches with 429 backoff."""
        out: dict[str, PaperMetadata] = {}
        batch_size = self._batch_size
        for start in range(0, len(arxiv_ids), batch_size):
            chunk = arxiv_ids[start : start + batch_size]
            for paper in self._fetch_one_batch(chunk):
                out[paper.arxiv_id] = paper
            if start + batch_size < len(arxiv_ids):
                time.sleep(self._inter_batch_sleep)
        return out

    def _fetch_one_batch(self, chunk: list[str]) -> list[PaperMetadata]:
        params = {"id_list": ",".join(chunk), "max_results": len(chunk)}
        max_retries = self._max_retries
        backoff_base = self._backoff_base
        for attempt in range(max_retries):
            try:
                resp = requests.get(
                    self._api_url,
                    params=params,
                    timeout=self._timeout,
                    headers=self._headers,
                )
                if resp.status_code == 429:
                    wait = backoff_base * (2**attempt)
                    print(
                        f"  [retry] arXiv 429 (attempt {attempt + 1}/{max_retries}), "
                        f"waiting {wait}s"
                    )
                    time.sleep(wait)
                    continue
                resp.raise_for_status()
                return self.parse_atom_feed(resp.text)
            except requests.HTTPError as exc:
                if attempt == max_retries - 1:
                    print(f"  [error] metadata batch {chunk[0]}..{chunk[-1]}: {exc}")
                    break
                time.sleep(backoff_base * (attempt + 1))
            except Exception as exc:
                print(f"  [error] metadata batch: {type(exc).__name__}: {exc}")
                break
        return []

    def parse_atom_feed(
        self,
        xml_text: str,
        *,
        fallback_category: str = "",
    ) -> list[PaperMetadata]:
        """Parse an arXiv Atom XML response into PaperMetadata instances."""
        papers: list[PaperMetadata] = []
        try:
            root = ET.fromstring(xml_text)
        except ET.ParseError:
            return papers

        for entry in root.findall("a:entry", _ATOM_NS):
            raw_id = entry.findtext("a:id", default="", namespaces=_ATOM_NS).strip()
            if not raw_id:
                continue
            abs_url = raw_id.replace("http://", "https://", 1)
            arxiv_id = (
                abs_url.rsplit("/abs/", 1)[-1]
                if "/abs/" in abs_url
                else abs_url.rsplit("/", 1)[-1]
            )
            if not arxiv_id:
                continue

            authors = [
                a.findtext("a:name", default="", namespaces=_ATOM_NS).strip()
                for a in entry.findall("a:author", _ATOM_NS)
            ]
            categories = [
                c.attrib.get("term", "")
                for c in entry.findall("a:category", _ATOM_NS)
                if c.attrib.get("term")
            ]
            prim = entry.find("arxiv:primary_category", _ATOM_NS)
            primary_cat = (
                prim.attrib.get("term", "")
                if prim is not None
                else (categories[0] if categories else fallback_category)
            )
            doc_url = self._pdf_template.format(id=arxiv_id)
            papers.append(
                PaperMetadata(
                    arxiv_id=arxiv_id,
                    title=" ".join(
                        entry.findtext("a:title", default="", namespaces=_ATOM_NS).split()
                    ),
                    abstract=" ".join(
                        entry.findtext("a:summary", default="", namespaces=_ATOM_NS).split()
                    ),
                    authors=[a for a in authors if a],
                    primary_category=primary_cat,
                    all_categories=categories,
                    published=entry.findtext("a:published", default="", namespaces=_ATOM_NS),
                    url=abs_url,
                    document_url=doc_url,
                )
            )
        return papers
