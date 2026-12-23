"""Static, printable review brief. Evidence and model text are never markup."""
from html import escape


def render(report, history):
    rows = report["rows"]
    accounts = {r["account"] for r in rows if r["state"] != "Design gap"}
    supported = sum(r["state"] == "Supported" for r in rows)
    gaps = sum(r["state"] == "Design gap" for r in rows)
    decision = history[-1][2] if history else "Awaiting review"
    cards = []
    for r in sorted(rows, key=lambda r: r["state"] == "Supported"):
        style = "ok" if r["state"] == "Supported" else "flag"
        refs = " · ".join(r["refs"])
        context = escape(r.get("context", ""))
        note = f'<aside>Suggested context · {context}</aside>' if context else ""
        cards.append(f"""<article class="{style}">
        <strong>{escape(r['account'])}</strong><b>{escape(r['state'])}</b>
        <h3>{escape(r['issue'])}</h3>{escape(r['action'])}
        {note}<footer>{escape(refs)}</footer></article>""")
    log = "".join("<p>" + " · ".join(map(escape, event)) + "</p>" for event in history)
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>Control review | {escape(report['case'])}</title>
<style>
body{{margin:0 auto;padding:5vw;max-width:920px;background:#f2f5f7;color:#162f40;
font:16px/1.55 system-ui;overflow-wrap:anywhere}}
header{{background:#123649;color:white;padding:30px;border-radius:14px}}
h1{{line-height:1.15;margin:16px 0}}small{{letter-spacing:.14em;color:#9fe1d0}}
section,main{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,310px),1fr));gap:14px}}
section{{margin:18px 0}}section div,article{{background:white;padding:20px;border-radius:10px}}
article{{border-top:4px solid #ba531a;break-inside:avoid}}
.ok{{border-color:#13816d}}b{{float:right;color:#983709}}.ok b{{color:#116958}}
aside{{margin-top:16px;background:#eef4fa;padding:10px}}footer{{margin-top:16px;color:#4b6071;font:13px/1.6 monospace}}
@media print{{header,small{{background:white;color:black}}}}
</style><body><header><small>ACCESS ASSURANCE / {escape(report['quarter'])}</small>
<h1>{escape(report['case'])}</h1>Evidence through {escape(report['as_of'])} · {escape(decision)}</header>
<section><div><strong>{supported} / {len(accounts)}</strong> accounts supported</div>
<div><strong>{gaps}</strong> policy design gaps</div></section>
<h2>Evidence review</h2>
<p>Check each source reference against the input file. Suggested context is untrusted.
Only the reviewer can decide whether to accept the assessment.</p>
<main>{''.join(cards)}</main><h2>Review history</h2>{log or 'No decision attached.'}
<footer>Model · {escape(report['model'])}<br>Input SHA-256 · {escape(report['source_sha256'])}</footer></body></html>"""
