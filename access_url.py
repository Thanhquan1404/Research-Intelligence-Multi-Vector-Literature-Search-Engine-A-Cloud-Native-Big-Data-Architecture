"""Step 3 — access the document storage for each source.

arxiv         -> download PDF, extract full text with pypdf
stackexchange -> GET /questions/{ids}?filter=withbody, take the `body` field
mastodon      -> GET https://{api_host}/api/v1/statuses/{id}, take `content`

Writes raw artifacts to data/raw_responses/ and cleaned text to data/extracted/.
"""
import hashlib
import html as html_mod
import json
import re
import time
from collections import defaultdict
from pathlib import Path

import requests

from config import (
    TIMEOUT, PDF_TIMEOUT, USER_AGENT,
    RAW_DIR, EXTRACTED_DIR, URLS_DIR,
    PER_SOURCE_LIMIT, ARXIV_PDF_TEMPLATE, ARXIV_SLEEP_SECONDS,
    SE_FILTER, STRIP_CODE_BLOCKS,
)


# ── helpers ───────────────────────────────────────────────────────────────
def _slug(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9_-]+", "_", str(text))[:40].strip("_") or "x"


def _digest(text: str) -> str:
    return hashlib.sha1(text.encode()).hexdigest()[:10]


def strip_html(html_str: str, drop_code: bool = False) -> str:
    if not html_str:
        return ""
    try:
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html_str, "html.parser")
        if drop_code:
            for tag in soup(["pre", "code"]):
                tag.decompose()
        return soup.get_text(separator="\n").strip()
    except ImportError:                       # graceful fallback
        text = re.sub(r"<[^>]+>", " ", html_str)
        return html_mod.unescape(re.sub(r"\s+", " ", text)).strip()


def extract_pdf_text(pdf_path: Path) -> str:
    try:
        from pypdf import PdfReader
    except ImportError:
        return "[pypdf not installed — run: pip install pypdf]"
    try:
        reader = PdfReader(str(pdf_path))
        pages = [(p.extract_text() or "") for p in reader.pages]
        return "\n\n".join(pages).strip()
    except Exception as exc:
        return f"[PDF extraction failed: {type(exc).__name__}: {exc}]"


def _save_text(source: str, native_id: str, text: str) -> Path:
    path = EXTRACTED_DIR / f"{source}_{_slug(native_id)}.txt"
    path.write_text(text, encoding="utf-8")
    return path


# ── per-source document fetchers ──────────────────────────────────────────
def fetch_arxiv_document(rec: dict) -> dict:
    arxiv_id = rec["source_native_id"]
    pdf_url  = ARXIV_PDF_TEMPLATE.format(id=arxiv_id)
    out = {"source": "arxiv", "native_id": arxiv_id,
            "title": rec.get("title", ""),                    
           "document_url": pdf_url, "status": None, "error": None,
           "raw_path": None, "text_path": None, "chars": 0}
    try:
        r = requests.get(pdf_url, timeout=PDF_TIMEOUT, allow_redirects=True,
                         headers={"User-Agent": USER_AGENT})
        out["status"] = r.status_code
        r.raise_for_status()
        if not r.content.startswith(b"%PDF"):
            raise ValueError("response is not a PDF (likely a redirect/captcha)")

        raw = RAW_DIR / f"arxiv_{_slug(arxiv_id)}_{_digest(pdf_url)}.pdf"
        raw.write_bytes(r.content)
        out["raw_path"] = str(raw)

        text = extract_pdf_text(raw)
        out["text_path"] = str(_save_text("arxiv", arxiv_id, text))
        out["chars"] = len(text)
    except Exception as exc:
        out["error"] = f"{type(exc).__name__}: {exc}"
    return out


def fetch_stackexchange_batch(records: list[dict]) -> list[dict]:
    """One API call for all SE question IDs — filter=withbody returns `body`."""
    if not records:
        return []
    ids = ";".join(r["source_native_id"] for r in records)
    url = f"https://api.stackexchange.com/2.3/questions/{ids}"
    out: list[dict] = []
    try:
        r = requests.get(url,
                         params={"site": "stackoverflow", "filter": SE_FILTER},
                         timeout=TIMEOUT)
        r.raise_for_status()
        payload = r.json()
        by_id = {str(item["question_id"]): item for item in payload.get("items", [])}

        # persist the whole batch response once
        raw = RAW_DIR / f"stackexchange_{_digest(ids)}.json"
        raw.write_text(json.dumps(payload, indent=2, ensure_ascii=False),
                       encoding="utf-8")

        for rec in records:
            qid  = rec["source_native_id"]
            item = by_id.get(qid)
            entry = {"source": "stackexchange", "native_id": qid,
                     "document_url": url, "status": 200, "error": None,
                     "raw_path": str(raw), "text_path": None, "chars": 0}
            if not item:
                entry["error"] = "question_id missing from API response"
                out.append(entry); continue
            text = strip_html(item.get("body", ""), drop_code=STRIP_CODE_BLOCKS)
            entry["text_path"] = str(_save_text("stackexchange", qid, text))
            entry["chars"] = len(text)
            out.append(entry)
    except Exception as exc:
        for rec in records:
            out.append({"source": "stackexchange",
                        "native_id": rec["source_native_id"],
                        "document_url": url, "status": None,
                        "error": f"{type(exc).__name__}: {exc}",
                        "raw_path": None, "text_path": None, "chars": 0})
    return out


def fetch_mastodon_document(rec: dict) -> dict:
    host = rec["api_host"]
    sid  = rec["source_native_id"]
    url  = f"https://{host}/api/v1/statuses/{sid}"
    out = {"source": "mastodon", "native_id": sid, "document_url": url,
           "status": None, "error": None, "raw_path": None,
           "text_path": None, "chars": 0}
    try:
        r = requests.get(url, timeout=TIMEOUT,
                         headers={"User-Agent": USER_AGENT})
        out["status"] = r.status_code
        r.raise_for_status()
        data = r.json()

        raw = RAW_DIR / f"mastodon_{_slug(sid)}_{_digest(url)}.json"
        raw.write_text(json.dumps(data, indent=2, ensure_ascii=False),
                       encoding="utf-8")
        out["raw_path"] = str(raw)

        content = data.get("content", "")
        # drop the quote-inline block that duplicates quoted text
        content = re.sub(r'<p class="quote-inline">.*?</p>', "",
                         content, flags=re.S)
        text = strip_html(content)
        out["text_path"] = str(_save_text("mastodon", sid, text))
        out["chars"] = len(text)
    except Exception as exc:
        out["error"] = f"{type(exc).__name__}: {exc}"
    return out


# ── dispatcher ────────────────────────────────────────────────────────────
def access_all(urls_file: Path = URLS_DIR / "ai_post_urls.json") -> list[dict]:
    records = json.loads(Path(urls_file).read_text())
    by_source: dict[str, list[dict]] = defaultdict(list)
    for rec in records:
        if len(by_source[rec["source"]]) < PER_SOURCE_LIMIT:
            by_source[rec["source"]].append(rec)

    results: list[dict] = []

    for i, rec in enumerate(by_source.get("arxiv", [])):
        print(f"  arXiv PDF {i+1}/{len(by_source['arxiv'])}: {rec['source_native_id']}")
        results.append(fetch_arxiv_document(rec))
        time.sleep(ARXIV_SLEEP_SECONDS)

    print(f"  Stack Exchange batch: {len(by_source.get('stackexchange', []))} IDs")
    results.extend(fetch_stackexchange_batch(by_source.get("stackexchange", [])))

    for i, rec in enumerate(by_source.get("mastodon", [])):
        print(f"  Mastodon {i+1}/{len(by_source['mastodon'])}: {rec['source_native_id']}")
        results.append(fetch_mastodon_document(rec))

    log = RAW_DIR / "access_log.json"
    log.write_text(json.dumps(results, indent=2, ensure_ascii=False))
    print(f"\nAccess log → {log}")
    for r in results:
        mark = "OK" if r["error"] is None else "ERR"
        print(f"  [{mark}] {r['source']:13} {r['native_id']:20} "
              f"{r['chars']:>6} chars  {r['text_path'] or r['error']}")
    return results


"""Step 3 — access the document storage for each source."""
import hashlib
import html as html_mod
import json
import re
from collections import defaultdict
from pathlib import Path

import requests
from bs4 import BeautifulSoup, NavigableString

from config import (
    TIMEOUT, PDF_TIMEOUT, USER_AGENT,
    RAW_DIR, EXTRACTED_DIR, URLS_DIR, PER_SOURCE_LIMIT,
    ARXIV_PDF_TEMPLATE, ARXIV_SLEEP_SECONDS,
    SE_FILTER, STRIP_CODE_BLOCKS,
    MASTODON_STRIP_SELECTORS, MASTODON_URL_MODE, SE_URL_MODE,
)


# ── generic HTML → structured text ────────────────────────────────────────
_URL_RE = re.compile(r"https?://([^/\s]+)(?:/[^\s]*)?", re.IGNORECASE)
_BLOCK_TAGS = ["p", "div", "h1", "h2", "h3", "h4", "h5", "h6",
               "li", "blockquote", "tr", "td", "pre"]


def html_to_text(html_str: str,
                 strip_selectors: list[str] | None = None,
                 drop_code_blocks: bool = False,
                 url_mode: str = "keep") -> str:
    """Convert an HTML fragment into clean text.

    - strip_selectors: CSS selectors whose tags are removed entirely.
    - drop_code_blocks: True → remove <pre>/<code>; False → mark as [CODE]…[/CODE].
    - url_mode: "keep" | "domain" (https://x.com/y → [URL:x.com]) | "drop".
    """
    if not html_str:
        return ""

    soup = BeautifulSoup(html_str, "html.parser")

    # 1. remove scripts/styles
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()

    # 2. remove source-specific noise (hashtags, mentions, quote-inline, spans)
    for sel in strip_selectors or []:
        for tag in soup.select(sel):
            tag.decompose()

    # 3. code handling
    if drop_code_blocks:
        for tag in soup.find_all(["pre", "code"]):
            tag.decompose()
    else:
        for pre in soup.find_all("pre"):
            pre.insert_before(NavigableString("\n[CODE]\n"))
            pre.insert_after(NavigableString("\n[/CODE]\n"))
        for code in soup.find_all("code"):
            code.insert_before(NavigableString("`"))
            code.insert_after(NavigableString("`"))

    # 4. <br> → single newline
    for br in soup.find_all("br"):
        br.replace_with(NavigableString("\n"))

    # 5. block-level paragraph breaks
    for tag_name in _BLOCK_TAGS:
        for tag in soup.find_all(tag_name):
            tag.insert_before(NavigableString("\n\n"))
            tag.insert_after(NavigableString("\n\n"))

    # 6. unwrap remaining <a> — merge inner spans into one string
    for a in soup.find_all("a"):
        merged = a.get_text(separator="")  # ← no separator → "https://www.youtube.com/…"
        a.replace_with(NavigableString(merged))

    # 7. extract with space separator (space is safe now that block breaks exist)
    text = soup.get_text(separator=" ")

    # 8. normalise whitespace
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n ", "\n", text)
    text = re.sub(r" \n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)

    # 9. URL handling
    if url_mode == "drop":
        text = _URL_RE.sub("", text)
    elif url_mode == "domain":
        text = _URL_RE.sub(lambda m: f"[URL:{m.group(1)}]", text)

    # 10. final trim
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


# ── helpers (unchanged) ───────────────────────────────────────────────────
def _slug(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9_-]+", "_", str(text))[:40].strip("_") or "x"


def _digest(text: str) -> str:
    return hashlib.sha1(text.encode()).hexdigest()[:10]


def _save_text(source: str, native_id: str, text: str) -> Path:
    path = EXTRACTED_DIR / f"{source}_{_slug(native_id)}.txt"
    path.write_text(text, encoding="utf-8")
    return path


def extract_pdf_text(pdf_path: Path) -> str:
    try:
        from pypdf import PdfReader
    except ImportError:
        return "[pypdf not installed — run: pip install pypdf]"
    try:
        reader = PdfReader(str(pdf_path))
        return "\n\n".join((p.extract_text() or "") for p in reader.pages).strip()
    except Exception as exc:
        return f"[PDF extraction failed: {type(exc).__name__}: {exc}]"


# ── per-source document fetchers ──────────────────────────────────────────
def fetch_arxiv_document(rec: dict) -> dict:
    arxiv_id = rec["source_native_id"]
    pdf_url  = ARXIV_PDF_TEMPLATE.format(id=arxiv_id)
    out = {"source": "arxiv", "native_id": arxiv_id,
           "document_url": pdf_url, "status": None, "error": None,
           "raw_path": None, "text_path": None, "chars": 0}
    try:
        r = requests.get(pdf_url, timeout=PDF_TIMEOUT, allow_redirects=True,
                         headers={"User-Agent": USER_AGENT})
        out["status"] = r.status_code
        r.raise_for_status()
        if not r.content.startswith(b"%PDF"):
            raise ValueError("response is not a PDF")
        raw = RAW_DIR / f"arxiv_{_slug(arxiv_id)}_{_digest(pdf_url)}.pdf"
        raw.write_bytes(r.content)
        out["raw_path"] = str(raw)
        text = extract_pdf_text(raw)
        out["text_path"] = str(_save_text("arxiv", arxiv_id, text))
        out["chars"] = len(text)
    except Exception as exc:
        out["error"] = f"{type(exc).__name__}: {exc}"
    return out


def fetch_stackexchange_batch(records: list[dict]) -> list[dict]:
    if not records:
        return []
    ids = ";".join(r["source_native_id"] for r in records)
    url = f"https://api.stackexchange.com/2.3/questions/{ids}"
    out: list[dict] = []
    try:
        r = requests.get(url,
                         params={"site": "stackoverflow", "filter": SE_FILTER},
                         timeout=TIMEOUT)
        r.raise_for_status()
        payload = r.json()
        by_id = {str(item["question_id"]): item
                 for item in payload.get("items", [])}

        raw = RAW_DIR / f"stackexchange_{_digest(ids)}.json"
        raw.write_text(json.dumps(payload, indent=2, ensure_ascii=False),
                       encoding="utf-8")

        for rec in records:
            qid  = rec["source_native_id"]
            item = by_id.get(qid)
            entry = {"source": "stackexchange", "native_id": qid,
                     "document_url": url, "status": 200, "error": None,
                     "raw_path": str(raw), "text_path": None, "chars": 0}
            if not item:
                entry["error"] = "question_id missing from API response"
                out.append(entry); continue
            text = html_to_text(item.get("body", ""),
                                drop_code_blocks=STRIP_CODE_BLOCKS,
                                url_mode=SE_URL_MODE)
            entry["text_path"] = str(_save_text("stackexchange", qid, text))
            entry["chars"] = len(text)
            out.append(entry)
    except Exception as exc:
        for rec in records:
            out.append({"source": "stackexchange",
                        "native_id": rec["source_native_id"],
                        "document_url": url, "status": None,
                        "error": f"{type(exc).__name__}: {exc}",
                        "raw_path": None, "text_path": None, "chars": 0})
    return out


def fetch_mastodon_document(rec: dict) -> dict:
    host = rec["api_host"]
    sid  = rec["source_native_id"]
    url  = f"https://{host}/api/v1/statuses/{sid}"
    out = {"source": "mastodon", "native_id": sid, "document_url": url,
           "status": None, "error": None, "raw_path": None,
           "text_path": None, "chars": 0}
    try:
        r = requests.get(url, timeout=TIMEOUT,
                         headers={"User-Agent": USER_AGENT})
        out["status"] = r.status_code
        r.raise_for_status()
        data = r.json()

        raw = RAW_DIR / f"mastodon_{_slug(sid)}_{_digest(url)}.json"
        raw.write_text(json.dumps(data, indent=2, ensure_ascii=False),
                       encoding="utf-8")
        out["raw_path"] = str(raw)

        text = html_to_text(
            data.get("content", ""),
            strip_selectors=MASTODON_STRIP_SELECTORS,
            url_mode=MASTODON_URL_MODE,
        )
        out["text_path"] = str(_save_text("mastodon", sid, text))
        out["chars"] = len(text)
    except Exception as exc:
        out["error"] = f"{type(exc).__name__}: {exc}"
    return out


def access_all(urls_file: Path = URLS_DIR / "ai_post_urls.json") -> list[dict]:
    records = json.loads(Path(urls_file).read_text())
    by_source: dict[str, list[dict]] = defaultdict(list)
    for rec in records:
        if len(by_source[rec["source"]]) < PER_SOURCE_LIMIT:
            by_source[rec["source"]].append(rec)

    results: list[dict] = []
    for i, rec in enumerate(by_source.get("arxiv", [])):
        print(f"  arXiv PDF {i+1}/{len(by_source['arxiv'])}: {rec['source_native_id']}")
        results.append(fetch_arxiv_document(rec))
        time.sleep(ARXIV_SLEEP_SECONDS)

    print(f"  Stack Exchange batch: {len(by_source.get('stackexchange', []))} IDs")
    results.extend(fetch_stackexchange_batch(by_source.get("stackexchange", [])))

    for i, rec in enumerate(by_source.get("mastodon", [])):
        print(f"  Mastodon {i+1}/{len(by_source['mastodon'])}: {rec['source_native_id']}")
        results.append(fetch_mastodon_document(rec))

    log = RAW_DIR / "access_log.json"
    log.write_text(json.dumps(results, indent=2, ensure_ascii=False))
    print(f"\nAccess log → {log}")
    for r in results:
        mark = "OK" if r["error"] is None else "ERR"
        print(f"  [{mark}] {r['source']:13} {r['native_id']:20} "
              f"{r['chars']:>6} chars  {r['text_path'] or r['error']}")
    return results


if __name__ == "__main__":
    access_all()