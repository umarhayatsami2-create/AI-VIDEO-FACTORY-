"""Fetch bounded source excerpts for review, with public-HTTPS URL safeguards."""
from __future__ import annotations

import ipaddress
import re
import socket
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
    return re.sub(r"\\s+", " ", value).strip()


def _validate_public_https(url: str) -> None:
    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.hostname:
        raise ValueError("Only absolute HTTPS source URLs are accepted")
    if parsed.username or parsed.password or parsed.port not in (None, 443):
        raise ValueError("Source URL credentials and non-standard ports are not accepted")
    host = parsed.hostname.rstrip(".").lower()
    if host == "localhost" or host.endswith(".localhost") or host.endswith(".local"):
        raise ValueError("Local and private network source hosts are not accepted")
    try:
        literal = ipaddress.ip_address(host)
        addresses = [literal]
    except ValueError:
        try:
            addresses = [
                ipaddress.ip_address(item[4][0])
                for item in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
            ]
        except OSError as exc:
            raise ValueError("Source hostname could not be resolved safely") from exc
    if not addresses or any(not address.is_global for address in addresses):
        raise ValueError("Source host resolves to a non-public network address")


class _SafeRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _validate_public_https(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


@dataclass(frozen=True)
class SourcePacket:
    url: str
    title: str
    description: str
    excerpts: tuple[str, ...]


def fetch_source(url: str, timeout: int = 15) -> SourcePacket:
    """Fetch a public HTTPS HTML page, following only safe public HTTPS redirects."""
    _validate_public_https(url)
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    opener = urllib.request.build_opener(_SafeRedirectHandler())
    try:
        with opener.open(request, timeout=timeout) as response:
            final_url = response.geturl()
            _validate_public_https(final_url)
            content_type = response.headers.get_content_type()
            if content_type not in {"text/html", "application/xhtml+xml"}:
                raise ValueError(f"Unsupported source content type: {content_type}")
            charset = response.headers.get_content_charset() or "utf-8"
            payload = response.read(1_000_001)
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise RuntimeError(f"Could not fetch source: {type(exc).__name__}: {exc}") from exc

    if len(payload) > 1_000_000:
        raise ValueError("Source page exceeds 1 MB safety limit")
    html = payload.decode(charset, errors="replace")
    parser = _ArticleParser()
    parser.feed(html)
    title = _clean(" ".join(parser.title_parts))
    description = _clean(parser.description)
    excerpts = tuple(parser.paragraphs[:5])
    if not title and not description and not excerpts:
        raise ValueError("No readable title, description, or paragraphs found")
    return SourcePacket(final_url, title, description, excerpts)
