# Active backlog

Use [workflow states and evidence rules](WORKFLOW.md) when changing items.

## B-001 Bootstrap the workflow

**State:** Done

Install the approved local bootstrap skill, short root instructions and five
tracking documents. The owner approved this scope on 2026-12-12.

- [x] The local repository has a discoverable skill layout and linked tracking files.
  Local skill validation, invocation policy and relative link checks passed.
- [x] A repeat bootstrap preserves existing files byte for byte. The local rehearsal
  reused all six documents and all eight file hashes matched afterward.
- [x] A conflicting file is reported and preserved during bootstrap. An incompatible
  workflow in a second local fixture was flagged. All eight hashes still matched.

## B-002 Validate project state

**State:** Done

[Approved plan, revision 1](plans/B-002-validate-project-state.md)

Create the shell validator, project check entry points and isolated workflow fixtures.

- [x] A valid fixture passes. Duplicate active or archived item IDs, duplicate decision IDs,
  a Ready item without criteria and work without an Owner each fail.
- [x] Against a Git baseline, appending a decision passes. Editing or deleting a recorded
  decision fails. A missing baseline is reported explicitly.
- [x] Read-only validation leaves fixture files unchanged. Empty matches and long input
  behave as intended under `pipefail`. A failing project check propagates a failure.
- [x] Missing required tools are reported as not run and prevent a passing result.

Local evidence on 2026-12-12: `bash tools/validate.sh` passed the isolated Git
fixtures. See the [verification results](plans/B-002-validate-project-state.md#progress).

## B-003 Port startup, backlog and planning

**State:** Done

[Approved plan, revision 1](plans/B-003-port-startup-backlog-and-planning.md)

- [x] A startup rehearsal reports actionable work with zero checkout changes.
  A failed Ready check prompted a concrete correction. Git state and all 68
  file hashes in the synthetic checkout matched before and after startup.
- [x] New items receive unique IDs across active and archived items. Only testable items enter Ready.
  With B-005 active and B-009 archived, the rehearsal appended B-010 as Idea
  and B-011 as Ready. Duplicate requests and ID conflicts caused no writes.
- [x] Planning writes one resumable revision and stops for owner approval before implementation.
  Two requests produced one unchanged, pending plan. A second reader identified
  the scope, tests and approval step from the plan alone.

Local evidence from 2026-12-12 is in the [verification results](plans/B-003-port-startup-backlog-and-planning.md#progress).
The rehearsals used the skill files directly. Live discovery remains unverified.

## B-004 Port work and wrap

**State:** Done

[Approved plan, revision 1](plans/B-004-port-work-and-wrap.md)

- [x] A second chat resumes the approved revision, including an interrupted checkpoint.
  Missing approval or changed scope stops implementation.
  Same-chat recovery passed. Missing approval, changed scope and conflicting
  files each stopped work before edits. On 2026-12-15 the second chat resumed
  synthetic B-007 revision 1 at the preview. Both cases passed and all 83
  file hashes matched. See the [evidence](plans/B-004-port-work-and-wrap.md#progress).
- [x] A local-only result leaves a test-environment criterion open. New scope becomes a separate item.
  The mock passed in the synthetic checkout. B-007 remained In Progress with
  its environment check open. A separate B-010 Idea preserved revision 1.
- [x] Wrap reports changed files and verification gaps. A synthetic marker removed from the
  current tree is found in fixture history. Commit and push each require explicit approval.
  Local rehearsals distinguished pass, failure and missing tooling. Review
  found the deleted marker twice. The simulated destination remained empty.

## B-005 Exercise the workflow on an offline creator CLI

**State:** Done

[Approved plan, revision 1](plans/B-005-offline-creator-cli.md)

- [x] After locked setup, a documented synthetic transcript produces matching
  Pydantic-validated JSON and Markdown drafts offline without credentials.
  The basil example passed with sockets blocked and no credentials. Both
  outputs matched the expected fields, labels and times.
- [x] Generated timestamps come from the input. Invalid input fails without a partial draft.
  Time zone changes preserved both files byte for byte. Invalid input and a
  simulated second write failure left no draft. Existing outputs were intact.
- [x] Tests, lint and formatting checks pass locally. The README labels the deterministic
  demo accurately and distinguishes planned integrations.
  On 2026-12-13 the README walkthrough matched the actual files in a clean
  copy. All 28 tests and both Ruff checks passed. See the
  [verification results](plans/B-005-offline-creator-cli.md#progress).

## B-006 Personalize offline drafts with creator profiles

**State:** Done

[Approved plan, revision 1](plans/B-006-creator-profiles.md)

Reuse a local JSON profile to adapt the title and description to a creator's
audience, tone, preferred vocabulary and title style.

- [x] Two synthetic profiles applied to the same basil transcript produce
  predictably different titles and descriptions in matching JSON and Markdown.
  Chapters and the supplied timestamp stay unchanged. Both examples matched
  the expected files, including all three chapter labels and starts.
- [x] Omitting `--profile` reproduces both B-005 example files byte for byte.
  Repeated runs with the same profile produce identical files offline.
  The captured baseline, time zone comparisons and socket guard checks passed.
- [x] Invalid profiles exit 2 and unreadable profiles exit 1. Neither case
  exposes input contents, leaves a partial draft or changes an existing draft.
  Subprocess checks passed, as did symlink and second-write failure tests.
- [x] The README demonstrates both profiles and explains the rules and limits.
  Full local validation passes, including tests for profile handling.
  All three README runs matched on 2026-12-13. All 33 tests and both Ruff
  checks passed. See the [verification results](plans/B-006-creator-profiles.md#progress).

## B-007 Guided creator onboarding

**State:** Done

Create a reusable local profile through offline CLI prompts without writing
JSON. See the [approved revision 1](plans/B-007-guided-creator-onboarding.md).

- [x] A creator answers questions about audience, tone, preferred words and
  title style. After confirmation, one file loads with the B-006 profile model.
- [x] Invalid answers can be corrected. Declining, interrupting or failing
  to save leaves no partial profile. Existing files and symlinks stay intact.
- [x] A saved profile works across two synthetic transcripts with `draft --profile`.
  The basil example matches the equivalent hand-written profile byte for byte.
- [x] The README walkthrough succeeds without credentials or network access.
  Existing draft behavior, workflow tests, CLI tests and Ruff checks pass.

On 2026-12-15 both guided profiles reproduced the expected drafts. Reuse,
safe failure and offline checks passed with all 40 tests and Ruff checks.
See the [verification results](plans/B-007-guided-creator-onboarding.md#progress).

## B-008 Creator stage and evolving identity

**State:** Done

[Approved revision 1](plans/B-008-creator-stage-and-evolving-identity.md)

Start guided onboarding by asking “Where are you in your creative journey?”
Use the answer to choose a helpful first question. Let creators discover
their identity over time. Keep recommendation generation in
[B-033](#b-033-identity-discovery-and-niche-recommendations).

| Starting point | First question |
| --- | --- |
| Aspiring | What do you enjoy doing or explaining? |
| Emerging | What have you enjoyed creating so far, even in private? |
| Established | What do you want to keep or change about your current voice? |
| I'm not sure yet | What would you like help figuring out first? |

- [x] Each choice leads to its own prompt. A creator can skip discovery,
  save a partial profile and continue without a niche, defined audience,
  published work, channel connection, subscriber count or revenue.
- [x] Changing stage preserves answers and access to every feature.
  Test an aspiring creator going straight to drafting and an established
  creator starting over in a new niche.
- [x] Allow zero or more niches and optional personality traits, brand
  values, writing preferences and phrases to avoid. Preserve unknowns
  without inventing defaults. Keep creator answers separate from future
  suggestions and their evidence.
- [x] Reopen a partial profile offline. Omitted preferences leave the
  corresponding draft text unchanged. Existing four-field profiles and
  unprofiled runs still reproduce the B-006 example outputs byte for byte.

On 2026-12-15 all stage paths, skips, optional fields, stage changes and
offline reuse passed. All six B-007 baseline files matched byte for byte.
See [verification results](plans/B-008-creator-stage-and-evolving-identity.md#progress).

## B-009 Creator writing samples and discovery inputs

**State:** Done

[Approved revision 1](plans/B-009-creator-writing-samples-and-discovery-inputs.md)

Accept interests, skills, aspirations, unpublished ideas and optional writing
samples including captions, titles and descriptions. Record the source and
intended use of each item. Keep past video facts out of new drafts.

- [x] All seven categories support typed, pasted and imported text with
  source labels and intended uses. Invalid and duplicate entries are rejected.
- [x] Optional discovery works at every stage. Create, add and grouped review
  preserve earlier files, including on cancellation and failed saves.
- [x] Discovery stays local and separate from profiles, diagnostics and drafts.
  Existing profile formats and baseline draft outputs remain compatible.
- [x] The README walkthrough, tests, lint and formatting pass offline.

On 2026-12-15 seven discovery tests and the offline walkthrough passed.
All six baseline files matched. See the [verification results](plans/B-009-creator-writing-samples-and-discovery-inputs.md#progress).

## B-010 Identity management

**State:** Done

[Approved revision 1](plans/B-010-identity-management.md)

Manage local identity and retained material independently. Review which
profile a draft used. Review of future recommendations belongs to B-033.

- [x] Review legacy and partial profiles without changes. Edit or clear
  preferences in a new copy while preserving untouched fields and answers.
- [x] Revisit optional stages without losing access or changing draft behavior.
- [x] Remove selected discovery entries in a new copy independently of
  profiles and exports. Explain which earlier copies still retain them.
- [x] Delete only a confirmed profile or collection. Protect other files
  during cancellation, interruption, invalid input and filesystem failures.
- [x] Record the selected profile or its absence for every new draft.
  Review old references after a profile changes or is deleted and distinguish
  older drafts with no reference.
- [x] Preserve all six baseline exports byte for byte. A failed third
  write leaves no partial draft.
- [x] Verify the offline README walkthrough, security review of deletion
  and references, tests, lint, formatting and full validation.

On 2026-12-15 all 63 tests, Ruff checks, the 18-command offline walkthrough,
file-access audit and six export comparisons passed. See the
[verification results](plans/B-010-identity-management.md#progress).

## B-011 Transcript and raw media import

**State:** Done

[Approved revision 1](plans/B-011-transcript-and-raw-media-import.md)

Accept TXT, SRT and VTT with their original timing where present. Add local
video, photos and screenshots as selectable project sources. Preview what
was accepted, flag unreadable files and preserve originals. Let creators
select files and metadata for identity discovery separately from using
them in a single project.

- [x] Preview UTF-8 TXT, SRT and VTT offline. Preserve cue text and exact
  start and end times. Leave untimed notes untimed.
- [x] Select local video, photos and screenshots alongside text. Identify
  unsupported or unreadable files and keep all originals unchanged.
- [x] Choose project use and optional identity discovery independently for
  each source and creator-entered metadata field. Default to project only.
- [x] Confirm a private local source list and reopen it for review. Protect
  existing files, handle cancellation and avoid partial saves.
- [x] Verify isolation from profiles, discovery collections and drafting.
  Demonstrate the README workflow offline and pass full local validation.

On 2026-12-16 all 81 tests, both Ruff checks, the offline walkthrough,
file-access audit and nine baseline comparisons passed. See the
[verification results](plans/B-011-transcript-and-raw-media-import.md#final-verification-and-security-review).

## B-012 Content analysis across sources

**State:** Done

Transcribe video speech, sample relevant frames and extract visible text
and topics from images and notes. Link each proposed fact to a time range,
image or passage. Flag disagreements for the creator. Identify recurring
patterns across selected sources for B-033, keeping single observations
and repeated evidence distinct.

[Approved revision 1](plans/B-012-content-analysis-across-sources.md)

- [x] Analyze selected notes, captions and metadata offline without media
  tools. Trace each observation to its passage, original time range or field.
- [x] Verify resupplied media against B-011 fingerprints. Use real local
  speech recognition, frame sampling and image text recognition. Link
  results to the original clip time or image region and expose gaps.
- [x] Show conflicting evidence side by side. Allow a creator to select,
  correct or leave a finding unresolved in a new local report. Preserve
  both observations, earlier reports and original files.
- [x] Separate project evidence from opt-in discovery. Distinguish repeated
  mentions in one source from recurrence across distinct selected sources.
  Leave recommendations, profiles, stages and drafts unchanged.
- [x] Verify an offline mixed-media walkthrough on synthetic inputs, denied
  access and tool failures, private saves and all nine baseline draft files.
  Run full validation and a separate media security review.

Local verification on 2026-12-16 passed 103 tests, both Ruff checks, the
[offline walkthrough](B-012-media-walkthrough.md), the separate access
audit and all nine baseline comparisons. See the [results](plans/B-012-content-analysis-across-sources.md#progress).

## B-013 Chapter creation

**State:** Done

[Approved revision 1](plans/B-013-chapter-creation.md)

Group related segments into editable chapters using verified source times.
With untimed material, offer an outline and request timing before export
of chapters.

- [x] Group adjacent material from one timestamped transcript or one
  B-012 project timeline. Trace each group to its source. Preserve
  untimed material as an outline without inventing times.
- [x] Rename, split, merge and retime chapters. Save incomplete outlines
  and reviewed edits as separate local copies that can be reopened.
- [x] Let creators confirm estimated times or enter their own. Export a
  plain-text timestamp list only after timing confirmation and validation.
- [x] Verify offline behavior, failure paths and unchanged source files,
  profiles and existing drafts.

Both offline walkthroughs, access checks, nine baseline comparisons,
129 tests and both Ruff checks passed on 2026-12-27. See the
[verification results](plans/B-013-chapter-creation.md#progress).

## B-014 Per-video creative brief and metadata

**State:** Done

[Approved revision 1](plans/B-014-per-video-creative-brief-and-metadata.md)

Combine the video's goals, audience override, keywords and call to action
with selected metadata such as a working title, duration and existing tags.
Let the creator correct conflicts without changing the reusable profile.

- [x] Create and reopen a separate offline brief with any subset of the
  seven fields above. Save edits to a new file and preserve prior versions.
- [x] Optionally compare a profile audience, eligible B-011 title and tags
  and selected B-012 project evidence. Show origins and exclude discovery-only
  material. Reject mismatched project inputs.
- [x] Show competing values together. Let the creator select, correct or
  leave each unresolved. Preserve decisions and flag open questions on review.
- [x] Optionally check B-013 chapters against a creator-entered duration.
  Allow incomplete saves, explain timing issues and preserve all inputs,
  creator stage, profile and existing draft output.

Both offline walkthroughs, access checks, nine baseline comparisons,
141 tests and both Ruff checks passed on 2026-12-27. See the
[verification results](plans/B-014-per-video-creative-brief-and-metadata.md#progress).

## B-015 Generation evaluation framework

**State:** Done

[Approved revision 1](plans/B-015-generation-evaluation-framework.md)

Compare time to a usable draft, repeated setup, factual errors and voice
fit against a general chat workflow on the same synthetic projects. Include
mixed media, conflicting evidence and projects without timestamps.

- [x] Provide three paired synthetic cases with common inputs, creator
  preferences, output requirements and reference checks for both workflows.
  Cover timed mixed media, untimed material and conflicting evidence.
- [x] Record manual first and repeat runs in an offline log. Alternate
  workflow order and capture time, repeated setup, transfers, corrections,
  costs and abandoned attempts.
- [x] Prepare unlabeled drafts for blind human review. Record factual
  support, timing accuracy, voice fit and required edits before revealing
  workflow identities.
- [x] Produce a local CLI scorecard by case and visit. Verify calculations,
  missing data and failure handling with clearly labeled synthetic trials.
  Reserve comparative claims for a later human study.

On 2026-12-28 both validator modes, 150 tests, both Ruff checks, the
synthetic walkthrough, access audit and nine baseline comparisons passed.
See the [verification results](plans/B-015-generation-evaluation-framework.md#progress).

## B-016 AI provider integration

**State:** Done

[Approved revision 1](plans/B-016-ai-provider-integration.md)

Let creators inspect and opt into sending selected material to a provider.
Keep local drafting available when disabled or unavailable. Test refusal,
timeouts and malformed replies without disclosing source content in logs.

- [x] Offer one optional OpenAI connection, off by default. Keep the
  existing offline draft workflow usable without credentials or a network.
- [x] Let creators select confirmed B-014 fields and B-012 project text
  excerpts. Preview the exact request content and destination, and require
  fresh approval for each send. Cancellation sends nothing.
- [x] Display a short validated summary locally. Preserve source files,
  profiles and drafts. Leave personalized metadata generation to B-017.
- [x] Verify requests, refusal, timeout, malformed replies and private
  error handling with offline simulations and a separate security review.
  Require separate owner approval before any live synthetic test.

On 2026-12-28 all 167 tests, both Ruff checks, the offline walkthrough,
security review and nine draft comparisons passed. Live testing was
**not run**. See the [review evidence](plans/B-016-ai-provider-integration.md#progress).

## B-017 Personalized metadata generation

**State:** Idea

Generate titles, descriptions and supported chapters from selected video,
image, text and metadata evidence, the brief and the creator profile. Let
the reviewer trace factual claims to their sources. Use only declared or
confirmed preferences, even when a suggested niche has strong evidence.

## B-018 Multiple creative variations

**State:** Idea

Offer distinct editorial angles on the same material. Preserve factual
claims, constraints and source references across alternatives.

## B-019 Generation quality checks

**State:** Idea

Highlight unsupported claims, prohibited wording and mismatches between
copy, images, transcript and metadata. Show the evidence behind each warning.

## B-020 Local web application

**State:** Idea

Run an end-to-end draft locally from a browser without terminal commands
during the creator workflow. Reuse the validated application logic.

## B-021 Creator profile dashboard

**State:** Idea

Let creators manage profiles and writing samples visually and preview how
a preference changes the same example before saving. Offer the B-008
starting points, a change-stage control and a review of the evidence
behind each B-033 suggestion.

## B-022 Generation workspace

**State:** Idea

Combine video, pictures, pasted text, transcripts and metadata in one
project. Let creators include or exclude each source, review extracted
evidence, choose a profile and generate a draft.

## B-023 Review and editing

**State:** Idea

Compare variations with their source material, edit copy and regenerate a
selected field without losing approved edits elsewhere.

## B-024 Project history and export

**State:** Idea

Reopen a saved project, restore an earlier draft and export reviewed
metadata. Preserve the original inputs and earlier versions.

## B-025 YouTube account authorization

**State:** Idea

Connect a test account with explicit consent and minimum permissions.
Verify access denial, revocation and disconnect before importing data.

## B-026 Historical content import

**State:** Idea

Import selected, authorized channel metadata for review. Keep source
references and require approval before adding examples to a profile.

## B-027 Video selection

**State:** Idea

Select an authorized video and preview its existing metadata in a local
workspace without changing the channel.

## B-028 Approved metadata publishing

**State:** Idea

Show the target video and exact field changes. Apply only an explicitly
approved update in a test environment and verify it. Cancellation must
leave the remote record untouched.

## B-029 Feedback collection

**State:** Idea

With consent, record which suggestions a creator accepted, rejected or
edited. Support opting out and removing recorded feedback.

## B-030 Identity refinement

**State:** Idea

Propose profile changes with supporting feedback. Let the creator accept
or reject each change and keep the active profile unchanged until approval.
Treat a suggested stage change as a separate choice. A change of topic
alone must never move a creator to another stage.

## B-031 Performance insights

**State:** Idea

Compare authorized performance observations with the corresponding
metadata versions. Show time windows, missing data and other possible
explanations for differences.

## B-032 Adaptive recommendations

**State:** Idea

Suggest a future creative experiment using reviewed feedback and available
performance evidence. Explain uncertainty and leave the decision to the creator.

## B-033 Identity discovery and niche recommendations

**State:** Done

[Approved revision 1](plans/B-033-identity-discovery-and-niche-recommendations.md)

Help creators explore several possible directions offline. Use only
selected onboarding answers, discovery entries and B-012 discovery
reports. Writing-style samples can inform voice suggestions only.
Someone with no published work can start with interests and ideas alone.

- [x] Suggest possible niches, audiences and voice traits. Explain each
  with a specific answer, passage, image or video moment. Distinguish
  recurring patterns from guesses. With too little evidence, offer a
  follow-up question or an experiment instead of assigning a niche.
- [x] Show conflicting evidence and let the creator explore multiple
  directions. Accept, refine or reject each suggestion independently.
  Save decisions in a separate local report only. Profile changes remain
  manual. Reviewing or accepting suggestions never changes a draft.
- [x] Excluding a source removes it from future analysis. Reassess affected
  suggestions and preserve the creator's own decisions.
- [x] Test unpublished ideas, mixed-media examples and an established
  creator exploring a new topic. No stage change happens automatically.

On 2026-12-27 both validator modes passed with 114 tests and both Ruff
checks. The offline walkthrough, access audit and nine baseline comparisons
passed. See [verification results](plans/B-033-identity-discovery-and-niche-recommendations.md#progress).

## B-034 Video trimming assistance

**State:** Idea

Help creators decide what to cut from a rough video. Explore reviewing
time ranges for pauses, repeated takes and false starts with enough context
to judge each cut. Keep the creator in control and preserve original footage.
