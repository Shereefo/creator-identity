# B-008 · Creator stage and evolving identity

## Scope and revision

Revision 1 is the first saved plan for the revised [B-008 backlog item](../BACKLOG.md#b-008-creator-stage-and-evolving-identity).
It replaces the earlier discussion of an expanded questionnaire. A creator
can get a first draft while still figuring out what they want to make.
Stage changes the first question. It never changes feature access or
silently selects a niche, audience or writing style.

### Proposed experience

Start `profile create --out PATH` with “Where are you in your creative
journey?” Show four choices and allow Enter to skip the stage entirely.

| Choice | Optional follow-up |
| --- | --- |
| Aspiring | What do you enjoy doing or explaining? |
| Emerging | What have you enjoyed creating so far, even in private? |
| Established | What do you want to keep or change about your current voice? |
| I'm not sure yet | What would you like help figuring out first? |

After the follow-up, offer **Save and finish** first, then optional sections
for identity details and draft preferences. Allow skipping either section
and revisiting the stage before confirmation. Give everyone the same menu.
Keep the existing summary, explicit yes to save, cancellation and safe file
creation. Explain that the answers remain readable in the local file.

For example, an aspiring creator might save just this much.

```json
{
  "schema_version": 2,
  "stage": "aspiring",
  "discovery_answers": {
    "aspiring": "I enjoy explaining how to grow herbs in small spaces."
  }
}
```

With the basil transcript, the title remains **Grow basil indoors**.
The answer stays out of both drafts. No greeting appears until the creator
chooses both an audience and a tone.

To change stage later, propose a narrow command that saves a new copy.

```bash
.venv/bin/python -m creator_identity profile change-stage garden.json --out next.json
.venv/bin/python -m creator_identity draft examples/basil.json --profile next.json --out-dir drafts/next
```

Show the current stage and ask for a new one. Preserve answers under their
original stage. On returning to a stage, offer to keep or explicitly replace
its answer. Keep all other preferences and the original file intact.
Changing creative direction does not require changing stage.

### Proposed architecture

| File | Change |
| --- | --- |
| `creator_identity/models.py` | Keep the strict four-field B-006 model. Add a versioned partial profile and a shared loader for both formats. |
| `creator_identity/onboarding.py` | Use a stage-to-question mapping and optional sections. Reuse validation, escaped summaries and the B-007 no-overwrite writer. |
| `creator_identity/cli.py` | Route creation, stage changes and draft loading. Keep draft flags stable. |
| `creator_identity/draft.py` | Apply only supplied drafting preferences before constructing the single validated draft. Keep rendering and chapter extraction unchanged. |

Use an explicit version marker so a damaged legacy profile cannot silently
become a partial one. Unversioned input still requires all four legacy
fields. Require integer version 2 for new files. Reject unsupported versions,
unknown keys, nulls, bad types and blank values. Omit skipped fields on save.
An explicitly selected `unsure` stage differs from an omitted stage.

- Allow `aspiring`, `emerging`, `established` and `unsure` as stage values
  and keys for optional discovery answers. Accept a version-only profile.
- Collect `niches`, `personality_traits`, `brand_values`, `writing_preferences`
  and `phrases_to_avoid` as optional lists. Allow empty lists. Trim entries,
  collapse whitespace and reject duplicates ignoring case within each list.
  Collect one entry per prompt so phrases can contain commas.
- Keep the four existing draft preferences optional in version 2. Substitute
  words only when supplied, uppercase only on request and require both
  greeting fields before adding an introduction. Explain incomplete pairs
  in the summary. Never infer missing values from a stage or answer.
- Store only creator declarations. Keep discovery answers, new descriptive
  fields and phrases to avoid out of draft output and diagnostics. Explain
  that these fields are recorded for later use. Phrase checks belong to
  B-019. Evidence, suggestions and approval of recommendations belong to
  [B-033](../BACKLOG.md#b-033-identity-discovery-and-niche-recommendations).

No raw media import, automatic classification, general profile editor,
account access, model calls, new dependencies or web UI. Preserve
[D-002](../DECISIONS.md#d-002-render-both-formats-from-one-validated-draft)
and [D-003](../DECISIONS.md#d-003-apply-explicit-creator-preferences-before-rendering).
The new interview changes the order of prompts. Update scripted examples
and tests explicitly. Existing saved profiles need no migration.

## Approval

The owner approved revision 1 on 2026-12-15 for local implementation.
Commit and push require separate approval.

## Steps and evidence required

Use the locked Python 3.12 environment, synthetic fixtures and fresh temporary
directories. Extend `tests/cli/test_onboarding.py`, `test_cli.py` and
`test_draft.py`. Verify the four backlog criteria in order.

1. **Start anywhere.** Script every stage and check its exact first prompt.
   Exercise skip, unsure, invalid choice and retry. Save with no audience,
   niche or published material. Verify a version-only profile and the example
   above can each produce both draft files offline.
2. **Change direction.** Take an aspiring creator directly to drafting.
   Let an established creator explore a second niche without losing access
   to preferences. Switch stages and back, including from a legacy file.
   Compare all retained fields and original bytes. Repeat decline, EOF,
   interruption, symlink, racing destination and write failure checks.
3. **Preserve uncertainty.** Round-trip zero, one and multiple niches,
   Unicode and multiword values. Check omitted fields stay absent. Test
   invalid versions, malformed lists, duplicate entries and injected
   suggestion fields. Expect invalid files to return 2 and file errors 1.
   Require no partial output or private test markers in diagnostics.
4. **Prove compatibility.** Capture unprofiled, friendly and direct basil
   outputs at `ca44ad7` before application edits. Compare all six files byte
   for byte after implementation. Verify each optional preference alone,
   both greeting fields together and equivalent legacy and versioned inputs.
   Changing only stage or discovery text must leave both files identical.

Update `README.md` and rehearse creation, stage change and drafting with
credentials cleared and network access blocked. Run both validation modes
from [the workflow](../WORKFLOW.md#validate-the-checkout), including CLI
tests, workflow tests and Ruff. Record the versioning decision in
`docs/DECISIONS.md` after approval. Track evidence in this plan,
`docs/BACKLOG.md`, `docs/STATUS.md` and `docs/SESSION_LOG.md`.

## Progress

Planning started on 2026-12-15 at published B-007 commit `ca44ad7` with
only the revised backlog modified. The status snapshot still describes
the earlier B-007 review. Read-only validation passed. B-008 was uniquely
Ready. Reviewed the existing models, prompts, writer, draft logic and tests.
Captured all six basil output files from unchanged B-007 code before edits.
On 2026-12-15, verification with the locked Python 3.12 environment passed.

1. Each of the four starting points prompted its own question. Skipping
   everything saved only the version. Unsure remained an explicit choice.
2. Stage changes preserved earlier answers and source bytes. Switching
   back allowed explicit replacement. Tested a legacy source, two niches,
   decline, EOF, simulated interruption, links and failed or competing writes.
3. Optional fields, Unicode and list checks passed. Malformed inputs,
   unsupported versions, injected suggestions and duplicate entries failed
   safely. A lone audience or tone left the description unchanged.
4. The six new baseline outputs matched the files captured at ca44ad7.
   With credentials cleared, a Python audit hook blocked a control socket
   and detected no network or child process attempts during the README
   walkthrough. Both stages produced identical drafts. All 15 workflow and
   31 CLI tests passed along with Ruff lint and formatting.

Next, review the local changes before committing.
