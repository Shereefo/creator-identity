# Architecture decisions

Append decisions in sequence. A later decision can supersede an earlier one by ID.

## D-001 Keep workflow state in the checkout

**Accepted 2026-12-12**

Fresh chats need a concise handoff, including work that is still under review.
Use Markdown for the backlog, plans, decisions and current state. Keep the
lifecycle in one workflow document and put each Codex operation in a small
repository skill. Shell checks will verify mechanical rules as they are added.

The same files can be reviewed in Git and read without a particular client.
Uncommitted changes are local to their working tree. A new chat must confirm
its checkout and approved revision before resuming. Human approval remains
necessary for commits and publication.

## D-002 Render both formats from one validated draft

**Accepted 2026-12-12**

The offline CLI validates a timestamped transcript with Pydantic, applies
fixed extraction rules and validates one draft before rendering JSON and
Markdown. Input times keep runs reproducible. A single draft keeps both
formats aligned and lets us test extraction independently of file handling.
The tradeoff is that short or repetitive input can yield repetitive copy.

Write both files in a temporary sibling directory and publish the pair by
renaming the directory. Require a new destination so reruns preserve edits.

## D-003 Apply explicit creator preferences before rendering

**Accepted 2026-12-13**

Read a local profile only when the creator supplies `--profile`. Validate it
separately from the transcript so creators can reuse it across videos.
Apply literal word substitutions, title styling and an audience greeting to
the extracted copy before validating the shared draft. Preserve the transcript
chapters, timestamps and output schema from D-002.

These rules keep drafting reproducible offline. They can change meaning or
sound awkward, so the creator reviews the result. Audience text appears in
both outputs. Keep personal profiles outside the checkout.

## D-004 Version partial profiles and keep stage independent of drafting

**Accepted 2026-12-15**

Require an explicit integer schema version of 2 for partial profiles.
Keep the four-field contract for unversioned data so missing fields in an
older file still raise an error. Stage guides onboarding only. Store answers
by stage and save stage changes to new files to preserve prior choices.
Apply only explicit drafting preferences as in D-003. A greeting requires
both tone and audience. Discovery answers stay out of generated copy.

## D-005 Keep discovery material in a separate local collection

**Accepted 2026-12-15**

Creators can save unpublished ideas and writing samples independently of a
profile. Each entry records its source label and intended use. The creator
chooses a new file for each save and manages those copies. Review is explicit.
Drafting never reads the collection, so past video claims cannot enter a
new draft through a writing sample. Existing B-008 stage answers remain in
profiles under D-004.

## D-006 Keep a local profile reference beside each draft

**Accepted 2026-12-15**

Extend the directory publication in D-002 with a third local file,
`profile-reference.json`. Preserve the two export formats and publish the
directory only after all three writes succeed. Derive the SHA-256 digest
from the same bytes used to load the selected profile. Store its filename
without directories. An explicit null profile records an unprofiled run.
Older drafts without this file have unknown provenance.

A filename can reveal personal information and a digest can link drafts.
Keep the reference local. It describes the selection at draft time and
survives edits and deletion. Compare only a file the creator supplies.
Never use the stored name to locate or open a profile. This comparison
cannot authenticate an edited reference.

Keep the new-copy behavior of D-004 and D-005 for edits and filtering.
Only an independent, confirmed delete command removes a selected record.

## D-007 Preserve project sources separately from draft transcripts

**Accepted 2026-12-16**

A version 1 source list stores selected text, timed cues and references to
media. Cue times use integer milliseconds and retain both endpoints.
Equal or overlapping starts and untimed notes cannot safely be converted
into the current draft's whole-second chapter starts. Keep D-002 and D-006
unchanged. Importing a list never changes a draft, stage or profile.

Every selected source, working title and tag field records its own intended
use. Default to this project only. Discovery choices remain in the list
for later review, separate from D-005 collections. The creator must select
a file explicitly to check its digest. Basenames and fingerprints identify
media without storing directory paths or copying the media. This means
creators may need to locate an original again. The list still contains
readable private information and should stay outside the checkout.

## D-008 Keep evidence separate from creator decisions

**Accepted 2026-12-16**

Analyze one D-007 list for one purpose at a time. Keep the original source
numbers and fingerprints, the list digest and the passage, time or image
region behind each observation. Metadata supplies context. Count recurrence
by distinct source digests so repeated frames cannot outvote a note.
Keep raw observations and any creator decisions together in a new private
report. Reopening that file needs no original media. The report cannot
authenticate an edited list or prove the observations true.

Text analysis uses the existing Python environment. Only explicitly supplied
media matching the selected entries may reach optional local tools. Process
verified copies in a temporary directory. Record where recognition failed or
coverage ended so the creator can judge the gaps before saving. This costs
local disk space and requires separate installation for speech and OCR.

A review can preserve disagreements, including unresolved ones. No decision
changes a profile, stage, discovery collection or draft. Recommendations
and any decision to apply them remain separate work under B-033.

## D-009 Keep recommendation review in a private report

**Accepted 2026-12-27**

Use the creator's selected stage answers, collection entries and discovery
evidence from D-004, D-005 and D-008. Stage never limits access. Keep
style-only material out of topic and audience suggestions. The CLI uses
local rules and stores selected observations with their original locators.
This lets creators review results after moving media, at the cost of
retaining readable private text in each copy.

Accepting or refining a suggestion records a decision in the report.
Profiles remain manually edited and drafts never load a recommendation.
Reassess from retained material after exclusions. Preserve decisions only
when the same suggestion has unchanged support. Otherwise keep the choice
and any creator wording in history for review, without reusing it as evidence.
Exclusions apply to the new copy and its descendants. Earlier files remain
under the creator's control.

## D-010 Keep unfinished chapters separate from drafts

**Accepted 2026-12-27**

Store one selected project timeline or timestamped transcript in a private,
versioned chapter workspace. D-002 drafts require strictly increasing starts
from zero. D-007 and D-008 inputs can contain untimed material, simultaneous
observations and estimated speech. Keep original locators apart from proposed
whole seconds, manual overrides and creator confirmations. This duplicates
selected text locally so review can continue without original media.

Save incomplete outlines as new files. Validate confirmed boundaries and
the creator-supplied final video duration before exporting just timestamps
and titles. No source can establish the length of the final edit from its
last observed passage. Existing drafts and D-006 references stay unchanged.

## D-011 Require per-request approval for optional external summaries

**Accepted 2026-12-28**

Keep drafting and project work offline. A separate summary command can
send confirmed brief fields and selected project text to one fixed OpenAI
endpoint. Project permissions under D-007 and evidence decisions under
D-008 determine eligibility. Neither authorizes sending. Require a fresh
preview and explicit approval of a frozen body for every request. The
provider receives no tools, raw files, source locators or automatic profile
data. Treat returned text as unverified and display it only in the terminal.

Use a pinned model, the standard library HTTPS client and local schema
checks. This keeps the offline environment unchanged. Review model
availability and the protocol again before a live test. The operator must
verify the test account, costs and content. No automatic retry can follow
a timeout because the first request may have arrived.
