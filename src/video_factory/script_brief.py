"""Create a source-backed script brief without inventing or auto-verifying facts.

The brief is an editorial handoff: factual claims remain unverified until a
human checks each claim against the linked source material.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from urllib.parse import urlparse

from video_factory.sources import SourcePacket


@dataclass(frozen=True)
class Claim:
    text: str
    source_urls: tuple[str, ...]
    status: str = "unverified"


def _domain(url: str) -> str:
    return (urlparse(url).hostname or "").lower()


def assess_claim(claim: Claim) -> tuple[str, list[str]]:
    """Return a conservative review status; never label a claim verified."""
    problems: list[str] = []
    if not claim.text.strip():
        problems.append("Claim text is empty.")
    valid_urls = [url for url in claim.source_urls if urlparse(url).scheme == "https" and _domain(url)]
    domains = {_domain(url) for url in valid_urls}
    if not valid_urls:
        problems.append("No HTTPS source URL is attached.")
    elif len(domains) < 2:
        problems.append("Only one independent source domain is attached; seek corroboration.")
    problems.append("Human fact-check required: confirm wording, date, context, and primary evidence.")
    return "needs_review", problems


def render_script_brief(packet: SourcePacket) -> str:
    """Render a Markdown production brief from captured metadata and excerpts."""
    source_domain = _domain(packet.url)
    now = datetime.now(timezone.utc).isoformat()
    excerpt_lines = (
        "\n".join(f"> {excerpt}" for excerpt in packet.excerpts)
        if packet.excerpts else "_No readable paragraph excerpts were extracted._"
    )
    description = packet.description or "_No page description was available._"
    title = packet.title or "Untitled source"
    return f"""# Script research brief

- Created: {now}
- Editorial status: **RESEARCH ONLY — NOT FACT-CHECKED**
- Working title: {title}

## Source record

- URL: {packet.url}
- Domain: {source_domain or 'unknown'}
- Page description: {description}

## Captured excerpts

{excerpt_lines}

## Short-video script draft (editorial placeholders)

**Hook (0–3 seconds):** [Write a curiosity-led opening. Do not add a fact not supported below.]

**Context (3–15 seconds):** [Explain what happened, who/what is involved, and when. Cite the exact source.]

**Key development (15–40 seconds):** [Add only claims checked against the source material.]

**Why it matters (40–52 seconds):** [Explain significance without speculation.]

**Close (52–60 seconds):** [Summarize carefully and invite viewers to follow for more.]

## Claim verification table

| ID | Exact factual claim | Supporting source URL(s) | Status |
|---|---|---|---|
| C1 | [Add one specific, checkable statement] | [Add source URL(s)] | UNVERIFIED |

## Required review before narration

- [ ] Break the proposed narration into individual factual claims.
- [ ] Attach a direct source URL to every factual claim.
- [ ] Seek a second independent source for consequential claims.
- [ ] Prefer primary documents, datasets, official statements, or research papers.
- [ ] Check dates, numbers, names, units, and quotation context.
- [ ] Remove unsupported, disputed, or outdated claims.
- [ ] Mark the script approved only after a human review.

**Important:** Page extraction and multiple links do not prove a claim. This tool does not perform independent fact-checking or generate an AI-written narration.
"""
