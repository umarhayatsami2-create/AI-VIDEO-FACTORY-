from pathlib import Path

import pytest

from video_factory.ledger import Ledger
from video_factory.production import produce_approved_video


def test_production_refuses_pending_script_before_generating_assets(tmp_path: Path):
    db = tmp_path / "factory.sqlite3"
    script_id = Ledger(db).save_script_draft(
        "Test story", "https://example.com/story", "Unreviewed draft"
    )
    with pytest.raises(PermissionError, match="human approval"):
        produce_approved_video(db, script_id, tmp_path / "voice.onnx", tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_production_uses_approved_narration_and_creates_all_stages(tmp_path: Path, monkeypatch):
    db = tmp_path / "factory.sqlite3"
    ledger = Ledger(db)
    script_id = ledger.save_script_draft(
        "Approved story", "https://example.com/story", "Unreviewed draft"
    )
    ledger.review_script(script_id, "approved", "Checked", "Final approved narration.")
    calls = []

    def artwork(title, output):
        calls.append(("artwork", title))
        Path(output).parent.mkdir(parents=True, exist_ok=True)
        Path(output).write_bytes(b"png")
        return Path(output)

    def voice(text, model_path, output_path, executable):
        calls.append(("voice", text))
        Path(output_path).write_bytes(b"wav")
        return output_path

    def duration(path):
        return 8.0

    def subtitles(text, duration, output):
        calls.append(("subtitles", text))
        Path(output).write_text("captions", encoding="utf-8")
        return Path(output)

    def render(image, audio, output, **kwargs):
        calls.append(("render", kwargs["subtitle_path"]))
        Path(output).write_bytes(b"mp4")
        return Path(output)

    monkeypatch.setattr("video_factory.production.generate_vertical_artwork", artwork)
    monkeypatch.setattr("video_factory.production.synthesize_speech", voice)
    monkeypatch.setattr("video_factory.production.wav_duration", duration)
    monkeypatch.setattr("video_factory.production.write_srt", subtitles)
    monkeypatch.setattr("video_factory.production.render_vertical_video", render)

    result = produce_approved_video(
        db, script_id, tmp_path / "voice.onnx", tmp_path / "out"
    )
    assert result["video"].is_file()
    assert ("voice", "Final approved narration.") in calls
    assert ("subtitles", "Final approved narration.") in calls
    assert calls[-1][0] == "render"


def test_artwork_generates_vertical_png(tmp_path: Path):
    from PIL import Image
    from video_factory.visuals import generate_vertical_artwork

    path = generate_vertical_artwork("A sample news headline", tmp_path / "art.png")
    with Image.open(path) as image:
        assert image.size == (1080, 1920)
        assert image.format == "PNG"
