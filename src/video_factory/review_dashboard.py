"""Build a portable, read-only HTML dashboard for human script review."""
from __future__ import annotations

from html import escape
from pathlib import Path
from urllib.parse import quote

from video_factory.ledger import Ledger


def render_dashboard(database: Path, output: Path) -> Path:
    ledger = Ledger(database)
    with ledger._connect() as db:
        rows = db.execute(
            """SELECT script_id, title, source_url, content, status, created_at,
                      reviewed_at, review_note
               FROM scripts ORDER BY script_id DESC LIMIT 100"""
        ).fetchall()

    cards: list[str] = []
    for row in rows:
        script_id = int(row["script_id"])
        title = escape(str(row["title"]))
        source = escape(str(row["source_url"]), quote=True)
        source_label = escape(str(row["source_url"]))
        content = escape(str(row["content"]))
        status = escape(str(row["status"]).replace("_", " ").title())
        created = escape(str(row["created_at"]))
        note = escape(str(row["review_note"] or ""))
        cards.append(
            f"""
            <article class="script">
              <div class="meta"><span class="status">{status}</span>
              <span>Script #{script_id}</span><span>Created {created}</span></div>
              <h2>{title}</h2>
              <p><a href="{source}" target="_blank" rel="noopener noreferrer">Open original source ↗</a></p>
              <details><summary>Read draft</summary><pre>{content}</pre></details>
              {f'<p class="note">Review note: {note}</p>' if note else ''}
            </article>"""
        )

    if not cards:
        cards.append('<p class="empty">No scripts have been prepared yet. Check back after the next research run.</p>')

    document = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>AI Video Factory — Script Review</title>
<style>
:root{{color-scheme:light dark;font-family:system-ui,sans-serif}}
body{{max-width:900px;margin:0 auto;padding:24px;line-height:1.55}}
header{{padding:18px 0 24px;border-bottom:1px solid #8886}}
h1{{font-size:1.8rem;margin:0 0 8px}}
.warning{{padding:12px;border-left:4px solid #c98b24;background:#c98b2418}}
.script{{border:1px solid #8886;border-radius:12px;padding:18px;margin:18px 0}}
.meta{{display:flex;gap:12px;flex-wrap:wrap;font-size:.85rem;opacity:.8}}
.status{{font-weight:700}}
pre{{white-space:pre-wrap;overflow-wrap:anywhere;font:inherit;padding:12px;background:#8882;border-radius:8px}}
a{{overflow-wrap:anywhere}}
.note{{font-size:.9rem;opacity:.8}}
.empty{{padding:20px}}
</style>
</head>
<body>
<header><h1>AI Video Factory — Script Review</h1>
<p>Read-only review dashboard · {len(rows)} most recent scripts</p></header>
<p class="warning"><strong>Important:</strong> Drafts are source-led and NOT fact-checked. Verify every factual claim against reliable independent sources. This page cannot approve or publish scripts.</p>
{''.join(cards)}
<footer><p>To record a decision, use the repository's Actions → Review a script workflow. Approval requires the final reviewed narration text. Never approve unchecked claims.</p></footer>
</body></html>"""
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(document, encoding="utf-8")
    return output
