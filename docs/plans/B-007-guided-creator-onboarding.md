# B-007 · Guided creator onboarding

## Scope and revision

Revision 1 proposes a guided offline command for [B-007](../BACKLOG.md#b-007-guided-creator-onboarding).
A creator answers questions once and reuses the resulting profile on their
next video. The file must work with the published B-006 CLI. No one needs to
write JSON, create an account or send material to a service.

### Proposed walkthrough

After the [existing setup](../../README.md#setup), choose a new file in an
existing writable folder outside the checkout. The example uses synthetic
answers and a temporary folder.

```bash
workspace=$(mktemp -d)
.venv/bin/python -m creator_identity profile create --out "$workspace/garden.json"
.venv/bin/python -m creator_identity draft examples/basil.json --profile "$workspace/garden.json" --out-dir "$workspace/basil"
```

| Question | Example answer | Stored preference |
| --- | --- | --- |
| Who are your videos for? This wording appears in your drafts. | new gardeners | `audience` |
| Should the introduction sound friendly or direct? | friendly | `tone` |
| Which word would you like to replace? Press Enter to finish. | indoors | Original word |
| Which word should replace it? | inside | `preferred_words` entry |
| Any other word to replace? | Enter | Finish the map |
| Keep the title plain or use uppercase? | plain | `title_style` |
| Save this profile? | yes | Write the file |

Show both introduction styles with a synthetic audience so the choice is
clear. Explain that word matches are case-sensitive. Accept an empty map.
Before saving, show a local summary of the choices and destination. Escape
terminal control characters. Require an explicit yes. A blank confirmation
declines. The example should yield **Grow basil inside** and a description
starting with **Welcome, new gardeners!**.

### Proposed design

- In `creator_identity/cli.py`, add the `profile create` subcommand and
  required `--out PATH`. Dispatch it before accessing draft-only arguments.
  Keep existing draft flags, files and exit codes stable.
- In `creator_identity/onboarding.py`, separate the question loop from the
  file writer. Accept input and output streams for scripted tests. Reuse
  the constraints in `creator_identity/models.py` and validate the final
  answers with `CreatorProfile`. Keep the four-field contract unchanged.
  Re-prompt only the affected question for invalid answers, including a
  duplicate source word. Preserve previously valid answers.
- Use only the CLI destination. After confirmation, write one UTF-8 JSON
  object with a trailing newline to a private temporary sibling file. Close
  it and use a no-overwrite operation such as `os.link` to create the final
  name. Clean up the temporary name on handled exits. A destination created
  during the interview must survive. On filesystems without the required
  operation, fail clearly and preserve existing data.
- Return 0 for a confirmed save or deliberate decline with distinct status
  text, 1 for file errors, 2 for invalid command syntax or incomplete input
  at EOF, and 130 for a keyboard interrupt. Keep raw answers out of logs,
  tracebacks and error messages. Explain that the saved file contains
  readable preferences and that audience wording appears in both drafts.

Follow [D-002](../DECISIONS.md#d-002-render-both-formats-from-one-validated-draft)
and [D-003](../DECISIONS.md#d-003-apply-explicit-creator-preferences-before-rendering).
Keep profile selection explicit. Leave extraction, rendering and the paired
draft writer alone. No automatic profile discovery, storage service, new
dependencies, richer fields, media import, model calls or web UI in B-007.
Those later capabilities are covered by the [roadmap](../ROADMAP.md).

## Approval

The owner approved revision 1 for local implementation on 2026-12-15.
Commit and push require separate approval.

## Steps and evidence required

Use the locked Python 3.12 environment, synthetic inputs and fresh temporary
directories. Add focused tests in `tests/cli/test_onboarding.py` and extend
`tests/cli/test_cli.py` for subprocess coverage. Each step corresponds to
one backlog checkbox.

### 1. Create a compatible profile

Implement dispatch and the interview. Script the walkthrough through stdin.
Before confirmation, assert the folder is empty. After saving, require
exit 0 and exactly one file. Revalidate its contents and compare all fields
with [friendly.json](../../examples/profiles/friendly.json). Repeat for
[direct.json](../../examples/profiles/direct.json), an empty map and Unicode
answers. Check that missing `--out` fails before any questions.

### 2. Recover safely from mistakes and interruptions

Exercise blank audiences, unknown choices, invalid words and duplicate keys
followed by valid corrections. Test decline, EOF, Ctrl-C and an injected
write failure. Check the expected statuses, no leftover files and no answer
marker in stderr. Test an existing file, directory, live and dangling links,
a racing destination and missing parent. Verify unchanged bytes and targets.
Check separately that a failed save never opens a draft or contacts a service.

### 3. Prove reuse across videos

Run the existing draft command twice against the basil input in separate
folders using the generated and hand-written friendly profiles. Compare
both JSON and Markdown byte for byte. Reuse the saved profile with a second
synthetic transcript about growing mint indoors. Require the same greeting
and word choice, the new topic and that video's own chapters and timestamp.
Confirm the profile and both transcripts remain unchanged. Rerun the
unprofiled baseline and the existing B-006 tests.

### 4. Verify the documented experience

Document creation, privacy, cancellation, reuse and failure codes in
`README.md`. Rehearse the commands in a clean temporary directory with the
locked environment, credentials cleared and a socket guard verified by a
blocked control. Run `bash tools/validate.sh --read-only` and
`bash tools/validate.sh`. Require passing workflow and CLI suites, Ruff lint
and formatting. Check that the new test module ran.

Following [D-001](../DECISIONS.md#d-001-keep-workflow-state-in-the-checkout),
record evidence in this plan, `docs/BACKLOG.md`, `docs/STATUS.md` and
`docs/SESSION_LOG.md`. Review the diff and stop before committing.

## Progress

Planning started on 2026-12-15 at published B-006 commit `488a0d0`.
Read-only validation passed. B-007 was uniquely Ready. Earlier references
in B-004 describe a disposable test fixture. Reviewed the B-006 model,
CLI, synthetic examples, tests and decisions. Implementation began with
only the five roadmap and planning documents changed.

On 2026-12-15, all 25 CLI tests passed with Python 3.12.0. Scripted
interviews reproduced both B-006 profiles. An empty map, Unicode, retries
and explicit confirmation passed. Decline, EOF, simulated Ctrl-C and file
failures returned the planned codes. An additional partial-write injection
passed in the focused suite. Existing files, directories, racing destinations
and symlink targets survived. Basil output matched both hand-written
profiles byte for byte. Mint reused the greeting and vocabulary with its
own chapters and time. Input files stayed unchanged.

In a temporary copy with the environment cleared, the README commands
reproduced both friendly draft files. A Python audit hook blocked a control
socket and detected no socket or child process attempts during the walkthrough.
Full validation passed with 15 workflow tests, 25 CLI tests, Ruff lint and
formatting. All four criteria are verified locally. Review before committing.
