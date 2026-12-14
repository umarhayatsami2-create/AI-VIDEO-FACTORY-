"""Free RSS-based topic discovery.

This stage collects candidate topics and source links. It does not generate
scripts or claim that the claims in an article have been fact-checked.
"""

from __future__ import annotations

import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from html import unescape
from typing import Iterable

from video_factory.ledger import Ledger

USER_AGENT = "AI-Video-Factory/0.1 (+https://github.com/umarhayatsami2-create/AI-VIDEO-FACTORY-)"


@dataclass(frozen=True)
class Topic:
    title: str
    url: str
    source: str
    published_at: str | None = None


@dataclass(frozen=True)
class FeedResult:
    feed_url: str
    topics: tuple[Topic, ...]
    error: str | None = None


def _text(element: ET.Element, *names: str) -> str:
    for name in names:
        found = element.find(name)
        if found is not None and found.text:
            return unescape(found.text.strip())
    return ""


def _published(value: str) -> str | None:
    if not value:
        return None
    try:
        return parsedate_to_datetime(value).astimezone(timezone.utc).isoformat()
    except (TypeError, ValueError, OverflowError):
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(
                timezone.utc
            ).isoformat()
        except (TypeError, ValueError, OverflowError):
            return value


def parse_feed(xml_data: bytes, feed_url: str) -> list[Topic]:
    """Parse common RSS 2.0 and Atom feed entries."""
    try:
        root = ET.fromstring(xml_data)
    except ET.ParseError as exc:
        raise ValueError(f"Invalid XML feed: {exc}") from exc

    topics: list[Topic] = []
    for item in root.findall(".//item"):
        title = _text(item, "title")
        url = _text(item, "link")
        date = _published(_text(item, "pubDate", "published", "updated"))
        if title and url:
            topics.append(Topic(title, url, feed_url, date))

    atom_ns = "{http://www.w3.org/2005/Atom}"
    for entry in root.findall(f".//{atom_ns}entry"):
        title = _text(entry, f"{atom_ns}title")
        link = entry.find(f"{atom_ns}link")
        url = ""
        if link is not None:
            url = link.attrib.get("href", "")
        date = _published(_text(entry, f"{atom_ns}published", f"{atom_ns}updated"))
        if title and url:
            topics.append(Topic(title, url, feed_url, date))

    return topics


def fetch_feed(feed_url: str, timeout: int = 15) -> FeedResult:
    """Fetch and parse one public RSS/Atom feed."""
    request = urllib.request.Request(feed_url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = response.read(2_000_001)
        if len(payload) > 2_000_000:
            return FeedResult(feed_url, (), "Feed exceeds 2 MB safety limit")
        return FeedResult(feed_url, tuple(parse_feed(payload, feed_url)))
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
        return FeedResult(feed_url, (), f"{type(exc).__name__}: {exc}")


def discover_topics(
    feed_urls: Iterable[str], ledger: Ledger, max_per_feed: int = 20
) -> tuple[list[Topic], list[FeedResult]]:
    """Fetch feeds, store new candidates, and return newly discovered topics."""
    new_topics: list[Topic] = []
    results: list[FeedResult] = []
    for feed_url in feed_urls:
        result = fetch_feed(feed_url)
        results.append(result)
        for topic in result.topics[:max_per_feed]:
            if ledger.add_topic(
                topic.title, topic.url, topic.source, topic.published_at
            ):
                new_topics.append(topic)
    return new_topics, results
