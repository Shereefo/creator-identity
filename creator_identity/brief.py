"""Private per-video choices. Only explicit selections enter the saved record."""

from typing import Annotated, Literal, get_args

from pydantic import Field, model_validator

from .chapters import ChapterError, Workspace, timestamp_list
from .evidence import Context, Observation, Positive
from .models import Line, Record

Digest = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
Name = Literal["goal", "audience", "keywords", "cta", "title", "tags"]
NAMES = get_args(Name)


class BriefError(ValueError):
    """A safe, fixed explanation for the creator."""


class Suggestion(Record):
    origin: Literal["creator", "profile", "sources", "correction"]
    text: Line
    conflict: Positive | None = None

    @model_validator(mode="after")
    def reference(self):
        if (self.origin == "correction") != (self.conflict is not None):
            raise ValueError
        return self


Candidate = Suggestion | Observation


class Decision(Record):
    candidates: list[Candidate] = Field(min_length=1)
    selected: str | None = None
    pending: bool

    def values(self):
        return list(dict.fromkeys(c.text for c in self.candidates))

    @model_validator(mode="after")
    def choices(self):
        if self.selected is None and not self.pending:
            raise ValueError
        if self.selected is not None and self.selected not in self.values():
            raise ValueError
        if len({c.model_dump_json() for c in self.candidates}) != len(self.candidates):
            raise ValueError
        return self

    def add(self, candidate: Candidate):
        if candidate.text not in self.values():
            self.pending = True
        if candidate not in self.candidates:
            self.candidates.append(candidate)


class ChapterCheck(Record):
    outline_sha256: Digest
    report_sha256: Digest | None = None
    linked: bool
    duration: Positive | None = None
    message: Line


class Brief(Record):
    schema_version: int = Field(ge=1, le=1)
    fields: dict[Name, Decision] = Field(default_factory=dict)
    duration: Positive | None = None
    profile_sha256: Digest | None = None
    list_sha256: Digest | None = None
    report_sha256: Digest | None = None
    check: ChapterCheck | None = None

    @model_validator(mode="after")
    def references(self):
        seen = {}
        for name, decision in self.fields.items():
            for item in decision.candidates:
                if isinstance(item, Observation):
                    if not self.report_sha256 or isinstance(item.locator, Context):
                        raise ValueError
                    if seen.setdefault(item.id, item) != item:
                        raise ValueError
                elif item.origin == "profile":
                    if name != "audience" or not self.profile_sha256:
                        raise ValueError
                elif item.origin == "sources":
                    if name not in ("title", "tags") or not self.list_sha256:
                        raise ValueError
                elif item.origin == "correction" and not self.report_sha256:
                    raise ValueError
        if self.report_sha256 and not self.list_sha256:
            raise ValueError
        if self.check:
            if self.check.duration != self.duration:
                raise ValueError
            if self.check.linked and not self.check.report_sha256:
                raise ValueError
            if self.report_sha256 and self.check.report_sha256 not in (
                None,
                self.report_sha256,
            ):
                raise ValueError
        return self

    def add(self, name: Name, item: Candidate):
        if name not in self.fields:
            self.fields[name] = Decision(candidates=[item], pending=True)
        else:
            self.fields[name].add(item)
        if isinstance(item, Suggestion) and item.origin == "creator":
            self.fields[name].selected = item.text
            self.fields[name].pending = False

    def check_outline(self, work: Workspace, digest: str, linked: bool):
        if self.duration is None:
            message = "Enter the final duration to check chapter timing."
        else:
            try:
                timestamp_list(work, self.duration)
                message = "Timing passed for this duration."
            except ChapterError as error:
                message = str(error)
        self.check = ChapterCheck(
            outline_sha256=digest,
            report_sha256=work.input_sha256 if work.source else None,
            linked=linked,
            duration=self.duration,
            message=message,
        )
