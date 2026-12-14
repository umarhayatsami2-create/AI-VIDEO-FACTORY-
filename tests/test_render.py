import shutil
import subprocess
import wave
from pathlib import Path
from unittest.mock import patch

import pytest

from video_factory.render import render_vertical_video, wav_duration


def make_wav(path: Path, seconds: float = 2.0) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(8000)
        audio.writeframes(b"\\x00\\x00" * int(8000 * seconds))
    return path


def test_wav_duration_reads_standard_wav(tmp_path):
    audio = make_wav(tmp_path / "voice.wav", 2.5)
    assert wav_duration(audio) == pytest.approx(2.5)


def test_wav_duration_rejects_missing_or_invalid_audio(tmp_path):
    with pytest.raises(FileNotFoundError):
        wav_duration(tmp_path / "missing.wav")
    invalid = tmp_path / "bad.wav"
    invalid.write_text("not audio")
    with pytest.raises(ValueError):
        wav_duration(invalid)


def test_renderer_builds_vertical_ffmpeg_command_and_checks_output(tmp_path):
    image = tmp_path / "background.png"
    image.write_bytes(b"image placeholder")
    audio = make_wav(tmp_path / "voice.wav")
    output = tmp_path / "out" / "final.mp4"

    def fake_run(command, **kwargs):
        assert "-loop" in command
        assert "1080:1920" in command[command.index("-vf") + 1]
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(b"fake mp4")
        return subprocess.CompletedProcess(command, 0, "", "")

    with patch("video_factory.render.shutil.which", return_value="/usr/bin/ffmpeg"), patch(
        "video_factory.render.subprocess.run", side_effect=fake_run
    ):
        result = render_vertical_video(image, audio, output)

    assert result == output
    assert output.read_bytes() == b"fake mp4"


def test_renderer_adds_subtitles_filter(tmp_path):
    image = tmp_path / "bg.png"
    image.write_bytes(b"image")
    audio = make_wav(tmp_path / "voice.wav")
    subtitles = tmp_path / "captions.srt"
    subtitles.write_text("1\\n00:00:00,000 --> 00:00:02,000\\nHello")
    output = tmp_path / "video.mp4"

    def fake_run(command, **kwargs):
        assert "subtitles=" in command[command.index("-vf") + 1]
        output.write_bytes(b"video")
        return subprocess.CompletedProcess(command, 0, "", "")

    with patch("video_factory.render.shutil.which", return_value="/usr/bin/ffmpeg"), patch(
        "video_factory.render.subprocess.run", side_effect=fake_run
    ):
        render_vertical_video(image, audio, output, subtitle_path=subtitles)


def test_renderer_rejects_missing_ffmpeg_and_bad_extension(tmp_path):
    image = tmp_path / "bg.png"
    image.write_bytes(b"image")
    audio = make_wav(tmp_path / "voice.wav")
    with patch("video_factory.render.shutil.which", return_value=None):
        with pytest.raises(FileNotFoundError):
            render_vertical_video(image, audio, tmp_path / "video.mp4")
    with patch("video_factory.render.shutil.which", return_value="/usr/bin/ffmpeg"):
        with pytest.raises(ValueError):
            render_vertical_video(image, audio, tmp_path / "video.mov")
