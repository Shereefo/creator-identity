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

## Personalize a draft

The transcript supplies the video content. A reusable creator profile sets
the audience and writing preferences for the title and description.
**The audience appears in both output files.** Choose words you would share
with viewers. Keep real profiles outside the checkout.

Try the synthetic [friendly](examples/profiles/friendly.json) and
[direct](examples/profiles/direct.json) profiles on the same transcript.

```bash
.venv/bin/python -m creator_identity draft examples/basil.json --profile examples/profiles/friendly.json --out-dir drafts/friendly
.venv/bin/python -m creator_identity draft examples/basil.json --profile examples/profiles/direct.json --out-dir drafts/direct
```

| Profile | Title | Description |
| --- | --- | --- |
| Omitted | Grow basil indoors | Learn when to water and how to harvest. |
| Friendly | Grow basil inside | Welcome, new gardeners! Learn when to water and how to harvest. |
| Direct | GROW BASIL INDOORS | For home cooks — Learn when to water and how to pick. |

The first chapter stays `00:00 Grow basil indoors` in all three drafts.
Profiles leave every chapter and timestamp intact. Omit `--profile` to use
the original extraction rules. The CLI only reads a profile you specify.

### Create a profile with guided questions

Choose a new filename in an existing folder outside the checkout. The
profile contains readable preferences. The command displays them for review
and saves only when you answer `yes`. Try it first in a temporary folder.

```bash
workspace=$(mktemp -d)
.venv/bin/python -m creator_identity profile create --out "$workspace/garden.json"
```

For the friendly example, enter `new gardeners`, then `friendly`. Replace
`indoors` with `inside`. Press Enter at the next word prompt to finish.
Choose `plain`, review the summary and type `yes`. To skip replacements
entirely, press Enter at the first word prompt.

```bash
.venv/bin/python -m creator_identity draft examples/basil.json --profile "$workspace/garden.json" --out-dir "$workspace/basil"
```

Open `$workspace/basil/draft.md` to see **Grow basil inside**. Reuse the
same profile path with another transcript and a fresh output directory.
For long-term use, choose a permanent folder when creating the profile.

Invalid answers prompt a retry. At confirmation, Enter or `no` cancels.
Saving and declining both return 0 with a message. Ctrl-C returns 130.
Incomplete input or a missing option returns 2. File errors return 1.
Saving requires a folder that supports hard links. Existing files and
symlinks are protected.

### Profile file format

You can also supply one UTF-8 JSON object with exactly these fields.

```json
{
  "audience": "new gardeners",
  "tone": "friendly",
  "preferred_words": {"indoors": "inside"},
  "title_style": "plain"
}
```

- `audience` is nonblank text. Repeated whitespace becomes one space.
- `preferred_words` maps single words to single words using Unicode letters
  only. Use `{}` to keep the original wording. Matching is case-sensitive.
  For example, `water` matches `water,` but skips `Water` and `watering`.
  The CLI replaces each original word once in the title and description.
- `title_style` preserves the resulting title with `plain` or capitalizes
  every letter with `uppercase`.
- `tone` adds an English introduction after word replacement.
  Choose `friendly` for “Welcome, new gardeners!” or `direct` for
  “For new gardeners —” with the example audience.

These rules apply your choices literally. Review word swaps for changes in
meaning and check that the introduction fits the rest of the description.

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

The draft command exits silently with code 0 on success. Code 2 means invalid arguments,
transcript data or profile data. Code 1 means a read or write error, including
an unreadable profile or an existing destination. A profile error stops drafting.
Check stderr for the reason. Input file contents stay out of error messages.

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

The current demo uses fixed extraction rules and optional local preferences.
Model-assisted drafting, transcription, learning from a channel and YouTube
publishing are possible future integrations. The CLI has no connection to a
channel or publishing service.
