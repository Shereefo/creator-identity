# B-009 · Creator writing samples and discovery inputs

## Scope and revision

Revision 1 implements [B-009](../BACKLOG.md#b-009-creator-writing-samples-and-discovery-inputs)
as a separate, versioned UTF-8 JSON collection. Creators at any stage can
choose discovery in onboarding or run `discovery create --out PATH`,
`discovery add SOURCE --out PATH` and `discovery review SOURCE` independently.
Save the profile first. Ask separately for a collection path and confirmation.

Each entry has a category, content, source label and purpose. Support typed
and pasted text plus local UTF-8 text files. Group the inventory by purpose
and category. Keep samples outside profiles and drafts. Editing and deletion,
media processing, external services and recommendations remain future work.

## Approval

The owner requested implementation of revision 1 on 2026-12-15 after
reviewing the proposal in chat. Commit and push require separate approval.

## Steps and evidence required

1. Add strict collection models and an offline interview. Test the seven
   categories, both purposes, source labels, multiline Unicode and file input.
   Reject malformed entries, blanks and duplicate content in the same
   category and purpose. Treat imported material as data.
2. Share prompts and the private no-overwrite writer with onboarding.
   Exercise standalone commands and every stage, including skip and cancel.
   A failure must preserve saved profiles, earlier collections and symlinks.
3. Verify grouped review, bounded diagnostics and isolation using synthetic
   samples about an old giveaway. Compare draft files with the B-008 baseline.
   Test both profile formats. Use a socket guard with credentials cleared.
4. Document the CLI, update tracking and run read-only and full validation
   with the locked Python 3.12 environment. Inspect the final changes.

## Progress

Started on clean main at published B-008 commit `ed19801`. Startup passed.
Seven discovery tests passed. They covered all four stages, category
choices, typed and pasted text, imported Unicode, invalid collections,
duplicate detection, grouped review, skipped or cancelled collection saves,
interrupted writes and safe preservation of files and links.

On 2026-12-15 the README create, add and review commands reproduced both
groups. A Python audit hook blocked a control socket. With credentials
cleared, no socket or child process attempts occurred. Onboarding saved
an old giveaway description separately from a partial profile. Drafts
using that profile matched the unprofiled baseline. All six files captured
at ed19801 with no profile and the two legacy profiles matched byte for
byte. Read-only and full validation passed with 15 workflow tests, 38 CLI
tests, Ruff lint and formatting.

Next, review local changes before committing.
