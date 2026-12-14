"""Upload completed production assets to a user's Google Drive."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any


class DriveUploadError(RuntimeError):
    """Raised when Drive credentials or an upload is unavailable."""


def upload_production_assets(
    output_dir: Path,
    *,
    folder_id: str,
    client_id: str,
    client_secret: str,
    refresh_token: str,
) -> list[dict[str, str]]:
    """Upload MP4 and companion files, replacing same-named files in the target folder."""
    if not output_dir.is_dir():
        raise DriveUploadError(f"Production folder does not exist: {output_dir}")
    if not all((folder_id, client_id, client_secret, refresh_token)):
        raise DriveUploadError("Google Drive OAuth settings are incomplete.")

    try:
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build
        from googleapiclient.http import MediaFileUpload
    except ImportError as exc:
        raise DriveUploadError(
            'Install Drive support with: python -m pip install -e ".[drive]"'
        ) from exc

    credentials = Credentials(
        token=None,
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=client_id,
        client_secret=client_secret,
        scopes=["https://www.googleapis.com/auth/drive.file"],
    )
    service = build("drive", "v3", credentials=credentials, cache_discovery=False)
    uploaded: list[dict[str, str]] = []
    files = sorted(p for p in output_dir.iterdir() if p.is_file())
    if not any(p.suffix.lower() == ".mp4" for p in files):
        raise DriveUploadError("No finished MP4 was found; refusing to upload an incomplete run.")

    for path in files:
        query_name = path.name.replace("\\", "\\\\").replace("'", "\\'")
        query = (
            f"name = '{query_name}' and '{folder_id}' in parents "
            "and trashed = false"
        )
        existing = service.files().list(
            q=query, fields="files(id,name)", pageSize=10
        ).execute().get("files", [])
        metadata: dict[str, Any] = {
            "name": path.name,
            "parents": [folder_id],
            "description": "AI Video Factory production asset",
        }
        media = MediaFileUpload(str(path), resumable=True)
        if existing:
            file_id = existing[0]["id"]
            result = service.files().update(
                fileId=file_id, body={"name": path.name},
                media_body=media, fields="id,name,webViewLink",
            ).execute()
        else:
            result = service.files().create(
                body=metadata, media_body=media,
                fields="id,name,webViewLink",
            ).execute()
        uploaded.append({
            "id": str(result["id"]),
            "name": str(result.get("name", path.name)),
            "url": str(result.get("webViewLink", "")),
        })
    return uploaded


def upload_from_environment(output_dir: Path) -> list[dict[str, str]]:
    """Read OAuth credentials only from environment variables (never repository files)."""
    return upload_production_assets(
        output_dir,
        folder_id=os.environ.get("GOOGLE_DRIVE_FOLDER_ID", ""),
        client_id=os.environ.get("GOOGLE_CLIENT_ID", ""),
        client_secret=os.environ.get("GOOGLE_CLIENT_SECRET", ""),
        refresh_token=os.environ.get("GOOGLE_REFRESH_TOKEN", ""),
    )
