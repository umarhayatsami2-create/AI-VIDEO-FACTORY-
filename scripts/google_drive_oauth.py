"""Generate a Google Drive OAuth refresh token locally.

Run:
  python -m pip install "google-auth-oauthlib>=1.2"
  python scripts/google_drive_oauth.py path/to/your-oauth-client.json

The token is written to token.json in the current directory. Keep it private.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/drive.file"]


def main() -> int:
    parser = argparse.ArgumentParser(description="Authorize AI Video Factory to access its Drive files.")
    parser.add_argument("credentials", type=Path, help="Path to the downloaded Desktop OAuth client JSON file")
    parser.add_argument("--output", type=Path, default=Path("token.json"), help="Private output token file")
    args = parser.parse_args()

    if not args.credentials.is_file():
        parser.error(f"Credentials file not found: {args.credentials}")

    flow = InstalledAppFlow.from_client_secrets_file(str(args.credentials), SCOPES)
    credentials = flow.run_local_server(
        host="localhost",
        port=0,
        access_type="offline",
        prompt="consent",
    )
    args.output.write_text(credentials.to_json(), encoding="utf-8")
    try:
        args.output.chmod(0o600)
    except OSError:
        pass

    print(f"Authorization complete. Private token file saved to: {args.output.resolve()}")
    print("Open this file locally and copy only the refresh_token value into GitHub Actions Secrets.")
    print("Never upload token.json, share it, or commit it to GitHub.")
    if not credentials.refresh_token:
        print("WARNING: Google did not return a refresh token. Delete the app's access in your Google Account and run again.")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
