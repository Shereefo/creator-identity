"""Command-line interface and filesystem boundary for offline drafts."""

import argparse
import sys
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from pydantic import ValidationError

from . import evaluation_cli
from .analysis import AnalysisError, analyze
from .analysis import review as review_evidence
from .brief import BriefError
from .brief_cli import run_brief
from .chapter_cli import chapters
from .chapters import ChapterError
from .deletion import delete_record
from .discovery import collect, read_local, remove_entries
from .draft import make_draft
from .local import Prompts
from .models import Transcript, load_profile
from .onboarding import Interview, create_profile
from .recommendation_cli import recommendations
from .reference import REFERENCE, ProfileIdentity, ProfileReference, show_reference
from .render import render_json, render_markdown
from .sources import import_sources, review_sources


def write_draft(
    destination: Path, json_text: str, markdown: str, reference: ProfileReference
) -> None:
    """Expose all three files together, keeping existing drafts intact."""
    if destination.exists() or destination.is_symlink():
        raise FileExistsError
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent, prefix=".draft-") as directory:
        staging = Path(directory)
        (staging / "draft.json").write_text(json_text, encoding="utf-8", newline="\n")
        (staging / "draft.md").write_text(markdown, encoding="utf-8", newline="\n")
        local_reference = staging / REFERENCE
        local_reference.write_text(
            reference.model_dump_json(indent=2) + "\n", encoding="utf-8", newline="\n"
        )
        local_reference.chmod(0o600)
        if destination.exists() or destination.is_symlink():
            raise FileExistsError
        staging.rename(destination)


def validation_message(error: ValidationError) -> str:
    # Error inputs, locations and custom messages can all contain transcript data.
    first = error.errors(include_input=False, include_context=False, include_url=False)[0]
    if first["type"] == "json_invalid":
        return "Expected a UTF-8 JSON document."
    if first["type"] == "extra_forbidden":
        return "Unexpected field in the transcript."
    if first["loc"] == ("generated_at",):
        return "Expected generated_at as a UTC timestamp."
    if first["loc"] == ("segments",):
        return "Supply a nonempty list of segments with increasing starts from zero."
    if first["loc"] and first["loc"][0] == "segments":
        return "Each segment needs integer start_seconds and nonblank text."
    return "Expected a transcript object with generated_at and segments."


def manage(args: argparse.Namespace) -> int:
    ui = Interview(sys.stdin, sys.stdout)
    try:
        if args.command == "evaluate":
            evaluation_cli.evaluate(ui, args)
        elif args.command == "brief":
            run_brief(ui, args)
        elif args.command == "chapters":
            chapters(ui, args)
        elif args.command == "recommendations":
            recommendations(ui, args)
        elif args.command == "analyze":
            analyze(
                ui, args.source, args.purpose, args.exclude, args.media, args.model, args.out
            )
        elif args.command == "evidence":
            review_evidence(ui, args.report, args.out)
        elif args.command == "sources":
            if args.action == "import":
                return import_sources(ui, sys.stderr, args.paths, args.out)
            review_sources(ui, args.source, args.check)
        elif args.action == "used":
            show_reference(ui, args.draft_dir, args.check)
        elif args.action == "delete":
            delete_record(ui, args.command, args.source)
        elif args.action == "remove":
            remove_entries(ui, args.source, args.out)
        else:
            profile = load_profile(read_local(args.source))
            if args.action == "review":
                ui.review(profile.model_dump(exclude_none=True))
            else:
                ui.edit(profile, args.out)
    except KeyboardInterrupt:
        print("Operation interrupted.", file=sys.stderr)
        return 130
    except EOFError:
        print("Input ended before confirmation.", file=sys.stderr)
        return 2
    except (AnalysisError, BriefError, ChapterError, evaluation_cli.EvaluationError) as exc:
        print(exc, file=sys.stderr)
        return 2
    except ValueError:
        print("Invalid record. Check the file type and contents.", file=sys.stderr)
        return 2
    except FileExistsError:
        print("Destination already exists. Choose a new file.", file=sys.stderr)
        return 1
    except OSError:
        print(
            "Cannot complete the operation. Check the files and permissions.", file=sys.stderr
        )
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    args_list = sys.argv[1:] if argv is None else argv
    if args_list and args_list[0] == "provider":
        from . import provider_cli

        return provider_cli.run(provider_cli.parse(args_list[1:]))

    parser = argparse.ArgumentParser(prog="python -m creator_identity")
    commands = parser.add_subparsers(dest="command", required=True)
    evaluation_cli.register(commands)
    commands.add_parser("provider", help="Preview selected text or request a summary")
    briefs = commands.add_parser("brief", help="Prepare a private per-video brief")
    modes = briefs.add_subparsers(dest="action", required=True)
    brief_inputs = ("profile", "sources", "evidence", "chapters")
    for mode in ("create", "review"):
        command = modes.add_parser(mode)
        if mode == "review":
            command.add_argument("source", type=Path)
        for option in brief_inputs:
            command.add_argument("--" + option, type=Path, action="append")
        command.add_argument(
            "--out", type=Path, required=mode == "create", help="New brief file"
        )
    profiles = commands.add_parser("profile", help="Manage local creator preferences")
    actions = profiles.add_subparsers(dest="action", required=True)
    create = actions.add_parser("create", help="Answer questions to create a reusable profile")
    create.add_argument("--out", type=Path, required=True, help="New profile file")
    change = actions.add_parser("change-stage", help="Save a new copy at another stage")
    change.add_argument("source", type=Path)
    change.add_argument("--out", type=Path, required=True, help="New profile file")
    review = actions.add_parser("review", help="Inspect a saved profile")
    review.add_argument("source", type=Path)
    edit = actions.add_parser("edit", help="Edit a profile into a new copy")
    edit.add_argument("source", type=Path)
    edit.add_argument("--out", type=Path, required=True)
    delete = actions.add_parser("delete", help="Confirm deletion of one profile file")
    delete.add_argument("source", type=Path)
    used = actions.add_parser("used", help="Review a draft's local profile reference")
    used.add_argument("draft_dir", type=Path)
    used.add_argument(
        "--check", type=Path, help="Compare a local file with the recorded digest"
    )
    discovery = commands.add_parser(
        "discovery", help="Collect ideas and writing samples offline"
    )
    actions = discovery.add_subparsers(dest="action", required=True)
    for name, help_text in [
        ("create", "Create a local collection"),
        ("add", "Add entries and save a new copy"),
        ("review", "Read a grouped inventory"),
        ("remove", "Exclude selected entries from a new copy"),
        ("delete", "Confirm deletion of one collection file"),
    ]:
        action = actions.add_parser(name, help=help_text)
        action.set_defaults(source=None, out=None)
        if name != "create":
            action.add_argument("source", type=Path)
        if name not in ("review", "delete"):
            action.add_argument("--out", type=Path, required=True)
    chapter = commands.add_parser(
        "chapters", help="Create, edit or export a local chapter outline"
    )
    actions = chapter.add_subparsers(dest="action", required=True)
    outline = actions.add_parser("create", help="Group a transcript or one project timeline")
    inputs = outline.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--transcript", type=Path, action="append")
    inputs.add_argument("--evidence", type=Path, action="append")
    outline.add_argument("--source", action="append", help="Project source number")
    outline.add_argument("--out", type=Path, required=True)
    for action, help_text in [
        ("review", "Inspect or edit an outline"),
        ("export", "Save confirmed timestamps"),
    ]:
        sub = actions.add_parser(action, help=help_text)
        sub.add_argument("workspace", type=Path)
        sub.add_argument("--out", type=Path, required=action == "export")
    rec = commands.add_parser(
        "recommendations", help="Explore possible directions in a private report"
    )
    actions = rec.add_subparsers(dest="action", required=True)
    new = actions.add_parser("create", help="Choose discovery inputs and suggest directions")
    for option in ("profile", "collection", "evidence"):
        new.add_argument("--" + option, type=Path, action="append")
    new.add_argument("--out", type=Path, required=True)
    for action, description in [
        ("review", "Read or decide on suggestions"),
        ("reassess", "Exclude sources and reconsider suggestions"),
    ]:
        sub = actions.add_parser(action, help=description)
        sub.add_argument("report", type=Path)
        sub.add_argument("--out", type=Path, required=action == "reassess")
    analysis = commands.add_parser("analyze", help="Build an offline evidence report")
    analysis.add_argument("source", type=Path, help="Saved source list")
    analysis.add_argument("--purpose", choices=("project", "discovery"), default="project")
    analysis.add_argument("--exclude", action="append", default=[], metavar="SLOT|title|tags")
    analysis.add_argument(
        "--media", nargs=2, action="append", default=[], metavar=("SLOT", "PATH")
    )
    analysis.add_argument("--model", type=Path, help="Local whisper.cpp base.en model")
    analysis.add_argument("--out", type=Path, required=True)
    evidence = commands.add_parser("evidence", help="Inspect observations and decisions")
    reports = evidence.add_subparsers(dest="action", required=True)
    check = reports.add_parser("review", help="Inspect a report or save reviewed decisions")
    check.add_argument("report", type=Path)
    check.add_argument("--out", type=Path, help="New reviewed report")
    sources = commands.add_parser(
        "sources", help="Import or review a private project source list"
    )
    actions = sources.add_subparsers(dest="action", required=True)
    ingest = actions.add_parser(
        "import", help="Preview and select local text, captions and media"
    )
    ingest.add_argument("paths", type=Path, nargs="+", metavar="PATH")
    ingest.add_argument("--out", type=Path, required=True, help="New private source list")
    inspect = actions.add_parser("review", help="Review a saved source list offline")
    inspect.add_argument("source", type=Path)
    inspect.add_argument(
        "--check", type=Path, help="Compare one file against the saved fingerprints"
    )
    draft = commands.add_parser("draft", help="Draft metadata from a local JSON transcript")
    draft.add_argument("transcript", type=Path, help="UTF-8 timestamped transcript")
    draft.add_argument(
        "--profile",
        type=Path,
        metavar="PATH",
        action="append",
        help="Optional creator profile JSON. Audience appears in drafts when paired with tone.",
    )
    draft.add_argument(
        "--out-dir",
        required=True,
        type=Path,
        help="New directory for the drafts and local profile reference",
    )
    args = parser.parse_args(args_list)
    if args.command == "brief":
        for option in brief_inputs:
            paths = getattr(args, option)
            if paths and not args.out:
                parser.error("Supply --out to compare new inputs.")
            if paths and len(paths) > 1:
                parser.error(f"Supply only one --{option}.")
            setattr(args, option, paths[0] if paths else None)
        return manage(args)
    if args.command in ("recommendations", "chapters"):
        if args.action == "create":
            options = (
                ("profile", "collection", "evidence")
                if args.command == "recommendations"
                else ("transcript", "evidence", "source")
            )
            for option in options:
                paths = getattr(args, option)
                if paths and len(paths) > 1:
                    parser.error(f"Supply only one --{option}.")
                setattr(args, option, paths[0] if paths else None)
        return manage(args)
    if args.command in ("sources", "analyze", "evidence", "evaluate"):
        return manage(args)
    if args.command == "discovery":
        if args.action in ("remove", "delete"):
            return manage(args)
        return collect(
            Prompts(sys.stdin, sys.stdout), sys.stderr, destination=args.out, source=args.source
        )
    if args.command == "profile":
        if args.action in ("review", "edit", "delete", "used"):
            return manage(args)
        return create_profile(
            args.out, sys.stdin, sys.stdout, sys.stderr, getattr(args, "source", None)
        )
    if args.profile and len(args.profile) > 1:
        draft.error("Supply only one --profile.")

    try:
        data = args.transcript.read_bytes()
    except OSError:
        print("Cannot read the transcript file.", file=sys.stderr)
        return 1
    try:
        transcript = Transcript.model_validate_json(data)
    except ValidationError as error:
        print(validation_message(error), file=sys.stderr)
        return 2

    profile = None
    identity = None
    if args.profile:
        try:
            path = args.profile[0]
            raw = path.read_bytes()
            profile = load_profile(raw)
            identity = ProfileIdentity(filename=path.name, sha256=sha256(raw).hexdigest())
        except OSError:
            print("Cannot read the creator profile file.", file=sys.stderr)
            return 1
        except ValidationError:
            print(
                "Invalid creator profile. Check the filename, JSON and profile fields.",
                file=sys.stderr,
            )
            return 2

    try:
        result = make_draft(transcript, profile)
    except ValidationError:
        print("Cannot create a valid draft from the segment text.", file=sys.stderr)
        return 2
    try:
        reference = ProfileReference(schema_version=1, profile=identity)
        write_draft(args.out_dir, render_json(result), render_markdown(result), reference)
    except FileExistsError:
        print("Output path exists. Choose a new directory.", file=sys.stderr)
        return 1
    except OSError:
        print("Cannot write the draft files. Check the output directory.", file=sys.stderr)
        return 1
    return 0
