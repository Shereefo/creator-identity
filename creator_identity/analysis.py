"""Purpose-scoped analysis and read-only or copy-on-review evidence commands."""

from hashlib import sha256
from pathlib import Path

from .evidence import (
    Conflict,
    Context,
    Extraction,
    Finding,
    Input,
    Observation,
    Passage,
    Purpose,
    Report,
    Timed,
    describe,
    find_conflicts,
    topics_for,
)
from .local import Prompts, save_record
from .media import extract, preflight
from .sources import Captions, Media, Notes, SourceList, regular_file


class AnalysisError(ValueError):
    """A fixed diagnostic that never contains a path or file contents."""


def slot_id(value: str, count: int) -> int:
    if not value.isascii() or not value.isdecimal() or not 1 <= int(value) <= count:
        raise AnalysisError("Invalid source number.")
    return int(value)


def text_findings(slot: int, source: Notes | Captions) -> list[Finding]:
    if isinstance(source, Notes):
        return [
            Finding(text=line, locator=Passage(slot=slot, line=n))
            for n, line in enumerate(source.text.split("\n"), 1)
            if line.strip()
        ]
    return [
        Finding(
            text=cue.text,
            locator=Timed(
                origin="caption", slot=slot, start_ms=cue.start_ms, end_ms=cue.end_ms
            ),
        )
        for cue in source.cues
    ]


def show_operations(ui: Prompts, operations: list[Extraction]):
    for op in operations:
        times = f" at {op.frame_times_ms} ms" if op.frame_times_ms else ""
        ui.tell(f"Source {op.slot} | {op.operation} {op.status} | {op.detail!r}{times}")


def analyze(
    ui: Prompts,
    source_list: Path,
    purpose: Purpose,
    exclude: list[str],
    media: list[list[str]],
    model: Path | None,
    destination: Path,
):
    with regular_file(source_list) as handle:
        raw = handle.read()
    snapshot = SourceList.model_validate_json(raw)
    count = len(snapshot.sources)
    excluded = {slot_id(s, count) for s in exclude if s not in ("title", "tags")}
    selected = {
        i: source
        for i, source in enumerate(snapshot.sources, 1)
        if i not in excluded and source.use in (purpose, "both")
    }
    contexts = {
        key: item
        for key, item in (("title", snapshot.working_title), ("tags", snapshot.tags))
        if item and key not in exclude and item.use in (purpose, "both")
    }
    if not selected:
        raise AnalysisError("No eligible sources.")
    supplied = {}
    for number, path in media:
        slot = slot_id(number, count)
        if slot in supplied or not isinstance(selected.get(slot), Media):
            raise AnalysisError("Expected one eligible media source per slot.")
        supplied[slot] = Path(path)
    if model and not any(selected[n].category == "video" for n in supplied):
        raise AnalysisError("A model requires a supplied video.")

    ui.tell(f"Offline {purpose} analysis. Evidence contains readable private text.")
    for slot, source in selected.items():
        plan = (
            preflight(source, supplied.get(slot), model)
            if isinstance(source, Media)
            else "read saved text"
        )
        ui.tell(f"[{slot}] {source.filename!r}  {plan}")
    for key in contexts:
        ui.tell(f"Include {key} as creator context.")
    ui.tell(f"New report  {str(destination)!r}")
    if ui.choose("Analyze and save (yes/no, Enter cancels)?", ("yes", "no", "")) != "yes":
        ui.tell("Analysis cancelled.")
        return

    inputs = {}
    findings = []
    operations = []
    for slot, source in selected.items():
        inputs[slot] = Input(
            slot=slot, **source.model_dump(include=set(Input.model_fields) - {"slot"})
        )
        if isinstance(source, Media):
            items, status = extract(slot, source, supplied.get(slot), model)
            operations.extend(status)
        else:
            items = text_findings(slot, source)
            operations.append(
                Extraction(
                    slot=slot,
                    operation="text",
                    status="ok",
                    detail=f"{len(items)} observations",
                )
            )
        findings.extend(items)
    show_operations(ui, operations)
    if not findings:
        ui.tell("No usable evidence. Nothing saved.")
        if any(op.status == "failed" for op in operations):
            raise OSError
        raise AnalysisError("No usable evidence.")
    for key, field in contexts.items():
        findings.append(Finding(text=field.value, locator=Context(origin=key)))
    observations = [
        Observation(id=n, text=f.text, locator=f.locator) for n, f in enumerate(findings, 1)
    ]
    report = Report(
        schema_version=1,
        purpose=purpose,
        list_sha256=sha256(raw).hexdigest(),
        sources=list(inputs.values()),
        extraction=operations,
        observations=observations,
        topics=topics_for(observations, inputs),
        conflicts=find_conflicts(observations),
    )
    ui.tell(f"{len(observations)} observations, {len(report.conflicts)} possible conflicts.")
    if any(op.status != "ok" for op in operations):
        if (
            ui.choose("Save incomplete report (yes/no, Enter cancels)?", ("yes", "no", ""))
            != "yes"
        ):
            ui.tell("Analysis cancelled.")
            return
    save_record(destination, report)
    ui.tell("Evidence saved. Use evidence review to inspect the report.")


def decision(conflict: Conflict) -> str:
    if conflict.selected is not None:
        return f"selected observation {conflict.selected}"
    if conflict.correction is not None:
        return f"creator correction {conflict.correction!r}"
    return "unresolved"


def show_conflict(ui: Prompts, report: Report, conflict: Conflict):
    ui.tell(f"Possible disagreement — {conflict.field!r} — {decision(conflict)}")
    for number in conflict.alternatives:
        ui.tell("  " + describe(report.observations[number - 1]))


def resolve(ui: Prompts, conflict: Conflict) -> Conflict:
    choices = tuple(str(i) for i in conflict.alternatives)
    answer = ui.choose(
        "Pick an ID, correct, unresolved or Enter to keep?",
        (*choices, "correct", "unresolved", ""),
    )
    if not answer:
        return conflict
    correction = None
    if answer == "correct":
        while not (correction := ui.optional_line("Enter a nonblank correction:")):
            ui.tell("A correction cannot be blank.")
    return Conflict(
        field=conflict.field,
        alternatives=conflict.alternatives,
        selected=int(answer) if answer in choices else None,
        correction=correction,
    )


def review(ui: Prompts, path: Path, destination: Path | None):
    with regular_file(path) as handle:
        report = Report.model_validate_json(handle.read())
    ui.tell(f"Evidence for {report.purpose}")
    for source in report.sources:
        ui.tell(f"Source {source.slot}  {source.filename!r}")
    show_operations(ui, report.extraction)
    for item in report.observations:
        ui.tell(describe(item))
    ui.tell("Candidate topics. Recurrence counts distinct sources only.")
    for topic in report.topics:
        ui.tell(
            f"{topic.term!r}  mentions {topic.mentions}  sources {topic.distinct_sources}"
            f"  observations {topic.observations}" + ("  recurring" if topic.recurring else "")
        )
    for conflict in report.conflicts:
        show_conflict(ui, report, conflict)
    if destination is None:
        return

    valid = {str(i.id) for i in report.observations if not isinstance(i.locator, Context)}
    while numbers := ui.ask(
        "Group observation IDs separated by spaces (Enter to finish)?"
    ).split():
        if (
            len(set(numbers)) < 2
            or len(numbers) != len(set(numbers))
            or not valid.issuperset(numbers)
        ):
            ui.tell("Choose distinct non-metadata observation IDs.")
            continue
        report.conflicts.append(
            Conflict(field="manual group", alternatives=list(map(int, numbers)))
        )
    for index, conflict in enumerate(report.conflicts):
        show_conflict(ui, report, conflict)
        report.conflicts[index] = resolve(ui, conflict)
    ui.tell(f"Review decisions for {str(destination)!r}")
    for conflict in report.conflicts:
        ui.tell(f"{conflict.field!r} {conflict.alternatives} — {decision(conflict)}")
    if ui.choose("Save a new report (yes/no, Enter cancels)?", ("yes", "no", "")) != "yes":
        ui.tell("Review cancelled.")
        return
    save_record(destination, report)
    ui.tell("Reviewed copy saved.")
