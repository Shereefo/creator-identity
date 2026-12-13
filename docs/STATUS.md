# Creator Identity status

Updated 2026-12-12

## Current objective

Establish the local development workflow before the offline creator CLI.
Local validation is available for startup and wrap.

## Current work

- [B-001](BACKLOG.md#b-001-bootstrap-the-workflow) is Done locally. Skill validation
  passed, as did both bootstrap rehearsals. Fresh-chat discovery is unverified.
- B-001 was published on `main` at `e62a817`.
- [B-002](plans/B-002-validate-project-state.md) is Done at `d63f9f0`.
  The tracking checks and isolated workflow tests passed.
- [B-003](plans/B-003-port-startup-backlog-and-planning.md) is Done locally.
  All three rehearsals and full validation passed. Live skill discovery and
  enforcement of explicit invocation remain unverified. Review the unstaged
  changes before any commit. B-004 is next for planning after review.

## Available now

- Request `$bootstrap-project` for a setup survey. To preview, specify read-only.
  Fallback instructions live in the [bootstrap skill](../.agents/skills/bootstrap-project/SKILL.md).
- Use `$start-session` for a read-only briefing. Explicitly request `$add-backlog`
  to capture one item or `$plan-item` to prepare a revision for approval.
  See the [prompts and file links](WORKFLOW.md) for use outside the project.
- Follow [work and wrap instructions](WORKFLOW.md#work-and-checkpoint) directly
  until B-004 adds those skills.
- Run `bash tools/validate.sh --read-only` at startup and `bash tools/validate.sh`
  at wrap. The tests cover workflow behavior. Application code and CI are planned.
