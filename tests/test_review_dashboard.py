from pathlib import Path

from video_factory.ledger import Ledger
from video_factory.review_dashboard import render_dashboard


def test_dashboard_contains_pending_script_and_source_link(tmp_path: Path):
    db = tmp_path / "factory.sqlite3"
    ledger = Ledger(db)
    ledger.save_script_draft(
        "A <reported> story",
        "https://news.example/story?a=1&b=2",
        "Draft <content>\nNOT FACT-CHECKED",
    )
    output = render_dashboard(db, tmp_path / "output" / "review.html")
    page = output.read_text(encoding="utf-8")
    assert "A &lt;reported&gt; story" in page
    assert "https://news.example/story?a=1&amp;b=2" in page
    assert "Draft &lt;content&gt;" in page
    assert "NOT fact-checked" in page or "NOT FACT-CHECKED" in page
    assert "cannot approve or publish" in page


def test_dashboard_handles_empty_queue(tmp_path: Path):
    output = render_dashboard(tmp_path / "factory.sqlite3", tmp_path / "review.html")
    assert "No scripts have been prepared yet" in output.read_text(encoding="utf-8")
