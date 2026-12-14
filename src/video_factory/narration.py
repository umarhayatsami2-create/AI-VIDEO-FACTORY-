"""Piper text-to-speech adapter with no implicit downloads or paid services."""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path


def synthesize_speech(
    text: str,
    model_path: Path,
    output_path: Path,
    executable: str = "piper",
) -> Path:
    """Render text to WAV using an already-installed Piper executable and model."""
    clean_text = text.strip()
    if not clean_text:
        raise ValueError("Narration text is empty")
    if not model_path.is_file():
        raise FileNotFoundError(
            f"Piper model not found: {model_path}. Install a compatible local model first."
        )
    command = shutil.which(executable)
    if command is None:
        raise FileNotFoundError(
            f"Piper executable '{executable}' not found. Install Piper locally first."
        )
    if output_path.suffix.lower() != ".wav":
        raise ValueError("Piper output must use a .wav extension")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(
        [command, "--model", str(model_path), "--output_file", str(output_path)],
        input=clean_text + "\n",
        text=True,
        capture_output=True,
        check=False,
        timeout=180,
    )
    if result.returncode != 0:
        output_path.unlink(missing_ok=True)
        detail = result.stderr.strip()[-1200:] or "No error details returned."
        raise RuntimeError(f"Piper exited with code {result.returncode}: {detail}")
    if not output_path.is_file() or output_path.stat().st_size < 44:
        output_path.unlink(missing_ok=True)
        raise RuntimeError("Piper did not produce a valid WAV output file")
    return output_path
