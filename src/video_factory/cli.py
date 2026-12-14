"""Command-line entry point for AI Video Factory."""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

from video_factory.config import ConfigError, load_config
from video_factory.ledger import Ledger
from video_factory.research import discover_topics
from video_factory.script_brief import render_script_brief\nfrom video_factory.script_draft import build_script_draft
from video_factory.sources import fetch_source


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


def research(config_path: Path, database: Path) -> int:
    """Discover and deduplicate candidate topics from configured RSS feeds."""
    try:
        config = load_config(config_path)
    except ConfigError as exc:
        print(f"Cannot start research: {exc}", file=sys.stderr)
        return 1

    settings = config.get("research", {})
    if not settings.get("enabled", False):
        print("Research is disabled in the configuration. No network requests made.")
        return 0

    feeds = settings.get("feed_urls", [])
    if not isinstance(feeds, list) or not feeds or not all(
        isinstance(url, str) and url.startswith("https://") for url in feeds
    ):
        print("research.feed_urls must be a non-empty list of HTTPS feed URLs.")
        return 1

    ledger = Ledger(database)
    run_id = ledger.start_run("research")
    try:
        new_topics, results = discover_topics(feeds, ledger)
        failures = [result for result in results if result.error]
        status = "failed" if failures and not new_topics else (
            "partial" if failures else "success"
        )
        ledger.finish_run(
            run_id,
            status,
            f"{len(new_topics)} new topics; {len(failures)} feed failures",
        )
    except Exception as exc:
        ledger.finish_run(run_id, "failed", f"{type(exc).__name__}: {exc}")
        print(f"Research failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1

    print(f"Research run {run_id}: {len(new_topics)} new candidate topic(s)")
    for result in results:
        state = f"ERROR: {result.error}" if result.error else f"{len(result.topics)} item(s)"
        print(f"- {result.feed_url}: {state}")
    for topic in new_topics:
        print(f"NEW: {topic.title}\n  {topic.url}")
    if failures:
        print("Some feeds failed. Check the errors above; failed sources were not treated as facts.")
        return 2
    print("These are research candidates only, not fact-checked scripts.")
    return 0


def brief(source_url: str, output: Path) -> int:
    """Create a research-only script brief from a captured HTTPS source page."""
    try:
        packet = fetch_source(source_url)
        content = render_script_brief(packet)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(content, encoding="utf-8")
    except Exception as exc:
        print(f"Could not create brief: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    print(f"Research brief saved: {output}")
    print("Status: research only; factual claims are unverified and require human review.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="video-factory")
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("config/settings.toml"),
        help="Path to the private TOML settings file.",
    )
    parser.add_argument(
        "--database",
        type=Path,
        default=Path("data/factory.sqlite3"),
        help="Path to the local research and run database.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("doctor", help="Check local tools and configuration.")
    subparsers.add_parser("plan", help="Print the daily production plan.")
    subparsers.add_parser("research", help="Discover fresh candidate topics from RSS feeds.")
    brief_parser = subparsers.add_parser("brief", help="Create a source-backed, unverified script brief.")
    brief_parser.add_argument("--url", required=True, help="HTTPS article URL.")
    brief_parser.add_argument("--output", type=Path, default=Path("output/research-brief.md"))
    draft_parser = subparsers.add_parser("draft", help="Create a source-linked, unverified short-video script draft.")\n    draft_parser.add_argument("--url", required=True, help="HTTPS article URL.")\n    draft_parser.add_argument("--output", type=Path, default=Path("output/script-draft.md"))\n    args = parser.parse_args()

    if args.command == "doctor":
        return doctor(args.config)
    if args.command == "plan":
        return plan(args.config)
    if args.command == "research":
        return research(args.config, args.database)
    if args.command == "brief":
        return brief(args.url, args.output)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
