# Creator Identity status

Updated 2026-12-12

## Current objective

Establish the local development workflow before the offline creator CLI.
Local validation is available for startup and wrap.

## Current work

- [B-001](BACKLOG.md#b-001-bootstrap-the-workflow) is Done locally. Skill validation
  passed, as did both bootstrap rehearsals. Fresh-chat discovery is unverified.
- B-001 was published on `main` at `e62a817`.
- [B-002](plans/B-002-validate-project-state.md) is Done locally. The tracking
  checks and isolated workflow tests passed. Review any uncommitted changes.
- [B-003](BACKLOG.md#b-003-port-startup-backlog-and-planning) is Ready for
  planning after B-002 review.

## Available now

- Request `$bootstrap-project` for a setup survey. To preview, specify read-only.
  Fallback instructions live in the [bootstrap skill](../.agents/skills/bootstrap-project/SKILL.md).
- Use [workflow instructions](WORKFLOW.md) in plain language for the other operations.
- Run `bash tools/validate.sh --read-only` at startup and `bash tools/validate.sh`
  at wrap. The tests cover workflow behavior. Application code and CI are planned.
