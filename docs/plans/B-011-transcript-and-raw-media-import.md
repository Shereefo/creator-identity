# B-011 · Transcript and raw media import

## Scope and revision

Revision 1 proposes an offline source list for one project. A creator can
bring notes, captions, a rough video and images, check what was accepted,
and decide what may also inform identity discovery. No profile, niche,
stage, channel or published work is required. See the [five criteria](../BACKLOG.md#b-011-transcript-and-raw-media-import)
and [roadmap](../ROADMAP.md#delivery-sequence).

### Proposed experience

```bash
.venv/bin/python -m creator_identity sources import notes.txt captions.vtt rough.mp4 plant.jpg screen.png --out garden.json
.venv/bin/python -m creator_identity sources review garden.json
.venv/bin/python -m creator_identity sources review garden.json --check rough.mp4
```

Start with text and captions, then add media selection in the same revision.
Show each numbered input, its escaped filename, detected category, acceptance
or reason for rejection and a short preview. Show cue count and first and
last times for captions. Mark media as referenced and unanalyzed. Never
claim a video plays or that an image has been interpreted.

For example, the creator might use a rough cut and notes for a basil video
and select only the notes for future discovery. A working title can be
project-only even when the notes are selected for both. Before saving,
show both uses side by side, the excluded items and the destination.
Explain that the list retains readable text and selections.

### Boundaries and risks

- Keep the existing `draft` command and D-002 through D-006 intact. Its
  transcript requires increasing whole-second starts from zero and a supplied
  generation timestamp. Forcing imported cues into it would lose precision
  or require invented data. Keep separate validated source records.
- No transcription, frame extraction, OCR or evidence reconciliation (B-012),
  chapters (B-013), creative brief (B-014) or recommendations (B-033 after
  B-012). No stage changes, profile edits, provider calls or uploads.
- Names, fingerprints and saved text can be sensitive. Keep the list outside
  the checkout. Treat all payloads, metadata and saved records as untrusted.
  Never execute markup, follow embedded links or open paths from a list.

## Approval

The owner approved revision 1 on 2026-12-16 in this chat for local
implementation of the import and review commands, tests and documentation.
Commit and push still require separate approval.

## Steps and evidence required

Use Python 3.12, the existing locked dependencies, standard-library parsing
and strict Pydantic records. Route commands in `creator_identity/cli.py`,
isolate source handling in `creator_identity/sources.py` and caption parsing
in `creator_identity/captions.py`. Reuse the local prompt and save helpers.
Add focused tests under `tests/cli/` and a synthetic README walkthrough.

1. **Import text without changing its timing.** Decode UTF-8 with optional
   BOM, accept LF and CRLF and reject blank or invalid input. Preserve
   multiline TXT as untimed text. Support numbered [SRT](https://loc.gov/preservation/digital/formats/fdd/fdd000569.shtml)
   blocks with comma milliseconds and [WebVTT](https://www.w3.org/TR/webvtt1/)
   with a WEBVTT header, optional cue identifiers, dot milliseconds and
   optional hours. Ignore NOTE blocks and keep cue settings out of text.
   Flag unsupported structures explicitly. Preserve ordered multiline
   cue text and integer start and end milliseconds. Test a 1.250–3.875
   second cue, equal starts, overlap, gaps and Unicode. Reject decreasing
   starts, nonpositive durations, malformed times or empty cues for the
   entire file. Never round, reorder or invent timestamps.
2. **Select raw sources.** Accept explicit local regular files only.
   Use case-insensitive extensions for MP4/MOV video and JPEG/PNG photos
   or screenshots. Check basic container signatures and stream a SHA-256
   digest without decoding or copying media. Store the basename, category,
   byte count and digest. Reject links, directories, empty, unreadable,
   unsupported or mismatched files and repeated files by digest. Show
   failures by input number without raw content in diagnostics. Test a mixed
   batch and verify all originals by hash. Require the creator to confirm
   the accepted subset. With no valid inputs, write nothing.
3. **Separate permissions.** Offer optional creator-entered working title
   and tags. For each source and each metadata field choose project only
   (default), discovery only, both or exclude. Omit excluded items. Require
   at least one project source. Save discovery choices for future review
   only. Do not populate a discovery collection or infer identity. Test
   independent choices, skipped metadata and creators at every stage,
   including no profile. Never extract GPS or other embedded metadata.
4. **Save and reopen safely.** Require an explicit yes before writing a
   version 1 UTF-8 JSON list with ordered source records, text or cues where
   applicable, metadata and use selections. Save with `save_record` to a new
   private file. Review validates and displays that snapshot without reading
   originals. Optional `--check PATH` compares the supplied file's digest
   against stored entries and reports matching entries or no match. Test
   moved, changed and missing originals, tampered lists, existing destinations,
   symlinks, competing saves and failed writes. Expect 0 for success or
   cancellation, 1 for I/O failure, 2 for invalid input or EOF and 130 for
   interruption. Leave no partial output.
5. **Prove isolation and compatibility.** Rehearse text-only, captions and
   a mixed project in temporary folders with credentials cleared and sockets
   blocked. Include an invalid file, hostile text and conflicting plant
   names. Preserve both observations without acting on them. Audit file
   access, terminal escaping and denied operations separately. Compare the
   three basil runs and all nine output files against `777c76a`. Verify
   profiles and discovery collections are untouched. Run both validator
   modes, including CLI and workflow tests, lint and formatting.

## Progress

Planning started on 2026-12-15 after verifying GitHub main at `777c76a`.
Read-only validation passed. Reviewed the existing transcript constraints,
profile references, discovery isolation, writer and CLI tests. The baseline
passed 63 tests and both Ruff checks.

Implementation resumed at 777c76a on 2026-12-16 with only the four planned
documentation changes. Read-only validation passed. Captured all nine
baseline SHA-256 digests before application changes.

On Python 3.12 four parser tests passed for UTF-8, multiline payloads,
fractional and overlapping cues, and malformed track rejection. The CLI preview was verified in the next step.

Five initial CLI tests passed. The list retained TXT without timing and
SRT/VTT cue text and millisecond boundaries. Synthetic MP4, MOV, JPEG and
PNG headers were recognized without decoding. A mixed batch rejected a
mismatch, duplicate and missing input. Original byte hashes matched.
Project-only defaults and independent discovery choices passed.

Thirteen source CLI tests passed on Python 3.12. The four optional stages
and absence of a profile produced identical lists without changing existing
records. Review survived moved, changed and missing inputs. Tests rejected
tampered records, special files and links. Cancellation, EOF, interruption,
write failures and competing saves left no partial output.

### Final verification and security review

On 2026-12-16 the four parser and fourteen source CLI tests passed, including
short previews and full saved text and cue review. All four new README
commands ran offline. Also exercised TXT and SRT separately, a mixed batch
with a rejected file, conflicting basil and mint observations and inert
instruction-like text. The walkthrough used temporary synthetic MP4 and MOV
clips and JPEG and PNG images. Recognition checks only the supported headers.

With credentials cleared, an audit hook blocked a control socket. The
walkthrough attempted no network or child process access. Review opened only
the selected list and, with `--check`, the one explicitly supplied file.
Saved names granted no file access. Control characters were rejected or
escaped in previews. The test profiles, discovery data and originals kept
their hashes. New lists were private and earlier files remained intact.

All nine basil files matched their SHA-256 baselines from `777c76a`. Both
validator modes passed with 15 workflow tests, 66 CLI tests and both Ruff
checks. See [D-007](../DECISIONS.md#d-007-preserve-project-sources-separately-from-draft-transcripts).

**Next** Review the local changes for commit approval.
