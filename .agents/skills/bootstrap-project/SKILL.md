---
name: bootstrap-project
description: Survey, initialize or repair the local Creator Identity Markdown workflow when the user requests project bootstrap. Supports read-only previews and safe reruns.
---

# Bootstrap the project

## Survey first

1. Confirm the intended checkout from the user's request, current directory and Git root.
   Check the branch, staged, unstaged and untracked paths, including a repository with
   no commits. Treat a missing Git root as a setup choice. Inspect existing instructions,
   tracking files, manifests and check entry points read-only. Avoid secret files.
2. Inventory `AGENTS.md` and the five files under `docs/` listed below. Classify each as
   **create**, **reuse** or **conflict**. Reuse compatible files with their current
   content, including prior sessions, active work and local customizations. A dangling
   symlink, path outside the checkout, incompatible file type, conflicting instruction
   or unexpected local edit to a proposed replacement needs review. Check parent paths too.
3. Present the inventory and any unresolved setup questions in one batch. Ask only for
   missing information that affects setup, such as scope, the initial objective or a
   choice between conflicting check commands. In preview mode, stop here. If everything
   is reusable, report a clean rerun and finish without edits, timestamps or log entries.

## Apply the agreed setup

Use the user's approved scope. For conflicts show the proposed change and obtain
specific approval before replacing existing content. Recheck paths before writing.
Preserve concurrent edits. If interrupted, resurvey and create only missing approved
files on the next run. Never infer completion or approval from an existing filename.

- `AGENTS.md` gives brief project facts, startup reads, checks, data restrictions and Git approvals.
- `docs/WORKFLOW.md` describes the lifecycle, handoff, item fields and approval boundaries.
- `docs/STATUS.md` records the objective, current item and owner if active, evidence, blockers and next action.
- `docs/BACKLOG.md` lists active B-XXX items with state and testable criteria for Ready work.
- `docs/DECISIONS.md` holds append-only D-XXX decisions with rationale and tradeoffs.
- `docs/SESSION_LOG.md` holds short dated entries for material work, verification and handoff.

Prefer recovery from a reviewed local Git version for a missing tracked file. Treat a
tracked deletion as a conflict. For new files, use existing conventions and confirmed
project facts. Check active and archived identifiers before allocating IDs. If an
authoritative history is missing, report the gap instead of inventing prior entries.

Document the test and lint commands the checkout actually supports. Route approved
project checks through `tools/checks.d/` and `bash tools/validate.sh` when available.
Report gaps explicitly. Keep application code, additional skills and new tooling
outside the bootstrap unless separately requested.

## Verify and hand off

Compare the final inventory and Git state against the survey. Verify local links,
unique IDs, owners, criteria and preserved files. Run available approved checks.
Report created, reused and unresolved paths, check results and one next action.
Leave commit and publication for separate explicit instructions.
