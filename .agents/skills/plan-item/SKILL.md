---
name: plan-item
description: Draft or revise a plan for one Ready Creator Identity backlog ID and stop for owner approval before implementation.
---

# Plan one Ready item

Follow the [planning workflow](../../../docs/WORKFLOW.md#plan-one-item-and-stop)
from the intended checkout. Match one exact `B-XXX` heading in `docs/BACKLOG.md`.
Check for duplicate IDs, including in the archive. For a missing or ambiguous
target, ask for one valid ID or resolution of the conflict. For an Idea, request
bounded scope and testable criteria. For active or completed work, point to the
checkpoint or evidence. Stop without edits unless the target is uniquely Ready.

Inspect the relevant code, tests, decisions and existing plans, including
untracked files. Use the [read-only Git commands](../../../docs/WORKFLOW.md#start-a-session).
Follow backlog links and search `docs/plans/` by ID. Resolve conflicting plans
or missing referenced work with the owner before writing.

Use one `docs/plans/B-XXX-short-name.md` file. Follow the
[B-002 example](../../../docs/plans/B-002-validate-project-state.md) and include
enough detail for another reader to resume from the file alone.

- **Scope and revision** starts at revision 1. Give the item, outcome, exclusions,
  affected paths, relevant decisions and risks.
- **Approval** starts as **Awaiting approval** for this revision.
- **Steps and evidence required** maps each backlog criterion to implementation
  steps, success and failure tests, the required environment and expected results.
- **Progress** separates verified facts from pending checks and blockers. Give
  the next action, including the revision requiring owner approval.

Reuse the existing path and revision unchanged on an identical request. For
changed scope, append a numbered revision in the same file, keeping earlier
scope, approvals and progress intact. Require fresh approval. Recheck the item
and plan before saving to avoid overwriting concurrent work.

Present the path, revision, scope, checks and approval status. Stop for explicit
owner approval. A file alone cannot authorize implementation. Leave the backlog,
other tracking files, code and Git index untouched. Do not commit or push.
