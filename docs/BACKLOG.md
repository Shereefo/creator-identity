# Active backlog

Use [workflow states and evidence rules](WORKFLOW.md) when changing items.

## B-001 Bootstrap the workflow

**State:** Done

Install the approved local bootstrap skill, short root instructions and five
tracking documents. The owner approved this scope on 2026-12-12.

- [x] The local repository has a discoverable skill layout and linked tracking files.
  Local skill validation, invocation policy and relative link checks passed.
- [x] A repeat bootstrap preserves existing files byte for byte. The local rehearsal
  reused all six documents and all eight file hashes matched afterward.
- [x] A conflicting file is reported and preserved during bootstrap. An incompatible
  workflow in a second local fixture was flagged. All eight hashes still matched.

## B-002 Validate project state

**State:** Done

[Approved plan, revision 1](plans/B-002-validate-project-state.md)

Create the shell validator, project check entry points and isolated workflow fixtures.

- [x] A valid fixture passes. Duplicate active or archived item IDs, duplicate decision IDs,
  a Ready item without criteria and work without an Owner each fail.
- [x] Against a Git baseline, appending a decision passes. Editing or deleting a recorded
  decision fails. A missing baseline is reported explicitly.
- [x] Read-only validation leaves fixture files unchanged. Empty matches and long input
  behave as intended under `pipefail`. A failing project check propagates a failure.
- [x] Missing required tools are reported as not run and prevent a passing result.

Local evidence on 2026-12-12: `bash tools/validate.sh` passed the isolated Git
fixtures. See the [verification results](plans/B-002-validate-project-state.md#progress).

## B-003 Port startup, backlog and planning

**State:** Done

[Approved plan, revision 1](plans/B-003-port-startup-backlog-and-planning.md)

- [x] A startup rehearsal reports actionable work with zero checkout changes.
  A failed Ready check prompted a concrete correction. Git state and all 68
  file hashes in the synthetic checkout matched before and after startup.
- [x] New items receive unique IDs across active and archived items. Only testable items enter Ready.
  With B-005 active and B-009 archived, the rehearsal appended B-010 as Idea
  and B-011 as Ready. Duplicate requests and ID conflicts caused no writes.
- [x] Planning writes one resumable revision and stops for owner approval before implementation.
  Two requests produced one unchanged, pending plan. A second reader identified
  the scope, tests and approval step from the plan alone.

Local evidence from 2026-12-12 is in the [verification results](plans/B-003-port-startup-backlog-and-planning.md#progress).
The rehearsals used the skill files directly. Live discovery remains unverified.

## B-004 Port work and wrap

**State:** In Progress
**Owner:** Creator

[Approved plan, revision 1](plans/B-004-port-work-and-wrap.md)

Next step at an owner-requested handoff is to verify recovery in a second chat.

- [ ] A second chat resumes the approved revision, including an interrupted checkpoint.
  Missing approval or changed scope stops implementation.
  Same-chat recovery passed. Missing approval, changed scope and conflicting
  files each stopped work before edits. Second-chat recovery is **not run**.
- [x] A local-only result leaves a test-environment criterion open. New scope becomes a separate item.
  The mock passed in the synthetic checkout. B-007 remained In Progress with
  its environment check open. A separate B-010 Idea preserved revision 1.
- [x] Wrap reports changed files and verification gaps. A synthetic marker removed from the
  current tree is found in fixture history. Commit and push each require explicit approval.
  Local rehearsals distinguished pass, failure and missing tooling. Review
  found the deleted marker twice. The simulated destination remained empty.

## B-005 Exercise the workflow on an offline creator CLI

**State:** Done

[Approved plan, revision 1](plans/B-005-offline-creator-cli.md)

- [x] After locked setup, a documented synthetic transcript produces matching
  Pydantic-validated JSON and Markdown drafts offline without credentials.
  The basil example passed with sockets blocked and no credentials. Both
  outputs matched the expected fields, labels and times.
- [x] Generated timestamps come from the input. Invalid input fails without a partial draft.
  Time zone changes preserved both files byte for byte. Invalid input and a
  simulated second write failure left no draft. Existing outputs were intact.
- [x] Tests, lint and formatting checks pass locally. The README labels the deterministic
  demo accurately and distinguishes planned integrations.
  On 2026-12-13 the README walkthrough matched the actual files in a clean
  copy. All 28 tests and both Ruff checks passed. See the
  [verification results](plans/B-005-offline-creator-cli.md#progress).

## B-006 Personalize offline drafts with creator profiles

**State:** Done

[Approved plan, revision 1](plans/B-006-creator-profiles.md)

Reuse a local JSON profile to adapt the title and description to a creator's
audience, tone, preferred vocabulary and title style.

- [x] Two synthetic profiles applied to the same basil transcript produce
  predictably different titles and descriptions in matching JSON and Markdown.
  Chapters and the supplied timestamp stay unchanged. Both examples matched
  the expected files, including all three chapter labels and starts.
- [x] Omitting `--profile` reproduces both B-005 example files byte for byte.
  Repeated runs with the same profile produce identical files offline.
  The captured baseline, time zone comparisons and socket guard checks passed.
- [x] Invalid profiles exit 2 and unreadable profiles exit 1. Neither case
  exposes input contents, leaves a partial draft or changes an existing draft.
  Subprocess checks passed, as did symlink and second-write failure tests.
- [x] The README demonstrates both profiles and explains the rules and limits.
  Full local validation passes, including tests for profile handling.
  All three README runs matched on 2026-12-13. All 33 tests and both Ruff
  checks passed. See the [verification results](plans/B-006-creator-profiles.md#progress).
