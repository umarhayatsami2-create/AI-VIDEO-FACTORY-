"""Fetch source-page metadata for research review.

This module creates evidence packets; it does not independently verify claims.
It deliberately stores short excerpts and canonical URLs, not full article copies.
"""

from __future__ import annotations

import re
import urllib.error
import urllib.request
from dataclasses import dataclass
from html.parser import HTMLParser
from urllib.parse import urlparse

from video_factory.research import USER_AGENT


class _ArticleParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title_parts: list[str] = []
        self.description = ""
        self.paragraphs: list[str] = []
        self._in_title = False
        self._in_paragraph = False
        self._paragraph_parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_map = dict(attrs)
        if tag.lower() == "title":
            self._in_title = True
        elif tag.lower() == "meta":
            name = (attrs_map.get("name") or attrs_map.get("property") or "").lower()
            if name in {"description", "og:description"} and not self.description:
                self.description = (attrs_map.get("content") or "").strip()
        elif tag.lower() == "p":
            self._in_paragraph = True
            self._paragraph_parts = []

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "title":
            self._in_title = False
        elif tag.lower() == "p" and self._in_paragraph:
            value = _clean(" ".join(self._paragraph_parts))
            if len(value) >= 60:
                self.paragraphs.append(value)
            self._in_paragraph = False
            self._paragraph_parts = []

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self.title_parts.append(data)
        if self._in_paragraph:
            self._paragraph_parts.append(data)


def _clean(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


@dataclass(frozen=True)
class SourcePacket:
    url: str
    title: str
    description: str
    excerpts: tuple[str, ...]


def fetch_source(url: str, timeout: int = 15) -> SourcePacket:
    """Fetch a bounded HTML page and extract metadata and short text excerpts."""
    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.netloc:
        raise ValueError("Only absolute HTTPS source URLs are accepted")

    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            final_url = response.geturl()
            if urlparse(final_url).scheme != "https":
                raise ValueError("Source redirected away from HTTPS")
            content_type = response.headers.get_content_type()
            if content_type not in {"text/html", "application/xhtml+xml"}:
                raise ValueError(f"Unsupported source content type: {content_type}")
            payload = response.read(1_000_001)
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise RuntimeError(f"Could not fetch source: {type(exc).__name__}: {exc}") from exc

    if len(payload) > 1_000_000:
        raise ValueError("Source page exceeds 1 MB safety limit")

    charset = response.headers.get_content_charset() or "utf-8"
    html = payload.decode(charset, errors="replace")
    parser = _ArticleParser()
    parser.feed(html)
    title = _clean(" ".join(parser.title_parts))
    description = _clean(parser.description)
    excerpts = tuple(parser.paragraphs[:5])
    if not title and not description and not excerpts:
        raise ValueError("No readable title, description, or paragraphs found")
    return SourcePacket(final_url, title, description, excerpts)
