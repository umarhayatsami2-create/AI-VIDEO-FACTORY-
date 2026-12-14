"""Command-line entry point for AI Video Factory."""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

from video_factory.config import ConfigError, load_config


def _check_command(name: str) -> str:
    return shutil.which(name) or "NOT FOUND"


def doctor(config_path: Path) -> int:
    """Report local prerequisites; this does not start production."""
    print("AI Video Factory — environment check")
    print("------------------------------------")
    print(f"Python: {sys.version.split()[0]}")
    for command in ("ffmpeg", "ffprobe", "blender", "piper"):
        print(f"{command}: {_check_command(command)}")

    try:
        config = load_config(config_path)
    except ConfigError as exc:
        print(f"Configuration: NEEDS SETUP — {exc}")
        return 1

    print("Configuration: valid")
    print(f"Daily target: {config['production']['videos_per_day']} video(s)")
    print(f"Output directory: {config['production']['output_dir']}")
    print("Secrets: not displayed")
    print()
    print("Note: diagnostics only. Publishing and cloud production are not enabled yet.")
    return 0


def plan(config_path: Path) -> int:
    """Show the intended production stages without pretending to run them."""
    try:
        config = load_config(config_path)
    except ConfigError as exc:
        print(f"Cannot build plan: {exc}", file=sys.stderr)
        return 1

    count = config["production"]["videos_per_day"]
    print(f"Production plan: {count} video(s) for one daily run")
    for step in (
        "Research fresh topics and record source URLs",
        "Draft scripts and run factual/source checks",
        "Generate narration with Piper",
        "Create visuals and animations with Blender/Python",
        "Assemble, subtitle, and render with FFmpeg",
        "Validate output files and save production metadata",
        "Upload to Google Drive when authorized",
        "Publish through approved official platform APIs when authorized",
    ):
        print(f" - {step}")
    print("Execution is intentionally disabled until each stage is implemented and tested.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="video-factory")
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("config/settings.toml"),
        help="Path to the private TOML settings file.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("doctor", help="Check local tools and configuration.")
    subparsers.add_parser("plan", help="Print the daily production plan.")
    args = parser.parse_args()

    if args.command == "doctor":
        return doctor(args.config)
    if args.command == "plan":
        return plan(args.config)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
