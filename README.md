# Creator Identity

Turn a timestamped transcript into an editable YouTube title, description
and chapter list. This deterministic Python demo writes JSON for tools and
Markdown for review. Once installed, it runs offline without credentials.

## Setup

From the repository root on macOS or Linux with Python 3.12, run

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install --require-hashes -r requirements.lock
```

Setup may download packages. The lock pins Pydantic, Ruff and their transitive
dependencies with wheel hashes. Run the bundled module from this checkout.
No activation, API key or account is needed.

## Try the basil example

```bash
.venv/bin/python -m creator_identity draft examples/basil.json --out-dir drafts/basil
```

Open `drafts/basil/draft.md` to review the result. The complete file looks like this.

```markdown
# Grow basil indoors

Learn when to water and how to harvest.

## Chapters

- 00:00 Grow basil indoors
- 00:45 Check the soil before watering
- 01:30 Harvest above a pair of leaves

Generated at 2026-01-15T12:00:00Z
```

The companion `drafts/basil/draft.json` carries the same `title`, `description`
and `generated_at` values. Each entry in `chapters` has a `label` and the original
integer `start_seconds`. For example, the final chapter starts at 90 seconds.

**Choose a new output directory for every run.** To keep the first draft while
trying a change, use `--out-dir drafts/basil-v2`. The command validates and
renders both files before writing them to a temporary sibling directory. It
renames that directory into place once both writes succeed. It refuses existing
destinations, including symlinks, and cleans up temporary files on handled errors.
The repository ignores `drafts/`. Keep personal data out of the checkout.

## How drafting works

Use the [synthetic input](examples/basil.json) as a template. Supply one
UTF-8 JSON object with only these fields.

| Field | Expected input |
| --- | --- |
| `generated_at` | A UTC timestamp with seconds, such as `2026-01-15T12:00:00Z`. Fractional seconds and the `+00:00` suffix are also accepted. |
| `segments` | A nonempty array in playback order. Each object contains only `start_seconds` and `text`. |
| `start_seconds` | An integer starting at zero for the first segment and increasing strictly thereafter. |
| `text` | Nonblank transcript text. Line breaks and repeated whitespace become single spaces. |

The first sentence of the first segment supplies the title. The remaining
text of that segment supplies the description. If there is only one sentence,
the description repeats it. Each segment's opening sentence supplies its
chapter label. Titles and labels drop a final period.

The splitter looks for a period, question mark or exclamation mark followed by
whitespace. Abbreviations can give awkward cuts. Review suggestions before use.
Markdown escapes markup in the input. Both formats use the supplied time
and segment starts, so the same input produces the same files on repeat runs.

The CLI exits silently with code 0 on success. Code 2 means invalid arguments
or transcript data. Code 1 means a read or write error, including an existing
destination. Check stderr for the reason. Transcript contents stay out of error
messages.

## Local checks

```bash
bash tools/validate.sh
```

Full validation runs the workflow tests, CLI tests, Ruff lint and formatting
checks. It runs offline after setup. For a read-only check of repository
tracking and decision history before setup, use
`bash tools/validate.sh --read-only`. See the [workflow](docs/WORKFLOW.md)
for exit codes and approval steps.

### Updating the lock

Maintainers can regenerate the lock from `pyproject.toml` with a separate
installation of uv (tested with 0.13.15). This step needs package index
access. Review the diff, install into a fresh virtual environment and rerun
the example and full validation.

```bash
uv pip compile pyproject.toml --group dev --python-version 3.12 --generate-hashes --only-binary :all: --no-header --no-emit-index-url --output-file requirements.lock
```

## Scope

The current demo uses fixed extraction rules. Model-assisted drafting,
transcription, channel personalization and YouTube publishing are possible
future integrations. The CLI has no connection to a channel or publishing service.
