> Scope: setup and commands. Active rules: docs/RULES.md.

# Kit Builder

**One authoritative route:** docs/RUNBOOK.md ("Current route") + docs/PRODUCTION-LINE.md stations + docs/RULES.md. Kit Builder carries an episode from topic to publication: research, a sourced claim ledger, locked narration, voice, the Frozen Format render and the two-act upload. The front pipeline (`TOOLCHAIN/run.py front`) is only the research sub-route inside that route; TOOLCHAIN/README.md and AGENTS.md are pointers, not second routes.
Reading order: AGENTS.md (one home). Operations: docs/RUNBOOK.md.
Active rules: `docs/RULES.md`; lessons: `docs/experience-journal.jsonl`.
Episode status: `docs/series-catalogue.json` (single live status); pointers: `docs/ADVISOR_HANDOFF.md`. The interface is `HANDOFF_SPEC.md`; setup is here, operations are in `docs/RUNBOOK.md`, and historical state and decisions are at archive tags `archive/closed-packets-2026-12-11` (closed packets) and `archive/pre-simplify3-2026-12-12` (pre-simplify-3 tree).

## Clone and acceptance

Clone the repository (public while the GitHub Actions quota requires it, private again when the quota resets — docs/RULES.md K09; authenticate when prompted, and always for pushes):

```sh
git clone --branch main https://github.com/mojeroshd/kit-builder.git KB_CLEAN
cd KB_CLEAN
```

Prerequisites: Linux x86_64, Python 3.13 with pip, Node 22+, npm and
ffmpeg/ffprobe and OpenSSL; installation and cloning require network access. Run the
bootstrap from the initial kit-builder clone:

```sh
python3 -B scripts/bootstrap_sandbox.py --token-file /path/to/owner-supplied-token-file
```

Omit `--token-file` when `/data/.kit-builder-secrets/setup-token` already
exists. `--workspace /absolute/existing/path` selects another sandbox root;
the command prints its resolved canonical paths. The complete clone and the
external locked dependencies are under `kit-sandbox` there. It safely reuses an
existing owner-only token, never stores credentials in Git configuration, and
uses the local `Notion AI` identity by default (`--git-name` and `--git-email`
identify a different agent). When remote branch heads change, a rerun fetches the new tracking refs; with
unchanged inputs it leaves the workspace unchanged. Existing mismatched or partial
installations stop without deletion. The token belongs to the owner and is never deleted here.

The bootstrap cannot modify its parent shell: source the printed `activate.sh`
in each shell that uses the external Python and Node packages. To run Git with
command-scoped credentials, use the printed helper, for example:

```sh
python3 -B /data/kit-sandbox/kit-builder/scripts/bootstrap_sandbox.py git --repo kit-builder -- fetch origin
```

Use `--workspace` for a nondefault sandbox.
The helper accepts only fetch, pull, push and ls-remote and only supplies the
credential to HTTPS github.com. Run acceptance from the prepared kit checkout:

```sh
source /data/kit-sandbox/activate.sh
cd /data/kit-sandbox/kit-builder
python3 -B TOOLCHAIN/run.py test
```

Provider credentials are verified through their documented
routes by the agent; no owner approval stop exists in
production (only owner act: final viewing, RULES C16);
bootstrap itself does not render or release.

Default acceptance is `python3 -B TOOLCHAIN/run.py test`: it selects the explicitly registered tests (every active registry test carries a `default_acceptance` or `extended_active` profile and reason) plus the research pytest tests. Extended-only tests are retained, not quarantined. The extended command `python3 -B TOOLCHAIN/run.py test --extended` (legacy alias: `--legacy`) selects the full active registry plus the research tests; historical quarantined IDs are excluded from both. Acceptance prints tests_passed/tests_total from the actual report and fails unless they are equal. The legacy manager `run.py check` is isolated and unsupported in this cleaned Phase 1 checkout because historical pinned runtime inputs are absent; `run.py legacy check` reports that status without regenerating assets. EP2 fixtures and the offline EP2 rebuild were deleted in simplify round 3 (2026-12-12); they remain at archive tag `archive/pre-simplify3-2026-12-12`. See `tests/fixtures/README.md`. No paid API is called by the check. For the extended active selection, use `python3 -B TOOLCHAIN/run.py test --extended`; historical `--legacy` remains an alias and does not run quarantined tests. See the audit ledger (archive tag `archive/closed-packets-2026-12-11`) for the same-main failing baseline and exact scope.

## Handoff releases

Legacy only: episodes are produced end to end in this
repository (docs/RULES.md K01); no Studio handoff is the
current route. Historical handoffs verify through
[`HANDOFF_SPEC.md`](HANDOFF_SPEC.md). The frozen
[EP2 handoff v2](https://github.com/mojeroshd/kit-builder/releases/tag/ep2-handoff-v2)
is a historical release; do not replace it. Release assets, not automatic source
ZIPs, carry the verified packages. Export is not factual, artwork, render or
publication approval.

## New topic: research sub-route (part of the one route above)

Use the [episode runbook](docs/RUNBOOK.md) as the first operational read and follow its
state-specific commands and checkpoint instructions (no owner stops; the only owner act is the final viewing, docs/RULES.md C16). Select the top competitor videos for the target query (cap: 5 relevant + 2 outliers, docs/RULES.md K25);
the agent fetches their transcripts directly (origin `agent_fetched`, K25 as
amended 2026-11-19); when agent retrieval fails the failure is recorded and work continues — no owner wait (K25); files the owner volunteers are origin `owner_supplied`. The
hard per-run cap is 10 Groq ASR requests (code refuses
a larger --asr-max-requests); the synthesis cap is in [K06](docs/RULES.md).
Both are subject to the provider free-tier daily limit. The
comment route permits at most 50 requests per video, subject to the total manifest limit and available free-tier quota; this is a route limit, not
a verified provider account limit.
