# Creator Identity status

Updated 2026-12-12

## Current objective

Establish the local development workflow before the offline creator CLI.
The owner approved the migration design and B-001 bootstrap scope. Commit and
publication decisions are separate.

## Current work

- [B-001](BACKLOG.md#b-001-bootstrap-the-workflow) is Done locally. Skill validation
  passed, as did both bootstrap rehearsals. Fresh-chat discovery is unverified.
- Check Git first. If the initial eight files are uncommitted, review them for
  commit approval.
- [B-002](BACKLOG.md#b-002-validate-project-state) is Ready for planning.
  Implementation requires approval of its plan.

## Available now

- Request `$bootstrap-project` for a setup survey. To preview, specify read-only.
  Fallback instructions live in the [bootstrap skill](../.agents/skills/bootstrap-project/SKILL.md).
- Use [workflow instructions](WORKFLOW.md) in plain language for the other operations.
- Project validation is pending B-002. The application, tests, Ruff configuration
  and CI are planned. There is no application test result yet.
