from video_factory.ledger import Ledger
from video_factory.research import parse_feed


def test_parse_rss_items():
    xml = b"""<?xml version="1.0"?>
    <rss version="2.0"><channel>
      <item><title>New science discovery</title>
        <link>https://example.com/story</link>
        <pubDate>Mon, 01 Dec 2025 12:00:00 GMT</pubDate>
      </item>
    </channel></rss>"""
    topics = parse_feed(xml, "https://example.com/rss")
    assert len(topics) == 1
    assert topics[0].title == "New science discovery"
    assert topics[0].url == "https://example.com/story"
    assert topics[0].published_at is not None


def test_parse_atom_entries():
    xml = b"""<?xml version="1.0"?>
    <feed xmlns="http://www.w3.org/2005/Atom">
      <entry><title>Space update</title>
        <link href="https://example.com/space"/>
        <updated>2026-01-01T10:00:00Z</updated>
      </entry>
    </feed>"""
    topics = parse_feed(xml, "https://example.com/atom")
    assert len(topics) == 1
    assert topics[0].title == "Space update"
    assert topics[0].url == "https://example.com/space"


def test_ledger_deduplicates_topics(tmp_path):
    ledger = Ledger(tmp_path / "test.sqlite3")
    assert ledger.add_topic("Headline", "https://example.com/a", "feed")
    assert not ledger.add_topic("Headline changed", "https://example.com/a", "feed")
    assert len(ledger.recent_topics()) == 1
