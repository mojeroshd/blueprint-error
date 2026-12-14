> Scope: pins. Active rules: docs/RULES.md.

# Handoff acceptance baselines

Historical pins only (audit 2026-12-12): the EP2 fixtures and the offline rebuild route were deleted in simplify round 3; the bytes live at archive tag `archive/pre-simplify3-2026-12-12`. Nothing below is a live acceptance route.

## 2026-11-04 UTC — visual_intent contract clarification

The change clarifies the `visual_intent` contract and does not change exporter logic, data, timing or schema. The original owner-supplied K25 archive is retained as the archive tag `archive/pre-simplify3-2026-12-12` (EP2 fixtures deleted simplify round 3). Its SHA-256 and size are pinned below; it was verified with its own tools at the time. The current verifier is not required to accept this historical K25 archive. The earlier pre-K25 archive remains byte-unchanged at the pre-K25 archive at tag `archive/pre-simplify3-2026-12-12`.

| Archive | Bytes | SHA-256 |
| --- | ---: | --- |
| Old owner-supplied K25 | 19632930 | `6d5eaecc9a5d4065d222d8ad2f6347e45f8da66e48a583b8c242620db22bf2f2` |
| New document-only acceptance baseline | 19633404 | `05b3d4266481a1e1ee9cdd79476f34033e067dd630caf672c441ea238d4e40a4` |

The new baseline is an offline rebuild, not the original owner-supplied attachment. Acceptance exports it in a disposable copy, verifies it with the current verifier, and checks its exact SHA-256 and size.

### Entry-level diff

All 36 entry names were compared, together with uncompressed size, SHA-256 and actual bytes. The other 34 entries are byte-identical, including script, WAV, timing, words, ledger, directing inputs, evidence and schemas. The only differences are:

| Entry | Old bytes | New bytes | Old SHA-256 | New SHA-256 |
| --- | ---: | ---: | --- | --- |
| `README.md` | 6269 | 6743 | `14976eb22e193a92bec45bc35605176668394ed64393ca88aaa1b7f243df938d` | `4f098c623fa7f158239f96247972e1588d11d7ba0c3387f984cd898bcb95b804` |
| `manifest.json` | 11303 | 11303 | `6004ab41dcb05e4049dbb8321741f4262437b7f982d1887449e208018ccae7ce` | `530bf5e81562dbab324b1f3d345840d34bce3d4ae1950f2b51d3b3004144451a` |

### Complete JSON-level manifest diff

- `/files/README.md/bytes`: `6269` → `6743`
- `/files/README.md/sha256`: `14976eb22e193a92bec45bc35605176668394ed64393ca88aaa1b7f243df938d` → `4f098c623fa7f158239f96247972e1588d11d7ba0c3387f984cd898bcb95b804`
- `/input_fingerprint`: `2660c76c3e71e48f56116e8d8f0c5c1a8378f66ee6c9ae86dfd57cc4e11ecc86` → `ff0545fa4be9d99b489d573793f495a58f2bdc200123af7e69e14c4affd0f40c`

No other manifest field changed; in particular `producer.source_sha256` remained `3e7d1ddd923659d87430a390113891b3bf8fd9553cce4a963a86e08eb9758e72`.

### Independent fingerprint check

Independently hash the actual new ZIP `README.md` and each `schema/` entry. Construct a JSON object with `schema`, `inputs`, `schemas` (member-to-hash map), `readme` (README SHA-256), `producer`, and the project-relative `ledger_path` (`FRONT/handoff-ledger-72fcb523e38fd62a78c0e6a8fd29326a6ac1f75a580b4898b26743f1d65d1bb0/claims.csv`). `schema`, `inputs` and `producer` come from the manifest. Encode with Python JSON `ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False`, append a newline, and SHA-256 the UTF-8 bytes. Result: `ff0545fa4be9d99b489d573793f495a58f2bdc200123af7e69e14c4affd0f40c`, exactly the new manifest fingerprint. This fingerprint also binds inputs, producer and ledger path; it is not solely a hash of ZIP entries.

### Producer source diff

Empty for all nine files used to calculate `producer.source_sha256`: `front_handoff_v2.py`, `directing_inputs.py`, `audioflow/spoken.py`, `audioflow/tolerant.py`, `front_text.py`, `handoff_contract.py`, `script_locks.py`, `adaptive_duration.py`, and `production/parse.py` under `TOOLCHAIN/SYSTEM/scripts/python/`. The proposed `historical_k25_readme` special case was reverted. No new hard-coded historical hash exception was added.

### Pre-existing exceptions to review

`front_handoff_v2.py` already has a `historical_readme` exception for the pinned pre-K25 README (SHA-256 `2638243246bc0445ec40ffc2be9470ae1cb178cabd158aec008ca08afda8acb9`). It was not altered by this change; review it separately before any future modification.

> Historical standard; active change rules are in docs/RULES.md.

### Standard for future document-only changes

Allowed differences are (a) edited document entries such as README or contract/spec text; (b) their derived manifest entry sizes and SHA-256 values, the bundle fingerprint, and `producer.source_sha256`; and (c) changes to fingerprinted exporter source only in document templates and string literals for those documents. No logic, control flow, data, timing or schema changes are allowed. Compare every ZIP entry by name, size, SHA-256 and bytes; inspect the complete manifest diff and every producer-source diff; independently recompute the fingerprint. Stop and report any other difference or failed fingerprint check. Record old and new hashes, entry and manifest diffs, fingerprint check, source diff, date and reason before changing a baseline.

## 2026-11-04 UTC — evidence-based cleanup and release

No baseline change: the release rebuild remains **19,633,404 bytes**, SHA-256
`05b3d4266481a1e1ee9cdd79476f34033e067dd630caf672c441ea238d4e40a4`.
Fixtures moved without changing their bytes. Each project retains one stored
master WAV; historical host-path aliases are materialized only in disposable
copies, preserving all sealed paths and input hashes. All nine fingerprinted
exporter sources are byte-identical to `cfe9208`; no verifier exception was added
or changed. The current acceptance rebuild compares all entries against the
original K25 fixture and independently checks the fingerprint. The complete
per-entry and manifest proof is in `K25_COMPARISON.json` on the
[ep2-handoff-v2 release](https://github.com/mojeroshd/kit-builder/releases/tag/ep2-handoff-v2).
The only two changed entries and three manifest fields are exactly those above;
all other 34 entries are byte-identical. The removal audit is archived at tag `archive/pre-simplify3-2026-12-12`.

> Historical status snapshot; current contract status is in TOOLCHAIN/SYSTEM/contracts/VERSIONS.md.

## Historical v3 contract transition (snapshot before rehearsal 01)

Contract status is maintained in `TOOLCHAIN/SYSTEM/contracts/VERSIONS.md`; the v3 draft is specified in `TOOLCHAIN/SYSTEM/contracts/handoff-v3/README.md` and its schemas. At that snapshot the v3 verifier and exporter were implemented and no production v3 baseline existed yet; the rehearsal baseline below supersedes that status. The pinned v2 baseline above is unchanged. See `docs/ledger/handoff-v3-contract.md` for the red check and its schema mismatches.

## Rehearsal 01 v3 handoff

| Archive | Bytes | SHA-256 |
| --- | ---: | --- |
| Rehearsal 01 v3 handoff | 2508874 | `897f50fe08899d09753f5e000871f6f42c89b9c1f7398938a4f6e4668ac74c43` |

This is a private, minimal Studio testing handoff; it is not artwork, render or public-publication approval. The v2 baseline above remains unchanged.

## Rehearsal 02 v3 handoff

| Archive | Bytes | SHA-256 |
| --- | ---: | --- |
| Rehearsal 02 v3 handoff | 1450276 | `3c9d4eae1af71b3fc5da97e88a5d518051a436fb1cc6fdbca835c929c4b30498` |

This is a private, minimal Studio testing handoff; it is not artwork, render or public-publication approval. The v2 baseline above remains unchanged.

## Rehearsal 03 v3.1 handoff

| Archive | Bytes | SHA-256 |
| --- | ---: | --- |
| Rehearsal 03 v3.1 handoff | 1907676 | `7a2e48ab264834a5f1d4e17b73bfbed72f992bc612a5ffb3c33698d23b841833` |

This is a private Studio testing handoff, independently verified as `EXPORTED_WITH_GAPS` with six shots and six explicit missing-quotation gaps. The owner authorized those gaps; source locators remain in the bundle but the six quote fields are null. It is not factual, artwork, render or public-publication approval. The earlier baselines above remain unchanged.

## 1929 opening E1_R1 v3.1 handoff

| Archive | Bytes | SHA-256 |
| --- | ---: | --- |
| 1929 opening E1_R1 v3.1 handoff | 2603426 | `67aa2b5188d3e9de5b2683b2dee1fe2cde7e3fd54450b44726f3badec81a8133` |

This private opening handoff was independently verified as `EXPORTED` with 10 shots, nine files and zero listed package gaps. It is not a factual, artwork, render or public-publication approval. Source and research limitations remain separate from package-gap count. Earlier baselines remain unchanged.

## 2008 question E1 v3.1 handoff

| Archive | Bytes | SHA-256 |
| --- | ---: | --- |
| 2008 question E1 v3.1 handoff | 23185213 | `47b63221824fc01af3b05fcde83c9952fe0edad6409f0dbded80109e3367e29d` |

Private Studio handoff, independently verified `EXPORTED_WITH_GAPS`, nine files, 85 shots, four owner-approved handoff-only word-start projections and directing inputs PASS. Timing remains estimated; no source, artwork or public-publication clearance is implied. Prior baselines remain unchanged.

## 1987 Black Monday E1 v3.1 handoff

| Archive | Bytes | SHA-256 |
| --- | ---: | --- |
| 1987 Black Monday E1 v3.1 handoff | 30506521 | `4585a5875f2fab0fc6d2d66df184cf31659ee6ec4e5e4c42a044ba2942892211` |

Private Studio handoff, independently verified `EXPORTED_WITH_GAPS`, nine files, 96 shots, ten disclosed owner-approved handoff-only word-start projections and directing inputs PASS. Timing remains estimated; the CP02 listening-packet timestamp defect was disclosed before approval. No independent source or artwork clearance, render, or public-publication approval is implied. Prior baselines remain unchanged.

## 1837 national debt E2_R5 v3.1 handoff

| Archive | Bytes | SHA-256 |
| --- | ---: | --- |
| 1837 national debt E2_R5 v3.1 handoff | 25294352 | `da22271d075e2467e50468b2f731d8139586a80365205565043f81ba9b4b94da` |

Private Studio handoff, independently verified `EXPORTED_WITH_GAPS`, nine files, 95 shots, eight disclosed owner-approved handoff-only word-start projections and directing inputs PASS. Timing remains estimated. CP02's incorrect zero timestamp and approximate 4:20.88 location were disclosed before approval. Actual audio is 512.12 seconds, below the 540–600-second reference, disclosed and accepted for this episode. No independent source or artwork clearance, render, or public-publication approval is implied. Previous baselines remain unchanged.

## 1907 panic E3 v3.1 handoff

| Archive | Bytes | SHA-256 |
| --- | ---: | --- |
| 1907 panic E3 v3.1 handoff | 26368110 | `56e8ea219c5390ef8b476a9c045054562aeb7bdb64c152a3a75ac18ebd0f2713` |

Private Studio handoff, independently verified `EXPORTED_WITH_GAPS`, nine files, 104 shots, 27 listed package gaps (source-ledger URL gaps on claims; no quote or timing gaps), two disclosed owner-approved handoff-only word-start projections (listening packet `6eb887b6…`) and directing inputs PASS. Exported under listening receipt `9279ad0d…` after the owner's listening acceptance of master `2e3b3054…` (540.76 s). Timing remains estimated. No independent source or artwork clearance, render, or public-publication approval is implied. Previous baselines remain unchanged.

## 1832 Bank War E4 v3.1 handoff

| Archive | Bytes | SHA-256 |
| --- | ---: | --- |
| 1832 Bank War E4 v3.1 handoff | 25466549 | `25a531c32b8791f7b51712798c3609875543b8d90d1fc52c900335268974027f` |

Private Studio handoff, independently verified `EXPORTED_WITH_GAPS`, nine files, 112 shots, 29 listed package gaps (5 source-ledger URL gaps on claims, 9 handoff-only word-start projections, 15 missing shot quotations) and directing inputs PASS. Exported under listening receipt `cf29c800…` after the owner's listening acceptance of master `54903da0…` (522.32 s). Timing remains estimated. No independent source or artwork clearance, render, or public-publication approval is implied. Previous baselines remain unchanged.

## 2026-11-19 UTC — document-only acceptance baseline update (stage-gate change in one fingerprinted source)

Reason: the owner-approved stage-gate system (docs/DECISIONS.md, 2026-11-19, «همین طرح کامل رو اجرا کن») adds a hard transition gate at the top of `script_locks.text_lock` — one of the nine fingerprinted producer sources — so the offline EP2 rebuild now honestly reports a new `producer.source_sha256` and derived `input_fingerprint`. Per C25 the pin ships in the same commit as the source change, with the proof below that only the intended change occurred. The pin check itself is not loosened.

| Archive | Bytes | SHA-256 |
| --- | ---: | --- |
| Previous document-only acceptance baseline | 19633404 | `05b3d4266481a1e1ee9cdd79476f34033e067dd630caf672c441ea238d4e40a4` |
| New document-only acceptance baseline | 19633404 | `538472cd0060a277a4e3c545a7e5d3446eacd39111cbf0017980bc459fd1a5bd` |

### Entry-level diff (old rebuild vs new rebuild, both produced 2026-11-19 in this workspace)

All 36 entry names were compared by name, uncompressed size, SHA-256 and bytes. 35 entries are byte-identical, including script, WAV, timing, words, ledger, directing inputs, evidence and schemas. The only differing entry is `manifest.json` (11303 bytes in both), and within it exactly two fields:

- `/input_fingerprint`: `ff0545fa4be9d99b489d573793f495a58f2bdc200123af7e69e14c4affd0f40c` → `d7249f79d415cd09e55fb15d1706c6775417d7fcde1ec1d110fef9bb692f82ac`
- `/producer/source_sha256`: `3e7d1ddd923659d87430a390113891b3bf8fd9553cce4a963a86e08eb9758e72` → `8911d8cd1b81090d34633a17c60e567f387a5dc3173d90b880c021c09f92b73c`

No episode data, timing, schema or other manifest field changed. The historical comparison against the original K25 archive still yields the same 34 byte-identical entries.

### Producer source diff

Of the nine fingerprinted sources, exactly one changed: `script_locks.py`, which gains the episode-state gate call at the top of `text_lock` (five added lines: a comment, the `episode_state.enforce_near` import and the call). The other eight are byte-identical. `audioflow/workflow.py` also gained its voice gate but is not a fingerprinted producer source. The new fingerprint was independently recomputed by `tests/test_cleanup_fixtures.py` (`fingerprint_matches`) and by the acceptance rebuild itself after this pin update. The historical comparison's documented-difference set in `handoff_history.py` gains exactly one path, `/producer/source_sha256` — a difference the standard above (clause (b)) already lists as allowed; the comparison remains fail-closed (the manifest difference set must equal the documented set exactly) and the fingerprint recomputation is unchanged. To keep the newly allowed path bound, `compare()` now also recomputes `producer.source_sha256` from the nine actual source files (the same list and canonical form the exporter binds) and rejects any manifest whose recorded value differs from them — a forged source hash is rejected as an undocumented manifest change, so the net effect is a stronger check than before this record, not a looser one.

## 2026-11-19 UTC — document-only acceptance baseline update (option-B assessor semantics in one fingerprinted source)

Reason: the owner-approved option-B decision (docs/DECISIONS.md, 2026-11-19, E3 front draft gate) changes the numeric semantics of `front_text.assess` — one of the nine fingerprinted producer sources — so the offline EP2 rebuild now honestly reports a new `producer.source_sha256` and derived `input_fingerprint`. Per C25 the pin ships in the same commit as the source change, with the proof below that only the intended change occurred. The pin check itself is not loosened.

| Archive | Bytes | SHA-256 |
| --- | ---: | --- |
| Previous document-only acceptance baseline | 19633404 | `538472cd0060a277a4e3c545a7e5d3446eacd39111cbf0017980bc459fd1a5bd` |
| New document-only acceptance baseline | 19633404 | `80a6a24d695693fd5969622ec0ca06acb5fbf5507b5f9d1ab9559a8402d88db6` |

### Entry-level diff (old rebuild vs new rebuild, both produced 2026-11-19 in this workspace)

All 36 entry names were compared by name, uncompressed size, SHA-256 and bytes. 35 entries are byte-identical, including script, WAV, timing, words, ledger, directing inputs, evidence and schemas. The only differing entry is `manifest.json` (11303 bytes in both), and within it exactly two fields:

- `/input_fingerprint`: `d7249f79d415cd09e55fb15d1706c6775417d7fcde1ec1d110fef9bb692f82ac` → `2754b5f75d0d3b952d80cd00dc3766765ac14b5937b56eb66cac1273346242a4`
- `/producer/source_sha256`: `8911d8cd1b81090d34633a17c60e567f387a5dc3173d90b880c021c09f92b73c` → `a78e07b34a80c02a777c8afe326578c54ba313e4adfe6e127d182ca5f58d3515`

No episode data, timing, schema or other manifest field changed. The control rebuild from unmodified main reproduced the previous pin byte-exactly before the new pin was recorded.

### Producer source diff

Of the nine fingerprinted sources, exactly one changed: `front_text.py`, whose `assess` numeric block now accepts exact matches, ledger-declared faithful roundings and declared derivation quantities, and treats genuinely ambiguous word references as warnings (see the DECISIONS entry and `TOOLCHAIN/tests/test_front_numeric_semantics.py`). `front_quantities.py` and the front-ledger schema also changed but are not fingerprinted producer sources. The documented-difference set in `handoff_history.py` is unchanged — it already equals exactly these two paths — and `compare()` still recomputes `producer.source_sha256` from the nine actual source files, so a forged source hash is still rejected. The new fingerprint was independently recomputed by `tests/test_cleanup_fixtures.py` (`fingerprint_matches`) and by the acceptance rebuild itself after this pin update.
