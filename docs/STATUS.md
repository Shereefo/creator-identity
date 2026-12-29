# Creator Identity status

Updated 2026-12-28

## Current objective

[B-016 revision 1](plans/B-016-ai-provider-integration.md) is Done locally.
Review B-016 for commit approval. Live testing requires separate approval.
See the [roadmap](ROADMAP.md) for product direction.

## Current work

- B-016 passed 167 tests, both Ruff checks, offline security checks and
  nine draft comparisons. Live verification was **not run**. B-017 is next.

- B-015 passed 150 tests, both Ruff checks, the synthetic walkthrough,
  access checks and nine draft comparisons. B-015 was published at 9946afe.
- B-014 passed 141 tests, both Ruff checks, both offline walkthroughs,
  the access audit and nine baseline comparisons. B-014 was published at 439636c.
- B-013 passed 129 tests, both Ruff checks, both offline walkthroughs,
  the access audit and nine baseline comparisons. B-013 was published at ff186ae.
- B-033 was published and verified at 350eedb.
- B-033 passed 114 tests, both Ruff checks, the offline walkthrough,
  access audit and nine unchanged baseline files.
- B-012 was published at 38f56a7 and SECURITY.md at 50bf7de.
- B-012 passed 103 tests, both Ruff checks, a network-blocked media
  walkthrough, a separate file and process audit and nine unchanged
  draft files. The optional tools and model stay outside Git.
- [B-011](plans/B-011-transcript-and-raw-media-import.md) was published and
  verified on `main` at `87e4f04`. All 81 tests, both Ruff checks, the offline
  walkthrough, file-access audit and nine baseline comparisons passed.
- [B-010](plans/B-010-identity-management.md) was published and verified
  on `main` at `777c76a`. All 63 tests, both Ruff checks, the 18-command
  offline walkthrough, file-access audit and six export comparisons passed.
- [B-009](plans/B-009-creator-writing-samples-and-discovery-inputs.md) was
  published on `main` at `7395000` and verified on GitHub. All 53 tests,
  both Ruff checks, the offline walkthrough and baseline comparison passed.
- B-008 was published at `ed19801`. All 46 tests and Ruff passed.
- B-007 was published at `ca44ad7`. All 40 tests and Ruff passed.
- B-017 through B-032 and B-034 are Ideas in the [backlog](BACKLOG.md).
- [B-006](plans/B-006-creator-profiles.md) is Done and was published on
  `main` at `488a0d0`. Both synthetic profiles, baseline compatibility,
  failure handling, the README examples, all 33 tests and Ruff checks passed.
- [B-005](plans/B-005-offline-creator-cli.md) is Done and was published on
  `main` at `bffa575`. The offline example, clean setup, 13 application tests,
  15 workflow tests and Ruff checks passed.
- [B-001](BACKLOG.md#b-001-bootstrap-the-workflow) is Done locally. Skill validation
  passed, as did both bootstrap rehearsals. Fresh-chat discovery is unverified.
- B-001 was published on `main` at `e62a817`.
- [B-002](plans/B-002-validate-project-state.md) is Done at `d63f9f0`.
  The tracking checks and isolated workflow tests passed.
- [B-003](plans/B-003-port-startup-backlog-and-planning.md) is Done and was
  published on `main` at `0210576`. All three rehearsals and full validation passed.
- [B-004](plans/B-004-port-work-and-wrap.md) was published at `693a3e3`
  and its recovery evidence at `e4a0b83`. The second chat resumed the
  original fixture at the preview and preserved all 83 files. The separate
  fixture environment and live skill invocation remain unverified.

## Available now

- [Preview selected text](../README.md#preview-a-summary-request) offline.
  Optional OpenAI summaries require confirmation for every send.

- [Evaluate synthetic trials](B-015-evaluation.md) with manual logs,
  blind review packets and a paired scorecard. No real study has run.

- [Prepare a video brief](../README.md#prepare-a-video-brief), compare
  evidence and check chapter timing without changing drafts or profiles.

- [Create and edit chapters](../README.md#create-and-edit-chapters) from
  one transcript or project source. Save untimed outlines and export
  reviewed timestamps without modifying drafts.
- [Analyze selected sources](../README.md#analyze-and-review-evidence) for a
  project or opt-in discovery. Review evidence, mark disagreements and save
  decisions in new copies. English speech and OCR use [optional local tools](B-012-media-walkthrough.md).
- [Import project sources](../README.md#import-project-sources) from TXT,
  SRT and VTT. Reference local video and images without analyzing them.
  Choose discovery separately for each file and metadata field.
- [Manage local profiles](../README.md#review-and-edit-a-profile),
  [check a draft's profile](../README.md#check-which-profile-a-draft-used)
  and [remove retained material](../README.md#remove-retained-material).
  Keep the local profile reference private when sharing exports.
- [Collect ideas and writing samples](../README.md#collect-ideas-and-writing-samples)
  separately from your profile.
- [Explore possible directions](../README.md#explore-possible-directions),
  review evidence and reassess after exclusions. Decisions stay in
  private reports. Profile editing remains manual.
- [Create a profile](../README.md#create-a-profile-with-guided-questions) with optional stage selection.
- [Draft offline](../README.md#personalize-a-draft) from timestamped JSON
  with an optional local profile.
- Request `$bootstrap-project` for a setup survey. To preview, specify read-only.
  Fallback instructions live in the [bootstrap skill](../.agents/skills/bootstrap-project/SKILL.md).
- Use `$start-session` for a read-only briefing. Explicitly request `$add-backlog`
  to capture one item or `$plan-item` to prepare a revision for approval.
  See the [prompts and file links](WORKFLOW.md) for use outside the project.
- Use `$work-item` to implement or resume an approved revision and `$wrap-session`
  to prepare a review. Stay in this chat unless you want a [handoff](WORKFLOW.md#optional-handoff).
- Run `bash tools/validate.sh --read-only` at startup. After the
  [locked setup](../README.md#setup), run `bash tools/validate.sh` at wrap.
  CI and external integrations remain outside the demo.
