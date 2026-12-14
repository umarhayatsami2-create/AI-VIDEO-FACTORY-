from pathlib import Path

import pytest

from video_factory.subtitles import generate_srt, write_srt


def test_generates_numbered_srt_cues_with_valid_timestamps():
    result = generate_srt("This is the first sentence. This is the second.", 8.0, max_chars=24)
    assert result.startswith("1\n00:00:00,000 --> ")
    assert " --> 00:00:08,000" in result
    assert "This is the first" in result
    assert result.rstrip().split("\n\n")[-1].startswith("3\n")


def test_whitespace_is_normalized_and_empty_text_rejected():
    assert "Hello world" in generate_srt("  Hello\n\n world ", 2.0)
    with pytest.raises(ValueError):
        generate_srt("   ", 2.0)


@pytest.mark.parametrize(
    ("text", "duration", "max_chars"),
    [("hello", 0, 42), ("hello", -1, 42), ("hello", 1, 5)],
)
def test_invalid_arguments_are_rejected(text, duration, max_chars):
    with pytest.raises(ValueError):
        generate_srt(text, duration, max_chars=max_chars)


def test_write_srt_creates_parent_directories(tmp_path: Path):
    output = write_srt("A short reviewed narration.", 3.0, tmp_path / "captions" / "video.srt")
    assert output.exists()
    assert output.read_text(encoding="utf-8").endswith("video.") is False
    assert "-->" in output.read_text(encoding="utf-8")
