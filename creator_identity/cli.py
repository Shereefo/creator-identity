"""Command-line interface and filesystem boundary for offline drafts."""

import argparse
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from pydantic import ValidationError

from .discovery import collect
from .draft import make_draft
from .local import Prompts
from .models import Transcript, load_profile
from .onboarding import create_profile
from .render import render_json, render_markdown


def write_pair(destination: Path, json_text: str, markdown: str) -> None:
    """Expose both files together, keeping existing drafts intact."""
    if destination.exists() or destination.is_symlink():
        raise FileExistsError
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent, prefix=".draft-") as directory:
        staging = Path(directory)
        (staging / "draft.json").write_text(json_text, encoding="utf-8", newline="\n")
        (staging / "draft.md").write_text(markdown, encoding="utf-8", newline="\n")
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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m creator_identity")
    commands = parser.add_subparsers(dest="command", required=True)
    profiles = commands.add_parser("profile", help="Manage local creator preferences")
    actions = profiles.add_subparsers(required=True)
    create = actions.add_parser("create", help="Answer questions to create a reusable profile")
    create.add_argument("--out", type=Path, required=True, help="New profile file")
    change = actions.add_parser("change-stage", help="Save a new copy at another stage")
    change.add_argument("source", type=Path)
    change.add_argument("--out", type=Path, required=True, help="New profile file")
    discovery = commands.add_parser(
        "discovery", help="Collect ideas and writing samples offline"
    )
    actions = discovery.add_subparsers(required=True)
    for name, help_text in [
        ("create", "Create a local collection"),
        ("add", "Add entries and save a new copy"),
        ("review", "Read a grouped inventory"),
    ]:
        action = actions.add_parser(name, help=help_text)
        action.set_defaults(source=None, out=None)
        if name != "create":
            action.add_argument("source", type=Path)
        if name != "review":
            action.add_argument("--out", type=Path, required=True)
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
        "--out-dir", required=True, type=Path, help="New directory for both drafts"
    )
    args = parser.parse_args(argv)
    if args.command == "discovery":
        return collect(
            Prompts(sys.stdin, sys.stdout), sys.stderr, destination=args.out, source=args.source
        )
    if args.command == "profile":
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
    if args.profile:
        try:
            profile = load_profile(args.profile[0].read_bytes())
        except OSError:
            print("Cannot read the creator profile file.", file=sys.stderr)
            return 1
        except ValidationError:
            print(
                "Invalid creator profile. Check the JSON and profile fields.", file=sys.stderr
            )
            return 2

    try:
        result = make_draft(transcript, profile)
    except ValidationError:
        print("Cannot create a valid draft from the segment text.", file=sys.stderr)
        return 2
    try:
        write_pair(args.out_dir, render_json(result), render_markdown(result))
    except FileExistsError:
        print("Output path exists. Choose a new directory.", file=sys.stderr)
        return 1
    except OSError:
        print("Cannot write the draft files. Check the output directory.", file=sys.stderr)
        return 1
    return 0
