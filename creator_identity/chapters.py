"""Single-source chapter workspaces. Only confirmed starts can leave as timestamps."""

from hashlib import sha256
from itertools import groupby, pairwise
from typing import Literal

from pydantic import Field, field_validator, model_validator

from .draft import split_opening
from .evidence import (
    STOP_WORDS,
    Context,
    Extraction,
    Input,
    Observation,
    Positive,
    Region,
    Report,
    Timed,
    normalized,
)
from .models import Record, Segment, Transcript
from .render import elapsed


class ChapterError(ValueError):
    """Only fixed diagnostics and local chapter numbers are safe to display."""


class TranscriptPart(Segment):
    id: Positive


class EvidencePart(Observation):
    conflict: Literal["unresolved", "selected", "other", "corrected"] | None = None


Part = TranscriptPart | EvidencePart


def position(part: Part) -> int | None:
    if isinstance(part, TranscriptPart):
        return part.start_seconds * 1000
    if isinstance(part.locator, Timed):
        return part.locator.start_ms
    if isinstance(part.locator, Region):
        return part.locator.frame_ms
    return None


def proposal(parts: list[Part]) -> int | None:
    # A leading frame is context only. Use the first actual cue or speech start.
    for part in parts:
        if isinstance(part, TranscriptPart):
            return part.start_seconds
        if isinstance(part.locator, Timed):
            return part.locator.start_ms // 1000
    return None


class Section(Record):
    label: str
    passage_ids: list[Positive] = Field(min_length=1)
    start_seconds: int | None = Field(default=None, ge=0)
    manual: bool = False
    confirmed: bool = False

    @field_validator("label")
    @classmethod
    def single_line(cls, value):
        if not value.strip() or not value.isprintable():
            raise ValueError
        return value.strip()

    @model_validator(mode="after")
    def check_confirmation(self):
        if (self.manual or self.confirmed) and self.start_seconds is None:
            raise ValueError
        return self


def section(parts: list[Part]) -> Section:
    label = "Review this section"
    for part in parts:
        if isinstance(part, EvidencePart) and part.conflict not in (None, "selected"):
            continue
        cleaned = " ".join("".join(c if c.isprintable() else " " for c in part.text).split())
        if cleaned:
            label = split_opening(cleaned)[0][:80]
            break
    return Section(
        label=label, passage_ids=[p.id for p in parts], start_seconds=proposal(parts)
    )


def together(a: Part, b: Part):
    return position(a) is not None and position(a) == position(b)


def group(parts: list[Part]) -> list[Section]:
    def moment(part):
        stamp = position(part)
        return stamp if stamp is not None else -part.id

    result = []
    current = []
    previous = None
    for _, items in groupby(parts, key=moment):
        cluster = list(items)
        # Video OCR stays with speech. It cannot introduce a boundary or
        # change the word comparison between consecutive speech segments.
        content = [
            p.text
            for p in cluster
            if not (
                isinstance(p, EvidencePart)
                and isinstance(p.locator, Region)
                and p.locator.frame_ms is not None
            )
        ]
        if content:
            words = {
                w
                for w in normalized(" ".join(content)).split()
                if len(w) > 2 and w not in STOP_WORDS
            }
            if previous is not None and not previous.intersection(words):
                result.append(section(current))
                current = []
            previous = words
        current.extend(cluster)
    if current:
        result.append(section(current))
    return result


class Workspace(Record):
    schema_version: int = Field(ge=1, le=1)
    input_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    source: Input | None = None
    warnings: list[Extraction]
    passages: list[Part] = Field(min_length=1)
    chapters: list[Section] = Field(min_length=1)

    @model_validator(mode="after")
    def check_structure(self):
        ids = [p.id for p in self.passages]
        if len(set(ids)) != len(ids) or ids != [
            i for c in self.chapters for i in c.passage_ids
        ]:
            raise ValueError("Keep every passage once in source order.")
        if self.source is None:
            if self.warnings or any(
                not isinstance(p, TranscriptPart) or p.id != n
                for n, p in enumerate(self.passages, 1)
            ):
                raise ValueError
            starts = [position(p) for p in self.passages]
            if starts[0] != 0 or any(a >= b for a, b in pairwise(starts)):
                raise ValueError
        else:
            s = self.source
            if s.use not in ("both", "project") or any(
                w.slot != s.slot or w.status == "ok" for w in self.warnings
            ):
                raise ValueError
            for p in self.passages:
                if not isinstance(p, EvidencePart) or isinstance(p.locator, Context):
                    raise ValueError
                loc = p.locator
                category = {
                    "note": "text",
                    "caption": "captions",
                    "speech": "video",
                    "ocr": "video"
                    if isinstance(loc, Region) and loc.frame_ms is not None
                    else "image",
                }
                if loc.slot != s.slot or category[loc.origin] != s.category:
                    raise ValueError
            if self.passages != sorted(self.passages, key=order):
                raise ValueError
        by_id = {p.id: p for p in self.passages}
        for c in self.chapters:
            if not c.manual and c.start_seconds is not None:
                if c.start_seconds != proposal([by_id[i] for i in c.passage_ids]):
                    raise ValueError("Proposed start does not match its source.")
        boundaries = {c.passage_ids[0] for c in self.chapters}
        if any(b.id in boundaries and together(a, b) for a, b in pairwise(self.passages)):
            raise ValueError("Keep simultaneous passages together.")
        return self


def order(part: Part):
    return (position(part) or 0, part.id)


def from_transcript(raw: bytes):
    data = Transcript.model_validate_json(raw)
    parts = [TranscriptPart(id=i, **p.model_dump()) for i, p in enumerate(data.segments, 1)]
    return Workspace(
        schema_version=1,
        input_sha256=sha256(raw).hexdigest(),
        warnings=[],
        passages=parts,
        chapters=group(parts),
    )


def project(raw: bytes):
    report = Report.model_validate_json(raw)
    if report.purpose != "project":
        raise ChapterError("Choose project evidence. Discovery reports cannot supply chapters.")
    return report


def from_project(raw: bytes, report: Report, slot: int):
    source = next((s for s in report.sources if s.slot == slot), None)
    if not source or report.purpose != "project":
        raise ChapterError("Choose one listed project source.")
    flags = {}
    for c in report.conflicts:
        for i in c.alternatives:
            if c.correction:
                flags[i] = "corrected"
            elif c.selected is None:
                flags[i] = "unresolved"
            elif c.selected != i:
                flags[i] = "other"
            else:
                flags.setdefault(i, "selected")
    parts = [
        EvidencePart(**p.model_dump(), conflict=flags.get(p.id))
        for p in report.observations
        if not isinstance(p.locator, Context) and p.locator.slot == slot
    ]
    if not parts:
        raise ChapterError("No passages in this source. Choose a source with usable evidence.")
    parts.sort(key=order)
    return Workspace(
        schema_version=1,
        input_sha256=sha256(raw).hexdigest(),
        source=source,
        warnings=[w for w in report.extraction if w.slot == slot and w.status != "ok"],
        passages=parts,
        chapters=group(parts),
    )


def timestamp_list(work: Workspace, duration: int) -> str:
    chapters = work.chapters
    if len(chapters) < 3:
        raise ChapterError(
            "Export needs at least three chapters. Split a group or keep the outline."
        )
    for n, c in enumerate(chapters, 1):
        if c.start_seconds is None or not c.confirmed:
            raise ChapterError(
                f"Chapter {n} needs a confirmed start. Use review to set or confirm it."
            )
        if n == 1 and c.start_seconds != 0:
            raise ChapterError("Chapter 1 must start at 00:00. Check the opening.")
        if c.start_seconds >= duration:
            raise ChapterError(
                f"Chapter {n} is outside the video. Check the start and duration."
            )
        if n > 1 and c.start_seconds <= chapters[n - 2].start_seconds:
            raise ChapterError(
                f"Chapter {n} must start later than the previous chapter. Retime or merge."
            )
    for n, c in enumerate(chapters, 1):
        end = chapters[n].start_seconds if n < len(chapters) else duration
        if end - c.start_seconds < 10:
            raise ChapterError(
                f"Chapter {n} is shorter than 10 seconds. Check timing or merge."
            )
    return "".join(f"{elapsed(c.start_seconds)} {c.label}\n" for c in chapters)
