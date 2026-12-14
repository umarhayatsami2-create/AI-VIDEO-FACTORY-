"""Run the approved narration-to-MP4 production stages."""
from __future__ import annotations

from pathlib import Path

from video_factory.ledger import Ledger
from video_factory.narration import synthesize_speech
from video_factory.render import render_vertical_video, wav_duration
from video_factory.subtitles import write_srt
from video_factory.visuals import generate_vertical_artwork


def produce_approved_video(
    database: Path,
    script_id: int,
    model: Path,
    output_dir: Path,
    *,
    executable: str = "python -m piper_tts",
    ffmpeg: str = "ffmpeg",
) -> dict[str, Path]:
    """Produce a complete MP4 using only the narration approved in the ledger."""
    script = Ledger(database).require_approved_script(script_id)
    output_dir.mkdir(parents=True, exist_ok=True)
    stem = f"script-{script_id}"
    artwork = generate_vertical_artwork(str(script["title"]), output_dir / f"{stem}-artwork.png")
    audio = synthesize_speech(
        str(script["approved_narration"]), model_path=model,
        output_path=output_dir / f"{stem}-narration.wav", executable=executable,
    )
    subtitles = write_srt(
        str(script["approved_narration"]), wav_duration(audio),
        output_dir / f"{stem}-captions.srt",
    )
    video = render_vertical_video(
        artwork, audio, output_dir / f"{stem}.mp4",
        subtitle_path=subtitles, ffmpeg=ffmpeg,
    )
    return {"artwork": artwork, "audio": audio, "subtitles": subtitles, "video": video}
