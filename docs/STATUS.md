# Creator Identity status

Updated 2026-12-15

## Current objective

[B-010 revision 1](plans/B-010-identity-management.md) is complete.
B-011 is the next product Idea. Scope and approval are still pending.
See the [roadmap](ROADMAP.md) for product direction.

## Current work

- B-010 is Done locally. The 18-command offline walkthrough, file-access
  audit, all six export comparisons, 63 tests and both Ruff checks passed.
- [B-009](plans/B-009-creator-writing-samples-and-discovery-inputs.md) was
  published on `main` at `7395000` and verified on GitHub. All 53 tests,
  both Ruff checks, the offline walkthrough and baseline comparison passed.
- B-008 was published at `ed19801`. All 46 tests and Ruff passed.
- B-007 was published at `ca44ad7`. All 40 tests and Ruff passed.
- B-011 through B-033 are Ideas in the [backlog](BACKLOG.md).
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
  and its recovery evidence at `e4a0b83`. The second chat resumed the original fixture at the preview
  and preserved all 83 files. The separate fixture environment remains
  unverified. Live invocation of both writing skills remains unverified.

## Available now

- [Manage local profiles](../README.md#review-and-edit-a-profile),
  [check a draft's profile](../README.md#check-which-profile-a-draft-used)
  and [remove retained material](../README.md#remove-retained-material).
  Keep the local profile reference private when sharing exports.
- [Collect ideas and writing samples](../README.md#collect-ideas-and-writing-samples)
  separately from your profile. Recommendations remain planned under B-033.
- [Create a profile](../README.md#create-a-profile-with-guided-questions) with optional stage selection.
- [Draft offline](../README.md#personalize-a-draft) from timestamped JSON
  with an optional local profile. Raw media import is planned.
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
