---
name: wrap-session
description: Wrap a Creator Identity work session for owner review, or review an existing local commit before publication. Report verification gaps and stop for the applicable approval.
---

# Wrap a session

Stay in this chat. Use the [read-only Git commands](../../../docs/WORKFLOW.md#start-a-session)
in the intended checkout. For a pre-push review alone, skip tracking edits
and review the exact candidate below.

## Prepare a commit review

1. Review project check scripts and run `bash tools/validate.sh` from the root.
   Distinguish a failure (1) from incomplete verification (2). Report missing
   checks as **not run**. Keep unresolved criteria open even if local checks pass.
2. Follow [wrap instructions](../../../docs/WORKFLOW.md#wrap-a-session).
   Update `docs/STATUS.md` with the last verified result and next action.
   Append a short dated entry to `docs/SESSION_LOG.md`. Recheck the final files
   and carry any failures or gaps into the report.
3. List paths with `git --no-optional-locks status --short --untracked-files=all`.
   Inspect staged and unstaged patches separately and read untracked files
   intended for the commit. Check for sensitive data and keep unrelated work
   separate. Report scope, evidence, outstanding checks, exact proposed files
   and commit message.

Leave the index and branch unchanged. Stop for explicit approval of that
commit. When authorized, recheck the contents and include only approved
changes. Preserve unrelated staged work. Commit approval never grants a push.

## Review a publication candidate

Follow [publication review](../../../docs/WORKFLOW.md#publish-only-with-approval).
Confirm the push destination, source and target refs, remote tip and exact
candidate. Check the tracked tree and every outgoing commit, including removed
content, messages, author and committer identities, examples and fixtures.
For a first push, cover all history reachable from the proposed refs.

Use a local secret scanner and manual inspection. A clean final tree can hide
an earlier leak. Report the affected commit and path without exposing values.
Flag missing history or checks as incomplete. Resolve concerns and repeat the
review if the candidate changes. Present the destination, refs, commit and
findings. Stop for separate explicit push approval.
