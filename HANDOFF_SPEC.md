> Scope: contract. Active rules: docs/RULES.md.

> **Legacy release: 1987-black-monday-e1-handoff-v31 (v3.1)** — historical, not in the series catalogue and not the current production route (docs/RULES.md K01). Consumer verification below describes this release (the repo is public while the GitHub Actions quota requires it, private again when the quota resets — docs/RULES.md K09; release assets on a public repo are public). The remaining v2 material is historical.

# Phase 1 → video builder handoff: v3.1, with historical v2 reference

The historical v2 material below describes the K25 exporter, not the v3 format. The EP2 sample (the pre-K25 archive at tag `archive/pre-simplify3-2026-12-12` is an earlier pre-K25 v2 handoff: it has no directing sidecar or visual-intent draft. The original K25 archive is retained at the K25 archive at tag `archive/pre-simplify3-2026-12-12`; the current rebuild is pinned in `docs/BASELINES.md` and distributed through the `ep2-handoff-v2` GitHub Release. Observed keys below were checked by parsing every JSON member of the tracked ZIP; current-only sidecar fields are not observations from that sample. The authoritative executable checks are `front_handoff_v2.py`, `handoff_contract.py`, `directing_inputs.py` and the JSON Schemas included in each bundle. Examples below are fragments, not complete valid payloads. Paths are relative to the ZIP root. Every listed file is required for a new K25 export unless marked conditional; no other ZIP entries are expected. The tracked pre-K25 sample omits the directing sidecar and visual-intent draft and has a different pinned README and shots schema. V1-only compatibility is unverified.

The historical v2 output directory is `HANDOFF_<run_key>_<fingerprint-prefix>/`, containing a deterministic, uncompressed ZIP named after that directory, `CHECKSUMS.sha256` (ZIP hash and manifest hash), copies of `manifest.json`, `README.md`, `GAPS.md`, and a `schema/` copy. The manifest hashes every ZIP member except itself and lists exact byte lengths; the external checksum covers the manifest and ZIP. Verify all hashes and membership, reject duplicate/unsafe paths and encrypted or symlink entries. Do not infer missing source data.

## Consumer verification

For the video builder, the current package is the **`HANDOFF_V31.zip` asset**
on [Release `1987-black-monday-e1-handoff-v31`](https://github.com/mojeroshd/kit-builder/releases/tag/1987-black-monday-e1-handoff-v31),
not GitHub's automatic “Source code” ZIP. **Always use a FULL Git clone of
kit-builder at the pinned commit**, including schemas, contracts and supporting
modules. Never copy individual verifier files: a partial copy failed because a
schema was missing. Do not use a shallow, sparse or partial clone.

The commands below are self-contained. Start in a new empty directory on Linux
with Git and Python 3.13, network access to this repository (public while the Actions quota requires it; authenticate for pushes and whenever prompted), and a
repository-scoped token already supplied in the `KIT_GITHUB_TOKEN` environment
variable, read from the owner-only 0600 setup-token file outside the repository
as required by C13. Do not put the token in a remote URL, command output or this
specification. The verifier itself uses the standard library; the download route
requires no pip installation. All paths below are relative to this empty directory.

### 1. Obtain the full, pinned producer

This pin is the producer commit for `1987-black-monday-e1-handoff-v31`, not a floating `main`.
For another release, use its producer commit and the baseline at that commit.

```sh
set -eu
: "${KIT_GITHUB_TOKEN:?Supply a repository-scoped token in the environment}"
PIN=e4dfe9a15b5c3c7d27372bdba95b7ba4b4fd1559
export PIN
git -c credential.helper= -c 'credential.helper=!f() { printf "username=x-access-token\npassword=%s\n" "$KIT_GITHUB_TOKEN"; }; f' clone https://github.com/mojeroshd/kit-builder.git kit-builder
git -C kit-builder checkout --detach "$PIN"
test "$(git -C kit-builder rev-parse '1987-black-monday-e1-handoff-v31^{commit}')" = "$PIN"
```

### 2A. Download the Release asset (normal route)

The GitHub API resolves the exact asset name. Authentication stays in memory;
redirects to GitHub's signed asset storage do not receive the token.

```sh
python3 - <<'PY'
import json, os, shutil
from pathlib import Path
from urllib import request, parse

class AssetRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        redirected = super().redirect_request(req, fp, code, msg, headers, newurl)
        if redirected is not None and parse.urlsplit(redirected.full_url).hostname != 'api.github.com':
            redirected.remove_header('Authorization')
        return redirected

opener = request.build_opener(AssetRedirect())
headers = {'Authorization': 'Bearer ' + os.environ['KIT_GITHUB_TOKEN'],
           'Accept': 'application/vnd.github+json',
           'X-GitHub-Api-Version': '2022-11-28', 'User-Agent': 'kit-builder-consumer'}
url = 'https://api.github.com/repos/mojeroshd/kit-builder/releases/tags/1987-black-monday-e1-handoff-v31'
with opener.open(request.Request(url, headers=headers), timeout=120) as response:
    release = json.load(response)
assert release['tag_name'] == '1987-black-monday-e1-handoff-v31' and not release['draft']
asset = next(a for a in release['assets'] if a['name'] == 'HANDOFF_V31.zip')
headers['Accept'] = 'application/octet-stream'
with opener.open(request.Request(asset['url'], headers=headers), timeout=120) as response:
    assert response.headers.get_content_type() != 'application/json', 'Expected ZIP asset, not API metadata'
    with Path('HANDOFF_V31.zip').open('xb') as output:
        shutil.copyfileobj(response, output)
assert Path('HANDOFF_V31.zip').stat().st_size == asset['size']
PY
PACKAGE="$PWD/HANDOFF_V31.zip"
export PACKAGE
```

### 3. Verify the package and the baseline

Run this exact producer verification command, followed by the independent
baseline comparison. Do not substitute a verifier copied into Studio.

```sh
python3 -B kit-builder/TOOLCHAIN/SYSTEM/scripts/python/front_handoff_verify.py verify "$PACKAGE" > verification.json
python3 - <<'PY'
import hashlib, json, os, re
from pathlib import Path

# Read the canonical baseline from the SAME pinned clone, never floating main.
baselines = Path('kit-builder/docs/BASELINES.md').read_text()
rows = re.findall(r'^\| 1987 Black Monday E1 v3\.1 handoff \| (\d+) \| `([0-9a-f]{64})` \|$', baselines, re.M)
assert len(rows) == 1, 'Expected exactly one current baseline row; stop if its format changed'
expected_bytes, expected_sha256 = rows[0]
package = Path(os.environ['PACKAGE'])
actual_sha256 = hashlib.sha256(package.read_bytes()).hexdigest()
assert package.stat().st_size == int(expected_bytes), 'Baseline size mismatch'
assert actual_sha256 == expected_sha256, 'Baseline SHA-256 mismatch'
result = json.loads(Path('verification.json').read_text())
assert result['zip_sha256'] == actual_sha256
assert (result['status'], result['files'], result['shots'], result['gap_count']) == ('EXPORTED_WITH_GAPS', 9, 96, 10)
assert result['directing_inputs']['status'] == 'PASS'
print('PASS: baseline matches docs/BASELINES.md; 9 files, 96 shots, 10 gaps; EXPORTED_WITH_GAPS')
PY
unset KIT_GITHUB_TOKEN
```

**Expected success:** both commands exit `0`; the second prints exactly:

```text
PASS: baseline matches docs/BASELINES.md; 9 files, 96 shots, 10 gaps; EXPORTED_WITH_GAPS
```

`verification.json` contains the producer's complete JSON result, including the
ZIP SHA-256 and directing status. A verifier exit `2`, a `FAIL` JSON
error, any assertion failure or a baseline mismatch means **STOP**. A valid
bundle alone is insufficient: its size and SHA-256 must match the current
baseline in `docs/BASELINES.md` **at the pinned commit**. Hash values are owned by
that file and are deliberately not copied into this specification.

The ZIP contains exactly `manifest.json`, `script/locked-script.md`,
`audio/narration.wav`, `timing/timing.json`, `timing/shots.json`,
`directing_inputs.json`, `GAPS.json`, `timing/words.json` and
`evidence/quotes.json`. Read `GAPS.json` before use: this package lists ten owner-approved, handoff-only word-start projections. The listening packet also disclosed CP02's incorrect zero timestamp and the separately identified approximate audio location before acceptance.
Word timing remains a reviewed estimate, not exact measured boundaries. Original
ASR responses and the accepted timing receipt remain unchanged. Verification is
not factual approval, artwork clearance,
render approval or public publication approval. Remove the token from the
environment after use.

### v3.1 contract and implementation

The first real v3.1 export was the private Rehearsal 03 release; the current release is listed above. The version-dispatching verifier recognizes the v3.1 manifest tuple `("timeledger.studio-handoff.v3.1", 3)`. A v3.1 handoff has the seven v3 members plus `timing/words.json` and `evidence/quotes.json` (nine total), each included in the closed manifest and its hash bindings. Unknown members are rejected. Historical v3 packages retain their original verification rules.

`timing/words.json` uses the frozen v2 words schema: `words[]` derives from the state-bound accepted `in_audio_words` list, not the raw ASR file. When explicitly owner-approved and recorded in `GAPS.json`, the isolated v3.1 route may project bounded backward starts for handoff only; all other word fields remain unchanged. The raw ASR responses and accepted timing receipt are not changed. Its additional fields are `alignment_status`, `estimated`, `measured_exact_boundaries`, `exact_word_boundaries_verified`, `timing_acceptance` and `accepted_precision_limits`, copied from the accepted timing and review evidence. A confirmed review is not proof of measured word boundaries. Words starting after the WAV duration are rejected.

`evidence/quotes.json` contains `schema`, the existing v2-shaped `ledger`, and `shots[]` with `shot_id`, `claim_id`, `quote`, `source_title`, `page` and `source` (the ledger's `refs`, `urls`, `capture_files`, `capture_sha256`, `locator`). Only text recorded after the ledger's explicit `exact quote: ` marker is projected as a quotation; no other text is inferred. A missing quote is `null` with a corresponding `GAPS.json` entry. Source titles and pages are `null` unless separately recorded. The verifier checks the projection against the included ledger; authenticity still depends on the producer's pinned archive and source records.

For v3.1, each shot’s `visual_intent` is a non-`none` lowercase underscore marker bound through the sidecar to that shot’s exact narration sentence: `stock_exchange` is a valid marker; the prose sentence `Show stock exchange` is not accepted by this field. This field contract does not turn a marker into a sourced asset or a rights clearance. Studio pre-lock availability input may separately use prose intent; do not confuse that input with the v3.1 field.

The versioned `front handoff-v31` route uses the isolated `front_handoff_v31_export.py` by default; the existing v2 `front handoff` route remains unchanged. Its first real gated export passed with the owner-approved six quotation gaps. This v3.1 export route is legacy, not the Frozen Format production route: its historical consent/approval receipts are record fields of that era and create no owner stop for current production (docs/RULES.md C16 — the only owner act is the final viewing). No media render or release is authorized by handoff verification.

## Core interchange and evidence

### `GAPS.json` — JSON

Required `schema`, `gaps`; each gap has `claim_id` (nullable), `field`, `reason`. The array can be empty. Observed top-level keys: `gaps`, `schema`.

Example: `{"schema": "timeledger.studio-handoff.v2.gaps"}`

### `GAPS.md` — UTF-8 Markdown

Human-readable listing of the same gaps; no structured fields.

Example: `# Explicit handoff gaps`

### `README.md` — UTF-8 Markdown

Versioned contract guidance followed by the package-specific GAPS.md appendix; no structured fields.

Example: `# TimeLedger Studio handoff v2: sentence shots`

### `audio/narration.wav` — WAV, uncompressed PCM

The accepted narration master; duration and audio properties agree with episode/clock and accepted timing. No structured text fields.

Example: `PCM WAV; EP2: 24,000 Hz, mono, 16-bit, 395.96 seconds`

### `claims/ledger.json` — JSON

See ledger schema required paths below. `quantities` can be null for legacy projections; missing values are documented as gaps, not invented. Observed top-level keys: `claims`, `schema`.

Example: `{"schema": "timeledger.studio-handoff.v2.ledger"}`

### `claims/source-ledger.csv` — UTF-8 CSV

Mandatory unique header columns `claim_id`, `claim`; nonempty unique IDs and claims. `narration_mappings_json` is required by v2 export and must match sentence-to-claim mappings; `quantities_json`, when present and nonempty, is an array of `{kind,value,unit,literal}`. Other original columns are preserved, with gaps reported.

Example: `claim_id,claim\nC01,The Four-Party Agreement was made in 1929.`

### `directing/PLATE_CATALOG.txt` — UTF-8 text

Required source plate catalogue, exactly hash-bound in sidecar and manifest. No general row schema; preserve literal bytes and clearance restrictions.

Example: `PLATE CATALOG — choose by what the plate actually depicts.`

### `directing/owner-request.txt` — UTF-8 text; CONDITIONAL

Included only when project-root `K25_OWNER_REQUEST.txt` exists. Records the owner instruction; not authenticated consent or approval.

Example: `Owner request recorded from current Notion chat on 2026-11-04.`

### `directing/validation.json` — JSON

Computed validation report, must equal verifier recomputation. Current K25 fields (not present in the tracked sample): `boards`, `entities`, `labels`, `limits`, `missing_plates`, `schema`, `shots`, `status`, `unmatched_word_entries`, `warnings`.

Example: `{"boards": 23}`

### `directing_inputs.json` — JSON

Required in every new K25 export. `schema`, `run_key`, `bindings`, episode `entities`, `plate_needs`, and one `shots` row per shot. Each row has `shot_id`, `board_id`, `labels`, `entities`, `numbers`, `visual_intent`. Each label has `label_id`, `text`, `source`, `anchor`, `word_index_range`; entity links have `label_id`, `entity_id`, `literal`, `plate`; numeric links identify label, shot-mapped claim and ledger quantity. See constraints below and validator for full details. Current K25 fields (not present in the tracked sample): `schema`, `run_key`, `word_indexing`, `bindings`, `authority`, `provenance`, `entities`, `plate_needs`, `shots`.

Example: `{"schema": "timeledger.directing-inputs.v1"}`

### `episode.json` — JSON

See episode schema requirements below; identity and clock must equal the manifest, with render and publication approval false. Observed top-level keys: `clock`, `kreuger_legacy_exception`, `language`, `master_sha256`, `project_id`, `publication_approval`, `render_approval`, `run_key`, `schema`, `script_sha256`, `text_lock_sha256`, `timing_acceptance`, `timing_precision`, `timing_sha256`, `title`, `words_sha256`.

Example: `{"kreuger_legacy_exception": false}`

### `evidence/audio-intake-receipt.json` — JSON

At export `master.sha256`, `files_sha256.words.json` and `files_sha256.timing.json` must match the delivered master, words and owner timing. Preserve the full recorded object. Observed top-level keys: `schema`, `origin`, `provenance`, `voice_direction_requested`, `master`, `files_sha256`, `narration_export_sha256`, `previous_master_sha256`, `master_policy`.

Example: `{"schema": "ledger.owner-audio-receipt.v1"}`

### `evidence/duration-plan.json` — JSON

Hash-bound duration plan; preserve the full record. Sample fields are observed, not a separate published schema. Observed top-level keys: `audience_promise`, `causal_answer`, `editorial_checks`, `ending_purpose`, `ending_seconds`, `evidence_boundary`, `limitations`, `pacing`, `policy`, `position`, `runtime_reason`, `schema`, `scope_split_decision`, `script_content_sha256`, `sections`, `spoken_sha256`.

Example: `{"audience_promise": "Follow the money, decisions and the public burden while distinguishing documented evidence from unproved causal attribution."}`

### `evidence/narration-export.json` — JSON

Requires `schema=ledger.narration-export.v1`, `script_file`, `script_sha256`, and `text_lock.text_lock_sha256` / `text_lock.spoken_sha256`. Preserve full export evidence. Observed top-level keys: `aliases_sha256`, `binding`, `converter`, `narration_sha256`, `readings`, `schema`, `script_file`, `script_sha256`, `shots`, `shots_sha256`, `text_lock`, `voice_direction_sha256`.

Example: `{"aliases_sha256": "ca3d163bab055381827226140568f3bef7eaac187cebd76878e0b63e9e442356"}`

### `evidence/text-audit.json` — JSON

Hash-bound owner text-review audit; preserve the full record. Sample fields are observed, not a separate published schema. Observed top-level keys: `duration_plan_sha256`, `limitations`, `owner_stage_review`, `producer_id`, `publication_authorized`, `result`, `reviewer_id`, `scope`, `script_content_sha256`, `spoken_sha256`.

Example: `{"duration_plan_sha256": "edc99ad6be425ed938d2648f5f014af836b1fa778337cc09954c7bb578765d08"}`

### `evidence/timing-confirmation.json` — JSON

Requires `schema=reviewed-estimate@1`, `evidence_basis=owner-listening-checkpoints@1`, `status=CONFIRMED`, empty `blocked_shots`, `bindings` for script, text_lock, narration_script, narration_export, `spoken_sha256`, `audio_sha256`, `master_binding`, `timing_sha256`, and `source_report` hash bindings. Preserve the full recorded object. Observed top-level keys: `schema`, `evidence_basis`, `status`, `run_key`, `project_relative_host`, `bindings`, `spoken_sha256`, `narration_script_sha256`, `audio_sha256`, `master_binding`, `timing_sha256`, `checkpoints`, `results`, `results_sha256`, `blocked_shots`, `passed_shots`, `owner_confirmation_source`, `source_report`, `verbatim_user_message`, `recorded_at`, `exact_word_boundaries_verified`, `current_source_produced_reviewed_video`, `publish_ready`, `accepted_precision_limits`, `authentication`.

Example: `{"schema": "reviewed-estimate@1"}`

### `evidence/timing-state.json` — JSON

`schema=ledger.production-state.v1`, `state=TIMING_ACCEPTED`, nonempty `evidence` path→hash map and a verified `seal` are required at export; original project paths are provenance, not necessarily bundled paths. Observed top-level keys: `schema`, `state`, `updated_at`, `writer`, `evidence`, `counters`, `extra`, `history`, `seal`.

Example: `{"schema": "ledger.production-state.v1"}`

### `manifest.json` — JSON

Required fields are defined by `schema/manifest.schema.json`; see its required paths below. `files` maps every other member to `bytes` and `sha256`; `inputs` pins project sources; `gaps` and `gap_count` must agree with GAPS.json. Observed top-level keys: `authority`, `episode`, `files`, `gap_count`, `gaps`, `input_fingerprint`, `inputs`, `producer`, `schema`, `schema_version`, `self_hash_policy`, `source_captures`, `status`.

Example: `{"authority": "No render, review, factual-truth or publication approval is created"}`

### `script/locked-script.md` — UTF-8 Markdown

The exact Text Locked script. No machine field list; bytes must match `episode.script_sha256`, sentence-spec rendering, narration/export and lock.

Example: `# 01_SCRIPT`

### `script/narration-script.txt` — UTF-8 text

Locked narration export; preserve wording. No structured fields; hash-bound through narration-export and timing-confirmation.

Example: `In 1929, Standard Oil's Jersey group paid IG Farben more than US$35 million for patent rights. The deal linked an American oil group and a German chemical compa`

### `script/sentence-spec.json` — JSON

Reviewed draft specification. Its rendered bytes must equal locked-script.md; its ordered sentence IDs, text, beat and claim mappings derive spans and shots. Sample top-level keys listed below; exact producer-specific validation is in `front_text.py`. Observed top-level keys: `beats`, `editorial`, `producer_id`, `revision`, `speech_metadata`, `title`.

Example: `{"producer_id": "kitbuilder_ai"}`

### `script/text-lock.json` — JSON

`state` must be `TEXT_LOCKED`; `spoken_sha256` binds narration; `audit.file` references audit. Script, lock and duration-plan hashes must agree. Other observed keys listed below. Observed top-level keys: `duration_plan_sha256`, `state`, `spoken_sha256`, `script_content_sha256`, `audit`.

Example: `{"duration_plan_sha256": "edc99ad6be425ed938d2648f5f014af836b1fa778337cc09954c7bb578765d08"}`

### `script/visual-intent-draft.md` — UTF-8 Markdown

For a successful new export, `DRAFT_SCRIPT_v2.md` must supply a unique, ordered exact-sentence match and non-`none` intent for every shot; each sidecar row must match its shot. The intermediate mapping defaults to `none` if the draft is absent, but the required sidecar rejects it. The tracked pre-K25 EP2 ZIP has neither the draft, shot intents, nor the sidecar; the current EP2 project has 81 non-`none` intents. No fixed machine fields.

Example: `# Episode 2 — Draft script v2`

### `timing/owner-timing.json` — JSON

See owner-timing schema below; timing and hash must match master and accepted timing. Observed top-level keys: `fps`, `duration_seconds`, `total_frames`, `audio_sha256`, `timing_source`, `asr_model`, `listening_review_required`, `rounding_rule`, `generated_at`, `shots`, `audio`, `notes`.

Example: `{"fps": 30}`

### `timing/shots.json` — JSON

See shots schema below. Frame windows are contiguous, start-inclusive/end-exclusive; claim IDs are from the approved sentence spec. Observed top-level keys: `clock`, `frame_interval`, `schema`, `shots`.

Example: `{"frame_interval": "[start_frame,end_frame)"}`

### `timing/spans.json` — JSON

See spans schema below. Ordered spans represent approved sentence shots. Observed top-level keys: `spans`.

Example: `{"...": "..."}`

### `timing/timing.json` — JSON

See accepted-timing schema below. Seconds and frame windows must agree with owner timing. Observed top-level keys: `schema_version`, `run_key`, `fps`, `estimated`, `alignment_status`, `timing_basis`, `timing_policy`, `stitch_gap_ms`, `audio`, `spans`, `notes`, `owner_package_timing_sha256`.

Example: `{"schema_version": "1.0"}`

### `timing/words.json` — JSON

See words schema below. Each word has start/end seconds; optional `shot_id` and `matched` do not certify exact boundaries. Observed top-level keys: `words`.

Example: `{"...": "..."}`

## Embedded JSON schemas

Each of the following JSON files is required and present in the tracked sample. Each has these observed top-level keys: `$id`, `$schema`, `additionalProperties`, `properties`, `required`, `type`. Its example gives the `$id`; `required` paths below are from the tracked sample, including nested object/array requirements; additional type, enum, nullability and constraints are in the embedded schema itself. `[]` denotes an array item. These files describe the corresponding payload, not extra sample data.

- `schema/accepted-timing.schema.json` — JSON Schema; required fields: root: schema_version, run_key, fps, estimated, alignment_status, timing_basis, timing_policy, stitch_gap_ms, audio, spans, owner_package_timing_sha256; root.spans[]: shot_id, start_frame, end_frame, start_seconds, end_seconds, narration. Example `$id`: `urn:timeledger:studio-handoff:v2:accepted-timing`.
- `schema/episode.schema.json` — JSON Schema; required fields: root: schema, run_key, project_id, title, language, clock, script_sha256, text_lock_sha256, master_sha256, timing_sha256, words_sha256, kreuger_legacy_exception, timing_precision, timing_acceptance, render_approval, publication_approval; root.clock: fps, total_frames, duration_seconds, sample_rate, channels, sample_width_bytes; root.timing_precision: estimated, alignment_status, timing_basis, timing_policy. Example `$id`: `urn:timeledger:studio-handoff:v2:episode`.
- `schema/ledger.schema.json` — JSON Schema; required fields: root: schema, claims; root.claims[]: claim_id, text, source, limitations, quantities, evidence_status, scope_basis, contradictions, sentence_id, sentence_text, source_row, original_fields, shot_ids; root.claims[].source: refs, urls, capture_files, capture_sha256, locator. Example `$id`: `urn:timeledger:studio-handoff:v2:ledger`.
- `schema/manifest.schema.json` — JSON Schema; required fields: root: schema, schema_version, status, input_fingerprint, producer, episode, inputs, files, gaps, gap_count, source_captures, authority, self_hash_policy; root.episode: run_key, project_id, title, language, clock, script_sha256, text_lock_sha256, master_sha256, timing_sha256, words_sha256, kreuger_legacy_exception, timing_precision, timing_acceptance, render_approval, publication_approval; root.episode.clock: fps, total_frames, duration_seconds, sample_rate, channels, sample_width_bytes; root.episode.timing_precision: estimated, alignment_status, timing_basis, timing_policy; root.gaps[]: claim_id, field, reason; root.producer: name, version, source_sha256, base_checkpoint_sha256. Example `$id`: `urn:timeledger:studio-handoff:v2:manifest`.
- `schema/owner-timing.schema.json` — JSON Schema; required fields: root: fps, duration_seconds, total_frames, audio_sha256, timing_source, shots; root.shots[]: shot_id, start_frame, end_frame, start_seconds, end_seconds, narration. Example `$id`: `urn:timeledger:studio-handoff:v2:owner-timing`.
- `schema/shots.schema.json` — JSON Schema; required fields: root: schema, frame_interval, clock, shots; root.clock: fps, total_frames, duration_seconds, sample_rate, channels, sample_width_bytes; root.shots[]: shot_id, start_frame, end_frame, start_seconds, end_seconds, narration, claim_ids. Example `$id`: `urn:timeledger:studio-handoff:v2:shots`. The current K25 schema additionally requires `visual_intent`; the tracked pre-K25 sample schema does not.
- `schema/spans.schema.json` — JSON Schema; required fields: root: spans; root.spans[]: shot_id, narration. Example `$id`: `urn:timeledger:studio-handoff:v2:spans`.
- `schema/words.schema.json` — JSON Schema; required fields: root: words; root.words[]: word, start, end. Example `$id`: `urn:timeledger:studio-handoff:v2:words`.

## Cross-file invariants and operational limits

- Every shot maps one ordered sentence to contiguous frames `[start_frame,end_frame)`, with matching owner and accepted seconds/frames; each is at most 30 seconds. Total frames, WAV duration and the clock agree. The words array is chronologically ordered and tied to the master; optional `shot_id` must refer to a known shot.
- Directing bindings pin run key and SHA-256 hashes of locked script, normalized shots, words, ledger JSON and plate catalog. Labels are exact narration or claim substrings with a spoken narration anchor, 2–5 whitespace-separated words. Character and global word-index ranges are zero-based `[start,end)`; no label can use `matched:false` words or conflict with a shot. Episode entities map consistently to catalog plates; `MISSING` requires a description and a plate-needs entry. Numeric labels must link to a mapped claim and an exact compatible ledger quantity. Board sizes outside 3–5 warn. The EP2 B1_C5 three-label exception is specific to the explicit request.
- `GAPS.json` is authoritative about declared incompleteness; EP2 has one missing source-URL gap. Source captures are reference metadata, not included or verified. Timing is owner-confirmed, not proof of exact alignment; pending plates are not owner-cleared. Export is not factual, artwork, render or publication approval.
- Evidence files without embedded schemas are retained in their complete original form. The exporter checks specific bindings described above, but this analysis cannot assert a complete stable field schema for them; consumers should preserve unknown fields and treat them as evidence, not invent required values.
