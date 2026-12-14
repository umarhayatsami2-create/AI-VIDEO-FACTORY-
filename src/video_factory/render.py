"""Render a vertical MP4 from a still visual, narration WAV, and optional SRT.

This adapter requires a system FFmpeg installation. It never downloads codecs,
fonts, media, or other assets automatically.
"""
from __future__ import annotations

import shutil
import subprocess
import wave
from pathlib import Path


def wav_duration(path: str | Path) -> float:
    """Read WAV duration using Python's standard library."""
    source = Path(path)
    if not source.is_file():
        raise FileNotFoundError(f"Audio file not found: {source}")
    try:
        with wave.open(str(source), "rb") as audio:
            rate = audio.getframerate()
            frames = audio.getnframes()
            if rate <= 0 or frames <= 0:
                raise ValueError("Audio WAV has no playable frames")
            return frames / rate
    except wave.Error as exc:
        raise ValueError(f"Invalid WAV audio: {source}") from exc


def _filter_path(path: Path) -> str:
    """Escape a path for FFmpeg's subtitles filter argument."""
    value = str(path.resolve()).replace("\\", "/")
    return value.replace(":", r"\\:").replace("'", r"\\'")


def render_vertical_video(
    image_path: str | Path,
    audio_path: str | Path,
    output_path: str | Path,
    *,
    subtitle_path: str | Path | None = None,
    ffmpeg: str = "ffmpeg",
    width: int = 1080,
    height: int = 1920,
    fps: int = 30,
) -> Path:
    """Render a 9:16 H.264/AAC video; subtitles are burned in when supplied."""
    image = Path(image_path)
    audio = Path(audio_path)
    output = Path(output_path)
    subtitles = Path(subtitle_path) if subtitle_path is not None else None

    if not image.is_file():
        raise FileNotFoundError(f"Background image not found: {image}")
    duration = wav_duration(audio)
    if subtitles is not None and not subtitles.is_file():
        raise FileNotFoundError(f"Subtitle file not found: {subtitles}")
    if width <= 0 or height <= 0 or fps <= 0:
        raise ValueError("Width, height, and fps must be positive integers")
    if shutil.which(ffmpeg) is None:
        raise FileNotFoundError(f"FFmpeg executable not found: {ffmpeg}")
    if output.suffix.lower() != ".mp4":
        raise ValueError("Output file must use the .mp4 extension")

    output.parent.mkdir(parents=True, exist_ok=True)
    video_filter = (
        f"scale={width}:{height}:force_original_aspect_ratio=increase,"
        f"crop={width}:{height}"
    )
    if subtitles is not None:
        video_filter += f",subtitles='{_filter_path(subtitles)}'"

    command = [
        ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
        "-loop", "1", "-framerate", str(fps), "-i", str(image),
        "-i", str(audio), "-t", f"{duration:.6f}",
        "-vf", video_filter, "-r", str(fps),
        "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart",
        str(output),
    ]
    try:
        subprocess.run(command, check=True, capture_output=True, text=True, timeout=900)
    except subprocess.TimeoutExpired as exc:
        output.unlink(missing_ok=True)
        raise RuntimeError("FFmpeg rendering exceeded the 15-minute limit") from exc
    except subprocess.CalledProcessError as exc:
        output.unlink(missing_ok=True)
        detail = (exc.stderr or "").strip()[-2000:]
        raise RuntimeError(f"FFmpeg rendering failed: {detail}") from exc

    if not output.is_file() or output.stat().st_size == 0:
        output.unlink(missing_ok=True)
        raise RuntimeError("FFmpeg did not create a valid output file")
    return output
