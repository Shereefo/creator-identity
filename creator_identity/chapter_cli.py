"""Terminal controls for local chapter workspaces."""

import re
from pathlib import Path

from pydantic import ValidationError

from .chapters import (
    ChapterError,
    Section,
    TranscriptPart,
    Workspace,
    from_project,
    from_transcript,
    position,
    project,
    proposal,
    section,
    timestamp_list,
    together,
)
from .evidence import Timed, describe
from .local import Prompts, save_record, save_text
from .render import elapsed
from .sources import regular_file


def read(path: Path):
    with regular_file(path) as handle:
        return handle.read()


def seconds(value: str):
    if not re.fullmatch(r"(?:[0-9]{1,8}:)?[0-5]?[0-9]:[0-5][0-9]|[0-9]{1,10}", value):
        raise ChapterError("Use whole seconds, MM:SS or HH:MM:SS.")
    total = 0
    for unit in value.split(":"):
        total = total * 60 + int(unit)
    return total


def create(ui, args):
    if args.transcript:
        if args.source is not None:
            raise ChapterError("--source applies only to project evidence.")
        return from_transcript(read(args.transcript))
    raw = read(args.evidence)
    report = project(raw)
    for s in report.sources:
        ui.tell(f"[{s.slot}] {s.filename!r} | {s.category}")
    slot = args.source if args.source is not None else ui.ask("Choose one source number:")
    if slot not in {str(s.slot) for s in report.sources}:
        raise ChapterError("Choose one listed project source.")
    return from_project(raw, report, int(slot))


def show(ui: Prompts, work: Workspace):
    ui.tell("Private chapter outline. Original passage times are shown in milliseconds.")
    if work.source:
        ui.tell(f"Source {work.source.slot} | {work.source.filename!r}")
    for warning in work.warnings:
        ui.tell(f"Coverage gap | {warning.operation} {warning.status} | {warning.detail!r}")
    passages = {p.id: p for p in work.passages}
    last_end = 0
    for n, c in enumerate(work.chapters, 1):
        when = "unset" if c.start_seconds is None else elapsed(c.start_seconds)
        if c.start_seconds is not None:
            when += " (manual)" if c.manual else " (from source)"
        state = "confirmed" if c.confirmed else "needs confirmation"
        ui.tell(f"Chapter {n} | {when} | {state} | {c.label!r}")
        for i in c.passage_ids:
            p = passages[i]
            if isinstance(p, TranscriptPart):
                ui.tell(f"  [{i}] {p.text!r} — transcript at {position(p)} ms")
                continue
            ui.tell("  " + describe(p))
            if p.conflict:
                ui.tell(f"  Evidence conflict | {p.conflict}. Check the label.")
            if isinstance(p.locator, Timed):
                if p.locator.start_ms < last_end:
                    ui.tell("  Overlap with an earlier passage. Check the boundary.")
                last_end = max(last_end, p.locator.end_ms)


def number(value):
    if not re.fullmatch("[1-9][0-9]{0,9}", value):
        raise ChapterError("Use a displayed positive number.")
    return int(value)


def change(work: Workspace, command: str):
    """Edit one boundary without silently confirming a changed interval."""
    fields = command.split(maxsplit=2)
    action = fields[0].lower()
    expected = {
        "rename": 3,
        "split": 3,
        "merge": 3,
        "time": 3,
        "clear": 2,
        "confirm": 2,
        "defer": 2,
    }
    if expected.get(action) != len(fields):
        raise ChapterError("Check the command and number of arguments.")
    index = number(fields[1]) - 1
    chapters = work.chapters
    if index >= len(chapters):
        raise ChapterError("Choose a displayed chapter number.")
    c = chapters[index]
    if action == "rename":
        try:
            chapters[index] = Section(**(c.model_dump() | {"label": fields[2]}))
        except ValidationError:
            raise ChapterError("Enter a printable single-line label.") from None
    elif action == "split":
        boundary = number(fields[2])
        if boundary not in c.passage_ids[1:]:
            raise ChapterError("Split before a passage after the first in this chapter.")
        lookup = {p.id: p for p in work.passages}
        cut = c.passage_ids.index(boundary)
        right = [lookup[i] for i in c.passage_ids[cut:]]
        if together(lookup[c.passage_ids[cut - 1]], right[0]):
            raise ChapterError("Simultaneous observations must stay together.")
        chapters.insert(index + 1, section(right))
        c.passage_ids = c.passage_ids[:cut]
        if not c.manual and c.start_seconds is not None:
            # A split can leave only frame context before the first speech.
            if proposal([lookup[i] for i in c.passage_ids]) is None:
                c.start_seconds = None
                if index:
                    chapters[index - 1].confirmed = False
        c.confirmed = False
    elif action == "merge":
        if number(fields[2]) != index + 2 or index + 1 >= len(chapters):
            raise ChapterError("Merge neighboring chapters in order.")
        c.passage_ids.extend(chapters.pop(index + 1).passage_ids)
        c.confirmed = False
    elif action == "confirm":
        if c.start_seconds is None:
            raise ChapterError("Set a start with time before confirming.")
        c.confirmed = True
    elif action == "defer":
        c.confirmed = False
    else:
        new = seconds(fields[2]) if action == "time" else None
        c.manual = new is not None
        if c.start_seconds != new:
            c.start_seconds = new
            c.confirmed = False
            if index:
                chapters[index - 1].confirmed = False


def edit(ui, work):
    ui.tell("Use chapter N and passage ID P. Merge keeps the first title and start.")
    ui.tell("rename N TITLE | split N P | merge N NEXT | time N TIME | clear N")
    ui.tell("confirm N | defer N | show | save | cancel")
    while True:
        cmd = ui.ask("Edit (Enter cancels)?").strip()
        if not cmd or cmd.lower() == "cancel":
            return False
        if cmd.lower() == "save":
            show(ui, work)
            return True
        if cmd.lower() == "show":
            show(ui, work)
            continue
        try:
            change(work, cmd)
        except ChapterError as exc:
            ui.tell(str(exc))
            continue
        if cmd.lower().startswith("confirm "):
            ui.tell("Start confirmed.")
        else:
            show(ui, work)


def confirm(ui, destination):
    ui.tell(f"New file  {str(destination)!r}")
    return ui.choose("Save (yes/no, Enter cancels)?", ("yes", "no", "")) == "yes"


def chapters(ui: Prompts, args):
    if args.action == "create":
        work = create(ui, args)
    else:
        work = Workspace.model_validate_json(read(args.workspace))
    show(ui, work)
    if args.action == "export":
        raw = ui.ask("Final video duration in seconds, MM:SS or HH:MM:SS?").strip()
        if not raw:
            raise ChapterError("Supply the final video duration to check the last chapter.")
        text = timestamp_list(work, seconds(raw))
        ui.tell("Timestamp list")
        ui.tell(text.rstrip("\n"))
        if confirm(ui, args.out):
            save_text(args.out, text)
            ui.tell("Timestamp list exported.")
        else:
            ui.tell("Export cancelled.")
        return
    if args.action == "review":
        if not args.out:
            return
        if not edit(ui, work):
            ui.tell("Review cancelled.")
            return
    if confirm(ui, args.out):
        save_record(args.out, Workspace.model_validate(work.model_dump()))
        ui.tell("Outline saved. Use chapters review to edit or confirm starts.")
    else:
        ui.tell("Save cancelled.")
