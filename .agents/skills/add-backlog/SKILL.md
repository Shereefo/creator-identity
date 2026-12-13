---
name: add-backlog
description: Capture one new Creator Identity backlog item from a short description and optional acceptance criteria. Check for existing work and assign an unused ID.
---

# Add one backlog item

Use the [backlog conventions](../../../docs/WORKFLOW.md#capture-work) in the
intended checkout. Only append to `docs/BACKLOG.md`.

1. Check the active backlog and `docs/archive/BACKLOG.md` for the same outcome.
   Search headings and inspect likely matches, including completed work. Return
   the existing ID and state on a repeat. If the distinction is unclear, ask
   what differs before writing.
2. Default to **Idea**. Use **Ready** only for bounded work with at least one
   observable acceptance criterion. A request for “Ready” or a vague checkbox
   alone is insufficient. Keep unclear goals as Ideas and name the missing detail.
3. Read level-two headings in both files using the validator's
   [records()](../../../tools/validate_workflow.py) rules. Ignore prose references
   and fenced examples. A never-created archive counts as empty. Stop for a
   missing tracked file, unreadable source, malformed `B-XXX` or duplicate ID.
   Add one to the highest number across both files, starting at `B-001` if empty.
   Pad to three digits. Stop at `B-999` without filling gaps or wrapping.
4. Immediately before appending, recheck both sources for matches and IDs.
   If the candidate was taken or the inputs changed, stop and report the conflict.
   Append a blank line, `## B-XXX Short title`, one `**State:** Idea` or
   `**State:** Ready` line, the requested outcome and any observable criteria
   as unchecked `- [ ]` lines. Preserve all prior bytes.
5. Run `bash tools/validate.sh --read-only` and verify that only the new entry
   was added. Report its ID, state, checks and any issues. On failure, flag the
   saved entry for review and stop. Never append another copy on retry.
