"""Read offline text and caption cues without converting them to draft chapters."""

import re
from itertools import pairwise
from typing import Annotated, Literal

from pydantic import AfterValidator, Field, TypeAdapter, model_validator

from .models import Record


def validate_text(value: str) -> str:
    if not value.strip() or re.search(r"[\x00-\x08\x0b-\x1f\x7f]", value):
        raise ValueError("Expected nonblank text without control characters.")
    return value


SourceText = Annotated[str, AfterValidator(validate_text)]


class Cue(Record):
    start_ms: int = Field(ge=0)
    end_ms: int = Field(gt=0)
    text: SourceText

    @model_validator(mode="after")
    def check_duration(self):
        if self.end_ms <= self.start_ms:
            raise ValueError("Expected a positive cue duration.")
        return self


def check_order(cues: list[Cue]) -> list[Cue]:
    if any(first.start_ms > second.start_ms for first, second in pairwise(cues)):
        raise ValueError("Cue starts must be in order.")
    return cues


Cues = Annotated[list[Cue], Field(min_length=1), AfterValidator(check_order)]
CUE_LIST = TypeAdapter(Cues)
SRT_TIME = re.compile(r"([0-9]{2,}):([0-5][0-9]):([0-5][0-9]),([0-9]{3})")
VTT_TIME = re.compile(r"(?:([0-9]{2,}):)?([0-5][0-9]):([0-5][0-9])\.([0-9]{3})")


class UnsupportedCaptions(ValueError):
    """The file uses a structure outside the supported caption subset."""


def decode_text(data: bytes) -> str:
    return validate_text(data.decode("utf-8-sig").replace("\r\n", "\n"))


def milliseconds(value: str, clock: re.Pattern[str]) -> int:
    match = clock.fullmatch(value)
    if not match:
        raise ValueError("Malformed timestamp.")
    hours, minutes, seconds, fraction = map(int, match.groups("0"))
    return ((hours * 60 + minutes) * 60 + seconds) * 1000 + fraction


def parse_captions(text: str, kind: Literal["srt", "vtt"]) -> list[Cue]:
    """Parse an entire document. Never salvage a subset of a malformed track."""
    blocks = re.split(r"\n(?:[ \t]*\n)+", text.strip("\n"))
    vtt = kind == "vtt"
    if vtt:
        header = blocks.pop(0)
        if header.startswith("WEBVTT") and "\n" in header:
            raise UnsupportedCaptions
        if not re.fullmatch(r"WEBVTT(?:[ \t].*)?", header) or "-->" in header:
            raise ValueError("Invalid or unsupported WebVTT header.")

    cues = []
    clock = VTT_TIME if vtt else SRT_TIME
    for block in blocks:
        lines = block.split("\n")
        if vtt:
            if re.fullmatch(r"NOTE(?:[ \t].*)?", lines[0]):
                continue
            if lines[0].strip() in ("STYLE", "REGION"):
                raise UnsupportedCaptions
            if "-->" not in lines[0]:
                lines = lines[1:]  # Optional cue identifier.
        else:
            if not re.fullmatch(r"[0-9]+", lines[0]):
                raise ValueError("Expected an SRT sequence number.")
            lines = lines[1:]
        if len(lines) < 2:
            raise ValueError("Incomplete caption.")
        timing, *payload = lines
        tokens = timing.split()
        if len(tokens) < 3 or tokens[1] != "-->":
            raise ValueError("Invalid timing line.")
        if len(tokens) > 3 and (
            not vtt
            or any(not re.fullmatch(r"[a-z]+:[^\s>]+", setting) for setting in tokens[3:])
        ):
            raise UnsupportedCaptions
        if any("-->" in line for line in payload):
            raise ValueError("Unexpected timing line in cue text.")
        cues.append(
            Cue(
                start_ms=milliseconds(tokens[0], clock),
                end_ms=milliseconds(tokens[2], clock),
                text="\n".join(payload),
            )
        )
    return CUE_LIST.validate_python(cues)
