"""Command-line entry point for AI Video Factory."""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path
from urllib.parse import urlsplit

from video_factory.config import ConfigError, load_config
from video_factory.ledger import Ledger
from video_factory.research import discover_topics
from video_factory.script_brief import render_script_brief
from video_factory.script_draft import build_script_draft
from video_factory.sources import fetch_source
from video_factory.narration import synthesize_speech
from video_factory.render import render_vertical_video, wav_duration
from video_factory.review_dashboard import render_dashboard
from video_factory.production import produce_approved_video
from video_factory.subtitles import write_srt


def _check_command(name: str) -> str:
    return shutil.which(name) or "NOT FOUND"


def doctor(config_path: Path) -> int:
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
    print("Diagnostics only; publishing and cloud production are not enabled.")
    return 0


def plan(config_path: Path) -> int:
    try:
        config = load_config(config_path)
    except ConfigError as exc:
        print(f"Cannot build plan: {exc}", file=sys.stderr)
        return 1
    count = config["production"]["videos_per_day"]
    print(f"Production plan: {count} video(s) for one daily run")
    for step in (
        "Research fresh topics and record source URLs",
        "Draft scripts and review evidence",
        "Require human approval of final narration",
        "Generate narration with Piper",
        "Create visuals with Blender/Python and render with FFmpeg",
        "Validate and store finished files",
        "Upload to Google Drive when authorized",
        "Publish through approved official platform APIs when authorized",
    ):
        print(f" - {step}")
    print("Execution remains disabled until each stage is implemented and tested.")
    return 0


def research(config_path: Path, database: Path) -> int:
    try:
        config = load_config(config_path)
    except ConfigError as exc:
        print(f"Cannot start research: {exc}", file=sys.stderr)
        return 1
    settings = config.get("research", {})
    if not settings.get("enabled", False):
        print("Research is disabled. No network requests made.")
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
        status = "failed" if failures and not new_topics else ("partial" if failures else "success")
        ledger.finish_run(run_id, status, f"{len(new_topics)} new topics; {len(failures)} feed failures")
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
        print("Some feeds failed; failed sources were not treated as facts.")
        return 2
    print("Candidates only; they are not fact-checked scripts.")
    return 0


def brief(source_url: str, output: Path) -> int:
    try:
        packet = fetch_source(source_url)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(render_script_brief(packet), encoding="utf-8")
    except Exception as exc:
        print(f"Could not create brief: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    print(f"Research brief saved: {output}")
    print("Research only; factual claims remain unverified.")
    return 0


def draft(source_url: str, output: Path, database: Path) -> int:
    try:
        packet = fetch_source(source_url)
        content = build_script_draft(packet)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(content, encoding="utf-8")
        script_id = Ledger(database).save_script_draft(packet.title or "Untitled story", packet.url, content)
    except Exception as exc:
        print(f"Could not create script draft: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    print(f"Script draft saved: {output}")
    print(f"Script ID: {script_id}")
    print("Approval status: PENDING REVIEW.")
    return 0


def prepare(database: Path, output_dir: Path, limit: int) -> int:
    """Turn recent research candidates into source-linked drafts awaiting review."""
    if not 1 <= limit <= 20:
        print("Prepare limit must be between 1 and 20.", file=sys.stderr)
        return 1
    ledger = Ledger(database)
    created = 0
    skipped = 0
    failures: list[str] = []
    output_dir.mkdir(parents=True, exist_ok=True)
    for topic in ledger.recent_topics(limit=100):
        if created >= limit:
            break
        source_url = str(topic["url"])
        path = urlsplit(source_url).path.lower()
        # Skip RSS entries that are audio/video programme pages rather than readable articles.
        if any(segment in path for segment in ("/iplayer/", "/sounds/", "/programmes/", "/podcasts/")):
            skipped += 1
            print(f"SKIPPED MEDIA PAGE: {source_url}")
            continue
        if ledger.has_script_for_source(source_url):
            skipped += 1
            continue
        try:
            packet = fetch_source(source_url)
            content = build_script_draft(packet)
            script_id = ledger.save_script_draft(
                packet.title or str(topic["title"]), packet.url, content
            )
            output = output_dir / f"script-{script_id}.md"
            output.write_text(content, encoding="utf-8")
            created += 1
            print(f"PENDING REVIEW: script {script_id} — {packet.title or topic['title']}")
        except Exception as exc:
            failures.append(f"{source_url}: {type(exc).__name__}: {exc}")
    print(
        f"Preparation complete: {created} new draft(s), "
        f"{skipped} already queued, {len(failures)} source failure(s)."
    )
    for failure in failures:
        print(f"SKIPPED: {failure}", file=sys.stderr)
    print("Drafts are source-led, unverified, and cannot be narrated before human approval.")
    return 2 if failures else 0


def review(database: Path, script_id: int, decision: str, note: str, narration_file: Path | None) -> int:
    ledger = Ledger(database)
    try:
        narration = narration_file.read_text(encoding="utf-8") if narration_file else ""
        ledger.review_script(script_id, decision, note, narration)
        script = ledger.get_script(script_id)
    except (ValueError, OSError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(f"Script {script_id}: {script['status']}")
    print("Human review decision recorded.")
    return 0


def dashboard(database: Path, output: Path) -> int:
    try:
        render_dashboard(database, output)
    except (OSError, ValueError) as exc:
        print(f"Could not build review dashboard: {exc}", file=sys.stderr)
        return 1
    print(f"Read-only review dashboard saved: {output}")
    print("Use the GitHub Actions review workflow to record an approval or rejection.")
    return 0


def produce(database: Path, script_id: int, model: Path, output_dir: Path,
            executable: str, ffmpeg: str) -> int:
    try:
        files = produce_approved_video(
            database, script_id, model, output_dir,
            executable=executable, ffmpeg=ffmpeg,
        )
    except (ValueError, PermissionError, FileNotFoundError, RuntimeError, OSError) as exc:
        print(f"Production stopped: {exc}", file=sys.stderr)
        return 1
    for stage, path in files.items():
        print(f"{stage}: {path}")
    print("Finished MP4 created from the exact human-approved narration.")
    return 0


def voice(database: Path, script_id: int, model: Path, output: Path, executable: str) -> int:
    try:
        script = Ledger(database).require_approved_script(script_id)
        synthesize_speech(
            str(script["approved_narration"]), model_path=model,
            output_path=output, executable=executable,
        )
    except (ValueError, PermissionError, FileNotFoundError, RuntimeError) as exc:
        print(f"Narration not generated: {exc}", file=sys.stderr)
        return 1
    print(f"Piper narration saved: {output}")
    print("Narration was generated from the exact human-approved text.")
    return 0



def render(database: Path, script_id: int, image: Path, audio: Path,
           output: Path, subtitles: Path | None, ffmpeg: str) -> int:
    """Render a video using only the exact narration approved in the ledger."""
    try:
        script = Ledger(database).require_approved_script(script_id)
        duration = wav_duration(audio)
        subtitle_file = subtitles or output.with_suffix(".srt")
        write_srt(str(script["approved_narration"]), duration, subtitle_file)
        render_vertical_video(
            image, audio, output, subtitle_path=subtitle_file, ffmpeg=ffmpeg
        )
    except (ValueError, PermissionError, FileNotFoundError, RuntimeError, OSError) as exc:
        print(f"Video not rendered: {exc}", file=sys.stderr)
        return 1
    print(f"Video rendered: {output}")
    print(f"Subtitles saved: {subtitle_file}")
    print("Video uses the exact human-approved narration.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="video-factory")
    parser.add_argument("--config", type=Path, default=Path("config/settings.toml"))
    parser.add_argument("--database", type=Path, default=Path("data/factory.sqlite3"))
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("doctor", help="Check local tools and configuration.")
    subparsers.add_parser("plan", help="Print the daily production plan.")
    subparsers.add_parser("research", help="Discover fresh candidate topics from RSS feeds.")
    brief_parser = subparsers.add_parser("brief", help="Create a source-backed research brief.")
    brief_parser.add_argument("--url", required=True)
    brief_parser.add_argument("--output", type=Path, default=Path("output/research-brief.md"))
    draft_parser = subparsers.add_parser("draft", help="Create a source-linked draft pending review.")
    draft_parser.add_argument("--url", required=True)
    draft_parser.add_argument("--output", type=Path, default=Path("output/script-draft.md"))
    prepare_parser = subparsers.add_parser(
        "prepare", help="Create source-linked script drafts from recent research candidates."
    )
    prepare_parser.add_argument("--limit", type=int, default=5)
    prepare_parser.add_argument("--output-dir", type=Path, default=Path("output/scripts"))
    dashboard_parser = subparsers.add_parser(
        "dashboard", help="Generate a read-only HTML script review dashboard."
    )
    dashboard_parser.add_argument("--output", type=Path, default=Path("output/review-dashboard.html"))
    review_parser = subparsers.add_parser("review", help="Approve or reject a script after human review.")
    review_parser.add_argument("--script-id", type=int, required=True)
    review_parser.add_argument("--decision", choices=("approved", "rejected"), required=True)
    review_parser.add_argument("--note", default="")
    review_parser.add_argument("--narration-file", type=Path, help="Final reviewed narration text; required for approval.")
    produce_parser = subparsers.add_parser(
        "produce", help="Create artwork, narration, subtitles, and an MP4 from an approved script."
    )
    produce_parser.add_argument("--script-id", type=int, required=True)
    produce_parser.add_argument("--model", type=Path, default=Path("models/piper/en_US-joe-medium.onnx"))
    produce_parser.add_argument("--output-dir", type=Path, default=Path("output/videos"))
    produce_parser.add_argument("--executable", default="python -m piper_tts")
    produce_parser.add_argument("--ffmpeg", default="ffmpeg")
    voice_parser = subparsers.add_parser("voice", help="Generate WAV narration from approved text with Piper.")
    voice_parser.add_argument("--script-id", type=int, required=True)
    voice_parser.add_argument("--model", type=Path, default=Path("models/piper/en_US-joe-medium.onnx"))
    voice_parser.add_argument("--output", type=Path, default=Path("output/narration.wav"))
    voice_parser.add_argument("--executable", default="python -m piper_tts")
    render_parser = subparsers.add_parser("render", help="Render an MP4 from approved narration and a background image.")
    render_parser.add_argument("--script-id", type=int, required=True)
    render_parser.add_argument("--image", type=Path, required=True)
    render_parser.add_argument("--audio", type=Path, required=True)
    render_parser.add_argument("--output", type=Path, default=Path("output/video.mp4"))
    render_parser.add_argument("--subtitles", type=Path, help="Optional SRT path; defaults beside the MP4.")
    render_parser.add_argument("--ffmpeg", default="ffmpeg")
    args = parser.parse_args()
    if args.command == "doctor":
        return doctor(args.config)
    if args.command == "plan":
        return plan(args.config)
    if args.command == "research":
        return research(args.config, args.database)
    if args.command == "brief":
        return brief(args.url, args.output)
    if args.command == "draft":
        return draft(args.url, args.output, args.database)
    if args.command == "prepare":
        return prepare(args.database, args.output_dir, args.limit)
    if args.command == "dashboard":
        return dashboard(args.database, args.output)
    if args.command == "review":
        return review(args.database, args.script_id, args.decision, args.note, args.narration_file)
    if args.command == "produce":
        return produce(args.database, args.script_id, args.model, args.output_dir,
                       args.executable, args.ffmpeg)
    if args.command == "voice":
        return voice(args.database, args.script_id, args.model, args.output, args.executable)
    if args.command == "render":
        return render(args.database, args.script_id, args.image, args.audio,
                      args.output, args.subtitles, args.ffmpeg)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
