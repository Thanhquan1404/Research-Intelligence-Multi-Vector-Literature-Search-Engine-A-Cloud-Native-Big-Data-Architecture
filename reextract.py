"""Re-extract .txt from cached raw .json files — no network, no re-fetch."""
import json
from pathlib import Path

from config import (
    RAW_DIR, STRIP_CODE_BLOCKS,
    MASTODON_STRIP_SELECTORS, MASTODON_URL_MODE, SE_URL_MODE,
)
from access_url import html_to_text, _save_text


def reextract_mastodon(raw_path: Path) -> tuple[str, int]:
    data = json.loads(raw_path.read_text(encoding="utf-8"))
    text = html_to_text(
        data.get("content", ""),
        strip_selectors=MASTODON_STRIP_SELECTORS,
        url_mode=MASTODON_URL_MODE,
    )
    sid = data.get("id") or raw_path.stem
    path = _save_text("mastodon", str(sid), text)
    return str(path), len(text)


def reextract_stackexchange(raw_path: Path) -> list[tuple[str, int]]:
    payload = json.loads(raw_path.read_text(encoding="utf-8"))
    results: list[tuple[str, int]] = []
    for item in payload.get("items", []):
        qid = str(item["question_id"])
        text = html_to_text(item.get("body", ""),
                            drop_code_blocks=STRIP_CODE_BLOCKS,
                            url_mode=SE_URL_MODE)
        results.append((str(_save_text("stackexchange", qid, text)), len(text)))
    return results


def main() -> None:
    n_m, n_se = 0, 0
    for path in sorted(RAW_DIR.glob("*.json")):
        if path.name == "access_log.json":
            continue
        if path.name.startswith("mastodon_"):
            out, n = reextract_mastodon(path)
            print(f"  [mastodon]     {path.name} → {out} ({n} chars)")
            n_m += 1
        elif path.name.startswith("stackexchange_"):
            for out, n in reextract_stackexchange(path):
                print(f"  [stackexchange] {path.name} → {out} ({n} chars)")
                n_se += 1
    print(f"\nRe-extracted {n_m} Mastodon status(es) and {n_se} SE question(s).")


if __name__ == "__main__":
    main()