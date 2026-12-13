# B-003 · Port startup, backlog and planning

## Scope and revision

Revision 1 implements the [three B-003 criteria](../BACKLOG.md#b-003-port-startup-backlog-and-planning)
with repository skills under `.agents/skills/`. Follow [D-001](../DECISIONS.md#d-001-keep-workflow-state-in-the-checkout)
and the [workflow](../WORKFLOW.md). Reuse the B-002 validator and existing Markdown
formats. Keep work and wrap skills in B-004.

## Approval

The owner approved revision 1 on 2026-12-12 for local implementation and
verification of start-session, add-backlog and plan-item in a fresh project
chat. Stop before committing or pushing.

## Implementation steps

1. **start-session** reads status, active backlog, latest session entry and Git
   state, including untracked files. Read the relevant plan only when needed.
   Run `bash tools/validate.sh --read-only`. Summarize the current item, changes,
   checks, blockers and one next action. Report stale records against Git without
   editing them. Prefer unfinished work or pending review before new Ready items.
2. **add-backlog** accepts a short description and optional criteria. Look for
   existing matches before adding an item. Use the highest active or archived
   heading ID plus one, padded to three digits. Ignore references and fenced
   examples. Recheck both sources immediately before writing. Stop on collision,
   invalid IDs or exhaustion at B-999. Append only to the active backlog.
   Default to Idea for unclear scope. Ready requires observable criteria as
   unchecked boxes. Validate afterward and report the ID, state and any issues.
3. **plan-item** takes one Ready ID. Inspect relevant code, decisions and existing
   plans. For missing, ambiguous or ineligible items explain the next step.
   Write one file in `docs/plans/` using the B-002 sections for scope, approval,
   steps, tests and progress. Include exclusions, risks and the next action.
   Reuse an unchanged plan on retry. Preserve prior approvals and progress when
   revising, and require fresh approval for changed scope. Present the revision
   and stop before implementation.
4. Give each skill a concise `SKILL.md`. Set explicit invocation for both writing
   skills in `agents/openai.yaml`. Document one short prompt per operation and
   a direct-file fallback for chats outside the project. Update the tracking
   records with observed results as each criterion passes.

## Verification

Use disposable copies and synthetic data. Check skill metadata and run
`bash tools/validate.sh` on the source checkout after the rehearsals.

- Compare file hashes and Git state before and after startup with pending changes
  and a failed check. Expect one useful next action and no mutations.
- With B-005 active and B-009 archived, expect B-010. Exercise Idea, Ready,
  duplicate requests and a conflicting ID. Confirm only the intended entry changed.
- Plan one synthetic item twice. Expect one pending revision, no implementation
  edits and no Git actions. Confirm a second reader can identify the scope,
  evidence required and next step using the plan alone.
- Record live skill discovery separately from direct-file rehearsals. Keep
  untested client behavior marked unverified.

## Progress

Planning started from clean `main` at `d63f9f0`. Startup validation passed.

Resumed on 2026-12-12 in the same checkout. The owner's instruction confirmed
revision 1. The plan was the only untracked file, with no staged or unstaged
changes to tracked files. Read-only validation passed against `d63f9f0`.

Local rehearsals used the skill files directly in disposable Git repositories
with synthetic data. The environment was Bash 3.2.57, Git 2.50.1 and Python 3.12.0.

- Startup flagged a stale snapshot, identified staged, unstaged and untracked
  work, and reported the failed validation of a Ready item without a criterion.
  It recommended returning that item to Idea. All 68 SHA-256 file hashes,
  including the Git index, plus HEAD and Git status matched before and after.
- Backlog capture ignored prose references and fenced examples. With B-005
  active and B-009 archived, the vague request became B-010 Idea. B-011 Ready
  had two observable, unchecked criteria. Both appends passed validation and
  preserved every prior byte. Active and archived repeats caused no writes.
  A disposable check using the validator's record parser stopped on a candidate
  taken between reads, duplicate and malformed IDs, and exhaustion at B-999.
  Each conflict left the fixture unchanged.
- Planning created only one synthetic B-005 plan. Repeating the request kept
  revision 1 awaiting approval with all 67 hashes unchanged, including Git
  metadata. A second reader used only that plan to identify the scope, exclusions,
  test evidence for both criteria and the required owner approval. A separate
  scope change appended revision 2 pending fresh approval. The earlier approval
  and progress remained byte-for-byte intact. No implementation or staging occurred.

An additional rehearsal in a copied checkout exposed a Git index refresh.
The staged entries were unchanged, but `git diff` updated cached file details
even with optional locks disabled. The workflow now uses
`git --no-optional-locks status` and `git -c diff.autoRefreshIndex=false diff`.
Rerunning startup and planning in fresh copies preserved the index bytes.

All three skills passed the skill-creator validator. Local checks verified
relative links and explicit invocation settings for both writing skills.
`bash tools/validate.sh` passed all tracking checks and 15 workflow tests.
Live client discovery and invocation behavior were **not run** and remain
unverified. Next step is owner review of the unstaged changes.
