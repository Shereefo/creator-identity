"""Deterministic sentence extraction for the offline demo."""

import re

from .models import Chapter, Draft, Transcript


def split_opening(text: str) -> tuple[str, str]:
    normalized = " ".join(text.split())
    first, *rest = re.split(r"(?<=[.!?]) ", normalized, maxsplit=1)
    return first.removesuffix(".") or first, rest[0] if rest else first


def make_draft(transcript: Transcript) -> Draft:
    title, description = split_opening(transcript.segments[0].text)
    chapters = [
        Chapter(start_seconds=segment.start_seconds, label=split_opening(segment.text)[0])
        for segment in transcript.segments
    ]
    return Draft(
        generated_at=transcript.generated_at,
        title=title,
        description=description,
        chapters=chapters,
    )
