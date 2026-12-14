"""Generate original vertical title-card artwork with Pillow.

The output is a locally generated graphic, not a downloaded stock image.
"""
from __future__ import annotations

from pathlib import Path
from textwrap import wrap

from PIL import Image, ImageDraw, ImageFont


def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
         "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf"]
        if bold else
        ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
         "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf"]
    )
    for candidate in candidates:
        if Path(candidate).is_file():
            return ImageFont.truetype(candidate, size=size)
    return ImageFont.load_default()


def create_title_card(
    title: str,
    subtitle: str,
    output_path: str | Path,
    *,
    width: int = 1080,
    height: int = 1920,
) -> Path:
    """Create a polished 9:16 PNG title card using generated shapes and text."""
    title = " ".join(title.split())
    subtitle = " ".join(subtitle.split())
    if not title:
        raise ValueError("Title must not be empty")
    if width < 360 or height < 640:
        raise ValueError("Canvas must be at least 360x640")
    image = Image.new("RGB", (width, height))
    pixels = image.load()
    for y in range(height):
        blend = y / max(1, height - 1)
        color = (
            int(9 + 17 * blend),
            int(17 + 13 * blend),
            int(39 + 35 * blend),
        )
        for x in range(width):
            pixels[x, y] = color

    draw = ImageDraw.Draw(image)
    margin = int(width * 0.09)
    accent = int(width * 0.012)
    draw.rounded_rectangle(
        (margin, int(height * 0.12), margin + accent, int(height * 0.88)),
        radius=accent,
        fill=(58, 190, 178),
    )
    draw.rounded_rectangle(
        (margin + int(width * 0.055), int(height * 0.14),
         width - margin, int(height * 0.86)),
        radius=int(width * 0.035),
        outline=(70, 100, 137),
        width=max(2, width // 360),
    )

    small = _font(max(24, width // 28), bold=True)
    heading = _font(max(46, width // 12), bold=True)
    supporting = _font(max(26, width // 25))
    x = margin + int(width * 0.11)
    y = int(height * 0.27)
    draw.text((x, y), "AI VIDEO FACTORY", font=small, fill=(103, 224, 209))
    y += int(height * 0.10)

    max_chars = max(12, width // max(1, width // 17))
    lines = wrap(title, width=max_chars, break_long_words=True)
    for line in lines[:5]:
        draw.text((x, y), line, font=heading, fill=(248, 250, 255))
        y += int(height * 0.075)

    y += int(height * 0.035)
    if subtitle:
        for line in wrap(subtitle, width=max_chars + 8, break_long_words=True)[:4]:
            draw.text((x, y), line, font=supporting, fill=(184, 199, 218))
            y += int(height * 0.045)

    footer_y = int(height * 0.78)
    draw.line((x, footer_y, width - margin - int(width * 0.04), footer_y),
              fill=(70, 100, 137), width=max(2, width // 540))
    draw.text((x, footer_y + int(height * 0.025)),
              "RESEARCH  •  EXPLAINED  •  MADE CLEAR",
              font=_font(max(18, width // 48), bold=True),
              fill=(103, 224, 209))

    output = Path(output_path)
    if output.suffix.lower() != ".png":
        raise ValueError("Output file must use the .png extension")
    output.parent.mkdir(parents=True, exist_ok=True)
    image.save(output, format="PNG", optimize=True)
    return output
