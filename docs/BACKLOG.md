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

**State:** Ready

- [ ] A startup rehearsal reports actionable work with zero checkout changes.
- [ ] New items receive unique IDs across active and archived items. Only testable items enter Ready.
- [ ] Planning writes one resumable revision and stops for owner approval before implementation.

## B-004 Port work and wrap

**State:** Ready

- [ ] A second chat resumes the approved revision, including an interrupted checkpoint.
  Missing approval or changed scope stops implementation.
- [ ] A local-only result leaves a test-environment criterion open. New scope becomes a separate item.
- [ ] Wrap reports changed files and verification gaps. A synthetic marker removed from the
  current tree is found in fixture history. Commit and push each require explicit approval.

## B-005 Exercise the workflow on an offline creator CLI

**State:** Ready

- [ ] After locked setup, a documented synthetic transcript produces matching
  Pydantic-validated JSON and Markdown drafts offline without credentials.
- [ ] Generated timestamps come from the input. Invalid input fails without a partial draft.
- [ ] Tests, lint and formatting checks pass locally. The README labels the deterministic
  demo accurately and distinguishes planned integrations.
