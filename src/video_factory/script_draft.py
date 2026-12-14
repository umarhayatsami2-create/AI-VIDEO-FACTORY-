"""Build a cautious, source-linked short-video draft from an evidence packet.

This is deterministic editorial assistance, not generative AI or fact-checking.
Extracted sentences remain unverified and must be reviewed before narration.
"""
from __future__ import annotations

import re
from urllib.parse import urlparse

from video_factory.sources import SourcePacket


def _sentences(text: str) -> list[str]:
    normalized = re.sub(r"\s+", " ", text).strip()
    parts = re.split(r"(?<=[.!?])\s+", normalized)
    return [part.strip() for part in parts if len(part.strip()) >= 35]


def _shorten(text: str, max_words: int = 28) -> str:
    words = text.split()
    if len(words) <= max_words:
        return text
    return " ".join(words[:max_words]).rstrip(" ,;:") + "…"


def build_script_draft(packet: SourcePacket) -> str:
    """Create an attributed, unverified draft without adding factual details."""
    title = packet.title.strip() or "Untitled story"
    domain = urlparse(packet.url).hostname or "source"
    candidates: list[str] = []
    for excerpt in packet.excerpts:
        for sentence in _sentences(excerpt):
            if sentence not in candidates:
                candidates.append(sentence)
            if len(candidates) == 4:
                break
        if len(candidates) == 4:
            break

    evidence = (
        "\n".join(
            f"{index}. {_shorten(sentence)}\n   Source: {packet.url}\n   Review: UNVERIFIED"
            for index, sentence in enumerate(candidates, 1)
        )
        if candidates
        else "No sufficiently long factual sentences were extracted. Add reviewed facts manually."
    )
    return f"""# Short-video script draft

**Working title:** {title}

**Status:** SOURCE-LED DRAFT — NOT AI-GENERATED — NOT FACT-CHECKED

**Primary source:** {packet.url} ({domain})

## 60-second narration draft

**Hook (0–5s)**
"Here is a developing story reported by {domain}: {title}"

**What the source says (5–40s)**
Use only the reviewed evidence notes below. Attribute statements to the source.
Do not read an item aloud until its wording, date, context, and accuracy are checked.

**Why it matters (40–52s)**
[Human editor: explain significance only when supported by reviewed evidence.
Do not add predictions, motives, or causal claims without sources.]

**Close (52–60s)**
"That is what this source reports. Follow for a carefully sourced update."

## Evidence candidates — all unverified

{evidence}

## Mandatory approval checklist

- [ ] Open the source and confirm each statement in its full context.
- [ ] Check publication date and whether the story has since changed.
- [ ] Find independent corroboration; prefer primary sources.
- [ ] Add a URL beside every factual sentence in the final script.
- [ ] Remove claims that cannot be supported.
- [ ] Human reviewer approves the final narration.

**Automation safety:** This draft is not a fact-check. The pipeline must not narrate,
render, or publish it as approved until a human review/approval gate exists.
"""
