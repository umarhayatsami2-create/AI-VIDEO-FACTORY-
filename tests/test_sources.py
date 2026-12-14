from email.message import Message
from io import BytesIO

import pytest

from video_factory.sources import fetch_source


class FakeResponse:
    def __init__(self, payload, url="https://news.example/story"):
        self.payload = payload
        self.headers = Message()
        self.headers["Content-Type"] = "text/html; charset=utf-8"
        self.url = url

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self, limit=-1):
        return self.payload[:limit]

    def geturl(self):
        return self.url


def test_fetch_source_extracts_metadata(monkeypatch):
    html = b"""<html><head><title>Research headline</title>
    <meta name="description" content="A short summary."></head>
    <body><p>This is a sufficiently long paragraph that can be used
    as a short source excerpt for a research evidence packet.</p></body></html>"""
    monkeypatch.setattr(
        "urllib.request.urlopen", lambda *args, **kwargs: FakeResponse(html)
    )
    packet = fetch_source("https://news.example/story")
    assert packet.title == "Research headline"
    assert packet.description == "A short summary."
    assert len(packet.excerpts) == 1


def test_rejects_non_https():
    with pytest.raises(ValueError, match="HTTPS"):
        fetch_source("http://news.example/story")


def test_rejects_non_html(monkeypatch):
    response = FakeResponse(b"not html")
    response.headers.replace_header("Content-Type", "application/pdf")
    monkeypatch.setattr(
        "urllib.request.urlopen", lambda *args, **kwargs: response
    )
    with pytest.raises(ValueError, match="content type"):
        fetch_source("https://news.example/story")
