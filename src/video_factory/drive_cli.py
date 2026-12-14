"""Command-line entry point for Google Drive production uploads."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from video_factory.google_drive import DriveUploadError, upload_from_environment


def main() -> int:
    parser = argparse.ArgumentParser(description="Upload a finished video package to Google Drive.")
    parser.add_argument("--directory", required=True, type=Path)
    args = parser.parse_args()
    try:
        results = upload_from_environment(args.directory)
    except (DriveUploadError, OSError, ValueError) as exc:
        print(f"Drive upload failed: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(results, indent=2))
    print(f"Uploaded or updated {len(results)} production files in Google Drive.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
