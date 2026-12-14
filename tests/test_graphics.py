from pathlib import Path

import pytest
from PIL import Image

from video_factory.graphics import create_title_card


def test_creates_original_vertical_title_card(tmp_path: Path):
    output = create_title_card(
        "How Technology Changes Our World",
        "A short educational explainer",
        tmp_path / "art" / "title.png",
    )
    assert output.is_file()
    with Image.open(output) as image:
        assert image.size == (1080, 1920)
        assert image.format == "PNG"


def test_rejects_empty_title_and_bad_dimensions(tmp_path: Path):
    with pytest.raises(ValueError, match="Title"):
        create_title_card("", "Subtitle", tmp_path / "bad.png")
    with pytest.raises(ValueError, match="360x640"):
        create_title_card("Title", "", tmp_path / "small.png", width=200, height=400)


def test_rejects_non_png_output(tmp_path: Path):
    with pytest.raises(ValueError, match="png"):
        create_title_card("Title", "", tmp_path / "title.jpg")
