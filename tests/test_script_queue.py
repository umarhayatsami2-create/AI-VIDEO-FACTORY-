from pathlib import Path

from video_factory.ledger import Ledger


def test_script_queue_deduplicates_by_source_and_lists_pending(tmp_path: Path):
    ledger = Ledger(tmp_path / "factory.sqlite3")
    url = "https://news.example/story"
    assert not ledger.has_script_for_source(url)
    first = ledger.save_script_draft("Story", url, "Draft")
    assert ledger.has_script_for_source(url)
    assert ledger.pending_scripts() == [{
        "script_id": first,
        "title": "Story",
        "source_url": url,
        "status": "pending_review",
        "created_at": ledger.get_script(first)["created_at"],
    }]
    ledger.review_script(first, "rejected", "Needs better evidence")
    assert ledger.pending_scripts() == []
