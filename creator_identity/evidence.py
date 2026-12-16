"""Traceable observations, deterministic topic counts and separate creator decisions."""

import re
from collections import defaultdict
from itertools import pairwise
from typing import Annotated, Literal

from pydantic import Field, model_validator

from .captions import SourceText
from .models import Line, Record
from .sources import Source

Positive = Annotated[int, Field(gt=0)]
Millis = Annotated[int, Field(ge=0)]
Purpose = Literal["project", "discovery"]


class Input(Source):
    slot: Positive


class Passage(Record):
    origin: Literal["note"] = "note"
    slot: Positive
    line: Positive


class Timed(Record):
    origin: Literal["caption", "speech"]
    slot: Positive
    start_ms: Millis
    end_ms: Millis

    @model_validator(mode="after")
    def duration(self):
        if self.end_ms <= self.start_ms:
            raise ValueError("Invalid interval.")
        return self


class Region(Record):
    origin: Literal["ocr"] = "ocr"
    slot: Positive
    frame_ms: Millis | None = None
    image_width: Positive
    image_height: Positive
    left: int = Field(ge=0)
    top: int = Field(ge=0)
    width: Positive
    height: Positive
    confidence: float | None = Field(default=None, ge=0, le=100)

    @model_validator(mode="after")
    def bounds(self):
        if (
            self.left + self.width > self.image_width
            or self.top + self.height > self.image_height
        ):
            raise ValueError("Invalid OCR rectangle.")
        return self


class Context(Record):
    origin: Literal["title", "tags"]


class Finding(Record):
    text: SourceText
    locator: Annotated[Passage | Timed | Region | Context, Field(discriminator="origin")]


class Observation(Finding):
    id: Positive


class Extraction(Record):
    slot: Positive
    operation: Literal["text", "media", "speech", "frames", "ocr"]
    status: Literal["ok", "skipped", "failed", "truncated"]
    detail: Line
    frame_times_ms: list[Millis] | None = Field(default=None, min_length=1, max_length=60)

    @model_validator(mode="after")
    def sample_times(self):
        times = self.frame_times_ms
        if times is not None and (
            self.operation != "frames"
            or self.status not in ("ok", "truncated")
            or times[0] != 0
            or any(b - a < 1000 for a, b in pairwise(times))
            or (len(times) == 60) != (self.status == "truncated")
        ):
            raise ValueError("Invalid sample times.")
        return self


class Topic(Record):
    term: Line
    observations: list[Positive]
    mentions: Positive
    distinct_sources: int = Field(ge=0)
    recurring: bool


class Conflict(Record):
    field: Line
    alternatives: list[Positive] = Field(min_length=2)
    selected: Positive | None = None
    correction: Line | None = None

    @model_validator(mode="after")
    def valid_decision(self):
        if len(set(self.alternatives)) != len(self.alternatives):
            raise ValueError("Repeated alternative.")
        if self.selected is not None and (
            self.selected not in self.alternatives or self.correction is not None
        ):
            raise ValueError("Invalid decision.")
        return self


STOP_WORDS = frozenset("a an and are for in is it of on or the this to with".split())


def normalized(text: str) -> str:
    return " ".join(re.findall(r"[^\W_]+", text.casefold()))


def topics_for(items: list[Observation], inputs: dict[int, Input]) -> list[Topic]:
    # Each occurrence counts, but multiple modalities from a clip share one digest.
    mentions = defaultdict(list)
    digests = defaultdict(set)
    for item in items:
        loc = item.locator
        if loc.origin == "tags":
            terms = [normalized(tag) for tag in item.text.split(",")]
        else:
            terms = [t for t in normalized(item.text).split() if t not in STOP_WORDS]
        for term in terms:
            if term:
                mentions[term].append(item.id)
                if not isinstance(loc, Context):
                    digests[term].add(inputs[loc.slot].sha256)
    return [
        Topic(
            term=term,
            observations=list(dict.fromkeys(ids)),
            mentions=len(ids),
            distinct_sources=len(digests[term]),
            recurring=len(digests[term]) >= 2,
        )
        for term, ids in sorted(mentions.items())
    ]


def find_conflicts(items: list[Observation]) -> list[Conflict]:
    fields = defaultdict(dict)
    for item in items:
        if isinstance(item.locator, Context):
            continue
        # Only compare explicit statements, never mere co-occurrence of topics.
        for sentence in re.split(r"[.!?,;\n]+", item.text):
            match = re.fullmatch(
                r"(?:the\s+)?([\w -]{1,60}?)(?:\s*:\s*|\s+is\s+)(.+)",
                sentence.strip(),
                re.IGNORECASE,
            )
            if match:
                field, value = map(normalized, match.groups())
                if field and value:
                    fields[field][item.id] = value
    return [
        Conflict(field=field, alternatives=list(values))
        for field, values in fields.items()
        if len(set(values.values())) > 1
    ]


class Report(Record):
    schema_version: int = Field(ge=1, le=1)
    list_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    purpose: Purpose
    sources: list[Input]
    extraction: list[Extraction]
    observations: list[Observation] = Field(min_length=1)
    topics: list[Topic]
    conflicts: list[Conflict]

    @model_validator(mode="after")
    def references(self):
        inputs = {s.slot: s for s in self.sources}
        if len(inputs) != len(self.sources) or len({s.sha256 for s in self.sources}) != len(
            inputs
        ):
            raise ValueError("Duplicate input.")
        if any(s.use not in (self.purpose, "both") for s in self.sources):
            raise ValueError("Source outside report purpose.")
        if {op.slot for op in self.extraction} != set(inputs):
            raise ValueError("Invalid extraction references.")
        operations = {(op.slot, op.operation): op for op in self.extraction}
        if len(operations) != len(self.extraction):
            raise ValueError("Duplicate operation.")
        samples = {}
        for op in self.extraction:
            category = inputs[op.slot].category
            if op.operation == "frames" and op.status in ("ok", "truncated"):
                if (category == "video") != (op.frame_times_ms is not None):
                    raise ValueError("Missing or unexpected frame times.")
                samples[op.slot] = op.frame_times_ms
        valid_ids = set()
        for number, item in enumerate(self.observations, 1):
            if item.id != number:
                raise ValueError("Invalid observation ID.")
            loc = item.locator
            if isinstance(loc, Context):
                continue
            expected = {"note": "text", "caption": "captions", "speech": "video"}
            if isinstance(loc, Region):
                if loc.slot not in samples or (
                    loc.frame_ms is not None and loc.frame_ms not in (samples[loc.slot] or [])
                ):
                    raise ValueError("Unknown sample.")
                category = "image" if loc.frame_ms is None else "video"
            else:
                category = expected[loc.origin]
            if loc.slot not in inputs or inputs[loc.slot].category != category:
                raise ValueError("Invalid evidence locator.")
            operation = loc.origin if loc.origin in ("speech", "ocr") else "text"
            result = operations.get((loc.slot, operation))
            if not result or result.status != "ok":
                raise ValueError("Missing successful extraction.")
            valid_ids.add(item.id)
        if not valid_ids:
            raise ValueError("No source evidence.")
        if any(not valid_ids.issuperset(c.alternatives) for c in self.conflicts):
            raise ValueError("Invalid alternative reference.")
        if self.topics != topics_for(self.observations, inputs):
            raise ValueError("Invalid topic counts or references.")
        return self


def describe(item: Observation) -> str:
    loc = item.locator
    if isinstance(loc, Context):
        where = f"{loc.origin} (creator context)"
    else:
        where = f"source {loc.slot}"
        if isinstance(loc, Passage):
            where += f", line {loc.line}"
        elif isinstance(loc, Timed):
            where += f", {loc.origin} {loc.start_ms}–{loc.end_ms} ms"
            if loc.origin == "speech":
                where += " (estimated)"
        else:
            if loc.frame_ms is not None:
                where += f", frame at {loc.frame_ms} ms"
            where += (
                f", OCR x={loc.left} y={loc.top} {loc.width}×{loc.height}"
                f" on {loc.image_width}×{loc.image_height}"
            )
            if loc.confidence is not None:
                where += f", confidence {loc.confidence:.1f}"
    return f"[{item.id}] {item.text!r} — {where}"
