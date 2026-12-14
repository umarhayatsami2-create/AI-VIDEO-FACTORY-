from pathlib import Path

import pytest

from video_factory.ledger import Ledger


def test_new_draft_requires_human_approval(tmp_path: Path):
    ledger = Ledger(tmp_path / "factory.sqlite3")
    script_id = ledger.save_script_draft("A story", "https://news.example/story", "Draft text")
    saved = ledger.get_script(script_id)
    assert saved is not None
    assert saved["status"] == "pending_review"
    with pytest.raises(PermissionError, match="human approval is required"):
        ledger.require_approved_script(script_id)


def test_approval_requires_final_narration_text(tmp_path: Path):
    ledger = Ledger(tmp_path / "factory.sqlite3")
    script_id = ledger.save_script_draft("A story", "https://news.example/story", "Draft text")
    with pytest.raises(ValueError, match="final narration"):
        ledger.review_script(script_id, "approved", "Reviewed")


def test_approval_unlocks_only_the_reviewed_narration(tmp_path: Path):
    ledger = Ledger(tmp_path / "factory.sqlite3")
    script_id = ledger.save_script_draft("A story", "https://news.example/story", "Draft text")
    final_text = "This is the final narration that was reviewed by a human."
    ledger.review_script(script_id, "approved", "Checked against primary source", final_text)
    approved = ledger.require_approved_script(script_id)
    assert approved["status"] == "approved"
    assert approved["review_note"] == "Checked against primary source"
    assert approved["approved_narration"] == final_text


def test_rejected_script_stays_blocked(tmp_path: Path):
    ledger = Ledger(tmp_path / "factory.sqlite3")
    script_id = ledger.save_script_draft("A story", "https://news.example/story", "Draft text")
    ledger.review_script(script_id, "rejected", "Insufficient evidence")
    with pytest.raises(PermissionError, match="rejected"):
        ledger.require_approved_script(script_id)


def test_invalid_review_decision_is_rejected(tmp_path: Path):
    ledger = Ledger(tmp_path / "factory.sqlite3")
    with pytest.raises(ValueError, match="decision"):
        ledger.review_script(1, "maybe")

def test_reviewed_script_cannot_be_decided_again(tmp_path: Path):
    ledger = Ledger(tmp_path / "factory.sqlite3")
    script_id = ledger.save_script_draft("A story", "https://news.example/story", "Draft text")
    ledger.review_script(script_id, "rejected", "Insufficient evidence")
    with pytest.raises(ValueError, match="already been reviewed"):
        ledger.review_script(script_id, "approved", "Changed mind", "Narration")
