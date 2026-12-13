# B-005 · Offline creator CLI

## Scope and revision

Revision 1 proposes the first runnable slice of
[B-005](../BACKLOG.md#b-005-exercise-the-workflow-on-an-offline-creator-cli).
A creator supplies one timestamped transcript and gets an editable YouTube
metadata draft in two formats. The demo uses fixed text extraction rules.
It makes no claims about editorial quality, ranking or upload readiness.

### Proposed user experience

From the checkout root after setup, run
`.venv/bin/python -m creator_identity draft examples/basil.json --out-dir drafts/basil`.
The command creates a new directory containing `draft.json` and `draft.md`.
The following synthetic input illustrates the proposed contract.

```json
{
  "generated_at": "2026-01-15T12:00:00Z",
  "segments": [
    {"start_seconds": 0, "text": "Grow basil indoors. Learn when to water and how to harvest."},
    {"start_seconds": 45, "text": "Check the soil before watering."},
    {"start_seconds": 90, "text": "Harvest above a pair of leaves."}
  ]
}
```

The title would be **Grow basil indoors** and the description would be
“Learn when to water and how to harvest.” The three chapter suggestions
would start at `00:00`, `00:45` and `01:30`. For example, the last would read
`01:30 Harvest above a pair of leaves`. Both files would include the supplied
UTC timestamp.

### Proposed architecture

| Responsibility | Proposed files | Contract |
| --- | --- | --- |
| Command and file handling | `creator_identity/__init__.py`, `__main__.py`, `cli.py` | Use standard-library `argparse`. Read one UTF-8 JSON file, coordinate validation and write the pair. Only CLI arguments choose paths. |
| Data contracts | `creator_identity/models.py` | Pydantic v2 validates the transcript, segments, draft and chapters. Reject unknown fields, coercion of numeric strings and blank text. Require a UTC timestamp, at least one segment and strictly increasing integer starts beginning at zero. |
| Drafting | `creator_identity/draft.py` | A pure function returns one validated draft with `title`, `description`, ordered `chapters` and `generated_at`. Each chapter carries its original `start_seconds` and a label. |
| Rendering | `creator_identity/render.py` | Serialize that draft to stable UTF-8 JSON and render the same values in Markdown. Escape transcript markup, format elapsed seconds as `MM:SS` or `HH:MM:SS` and use consistent newlines. |

Normalize whitespace and split on sentence-ending punctuation followed by
whitespace or the end of a segment. Use the first sentence of the opening
segment as the title and its remaining text as the description. Fall back to
the opening sentence if it stands alone. Use each segment's first sentence
as its chapter label. Strip the terminal period from titles and labels.
Short or repetitive transcripts can produce repetitive copy. Keep the output
editable and document this limitation.

### Boundaries and risks

- Use Python 3.12, a local virtual environment and a hash-pinned
  `requirements.lock` covering Pydantic, Ruff and transitive dependencies.
  Document how to regenerate it. Initial setup may download packages.
  Drafting and checks run offline after setup. Keep startup checks independent
  of the application environment.
- Treat transcript content as untrusted text. Never execute it, fetch URLs,
  derive filenames from it or echo it in diagnostics. Use only synthetic data
  for tests and examples. Ignore the virtual environment, caches and generated
  drafts in `.gitignore`.
- Validate and render both outputs before writing. Create the parent directory
  if needed. Stage both files in a temporary sibling directory, then rename
  that directory into place. Refuse existing destinations, including symlinks.
  Clean up on handled failures.
  This avoids exposing one file if the second write fails.
- Exclude model calls, transcription, channel profiles, YouTube APIs,
  authentication, publishing, a web UI and CI. B-004 recovery remains separate.

## Approval

The owner approved revision 1 on 2026-12-12 for local implementation of
the offline CLI, locked setup, checks and documentation in this chat.
Stop before committing or pushing.

## Steps and evidence required

### 1. Produce matching drafts offline

Create the locked setup, models, synthetic example, drafting function and
renderers. Wire the CLI to the paired write operation.
Document setup with `python3.12 -m venv .venv` and
`.venv/bin/python -m pip install --require-hashes -r requirements.lock`.
Verify setup in a clean environment and confirm a tampered hash fails.

Run the documented command with network access blocked and no credentials.
Require exit 0 and exactly the two expected files. Revalidate the JSON with
the draft model and compare every field with independently expected Markdown,
including ordered labels, elapsed times and the supplied timestamp. Change
the first sentence of a segment and verify both outputs change together.
Test Unicode, Markdown metacharacters and a one-sentence transcript.

### 2. Prove determinism and safe failure

Run the example twice in fresh directories under different time zones and
compare each file byte for byte.
Change only the input timestamp and verify only that value changes. Check an
hour boundary and a changed segment start. Never read the clock or infer times.

Exercise malformed JSON, missing or invalid timestamps, empty segments, blank
text, negative or unordered starts and wrong field types. Expect exit 2 for
invalid input and exit 1 for file errors. Require concise errors on stderr
without transcript contents or tracebacks. Simulate failure on the second
write and verify no partial draft or temporary files remain. Confirm existing
output and symlink targets remain untouched.

### 3. Verify the checkout and document the demo

Add standard-library unit and CLI subprocess tests under `tests/cli/`, Ruff
configuration in `pyproject.toml` and a Bash check in
`tools/checks.d/20-creator-cli.sh`. Run the tests, `ruff check` and
`ruff format --check` against the application and its tests using the locked
environment. Preserve the [validator exit codes](../WORKFLOW.md#validate-the-checkout).
Exercise a failing check and missing tooling in disposable copies. Confirm
read-only startup still passes without the virtual environment.

Run `bash tools/validate.sh` and require the existing workflow suite and new
checks to pass. Follow `README.md` from a clean checkout and verify the example
matches the documented results. Explain the fixed rules, setup downloads,
offline operation, output safety and planned integrations. Update the setup
guidance in `docs/WORKFLOW.md` to distinguish standard-library startup from
full validation with the locked environment. After approval, record the
architecture choice in `docs/DECISIONS.md` and track evidence in this plan,
`docs/BACKLOG.md`, `docs/STATUS.md` and `docs/SESSION_LOG.md` in line with
[D-001](../DECISIONS.md#d-001-keep-workflow-state-in-the-checkout).

## Progress

Planning began on clean `main` at `693a3e3`, matching `origin/main`.
Implementation resumed at the same commit with only this plan untracked.
Startup passed. A fresh Python 3.12.0 environment installed all six packages
from downloaded wheels with hash checking. `pip check` passed. A dry run
against a deliberately altered lockfile rejected the hashes.

- On 2026-12-13, the documented basil command produced only `draft.json` and
  `draft.md` with an empty credential environment. A Python audit hook blocked
  socket creation in a control test and detected no network or child-process
  attempts during drafting. The outputs matched the expected values.
- All 13 application tests passed. They compared files across time zones,
  changed the timestamp and a segment, tested Unicode and markup, and exercised
  invalid inputs, existing destinations, symlinks and second-write failure.
  An initial test exposed unnecessary Markdown escaping of ordinary exclamation
  marks. Narrowing that rule to image syntax fixed the mismatch.

- A clean local copy of the baseline plus the proposed files passed read-only
  validation without a virtual environment. Following the README with the
  downloaded wheels reproduced both outputs byte for byte. The README
  Markdown matched the generated file exactly.
- Full validation passed on macOS with Python 3.12.0, Pydantic 2.14.4 and
  Ruff 0.17.7. All 15 workflow and 13 application tests, lint and formatting
  passed. In disposable copies, an injected unused import returned 1. Missing
  the virtual environment or Ruff returned 2 with the CLI check marked
  **not run**.

Next step is owner review of the local changes.
