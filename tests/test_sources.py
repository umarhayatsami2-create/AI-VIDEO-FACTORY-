from email.message import Message
import socket

import pytest

from video_factory.sources import fetch_source, _validate_public_https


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


def _public_dns(monkeypatch):
    monkeypatch.setattr(
        "socket.getaddrinfo",
        lambda *args, **kwargs: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443))],
    )


def test_fetch_source_extracts_metadata(monkeypatch):
    _public_dns(monkeypatch)
    html = b"""<html><head><title>Research headline</title>
    <meta name="description" content="A short summary."></head>
    <body><p>This is a sufficiently long paragraph that can be used
    as a short source excerpt for a research evidence packet.</p></body></html>"""
    monkeypatch.setattr(
        "urllib.request.OpenerDirector.open",
        lambda *args, **kwargs: FakeResponse(html),
    )
    packet = fetch_source("https://news.example/story")
    assert packet.title == "Research headline"
    assert packet.description == "A short summary."
    assert len(packet.excerpts) == 1


def test_rejects_non_https():
    with pytest.raises(ValueError, match="HTTPS"):
        fetch_source("http://news.example/story")


@pytest.mark.parametrize("url", [
    "https://localhost/story",
    "https://127.0.0.1/story",
    "https://192.168.1.10/story",
    "https://example.local/story",
    "https://user:pass@news.example/story",
    "https://news.example:8443/story",
])
def test_rejects_local_private_or_credentialed_urls(url):
    with pytest.raises(ValueError):
        _validate_public_https(url)


def test_rejects_dns_names_resolving_to_private_ip(monkeypatch):
    monkeypatch.setattr(
        "socket.getaddrinfo",
        lambda *args, **kwargs: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("10.0.0.8", 443))],
    )
    with pytest.raises(ValueError, match="non-public"):
        _validate_public_https("https://news.example/story")


def test_rejects_non_html(monkeypatch):
    _public_dns(monkeypatch)
    response = FakeResponse(b"not html")
    response.headers.replace_header("Content-Type", "application/pdf")
    monkeypatch.setattr(
        "urllib.request.OpenerDirector.open",
        lambda *args, **kwargs: response,
    )
    with pytest.raises(ValueError, match="content type"):
        fetch_source("https://news.example/story")
