# Creator Identity status

Updated 2026-12-13

## Current objective

Review optional creator profiles for the offline drafting CLI.
The [README](../README.md#personalize-a-draft) compares both profiles.

## Current work

- [B-006](plans/B-006-creator-profiles.md) is Done locally.
  Both profiles, baseline compatibility, failure handling, the README
  examples, all 33 tests and Ruff checks passed. Next, review for commit.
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
  and remains In Progress with Creator.
  Same-chat recovery, scope tracking, wrap and publication rehearsals passed,
  as did full validation with 15 workflow tests.
  Next, verify checkpoint recovery in a second chat at an owner-requested
  handoff. This is the remaining acceptance test. Live invocation of the new
  skills remains unverified.

## Available now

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
