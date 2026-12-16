"""Private, offline project source snapshots and explicit discovery choices."""

import os
import stat
from collections.abc import Iterator
from contextlib import contextmanager
from hashlib import file_digest, sha256
from pathlib import Path
from typing import Annotated, BinaryIO, Literal, TextIO

from pydantic import Field, model_validator

from .captions import Cues, SourceText, UnsupportedCaptions, decode_text, parse_captions
from .local import Prompts, save_record
from .models import Line, Record

Use = Literal["project", "discovery", "both"]
CATEGORIES = {
    ".txt": "text",
    ".srt": "captions",
    ".vtt": "captions",
    ".mp4": "video",
    ".mov": "video",
    ".jpg": "image",
    ".jpeg": "image",
    ".png": "image",
}


class Source(Record):
    filename: str
    category: str
    byte_count: int = Field(gt=0)
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    use: Use

    @model_validator(mode="after")
    def check_name(self):
        if (
            not self.filename.isprintable()
            or "/" in self.filename
            or "\\" in self.filename
            or CATEGORIES.get(Path(self.filename).suffix.lower()) != self.category
        ):
            raise ValueError("Expected a supported filename matching the category.")
        return self


class Notes(Source):
    category: Literal["text"]
    text: SourceText


class Captions(Source):
    category: Literal["captions"]
    cues: Cues


class Media(Source):
    category: Literal["video", "image"]


class Metadata(Record):
    value: Line
    use: Use


class SourceList(Record):
    schema_version: int = Field(ge=1, le=1)
    sources: list[Annotated[Notes | Captions | Media, Field(discriminator="category")]]
    working_title: Metadata | None = None
    tags: Metadata | None = None

    @model_validator(mode="after")
    def check_sources(self):
        if not any(item.use in ("project", "both") for item in self.sources):
            raise ValueError("A project source is required.")
        if len({item.sha256 for item in self.sources}) != len(self.sources):
            raise ValueError("Duplicate sources.")
        return self


@contextmanager
def regular_file(path: Path) -> Iterator[BinaryIO]:
    """Never read a directory, device, pipe or final symlink, even during replacement."""
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode):
        raise OSError
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as handle:
        opened = os.fstat(fd)
        if not stat.S_ISREG(opened.st_mode) or not os.path.samestat(before, opened):
            raise OSError
        yield handle
        after = os.fstat(fd)
        if (after.st_size, after.st_mtime_ns) != (opened.st_size, opened.st_mtime_ns):
            raise OSError


def signature_matches(extension: str, header: bytes, size: int) -> bool:
    if extension == ".png":
        return header.startswith(b"\x89PNG\r\n\x1a\n")
    if extension in (".jpg", ".jpeg"):
        return header.startswith(b"\xff\xd8\xff")
    # Only recognize a leading file-type box. Do not infer codecs or playability.
    box_size = int.from_bytes(header[:4], "big")
    if not (16 <= box_size <= size and header[4:8] == b"ftyp"):
        return False
    brand = header[8:12]
    if extension == ".mov":
        return brand == b"qt  "
    return brand in (b"isom", b"mp41", b"mp42", b"avc1", b"M4V ") or (
        brand.startswith(b"iso") and brand[3:].isdigit()
    )


class RejectedSource(ValueError):
    """A fixed diagnostic safe to show without any file content."""


def read_source(path: Path) -> Notes | Captions | Media:
    suffix = path.suffix.lower()
    category = CATEGORIES.get(suffix)
    if category is None:
        raise RejectedSource("unsupported extension")
    with regular_file(path) as handle:
        size = os.fstat(handle.fileno()).st_size
        if not size:
            raise RejectedSource("empty file")
        fields = dict(filename=path.name, category=category, byte_count=size, use="project")
        if category in ("video", "image"):
            if not signature_matches(suffix, handle.read(16), size):
                raise RejectedSource("unsupported or mismatched media signature")
            handle.seek(0)
            return Media(**fields, sha256=file_digest(handle, "sha256").hexdigest())
        raw = handle.read()
    text = decode_text(raw)
    digest = sha256(raw).hexdigest()
    if category == "text":
        return Notes(**fields, sha256=digest, text=text)
    cues = parse_captions(text, "srt" if suffix == ".srt" else "vtt")
    return Captions(**fields, sha256=digest, cues=cues)


def excerpt(text: str) -> str:
    return repr(text[:100]) + ("…" if len(text) > 100 else "")


def preview(item: Notes | Captions | Media) -> str:
    if isinstance(item, Media):
        return "referenced only, unanalyzed"
    if isinstance(item, Notes):
        return f"untimed  {excerpt(item.text)}"
    end = max(cue.end_ms for cue in item.cues)
    count = len(item.cues)
    label = "cue" if count == 1 else "cues"
    return f"{count} {label}  {item.cues[0].start_ms}–{end} ms  {excerpt(item.cues[0].text)}"


def choose_use(ui: Prompts, label: str) -> str:
    return (
        ui.choose(
            f"{label} — project (Enter) / discovery / both / exclude?",
            ("", "project", "discovery", "both", "exclude"),
        )
        or "project"
    )


def show_use(ui: Prompts, label: str, use: Use):
    project = "yes" if use in ("both", "project") else "no"
    discovery = "yes" if use in ("both", "discovery") else "no"
    ui.tell(f"  Project {project:<3} | Discovery {discovery:<3} | {label}")


def summary(
    ui: Prompts, snapshot: SourceList, numbers: list[int] | None = None, *, full: bool = False
):
    if numbers is None:
        numbers = list(range(1, len(snapshot.sources) + 1))
    for number, item in zip(numbers, snapshot.sources, strict=True):
        ui.tell(f"[{number}] {item.filename!r}  {item.category}  {item.byte_count} bytes")
        if full and isinstance(item, Captions):
            show_use(ui, "Timed captions", item.use)
            for cue in item.cues:
                ui.tell(f"    {cue.start_ms}–{cue.end_ms} ms  {cue.text!r}")
        elif full and isinstance(item, Notes):
            show_use(ui, f"untimed  {item.text!r}", item.use)
        else:
            show_use(ui, preview(item), item.use)
    for label, field in (("Working title", snapshot.working_title), ("Tags", snapshot.tags)):
        if field is not None:
            show_use(ui, f"{label}  {field.value!r}", field.use)


def import_sources(ui: Prompts, error: TextIO, paths: list[Path], destination: Path) -> int:
    accepted = {}
    digests = set()
    rejected = []
    io_failure = False
    ui.tell(
        "Preview contains readable text. Discovery is optional and saved for future review."
    )
    for number, path in enumerate(paths, 1):
        try:
            item = read_source(path)
            if item.sha256 in digests:
                raise RejectedSource("duplicate file contents")
        except OSError:
            io_failure = True
            reason = "unreadable file, link or non-regular input"
        except RejectedSource as exc:
            reason = str(exc)
        except UnsupportedCaptions:
            reason = "unsupported caption structure or cue settings"
        except UnicodeDecodeError:
            reason = "expected UTF-8 text"
        except ValueError:
            reason = "invalid filename, blank or unsafe text, or malformed captions"
        else:
            digests.add(item.sha256)
            accepted[number] = item
            ui.tell(f"[{number}] Accepted {item.filename!r}  {item.category}  {preview(item)}")
            continue
        rejected.append(number)
        category = CATEGORIES.get(path.suffix.lower(), "unknown format")
        ui.tell(f"[{number}] Skipped {path.name!r}  {category}")
        print(f"[{number}] Rejected — {reason}.", file=error)
    if not accepted:
        return 1 if io_failure else 2

    selected = []
    selected_numbers = []
    excluded = []
    for number, item in accepted.items():
        use = choose_use(ui, f"[{number}] {item.filename!r}")
        if use == "exclude":
            excluded.append(number)
        else:
            item.use = use
            selected.append(item)
            selected_numbers.append(number)
    if not any(item.use != "discovery" for item in selected):
        print("Select at least one source for the project. Nothing saved.", file=error)
        return 2

    metadata = {}
    for key, label in (("working_title", "Working title"), ("tags", "Tags (comma-separated)")):
        if value := ui.optional_line(f"{label} (Enter to skip)?"):
            use = choose_use(ui, label)
            if use == "exclude":
                excluded.append(label)
            else:
                metadata[key] = Metadata(value=value, use=use)

    snapshot = SourceList(schema_version=1, sources=selected, **metadata)
    ui.tell(
        "Review the new list. It retains readable text, filenames, fingerprints and choices."
    )
    summary(ui, snapshot, selected_numbers)
    if excluded:
        ui.tell("Excluded from input  " + ", ".join(map(str, excluded)))
    if rejected:
        ui.tell("Rejected inputs  " + ", ".join(map(str, rejected)))
    ui.tell(f"Private destination  {str(destination)!r}")
    if ui.choose("Save this list (yes/no, Enter cancels)?", ("yes", "no", "")) != "yes":
        ui.tell("Import cancelled.")
        return 0
    save_record(destination, snapshot)
    ui.tell("Source list saved.")
    return 0


def review_sources(ui: Prompts, source: Path, check: Path | None):
    with regular_file(source) as handle:
        snapshot = SourceList.model_validate_json(handle.read())
    summary(ui, snapshot, full=True)
    if check is not None:
        with regular_file(check) as handle:
            digest = file_digest(handle, "sha256").hexdigest()
        for number, item in enumerate(snapshot.sources, 1):
            if item.sha256 == digest:
                ui.tell(f"The supplied file matches source [{number}] {item.filename!r}.")
                return
        ui.tell("No matching source in this list.")
