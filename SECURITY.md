# Security Policy & IAM Guardrails

Creator Identity drafts YouTube metadata offline and offers optional OpenAI summaries. The
repository owner controls access and publication. The [agent instructions](AGENTS.md)
and [development workflow](docs/WORKFLOW.md) define the approval process.

## Reporting a security issue

**Keep vulnerability details, credentials and personal data out of public
issues, pull requests and comments.**

1. If GitHub offers **Report a vulnerability** on the repository's
   [security page](https://github.com/Shereefo/creator-identity/security),
   follow [GitHub's private reporting instructions](https://docs.github.com/en/code-security/how-tos/report-and-fix-vulnerabilities/report-privately).
2. If the form is unavailable, [open an issue](https://github.com/Shereefo/creator-identity/issues/new)
   asking only for a private security contact. A suitable message is
   “How can I contact the maintainer privately about a security concern?”
3. Once a private channel is available, share the affected version or commit,
   likely impact and steps to reproduce with synthetic data. Redact logs and
   omit live credentials, private files and channel identifiers.

If a credential you control was exposed, [revoke or rotate it with its provider](https://docs.github.com/en/code-security/tutorials/remediate-leaked-secrets/remediating-a-leaked-secret)
immediately. Deleting the file alone does not revoke a credential.

## Trust boundaries

- **Repository owner.** Approves each commit and each push separately.
  Creating a remote or changing repository settings or visibility also
  requires explicit approval.
- **Coding agent (Codex).** Work on one approved item at a time. Use
  synthetic data and test environments. Never access corporate tenants,
  production credentials or live creator accounts. These are operating
  rules. The workflow allows an explicitly approved push to `main` and
  does not require a feature branch or pull request.
- **Local application.** `python -m creator_identity draft` reads a
  timestamped JSON transcript and an optional local profile. It uses
  [Pydantic models](creator_identity/models.py) to validate the data and
  writes `draft.json`, `draft.md` and `profile-reference.json` to a new
  directory. Separate commands import notes and captions, manage profiles
  and discovery collections, and analyze selected sources.
- **Media tools.** Optional [local analysis](docs/B-012-media-walkthrough.md)
  runs FFmpeg, ffprobe, whisper.cpp and Tesseract as needed. Use trusted
  executables on `PATH` and a trusted local model. Setup can require
  downloads. The CLI does not impose an operating-system network sandbox.
- **External services.** The [optional summary command](README.md#preview-a-summary-request)
  can send selected text to OpenAI. Other workflows require no provider
  key. There is no YouTube connection, video upload or channel write.

## Agentic development guardrails

- Review security-sensitive changes separately. Check which identity acts,
  what it can read or change, which operations are denied and what data
  could leave the machine. Treat transcripts, retrieved content and tool
  output as untrusted data. Only application controls authorize actions.
- After [setup](README.md#setup), run `bash tools/validate.sh` locally.
  The workflow and CLI tests use Python's `unittest`. Ruff checks lint
  and formatting. The checks run offline without live credentials.
- Explain new dependencies during review. Review changes to
  [`pyproject.toml`](pyproject.toml) and [`requirements.lock`](requirements.lock).
  Install locked Python packages with `pip install --require-hashes -r requirements.lock`.
  Review optional native tools and model files separately.
- Before a public push, run a local secret scan and manually inspect the
  tracked files and outgoing history, including deleted content, commit
  metadata, fixtures and examples. Present the commit, destination,
  refs and findings to the owner before requesting push approval.

## Secrets and creator data

Keep credentials, tokens and personal channel data out of Git, logs,
examples and test fixtures. **The repository's [ignore rules](.gitignore)
do not cover `.env` files.** Keep secrets outside the checkout. Use only
placeholder values in documentation.

Keep personal media, profiles, discovery collections and evidence reports
in a private location. Review commands can print their contents. Inspect
drafts before sharing and keep `profile-reference.json` private. It can
contain a profile filename and SHA-256 fingerprint. A fingerprint checks
for matching bytes and cannot authenticate an edited record.

## External summary boundary

Only the local operator can authorize a send. Neither a source permission,
a saved profile nor a model reply supplies that approval. Preview works
offline. The summary command requires both `--openai` and a new `SEND`
after each selection. The private terminal displays eligible values and
the complete escaped JSON body. Do not log, redirect or share that output.

The CLI reads `OPENAI_API_KEY` after confirmation. Use a dedicated test
project with only the access needed to create responses. The application
cannot enforce project ownership or spending limits. Scope credentials to
the provider process. Never use production credentials or personal data
during development. Obtain separate approval before live testing.

The direct HTTPS client sends the authorization header and approved body
to `api.openai.com/v1/responses`. It uses system trust roots and hostname
verification. It ignores proxy and base URL options, follows no redirects
and makes no automatic retries. A trusted host and certificate store are
required. Avoid HTTP tracing. Sending can incur costs or expose identifying
details within selected text. [OpenAI data controls](https://developers.openai.com/api/docs/guides/your-data)
describe possible retention even with response storage disabled.

Only an explicitly selected subset of confirmed values and eligible
project text is serialized. The provider receives no automatic attachment,
profile reference or tool access. The CLI checks the reply structure,
limits its size and displays a single unverified paragraph. It cannot
guarantee accuracy. Delivery can be uncertain after interruption or timeout.
Record test approval and call count separately without request contents.
See the [offline review evidence](docs/plans/B-016-ai-provider-integration.md#progress).

## Least privilege for future integrations

- Before enabling a provider or channel connection, identify the data
  owner, show what will be shared and obtain consent. Start with the
  minimum read-only access. Separate credentials by environment and
  require explicit human approval for each external write or publication.
  Record who approved and performed the action without logging secrets.
- If GitHub Actions workflows are added, declare minimum token permissions,
  default to read-only access and avoid long-lived secrets. No Actions
  workflows are currently checked in.
- Verify Dependabot alerts, secret scanning and push protection in the
  repository settings before relying on them. Keep the local publication
  review in place regardless of those settings.
