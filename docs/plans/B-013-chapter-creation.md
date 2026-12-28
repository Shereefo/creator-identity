# B-013 · Chapter creation

## Scope and revision

Revision 1 of [B-013](../BACKLOG.md#b-013-chapter-creation) lets a creator
group related material, edit an outline and export confirmed chapters
offline. Start with one timestamped transcript or a B-012 project evidence
report. A creator with notes or still images can save an outline immediately
and return after editing the video to supply actual times.

Keep the chapter workspace separate from the [existing draft](../DECISIONS.md#d-002-render-both-formats-from-one-validated-draft)
and its [profile reference](../DECISIONS.md#d-006-keep-a-local-profile-reference-beside-each-draft).
Preserve [source timing and permissions](../DECISIONS.md#d-007-preserve-project-sources-separately-from-draft-transcripts)
and [creator decisions](../DECISIONS.md#d-008-keep-evidence-separate-from-creator-decisions).
No changes to draft generation, profiles, discovery, recommendations or
originals. Exclude cross-video synchronization, media decoding, model
calls, publishing and the B-014 creative brief.

### Proposed workflow

Choose one of the first two commands. Use a private directory and a new
destination for every save. The second example selects source slot 2.

```bash
.venv/bin/python -m creator_identity chapters create --transcript examples/basil.json --out outline.json
.venv/bin/python -m creator_identity chapters create --evidence project.json --source 2 --out outline.json
.venv/bin/python -m creator_identity chapters review outline.json
.venv/bin/python -m creator_identity chapters review outline.json --out reviewed.json
.venv/bin/python -m creator_identity chapters export reviewed.json --out chapters.txt
```

For the basil example, the creator could rename three groups, confirm
the existing starts and enter a final cut duration of 110 seconds.
The resulting UTF-8 file would contain just these lines.

```text
00:00 Grow basil indoors
00:45 Check soil moisture
01:30 Harvest above the leaves
```

The duration here is a synthetic test input. Neither transcript starts nor
the last observed caption, frame or speech endpoint establish video length.

## Approval

The owner approved revision 1 for local implementation on 2026-12-27.
Keep outlines separate and require confirmed timing for export.
Commit and push each require separate approval.

## Steps and evidence required

### 1. Build an outline from one source timeline

Add a separate command group in `creator_identity/cli.py` and strict
versioned workspace records and grouping rules in `creator_identity/chapters.py`.
Reuse `models.Transcript`, `evidence.Report` and `sources.regular_file`.

- Require exactly one input. For evidence, accept only a project report.
  Preview eligible source numbers and let the creator pick one if omitted.
  Reject unknown slots, discovery reports and empty sources. Never combine
  independent timelines because their timestamps happen to match.
- Preserve the input digest, selected slot, original segment or observation
  IDs, relevant text and locators. Retain caption and speech endpoints in
  milliseconds, estimated speech labels, frame times and coverage warnings.
  Show unresolved evidence for review. Avoid generating labels from disputed
  claims. Exclude title and tag context, private paths and unrelated sources.
- Order timed observations by source start with original order as the
  tiebreaker. Keep notes and still-image text in source order without times.
  Group adjacent passages that share meaningful case-folded words using
  the existing evidence tokenizer and stop words. Start a new group on a
  topic change. Keep coincident starts together and flag overlapping cues.
  Propose a short editable label from the first usable passage. A frame
  records a visual observation, never an inferred section boundary.
- Test adjacent related passages, a return to an earlier topic, equal and
  overlapping cues, nonzero first speech, conflicting evidence, multiple
  clips, untimed inputs and invalid records. Every selected passage must
  appear exactly once, in order, with its original locator intact.

### 2. Edit and save at any stage

Use `local.Prompts` and `local.save_record` for preview and private saves.
Read-only review needs only the workspace. With a new output path, allow
renaming, splitting at a passage boundary, merging neighboring groups,
entering or clearing a start, and saving even when timing is incomplete.

Keep source times separate from proposed and confirmed starts. Show the
original source alongside overrides. A split proposes a start for the
new group only when supported. A merge retains the earlier boundary.
Reconfirm changed boundaries and affected intervals. Preserve unaffected
labels and choices. Renaming alone does not reset timing. Show the final
changes and destination before saving a new copy.

Test reopening after originals move, a fully untimed outline, partial
timing, multiple edits, blank labels, invalid splits, nonadjacent merges,
duplicate or missing references and cancellation. Prior copies must survive.

### 3. Require confirmed timing for plain-text export

Show the exact source time and proposed whole-second export value side by
side. Propose rounding down fractional seconds for preview only. Let the
creator confirm, replace or defer each start, including speech estimates.
Never insert zero, shift collisions or fill gaps automatically. Ask for
the actual final video duration during review or export so the last
chapter can be checked. A creator can always save the unfinished outline.

Before writing, validate the displayed list against
[YouTube's manual chapter requirements](https://support.google.com/youtube/answer/9884579?hl=en).
Require at least three nonblank, single-line titles, a first start of
`00:00`, strictly increasing confirmed starts and at least ten seconds
per chapter including the final interval. Identify the affected chapter
and explain how to fix it. Block export on missing confirmation, unknown
duration, a start outside the video or any invalid interval.

Use `render.elapsed` for timestamps. Preview the exact text, confirm the
destination and write a new file without overwriting an existing path.
Exclude source excerpts, IDs, warnings and profile data from the export.
Test the example above, the hour boundary, a rounding collision, two
chapters, durations of 99 and 100 seconds with a final start at 90 seconds,
a missing duration and an outline completed entirely with manual times.

### 4. Verify isolation, safety and compatibility

Add `tests/cli/test_chapters.py` and a synthetic README walkthrough. Run
on the locked Python 3.12 environment with credentials cleared, networking
blocked and no media tools available. Exercise both input routes and
confirm an untimed outline exports only after creator-supplied timing.

Review file and process access separately. Read only explicit inputs.
Treat labels and retrieved text as untrusted, escape terminal output and
reject embedded line breaks in exported titles. Test symlinks, hostile
text, competing writers, EOF, interruption and failed writes. Check for
redacted errors, no partial files and unchanged originals. Compare all
nine default, friendly and direct basil draft files with `350eedb`.
Run both validator modes and record actual results before marking Done.

## Progress

B-033 was published and verified at `350eedb`. A clean checkout passed
15 workflow tests, 99 CLI tests and both Ruff checks. Read-only startup
passed. Reviewed the current one-chapter-per-segment draft behavior,
timestamp renderer, B-012 locators, timing tests and project boundaries.
The existing draft contract requires increasing whole-second starts from
zero, so incomplete work needs its own record. B-013 checks are pending.

Resumed on main at 350eedb with the expected plan and backlog changes.
Read-only validation passed.

Five focused CLI tests passed on Python 3.12. Adjacent passages grouped
without folding a later topic return into the first section. Verified
single-slot selection, discovery rejection, coincident and overlapping
cues, nonzero estimated starts, frame context, coverage gaps and untimed
notes and stills. Review retained the selected evidence after input removal.

All 13 focused tests passed. Retiming invalidated the changed and preceding
chapter confirmations. Splits, merges, renames, partial saves and reopening
preserved original passages. Untimed notes exported only after manual
timing and confirmation. The 90-second final start rejected a 99-second
cut and allowed 100 seconds. Collisions, malformed workspaces, links,
failed writes and concurrent destinations left existing files intact.

### Offline verification and security review

On 2026-12-27 both validator modes passed with 15 workflow tests, 114 CLI
tests including 15 chapter tests, and both Ruff checks. Fixed import order
after the first lint run. Additional regression checks covered a split
leaving only a leading frame and an inconsistent source-derived start.
All nine default, friendly and direct draft files matched 350eedb byte
for byte using an isolated Git archive of the baseline.

Both README examples ran with cleared credentials, an empty tool search
path and macOS network denial. The 110-second basil cut exported starts
of 0, 45 and 90 seconds. The notes outline exported 0, 20 and 40 seconds
only after manual input and confirmation for a 50-second cut.

A separate Python audit hook checked the local user's file opens, temporary
writes, links, sockets and process launches. Each chapter command opened
only the named input. Confirmed saves produced private new files, with
no partial outputs. Cancellation, discovery evidence and premature export
created nothing. No child or network activity occurred in these commands.
Existing inputs, profile and draft bytes remained unchanged.

Review prints readable private text. Keep workspaces private. Grouping is
lexical and timing depends on the creator checking the final video.

**Next** Review the B-013 changes for commit approval.
