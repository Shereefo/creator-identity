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
