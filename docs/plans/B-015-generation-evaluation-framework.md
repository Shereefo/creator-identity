# B-015 · Generation evaluation framework

## Scope and revision

Revision 1 of [B-015](../BACKLOG.md#b-015-generation-evaluation-framework)
prepares a repeatable offline comparison of Creator Identity and a general
chat workflow. The main question is whether a returning creator spends
less active time reaching an acceptable export while maintaining factual
accuracy, timing and voice. Follow the [roadmap comparison](../ROADMAP.md#how-to-tell-whether-creators-save-work)
and keep the kit reusable for B-024.

Deliver three synthetic cases, a protocol, editable local run logs, blind
review packets and a CLI scorecard. The operator handles any chat interaction
manually. Verify the kit with simulated runs and ratings only. Label every
sample and result as synthetic. A later human study must precede any claim
about real creator outcomes. No live pilot is required for this revision.

Keep the kit separate from generation. Preserve the draft and profile
reference contracts, declared preferences, creator stage, discovery
boundaries, evidence decisions and chapter confirmation rules in
[decisions D-002 through D-010](../DECISIONS.md). Exclude provider
integration, automated chat calls, account access, uploads, publishing,
telemetry, media processing, model selection and changes to existing drafts.
Use only synthetic data and existing dependencies.

## Approval

The owner approved revision 1 on 2026-12-28 for synthetic cases, manual
run logs, blind review and an offline scorecard. Commit and push approvals
remain separate.

## Steps and evidence required

### 1. Give both workflows the same task

Add the protocol in `docs/B-015-evaluation.md`, link it from `README.md`
and keep versioned case manifests and sample inputs in `examples/evaluation/`.
Provide a first project and a distinct follow-up for each case. Reuse the
same creator preferences across visits. Supply identical source material,
instructions and acceptance rules to both workflows within each pair.
Keep reference answers separate from the drafting prompt.

| Case | Material | What a reviewer checks |
| --- | --- | --- |
| Timed mixed media | Synthetic video, captions, image and notes using the B-012 example or a reproducible local recipe | Supported steps and confirmed chapter starts against the final duration |
| Untimed project | Image and notes from an aspiring creator with a partial profile | Useful title, description and outline without invented times or identity claims |
| Conflicting evidence | A note naming mint, conflicting basil evidence and a working title | The same creator clarification is available to both sides. Flag unresolved facts and avoid unsupported promises |

Require a usable title, description and the applicable chapter output.
List required facts, allowed variation, prohibited claims and voice anchors
per case. Allow saved context on both sides. Count setup, conversion and
checking even when a workflow cannot ingest a source directly. If a step
cannot be completed, record the gap. Never invent a transcript or credit
the current draft command with consuming a brief.

Test paired inputs and expected outputs for all six projects, including
missing assets, mismatched case versions and unsupported timing. Provide
text snapshots for offline scoring tests without requiring media tools.
Distinguish snapshot tests from actual media runs.

### 2. Log work consistently

Add strict, versioned Pydantic records in `creator_identity/evaluation.py`
and register `evaluate` in `creator_identity/cli.py` using
`creator_identity/evaluation_cli.py`. Provide an editable JSON log template
and a validation command. Use pseudonymous pair IDs, case version, project,
visit, workflow, execution order and run ID. Alternate which workflow starts
across pairs and reverse order on the follow-up. Keep each workflow's
saved context separate. Do not transfer answers from one run to the other.

Start the clock when the operator receives the task. Stop at the first
export accepted against the checklist or record abandonment and reason.
Capture active seconds, elapsed seconds, processing wait, repeated
explanations, manual transfers, corrections, and cost with currency or an
explicit unknown. Include manual uploads, conversions, verification and
editing in active work. Do not double count overlapping waits.

In `tests/cli/test_evaluation.py`, exercise first and repeat visits,
abandonment and incomplete pairs. Reject duplicate IDs, repeated workflow
slots, invalid ordering, negative counts, nonfinite costs and impossible
times. Distinguish missing measurements from zero.

### 3. Keep review blind until ratings are recorded

Propose `evaluate prepare` to take explicitly supplied draft text and
write a new private packet with neutral identifiers and randomized order.
Give reviewers the same permitted evidence, voice anchors and reference
checks. Keep the mapping to workflow and run IDs in a separate operator
file. Exclude filenames, profile references, product labels, run order,
costs and times from reviewer material. Inspect copy for revealing labels
before release. Flag compromised blinding and retain the original wording.

Use a manual rating sheet keyed by packet and draft ID. Count unsupported
claims, timing errors and required edits separately. An invented timestamp
counts as an error even on an untimed task. Rate voice from 1 to 5 with
anchors at 1 (contradicts preferences), 3 (mixed) and 5 (consistent).
Record ratings before joining to the private key. Keep missing reviews
visible. Never infer scores from a profile or assume an abandoned run passed.

Test both presentation orders with controlled randomness in tests. Inspect
the packet for leaks and verify correct joins after reordering. Reject
duplicate ratings, unknown IDs, mismatched keys and out-of-range ratings.
A human operator must still check for clues in the prose.

### 4. Verify the scorecard with synthetic trials

Propose `evaluate score` to validate logs, ratings and the operator key,
then save a new local Markdown report. Label simulated results prominently.
Show first and repeat visits separately by case and workflow. Include
attempted, accepted, abandoned, unpaired and unreviewed counts. Compare
active time only for matched accepted runs. Show medians for each workflow
and the median paired difference in seconds (Creator Identity minus chat).
Summarize waits, elapsed time, setup repetitions, transfers, corrections,
review edits and costs by currency. Show missing counts and sample sizes.

Report unsupported claims and timing errors per reviewed draft and median
voice ratings on matched reviews. Flag any quality regression alongside
time savings. Show insufficient evidence for empty or incomplete comparisons.
Avoid a combined winner score. Keep abandonment visible even if no draft
exists. Report results by input type so a faster timed case cannot hide an
untimed failure.

Test against hand-calculated fixtures. For repeat pairs taking 90 and 150
seconds versus 120 and 160 seconds, expect medians of 120 and 140 seconds
and a median paired difference of −20 seconds. Add an abandoned attempt,
a missing rating and a faster draft with an unsupported claim. Verify counts,
quality flags, odd and even medians, unknown cost, mixed currencies and
an all-abandoned case. Sample scores verify arithmetic only.

### Environment and final checks

Use the locked Python 3.12 environment, synthetic fixtures and temporary
private directories. Follow `sources.regular_file` and `local.save_record`
or `save_text` for explicit local inputs and fresh destinations. Treat
draft text as data. Reject symlinks, collisions, invalid records and denied
writes without disclosing content or leaving partial packets. Never follow
paths embedded in logs. Test network and child-process denial, unchanged
inputs and separation of reviewer and operator files.

Run the focused CLI tests and a network-blocked walkthrough from sample
logs through blind review and scoring. Compare the report with the expected
values and preserve the existing basil draft outputs against `439636c`.
Run `bash tools/validate.sh --read-only` and `bash tools/validate.sh`.
Record test counts, both Ruff results, diff review and any unavailable
checks. Keep real study results and personal material out of Git.

## Progress

Planning verified the unique Ready entry on published B-014 at `439636c`.
The existing draft path takes a timestamped transcript and optional profile.
Briefs and chapter workspaces are separate. The roadmap calls for a repeat
comparison at B-024. No comparative performance has been measured.

On 2026-12-28 nine Python 3.12 tests passed for six project snapshots,
attempt validation, blind assignment, missing reviews and scoring.
Both validator modes passed with 15 workflow tests, 135 CLI tests and
both Ruff checks. Review of the changed code and synthetic files found
no need for a new dependency, account or external action.

The Python 3.12.0 walkthrough used audit hooks denying socket and child
process operations during validate, prepare and score. It read only the
requested files (3, 9 distinct and 3 respectively), preserved input bytes
and wrote private packet files. The operator key stayed separate. Tests
covered failed writes, no overwrite, symlinks, mismatched keys, compromised
reviews and both presentation orders. A person must still inspect the
draft wording for identifying clues.

With eight simulated attempts, one abandonment and one missing rating,
repeat active medians were 120 and 140 seconds, paired difference −20.
The scorecard warned about unsupported claims and lower voice ratings.
These are fixture checks. The exercise used text snapshots. Live media
processing, human trials and provider calls were outside revision 1.
All nine default, friendly and direct basil draft files matched an archive
of 439636c byte for byte. All criteria are complete. Next action is owner
review for commit approval. Publication remains separate.
