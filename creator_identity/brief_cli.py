"""Explicit input selection and review for a single video's private brief."""

import re
from hashlib import sha256

from pydantic import ValidationError

from .brief import NAMES, Brief, BriefError, Candidate, Suggestion
from .chapters import Workspace, from_project
from .evidence import Context, Observation, Report, describe
from .local import Prompts, save_record
from .models import load_profile
from .sources import Source, SourceList, regular_file


def read(path):
    with regular_file(path) as handle:
        return handle.read()


def match(expected, actual):
    if expected is not None and expected != actual:
        raise BriefError("Inputs do not match. Use the original files or start a fresh brief.")


class Inputs:
    """Validate the supplied files together before showing any private contents."""

    def __init__(self, args, brief: Brief):
        self.options: dict[str, Candidate] = {}
        self.notes = []
        self.work = None
        self.linked = False
        snapshot = report = None
        if args.profile:
            raw = read(args.profile)
            self.profile_digest = sha256(raw).hexdigest()
            match(brief.profile_sha256, self.profile_digest)
            audience = load_profile(raw).audience
            if audience:
                self.options["profile"] = Suggestion(origin="profile", text=audience)
            else:
                self.notes.append("Profile has no audience yet.")
        if args.sources:
            raw = read(args.sources)
            self.list_digest = sha256(raw).hexdigest()
            match(brief.list_sha256, self.list_digest)
            snapshot = SourceList.model_validate_json(raw)
            for key, meta in [("title", snapshot.working_title), ("tags", snapshot.tags)]:
                if meta and meta.use in ("project", "both"):
                    self.options[key] = Suggestion(origin="sources", text=meta.value)
        if args.evidence:
            report_bytes = read(args.evidence)
            self.report_digest = sha256(report_bytes).hexdigest()
            match(brief.report_sha256, self.report_digest)
            report = Report.model_validate_json(report_bytes)
            if report.purpose != "project":
                raise BriefError("Choose a project report. Discovery is private.")
            match(brief.list_sha256, report.list_sha256)
            if snapshot:
                match(self.list_digest, report.list_sha256)
                for source in report.sources:
                    if source.slot > len(snapshot.sources):
                        raise BriefError("Unknown project source.")
                    original = snapshot.sources[source.slot - 1]
                    match(
                        source.model_dump(exclude={"slot"}),
                        original.model_dump(include=set(Source.model_fields)),
                    )
            self.list_digest = report.list_sha256
            if brief.check:
                match(brief.check.report_sha256, self.report_digest)
            for item in report.observations:
                # Title and tags come directly from the permission-bearing source list.
                if not isinstance(item.locator, Context):
                    self.options[str(item.id)] = item
            for n, conflict in enumerate(report.conflicts, 1):
                state = "unresolved"
                if conflict.selected:
                    state = f"selected {conflict.selected}"
                elif conflict.correction:
                    state = f"corrected with c{n}"
                    self.options[f"c{n}"] = Suggestion(
                        origin="correction", text=conflict.correction, conflict=n
                    )
                self.notes.append(
                    f"Report {conflict.field!r} {conflict.alternatives} | {state}"
                )
        if args.chapters:
            data = read(args.chapters)
            self.outline_digest = sha256(data).hexdigest()
            self.work = Workspace.model_validate_json(data)
            if self.work.source:
                match(brief.report_sha256, self.work.input_sha256)
                if report:
                    match(self.report_digest, self.work.input_sha256)
                    original = from_project(report_bytes, report, self.work.source.slot)
                    if (
                        original.source != self.work.source
                        or original.passages != self.work.passages
                    ):
                        raise BriefError("Choose the outline for this project source.")
                    self.linked = True
        self.verify_saved(brief, args)

    def verify_saved(self, brief, args):
        for name, decision in brief.fields.items():
            for item in decision.candidates:
                if isinstance(item, Observation):
                    if args.evidence:
                        match(item, self.options.get(str(item.id)))
                elif item.origin == "correction" and args.evidence:
                    match(item, self.options.get(f"c{item.conflict}"))
                elif item.origin == "sources" and args.sources:
                    match(item, self.options.get(name))
                elif item.origin == "profile" and args.profile:
                    match(item, self.options.get("profile"))

    def add(self, brief, key, name):
        item = self.options.get(key)
        if not item:
            raise BriefError("Pick a listed input.")
        required = {"profile": "audience", "title": "title", "tags": "tags"}.get(key)
        if required and name != required:
            raise BriefError(f"Use add {key} {required}.")
        if key == "profile":
            brief.profile_sha256 = self.profile_digest
        elif key in ("title", "tags"):
            brief.list_sha256 = self.list_digest
        else:
            brief.list_sha256 = self.list_digest
            brief.report_sha256 = self.report_digest
        brief.add(name, item)


def display(ui, brief):
    ui.tell("Private video brief")
    for name in NAMES:
        field = brief.fields.get(name)
        if not field:
            ui.tell(f"{name} | skipped")
            continue
        state = "unresolved" if field.pending else "confirmed"
        ui.tell(f"{name} | {state}")
        for n, value in enumerate(field.values(), 1):
            marker = ""
            if value == field.selected:
                marker = " (previous choice)" if field.pending else " (chosen)"
            ui.tell(f"  {n}. {value!r}{marker}")
            for item in field.candidates:
                if item.text != value:
                    continue
                if isinstance(item, Observation):
                    ui.tell("    " + describe(item))
                elif item.conflict:
                    ui.tell(f"    report correction c{item.conflict}")
                else:
                    ui.tell("    " + item.origin)
    ui.tell(f"duration | {brief.duration} seconds" if brief.duration else "duration | skipped")
    if brief.check:
        label = "linked to report" if brief.check.linked else "independently supplied"
        ui.tell(f"Chapters ({label}) | {brief.check.message!r}")


def edit(brief, inputs, command):
    parts = command.split(maxsplit=2)
    if len(parts) == 3 and parts[0] == "add" and parts[2] in NAMES:
        inputs.add(brief, parts[1], parts[2])
        return
    if len(parts) < 2:
        raise BriefError("Check the command and field.")
    action, name = parts[:2]
    if name == "duration":
        if action == "clear" and len(parts) == 2:
            duration = None
        elif action == "set" and len(parts) == 3 and re.fullmatch("[1-9][0-9]{0,9}", parts[2]):
            duration = int(parts[2])
        else:
            raise BriefError("Use set duration with positive whole seconds or clear duration.")
        if duration != brief.duration and brief.check:
            brief.check.duration = duration
            brief.check.message = "Duration changed. Supply --chapters again to recheck."
        brief.duration = duration
        return
    if name not in NAMES:
        raise BriefError("Choose a listed field.")
    field = brief.fields.get(name)
    if action == "set" and len(parts) == 3:
        brief.add(name, Suggestion(origin="creator", text=parts[2]))
    elif action == "clear" and len(parts) == 2:
        brief.fields.pop(name, None)
    elif action == "defer" and len(parts) == 2 and field:
        field.pending = True
    elif action == "choose" and len(parts) == 3 and field:
        choices = {str(i): v for i, v in enumerate(field.values(), 1)}
        if parts[2] not in choices:
            raise BriefError("Choose a displayed value number.")
        field.selected = choices[parts[2]]
        field.pending = False
    else:
        raise BriefError("Check the command, field and value.")


def run_brief(ui: Prompts, args):
    brief = (
        Brief.model_validate_json(read(args.source))
        if args.action == "review"
        else Brief(schema_version=1)
    )
    if not args.out:
        display(ui, brief)
        return
    inputs = Inputs(args, brief)
    for key, item in inputs.options.items():
        ui.tell(describe(item) if isinstance(item, Observation) else f"[{key}] {item.text!r}")
    for note in inputs.notes:
        ui.tell(note)
    ui.tell("Fields: goal, audience, keywords, cta (call to action), title, tags, duration.")
    if inputs.options:
        ui.tell("Use add with a bracketed input ID, then choose with a field value number.")
    ui.tell("set FIELD TEXT | set duration SECONDS | add INPUT FIELD | choose FIELD NUMBER")
    ui.tell("defer FIELD | clear FIELD | show | save | cancel")
    while True:
        if inputs.work:
            brief.check_outline(inputs.work, inputs.outline_digest, inputs.linked)
        display(ui, brief)
        cmd = ui.ask("Edit (Enter cancels)?").strip()
        if cmd in ("", "cancel"):
            break
        if cmd == "save":
            if (
                ui.choose(
                    f"Save this preview to {str(args.out)!r} (yes/no)?", ("yes", "no", "")
                )
                == "yes"
            ):
                save_record(args.out, Brief.model_validate(brief.model_dump()))
                ui.tell("Private brief saved.")
                return
            break
        if cmd == "show":
            continue
        try:
            edit(brief, inputs, cmd)
        except BriefError as error:
            ui.tell(str(error))
        except ValidationError:
            ui.tell("Use nonblank text without control characters.")
    ui.tell("Brief cancelled.")
