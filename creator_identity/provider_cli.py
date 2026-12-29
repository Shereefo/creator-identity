"""Project text selection and approval for a single optional summary."""

import argparse
import json
import sys
from hashlib import sha256
from pathlib import Path

from . import provider
from .brief import Brief
from .evidence import Context, Observation, Report, describe
from .local import Prompts
from .provider import ProviderError
from .sources import regular_file


class PrivateParser(argparse.ArgumentParser):
    def error(self, message):
        super().error("Invalid provider arguments. See provider --help.")


def parse(argv):
    group = PrivateParser(
        prog="python -m creator_identity provider",
        description=provider.LIMITS,
        allow_abbrev=False,
    )
    actions = group.add_subparsers(dest="action", required=True)
    for action in ("preview", "summarize"):
        cmd = actions.add_parser(action, description=provider.LIMITS, allow_abbrev=False)
        for name in ("brief", "evidence"):
            cmd.add_argument("--" + name, type=Path, action="append")
        if action == "summarize":
            cmd.add_argument(
                "--openai", action="store_true", help="Enable a single request after approval"
            )

    return group.parse_args(argv)


def read(paths):
    if len(paths) != 1:
        raise ProviderError("Supply each input only once.")
    with regular_file(paths[0]) as handle:
        return handle.read()


def eligible(ui, args):
    if not (args.brief or args.evidence):
        raise ProviderError("Supply --brief or --evidence.")
    brief = Brief.model_validate_json(read(args.brief)) if args.brief else None
    observations = {}
    blocked = set()
    if args.evidence:
        raw = read(args.evidence)
        report = Report.model_validate_json(raw)
        if report.purpose != "project":
            raise ProviderError("Only project evidence is eligible.")
        if brief:
            links = [brief.report_sha256, brief.check.report_sha256 if brief.check else None]
            digest = sha256(raw).hexdigest()
            if (
                any(link and link != digest for link in links)
                or brief.list_sha256
                and brief.list_sha256 != report.list_sha256
            ):
                raise ProviderError("Brief and project fingerprints disagree.")
            if not (any(links) or brief.list_sha256):
                ui.tell("No recorded link between these inputs. Check they belong together.")
        blocked = {i for c in report.conflicts for i in c.alternatives if i != c.selected}
        observations = {
            o.id: o for o in report.observations if not isinstance(o.locator, Context)
        }
    fields = {}
    if brief:
        if brief.duration is not None:
            fields["duration"] = brief.duration
        for name, decision in brief.fields.items():
            if decision.pending:
                continue
            origins = [c for c in decision.candidates if c.text == decision.selected]
            # An imported observation can still be disputed in its original report.
            for candidate in origins:
                if isinstance(candidate, Observation):
                    if not args.evidence or candidate.id in blocked:
                        break
                    if observations.get(candidate.id) != candidate:
                        raise ProviderError("Brief and observation disagree.")
                elif candidate.origin == "correction" and args.evidence:
                    if (
                        candidate.conflict > len(report.conflicts)
                        or report.conflicts[candidate.conflict - 1].correction != candidate.text
                    ):
                        raise ProviderError("Brief and correction disagree.")
            else:
                fields[name] = decision.selected
    excerpts = {str(i): o for i, o in observations.items() if i not in blocked}
    if not fields and not excerpts:
        raise ProviderError(
            "No eligible text. Confirm fields or supply matching project evidence."
        )
    ui.tell("Private local choices. Imported observations require their project report.")
    for name, value in fields.items():
        ui.tell(f"[{name}] {value!r}")
    for item in excerpts.values():
        ui.tell(describe(item))
    return fields, excerpts


def select(ui, args):
    fields, excerpts = eligible(ui, args)
    while True:
        ids = ui.ask(
            "Choose field names or excerpt numbers separated by spaces (Enter cancels):"
        ).split()
        if not ids:
            ui.tell("Cancelled. Nothing sent.")
            return
        if len(set(ids)) != len(ids) or any(i not in fields and i not in excerpts for i in ids):
            raise ProviderError("Choose each listed item at most once.")
        chosen = {i: fields[i] for i in ids if i in fields}
        passages = [excerpts[i].text for i in ids if i in excerpts]
        if len(set(passages)) != len(passages) or set(passages).intersection(chosen.values()):
            raise ProviderError("Choose each distinct passage only once.")
        body = provider.build_request(chosen, passages)
        ui.tell(f"OpenAI POST https://{provider.HOST}{provider.PATH} | {provider.MODEL}")
        ui.tell(f"Exact JSON body ({len(body)} bytes) | {provider.LIMITS}")
        ui.tell(body.decode("ascii"))
        ui.tell(
            "Check for private details. Sending may incur charges. OpenAI may retain "
            "content for abuse monitoring even with store=false."
        )
        if args.action == "preview":
            ui.tell("Offline preview only. Nothing sent.")
            return
        choice = ui.ask(
            "Type SEND to approve this one request with a dedicated test key, "
            "edit to reselect, or Enter to cancel:"
        ).strip()
        if choice == "edit":
            continue
        if choice != "SEND":
            ui.tell("Cancelled. Nothing sent.")
            return
        summary = provider.send_approved(body)
        ui.tell("AI-generated summary (unverified) " + json.dumps(summary, ensure_ascii=False))
        return


def run(args):
    try:
        if args.action == "summarize" and not args.openai:
            raise ProviderError("OpenAI is disabled. Use preview for an offline inspection.")
        select(Prompts(sys.stdin, sys.stdout), args)
        return 0
    except ProviderError as exc:
        message = str(exc)
    except EOFError:
        message = "Input ended before approval. Nothing sent."
    except (ValueError, OSError, RecursionError):
        message = "Check the local input files and permissions."
    except KeyboardInterrupt:
        print(
            "Interrupted. An approved request may already have been delivered.", file=sys.stderr
        )
        return 130
    print(message, "Offline drafting remains available via 'draft --help'.", file=sys.stderr)
    return 2
