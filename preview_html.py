"""Render data/preview.html — per-source cards with the first 2 000 chars."""
import html as html_mod
import json

from config import RAW_DIR, EXTRACTED_DIR, DATA_DIR


def main() -> None:
    log = json.loads((RAW_DIR / "access_log.json").read_text())
    cards = []
    for rec in log:
        text = ""
        if rec.get("text_path"):
            try:
                text = open(rec["text_path"], encoding="utf-8").read()[:2000]
            except Exception:
                pass
        cards.append(f"""
        <div class="card">
          <h2>{html_mod.escape(rec['source'])} · {html_mod.escape(str(rec['native_id']))}</h2>
          <p class="meta">{rec['chars']} chars · {html_mod.escape(rec.get('document_url',''))}</p>
          <pre>{html_mod.escape(text) or '(no extracted text)'}</pre>
        </div>""")

    out = DATA_DIR / "preview.html"
    out.write_text(f"""<!doctype html><html><head><meta charset="utf-8">
    <title>Document access preview</title>
    <style>
      body{{font:14px/1.5 system-ui,sans-serif;max-width:960px;margin:2rem auto;padding:0 1rem}}
      .card{{border:1px solid #ddd;border-radius:8px;padding:1rem;margin:1rem 0}}
      h2{{font-size:1rem;margin:0 0 .25rem}} .meta{{color:#666;font-size:.8rem;margin:0 0 .5rem}}
      pre{{white-space:pre-wrap;background:#f7f7f7;padding:.75rem;border-radius:4px;max-height:22rem;overflow:auto}}
    </style></head><body><h1>Extracted documents ({len(cards)})</h1>
    {''.join(cards)}</body></html>""")
    print(f"Preview → {out}")


if __name__ == "__main__":
    main()