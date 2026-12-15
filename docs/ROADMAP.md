# Creator Identity product roadmap

Revision 1 · Direction approved 2026-12-15

Creators should be able to bring the files they already have, explain their
voice once and leave with YouTube metadata they can check and edit. The
product earns a repeat visit if the next video requires less preparation
and fewer corrections than the creator's usual chat workflow.

The [status snapshot](STATUS.md) covers what runs today. The
[backlog](BACKLOG.md) tracks delivery. This roadmap sets priorities.
Each implementation still needs its own scope, evidence and approval.

## One project from start to finish

Imagine a gardening creator returning with a rough video, a photo of a
basil plant, a few notes and an old video description. They choose the
profile they used last time and add a working title. They can ask for a
draft without first transcribing the video or composing a detailed prompt.

| What the creator brings | How it should shape the draft | What the creator can check |
| --- | --- | --- |
| Raw video | Transcribe speech and inspect relevant frames for steps and topics. | Jump from a proposed chapter to the supporting moment. |
| Photos, thumbnails or screenshots | Read visible text and suggest details to verify. | See the source image and exclude it or correct a reading. |
| Text, captions or notes | Extract topics and names from clearly labeled inputs. | Compare claims with a passage or caption time range. |
| Metadata | Use selected fields such as duration, working title, tags and an existing description. | Resolve inconsistencies before drafting. |
| Reusable profile and writing samples | Apply the creator's language, audience and editorial preferences. | See which choices came from the profile and override them for one video. |

For example, if the notes say “mint” and the rough cut says “basil”, ask
the creator which applies. If an old description promises a giveaway, keep
that promise out of the new draft unless the new material supports it.
With only photos and notes, offer title and description ideas and an
untimed outline. Never invent chapter times.

The review screen should let the creator compare alternatives, inspect a
source, fix one field and export the approved copy. Reopening the project
should preserve those edits and the source selections.

## Delivery sequence

| Phase | Backlog | What a creator should be able to do |
| --- | --- | --- |
| 0 · Foundation | B-001–006 | Draft offline from timestamped JSON and an optional profile. The CLI is published. B-004 still has a handoff check. |
| 1 · Identity | B-007–010 | Create a profile without writing JSON, add preferences and writing samples, then reuse or manage it locally. |
| 2 · Content understanding | B-011–014 | Bring raw sources into one project, inspect extracted evidence, group timed chapters and set a per-video brief. |
| 3 · Assisted drafting | B-015–019 | Compare draft quality, enable an optional model, generate variations and check claims against evidence. |
| 4 · Local MVP | B-020–024 | Complete onboarding, import, generation, review, revision and export in a local browser workspace. |
| 5 · YouTube integration | B-025–028 | Connect with consent, inspect existing channel material and approve specific metadata changes. |
| 6 · Learning | B-029–032 | Review feedback, proposed profile refinements and performance evidence before choosing the next experiment. |

**First milestone.** [Guided onboarding](plans/B-007-guided-creator-onboarding.md)
removes the need to hand-author the profile file. Keep the current draft
command working while the input options grow.

**First mixed-media demonstration.** Start B-011 with text and timed
captions. Then demonstrate one short synthetic video, one image and notes
with selected metadata through B-012–014. Show why each proposed fact belongs
in the brief. Repeat with a conflicting note, an unreadable file and no
timing. Split media handling into smaller plans as formats, cost and
processing requirements become clear.

**MVP milestone.** A creator can finish a project, export editable copy and
start a second project with the same identity. Channel access is optional.
Keep the existing offline path available throughout.

## How to tell whether creators save work

Use B-015 to define a reproducible comparison before selecting a model.
Repeat it at B-024 with the full workflow. These are proposed tests.
No advantage over a chat workflow has been measured yet.

1. Give both workflows the same synthetic source material, preferences and
   output requirements. Include a timed video, an image and notes without
   timing, and conflicting metadata. Allow saved instructions and reusable
   context in both. Count any manual conversion, upload and verification.
2. Separate the first project from repeat visits. Alternate workflow order.
   Measure active minutes to an accepted export, elapsed processing time,
   repeated explanations, manual transfers and corrections. Record costs.
3. Have reviewers compare drafts without product labels. Check factual
   support, timestamp accuracy, fit to the creator's voice and required edits.
   Count abandoned runs and report results by input type.
4. Look for lower median hands-on time on repeat projects with no increase
   in unsupported claims or timing errors and no drop in voice ratings.
   If only one input type improves, narrow the claim and fix the slow step.

## Design boundaries

- Keep identity, project evidence and creative instructions separate.
  A file can contain words that look like commands. Only the creator's
  explicit controls authorize actions. Never execute embedded instructions.
- Show what will be read or shared. Exclude private file metadata such as
  GPS coordinates by default. Require opt-in for external processing and
  separate confirmation for publication. Use synthetic data and test accounts
  during development. Review sensitive integrations before enabling them.
- Retain source references for review without exposing private paths or raw
  files in exported copy. Let creators remove sources and keep edits under
  their control. Disclose unsupported formats and extraction failures.
- Reuse the Python and Pydantic core. Keep model and YouTube integrations
  separate from drafting. SQLite, FastAPI, React and TypeScript are candidates
  for later evaluation. No provider or new stack is required for B-007.
