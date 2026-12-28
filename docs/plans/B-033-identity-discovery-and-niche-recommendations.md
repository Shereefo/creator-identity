# B-033 · Identity discovery and niche recommendations

## Scope and revision

Revision 1 of [B-033](../BACKLOG.md#b-033-identity-discovery-and-niche-recommendations)
helps a creator explore several directions offline, even before publishing
anything. Each suggestion explains why it appeared and what remains uncertain.
The creator can accept, refine, reject or defer each one. **Decisions live
only in a separate private report.** The creator can later edit a profile
manually using the existing profile editor.

### What the creator sees

An aspiring creator writes “I enjoy growing herbs in small spaces” and
adds an unpublished idea, “A windowsill herb garden for first-time renters.”
They also select two writing samples that open with questions.

| Possible direction | Why it appeared | Creator decision |
| --- | --- | --- |
| Niche · Growing herbs in small spaces | Aspiring answer and idea 1 both mention herbs | Refine to “Windowsill gardening” |
| Audience · First-time renters | Idea 1 explicitly names them | Leave open |
| Voice · Open with a question | The first lines of style entries 2 and 3 both ask questions | Accept |

If the creator also selects a video about growing basil and a note about
mint, show the disagreement with its time and line. A shared interest in
herbs can stand even when the specific plant is disputed. With just “plants”
as input, ask “What would you enjoy showing someone about plants?” A short
experiment is another useful outcome. No niche is required to continue.

### Proposed CLI

Run from the checkout with private synthetic files outside Git. Each input
type is optional. One collection of unpublished ideas is enough to start.

```bash
.venv/bin/python -m creator_identity recommendations create --collection ideas.json --out options.json
.venv/bin/python -m creator_identity recommendations create --profile creator.json --collection ideas.json --evidence discovery.json --out directions.json
.venv/bin/python -m creator_identity recommendations review directions.json
.venv/bin/python -m creator_identity recommendations review directions.json --out decisions.json
.venv/bin/python -m creator_identity recommendations reassess decisions.json --out revised.json
```

The last command lets the creator exclude selected sources and recompute
from the remaining material in the report. A new copy carries those exclusions
forward. Earlier files remain under the creator's control. There is no
background history or global exclusion list across unrelated reports.

### Boundaries and risks

Follow [D-004 and D-005](../DECISIONS.md#d-004-version-partial-profiles-and-keep-stage-independent-of-drafting)
for optional stages and separate collections, and
[D-007 and D-008](../DECISIONS.md#d-007-preserve-project-sources-separately-from-draft-transcripts)
for consent and evidence. B-012 handles raw media. Reuse its discovery
observations without decoding the originals again. No new media tools,
external model, channel access, publishing, browser UI or draft integration.

Repeated wording can exaggerate support. Old examples can describe a
direction the creator is leaving. A writing habit cannot establish a
personality trait. Show alternatives without ranking the creator or
predicting performance. Explain that copies hold readable private material
and that source fingerprints cannot authenticate edited files.

## Approval

The owner approved revision 1 for implementation on 2026-12-27.
Decisions remain report-only and profile editing stays manual.
Commit and push each require separate approval.

## Steps and evidence required

### 1. Select permitted inputs and explain each suggestion

Route the commands in `creator_identity/cli.py`. Add the version 1 report
and deterministic rules in `creator_identity/recommendations.py`. Reuse
`models.load_profile`, `discovery.Collection`, `evidence.Report` and
`sources.regular_file`. For the first release, allow one file of each type
per run. Preview available items and their intended uses, start with no
selection and confirm what will be analyzed before generating suggestions.

| Input | Eligible support | Reference shown to the creator |
| --- | --- | --- |
| Optional profile | Explicitly selected discovery answers from any saved stage | Stage question and answer excerpt |
| Collection | Selected identity-discovery entries for interests, skills, ideas and intended audiences | Original entry number, label and passage |
| Style-only entry | Observable writing habits only | Entry number, label and relevant line |
| B-012 discovery report | Selected discovery or both-use sources | Original slot, observation ID and note line, cue, estimated speech interval or OCR box with frame time where available |

Reject project reports even if one underlying source allows both uses.
A legacy profile without answers contributes nothing. Never mine unrelated
preferences or infer a direction from the stage. Preserve extraction warnings
and distinguish creator corrections from observations. Omit title and tag
context from suggestion generation in this revision.

Use documented, reproducible rules with synthetic examples. Start with
explicit interests and idea phrases, named audiences such as “for first-time
renters” and observable style patterns such as question openings. Use
case-folded topic overlap to connect supporting passages. Offer distinct
directions separately. Cite each premise and label single-source ideas
as tentative. When a term alone is ambiguous, ask one focused question
or propose a small experiment. Never invent a demographic or use a
style-only sample to infer a subject or audience.

Count at least two distinct supporting sources for recurrence. Count each
B-012 file digest once across frames, speech and repeated mentions. Collapse
duplicate normalized text across answers and entries. Show the actual basis
for each count. Test copied entries, repeated frames, different topics,
missing inputs, empty selection and malformed or wrong-purpose reports.
Verify unselected content stays out of the report and diagnostics.

### 2. Review competing directions and save decisions separately

Use strict Pydantic records with stable identifiers, source references,
selected evidence, gaps, suggestion text, explanations and a separate
decision per suggestion. Reject unknown references, duplicate IDs, invalid
decisions and blank refinements. Store only the selected text and locators
needed for review and reassessment. Omit directory paths and media bytes.

Show B-012 conflict alternatives together with any existing resolution.
Never count an unresolved alternative as confirmed support or resolve it
by frequency. Flag incompatible audience or direction suggestions for
comparison. Allow more than one direction to remain open or accepted.

Read-only review needs just the recommendations report. With `--out`,
offer accept, refine, reject, defer or Enter to preserve a prior decision.
Keep the original suggestion beside the creator's wording. Show a summary
and require explicit confirmation before saving a new copy. Clearly state
that accepting does not edit a profile. No apply command, profile copy,
draft preference change or automatic stage transition.

Test each choice independently, repeated review without original files,
invalid IDs, cancellation and concurrent writes. Compare the input files,
previous reports, stages, profiles and drafts byte for byte.

### 3. Exclude sources and reassess without losing creator decisions

Let a creator remove a whole answer, entry or underlying B-012 file by
displayed ID. Preview the effects before saving. Drop its observations,
quotes and derived support from the new analysis. Recompute counts,
conflicts, gaps and suggestions from the retained selection. Never reuse
old aggregate topic counts. If the last source is removed, show a neutral
follow-up and no supported recommendations.

Keep decisions for unaffected suggestions using stable identifiers.
If support changes or disappears, retain the creator's decision and any
creator-authored refinement as history marked for review. Never treat
that history as new evidence. Prevent removed excerpts from reappearing
in generated explanations. Explain that earlier copies and the creator's
own words may still contain the excluded information.

Test a two-source pattern falling to one and then zero, removal of one
side of an unresolved conflict, repeated reassessment and preservation of
an unrelated rejection. A changed suggestion must never inherit acceptance
solely because it occupies the same position.

### 4. Demonstrate the offline workflow and review access separately

Add CLI and rule tests under `tests/cli/` and a synthetic walkthrough
in `README.md`. Use the locked Python 3.12 environment. Demonstrate all of
the following with networking blocked and no media tools on PATH.

- An aspiring creator with only unpublished ideas can explore directions.
  With sparse input, an unsure creator can skip a question and still draft.
- An emerging creator selects a B-012 discovery report with text, speech
  and image evidence. Verify locators, incomplete coverage and competing
  claims after the original media has moved.
- An established creator explores a new subject without changing stage.
  A style-only sample mentioning an old giveaway cannot supply niche,
  audience or draft claims. Repeat without a profile or selected stage.

Audit file access and external effects separately. Permit only explicitly
supplied local files and confirmed new reports. Never follow stored paths,
execute embedded instructions, launch a provider or contact a network.
Escape displayed content and redact failures. Use `local.save_record` for
private, no-overwrite saves. Test hostile text, symlinks, failed writes,
EOF and interruption. Check that originals survive and no partial output
remains. Compare all nine existing basil draft files with `38f56a7` and
run both validator modes before recording completion.

## Progress

Planning began on published B-012 at `38f56a7`. B-033 is the unique Ready
entry for this scope. Reviewed the existing collection, profile, evidence,
review and drafting boundaries. Startup and baseline validation passed
with 15 workflow tests, 88 CLI tests and both Ruff checks. These results
cover existing behavior only. B-033 implementation, walkthrough and access
checks are pending.

Resumed from clean published code at 50bf7de with only the expected
B-033 planning changes. Read-only validation passed. SECURITY.md is the
only change since the B-012 compatibility baseline.

Five focused CLI tests passed for stage selection, unsupported legacy-only
input, sparse ideas, duplicate text, voice isolation and private saves.
Review worked after the originals moved. All four decisions survived
round trips. Reassessment reduced support from two to one to zero and
retained an unrelated rejection. Mixed-media and failure cases remain.

Ten focused Python 3.12 tests passed. They covered project-only report
rejection, opt-in selection and style isolation, repeated frames, locators,
conflict resolutions, invalid references, decision history, failed writes
and cancellation. A network-blocked run with real synthetic speech and OCR
used an emerging profile and a B-012 discovery report. After moving the
originals and clearing PATH, review showed the speech interval, frame and
image boxes, missing screenshot and unresolved mint/basil conflict.
Excluding the notes removed mint and the conflict from the new report.

### Final verification and access review

On 2026-12-27 both validator modes passed with 15 workflow tests, 99 CLI
tests including 11 new recommendation tests, and both Ruff checks. All
nine output files for default, friendly and direct drafts matched a
temporary export of 38f56a7 byte for byte. The README walkthrough and
a separate unpublished-only run passed with no credentials, an empty
tool search path and macOS network denial. The same isolation covered
an established creator exploring a new topic and an unsure creator
drafting after a sparse response. The real mixed run used a previously
generated B-012 report, with the media moved and the tools off PATH.

A Python audit hook observed the local user's explicit inputs and private
temporary saves. Read-only review opened only its report. No socket or
subprocess calls occurred in recommendation commands. A wrong record and
a cancellation created no file. Profile, collection and prior draft bytes
were unchanged. The initial audit mistook Python's temporary directory
open event for a file write. The repeated check verified actual temporary
file creation and publication paths separately.

The rules use English cues and lexical overlap. They can miss context
and never establish identity or predict performance. Reassessment changes
only the new copy. No global exclusion or automatic profile update occurs.

**Next** Review the local changes for commit approval.
