# B-004 · Port work and wrap

## Scope and revision

Revision 1 covers [B-004](../BACKLOG.md#b-004-port-work-and-wrap). Keep planning,
implementation, review and publication in the current chat by default. After
wrap, the owner can continue here, start another item or choose a fresh chat.
Keep the checkout resumable as required by [D-001](../DECISIONS.md#d-001-keep-workflow-state-in-the-checkout).

Add `SKILL.md` and `agents/openai.yaml` under each of
`.agents/skills/work-item/` and `.agents/skills/wrap-session/`. Make both writing
skills explicit. In [the workflow](../WORKFLOW.md), replace the mandatory
handoff, document when to resume elsewhere and add short prompts and file links.
Record evidence in this plan, `docs/BACKLOG.md`, `docs/STATUS.md` and
`docs/SESSION_LOG.md`. Refresh the stale B-003 status when updating the snapshot.

Keep implementation approval, each commit and each push separate. Exclude
application code, changes to the validator, automatic chat creation, project
Git writes and remote changes. Use synthetic data and disposable local Git
repositories for rehearsals. Keep credentials and real channels out of tests.

## Approval

The owner approved revision 1 on 2026-12-12 for local implementation of both
skills, the workflow and tracking updates, and the disposable rehearsals in
this chat. Stop before committing or pushing. A second chat is outside this approval.

## Steps and evidence required

1. **Resume one approved revision.** Have `work-item` reconcile the checkout,
   item, revision, owner instruction and current diff. Record the owner, last
   verified result and next command or question. Resume without asking again
   for unchanged approval already available in the conversation. A file alone
   cannot grant approval. Stop before edits on missing approval, changed scope
   or a conflicting checkpoint.

   Interrupt a synthetic item after one verified step. In the same chat, verify
   that resuming preserves unrelated edits and skips completed work. Compare
   hashes before and after each blocked case. At a separately requested handoff,
   have a second chat confirm the approved revision and resume the interrupted
   fixture from its saved checkpoint. Record the observed next step. Keep the
   second-chat criterion open until that test actually runs.

2. **Keep evidence and scope accurate.** Update each criterion and plan progress
   as results arrive. In a fixture, pass a local mock and verify that the
   separate test-environment criterion stays unchecked and the item stays
   In Progress. Capture a newly discovered request as one distinct Idea using
   the existing backlog rules. Verify the approved scope and revision are intact.

3. **Wrap without changing chats.** Have `wrap-session` run full validation,
   refresh the snapshot and append a brief session entry. Report staged,
   unstaged and untracked paths, failed or unavailable checks, the exact proposed
   files and commit message. Stop for commit approval. Rehearse a failing check
   and a missing tool. Verify that neither yields a passing report, and that
   wrap leaves the index, branch and chat unchanged.

   For publication review, inspect the destination, refs, candidate, identities,
   messages, tracked files and outgoing history, including deletions. In a
   disposable repository commit a synthetic marker and then delete it in a
   later commit. Verify a local scan and manual review find it in history even
   though the final tree is clean. Report the location without exposing the
   value. Repeat review if the candidate changes. Confirm commit approval
   alone never authorizes a push. No live push is part of this test.

Validate both skills, invocation settings and links. Run
`bash tools/validate.sh` in the source checkout and review the diff. Separate
direct file rehearsals from live client behavior. Report unavailable checks
as **not run**.

## Progress

Planning started on clean `main` at `0210576`, matching `origin/main`.
Read-only validation passed. B-004 was Ready. The snapshot now reflects
the verified publication of B-003.

Implementation resumed in the same chat at `0210576` with only this plan
untracked. Both skill files passed the skill-creator validator. Local
rehearsals followed the files directly in disposable Git repositories
using Bash 3.2.57, Git 2.50.1 and Python 3.12.0.

- Interrupted synthetic B-007 after verifying a single sample. Resumed at
  `python3 -IB preview.py` without recreating the sample. Only the plan,
  backlog and snapshot changed. Unrelated staged, unstaged and untracked
  work was preserved. Missing owner approval, an added export requirement
  and a sample contradicting the checkpoint each stopped work. All 83 file
  hashes matched before and after each blocked case, including Git metadata.
- The local mock accepted a valid title and rejected blank input. The distinct
  environment check stayed open and B-007 stayed In Progress. The separate
  translation request became B-010 Idea after checking archived B-009.
  The approved scope and revision remained byte-for-byte identical.
- Wrap distinguished successful validation (0), a failing project check (1)
  and Python missing from the test path (2). Each report separated staged,
  unstaged and untracked paths, proposed five files and a message, and kept
  the environment gap visible. Only status and session log bytes changed.
  The index, branch and unrelated work stayed intact. No chat switch occurred.
- With automatic index refresh disabled, `diff --name-only` listed 21 unchanged
  paths in a copied checkout. Using Git status for the inventory and patches
  for content produced the correct five proposed files on all three reruns.
- A local marker scan and manual patch review found the deleted sample in
  fixture commit `9526fff`, path `removed.txt`. Neither final tree contained
  the marker. Repeating the review after a new commit still found it.
  A separate clean fixture with commit approval alone stopped before push.
  The local destination had no refs after either review.

Both invocation settings and relative links passed local checks.
`bash tools/validate.sh` passed all tracking checks and 15 workflow tests.
Live discovery and invocation of the new skills were **not run**.

**Verified 2026-12-15.** The owner requested a second chat and the remaining
recovery exercise. In the original disposable checkout at `e8a841f`, the
synthetic B-007 revision 1 checkpoint and sample agreed. Python 3.12.0
ran `python3 -IB preview.py` without repeating the seed. The mock accepted
Sunrise and rejected blank input. All 83 file hashes, modification times
and inode numbers matched before and after. Git status was unchanged,
including both versions of the staged and modified notes and the untracked
sample and notes. The fixture's separate environment check was **not run**
and its B-007 remains In Progress. This completes the recovery criterion.
