"""Validated boundaries shared by the transcript and both draft formats."""

from datetime import datetime
from itertools import pairwise
from typing import Annotated, Literal

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    TypeAdapter,
    model_validator,
)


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


Line = Annotated[Text, AfterValidator(lambda text: " ".join(text.split()))]
Stage = Literal["aspiring", "emerging", "established", "unsure"]


class CreatorProfile(Record):
    audience: Line
    tone: Literal["friendly", "direct"]
    preferred_words: dict[Word, Word]
    title_style: Literal["plain", "uppercase"]


def unique_entries(values: list[str]) -> list[str]:
    if len({entry.casefold() for entry in values}) != len(values):
        raise ValueError("Duplicate profile entry.")
    return values


Entries = Annotated[list[Line], AfterValidator(unique_entries)]


class PartialProfile(Record):
    schema_version: int = Field(ge=2, le=2)
    stage: Stage | None = None
    discovery_answers: dict[Stage, Line] | None = None
    niches: Entries | None = None
    personality_traits: Entries | None = None
    brand_values: Entries | None = None
    writing_preferences: Entries | None = None
    phrases_to_avoid: Entries | None = None
    audience: Line | None = None
    tone: Literal["friendly", "direct"] | None = None
    preferred_words: dict[Word, Word] | None = None
    title_style: Literal["plain", "uppercase"] | None = None

    @model_validator(mode="before")
    @classmethod
    def reject_nulls(cls, data):
        if isinstance(data, dict) and any(value is None for value in data.values()):
            raise ValueError("Omit unknown preferences.")
        return data


Profile = CreatorProfile | PartialProfile
_profile_adapter = TypeAdapter(Profile)


def load_profile(data: bytes) -> Profile:
    return _profile_adapter.validate_json(data)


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
