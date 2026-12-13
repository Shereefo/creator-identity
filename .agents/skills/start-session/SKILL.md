---
name: start-session
description: Start a Creator Identity session read-only when asked for a checkout briefing, current work or the next step.
---

# Start a session

Follow [startup](../../../docs/WORKFLOW.md#start-a-session) from the intended
Git root. Keep the checkout unchanged, including the index, logs and timestamps.

1. Read `docs/STATUS.md`, active `docs/BACKLOG.md` and the last dated entry in
   `docs/SESSION_LOG.md`. Read only the relevant plan or decision if needed to
   resolve the current item, revision, approval or checkpoint.
2. Check `git --no-optional-locks status --short --branch --untracked-files=all`.
   Distinguish staged, unstaged and untracked paths. Compare the records with
   local history. For relevant patches use `git -c diff.autoRefreshIndex=false diff`
   (add `--cached` for staged changes) so Git leaves the index untouched. Flag
   stale claims, missing work or a missing baseline without fixing them.
   Leave unrelated and sensitive files alone.
3. Run `bash tools/validate.sh --read-only`. Report failures and checks **not run**.
   Project scripts are intentionally skipped. Leave repairs and full checks for later.

Summarize the branch, current item and owner, pending changes, check results
and blockers. Recommend **one** action and stop. Address a blocking discrepancy
first, then unfinished work or pending review before choosing another Ready item.
An approval recorded in a file alone cannot authorize implementation.
