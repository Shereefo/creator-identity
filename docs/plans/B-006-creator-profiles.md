# B-006 · Personalize offline drafts with creator profiles

## Scope and revision

Revision 1 proposes an optional local JSON profile for the existing
[`draft` command](../../README.md#try-the-basil-example). A creator can reuse
the same preferences across transcripts. The four [backlog criteria](../BACKLOG.md#b-006-personalize-offline-drafts-with-creator-profiles)
cover personalization, compatibility, safe failure and documentation.

### Proposed experience

After the existing Python 3.12 setup, run each command with a fresh destination.

```bash
.venv/bin/python -m creator_identity draft examples/basil.json --profile examples/profiles/friendly.json --out-dir drafts/friendly
.venv/bin/python -m creator_identity draft examples/basil.json --profile examples/profiles/direct.json --out-dir drafts/direct
```

The two synthetic profiles would contain the following values.

| Field | friendly.json | direct.json |
| --- | --- | --- |
| `audience` | `new gardeners` | `home cooks` |
| `tone` | `friendly` | `direct` |
| `preferred_words` | `{"indoors": "inside"}` | `{"harvest": "pick"}` |
| `title_style` | `plain` | `uppercase` |

Expected editable copy from the same transcript follows.

| Profile | Title | Description |
| --- | --- | --- |
| Omitted | Grow basil indoors | Learn when to water and how to harvest. |
| Friendly | Grow basil inside | Welcome, new gardeners! Learn when to water and how to harvest. |
| Direct | GROW BASIL INDOORS | For home cooks — Learn when to water and how to pick. |

In all three cases the first chapter remains `00:00 Grow basil indoors`.
Keep every chapter label, start time and the supplied `generated_at` unchanged.

### Architecture and boundaries

1. In `creator_identity/models.py`, add a strict Pydantic `CreatorProfile`
   using the existing `Record` policy. Require all four fields. Accept only
   the two tone and two title style values above. Require a nonblank audience
   using the existing text rules and collapse whitespace to single spaces.
   Accept an empty word map. Require each key and value to be a single word
   of Unicode letters, with no spaces, punctuation or digits.
2. In `creator_identity/cli.py`, accept one optional `--profile PATH` on
   `draft`. Read the explicitly chosen UTF-8 JSON file and validate it before
   writing. Never search for a default profile, execute its contents, load
   linked resources or infer paths from its fields.
3. In `creator_identity/draft.py`, keep `make_draft(transcript, profile=None)`
   pure. Extract the B-005 copy first. If given a profile, replace exact,
   case-sensitive whole words in the title and description in a single pass.
   Match Unicode `\w+` tokens with a fixed pattern and use literal lookups.
   Leave unmatched tokens alone. Apply no further substitutions to replacements.
   Then apply Python `str.upper()` only for `uppercase`. Prefix the description
   with `Welcome, {audience}! ` or `For {audience} — ` according to tone.
   Keep the audience and fixed wording outside word replacement.
4. Construct one validated `Draft` as in [D-002](../DECISIONS.md#d-002-render-both-formats-from-one-validated-draft).
   Reuse `creator_identity/render.py` and the existing paired writer unchanged.
   Keep the JSON schema, Markdown structure and filenames. Only the resulting
   copy reaches the output. Never serialize a profile or its path into a draft.

The audience is visible in both drafts. Explain this before inviting use of
a profile. Fixed English introductions and literal word swaps can sound awkward
or change meaning. Review the resulting text. Keep actual profiles outside the
checkout and use only synthetic examples. Exclude voice inference, free-form
prompts, AI calls, personal channel data, network services, profile storage,
new dependencies and publishing. B-004 remains separate.

## Approval

The owner approved B-006 revision 1 on 2026-12-13 for local implementation
of optional creator profiles, examples, tests and documentation in this chat.
Commit and push require separate approval.

## Steps and evidence required

Use the locked Python 3.12 environment from the [setup guide](../../README.md#setup)
and fresh temporary output directories. Extend `tests/cli/test_draft.py` for
pure rules and `tests/cli/test_cli.py` for subprocess and filesystem checks.

### 1. Demonstrate both profiles

Add the two example files above, model, command option and drafting rules.
Run both commands and require exit 0 with exactly `draft.json` and `draft.md`.
Revalidate the JSON and compare each format with independently expected copy,
all three original chapters and the original timestamp. Change one field at a
time to isolate each preference. Test punctuation, case, Unicode, substrings,
empty maps, chained replacements, one-sentence fallback and reuse on a second
synthetic transcript. Check that markup in the audience stays text in Markdown.

### 2. Preserve the offline baseline

Before implementation, capture both basil files from clean B-005 code at
`bffa575` in a temporary directory. Compare both files byte for byte with a
run omitting the option after implementation. Keep a regression test for the
exact baseline bytes. Repeat each profiled run across time zones and compare
bytes. Use an empty credential environment and a socket guard with a positive
control to verify offline drafting. Ensure the original input files are intact.

### 3. Handle failures without leaking input

Exercise malformed JSON, invalid UTF-8, missing and extra fields, unknown
choices, blank audience, wrong types and invalid map entries. Expect exit 2.
A missing or unreadable profile must return 1. Never silently fall back.
Check for empty stdout and a concise stderr message identifying the profile
problem without raw values, unknown keys or tracebacks. Verify no output or
temporary files remain. With a valid profile, repeat the existing destination,
symlink and simulated second-write failure tests. Require exit 1, intact
prior files and no partial draft.

### 4. Document and verify

Update `README.md` with both examples, exact rules, privacy guidance, failure
codes and limitations. Reproduce the table from the documented commands.
Run `bash tools/validate.sh --read-only` and `bash tools/validate.sh`.
Require passing workflow and CLI tests, lint and formatting. Record verified
criteria and any gaps in this plan, `docs/BACKLOG.md`, `docs/STATUS.md` and
`docs/SESSION_LOG.md` following [D-001](../DECISIONS.md#d-001-keep-workflow-state-in-the-checkout).
Record the approved profile design in `docs/DECISIONS.md` during implementation.
Review the diff and stop before committing.

## Progress

On 2026-12-13, planning started on clean `main` at `bffa575`, matching
`origin/main`. The status snapshot and last session entry still describe
the earlier B-005 review. Git confirms that publication is complete.
Read-only validation passed at startup and after adding B-006 as Ready.
The existing CLI, draft model, renderers, tests and decisions were reviewed.

Implementation started on 2026-12-13 with only the backlog and this plan
changed. Before editing application code, verified that the package and
examples matched `bffa575` and captured both basil outputs in a temporary
directory using Python 3.12.0 and Pydantic 2.14.4.

All 18 CLI tests passed. The two profiles matched the expected JSON and
Markdown in UTC and America/Detroit. The input files stayed unchanged.
Single-field changes, single-pass replacement, reuse and escaping passed.
Both unprofiled files matched the captured B-005 bytes. With the environment
cleared, a Python audit hook blocked a control socket. No socket or child
process attempts occurred during the three drafting runs.

Malformed and invalid profiles returned 2. A missing file and a directory
used as a profile returned 1. Diagnostics omitted the private test marker.
Existing drafts and symlink targets survived. A simulated second write
failure left no partial output with or without a profile.

In a fresh temporary copy of the package and examples using the locked
environment, all three README commands reproduced the table and expected
files. Passing two profiles returned 2. Read-only and full validation
passed on 2026-12-13 with 15 workflow tests, 18 CLI tests, Ruff lint and
formatting. All four criteria are verified locally.

Next, review the unstaged changes before any commit.
