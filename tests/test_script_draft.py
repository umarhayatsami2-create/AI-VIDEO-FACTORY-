from video_factory.script_draft import build_script_draft
from video_factory.sources import SourcePacket


def test_draft_is_explicitly_unverified_and_source_linked():
    packet = SourcePacket(
        "https://news.example/story",
        "A reported headline",
        "A short description",
        ("Officials announced a new public transport project on Monday. The project will connect several districts across the city.",),
    )
    draft = build_script_draft(packet)
    assert "NOT AI-GENERATED" in draft
    assert "NOT FACT-CHECKED" in draft
    assert "https://news.example/story" in draft
    assert "UNVERIFIED" in draft
    assert "human review" in draft.lower()


def test_empty_evidence_does_not_invent_facts():
    packet = SourcePacket("https://news.example/story", "Headline", "", ())
    draft = build_script_draft(packet)
    assert "No sufficiently long factual sentences" in draft
    assert "[Human editor:" in draft
