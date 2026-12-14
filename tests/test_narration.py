from pathlib import Path
import subprocess

import pytest

from video_factory.narration import synthesize_speech


def test_rejects_empty_text(tmp_path: Path):
    with pytest.raises(ValueError, match="empty"):
        synthesize_speech(" ", tmp_path / "voice.onnx", tmp_path / "voice.wav")


def test_requires_model_file(tmp_path: Path):
    with pytest.raises(FileNotFoundError, match="model not found"):
        synthesize_speech("Hello", tmp_path / "missing.onnx", tmp_path / "voice.wav")


def test_requires_wav_extension(tmp_path: Path, monkeypatch):
    model = tmp_path / "voice.onnx"
    model.write_bytes(b"model")
    monkeypatch.setattr("video_factory.narration.shutil.which", lambda _: "/usr/bin/piper")
    with pytest.raises(ValueError, match=".wav"):
        synthesize_speech("Hello", model, tmp_path / "voice.mp3")


def test_invokes_piper_and_validates_output(tmp_path: Path, monkeypatch):
    model = tmp_path / "voice.onnx"
    model.write_bytes(b"model")
    monkeypatch.setattr("video_factory.narration.shutil.which", lambda _: "/usr/bin/piper")

    def fake_run(command, **kwargs):
        output = Path(command[command.index("-f") + 1])
        output.write_bytes(b"RIFF" + b"\0" * 48)
        assert kwargs["input"] == "Hello world\n"
        return subprocess.CompletedProcess(command, 0, "", "")

    monkeypatch.setattr("video_factory.narration.subprocess.run", fake_run)
    output = synthesize_speech(" Hello world ", model, tmp_path / "audio" / "voice.wav")
    assert output.is_file()



def test_supports_python_module_invocation(tmp_path: Path, monkeypatch):
    model = tmp_path / "voice.onnx"
    model.write_bytes(b"model")
    monkeypatch.setattr("video_factory.narration.shutil.which", lambda name: "/usr/bin/python3" if name == "python" else None)

    def fake_run(command, **kwargs):
        assert command[:3] == ["/usr/bin/python3", "-m", "piper_tts"]
        assert command[-2:] == ["--", "Hello"]
        assert kwargs["input"] is None
        output = Path(command[command.index("-f") + 1])
        output.write_bytes(b"RIFF" + bytes(48))
        return subprocess.CompletedProcess(command, 0, "", "")

    monkeypatch.setattr("video_factory.narration.subprocess.run", fake_run)
    output = synthesize_speech(
        "Hello", model, tmp_path / "module.wav", executable="python -m piper_tts"
    )
    assert output.is_file()


def test_piper_failure_removes_partial_output(tmp_path: Path, monkeypatch):
    model = tmp_path / "voice.onnx"
    model.write_bytes(b"model")
    monkeypatch.setattr("video_factory.narration.shutil.which", lambda _: "/usr/bin/piper")

    def fake_run(command, **kwargs):
        output = Path(command[command.index("-f") + 1])
        output.write_bytes(b"partial")
        return subprocess.CompletedProcess(command, 1, "", "bad model")

    monkeypatch.setattr("video_factory.narration.subprocess.run", fake_run)
    with pytest.raises(RuntimeError, match="bad model"):
        synthesize_speech("Hello", model, tmp_path / "voice.wav")
    assert not (tmp_path / "voice.wav").exists()
