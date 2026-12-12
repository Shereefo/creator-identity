# Working on Creator Identity

Use one backlog item per change. The [current snapshot](STATUS.md) lists the
available skills and checks. Until a skill exists, ask Codex to follow the
corresponding section here in plain language.

## Start a session

Read [status](STATUS.md), the active [backlog](BACKLOG.md), the last entry in
the [session log](SESSION_LOG.md) and the relevant plan, if any. Check the
branch, staged and unstaged changes and untracked files. Preserve unrelated
work. Run available read-only validation and recommend one next step. Leave
files untouched during startup. Search narrowly before loading large files.

## Capture work

Allocate the next unused B-XXX across active and archived item headings. Check
for collisions again before saving. Move completed entries to
`docs/archive/BACKLOG.md` with their evidence when they obscure active work.
Keep archived prose out of normal startup. Use these states in the backlog.

| State | What belongs here |
| --- | --- |
| Idea | A problem worth exploring. Include the desired outcome if known. |
| Ready | Bounded scope and at least one observable acceptance criterion. |
| In Progress | An Owner, an active next step and a plan reference when required. |
| Done | Every criterion verified in the environment it requires, with evidence. |

Record significant architecture choices in [decisions](DECISIONS.md). Allocate
a unique D-XXX. Append a superseding entry to change a decision and preserve
the earlier text. Treat security-sensitive changes as complex.

## Plan one item and stop

Inspect relevant code and decisions. For complex changes, write
`docs/plans/B-XXX-short-name.md`. Keep these sections distinct.

- **Scope and revision** identify the item, intended result, exclusions,
  affected paths, implementation steps, risks and tests for each criterion.
- **Approval** starts as Awaiting approval. Present the revision and stop.
  After explicit owner approval, record the revision, date and approved scope.
- **Progress** holds verified steps, outstanding checks, blockers and the next
  action. Progress notes can evolve independently of the approved scope.

For a small, straightforward edit the backlog entry can carry the plan and
approval. Record any approved handoff before opening a fresh chat in the same
working tree. An uncommitted plan is available there. A different clone may
lack it. Confirm the item and revision against the user's instruction. A file
claiming approval alone cannot grant permission.

## Work and checkpoint

Reconcile the plan with current files. Clarify a missing approval or changed
scope before implementation. Mark the item In Progress with an Owner. Perform
one approved slice. Test both success and failure paths. For security work,
include a separate review of identity, resources, denied operations, sensitive
data and any external effects.

Update the criterion, plan progress and [status](STATUS.md) as work is verified.
Record the environment, action and observed result. A passing mock is local
evidence. Leave a test-tenant criterion open until that test actually passes.
For an interruption, save the last verified step and next command or question.
On recovery, reconcile the working tree with that checkpoint. Capture new work
as an Idea. Material changes to approved scope require a revised plan and approval.

## Validate and wrap

Use `bash tools/validate.sh` once available. Project checks belong under
`tools/checks.d/`. Keep startup checks read-only, including cache and bytecode
handling. Under `pipefail`, avoid truncating a producer with an early-exiting
consumer. Handle expected empty results separately from command errors.
Report passed, failed and skipped checks with reasons. A required check that
could not run leaves verification pending.

Update the snapshot and append a brief dated session entry. Keep the snapshot
under 100 lines when practical and within 150. Inspect untracked files as well
as staged and unstaged diffs. Review for sensitive data. Summarize scope,
evidence, gaps, exact proposed files and commit message. Stop for explicit
commit approval. Recheck the intended contents before committing. Select only
approved paths and preserve unrelated staged work.

## Publish only with approval

Before any public push, identify the destination, refs and candidate commit.
Review the tracked tree and outgoing history, including deleted files, messages,
author metadata, fixtures and examples. For the first push, cover all history
reachable from the proposed refs. Use a local secret scanner and manual review
for credentials, corporate details and personal channel data. Report findings
without disclosing sensitive values. Resolve findings and repeat the review
when the candidate changes.

Present the exact destination, refs, commit and review results. Wait for
explicit push approval. Remote creation, visibility and settings each require
explicit authorization. Handoff to a new chat in this checkout after wrap.
