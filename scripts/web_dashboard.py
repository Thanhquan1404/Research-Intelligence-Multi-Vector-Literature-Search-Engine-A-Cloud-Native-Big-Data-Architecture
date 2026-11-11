#!/usr/bin/env python3
"""FastAPI + Server-Sent Events web dashboard monitoring arXiv pipeline JSONL logs."""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

if __package__ is None:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
import _bootstrap  # noqa: E402, F401

from fastapi import FastAPI  # noqa: E402
from fastapi.responses import HTMLResponse, StreamingResponse  # noqa: E402

from shared.config import get_settings  # noqa: E402

_SETTINGS = get_settings()
app = FastAPI(title="arXiv Pipeline Web Dashboard")
app.state.events_dir = _SETTINGS.events_dir


@app.get("/")
async def index() -> HTMLResponse:
    """Serve the live SSE dashboard page."""
    return HTMLResponse(INDEX_HTML)


@app.get("/stream")
async def stream() -> StreamingResponse:
    """Stream new JSONL telemetry lines as Server-Sent Events."""
    events_dir: Path = app.state.events_dir

    async def gen():
        fh = None
        inode = None
        while True:
            try:
                if not events_dir.exists():
                    await asyncio.sleep(1)
                    continue
                files = sorted(events_dir.glob("events_*.jsonl"))
                if not files:
                    await asyncio.sleep(1)
                    continue
                path = files[-1]
                st = path.stat()
                if fh is None or st.st_ino != inode:
                    if fh:
                        fh.close()
                    fh = path.open("r", encoding="utf-8")
                    inode = st.st_ino
                    fh.seek(0, 2)
                line = fh.readline()
                if line:
                    yield f"data: {line.strip()}\n\n"
                else:
                    await asyncio.sleep(0.2)
            except Exception:
                await asyncio.sleep(1)

    return StreamingResponse(gen(), media_type="text/event-stream")


INDEX_HTML = """<!doctype html>
<html><head><meta charset="utf-8"><title>arXiv Pipeline</title>
<style>
  body{font:14px/1.4 system-ui,sans-serif;max-width:1100px;margin:2rem auto;padding:0 1rem;background:#0d1117;color:#c9d1d9}
  h1{font-size:1.05rem;margin:0 0 1rem;font-weight:500}
  .strip{font-family:monospace;font-size:1.5rem;letter-spacing:4px;margin:1rem 0;min-height:1.6em}
  .p{color:#6e7681}.r{color:#58a6ff;animation:pulse 1s infinite}.a{color:#3fb950}
  .f{color:#d29922}.q{color:#f85149}
  table{width:100%;border-collapse:collapse;margin:1rem 0;font-family:monospace;font-size:.85rem}
  th,td{text-align:left;padding:6px 10px;border-bottom:1px solid #30363d;white-space:nowrap}
  th{color:#8b949e;font-weight:normal}
  td:nth-child(6){white-space:normal;color:#8b949e;max-width:380px;overflow:hidden;text-overflow:ellipsis}
  .footer{color:#8b949e;padding:1rem 0;font-family:monospace}
  @keyframes pulse{50%{opacity:.4}}
</style></head><body>
<h1>arXiv Pipeline · <span id="run">—</span> · <span id="count">0/0</span> · <span id="elapsed">0s</span></h1>
<div class="strip" id="strip"></div>
<table><thead><tr><th>ID</th><th>Status</th><th>Time</th><th>Sec</th><th>Chars</th><th>Reason</th></tr></thead>
<tbody id="papers"></tbody></table>
<div class="footer" id="footer">—</div>
<script>
const papers=new Map();let run=null,total=0,startedAt=null,completed=false;
function handle(e){
  if(e.type==='run.started'&&e.run_id!==run){papers.clear();run=e.run_id;total=e.total;startedAt=Date.now();completed=false;}
  else if(e.type==='paper.discovered'){if(!papers.has(e.doc_id))papers.set(e.doc_id,{id:e.doc_id.replace('arxiv_',''),status:'pending',time:0,sec:0,chars:0,reason:'queued'});}
  else if(e.type==='paper.fetch.completed'){const p=papers.get(e.doc_id);if(p){p.chars=e.chars||0;p.status='running';p.reason='extract sections';}}
  else if(e.type==='paper.sections.extracted'){const p=papers.get(e.doc_id);if(p){p.sec=e.count||0;p.reason='classify roles';}}
  else if(e.type==='paper.gate.evaluated'){const p=papers.get(e.doc_id);if(p){p.status=e.status;p.reason=(e.reasons||[]).join(', ')||'gate ok';}}
  else if(e.type==='paper.completed'){const p=papers.get(e.doc_id);if(p){p.time=e.duration_s||0;if(e.reasons)p.reason=e.reasons.join(', ')||'—';}}
  else if(e.type==='run.completed'){completed=true;}
  render();
}
const I={pending:'·',running:'●',accepted:'✓',flagged:'⚠',quarantined:'✗'};
const C={pending:'p',running:'r',accepted:'a',flagged:'f',quarantined:'q'};
function render(){
  document.getElementById('run').textContent=run||'—';
  const arr=[...papers.values()];
  const done=arr.filter(p=>['accepted','flagged','quarantined'].includes(p.status)).length;
  document.getElementById('count').textContent=`${done}/${total||arr.length}`;
  document.getElementById('elapsed').textContent=startedAt?`${((Date.now()-startedAt)/1000).toFixed(1)}s`:'0s';
  document.getElementById('strip').innerHTML=arr.map(p=>`<span class="${C[p.status]||'p'}">${I[p.status]||'?'}</span>`).join('');
  document.getElementById('papers').innerHTML=arr.map(p=>`<tr>
    <td>${p.id}</td><td class="${C[p.status]||'p'}">${p.status.toUpperCase()}</td>
    <td>${p.time?p.time.toFixed(1)+'s':'—'}</td><td>${p.sec||'—'}</td>
    <td>${p.chars?Math.round(p.chars/1000)+'K':'—'}</td><td>${p.reason||'—'}</td></tr>`).join('');
  const c={accepted:0,flagged:0,quarantined:0};arr.forEach(p=>{if(c[p.status]!==undefined)c[p.status]++;});
  const rate=startedAt&&done?(done/((Date.now()-startedAt)/1000)):0;
  const eta=rate>0?Math.ceil(((total||arr.length)-done)/rate):0;
  document.getElementById('footer').innerHTML=
    `<span class="a">✓ ${c.accepted}</span> · <span class="f">⚠ ${c.flagged}</span> · <span class="q">✗ ${c.quarantined}</span> · ${rate.toFixed(2)} p/s · ETA ${eta}s`;
}
setInterval(render,500);
const es=new EventSource('/stream');
es.onmessage=e=>{try{handle(JSON.parse(e.data));}catch(_){}};
</script></body></html>"""


def build_parser() -> argparse.ArgumentParser:
    settings = get_settings()
    parser = argparse.ArgumentParser(
        prog="web_dashboard.py",
        description="Start the FastAPI + Server-Sent Events web dashboard for arXiv pipeline telemetry.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=f"""Defaults:
  --host         127.0.0.1
  --port         8765
  --events-dir   {settings.events_dir}

Examples:
  python scripts/web_dashboard.py
  python scripts/web_dashboard.py --host 0.0.0.0 --port 9000
  uvicorn scripts.web_dashboard:app --reload --port 8765
""",
    )
    parser.add_argument(
        "--host",
        default="127.0.0.1",
        help="Bind host address (default: 127.0.0.1).",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8765,
        help="HTTP listen port (default: 8765).",
    )
    parser.add_argument(
        "--events-dir",
        type=Path,
        default=settings.events_dir,
        help=f"Directory containing events_*.jsonl logs (default: {settings.events_dir}).",
    )
    parser.add_argument(
        "--reload",
        action="store_true",
        help="Enable Uvicorn auto-reload for development.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    import uvicorn

    app.state.events_dir = args.events_dir
    if args.reload:
        uvicorn.run("scripts.web_dashboard:app", host=args.host, port=args.port, reload=True)
    else:
        uvicorn.run(app, host=args.host, port=args.port)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
