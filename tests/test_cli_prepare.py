from pathlib import Path

from video_factory import cli
from video_factory.ledger import Ledger
from video_factory.sources import SourcePacket


def test_prepare_creates_pending_draft_and_is_idempotent(tmp_path: Path, monkeypatch):
    database = tmp_path / "factory.sqlite3"
    output = tmp_path / "scripts"
    ledger = Ledger(database)
    ledger.add_topic("A reported story", "https://news.example/story", "feed")
    packet = SourcePacket(
        "https://news.example/story",
        "A reported story",
        "Summary",
        ("Officials announced a new public project on Monday. The project will connect several districts across the city.",),
    )
    monkeypatch.setattr(cli, "fetch_source", lambda url: packet)

    assert cli.prepare(database, output, 5) == 0
    scripts = ledger.pending_scripts()
    assert len(scripts) == 1
    assert scripts[0]["status"] == "pending_review"
    saved_file = output / f"script-{scripts[0]['script_id']}.md"
    assert saved_file.exists()
    assert "NOT FACT-CHECKED" in saved_file.read_text(encoding="utf-8")

    assert cli.prepare(database, output, 5) == 0
    assert len(ledger.pending_scripts()) == 1


def test_prepare_records_failures_without_creating_script(tmp_path: Path, monkeypatch):
    database = tmp_path / "factory.sqlite3"
    ledger = Ledger(database)
    ledger.add_topic("Unreachable story", "https://news.example/missing", "feed")

    def fail(_url):
        raise RuntimeError("network unavailable")

    monkeypatch.setattr(cli, "fetch_source", fail)
    assert cli.prepare(database, tmp_path / "scripts", 5) == 2
    assert ledger.pending_scripts() == []


def test_prepare_rejects_unreasonable_limit(tmp_path: Path):
    assert cli.prepare(tmp_path / "factory.sqlite3", tmp_path / "scripts", 21) == 1
