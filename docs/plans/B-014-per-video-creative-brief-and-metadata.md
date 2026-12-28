# B-014 · Per-video creative brief and metadata

## Scope and revision

Revision 1 of [B-014](../BACKLOG.md#b-014-per-video-creative-brief-and-metadata)
lets a creator start a private brief before filming, compare selected
evidence with their intentions and revisit open questions after editing.
Everything runs offline. A returning creator can choose a different audience
for one video without changing their profile. A first-time creator needs no
profile, media, stage selection or completed onboarding.

Proposed commands in a private working directory

```bash
python -m creator_identity brief create --out idea.json
python -m creator_identity brief review idea.json
python -m creator_identity brief review idea.json --profile profile.json --sources sources.json --evidence project.json --chapters outline.json --out cut.json
```

Create and editable review accept any subset of the four optional inputs.
Review without an output only displays the saved brief. Every save requires
a fresh destination and explicit confirmation. Keep draft generation and
profile references unchanged (D-002, D-006). Respect explicit preferences,
partial profiles and stage independence (D-003, D-004), discovery isolation
(D-005, D-009), project permissions and evidence decisions (D-007, D-008)
and separate chapter files (D-010). See [decisions](../DECISIONS.md).

Exclude media processing, trimming, automatic inference, profile updates,
recommendation imports, chapter edits, draft generation from the brief
(B-017), external accounts, network calls and publishing. No new dependencies.

## Approval

The owner approved revision 1 on 2026-12-27 for separate local briefs,
explicit source decisions and read-only chapter checks. Commit and push require separate approval.

## Steps and evidence required

1. **Save and reopen a partial brief.** Add a versioned, strictly validated
   record in `creator_identity/brief.py` and prompts in `brief_cli.py` wired
   through `cli.py` in the same package. Support goal, one-video audience,
   keywords, call to action, working title, duration in positive whole
   seconds and existing tags. Keep keywords distinct from existing tags.
   Use the existing local record writer. In `tests/cli/test_brief.py`
   round-trip a goal alone, then all seven fields in a new copy. Verify
   read-only review needs no original files. Reject invalid durations,
   unknown versions and malformed records. Cancellation, end of input
   and occupied destinations must leave no partial output or changed files.

2. **Compare only selected inputs.** Reuse `models.load_profile` for legacy
   and partial profiles, `sources.SourceList` for project or both title and
   tags, and `evidence.Report` for project reports only. Offer explicit
   field selection for observations from notes, captions, speech, frames
   or image text. Show the source slot and locator where available, including
   any prior correction or unresolved alternatives. Copy only chosen values
   and their origins. Never follow paths embedded in data. Match the exact
   list bytes to the report's list digest when both are supplied. Bind saved
   selections to input digests and reject incompatible replacements with
   guidance to start a fresh brief. A digest checks consistency only.
   Test missing audience, mixed permissions, discovery reports, mismatched
   lists and duplicate selections. Verify excluded content stays out of
   previews, saved records and diagnostics.

3. **Keep decisions explicit.** Show distinct candidates for the same field
   side by side with origins, retaining all origins for identical values.
   Let the creator select one, supply a correction or defer. Never use an
   unresolved value as confirmed. Distinguish skipped fields from open
   conflicts in the save preview and reopened summary. Preserve other
   decisions when editing one field. Flag new competing evidence for review
   without discarding a prior choice. Test a beginner profile audience
   versus experienced gardeners for one video, then mint versus basil in
   notes and speech. Exercise all three decisions, reopening, invalid choices
   and forged references. Verify no profile, report or stage changes.

4. **Check the cut without changing it.** Validate a supplied
   `chapters.Workspace`. For a report-derived outline and supplied project
   report, match the report digest and source slot. Label standalone or
   transcript outlines as independently supplied when linkage is unknown.
   Ask for the actual cut duration. Never infer it from the last observation.
   Reuse `chapters.timestamp_list` for a read-only check and discard the
   rendered text. Save the check result with the outline digest and duration.
   Invalidate it when duration changes and request the outline again.
   Show missing duration, unconfirmed starts, short sections and out-of-range
   starts as actionable warnings that allow saving. Reject malformed or
   mismatched inputs. Test starts at 0, 45 and 90 seconds against 110 seconds
   (pass), 95 (short ending) and 90 (outside). Verify no chapter export.

Document both paths in `README.md`. Use synthetic fixtures and the locked
Python 3.12 environment. Run the new CLI tests and both validator modes
with `bash tools/validate.sh --read-only` and `bash tools/validate.sh`.
Require all workflow and CLI tests and both Ruff checks to pass. Walk
through manual creation and mixed-source review with networking disabled.
Audit file access with untrusted text, symlinks, denied reads and writes,
and existing outputs. Expect only explicitly supplied regular inputs and
one new private file per confirmed save. Check that errors omit private
values and no external actions occur. Compare all inputs before and after
and all nine default, friendly and direct basil draft files byte for byte
against published B-013 at `ff186ae`. Review the diff and record evidence.

## Progress

Verified during planning at `ff186ae` that B-011 stores title and tags with
individual permissions, B-012 records report purpose and list digest, and
B-013 takes duration at export without saving it in the outline. The Ready
entry is unique and startup validation passed.

On 2026-12-27 the Python 3.12.0 CLI passed 12 focused tests after fixing
a parser variable collision found in the first manual run. Verified partial
and full briefs, provenance, new-copy saves, deferral and corrections,
mismatches, denied access and 110/95/90-second timing cases. Next run the
offline walkthroughs, audit access and compare the nine baseline files.

Both synthetic workflows passed with Python audit hooks denying network
and process creation during brief commands. Manual creation, mixed review
(profile, source list, project report and linked notes outline) and read-only
reopening read exactly the requested files. A note naming an unrelated file
caused no read. Each confirmed save linked one new private record. No
input bytes changed. The source list included an unprocessed video reference.
Speech, frame and image selections used synthetic B-012 observations.
All nine basil draft files matched a Git archive of ff186ae byte for byte.

Both validator modes passed on 2026-12-27 with 15 workflow tests,
126 CLI tests and both Ruff checks. The access review covered the new
brief commands, regular-file reads, private saves, untrusted text, discovery
exclusions and denial paths. No new dependency or external integration.
All four criteria are complete. Next action is owner review for commit
approval. Publication remains separate.
