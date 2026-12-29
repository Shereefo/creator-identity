# B-016 · AI provider integration

## Scope and revision

Revision 1 of [B-016](../BACKLOG.md#b-016-ai-provider-integration) adds
one optional OpenAI connection. A creator selects confirmed brief values
and project excerpts, inspects the full request content and approves a
single send. Display one short summary in the private terminal for review.
The connection starts disabled. Offline drafting remains independent.

Keep the boundaries in [D-002 through D-010](../DECISIONS.md) and the
[security policy](../../SECURITY.md#least-privilege-for-future-integrations).
The local creator chooses what leaves the device. The application controls
the destination and actions. Project permission alone never authorizes
external sharing. Neither source text nor a model reply can grant consent.

Exclude other providers, raw uploads, automatic extraction, direct profile
or discovery imports, recommendation reports, persistent conversations,
background requests, tools, publishing and channel access. No profile,
stage, chapter, brief, evidence or draft changes. Personalized titles,
descriptions and chapters belong to B-017. No live API test is part of
the offline acceptance criteria.

## Approval

The owner approved implementation of revision 1 on 2026-12-28 for one
optional OpenAI connection, per-send approval and local summary review. A live synthetic test requires
separate explicit approval. Commit and push decisions remain separate.

## Steps and evidence required

### 1. Keep the provider optional

Register a separate command in `creator_identity/cli.py` and implement
selection and prompts in `creator_identity/provider_cli.py`. Example
proposal with private local paths

```bash
.venv/bin/python -m creator_identity provider preview --brief brief.json --evidence project.json
.venv/bin/python -m creator_identity provider summarize --openai --brief brief.json --evidence project.json
```

Accept either or both inputs once. Preview must work offline without a
key. Summarize requires explicit enablement for this invocation and the
separate confirmation in step 2. A configured key alone enables nothing.
Keep existing commands free of provider initialization and key lookup.

Isolate the request builder, response parser and injectable transport in
`creator_identity/provider.py`. Prefer the Python standard library and
existing Pydantic dependency. Propose one fixed HTTPS POST to
`api.openai.com/v1/responses` with certificate verification, no redirects,
ambient proxies, automatic retries or endpoint overrides. Recheck the
[developer quickstart](https://developers.openai.com/api/docs/quickstart)
and [Structured Outputs guide](https://developers.openai.com/api/docs/guides/structured-outputs)
during implementation. Choose and document one compatible model before
approval of any send. No model name or URL may come from input records.

Tests in `tests/cli/test_provider.py` must prove preview, disabled mode
and existing commands make zero provider calls. A missing key must leave
local drafting usable. Compare all nine default, friendly and direct basil
draft files byte for byte with a Git archive of `9946afe`.

### 2. Select, preview and authorize exactly once

Read explicitly supplied regular files via `sources.regular_file`. Validate
with `brief.Brief` and `evidence.Report`. Check project purpose and project
or shared permissions. When both inputs carry related report or source-list
fingerprints require matching bytes or digests. Explain when a manual
brief has no link. Never follow embedded paths or treat a digest as proof
of authenticity.

- Start with nothing selected. Offer individual resolved field values
  whose decision is confirmed and no longer pending, plus an explicitly
  entered duration. Never send alternatives or a deferred previous choice.
- Offer individual project passages from notes, captions, transcribed
  speech and recognized image or frame text. Keep source locations and
  timing uncertainty visible locally. Exclude discovery-only material,
  context-only metadata, unresolved conflict alternatives and superseded
  text. Use a confirmed brief correction when a conflict was corrected.
- Keep filenames, paths, hashes, profile references, private metadata,
  raw audio, images and videos out of the transmitted body. An excerpt
  can itself contain identifying information. Make every selected string
  visible and removable. Reject empty, duplicate, unknown or oversized
  selections without silently truncating.
- Freeze the exact UTF-8 JSON body once. Show escaped content, fixed
  instructions, schema, model, destination, size and limits. Never print
  authorization headers. Explain possible charges and provider handling.
  Request `store: false`. The [OpenAI data controls guide](https://developers.openai.com/api/docs/guides/your-data)
  describes separate abuse monitoring retention. Do not promise zero retention.
- Only explicit confirmation after preview authorizes one request.
  Changes require a new preview and approval. Blank input, refusal,
  cancellation, interruption or end of input send nothing. Read a
  test-only `OPENAI_API_KEY` from the process environment only for an
  approved send. No key arguments, dotenv loading or secret files.

Use synthetic sentinel values for eligible and excluded data. Capture
the simulated transport body and compare it byte for byte with the
preview. Verify one call on approval and zero on denials, stale pairs,
wrong-purpose reports, malformed records, symlinks and invalid choices.
Test a changed file after preview and instruction-like text in every input.
Only the reviewed snapshot may leave the process.

### 3. Show a short reviewable result

Ask for a single plain-language summary of the selected text. Use strict
structured output with one required summary string and no extra fields.
Proposed limits are 32 KiB for the request body, 256 KiB for the response,
a 30-second deadline and 600 characters for the displayed summary.
Expose these limits in help and documentation. Reject overflows.

Validate the completed response envelope and content locally. Distinguish
refusal, incomplete output and unexpected actions from a valid summary.
Reject empty, malformed, multiple or unsafe results. Show escaped plain
text labeled as AI-generated and unverified. Never execute links, commands,
markup or tool requests. No automatic saves or changes to input records.

Test a valid simulated response, Unicode and embedded instructions.
Verify exactly one summary appears only on success. Check that inputs and
the directory contents remain unchanged. Exercise refusal, extra fields,
invalid encoding, truncated output and response limits.

### 4. Verify failures and review security separately

Simulate missing authorization, authentication failure, rate limiting,
redirects, timeout, connection and certificate errors, service failure and
malformed replies. Return a useful fixed message and a nonzero status.
Tell the creator how to continue with the local draft command. Never retry
silently. A timeout may follow delivery. Explain that uncertainty.
Check stderr, diagnostics and files for leaked keys, prompts, input
sentinels, response bodies, raw exceptions and paths. Intentional private
previews and validated summaries are separate from diagnostics.

Update `README.md` and `SECURITY.md` for actual behavior, data recipients,
test credentials, review responsibilities and limitations. Record the
new external boundary in an append-only decision in `docs/DECISIONS.md`.
Review separately who authorizes the call, how the credential is scoped,
where data goes, what is excluded, denial behavior and external effects.
Use a local operator attestation with a synthetic run ID, approval outcome
and attempted call count for review evidence. Keep source content and
credentials out of the record.

Use locked Python 3.12 and synthetic fixtures. Run focused provider tests,
a network-blocked walkthrough with a fake transport, a file and process
access audit, both validator modes and a final diff review. Require all
tests and both Ruff checks to pass. Record actual counts, baseline results
and security findings. No CI key or external account is required.

**Separate live gate.** Before any live test, present the exact synthetic
payload, model, destination, cost bound, test identity and security review
for explicit owner approval. Use only a dedicated test project, never
production credentials. Record live verification as **not run** until
separately approved and observed. Offline simulations cannot establish
live compatibility, provider availability or account behavior.

## Progress

Planning verified B-015 at `9946afe` on GitHub and a unique Ready entry.
Current briefs can retain previous choices on pending fields. Project and
discovery reports share a schema, so the purpose check is essential.
The existing CLI has no provider integration. No API request or credential
access occurred during planning.

On 2026-12-28 the first 15 focused Python 3.12 tests passed. A simulated
transport received exactly the frozen preview once, even after an input
changed. Disabled mode, missing approval, private failures, timing limits,
source conflicts and output validation passed. Two further checks covered duplicate
material, embedded commands and interruption by the deadline alarm.
Both validator modes passed on 2026-12-28 with Python 3.12.0, 15 workflow
tests, 152 CLI tests and both Ruff checks. Default, friendly and direct
basil drafts matched all nine files from a Git archive of 9946afe.

### Separate security review and simulated operator record

Reviewed the credential boundary, selection logic, transport, diagnostics,
file access and documentation against D-011. The operator was Codex using
a synthetic terminal script and a fake transport. No human consent or live
authorization is represented by these simulated decisions.

| Run | Simulated operator action | Key stub calls | Transport stub calls |
| --- | --- | ---: | ---: |
| P16-01 | Offline preview | 0 | 0 |
| P16-02 | Declined after preview | 0 | 0 |
| P16-03 | Approved displayed bytes | 1 | 1 |

Python audit hooks denied sockets, child processes and writes during each
command. The first audit included Python module loading. Repeating after
importing the CLI isolated application data access to the two supplied
synthetic records. Files were unchanged. Only the selected field and
excerpt entered the simulated payload, even with instruction-like text.
No real key lookup, HTTP request or provider charge was involved.

The live path uses the fixed GPT-5.4 mini snapshot documented in the
README. Tests with a mocked HTTPS connection checked method, host, path,
certificate settings, bounded reads, alarm cleanup, denied access, service
errors and redirects. The review also checked failures for private text,
keys and paths. Trusted runtime, terminal, account scope and certificate
store remain operator responsibilities. The CLI cannot prove a key belongs
to a test project or detect every sensitive detail inside selected prose.

All four offline criteria are complete. Live synthetic testing is **not
run**. Model access, provider behavior and costs remain unverified. Next
action is owner review for commit approval. Live test and push approvals
remain separate.
