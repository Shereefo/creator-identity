"""File boundary for the synthetic evaluation kit."""

import json
import re
import secrets
from pathlib import Path

from pydantic import TypeAdapter, ValidationError

from .evaluation import Cases, Checks, Key, Log, Sheet, scorecard
from .local import save_record, save_text
from .models import Text
from .sources import regular_file


class EvaluationError(ValueError):
    """Fixed messages only. Never echo input text or private paths."""


def register(commands):
    actions = commands.add_parser(
        "evaluate", help="Check synthetic trials offline"
    ).add_subparsers(dest="action", required=True)
    for action in ("validate", "prepare", "score"):
        cmd = actions.add_parser(action)
        cmd.add_argument("log", type=Path)
        if action != "score":
            cmd.add_argument("--cases", type=Path, required=True)
            cmd.add_argument("--checks", type=Path, required=True)
        if action == "prepare":
            cmd.add_argument(
                "--draft", nargs=2, action="append", default=[], metavar=("RUN", "TEXT_FILE")
            )
        if action == "score":
            cmd.add_argument("--key", type=Path, required=True)
            cmd.add_argument("--ratings", type=Path, required=True)
        if action != "validate":
            cmd.add_argument("--out", type=Path, required=True)


def read(path):
    with regular_file(path) as handle:
        return handle.read()


def check_blinding(text):
    # Conservative screening only. The operator must also inspect the copy.
    if re.search(
        r"creator[ _-]*identity|chat[ -]*gpt|openai|general chat|profile[._-]reference|"
        r"\b(?:run(?: id)?|workflow|cost|elapsed|filename|profile|order)\s*[:=]|"
        r"(?:^|\s)(?:/|~/|[a-z]:\\)|\.(?:json|md|txt|mp4|jpg|png|srt|vtt)\b",
        text,
        re.I,
    ):
        raise EvaluationError(
            "Possible identity leak. Inspect the original copy before preparing a packet."
        )


def load_drafts(log, paths):
    accepted = log.accepted()
    if len(paths) != len(accepted) or {run for run, _ in paths} != set(accepted):
        raise EvaluationError("Supply one plain text draft for each accepted run only.")
    drafts = []
    for run, path in paths:
        text = read(Path(path)).decode("utf-8")
        TypeAdapter(Text).validate_python(text)
        check_blinding(text)
        drafts.append((run, text))
    secrets.SystemRandom().shuffle(drafts)
    return drafts


def prepare(log, cases, checks, drafts, destination):
    mapping = {}
    copies = []
    ratings = []
    accepted = log.accepted()
    for run, text in drafts:
        draft = secrets.token_hex(12)
        mapping[draft] = run
        row = accepted[run]
        case = cases.cases[row.case]
        copies.append(
            dict(
                draft=draft,
                text=text,
                voice=case.voice,
                evidence=getattr(case, row.visit).model_dump(exclude_none=True),
                checks=checks.checks[row.project],
            )
        )
        ratings.append(
            dict(
                draft=draft,
                compromised=False,
                unsupported=None,
                timing=None,
                edits=None,
                voice=None,
            )
        )
    key = Key(
        version=1,
        synthetic=True,
        nonce=secrets.token_hex(16),
        log_sha256=log.digest(),
        mapping=mapping,
    )
    header = dict(version=1, synthetic=True, packet=key.packet_id())
    # Create exclusively so a concurrent writer can never lose its destination.
    destination.mkdir(mode=0o700)
    created = []
    try:
        for name, record in [
            ("review", dict(header, drafts=copies)),
            ("ratings", dict(header, ratings=ratings)),
        ]:
            path = destination / f"{name}.json"
            save_text(path, json.dumps(record, indent=2, ensure_ascii=False) + "\n")
            created.append(path)
        save_record(destination / "operator.json", key)
    except (OSError, KeyboardInterrupt, ValueError):
        for path in created:
            path.unlink()
        destination.rmdir()
        raise


def load(model, path):
    try:
        return model.model_validate_json(read(path))
    except ValidationError as exc:
        location = exc.errors(include_input=False, include_context=False, include_url=False)[0][
            "loc"
        ]
        where = ""
        if (
            len(location) > 1
            and location[0] in ("runs", "ratings")
            and isinstance(location[1], int)
        ):
            where = f" at row {location[1] + 1}"
        raise EvaluationError(
            f"Invalid {model.__name__} record{where}. Check the evaluation protocol."
        ) from None


def evaluate(ui, args):
    log = load(Log, args.log)
    if args.action == "score":
        key = load(Key, args.key)
        ratings = load(Sheet, args.ratings)
        save_text(args.out, scorecard(log, key, ratings))
        ui.tell("Synthetic scorecard saved. No creator outcomes measured.")
        return
    cases = load(Cases, args.cases)
    checks = load(Checks, args.checks)
    if args.action == "validate":
        ui.tell(f"Validated synthetic cases and {len(log.runs)} attempts.")
        return
    for record in (cases, checks):
        check_blinding(record.model_dump_json())
    prepare(log, cases, checks, load_drafts(log, args.draft), args.out)
    ui.tell("Inspect review.json for identity clues. Keep operator.json private.")
