# Architecture decisions

Append decisions in sequence. A later decision can supersede an earlier one by ID.

## D-001 Keep workflow state in the checkout

**Accepted 2026-12-12**

Fresh chats need a concise handoff, including work that is still under review.
Use Markdown for the backlog, plans, decisions and current state. Keep the
lifecycle in one workflow document and put each Codex operation in a small
repository skill. Shell checks will verify mechanical rules as they are added.

The same files can be reviewed in Git and read without a particular client.
Uncommitted changes are local to their working tree. A new chat must confirm
its checkout and approved revision before resuming. Human approval remains
necessary for commits and publication.
