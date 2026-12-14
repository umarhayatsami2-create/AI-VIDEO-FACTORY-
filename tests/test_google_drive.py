from pathlib import Path

import pytest

from video_factory.google_drive import DriveUploadError, upload_production_assets


def test_missing_output_directory_fails_before_network(tmp_path):
    with pytest.raises(DriveUploadError, match="does not exist"):
        upload_production_assets(
            tmp_path / "missing", folder_id="folder",
            client_id="id", client_secret="secret", refresh_token="refresh",
        )


def test_missing_credentials_fail_before_network(tmp_path):
    (tmp_path / "video.mp4").write_bytes(b"mp4")
    with pytest.raises(DriveUploadError, match="incomplete"):
        upload_production_assets(
            tmp_path, folder_id="folder",
            client_id="", client_secret="secret", refresh_token="refresh",
        )


def test_missing_mp4_fails_before_network(tmp_path):
    (tmp_path / "artwork.png").write_bytes(b"png")
    with pytest.raises(DriveUploadError, match="No finished MP4"):
        upload_production_assets(
            tmp_path, folder_id="folder",
            client_id="id", client_secret="secret", refresh_token="refresh",
        )
