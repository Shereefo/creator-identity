"""Validated boundaries shared by the transcript and both draft formats."""

from datetime import datetime
from itertools import pairwise
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints


def check_utc(value: str) -> str:
    # Validate the calendar date but preserve the supplied spelling in both formats.
    datetime.fromisoformat(value)
    return value


UtcTimestamp = Annotated[
    str,
    StringConstraints(
        pattern=r"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(\.[0-9]+)?(Z|\+00:00)$"
    ),
    AfterValidator(check_utc),
]
# Reject control characters such as NUL and escape, but accept multiline text.
Text = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, min_length=1, pattern=r"^[^\x00-\x08\x0e-\x1f\x7f]+$"
    ),
]


class Record(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", hide_input_in_errors=True)


def check_word(value: str) -> str:
    if not value.isalpha():
        raise ValueError("Use one word containing only letters.")
    return value


Word = Annotated[str, AfterValidator(check_word)]


class CreatorProfile(Record):
    audience: Annotated[Text, AfterValidator(lambda text: " ".join(text.split()))]
    tone: Literal["friendly", "direct"]
    preferred_words: dict[Word, Word]
    title_style: Literal["plain", "uppercase"]


class Timed(Record):
    start_seconds: int = Field(ge=0)


class Segment(Timed):
    text: Text


class Chapter(Timed):
    label: Text


def check_order[T: Timed](items: list[T]) -> list[T]:
    if not items or items[0].start_seconds != 0:
        raise ValueError("The first start must be zero.")
    if any(a.start_seconds >= b.start_seconds for a, b in pairwise(items)):
        raise ValueError("Starts must strictly increase.")
    return items


class Transcript(Record):
    generated_at: UtcTimestamp
    segments: Annotated[list[Segment], AfterValidator(check_order)]


class Draft(Record):
    generated_at: UtcTimestamp
    title: Text
    description: Text
    chapters: Annotated[list[Chapter], AfterValidator(check_order)]
