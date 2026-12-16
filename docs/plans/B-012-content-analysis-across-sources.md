# B-012 · Content analysis across sources

## Scope and revision

Revision 1 covers [B-012](../BACKLOG.md#b-012-content-analysis-across-sources).
Turn one B-011 source list into a private evidence report. A creator can see
what each source says, inspect where it came from and decide what to keep.
Deliver in stages. Text-only use works with the existing Python environment.
Completing this revision requires real offline speech and image recognition.

### What the creator sees

Suppose a rough cut says “The herb is basil” and the notes say “Herb: mint”.
An image of the seed packet also reads “Basil”. Show the disagreement.

| Observation | Evidence | Origin |
| --- | --- | --- |
| Basil | “The herb is basil” | Video 1, speech at 4.2–6.8 s, estimated |
| Mint | “Herb: mint” | Notes 2, line 3 |
| Basil | “Basil” | Image 3, text region with pixel coordinates |

The creator can pick a source, enter a correction such as “both herbs”, or
leave the question open. Never settle it by majority vote. Preserve all
three observations and record the decision separately in a new report.

### Proposed commands

For a list with a video in slot 1, notes in slot 2 and a photo in slot 3,
use the source numbers displayed by `sources review` on the saved list.

```bash
.venv/bin/python -m creator_identity analyze garden.json --media 1 rough.mp4 --media 3 packet.jpg --model ggml-base.en.bin --out evidence.json
.venv/bin/python -m creator_identity evidence review evidence.json
.venv/bin/python -m creator_identity evidence review evidence.json --out reviewed.json
```

- Default to `--purpose project`. A separate `--purpose discovery` run
  includes only discovery-authorized material. A source marked `both` is
  eligible in either run. Apply the same filter to working title and tags.
  Offer repeatable `--exclude` for a saved source number, `title` or `tags`.
  Exclusion can narrow a selection and can never expand permissions.
- List eligible inputs, unavailable media and planned local operations
  before processing. Ask for confirmation. With only notes or captions,
  omit media and model arguments. Never resolve a saved filename as a path.
  Use only explicit local paths. No automatic search, installation, model
  download, account, credential, remote fallback or network request.
- `evidence review` reads the report alone. Without `--out` it displays
  evidence and decisions read-only. With `--out` it prompts for decisions,
  summarizes changes and requires confirmation before saving a new copy.

### Boundaries

Respect [D-004](../DECISIONS.md#d-004-version-partial-profiles-and-keep-stage-independent-of-drafting),
[D-005](../DECISIONS.md#d-005-keep-discovery-material-in-a-separate-local-collection)
and [D-007](../DECISIONS.md#d-007-preserve-project-sources-separately-from-draft-transcripts).
No profile or stage prerequisite. Preserve B-011 lists and existing draft
commands. Keep chapter grouping in B-013, the brief in B-014, provider
integration in B-016 and identity recommendations in B-033. Limit image
topics to visible text and creator-supplied context. No speculative object
identification, inferred personality or automatic change to a creator's identity.

## Approval

The owner approved revision 1 on 2026-12-16 in this chat for local implementation
including optional media tools, English recognition and creator review.
Commit and push each require separate approval.

## Steps and evidence required

### 1. Build a traceable text report without media dependencies

In `creator_identity/cli.py` route the commands to a new `analysis.py`.
Reuse the strict source-list model and regular-file reader from `sources.py`.
Define a version 1 Pydantic report in `evidence.py` with the input list
digest, purpose, selected source IDs and fingerprints, extraction status,
observations, candidate topics, conflicts and decisions. Use original
one-based source positions so filtering cannot change a reference.

Keep one observation per nonblank note line, caption cue or metadata field.
Give it a stable ID within the report, literal text, origin and locator.
Preserve both cue endpoints in integer milliseconds. Leave notes and still
images untimed. Retain full text for review but no private directories,
unselected content, GPS, embedded media or tool logs. Label creator metadata
as context. It cannot establish a claim about what happened in a video.

Test on the locked Python 3.12 setup with an empty media-tool search path.
Verify Unicode, overlapping cues, untimed notes, missing optional metadata,
excluded inputs and rejection of malformed lists before any external process.

### 2. Verify media and extract observations locally

Isolate optional command-line tools in `creator_identity/media.py`. Keep
normal setup unchanged. Document tested tool versions, model source and
verified checksums separately. Detect missing capabilities per operation.

1. Validate each supplied slot against the filtered list before opening the
   file. Reject duplicate, excluded or wrong-kind slots. Stream a regular
   file into a private temporary workspace while checking size and SHA-256.
   Decode only that verified copy. Reject mismatches, links and substituted
   files before invoking a decoder. A moved identical file is valid.
2. Probe streams with [ffprobe](https://ffmpeg.org/ffprobe.html). Use FFmpeg
   to extract mono 16 kHz PCM16 WAV. Run [whisper.cpp](https://github.com/ggml-org/whisper.cpp)
   locally with the supplied English base model and [JSON segment output](https://github.com/ggml-org/whisper.cpp/blob/master/examples/cli/README.md).
   Validate offsets, account for audio start relative to the video timeline
   and label speech times as estimates. Never invent timings for missing
   or inconsistent offsets. Skip absent audio and flag silence for review.
3. Sample the first frame, scene changes above 0.4 and a fallback frame
   after five seconds without a sample. Keep at most one frame per second
   and 60 per clip. Record actual [presentation times](https://ffmpeg.org/ffmpeg-filters.html#showinfo)
   and disclose truncated coverage. Avoid reporting sampling targets as
   observed times. Use [Tesseract TSV](https://tesseract-ocr.github.io/tessdoc/Command-Line-Usage.html)
   with local English language data on decoded images and sampled frames.
   Group words by line and keep bounding boxes, image dimensions, frame
   times where applicable and OCR confidence when supplied. Empty OCR
   produces no text claim. Keep markup and recognized instructions inert.

Use a short synthetic clip with known spoken words and a changing title
card, a labeled photo and a screenshot. Require identifiable speech from
the audio, the card text at a real frame time and image text within the
expected region. Test a silent clip, mismatched bytes, a renamed file,
no visible text and missing tools. Mocks cover failure paths only.

### 3. Flag disagreements and preserve creator judgment

Start with explicit field values such as “Herb: mint” and simple “the herb
is basil” statements. Normalize case, whitespace and punctuation for
comparison while retaining original wording. Group distinct values for
the same field as possible disagreements. Allow manual grouping by
observation ID when free text falls outside these rules. Never assume two
different topic words alone contradict one another.

Show each alternative beside its locator. Save the selected observation
ID, creator-authored correction or unresolved state separately. Enter
keeps an existing decision or leaves a new one unresolved. Validate that
all references belong to the report and the selected alternative belongs
to the conflict. Preserve evidence and previous reports byte for byte.

Test the gardening example for each decision and repeat review without
source files. Check invalid choices, blank corrections, cancellation and
an existing destination. Confirm no choice affects a profile or draft.

### 4. Distinguish recurring topics from isolated observations

Extract candidate terms from evidence text using Unicode word boundaries,
case folding and a small documented English stop-word list. Preserve
creator tags as phrases. Record the observation IDs behind each topic.
Show counts for mentions and distinct source digests separately. Repeated
speech, OCR frames and captions within one source count as one source.
Require at least two distinct source digests for recurrence. Metadata
can label a topic but cannot add an independent source. Recurrence describes
the selected material and never implies truth or a confirmed niche.

Verify project-only text is absent from discovery reports and vice versa.
Repeat the run excluding a contributing source. Counts, conflicts and
references must reflect only the remaining selection. Check that no stage,
profile, discovery collection or previous decision file changes.

### 5. Handle failures and verify the full workflow

- Treat this as security-sensitive. Use fixed argument arrays without a
  shell, fixed internal filenames, restricted local input formats and
  [protocols](https://ffmpeg.org/ffmpeg-protocols.html), a minimal child
  environment, timeouts and bounded output. Disable embedded references
  and network access. Escape terminal text. Remove temporary media, audio,
  frames and tool outputs on success, errors and interruption.
- Label skipped and failed operations by source and reason. Require explicit
  confirmation to save an incomplete report. If there is no usable evidence,
  save nothing. Reuse `local.save_record` for private no-overwrite saves.
  Keep CLI exits 0 for success or decline, 1 for I/O or tool failure,
  2 for invalid input or EOF and 130 for interruption.
- Add CLI and adapter tests under `tests/cli/` and a separate reproducible
  real-media walkthrough in the README. Block network access for the
  entire process tree. Check hostile captions and OCR, forged paths,
  unsupported codecs, timed-out tools, malformed tool output, links,
  concurrent writes, cleanup and redacted diagnostics. Review file access
  and side effects separately from functional results.
- Run both validator modes and compare all nine existing basil outputs
  with `87e4f04`. Record the actual tool versions, model checksum, fixture
  results and any unavailable checks. Keep the media criterion open
  until the real offline demonstration passes.

## Progress

Planning started on 2026-12-16 from clean `main` at verified GitHub commit
`87e4f04`. Read-only validation passed. Reviewed the B-011 source-list model,
consent rules, file handling and tests. The baseline passed 81 tests and
both Ruff checks. FFmpeg, ffprobe, whisper-cli and Tesseract were absent
from PATH.

Resumed with the four expected documentation changes at 87e4f04.
Startup passed. Captured all nine draft hashes. The downloaded base.en
model in the ignored virtual environment matched the publisher's SHA-256.

Nine focused CLI tests passed with Python 3.12. Without media tools,
overlapping cues and Unicode notes retained their original slots, lines
and milliseconds. Purpose filtering removed unauthorized material and
exclusions recomputed topics and conflicts. Saved selections, corrections,
unresolved states and manual groups survived review without originals.
Invalid references, interruptions and competing writes were rejected.

The real mixed run under a macOS network denial policy passed on 2026-12-16.
Both Python and a child process were denied loopback binding. The four
sources produced seven observations. Whisper recognized “the herb is basil”
at an estimated 453–5413 ms. Frames at 0 and 3000 ms read BASIL and HARVEST.
The JPEG and PNG yielded BASIL and GARDEN NOTES with bounded rectangles.
Five basil mentions came from three distinct files. The creator correction
“both herbs” preserved the conflict, originals and first report. The output
files were private and the temporary workspace was empty of intermediates.

Rechecked the mixed workflow after saving all sampled frame times. Static
clips sampled at 0 and 5000 ms and stopped at 60 frames on a 305-second clip,
marking coverage truncated. A video without audio, silent audio and a blank
image produced no invented words. An unsupported video codec still yielded
speech. A renamed JPEG passed, changed bytes and a symlink failed. Nine
SHA-256 comparisons matched 87e4f04 across default, friendly and direct drafts.

### Separate security review

The local OS user ran the CLI without accounts, profile selection or
credentials. A Python audit hook under the network denial policy observed
only the source list opened for a rejected discovery-only argument and
for cancellation. No decoder started. With confirmation the CLI opened
the explicitly supplied clip and model and ran six local processes in a
private workspace. Child arguments used internal filenames and the
environment contained only temporary HOME and TMPDIR, locale and thread
limit. No source path or model path entered the report. Review opened only
the report. Profile, collection, draft and prior report sentinels were
untouched. This audit covered Python file opens and launches. Native tools
remain trusted and the test wrapper imposed OS network denial.

Reviewed fixed command arrays, local-only FFmpeg inputs, disabled track
references and validated tool output. Tests covered denied selections,
hostile captions and OCR, invalid times and regions, process timeouts,
both pipe limits, redacted diagnostics, private saves, interruption and
cleanup. Matching fingerprints detect changed files but cannot authenticate
a manually edited list. Keep readable reports private.

### Verification and next action

On 2026-12-16 both validation modes passed, including 15 workflow tests,
88 CLI tests and both Ruff checks. The [documented recipe](../B-012-media-walkthrough.md)
reproduced the network-blocked workflow with a fresh fixture. It records
the tool versions, checksums and observed regions. The optional tools were
installed with Homebrew and the verified model stays in the ignored virtual
environment. No media, model or new Python dependency belongs in Git.

**Next** Review the local B-012 changes for commit approval. Publication
requires its own review and approval.
