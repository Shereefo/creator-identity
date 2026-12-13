# Working on Creator Identity

Use one backlog item per change. Stay in the current chat by default, from
planning through review and publication. After wrap, continue here with the
next request or [choose a handoff](#optional-handoff). The [current snapshot](STATUS.md)
lists the available skills and checks.

| Skill instructions | Example prompt |
| --- | --- |
| [Start a session](../.agents/skills/start-session/SKILL.md) | `$start-session What needs attention first?` |
| [Capture work](../.agents/skills/add-backlog/SKILL.md) | `$add-backlog Explore shorter descriptions for mobile viewers.` |
| [Plan an item](../.agents/skills/plan-item/SKILL.md) | `$plan-item Plan B-005 for review.` |
| [Work on an item](../.agents/skills/work-item/SKILL.md) | `$work-item Resume B-004 revision 1.` |
| [Wrap a session](../.agents/skills/wrap-session/SKILL.md) | `$wrap-session Prepare B-004 for review.` |

Invoke the four writing skills explicitly. Outside the project or if discovery
fails, give the checkout path and ask Codex to read `AGENTS.md` and follow the
linked `SKILL.md` there with the same request.

## Start a session

Read [status](STATUS.md), the active [backlog](BACKLOG.md), the last entry in
the [session log](SESSION_LOG.md) and the relevant plan, if any. Use
`git --no-optional-locks status --short --branch --untracked-files=all` to see
the branch, staged and unstaged changes and untracked files without refreshing
the index. To inspect a patch, use `git -c diff.autoRefreshIndex=false diff`
with `--cached` for staged changes. A plain diff can refresh the index even
with optional locks disabled. Use status for the file list. With index refresh
disabled, `diff --name-only` can include unchanged files in a copied checkout.
Preserve unrelated work. Run
`bash tools/validate.sh --read-only` and recommend one next step. Leave files
untouched during startup. Search narrowly before loading large files.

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
approval. Confirm the item and revision against the owner's instruction. Reuse
explicit approval already given in this conversation for the unchanged scope.
A file claiming approval alone cannot grant permission.

## Work and checkpoint

Reconcile the plan and checkpoint with current files. Resolve missing approval,
changed scope or conflicting work before editing. Mark the item In Progress
with an Owner and next action. Perform one approved slice. Test both success
and failure paths. For security work, include a separate review of identity,
resources, denied operations, sensitive data and any external effects.

Update the criterion, plan progress and [status](STATUS.md) as work is verified.
Record the environment, action and observed result. A passing mock is local
evidence. Leave a test-tenant criterion open until that test actually passes.
For an interruption, save the last verified step and next command or question.
On recovery, reconcile the working tree with that checkpoint. Capture new work
as an Idea. Material changes to approved scope require a revised plan and approval.

## Validate the checkout

Run from the repository root with Bash, Git and Python 3.9 or newer. Startup
and workflow tests use the standard library. For full validation, follow the
[Python 3.12 setup](../README.md#setup) once to install the locked CLI and
Ruff dependencies in `.venv`. All checks then run offline. Read-only validation
still works without `.venv`.

| Command | Use |
| --- | --- |
| `bash tools/validate.sh --read-only` | Check the tracking documents and local decision history. Skip project scripts. |
| `bash tools/validate.sh` | Also run workflow tests, CLI tests, lint and formatting checks. |
| `bash tools/validate.sh --base HEAD~1` | Compare the working copy with the previous commit when it exists. Combine with `--read-only` to skip scripts. |
| `bash tools/validate.sh --help` | Show options and exit codes. |

By default the validator compares the current decision file with `HEAD`.
To review committed changes, use `--base` with a known earlier local commit.
The recorded bytes must be an exact prefix of the file. Start additions with
a new `## D-XXX` heading. An unavailable baseline leaves the check incomplete.

Use level-two headings such as `## B-012 Draft export` for active and archived
items. Give each item one state line such as `**State:** Ready`. Use
`**Owner:** Creator` for active work and `- [ ]` or `- [x]` for criteria.
Fenced examples are ignored. Verify the supporting evidence during review.
Status snapshots over 100 lines warn and those over 150 fail.

Full validation runs `tools/checks.d/*.sh` through Bash in filename order from
the repository root. Review scripts before running them. A project check should
explain any failure or unavailable tool. Return 0 for success, 1 for a failed
check or 2 for incomplete verification. The runner preserves failures across
checks and gives incomplete results precedence. Invalid arguments also return 2.
Avoid early-exiting pipelines under `pipefail` and handle empty matches separately
from command errors.

## Wrap a session

Run full validation, update the snapshot and append a brief dated session entry.
Report failures and any checks that could not run. Keep the snapshot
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
explicit authorization.

## Optional handoff

Only switch chats at the owner's request, for example when changing objectives,
seeking independent review or testing recovery. Save the item, revision, last
verified result, outstanding checks and next command or question in the plan
or backlog. Keep the snapshot current. Use the same checkout so uncommitted
work remains available.

In the new chat, start read-only. Confirm the checkout, item and approved
revision against the owner's instruction, then reconcile the diff with the
checkpoint. Continue at the first unfinished step. Each commit and each push
still requires its own approval.
