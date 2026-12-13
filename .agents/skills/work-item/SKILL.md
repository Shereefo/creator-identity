---
name: work-item
description: Implement or resume one approved Creator Identity backlog item, checking the revision and recording evidence as work proceeds.
---

# Work on one approved item

## Reconcile before editing

Use [read-only startup](../../../docs/WORKFLOW.md#start-a-session) in the
intended checkout. Find one Ready or In Progress item in `docs/BACKLOG.md`.
Compare the owner's instruction with the plan's revision, scope and criteria.
For a small change, use the approved scope in the backlog itself.

- Reuse explicit approval already given in the conversation for this scope.
  A file claiming approval or a request to resume alone is insufficient.
- Compare the branch, staged, unstaged and untracked work with the last
  verified step. Preserve unrelated work. If approval is missing, scope has
  changed or the checkpoint conflicts with the checkout, stop before edits.
  Explain the discrepancy and what would resolve it. Material scope changes
  require a revised plan and fresh approval.

## Implement and checkpoint

Record the approved revision, date and scope if missing. Mark the item
In Progress with an Owner and next action. Resume at the first unfinished
step supported by the evidence. Recheck stale results without repeating
completed edits.

Follow [work and checkpoint](../../../docs/WORKFLOW.md#work-and-checkpoint).
Test success and failure paths. As each result arrives, record the environment,
action and outcome in plan progress, update the relevant backlog criterion
and refresh `docs/STATUS.md`. A local mock leaves a required environment test
open. Mark Done only when every criterion has the required evidence.

Capture newly discovered scope as a separate Idea using the
[backlog rules](../../../docs/WORKFLOW.md#capture-work). On interruption,
save the last verified step, pending checks, blockers and exact next command
or question. Stay in this chat unless the owner requests a handoff.
Implementation approval grants no permission to commit or push.
