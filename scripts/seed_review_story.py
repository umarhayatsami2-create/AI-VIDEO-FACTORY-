"""Insert the manually source-checked AI story into the review ledger once."""
from __future__ import annotations

import argparse
from pathlib import Path

from video_factory.ledger import Ledger

TITLE = "AI's creators admit they cannot fully explain how models work"
SOURCE_URL = "https://www.bbc.co.uk/news/articles/cr0qjxl5dkwdo?at_medium=RSS&at_campaign=rss"
SCRIPT_PATH = Path("review/anthropic-model-opacity.md")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--database", type=Path, default=Path("data/factory.sqlite3"))
    args = parser.parse_args()
    ledger = Ledger(args.database)
    if ledger.has_script_for_source(SOURCE_URL):
        print("This source is already present in the review ledger; no duplicate added.")
        return 0
    content = SCRIPT_PATH.read_text(encoding="utf-8")
    script_id = ledger.save_script_draft(TITLE, SOURCE_URL, content)
    print(f"Added source-checked draft as script {script_id}; status is pending_review.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
