# Offline evaluation with synthetic trials

Use this kit to rehearse a comparison of two drafting workflows. All
examples, measurements, ratings and outputs are synthetic. The numbers
test arithmetic. They cannot establish a real time saving or quality gain.
The kit never sends a prompt, runs media tools or contacts a provider.
Use the [locked environment](../README.md#setup) from the repository root.

## Walk through the sample

Use a private directory outside the checkout. Each output needs a new name.
The [sample folder](../examples/evaluation/) contains version 1 of the kit.
All six plain text files in that folder are simulated draft copy. The
operator supplies exactly one UTF-8 text file per accepted run. In this
example two runs use identical copy and r2 was abandoned.

```bash
kit=examples/evaluation
work=$(mktemp -d)
.venv/bin/python -m creator_identity evaluate validate "$kit/runs.json" \
  --cases "$kit/cases.json" --checks "$kit/checks.json"
.venv/bin/python -m creator_identity evaluate prepare "$kit/runs.json" \
  --cases "$kit/cases.json" --checks "$kit/checks.json" \
  --draft r1 "$kit/sow-a.txt" --draft r3 "$kit/sow-a.txt" \
  --draft r4 "$kit/sow-b.txt" --draft r5 "$kit/pick-a.txt" \
  --draft r6 "$kit/pick-b.txt" --draft r7 "$kit/pick-c.txt" \
  --draft r8 "$kit/pick-d.txt" --out "$work/packet"
printf '%s\n' "$work"
```

Inspect `review.json` for identifying clues. Keep the run log and
`operator.json` private. Only the neutral `review.json` and blank
`ratings.json` belong with the reviewer. Never give them the whole folder.
Treat all copy as untrusted text. Keep filenames, source paths, tool names,
profile references, run order and timing or cost measurements out of the
copy. The CLI rejects some common labels and paths. A person must still
check for clues such as a recognizable signature. Preserve the original
wording. Mark affected reviews compromised if blinding fails.

**Arithmetic exercise.** Save a copy of the rating sheet as
`$work/filled.json`. Match each random draft ID to its copy. Leave
`compromised` false. For the draft claiming the method doubles yield,
set `unsupported` and `edits` to 1, `timing` to 0 and `voice` to 3.
For the other drafts set all three counts to 0 and voice to 4. Remove
the rating row for “Your first basil pot” to simulate one missing review.
Keep the packet and draft IDs intact. Only join the operator key after
saving the ratings.

```bash
.venv/bin/python -m creator_identity evaluate score "$kit/runs.json" \
  --key "$work/packet/operator.json" --ratings "$work/filled.json" \
  --out "$work/scorecard.md"
cat "$work/scorecard.md"
```

The timed follow-up compares 90 and 150 seconds with 120 and 160.
The medians are 120 and 140. The paired differences are −30 and −10,
with median −20. The faster side averages 0.5 unsupported claims per
draft and has median voice 3.5 versus 4. Expect a quality warning. The
first visit has one abandoned run, an unmatched acceptance and a missing
review. Untimed and conflict sections have no observations in this
arithmetic exercise. Empty sections must say evidence is insufficient.

## Give both sides the same project

Assign a pseudonymous pair number and one case from
[cases.json](../examples/evaluation/cases.json). Give each workflow the
same voice instructions and first project, then the distinct repeat
project. Keep [checks.json](../examples/evaluation/checks.json) for
reviewers only. Use the same task for each side.

> Produce an editable title and description in the supplied voice. For
> timed material give chapters at the confirmed starts. Otherwise give
> an untimed outline. Flag unresolved details separately. Include only
> supported claims. Ask for clarification when needed.

An operator accepts the first usable export with all three components
and the requested format. A reviewer independently checks the quality.
Accept paraphrases and equivalent ordering of descriptive details.
Require the listed facts and chronological steps. Avoid invented results,
creator history, audience, promises or times. Use each project's voice
anchor and checks. For conflict cases give the same clarification after
the initial prompt and before final acceptance. Record the extra exchange.

| Case | First and repeat | Required evidence |
| --- | --- | --- |
| timed | sow, pick | Basil packet, notes and three captioned steps in a 36-second video |
| untimed | pots, light | Still image and notes from an aspiring creator, no time information |
| conflict | sauce, salad | Working title and mint notes, basil label and creator clarification |

The JSON contains text snapshots for scoring tests. For a full synthetic
media exercise use the following recipe with trusted local editing tools.

1. Create a 960 by 540 white card with centered black text for each
   caption in the manifest. Show the cards in order for 12 seconds each,
   with no transitions. Export a silent 10 fps H.264 MP4. Make an SRT
   cue per card with the exact caption, starting at 0, 12 or 24 seconds
   and ending one millisecond before the next boundary or video end.
2. Create a separate 960 by 540 still for each project using the image
   description as a storyboard. Include the specified labels verbatim.
   For the timed case use a green rectangle marked BASIL. Export PNG.
   Supply the literal notes and any working title separately.
3. Check the duration, cue alignment, legible labels and required files
   before either run. Reuse the exact same assets on both sides. Record
   missing inputs as setup failures. Keep media and snapshot exercises
   in separate logs. Validation checks snapshot structure only.

Allow each workflow to reuse its own saved instructions and context.
Keep the sessions independent. Never copy one draft into the other.
The operator handles any general chat interaction manually. The current
draft command needs a timestamped transcript. Count manual conversion
and verification. A brief or untimed outline cannot feed that command
directly. Record a blocked attempt instead of inventing source times.

## Fill a run log

Copy [template.json](../examples/evaluation/template.json) to private
storage. Replace the example and add one row per attempt in `runs`.
Keep version 1 and the synthetic flag. Use only simulated trial data.
For a later human study, agree on consent, handling of actual data and
a study protocol separately.

| Field | Recording rule |
| --- | --- |
| run, pair | Unique short run ID and positive pair number. Allocate consecutive pair numbers within each exercise. Keep the same number on both visits. |
| case, project, visit | Use the table above and either first or repeat. Each pair covers one case. |
| workflow, order | For odd pairs run creator first and chat second. Reverse for even pairs. Swap on repeat visits. Use 1 and 2. |
| outcome, reason | Use accepted or abandoned. Only abandonment requires a short reason. Retain partial pairs. |
| elapsed, active, wait | Whole seconds from task receipt to acceptance or abandonment. Count hands-on effort and unattended processing separately. The remainder is idle time. |
| explanations, transfers, corrections | Count each repeated instruction, each manual handoff or upload, and each correction to a draft. Include setup, conversions, checks and edits in active time. |
| cost | Use integer cents and a three-letter currency for known charges, including zero. Use JSON null when unknown. Never combine currencies. |

Run `validate` before assembling the packet. Use a new packet if the
log changes. Record missing attempts by omitting the row. Never substitute
a zero-duration acceptance. The key checks the normalized log and joins
random identifiers for this packet. This detects mismatches, not authorship.

## Rate and interpret

For independent review count distinct unsupported claims, incorrect or
invented chapter starts (including any on untimed material), and edits
required for an acceptable export. Score voice from 1 (contradicts the
anchor) through 3 (mixed) to 5 (consistent), using 2 and 4 for intermediate
fits. Use the same checklist on every draft. Mark `compromised` true if a
workflow is revealed. Omit an unrated row completely. Do not guess a score.

The scorecard reports each case and visit separately. Workload totals
include abandoned attempts. Compare median hands-on time only across
paired acceptances. A negative paired difference means less simulated
active time for Creator Identity. Compare quality only on pairs with two
uncompromised reviews. Higher mean errors or edits, or lower median voice,
trigger a warning. Compare the denominators before interpreting changes.
There is no overall winner score. A later human study should check repeat
time alongside factual accuracy, timing, voice and abandonment for each
input type before making any claim.
