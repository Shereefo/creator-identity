"""Validate Creator Identity's Markdown records from the checkout root."""

import re
import subprocess
import sys
from pathlib import Path

BACKLOG = Path("docs/BACKLOG.md")
ARCHIVE = Path("docs/archive/BACKLOG.md")
DECISIONS = Path("docs/DECISIONS.md")
STATUS = Path("docs/STATUS.md")
REQUIRED = (
    Path("AGENTS.md"),
    Path("docs/WORKFLOW.md"),
    Path("docs/SESSION_LOG.md"),
    BACKLOG,
    DECISIONS,
    STATUS,
)
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
HEADING = re.compile(r"^ {0,3}##[ \t]+(\S+)")
CHECKBOX = re.compile(r"^ {0,3}[-*+] \[([ xX])\](?:[ \t]+(.*))?$")


def records(text):
    """Yield each level-two record with its line number, excluding fenced examples."""
    fence = None
    item = None
    body = []
    start = 0
    for number, line in enumerate(text.splitlines(), 1):
        if fence:
            stripped = line.strip()
            if len(stripped) >= len(fence) and not stripped.strip(fence[0]):
                fence = None
            continue
        marker = FENCE.match(line)
        if marker:
            fence = marker[1]
            continue
        heading = HEADING.match(line)
        if heading:
            if item:
                yield start, item, body
            start, item, body = number, heading[1], []
        elif item:
            body.append(line)
    if item:
        yield start, item, body


def backlog_errors(item, lines):
    states = [
        line.removeprefix("**State:**").strip() for line in lines if line.startswith("**State:**")
    ]
    if len(states) != 1 or states[0] not in {"Idea", "Ready", "In Progress", "Done"}:
        yield f"{item} needs exactly one valid State"
        return

    state = states[0]
    if state == "In Progress" and not any(
        re.match(r"^\*\*Owner:\*\*\s*\S", line) for line in lines
    ):
        yield f"{item} is In Progress without an Owner"

    criteria = [match.groups("") for line in lines if (match := CHECKBOX.match(line))]
    if state == "Ready" and not any(text.strip() for _, text in criteria):
        yield f"{item} is Ready without a nonempty acceptance criterion"
    if state == "Done":
        complete = all(mark != " " and text.strip() for mark, text in criteria)
        if not criteria or not complete:
            yield f"{item} is Done without completed acceptance checkboxes"


def record_errors(documents, prefix):
    seen = {}
    paths = (BACKLOG, ARCHIVE) if prefix == "B" else (DECISIONS,)
    for path in paths:
        for number, item, lines in records(documents.get(path, "")):
            location = f"{path}:{number}"
            if not re.fullmatch(prefix + r"-[0-9]{3}", item):
                yield f"{location} expected a {prefix}-XXX heading"
                continue
            if item in seen:
                yield f"{location} duplicate {item} (first at {seen[item]})"
            else:
                seen[item] = location
            if prefix == "B":
                for error in backlog_errors(item, lines):
                    yield f"{location} {error}"


def check_history(base, current):
    """Preserve the recorded bytes and require a new heading for each append."""
    try:
        commit = (
            subprocess.check_output(
                ["git", "rev-parse", "--verify", "--end-of-options", base + "^{commit}"],
                stderr=subprocess.DEVNULL,
            )
            .decode("ascii")
            .strip()
        )
        original = subprocess.check_output(
            ["git", "cat-file", "blob", f"{commit}:{DECISIONS}"],
            stderr=subprocess.DEVNULL,
        )
    except (OSError, subprocess.CalledProcessError):
        print(f"[NOT RUN] Decision baseline unavailable at {base} for {DECISIONS}")
        return 2

    if not current.startswith(original):
        print(f"[FAIL] Decisions recorded at {base} were edited or deleted")
        return 1

    addition = current[len(original) :]
    if addition:
        starts_line = original.endswith(b"\n") or addition.startswith((b"\n", b"\r\n"))
        new_record = re.match(rb"^(?:[ \t]*\r?\n)*## D-[0-9]{3}(?:\s|$)", addition)
        if not starts_line or not new_record:
            print("[FAIL] Append a new D-XXX entry instead of extending a recorded decision")
            return 1
    print(f"[PASS] Append-only decision history against {base} ({commit[:7]})")
    return 0


def main(base):
    documents = {}
    for path in REQUIRED + (ARCHIVE,):
        try:
            # Preserve line endings to detect rewrites of recorded decisions.
            text = path.read_bytes().decode("utf-8")
        except FileNotFoundError:
            if path != ARCHIVE:
                print(f"[FAIL] Missing required document {path}")
            continue
        except (OSError, UnicodeError) as error:
            print(f"[FAIL] Cannot read {path}: {error}")
            return 1
        if path in REQUIRED and not text.strip():
            print(f"[FAIL] Empty required document {path}")
            continue
        documents[path] = text
    if not all(path in documents for path in REQUIRED):
        return 1
    print("[PASS] Required workflow documents")

    result = 0
    for prefix, label in (("B", "Backlog records"), ("D", "Decision identifiers")):
        errors = list(record_errors(documents, prefix))
        if errors:
            result = 1
            for error in errors:
                print(f"[FAIL] {error}")
        else:
            print(f"[PASS] {label}")

    count = len(documents[STATUS].splitlines())
    if count > 150:
        print(f"[FAIL] Status snapshot exceeds 150 lines ({count})")
        result = 1
    elif count > 100:
        print(f"[WARN] Status snapshot exceeds 100 lines ({count})")
    else:
        print(f"[PASS] Status snapshot ({count} lines)")

    return max(result, check_history(base, documents[DECISIONS].encode("utf-8")))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
