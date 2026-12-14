from pathlib import Path

from video_factory import cli
from video_factory.ledger import Ledger


def _approved_database(path: Path, approved: bool = True) -> int:
    ledger = Ledger(path)
    script_id = ledger.save_script_draft(
        "Test story", "https://example.com/story", "Draft content"
    )
    if approved:
        ledger.review_script(script_id, "approved", "Checked", "Final reviewed narration.")
    return script_id


def test_render_uses_approved_narration_and_creates_video(tmp_path, monkeypatch, capsys):
    database = tmp_path / "factory.sqlite3"
    script_id = _approved_database(database)
    calls = {}

    monkeypatch.setattr(cli, "wav_duration", lambda path: 12.5)

    def fake_write_srt(text, duration, output):
        calls["subtitle"] = (text, duration, output)
        return Path(output)

    def fake_render(image, audio, output, **kwargs):
        calls["render"] = (image, audio, output, kwargs)
        return Path(output)

    monkeypatch.setattr(cli, "write_srt", fake_write_srt)
    monkeypatch.setattr(cli, "render_vertical_video", fake_render)

    result = cli.render(
        database, script_id, tmp_path / "background.png",
        tmp_path / "voice.wav", tmp_path / "final.mp4", None, "ffmpeg",
    )

    assert result == 0
    assert calls["subtitle"][0] == "Final reviewed narration."
    assert calls["subtitle"][1] == 12.5
    assert calls["render"][3]["subtitle_path"] == tmp_path / "final.srt"
    assert "Video rendered" in capsys.readouterr().out


def test_render_refuses_pending_script_before_rendering(tmp_path, monkeypatch):
    database = tmp_path / "factory.sqlite3"
    script_id = _approved_database(database, approved=False)
    called = False

    def forbidden(*args, **kwargs):
        nonlocal called
        called = True
        raise AssertionError("render stage must not run")

    monkeypatch.setattr(cli, "wav_duration", forbidden)
    monkeypatch.setattr(cli, "write_srt", forbidden)
    monkeypatch.setattr(cli, "render_vertical_video", forbidden)

    result = cli.render(
        database, script_id, tmp_path / "background.png",
        tmp_path / "voice.wav", tmp_path / "final.mp4", None, "ffmpeg",
    )

    assert result == 1
    assert called is False
