from video_factory.script_brief import Claim, assess_claim
from video_factory.sources import SourcePacket
from video_factory.script_brief import render_script_brief


def test_claim_never_auto_verified_and_requires_independent_domains():
    status, problems = assess_claim(
        Claim("The project launched in 2025.", ("https://example.com/a",))
    )
    assert status == "needs_review"
    assert any("one independent source" in item for item in problems)
    assert any("Human fact-check required" in item for item in problems)


def test_two_domains_still_require_human_review():
    status, problems = assess_claim(
        Claim("A testable statement.", ("https://example.com/a", "https://other.example/b"))
    )
    assert status == "needs_review"
    assert any("Human fact-check required" in item for item in problems)


def test_render_brief_labels_research_only():
    packet = SourcePacket(
        "https://news.example/story",
        "A headline",
        "A description",
        ("A sufficiently long excerpt for the research brief.",),
    )
    brief = render_script_brief(packet)
    assert "NOT FACT-CHECKED" in brief
    assert "UNVERIFIED" in brief
    assert "news.example" in brief
