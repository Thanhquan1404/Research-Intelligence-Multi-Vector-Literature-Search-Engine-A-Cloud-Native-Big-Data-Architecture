"""Step 1 — verify arXiv, Stack Exchange and Mastodon are reachable.

Writes data/health/health_check.json and exits non-zero on any FAIL.
"""
import json
import sys

import requests

from config import TIMEOUT, USER_AGENT, HEALTH_DIR


def check_arxiv() -> dict:
    try:
        r = requests.get(
            "https://export.arxiv.org/api/query",
            params={"search_query": "cat:cs.AI", "max_results": 1},
            timeout=TIMEOUT,
            headers={"User-Agent": USER_AGENT},
        )
        r.raise_for_status()
        ok = "<entry>" in r.text
        return {"source": "arxiv", "status": "OK" if ok else "FAIL",
                "http": r.status_code, "detail": f"{len(r.text)} bytes, entry={ok}"}
    except Exception as e:
        return {"source": "arxiv", "status": "FAIL",
                "detail": f"{type(e).__name__}: {e}"}


def check_stackexchange() -> dict:
    try:
        r = requests.get(
            "https://api.stackexchange.com/2.3/questions",
            params={"site": "stackoverflow", "tagged": "artificial-intelligence",
                    "pagesize": 1, "order": "desc", "sort": "activity"},
            timeout=TIMEOUT,
        )
        r.raise_for_status()
        items = r.json().get("items", [])
        return {"source": "stackexchange", "status": "OK",
                "http": r.status_code, "detail": f"{len(items)} item(s)"}
    except Exception as e:
        return {"source": "stackexchange", "status": "FAIL",
                "detail": f"{type(e).__name__}: {e}"}


def check_mastodon() -> dict:
    for host in ("mastodon.social", "fosstodon.org", "hachyderm.io"):
        try:
            r = requests.get(
                f"https://{host}/api/v1/timelines/tag/ai?limit=1",
                timeout=TIMEOUT,
                headers={"User-Agent": USER_AGENT},
            )
            if r.status_code == 200:
                return {"source": "mastodon", "status": "OK", "http": 200,
                        "detail": f"{host} returned {len(r.json())} status(es)"}
        except Exception:
            continue
    return {"source": "mastodon", "status": "FAIL",
            "detail": "all candidate instances failed"}


def main() -> None:
    results = [check_arxiv(), check_stackexchange(), check_mastodon()]
    out = HEALTH_DIR / "health_check.json"
    out.write_text(json.dumps(results, indent=2))
    print(json.dumps(results, indent=2))
    if any(r["status"] != "OK" for r in results):
        sys.exit(1)


if __name__ == "__main__":
    main()