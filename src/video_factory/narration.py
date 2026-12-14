"""Piper text-to-speech adapter with no implicit downloads or paid services."""
from __future__ import annotations

import shlex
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
    executable_parts = shlex.split(executable)
    if not executable_parts:
        raise ValueError("Piper executable command is empty")
    command_path = shutil.which(executable_parts[0])
    if command_path is None:
        raise FileNotFoundError(
            f"Piper executable '{executable_parts[0]}' not found. Install Piper locally first."
        )
    if output_path.suffix.lower() != ".wav":
        raise ValueError("Piper output must use a .wav extension")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    invocation = [
        command_path, *executable_parts[1:], "-m", str(model_path),
        "-f", str(output_path),
    ]
    module_mode = "-m" in executable_parts and "piper_tts" in executable_parts
    result = subprocess.run(
        invocation + (["--", clean_text] if module_mode else []),
        input=None if module_mode else clean_text + "\n",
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
