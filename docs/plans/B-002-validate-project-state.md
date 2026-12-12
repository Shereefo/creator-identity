# B-002 · Validate project state

## Scope and revision

Revision 1 adds a Bash 3.2 entry point, Python standard-library workflow checks,
and isolated regression tests. Startup runs built-in checks only. Full validation
also runs shell checks in filename order. The default decision baseline is HEAD.
An explicit Git ref can cover earlier changes. Keep CI, new skills, publishing
checks and application code in later items.

## Approval

The project owner approved implementation of revision 1 on 2026-12-12.
Commit and push approvals are separate.

## Steps and evidence required

1. Implement the command interface and validation rules. Exercise valid and
   invalid tracking files, duplicate IDs, missing owners and incomplete criteria.
2. Compare decision history with a local Git baseline. Test unchanged records,
   appends, edits, deletions, missing history and explicit refs.
3. Run isolated tests through the project check directory. Verify startup leaves
   files untouched, large inputs and empty matches work, and failed or unavailable
   checks cannot produce a passing result.
4. Document both modes, run them against this checkout and review the diff.

## Progress

Local verification on 2026-12-12 used Bash 3.2.57 and Python 3.12.0, starting
from `e62a817`. Both startup and full validation passed against the checkout.

- Synthetic Markdown fixtures passed for valid records and failed for malformed
  or duplicate IDs, missing criteria, missing owners and unfinished Done items.
- Isolated Git history accepted appends and caught edits, deletion and changes
  to an earlier revision. An unavailable baseline returned 2.
- Startup skipped a script that would write a file and preserved fixture bytes.
  Long input and empty matches passed. A later success preserved an earlier
  project failure. Missing tooling produced an incomplete result.
- The first run exposed an empty-array error in Bash 3.2. Iterating the file glob
  directly fixed it. The empty-directory regression now returns 2 as intended.

Next step is review of the proposed local commit.
