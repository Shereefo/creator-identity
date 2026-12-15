# B-010 · Identity management

## Scope and revision

Revision 1 covers [B-010](../BACKLOG.md#b-010-identity-management).
Creators manage explicitly selected local files offline. Reuse the profile
models, stage questions and no-overwrite writer under D-003 through D-005.
Extend D-002's atomic draft directory with a private reference. Older copies
can retain personal material. Explain this before saving or deleting.
Keep raw media and project evidence in B-011 and B-012. Evidence-backed
suggestions and creator review belong to B-033 after B-012. No automatic
preferences, stage inference, account access, model calls or web interface.

## Approval

The owner approved revision 1 in this chat on 2026-12-15 for local
implementation including new copies, separate confirmed deletion and a
draft reference with filename and SHA-256. Commit and push remain separate.

## Steps and evidence required

1. Add profile review and editing to the CLI and onboarding. Exercise legacy
   and partial inputs, keep, replace and clear, and confirmed version 2 saves.
   Preserve original bytes, omitted fields and unrelated answers.
2. Exercise all existing stage paths, skipping and revisiting with no niche.
   Check that stage alone leaves access and draft text unchanged.
3. In discovery, number the inventory and filter selected entries to a
   new collection. Preserve order, labels and purposes. Redirect removal
   of every entry to separate deletion. Verify earlier copies stay intact.
4. Add shared deletion for profiles and collections. Review the exact
   validated target, require explicit confirmation and recheck for changes.
   Test both types, links, replacement, cancellation, interrupts and I/O errors.
5. Save profile-reference.json beside each new draft from the same bytes
   used for validation. Record an explicit absence or a filename and digest.
   Add profile used with optional --check. Test matching, changed, deleted,
   unprofiled and older drafts. Never open a path from a reference.
6. Publish all three files together. Test third-write cleanup and compare
   all six basil exports against B-009. Keep draft success silent.
7. Update README and record the decision. Use synthetic data in temporary
   folders with locked Python 3.12. Exercise the walkthrough offline with
   credentials cleared. Separately review deletion authority, file selection,
   sensitive output and external effects. Run both validation modes and
   inspect staged, unstaged and new files before review.

## Progress

On 2026-12-15 startup passed at 7395000. The two original unstaged handoff
notes were preserved. The 53-test baseline and Ruff passed. Captured six
export hashes before code changes. B-004 recovery was recorded separately.

In the locked Python 3.12 environment, three management tests, nine
onboarding tests and the CLI stage regression passed. Legacy edits produced
valid version 2 copies. Review, omission, clearing, stage changes, preserved
answers, unchanged originals, cancellation and invalid input all passed.

Six management and seven discovery tests passed under Python 3.12.
Grouped numbering matched the original entries. Filtering preserved earlier
files and order. Both deletion commands required confirmation and rejected
wrong types, links, replacement and in-place changes. Simulated permission
failure, interruption and incomplete input preserved the selected files.

Nine management tests passed. The reference survived profile deletion,
detected a one-byte change and distinguished unprofiled and older drafts.
Both third-write failure cases left no partial output. With credentials
cleared and a socket guard active, all six basil export hashes matched
the pre-change hashes.

### Security review and final checks

- The creator selects a file and types `delete` after seeing its path. The
  CLI holds open the parent directory and validated regular file, checks
  for replacement or changes, then removes one directory entry. The last
  check and unlink are separate system calls. Use a private folder without
  concurrent writers. The command cannot erase other copies.
- The reference has owner-only permissions. Its filename and digest can
  identify or link drafts. Keep it local. Review rejects symlinks and
  malformed records. An audit hook confirmed that review opened only the
  reference and an explicitly supplied comparison file. Cancellation
  removed nothing and confirmation removed only the selected file.
- All 18 README application commands passed using temporary synthetic data,
  cleared credentials and a socket guard. A control socket was blocked.
  No network or subprocess attempt occurred during the walkthrough.
- Read-only and full validation passed on 2026-12-15 with Python 3.12,
  15 workflow tests, 48 CLI tests, Ruff lint and formatting. All six
  original export hashes matched after the final changes.

Next review the local changes before requesting commit approval.
