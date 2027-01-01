> Scope: episode operations. Active rules: docs/RULES.md.

# Episode runbook

## Current route (2026-11-22)

- **Production route: Frozen Format** (library `TOOLCHAIN/FROZEN_FORMAT_V1/`, limits/contracts in its `src/*.json`; the 181KB method spec was deleted simplify round 3, archived at tag `archive/pre-simplify3-2026-12-12`). Episodes are JSON shot lists against the frozen template library, sealed stage by stage in the episode's `episode-state.json`. The v3.1/lean route is **legacy/reference only** — it produced E1–E5, is not the production route, and its body is archived in archive tag `archive/closed-packets-2026-12-11` (history, not instructions; nothing below restates it).
- **Autonomy:** full autonomy was restored by the owner on 2026-11-23 and governs production: the production-line stations are internal quality checks, not owner approvals, and no stage waits for an owner stop (docs/RULES.md [C16]–[C17]). The only owner act is the final viewing, approval bound to the exact film hash. The owner-stop lines of the legacy route are archived history (archive tag `archive/closed-packets-2026-12-11`); they do not bind the Frozen Format production route.
- **Captions:** delivered as a separate `captions.srt` whose word stream must equal the locked narration, uploaded with the video and verified by read-back (the uploader enforces the read-back); captions are never burned into the picture.
- **State habit:** the episode-state record is committed and pushed with each stage's own commit — a stage that exists only in a local checkout does not exist.
- **Sound:** narration + music only (all sound effects removed 2026-11-21; the horn motif is banned forever); music at the bed-to-narration ratio of −21.0 dB ± 1.0 dB (`TOOLCHAIN/FROZEN_FORMAT_V1/src/deliverable-spec.json` `music.approved_gap_rel_db`, owner order 2026-12-24; docs/DELIVERABLE-SPEC.md) and the bed covers the whole film — when a track ends, the next rotation track is placed on the timeline (owner rule, 2026-12-10).
- **Release decision (flip, 2026-12-10):** the six release categories decide, recomputed on the exact film bytes with an independent cold pass and the owner's approval bound to the film hash; the eighteen former blockers (nineteen at the flip, minus the deleted `upload.qc_block`) are advisory (they run and report, they do not block) and the old seal decides nothing new (docs/RULES.md C03; docs/DECISIONS.md, THE FLIP). Closed packets are pruned (owner-approved 2026-12-11): full bytes at archive tag `archive/closed-packets-2026-12-11`, main keeps only the compact evidence summary in `docs/ledger/closed/` (predecessor-channel summaries: `docs/ledger/predecessor/closed/`, proven against the frozen `docs/ledger/predecessor/series-catalogue.json`, 2026-12-24) (licence, claim sources, film hash, video_id, hash manifest); proof is summary hash + catalogue, never re-judged.
- **Cadence:** docs/RULES.md C16 (one home); the slot is machine-enforced by `set-visibility`.
- **Repo visibility:** intentionally public (owner ruling; docs/RULES.md K09) — never privatize it; the K09 never-list — credentials/tokens/keys, owner personal data, unreleased episode film/narration audio/script packages — never enters a release or the repo.
- **Comment collection order:** official YouTube Data API `commentThreads.list` first (`scripts/comment_mining.py`, 1 quota unit per video); on any official API failure, stop that route, preserve evidence and report the error (C18), never switch automatically in the same run. A fallback route is the agent's own decision under full autonomy (C16/C17) — no owner approval is sought — and may run only after the agent establishes and records policy permission, shared quota accounting and bounded failure behavior for that exact run; the bundled Innertube collector's comments mode is deleted as a route (2026-12-10) — do not run it as a fallback.
- **Render privacy on the public repo (owner, 2026-12-10):** the Actions render route necessarily exposes the inputs prerelease and film artifacts publicly, so exposure is bounded to the render window — artifacts retain 1 day, `render.yml`'s cleanup job deletes the inputs prerelease when the join succeeds; a failed run keeps it so `gh run rerun --failed` can re-download it (owner ruling 2026-12-28, F6), and every successful cleanup prunes any render-inputs prerelease older than 72 hours, and the agent deletes the run's artifacts immediately after pulling the film locally and verifies count 0. Audit packs are exempt by design. Personal account addresses never enter repo docs (role names only; addresses live in agent memory/vault) — history before 2026-12-10 still contains them unless history is rewritten.
- **Re-render after a failed run (owner, 2026-12-28, F4):** after a failed render, record it with `python3 -B TOOLCHAIN/FROZEN_FORMAT_V1/tools/rerender_guard.py record --shotlist <ep>/shotlist.json --manifest <ep>/manifest.json --failing-shot <shot_id> ... --run-id <run>` (writes `<ep>/render-failed-run.json`). `package_render_inputs.py` then refuses to package a re-render while the TOOLCHAIN/ tree and every failing shot's shotlist.json + manifest.json record are unchanged, naming those shot_ids; `--allow-unchanged` is only for a transient CI retry (runner loss, network).

## Recovery — credentials, tokens and review access

Locations only; values are never written in any repo, log or chat.

- **GitHub + API keys:** the protected directory `~/workspace/user/files/` (mode 0600): `Token-Github.txt` (working copy `~/workspace/studio-work/.setup-token`), `API-Gemini*.txt` (four distinct projects; owner rule (2026-12-10): rotate Gemini keys without asking — after 10 attempts per narration part rotate to the next key (docs/RULES.md K06); a quota/rate-limit error follows the one provider-error rule, docs/RULES.md C18), `API-Groq.txt`, `API-YouTube.txt`.
- **YouTube OAuth:** the app is published **In production** and the token at `~/workspace/user/files/YouTube-OAuth-Token.json` is **permanent** — no weekly expiry; it persists unless revoked or unused for six months. Never click "Submit for verification" / "Verify Branding". On the consent delegation screen pick the **Blueprint Error** (`@BlueprintError`) identity, then verify with `channels.list` that the token sees Blueprint Error before any upload (STAGE_RULES P2); a token bound to any other channel is set aside and never used — the verification, not a remembered label, is the authority.
- **Cold-review access:** the independent cold pass on the exact delivered file is required (docs/RULES.md A15); the single reviewer is Gemini web (`Neon`, `Thinking level: High`) (docs/RULES.md A15, one home; owner ruling 2026-12-29), pre-render and post-render; its route and triage are recorded with the stage record, every finding is frame/audio-verified on the file before it is accepted, and a re-render invalidates the pass. The agent runs the reviewer itself: one 480p ~17 MB review copy, uploaded by the agent, results brought back and triaged — the owner is never handed a link or a prompt to run himself. The reviewer login lives in the Secure Vault, never in files or chat; the agent signs in itself and asks the owner only for a one-time code. If Gemini web is down, run the same review in Google AI Studio on the same account (strongest Gemini model, highest thinking level) and record the substitution in the triage — the evidence bar does not drop.
- **Seal key:** the episode-state seal is an HMAC keyed from `~/workspace/user/files/Seal-HMAC-Key.txt` (mode 0600, inside the protected directory; the `TAL_SEAL_HMAC_KEY_FILE` environment variable overrides the location). Without it, sealing new stage entries is refused and keyed records cannot be verified — an absent key is a refusal, never a fallback. Recovery: restore the protected directory first (restore order step 1 below), before any stage work. The key's value is never written in any repo, log or chat.
- **Git hooks:** the sandbox bootstrap sets `core.hooksPath` in the kit clone (`scripts/hooks`, whose pre-push runs the gate suites). This binds only clones on machines where the bootstrap or the config ran; free private repos have no branch protection. GitHub Actions CI (`.github/workflows/ci.yml`) runs the same gate-suite command list server-side on every push to main, plus the rules-docs suite, the ledger self-check and the edge grid; the hook is the local tripwire, CI is the server-side run — neither replaces the other. CI is the verdict source for suite results: no committed test-run verdict files (a stale `docs/TEST_RUN.txt` recording failures=2 errors=87 against green CI was deleted 2026-12-10; a verdict file in the tree goes stale the next commit and then contradicts the real run).
- **Restore order after a sandbox loss:** (1) the protected directory; (2) clone kit-builder and run the sandbox bootstrap; (3) verify every open episode record on its episode branch (`docs/ledger/task/<episode>/episode-state.json`; main holds only closed summaries), then run `python3 -B scripts/episode_state.py status <record>` on each and `python3 -B scripts/episode_state.py check <record> <stage>` for each stage the record carries (the record count changes as episodes land — never trust a hard-coded count); (4) read docs/ADVISOR_HANDOFF.md and this runbook's current-route block before any stage work.


## Route at a glance

The one ordered line is `docs/PRODUCTION-LINE.md` (machine-enforced): topic + demand → competitor audit → research
verified → text lock → narration → images/scenes/sample → render +
final checks + cold review → owner viewing → publish →
seeding/Shorts. No stage waits for an owner stop; the only owner
act is the final viewing, approval bound to the exact film hash
(docs/RULES.md C16). The legacy v3.1 route body is archived in
archive tag `archive/closed-packets-2026-12-11` (history, not instructions).

## Working conventions (adopted 2026-11-19)

Practices adopted at documentation level from a survey of external agent-skill repositories (docs/DECISIONS.md, 2026-11-19). They bind how work is done, not what the gates check; no command in this section is a gate step.

- **Post-mortem before retry.** After any failed or burned run — a step that failed, a round consumed without its result, work that went off-pipeline — the task ledger first records a short post-mortem: what happened, the evidence (exact errors, statuses, hashes), the root cause, and the verified fix. No retry of that step begins before the post-mortem is written. A friction-log entry records the error; the post-mortem records the run. (From obra/superpowers' diagnosing practice.)
- **Two-stage review of delegated work.** Work produced by a subagent or executor is reviewed in two separate passes, in this order: first spec compliance — the result does exactly what the brief required, nothing missing and nothing extra; then quality — it is correct, clean and consistent with the repository's rules. A pass in one stage does not substitute for the other, and findings are fixed and re-reviewed in the stage that raised them. (From obra/superpowers.)
- **Skill anatomy.** Any new or revised skill document carries four sections: Process (the steps), Rationalizations (the excuses for skipping steps, each with its rebuttal), Red Flags (observable signs the skill is being misapplied — stop conditions), and Verification (the evidence that must exist before the work may be called done; "seems right" is never sufficient). The story-craft review sheet in docs/story_craft.md is the worked example. (From addyosmani/agent-skills.)
- **`shortcut:` debt markers.** A deliberate in-code deferral — a simplification taken on purpose, to be revisited — is marked at the site with a `shortcut:` comment naming what was deferred and why, and is harvested into the current task ledger in the same change. An unmarked deferral is a defect; a marked one is tracked debt that cannot silently become permanent. (From DietrichGebert/ponytail.)
- **Packet CSVs are written LF-only.** Any CSV that becomes hash-bound packet content (claim-ledger.csv, asset-pool.csv, the FRONT ledger CSVs) must be written with LF line endings — Python's csv module defaults to CRLF, and git's LF normalization then changes the bytes and breaks the hash binding (lab F-PROC-3, v2.10). In code: every csv writer carries `lineterminator='\n'` (one home: TOOLCHAIN/SYSTEM/scripts/python/csv_io.py); in packet-authoring tools and one-off scripts, set it explicitly or write the rows with plain text joins.

## New chat resume

The owner works with one main agent in one ongoing conversation (2026-11-18); work is not handed between chats, and this heading is kept as a stable anchor. When a session must resume cold, the repositories are the source of truth — no copied prompt is needed:

1. Read AGENTS.md (Step 0), docs/RULES.md, docs/PRODUCTION-LINE.md and the current station's section of docs/STAGE_RULES.md, then this runbook's current-route block and the current task ledger, including its Resume here. DECISIONS.md is the history/log register, not required reading and not instructions.
2. Reuse the recorded branch and commit, project checkpoint and SHA-256, bound database archive and SHA-256 if any, and release tag from that ledger. No stage waits for an owner stop; the only owner act is the final viewing (docs/RULES.md C16).
3. Check for rollback first. If setup is missing, bootstrap per AGENTS.md Step 0; never print, log or hash the setup token.
4. Record the repo visibility (intentionally public, K09 — visibility is recorded, not gated; a release asset on the public repo is public, so never treat a checkpoint release as private storage), download the exact recorded checkpoint and bound database archive, verify each SHA-256 and ZIP integrity, then restore only if the project is missing or fails verification (legacy restore/consent procedure: archive tag `archive/closed-packets-2026-12-11`).
5. Resume only the recorded task and its existing scope. Run `python3 -B TOOLCHAIN/tests/test_rules_docs.py` and `python3 -B TOOLCHAIN/run.py test` only; do not run `--extended`. Merge each repository independently when its own active checks pass. Push each passing step and keep Resume here current. Report real blockers and the exact next step.

## Studio

Render private samples and authorized videos through the guarded render path without a pre-render appearance-description stop (S11). The full render runs only after the scene station's checks pass (docs/RULES.md C17, the boundary's single home), as timeline chunks that each satisfy the selection-scoped guards, in per-chunk output directories; each chunk is verified and hashed before the next begins; chunks are joined by stream-copy concatenation; loudness is measured once on the assembled file. Render privacy while the repo is public has one home, docs/RULES.md K09 (render-window exposure, 1-day artifacts, cleanup deletes the inputs prerelease, agent deletes run artifacts after the pull) — no separate chunk-upload rule. Sample-time full-set staging: before samples are reviewed internally, stage the complete episode once and run the full stage test set, so selection-scoped guards are evaluated on the full set while fixing is still cheap.

**Wikimedia Commons photo downloads — the working recipe (researched 2026-11-19; L348).** Episode photo pools download 50–150 public-domain files from Commons. HTTP 429 from `upload.wikimedia.org` is almost always self-caused, not a quota wall: a generic or empty User-Agent (library defaults such as `python-requests`, `curl`, `Python-urllib`) makes the traffic "unidentified" — the 2026 gateway class of 10 requests/min for APIs — and Wikimedia progressively rate-limits, then blocks, non-compliant User-Agents at the CDN edge, media hosts included (Phabricator T400119). Non-standard thumbnail widths are a second, separate CDN trigger. The official media rules (Wikimedia Robot Policy, verified live 2026-11-19) are: concurrency at most 2, at most 25 Mbps over 10 s, originals or standard thumbnail sizes only, thumbnails preferred. The recipe, in order:

1. **Identity first.** Send this exact descriptive User-Agent on EVERY request, API and binary alike: `BlueprintErrorStudio/1.0 (https://www.youtube.com/@BlueprintError; the owner Google account)` followed by the HTTP library name/version (format: `<client>/<version> (<contact>) <library>/<version>`). Never a library default, never a browser string.
2. **Metadata in bulk.** Resolve every file in batched `imageinfo` calls — 50 titles per call (`action=query&prop=imageinfo&iiprop=url|size|mime|extmetadata|sha1&iiurlwidth=<width>&format=json&maxlag=5` on `commons.wikimedia.org/w/api.php`); ~100 files = 2–3 calls. Keep the returned `url`, `thumburl` and SHA-1 for every file.
3. **Sizes.** Download standard thumbnail widths ONLY: 20, 40, 60, 120, 250, 330, 500, 960, 1280, 1920, 3840 px — prefer the 1280 or 1920 thumbnail; fetch an original only when the shot genuinely needs it. Never invent widths (400/640/800/1024 are rate-limited/rejected).
4. **Pacing.** Concurrency 1 (policy max 2), at least 1 s between request starts. ~100 thumbnails take ≈2–5 minutes at this pace.
5. **On 429/503.** The one provider-error rule is docs/RULES.md C18; this recipe is its Wikimedia form: stop and honour `Retry-After`; if the header is absent, back off 5 → 15 → 45 → 120 s. Never retry in a tight loop.
6. **Verify and cache.** Check every downloaded file against its `imageinfo` SHA-1; cache everything locally so a re-run makes zero Wikimedia requests for files already on disk.
7. **Legitimate original-source splitting.** If a file still fails on Commons, map it back to its holding institution (file-page `{{Information|source=}}`, LOC/NARA templates, `imageinfo` extmetadata, or Structured Data P7482) and download there instead: Library of Congress (`loc.gov/item/{id}/?fo=json`, files on `tile.loc.gov/storage-services`; at least 3 s between API calls, burst 20/min triggers a block), NARA (`catalog.archives.gov` API v2, free key, 10,000 queries/month default), Smithsonian Open Access API (free key, ~1,000 requests/hour, CC0-flagged media only), Internet Archive (`archive.org/download/{identifier}/{file}`, descriptive User-Agent, honour 429). The API and `Special:FilePath` do NOT bypass the media limit — they return or redirect to the same `upload.wikimedia.org` URLs.
8. **Never evade.** No rotating proxies, IPs or User-Agents, no browser-User-Agent spoofing, no ignoring `Retry-After`, no concurrency above 2, no non-standard widths, no throwaway accounts — the Robot Policy blocks clients that try to get around the limits. Wikimedia Enterprise is article content, not a Commons binary CDN, and is not a route for photo pools. Full evidence: the research report in the workspace (`research_notes/wikimedia-commons-rate-limit-workarounds-20261120-0159/report.md`).

**YouTube private-draft upload (owner decisions, 2026-11-19 and 2026-11-25; v2.11 item 43).**

Upload and publication are two separate acts with two separate commands. **Viewing first:** the finished video is uploaded to the owner's channel as a **private draft** through the official YouTube Data API v3 by the `upload` command, for the owner's final viewing — the only owner act (docs/RULES.md C16) — BEFORE any approval exists; the command takes no approval input at all. **Publication second:** `set-visibility` changes the video's visibility (publish now, or schedule). It decides nothing from the old seal: the six release categories are recomputed on the exact film bytes in the same invocation (`--release`/`--verdicts`/`--plan-frames`/`--audio-master`/`--repo`/`--commit`; final_gates re-runs locally on the exact film bytes and check_render verdicts bind only from its origin-bound producer record — synthesized Actions evidence documents are rejected (six-gate round 2); declarations alone never publish), the owner's final-viewing approval must bind that film hash, and `set-visibility` re-verifies every stage under current rules (no hash-only identity route to publication); predecessor-channel closed packets keep hash-only verification. The tool is `scripts/youtube_upload.py` (implementation: `TOOLCHAIN/SYSTEM/scripts/python/youtube_upload.py`, standard library only). `privacyStatus` is forced to `private` in the insert call itself — there is no option, flag or metadata field that can change it, the insert body carries no `publishAt`, and the tool refuses any other status (or a smuggled publishAt) before the first request. Tests: `python3 -B scripts/test_youtube_upload.py`.

**Where the secrets live (never in a repo, never printed):** the protected directory `~/workspace/user/files/` (mode 0600): `Token-Github.txt` (existing setup token), `YouTube-OAuth-Client.json` (the owner's Desktop-app OAuth client), `YouTube-OAuth-Token.json` (created by `auth-exchange`; holds the refresh token).

**One-time owner setup (done 2026-11-20; steps kept for re-minting):** the exact owner step list (Google Cloud project → enable YouTube Data API v3 → OAuth consent screen, External, then published to **Production** — see the standing token route below → Credentials → Create OAuth client ID, type **Desktop app** → download the JSON into the protected directory → agent runs `auth-url`, owner opens the link, approves, and returns the full failing-redirect URL containing `code=` → agent runs `auth-exchange`).

**OAuth consent and standing token.** The OAuth app is published to **Production** (no verification submitted — never click "Submit for verification" / "Verify Branding"), so the token has **no 7-day expiry** and uploads need no owner consent. The tool's auth URL carries `prompt=consent select_account` so the delegation screen ("Choose your account or a brand account") always appears; its labels are identity display names, not channel names. Re-mint only if the token is revoked or lapses: the owner opens the auth link and picks the Blueprint Error identity, returns the redirect URL, `auth-exchange` saves the new token, and `channels.list` must verify Blueprint Error before any upload. Personal-mode OAuth clients cannot act for a brand-account channel (`client_user_mismatch`) — do not retry that route.

**Per-episode upload (exact commands, from the kit-builder root):**

```bash
# 1. Check the package parses and see the release (no download, no YouTube call)
python3 -B scripts/youtube_upload.py dry-run --package <publication-package.md> --tag <release-tag>
# 2. Download the approved assets (video + captions.srt + SHA256SUMS), hash-verified
python3 -B scripts/youtube_upload.py download --tag <release-tag> --out <runtime-dir>
# 3. VIEWING upload: a private draft for the owner's viewing. No approval
#    exists yet and none is taken — the printed UPLOAD_RECORD says so.
#    --state is REQUIRED (WS4): it binds the upload to the checked
#    file — the streamed snapshot's SHA-256 must equal the sealed
#    full_render deliverable hash before any network call. Identity,
#    not approval. The unbound upload route is closed; runtime
#    upload-drivers importing the upload call directly refuse.
python3 -B scripts/youtube_upload.py upload --package <publication-package.md> \
  --video <runtime-dir>/<episode>.mp4 --state <episode-dir>/episode-state.json \
  --captions <runtime-dir>/captions.srt \
  --thumbnail <thumbnail.jpg>
# 4. Only after the owner's final-viewing approval of this exact film:
#    the visibility change. Every stage re-verifies
#    under current rules; never approval by seal alone. The WS4
#    six-category release recompute on the exact film bytes is
#    mandatory in the same invocation:
#    --release <packet>/release.json --verdicts <packet>/<verdicts>.json
#    (repeatable) --plan-frames <N> --audio-master <master>
#    --repo <repo> --commit <packet-commit> — categories are
#    recomputed from the packet verdicts at that commit;
#    final_gates re-runs locally on the exact film bytes
#    and check_render verdicts bind only from its
#    origin-bound producer record (synthesized Actions
#    evidence documents are rejected); declarations
#    alone never publish. Schedule (cadence slot, docs/RULES.md C16;
#    immediate --publish is refused outside the long slot):
python3 -B scripts/youtube_upload.py set-visibility --video-id <video-id> \
  --video <runtime-dir>/<episode>.mp4 --state <episode-dir>/episode-state.json --publish
#    …or schedule instead (next free C16 cadence slot,
#    docs/RULES.md C16): same command with
#    --publish-at <ISO 8601 UTC> instead of --publish.
```

The upload prints the video id, the Studio edit link and the `UPLOAD_RECORD` JSON (purpose `viewing`, `approved: false` — viewing is not approval). The record carries both hashes of the upload-hash binding (migration step 5): `video_sha256`, the file sent, hashed before the upload began, and `checked_sha256`, the sealed full_render deliverable it was bound to (`set-visibility` refuses upload records with no checked hash, a checked hash different from the seal's, or hashes that disagree with each other). The `VISIBILITY_RECORD` likewise carries `checked_sha256` and `uploaded_sha256`, equal, so the publication record itself shows the uploaded bytes are the checked bytes. Captions attach via `captions.insert` (English, not draft) and the thumbnail via `thumbnails.set` when the files are passed. To schedule publication instead of publishing immediately, use `set-visibility --publish-at <ISO 8601 UTC>` — the update body stays `private` with that `publishAt` and YouTube flips it to public at that time; the slot rule is verified against the channel's held slots before the call. **Thumbnail order (programme item (b), from E13): the custom thumbnail is set on the unscheduled private draft BEFORE `publishAt` is set — never after.** E13 set `publishAt` first and `thumbnails.set` then answered HTTP 403 twice, pushing the thumbnail to a manual Studio step. In the tool this is `set-visibility --thumbnail <file>`: the thumbnail is set inside the command, after the caption read-back and before the visibility update, and its SHA-256 is bound into the `VISIBILITY_RECORD`. Where the sealed route cannot run and publication is done by hand (Studio), the hand path follows the same order: upload the thumbnail while the draft is still private and unscheduled, then set the schedule. The resumable upload resumes after interruptions through the 308 Range answers to its chunk PUTs, re-sending the interrupted range until the server's Range re-syncs it; it never sends the protocol's zero-length status query in the standard flow — zero-length requests to Google do not survive this sandbox's egress proxy and are answered 411 Length Required (task ledger post-mortem, 2026-11-19). Never restart a completed upload — a duplicate private draft is the failure mode, so check Studio/`videos.list` state from the printed id before any retry. The tool's HTTP layer honors the standard proxy environment (`http_proxy`/`https_proxy`/`ALL_PROXY`, including proxy authentication from the proxy URL and `no_proxy`) via CONNECT tunneling — required in sandboxes whose egress goes through a proxy; the urllib-based GitHub/token paths honor it automatically.

**Publication verification supplies the channel read-back (catalogue freshness, verifier verdict 2026-12-10).** Internal catalogue consistency compares `docs/series-catalogue.json` to itself only — E15 stayed `scheduled` after it published on 2026-12-10 and no internal check flagged it. At every publication verification (the scheduled-publication check included), read the channel back (`videos.list?part=status` over the catalogue's video ids plus the uploads list: `privacyStatus` public = `published`, private with `publishAt` = `scheduled`, otherwise `private`), build the mapping `{video_id: status}`, move the episode `scheduled` → `published` (with its `video_id`; the publication append removes the scheduled entry in the same write), and judge the catalogue with that mapping: `episode_state.catalogue_consistency_errors(catalogue, channel_read_back={video_id: status, …})` must return no errors, alongside `catalogue_check.compare_catalogue` on the uploads read-back. A channel-published video no published entry claims, a published entry the read-back does not show as published, or a scheduled entry already live on the channel is a catalogue/channel mismatch: fix the catalogue in the same verification, never report publication verified over it. No read-back supplied = freshness not verified, never a pass. Past-dated scheduled entries flag by the calendar alone (verifier item 5, 2026-12-10): `catalogue_consistency_errors` flags a scheduled entry whose `publish_date` is before today (injectable `today=`, default the real today; publishing today is not past-dated; no parseable `publish_date` flags too), with or without a read-back — a scheduled entry still standing the day after its publish date is a stale catalogue even before the channel is read. The catalogue `queue` in `docs/series-catalogue.json` is the one production order (proven-feedback ranking; owner ruling: topic first, proven large audience or no production) — follow it, never a restated list in another doc; EndCard NEXT titles follow the queue head's `card_title`.

**Studio post-upload order** has one home: docs/PRODUCTION-LINE.md station 7 (`studio_order`). All Studio work is the agent's (editor access, 2026-12-03) — never ask the owner to click these steps.

**Packs in GitHub (owner order 2026-12-10):** the rule's single home is docs/STAGE_RULES.md P6.

**Publication under a pre-flip ruling (legacy route, predecessor-channel pre-flip episodes only — on every Blueprint Error episode a ruling never substitutes for the six-category recompute, docs/DECISIONS.md THE FLIP).** The coded `--ruling` route remains for hand-executed pre-flip publications with no sealed final_package (the E11/E12 pattern): the full_render stage must verify, the video hash must equal the sealed full_render deliverable, and the ruling record must carry the final-package content contract plus a `ruling` block {owner, basis}; its SHA-256 binds into the visibility record (`approval_route: "ruling"`). Checker false positives are released through the named-FAIL adjudication path, never by editing around the seal, applied before the full-render record binds the run record's hash.

**Final-film cold pass routes.** The independent cold pass over the exact delivered file (F7) runs on one 480p ~17 MB review copy; the agent uploads it and triages the results in the record. The single reviewer is Gemini web (`Neon`, `Thinking level: High`) (docs/RULES.md A15; owner ruling 2026-12-29, the 4-account / Qwen / ChatGPT panel is retired); if Gemini web is down, use Google AI Studio on the same account and record the substitution in the triage — the evidence bar does not drop. The former Gemini API machine-QC tool (`scripts/gemini_qc.py`) is deleted (scatter-audit Batch B, 2026-12-10) — it had been provider-blocked since E9 and no stage seal read its report.

## Video review (every render)
The agent reviews every rendered film itself and runs the independent cold pass on the exact delivered file (one 480p ~17 MB copy for the reviewer, Gemini web (`Neon`, `Thinking level: High`); docs/RULES.md A15, STAGE_RULES F7/F8); the owner's only act is the final viewing of the finished film, approval bound to its hash. The fixed prompt below is the aid for that reviewer; a re-render invalidates the pass. The Tier-1 audit on each of the two renders (Pass 1 on 540p, Pass 2 on 1080p, always through the installed Gemini skill `youtube-documentary-qa`), the [FIXABLE IN CUT] / [SYSTEMIC] triage, the one fix commit and the max-r2 ceiling (never an automatic Render #3) have one home: docs/skills/cold-review/SKILL.md.

````
You are a senior documentary film editor and motion designer. Watch the attached video completely, frame by frame where needed, including the audio.
Context: <one line: ...>
Answer in English, precisely and only from what you actually see and hear. If something is not visible or audible, say so; do not guess. Give exact timestamps only for what you can verify.
1. Shot list with timestamps (mm:ss.s): content, camera motion (push in, pull out, pan, tilt, static), start/end framing, speed, hold before moving.
2. Transitions at every cut: timestamp, type, duration; would a viewer notice them?
3. Repetition: is the same motion repeated? How does it feel?
4. Fit: does each image match the narration at that moment? Mismatches with timestamps.
5. Pacing against the narration: rushed, late or dead moments; any audio artifact.
6. Captions and credits: phone legibility, size, position, contrast, line breaks, what they cover. For highlights or labels: readable on a phone, exactly on the words, when they appear relative to the spoken words.
7. Overall: professional documentary or slideshow? What exactly causes that feeling?
8. Top 5 problems ranked by viewer impact, with timestamps.
9. For each, one concrete fix as a parameter or improvement of the existing templates (motion, transition, grain, vignette, framing, highlight, layout, axes, captions). No new tools, AI images or new scene types.
10. Compared with the previous round (if described in the context): what improved, what got worse.
Finally, add a short summary of points 7 and 8 in simple Persian.
Deliver your entire answer, including the Persian summary, inside one single plain code block (``` with no language tag), so it can be copied in one piece.
````

## Daily Shorts — two per day (distribution station)

Cut from the exact film bytes, hook in the first two
seconds (at most 10 words, faded out after ~3.5 s),
25-40s vertical full-screen, no CTA ending:

```sh
python3 -B scripts/make_short.py FILM.mp4 OUT.mp4 --start HOOK_OFFSET_S --duration 35 --hook "HOOK TEXT" --cues PACKET/cues.json
python3 -B scripts/youtube_upload.py shorts --batch-dir DIR --tags TAGS.json --registry docs/shorts-registry.json
```

The hybrid producer (in-repo home of the runtime hybrid,
owner-approved 2026-12-12) keeps the film frame whole at full
width on the 1080x1920 canvas — never a centre-crop — with
the hook from t=0 (faded out by 4 s) and large narration
text from the episode cues in 2-4 word beats, in the brand
fonts (Playfair Display hook, EB Garamond captions; DejaVu
fallback when fontTools cannot load them), captions clear of
the right-side action rail, no channel-handle overlay; a cue
straddling --start keeps only the words spoken after the
cut; a cut window with no narration cues refuses. The ONE
probe (`short_probe.probe_short`, shared by producer and
uploader) judges the produced file's pixels — 1080x1920,
25-40s, audio, sharp band seamed at y=300/908 against the
blurred fill, hook ink above the band inside the hook
window, caption ink below —
and a centre-cropped or textless file refuses before upload.
Upload/schedule in the C16 cadence slots
(docs/RULES.md C16; manifest `slot` 1/2); the upload registers
each Short in `docs/shorts-registry.json` through the ONE
writer (`shorts_registry.add_entry` — duplicate id or
date+slot refuses before upload). Never hand-edit the
registry; `scripts/shorts_registry.py validate` checks the
real file in CI. Pre-writer legacy entries (registered
2026-12-12, through 2026-12-23) carry absent slot/hook keys
where nothing was recorded — never null, never an invented
slot 1; new entries always record slot, episode, episode_id
(the full episode's video id — "Full episode: <url>" is line
1 of every Short description) and hook. Related video and the
48h views / viewed-vs-swiped start "pending" at upload, valid
only through upload date + 2 days; then record them:
`python3 -B scripts/shorts_registry.py record --video-id ID
--related-video-set --views-48h N --viewed-vs-swiped-pct-48h P
--as-of YYYY-MM-DD`. The 14 pre-2026-12-26 entries carry an
"unrecorded" status for what was never captured, never an
invented value.

## Friction quick reference

Lesson routing per gate lives in one home: the `LESSONS` table in
`scripts/stage_preflight.py`, printed by the mandatory station
preflight (see AGENTS.md). On any stop or error, search
`docs/FRICTION_LOG.md` by the verbatim error first
(`python3 -B TOOLCHAIN/run.py friction "<verbatim error>"`) and
search the experience journal for the relevant lesson before
diagnosing a new cause.

## Tool wiring (workstream 11, owner order 2026-12-10)

- **Image stage:** search Arkivism (arkivism.com) as discovery front-end before archive-by-archive hunting; every pool entry records `arkivism_searched: Y/N`; licence still binds from the original source page, never Arkivism's label.
- **Producers (restoration wiring, 2026-12-14):** publication package `scripts/publication_package.py --spec SPEC.json --out publication-package.md` (round-trips through the upload parser; one title, three only at >=3,000 expected impressions); listening record `scripts/listening_record.py --narration NARRATION --alignment ALIGNMENT --listener WHO --join-note TEXT --out listening-record.json` (measured facts + join listen-through; bound in `checks.listening_record` from E2); music bed `TOOLCHAIN/FROZEN_FORMAT_V1/tools/music_bed.py --episode E2 --build-bed bed.wav --duration FILM_S --out bed-record.json` (rotation tracks until the whole film is covered, produced file probed, silent tail refuses; feed as `--bed-stem`); thumbnail proof `TOOLCHAIN/SYSTEM/scripts/python/thumbnail_contract.py proof --image IMG --prompt "YouTube Thumbnail, ..." --title TITLE --thumbnail-text "WORDS" --anchor "ANCHOR" --focal-bbox x0,y0,x1,y1 --out thumbnail-proof.json` (bound with the image from E22; refuses a title over 55 chars, without its anchor or a number/contrast, or with "Explained"/"What Was", a focal box under 40% of the frame, and thumbnail text over 3 words or >=50% shared with the title; writes the real 320x180/160x90 previews beside the proof — open them); 48h distribution row `scripts/distribution_record.py --analytics analytics-day2-*.json ...` (built from the checkpoint pull, never hand-typed; impressions/CTR are Studio-only via the checkpoint's `--studio-json`; the row carries the CTR verdict's `packaging_recommendation`, which the next episode's packaging.md answers with a `CTR verdict:` line). Planted-defect suite `scripts/test_planted_defects.py` runs in CI.
- **Image enforcement (every episode from E2):** every pool asset records `identity_as_read` + `audit_verdict: PASS`, `narration_line`, `subject` (the named person/place/document/object, named in the identity read or the line — decorative/atmosphere subjects refuse), `depicted_period` + `line_year`, and `license_provenance` from the ORIGINAL source page (Arkivism provenance refuses). A line year more than 10 years from the depicted period (RULES S06) refuses regardless of any `period_justification` free text — the justification waiver is deleted (audit 2026-12-15); typed `present_day_line` stands only on a present-day line (line_year 2020+ within tolerance, or no line_year with a present-era depicted period). Source-page year binding (tenth audit): `source_year` + verbatim `source_date_text` carrying it, depicted_period must contain source_year (relabelled period refuses); filler text refuses (period_justification field present, identity read under six distinct content words, placeholder source date). Diagram nodes and NumberCard labels reveal on their own spoken content word; a >=6-word verbatim run is a transcript (E21 legit max 5); depiction face exemption is matte/diagram only and quote zone='lower' is validated against the recorded face box. Enforced by the scene seal (`episode_state` images_licences).
- **Design authoring:** run `design_precheck.py --shotlist --pool --cues` before scene seal; findings triaged in the scene record.
- **Audio hygiene (Phase 2B, from E03):** the music bed (`music_bed.py --build-bed`) fades in over 14 frames, crossfades 0.75 s (equal power) between rotation tracks and fades out over 2.75 s; the bed record carries `fade_windows` and `bed_body_rms_db` (level measured outside the fades, before the fade-out) — pass the record to `small_speaker_check.py --bed-record` so the REL −21.0 dB ± 1.0 balance (owner order 2026-12-24) is judged on the body (without it the head/tail fade lengths are excluded). Voice: `voice_dispatch.py` sends TTS the spoken form of the locked part (`audioflow/spoken.py` + `AUDIO_ALIASES.json`; locked digits, quotation marks and pause tags kept) and refuses before journaling on an unresolved spoken form or a high-severity pronounceability finding (season-year-phrase, 7+ digit figure, decimal tail; a declared key figure in `spoken-figures.json` is exempt; `pronounceability_lint.py --pre-dispatch` is the same check). After ASR, `voice_hygiene.py clean --wav --words --script --out` trims a leading prompt leak (heard words before the part's first scripted tokens) and strips a trailing DC/clipping burst (|mean| > 0.05 in the final 0.5 s) into a new file with a hash-bound record; `voice_hygiene.py parity --part1-words --part2-words` reports Part 1 vs Part 2 speaking rate (±10% of Part 1's WPM) — advisory (C03), never blocking.
- **Episode close:** an episode is CLOSED when the owner approved it and it is scheduled on YouTube (owner, restated 2026-12-14) — publication day does not keep its file open. Mechanical, not a remembered step (wired 2026-12-10, verifier item 7): recording `final_package` for a packet under `docs/ledger/task/` first rebuilds `docs/ledger/yield-ledger.md` via `build_yield_ledger.py` (records: `docs/ledger/task` + the packet; confirmations: `docs/ledger/yield-confirmations.json`; historical catches included; closed-through counts scheduled episodes as closed) and a failed rebuild BLOCKS the record — the close cannot skip it. Sunset executed 2026-12-14 at Episode 20 close (docs/RULES.md C03); after it, no deletion/demotion without five real exposures + recorded minutes.
- **final_gates advisory additions (shadow first, lean contract; wired 2026-12-10, verifier item 2):** `final_gates.py` invokes `small_speaker_check.py` (inputs `--narration-stem`/`--bed-stem`, forwarded by `render_chunks.py --narration-stem/--bed-stem`) and `unexpected_text_scan.py` (inputs `--text-scan-manifest/-shotlist/-pool/-stills-dir`, forwarded by `render_chunks.py --pool` with its `--shotlist/--manifest/--stills-dir`) and records both verdicts on `advisory:`/`advisory_detail:` output lines (also carried into the join's recorded final_gates detail). On the render path (`--require-film-checks`, always passed by render_chunks on a full join) NOT_RUN/INCOMPLETE advisory verdicts BLOCK (correction round 2), and since audit 2026-12-15 unexpected-text flags BLOCK unless every flag is classified `period-signage` in `text-triage.json` beside the shotlist, bound to the film sha256 (`undeclared-overlay`/untriaged/stale/wrong-hash block; the record must cover exactly the sampled flag set). Same audit: final_gates' eye leg also judges face OCCLUSION on sampled final frames (manifest occluders vs eye/mouth landmarks, `--eye-manifest` forwarded by render_chunks; required on the render path); counter_film_check proves pre-onset plate ink (bare 0 fails on ink, OCR or not; early/at-start onsets sampled); check_render section K synthesizes the mech pixel proof for diagram nodes from manifest frames/bbox (static node FAILs, frame-0 onset INCOMPLETE). Standing suite: `audit_mech_negative_tests.py` in CI. OCR bound: at most 12 stills by default (`--text-scan-max-stills`), evenly sampled across the stills dir — OCR cost measured 2026-12-10: tesseract --psm 11 took 26 s on one contact sheet, and each still takes several passes, so the scan is sampled, never whole-pack, on the render path.
- **Backup-route renders:** when the box/backup route renders, `film_parity_check.py` compares against the main-route film before publication; viewer-visible identity required, byte identity not.
- **conversion_checks promotion:** shadow from 2026-12-10; promotion to blocking only after two shadow episodes (E18, E19) with zero false blocks on shipped-calibration packets, recorded in DECISIONS at promotion.

## Front route sections (autonomous route; simplify round 3, 2026-12-12)

The front doctor route view reads these section headings and documented
commands from this file only. On the autonomous route there are no
owner-consent stops (docs/RULES.md C16): research, topic choice, script
review (شورا) and narration run without owner input; the only owner act
is the final viewing. Legacy v3.1 owner-message commands live under the
legacy heading below and are read only for witnessed v31 projects.

### 1. **Research scope and quota — autonomous; free-tier external API only.**

Research plan refuses before packaging.md (Title/Thumbnail/Hook)
exists in the project — packaging before research.

python3 -B TOOLCHAIN/run.py front research plan "$PROJECT" --config "$CONFIG"
python3 -B TOOLCHAIN/run.py front research run "$PROJECT"
python3 -B TOOLCHAIN/run.py front research status "$PROJECT"
python3 -B TOOLCHAIN/run.py front research reference "$PROJECT"

### Topic-check and comment evidence

python3 -B TOOLCHAIN/run.py front comments plan "$PROJECT" --config "$CONFIG" --video-id "$VIDEO_ID" --max-requests "$COMMENT_MAX_REQUESTS"
python3 -B TOOLCHAIN/run.py front comments run "$PROJECT" --confirm-plan "$COMMENT_PLAN_SHA256"

### 2. **Topic and sources — autonomous (شورا decides).**

python3 -B TOOLCHAIN/SYSTEM/scripts/python/research_stage.py status "$PROJECT" --brief "$BRIEF"
python3 -B TOOLCHAIN/SYSTEM/scripts/python/research_stage.py select "$PROJECT" --brief "$BRIEF" --selection "$SELECTION_JSON"
python3 -B TOOLCHAIN/SYSTEM/scripts/python/research_stage.py import-transcript "$PROJECT" --brief "$BRIEF" --video-id "$VIDEO_ID" --file "$TRANSCRIPT" --language en --agent-fetched
python3 -B TOOLCHAIN/SYSTEM/scripts/python/research_stage.py bind-comparison "$PROJECT" --brief "$BRIEF" --file "$COMPARISON"
python3 -B TOOLCHAIN/run.py front ledger create "$PROJECT" --spec "$CLAIMS"
python3 -B TOOLCHAIN/SYSTEM/scripts/python/research_bridge.py pack "$PACK_INPUTS" "$PACK" --project "$PROJECT"
python3 -B TOOLCHAIN/SYSTEM/scripts/python/evidence_tools.py episode-check "$PACK" --project "$PROJECT"
python3 -B TOOLCHAIN/run.py front research bind "$PROJECT" --pack "$PACK"
python3 -B TOOLCHAIN/run.py front draft "$PROJECT" --spec "$DRAFT"
python3 -B TOOLCHAIN/run.py front draft "$PROJECT" --spec "$DRAFT" --source-rebind-from "$OLD_LEDGER"

### Pre-Text Lock: asset availability


### 3. **Script review — autonomous (شورا), then Text Lock.**

python3 -B TOOLCHAIN/run.py front text-lock "$PROJECT"
python3 -B TOOLCHAIN/run.py front audio "$PROJECT" export

### 4. **Narration and listening — autonomous; free tiers only.**

Narration in two parts (docs/RULES.md K06).

python3 -B TOOLCHAIN/run.py front audio "$PROJECT" auto-plan --asr-max-requests "$ASR_MAX_REQUESTS"
python3 -B TOOLCHAIN/run.py front audio "$PROJECT" auto-run --asr-max-requests "$ASR_MAX_REQUESTS" --confirm-plan "$PLAN_HASH"
python3 -B TOOLCHAIN/run.py front audio "$PROJECT" align

### 5. **Directing and export.** Phase 1 supplies an exact sentence-matched

python3 -B TOOLCHAIN/run.py front audio "$PROJECT" confirm --message "$ACTUAL_LISTENING_MESSAGE" --results "$RESULTS"

### Exact v3.1 export and release

python3 -B TOOLCHAIN/run.py front consent "$PROJECT" --message "$EXPORT_REPLY" --intent-ref "$EXPORT_INTENT_REF" --quota-units 0
python3 -B TOOLCHAIN/SYSTEM/scripts/python/front_handoff_v31_export.py consent --project "$PROJECT" --ledger "$LEDGER_CSV" --bindings "$BINDINGS" --message "$EXPORT_REPLY" --intent-ref "$EXPORT_INTENT_REF"
python3 -B TOOLCHAIN/run.py front handoff-v31 "$PROJECT" --out "$OUT"
python3 -B TOOLCHAIN/SYSTEM/scripts/python/front_handoff_verify.py verify "$OUT/HANDOFF_V31.zip"

### Legacy v3.1 owner-message formats (witnessed legacy projects only)

python3 -B TOOLCHAIN/run.py front v31-topic prepare "$PROJECT" --topic "$TOPIC_REL" --brief "$BRIEF_REL" --limitations "$LIMITATIONS_REL"
python3 -B TOOLCHAIN/run.py front v31-topic accept "$PROJECT" --packet-sha256 "$TOPIC_PACKET_SHA256" --message-file "$TOPIC_REPLY_FILE" --intent-ref "$TOPIC_INTENT_REF"
python3 -B TOOLCHAIN/run.py front consent "$PROJECT" --message "$(cat "$TOPIC_REPLY_FILE")" --intent-ref "$TOPIC_INTENT_REF" --quota-units 0
python3 -B TOOLCHAIN/run.py front research v31-plan "$PROJECT" --config "$CONFIG" --topic-receipt "$TOPIC_RECEIPT_SHA256"
python3 -B TOOLCHAIN/run.py front research run "$PROJECT" --topic-receipt "$TOPIC_RECEIPT_SHA256"
python3 -B TOOLCHAIN/run.py front research v31-topic-check-plan "$PROJECT" --config "$CONFIG" --topics "$TOPICS" --output "$TOPIC_OUT" --topic-receipt "$TOPIC_RECEIPT_SHA256"
python3 -B TOOLCHAIN/run.py front research v31-topic-check-run "$PROJECT" --topic-receipt "$TOPIC_RECEIPT_SHA256" --topic-check-plan "$TOPIC_CHECK_PLAN_SHA256"
python3 -B TOOLCHAIN/run.py front comments v31-plan "$PROJECT" --config "$CONFIG" --video-id "$VIDEO_ID" --topic-receipt "$TOPIC_RECEIPT_SHA256" --max-requests "$COMMENT_MAX_REQUESTS"
python3 -B TOOLCHAIN/run.py front comments run "$PROJECT" --confirm-plan "$COMMENT_PLAN_SHA256" --topic-receipt "$TOPIC_RECEIPT_SHA256"
python3 -B TOOLCHAIN/run.py front v31-consent-packet "$PROJECT" --scope topic --receipt "$RECEIPT_SHA256"
