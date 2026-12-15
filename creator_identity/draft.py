"""Deterministic sentence extraction for the offline demo."""

import re

from .models import Chapter, CreatorProfile, Draft, Transcript


def split_opening(text: str) -> tuple[str, str]:
    normalized = " ".join(text.split())
    first, *rest = re.split(r"(?<=[.!?]) ", normalized, maxsplit=1)
    return first.removesuffix(".") or first, rest[0] if rest else first


def replace_words(text: str, words: dict[str, str]) -> str:
    """Look up each original token once, keeping replacements literal."""
    return re.sub(r"\w+", lambda match: words.get(match[0], match[0]), text)


def make_draft(transcript: Transcript, profile: CreatorProfile | None = None) -> Draft:
    title, description = split_opening(transcript.segments[0].text)
    if profile is not None:
        title = replace_words(title, profile.preferred_words)
        description = replace_words(description, profile.preferred_words)
        if profile.title_style == "uppercase":
            title = title.upper()
        if profile.tone == "friendly":
            description = f"Welcome, {profile.audience}! {description}"
        else:
            description = f"For {profile.audience} — {description}"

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
