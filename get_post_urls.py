"""Step 2 — fetch AI posts and extract their source-native document pointers."""
import json
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

import requests

from config import (
    TIMEOUT, USER_AGENT, URLS_DIR, PER_SOURCE_LIMIT,
    ARXIV_CATEGORIES, ARXIV_SLEEP_SECONDS, SE_TAGS,
    MASTODON_TAGS, MASTODON_INSTANCES,
)


def fetch_arxiv() -> list[dict]:
    out: list[dict] = []
    ns = {"a": "http://www.w3.org/2005/Atom"}
    for cat in ARXIV_CATEGORIES:
        if len(out) >= PER_SOURCE_LIMIT:
            break
        try:
            r = requests.get(
                "https://export.arxiv.org/api/query",
                params={"search_query": f"cat:{cat}",
                        "max_results": PER_SOURCE_LIMIT,
                        "sortBy": "submittedDate", "sortOrder": "descending"},
                timeout=TIMEOUT, headers={"User-Agent": USER_AGENT},
            )
            r.raise_for_status()
            for e in ET.fromstring(r.text).findall("a:entry", ns):
                if len(out) >= PER_SOURCE_LIMIT:
                    break
                abs_url = e.findtext("a:id", default="", namespaces=ns).replace(
                    "http://", "https://", 1)
                out.append({
                    "source": "arxiv",
                    "category": cat,
                    "source_native_id": abs_url.rsplit("/", 1)[-1],  # e.g. 2611.01234v1
                    "title": " ".join(e.findtext("a:title", default="",
                                                 namespaces=ns).split()),
                    "url": abs_url,                                  # landing page
                    "document_url": abs_url.replace("/abs/", "/pdf/") + ".pdf",
                    "published": e.findtext("a:published", default="",
                                            namespaces=ns),
                })
        except Exception as exc:
            print(f"  arxiv[{cat}] error: {type(exc).__name__}: {exc}")
        time.sleep(ARXIV_SLEEP_SECONDS)
    return out[:PER_SOURCE_LIMIT]


def fetch_stackexchange() -> list[dict]:
    out: list[dict] = []
    for tag in SE_TAGS:
        if len(out) >= PER_SOURCE_LIMIT:
            break
        try:
            r = requests.get(
                "https://api.stackexchange.com/2.3/questions",
                params={"site": "stackoverflow", "tagged": tag,
                        "pagesize": PER_SOURCE_LIMIT, "order": "desc",
                        "sort": "creation"},
                timeout=TIMEOUT,
            )
            r.raise_for_status()
            for item in r.json().get("items", []):
                if len(out) >= PER_SOURCE_LIMIT:
                    break
                out.append({
                    "source": "stackexchange",
                    "tag": tag,
                    "source_native_id": str(item["question_id"]),
                    "title": item["title"],
                    "url": item["link"],
                    "published": datetime.fromtimestamp(
                        item["creation_date"], tz=timezone.utc).isoformat(),
                })
        except Exception as exc:
            print(f"  stackexchange[{tag}] error: {type(exc).__name__}: {exc}")
    return out[:PER_SOURCE_LIMIT]


def fetch_mastodon() -> list[dict]:
    out: list[dict] = []
    for host in MASTODON_INSTANCES:
        for tag in MASTODON_TAGS:
            if len(out) >= PER_SOURCE_LIMIT:
                break
            try:
                r = requests.get(
                    f"https://{host}/api/v1/timelines/tag/{tag}"
                    f"?limit={PER_SOURCE_LIMIT}",
                    timeout=TIMEOUT, headers={"User-Agent": USER_AGENT},
                )
                if r.status_code != 200:
                    continue
                for s in r.json():
                    if len(out) >= PER_SOURCE_LIMIT:
                        break
                    out.append({
                        "source": "mastodon",
                        "api_host": host,          # ← where to call /statuses/{id}
                        "tag": tag,
                        "source_native_id": s["id"],
                        "title": None,
                        "url": s.get("url") or s.get("uri", ""),
                        "published": s.get("created_at", ""),
                    })
            except Exception as exc:
                print(f"  mastodon[{host}/{tag}] error: "
                      f"{type(exc).__name__}: {exc}")
        if out:
            break   # stop after first working instance
    return out[:PER_SOURCE_LIMIT]


def main() -> None:
    records: list[dict] = []
    print("Fetching arXiv …");           records += fetch_arxiv()
    print("Fetching Stack Exchange …");  records += fetch_stackexchange()
    print("Fetching Mastodon …");        records += fetch_mastodon()

    out = URLS_DIR / "ai_post_urls.json"
    out.write_text(json.dumps(records, indent=2, ensure_ascii=False))
    print(f"\nSaved {len(records)} records → {out}")
    for r in records:
        print(f"  [{r['source']:13}] {r['source_native_id']:20} {r['url']}")


if __name__ == "__main__":
    main()