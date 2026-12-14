"""Generate readable SRT captions from reviewed narration.

Timing is estimated from narration duration and character weight. This is
not word-level forced alignment; captions should be checked before publishing.
"""
from __future__ import annotations

import re
from pathlib import Path


def _timestamp(seconds: float) -> str:
    milliseconds = max(0, round(seconds * 1000))
    hours, remainder = divmod(milliseconds, 3_600_000)
    minutes, remainder = divmod(remainder, 60_000)
    whole_seconds, millis = divmod(remainder, 1000)
    return f"{hours:02}:{minutes:02}:{whole_seconds:02},{millis:03}"


def _wrap_words(text: str, max_chars: int) -> list[str]:
    words = text.split()
    if not words:
        return []
    chunks: list[str] = []
    current = words[0]
    for word in words[1:]:
        if len(current) + 1 + len(word) <= max_chars:
            current += " " + word
        else:
            chunks.append(current)
            current = word
    chunks.append(current)
    return chunks


def generate_srt(
    narration: str,
    duration_seconds: float,
    *,
    max_chars: int = 42,
) -> str:
    """Return SRT text with approximate, character-weighted cue timings."""
    if not narration or not narration.strip():
        raise ValueError("Narration must not be empty")
    if duration_seconds <= 0:
        raise ValueError("Duration must be greater than zero")
    if max_chars < 10:
        raise ValueError("max_chars must be at least 10")

    cues = _wrap_words(re.sub(r"\s+", " ", narration).strip(), max_chars)
    if not cues:
        raise ValueError("Narration contains no words")

    weights = [max(1, len(cue)) for cue in cues]
    total_weight = sum(weights)
    elapsed = 0.0
    blocks: list[str] = []
    for index, (cue, weight) in enumerate(zip(cues, weights), start=1):
        start = elapsed
        elapsed += duration_seconds * weight / total_weight
        end = duration_seconds if index == len(cues) else elapsed
        blocks.append(
            f"{index}\n{_timestamp(start)} --> {_timestamp(end)}\n{cue}"
        )
    return "\n\n".join(blocks) + "\n"


def write_srt(
    narration: str,
    duration_seconds: float,
    output_path: str | Path,
    *,
    max_chars: int = 42,
) -> Path:
    """Write generated captions to a UTF-8 SRT file."""
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        generate_srt(narration, duration_seconds, max_chars=max_chars),
        encoding="utf-8",
    )
    return destination
