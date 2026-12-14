"""Create original, deterministic vertical artwork with Pillow."""
from __future__ import annotations

import math
from pathlib import Path

def _font(size: int, bold: bool = False):
    from PIL import ImageFont

    candidates = (
        ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
         "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf"]
        if bold else
        ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
         "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf"]
    )
    for candidate in candidates:
        try:
            return ImageFont.truetype(candidate, size=size)
        except OSError:
            continue
    return ImageFont.load_default()


def _wrap(draw: ImageDraw.ImageDraw, text: str, font, max_width: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        proposal = f"{current} {word}".strip()
        if current and draw.textbbox((0, 0), proposal, font=font)[2] > max_width:
            lines.append(current)
            current = word
        else:
            current = proposal
    if current:
        lines.append(current)
    return lines


def generate_vertical_artwork(
    title: str, output_path: str | Path, *, width: int = 1080, height: int = 1920
) -> Path:
    """Render a branded abstract title visual without external image downloads."""
    from PIL import Image, ImageDraw, ImageFont

    clean_title = " ".join(title.split()).strip()
    if not clean_title:
        raise ValueError("Artwork title must not be empty")
    if width < 360 or height < 640:
        raise ValueError("Artwork dimensions are too small for vertical video")

    image = Image.new("RGB", (width, height))
    pixels = image.load()
    for y in range(height):
        for x in range(width):
            glow = max(0.0, 1.0 - math.sqrt(((x / width) - .18) ** 2 + ((y / height) - .2) ** 2))
            pixels[x, y] = (
                int(8 + 15 * glow),
                int(16 + 32 * glow),
                int(36 + 62 * glow),
            )

    draw = ImageDraw.Draw(image, "RGBA")
    draw.ellipse((width * .56, height * .12, width * 1.25, height * .49),
                 outline=(80, 190, 255, 70), width=5)
    draw.ellipse((width * .67, height * .16, width * 1.13, height * .39),
                 outline=(80, 190, 255, 95), width=3)
    draw.rounded_rectangle((72, 220, width - 72, height - 230), radius=42,
                           fill=(8, 19, 42, 165), outline=(130, 190, 255, 100), width=2)

    accent = (105, 205, 255, 255)
    draw.rounded_rectangle((120, 330, 300, 345), radius=8, fill=accent)
    draw.text((120, 390), "TODAY'S STORY", font=_font(38, True), fill=accent)

    font = _font(76, True)
    lines = _wrap(draw, clean_title, font, width - 240)
    if len(lines) > 8:
        font = _font(60, True)
        lines = _wrap(draw, clean_title, font, width - 240)
    y = 600
    for line in lines[:9]:
        draw.text((120, y), line, font=font, fill=(248, 250, 255, 255),
                  stroke_width=1, stroke_fill=(10, 20, 40, 255))
        y += int(font.size * 1.35)

    draw.line((120, height - 430, width - 120, height - 430),
              fill=(105, 205, 255, 150), width=3)
    draw.text((120, height - 375), "AI VIDEO FACTORY", font=_font(34, True),
              fill=(190, 215, 245, 255))
    draw.text((120, height - 315), "SOURCE-LED • HUMAN-REVIEWED",
              font=_font(23), fill=(150, 180, 215, 255))

    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    image.save(output, format="PNG", optimize=True)
    return output
