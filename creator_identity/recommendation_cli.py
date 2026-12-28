"""Interactive offline recommendation reports. Only explicit paths are opened."""

from .analysis import AnalysisError, decision
from .discovery import Collection
from .evidence import Context, Report, describe
from .local import Prompts, save_record
from .models import load_profile
from .onboarding import QUESTIONS
from .recommendations import (
    Answer,
    Decision,
    Evidence,
    Recommendations,
    Sample,
    build,
    subset,
)
from .sources import regular_file


def read(path):
    with regular_file(path) as handle:
        return handle.read()


def inputs(args):
    sources = []
    conflicts = []
    if args.profile:
        profile = load_profile(read(args.profile))
        for stage, text in (getattr(profile, "discovery_answers", None) or {}).items():
            sources.append(Answer(stage=stage, text=text))
    if args.collection:
        collection = Collection.model_validate_json(read(args.collection))
        for number, entry in enumerate(collection.entries, 1):
            sources.append(Sample(number=number, **entry.model_dump()))
    if args.evidence:
        report = Report.model_validate_json(read(args.evidence))
        if report.purpose != "discovery":
            raise AnalysisError("Choose an evidence report created with --purpose discovery.")
        conflicts = report.conflicts
        for s in report.sources:
            sources.append(
                Evidence(
                    **s.model_dump(),
                    observations=[
                        o
                        for o in report.observations
                        if not isinstance(o.locator, Context) and o.locator.slot == s.slot
                    ],
                    warnings=[
                        w for w in report.extraction if w.slot == s.slot and w.status != "ok"
                    ],
                )
            )
    if not sources:
        raise AnalysisError(
            "Supply a collection, a profile with answers or discovery evidence."
        )
    return sources, conflicts


def label(s):
    if isinstance(s, Answer):
        return f"Discovery answer | {QUESTIONS[s.stage]} | {s.text!r}"
    if isinstance(s, Sample):
        use = "voice only" if s.purpose == "writing_style" else "discovery"
        return f"{s.category} | {use} | {s.source!r} | {s.content[:90]!r}"
    return f"Discovery evidence | {s.filename!r} | observations {len(s.observations)}"


def select(ui, sources, exclude=False):
    available = {s.key.lower(): s.key for s in sources}
    for source in sources:
        ui.tell(f"[{source.key}] {label(source)}")
    action = "Exclude" if exclude else "Include"
    while True:
        keys = (
            ui.ask(f"{action} IDs separated by spaces, all or Enter to cancel?").lower().split()
        )
        if not keys:
            return set()
        if keys == ["all"]:
            return set(available.values())
        if len(keys) == len(set(keys)) and all(k in available for k in keys):
            return {available[k] for k in keys}
        ui.tell("Choose distinct IDs from the list.")


def verdict(d):
    if not d:
        return "open"
    return f"refine to {d.refinement!r}" if d.refinement else d.choice


def show(ui: Prompts, report: Recommendations):
    ui.tell("Private recommendations. Decisions stay here. Edit profiles manually.")
    sources = {s.key: s for s in report.selection.sources}
    observations = {}
    for key, s in sources.items():
        ui.tell(f"[{key}] {label(s)}")
        if isinstance(s, Evidence):
            observations.update({o.id: o for o in s.observations})
            for w in s.warnings:
                ui.tell(f"  Coverage gap | {w.operation} {w.status} | {w.detail!r}")
    for conflict in report.selection.conflicts:
        ui.tell(f"Conflicting evidence | {conflict.field!r} | {decision(conflict)}")
        for i in conflict.alternatives:
            ui.tell("  " + describe(observations[i]))
    if not any(s.kind == "niche" for s in report.suggestions):
        ui.tell("No clear niche yet. What would you enjoy showing someone?")
    choices = {d.suggestion: d for d in report.decisions}
    for kind in ("niche", "audience"):
        if sum(s.kind == kind for s in report.suggestions) > 1:
            ui.tell(f"Compare these {kind} options. They may point in different directions.")
    for s in report.suggestions:
        strength = "recurring support" if s.distinct_sources >= 2 else "tentative"
        ui.tell(f"[{s.id}] {s.kind} | {s.text!r} | {verdict(choices.get(s.id))}")
        ui.tell(f"  {s.reason} Evidence | {strength} | distinct sources {s.distinct_sources}")
        for ref in s.citations:
            src = sources[ref.source]
            if isinstance(src, Evidence):
                detail = describe(observations[ref.number])
            elif isinstance(src, Sample):
                detail = f"{src.source!r} line {ref.number} | {src.content.splitlines()[ref.number - 1]!r}"
            else:
                detail = f"{QUESTIONS[src.stage]} {src.text!r}"
            ui.tell(f"  {src.key} | {detail}")
    for h in report.history:
        ui.tell(
            f"History, needs review | {h.kind} {h.decision.suggestion} | {verdict(h.decision)}"
        )


def review_choices(ui, report):
    choices = {d.suggestion: d for d in report.decisions}
    for s in report.suggestions:
        ui.tell(f"{s.kind} {s.text!r} | {verdict(choices.get(s.id))}")
        action = ui.choose(
            "Accept, refine, reject, defer or Enter to keep?",
            ("accept", "refine", "reject", "defer", ""),
        )
        if not action:
            continue
        text = None
        if action == "refine":
            while not (text := ui.optional_line("Your wording?")):
                ui.tell("Enter a nonblank refinement.")
        choices[s.id] = Decision(suggestion=s.id, choice=action, refinement=text)
    result = report.model_copy(update={"decisions": list(choices.values())})
    ui.tell("Decision summary")
    for s in result.suggestions:
        ui.tell(f"{s.kind} {s.text!r} | {verdict(choices.get(s.id))}")
    return result


def recommendations(ui: Prompts, args):
    if args.action == "create":
        sources, conflicts = inputs(args)
        ui.tell("Private preview. Nothing selected yet. Only selected items enter this report.")
        keep = select(ui, sources)
        if not keep:
            ui.tell("Cancelled.")
            return
        ui.tell("Selected for offline analysis  " + ", ".join(sorted(keep)))
        if (
            ui.choose("Analyze these items (yes/no, Enter cancels)?", ("yes", "no", ""))
            != "yes"
        ):
            ui.tell("Cancelled.")
            return
        report = build(subset(sources, conflicts, keep))
        show(ui, report)
    else:
        report = Recommendations.model_validate_json(read(args.report))
        if args.action == "review":
            show(ui, report)
            if not args.out:
                return
            report = review_choices(ui, report)
        else:
            selection = report.selection
            if not selection.sources:
                ui.tell("No sources left to exclude.")
                return
            remove = select(ui, selection.sources, exclude=True)
            if not remove:
                ui.tell("Cancelled.")
                return
            keep = {s.key for s in selection.sources} - remove
            report = build(subset(selection.sources, selection.conflicts, keep), report)
            ui.tell("Excluded  " + ", ".join(sorted(remove)))
            ui.tell("Earlier copies and your own refinements may still contain excluded text.")
            show(ui, report)
    ui.tell(f"New private report  {str(args.out)!r} | No profile or draft changes.")
    if ui.choose("Save a new report (yes/no, Enter cancels)?", ("yes", "no", "")) == "yes":
        save_record(args.out, report)
        ui.tell("Recommendations saved.")
    else:
        ui.tell("Cancelled.")
