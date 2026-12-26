# Capability registry

Dated, proof-based record of routes this operation has actually executed.
An entry exists only after a live run proved it; "proven" dates below are
execution dates, not adoption or intention dates. When a route breaks,
update its entry with the failure date instead of deleting the history —
a dead route recorded plainly is what stops the next agent re-trying it.
Active rules remain in docs/RULES.md; this file records what works,
through which route, and where it stops working. Last updated 2026-12-10.

## Research and competitor intelligence

### Competitor transcripts (yt-dlp captions)

- **Capability:** full spoken-content transcripts of competitor videos
  for the comparison stage (hooks, structure, figure density, endings).
- **Route:** `scripts/transcript_fetch.py --video-id ID --packet DIR`
  (standalone revival 2026-12-10): yt-dlp captions first, then
  Innertube/timedtext, owner-supplied file (`--owner-file`) last.
  Writes `packet/transcripts/<id>.txt` + typed
  `transcripts/manifest.json` (type/origin/method/date/SHA-256) in
  the exact shape the comparison seal accepts — verified against
  `episode_state._typed_transcript_problems` returning no problems.
  yt-dlp is not on PATH; the wrapper finds the runtime venv copies.
  Innertube/timedtext currently returns empty bodies without a PO
  token (executed 2026-12-10), so yt-dlp is the working leg.
- **Proven:** 2026-11-19 (first competitor-transcript runs);
  2026-12-10 re-run obtained 23/24 transcripts across 7 target queries.
- **Limits:** a video with no automatic captions and no subtitles
  yields nothing — 2026-12-10: `U5IyUFqUN88` (90 min, 153,278 views)
  had neither; its spoken content stayed unverified and only
  description/comments could be used. Record such a gap plainly;
  never substitute description text for spoken content. Transcripts
  are required for competitor analysis — descriptions/chapters alone
  were ruled insufficient by the owner 2026-12-10.
- **DownSub is a provenance label only.** It names the owner's own
  retrieval method for files he supplies when agent retrieval fails
  (labelled `owner_supplied`, K25); no agent route retrieves through
  DownSub, and the label is not independent authentication.

### Competitor comments (YouTube Data API `commentThreads.list`)

- **Capability:** top comments of competitor videos for viewer-demand
  mining (what viewers ask, correct, and request next).
- **Route:** THE standing comment-mining route is
  `scripts/comment_mining.py --video-id ID --out DIR` (standalone
  revival 2026-12-10): official YouTube Data API v3
  `commentThreads.list`, `order=relevance`, on the existing
  yt_outlier quota transport (`YouTubeAPI.comment_threads`;
  `commentThreads.list`/`comments.list` costs registered explicitly
  in both shipped config examples at 1 unit/call, general bucket).
  Writes `comments.json` in the shape the comparison seal accepts,
  with the quota spend recorded in the file. The project-bound
  `front_comments` consent machinery remains for front projects;
  it is no longer the only way to mine comments. Standing step
  recorded in docs/DECISIONS.md 2026-12-10.
- **Proven:** 2026-12-10 live run — 7 queries, 24 videos, 262 comments
  fetched for ~26 quota units total; same day the standalone entry
  fetched 50 top comments for `JdbHktGgztY` for exactly 1 recorded
  quota unit.
- **Limits:** comment volume exists only where distribution already
  happened (19 of the 24 videos had ≤4 comments, mostly the channel's
  own pinned question) — absence of comments is itself the finding,
  not a fetch failure. Quota cost is per call, so batch statistics
  and cap `maxResults` before widening the video set.

### Station-1 demand evidence entries (standalone revival, 2026-12-10)

Project-free entries in `scripts/` on the existing yt_outlier quota
transport (state/quota ledger in `runtime/yt-revival/`, retries forced
to 0, every spend recorded in the dated output file). Wired into
docs/PRODUCTION-LINE.md (station 1).

- **Topic check per candidate:** `scripts/gate1_topic_check.py
  --topic T --query Q --match TERMS --out DIR` — 3 searches + stats.
  Proven 2026-12-10 on Greenbacks (`what were greenbacks`): 14
  candidate-eligible long-form videos, verdict INSUFFICIENT pending
  relevance review (by design — the verdict counts only reviewed
  candidates; candidate counts are the pre-review evidence), quota
  5 calls first run. Leader: `JdbHktGgztY`, 387,689 views on a
  6,660-subscriber channel.
- **Discovery / outlier scoring:** `scripts/gate1_outlier.py --query Q
  --out DIR` — 1 search + videos + channels, scored views/subscriber
  and views/day, small-channel (<100k subs) outliers flagged.
  Proven 2026-12-10 on `what were greenbacks`: 19 videos, 5
  small-channel outliers, top 58.21 views/subscriber, quota 3 calls.
- **Autocomplete:** `scripts/gate1_autocomplete.py --query STEM
  --out DIR` — YouTube suggestions, no key, no quota, dated JSON.
  Proven 2026-12-10: `what were greenback` returned 12 completions
  headed by the exact target query.
- **Google Trends:** `scripts/gate1_trends.py --query Q --out DIR` —
  direct trends.google.com explore/multiline endpoints (no key, no
  pytrends), YouTube property first, web fallback recorded, dated
  JSON with direction. Proven 2026-12-10: `greenbacks` US 5-y
  YouTube property = falling (recent mean 10.33 vs prior 16.92,
  262 weekly points). Session warmup is required or explore returns
  HTML; bounded retries are built in. Trends stays a station-1 step —
  it is scripted now, not a fiction step.

### Analytics checkpoint pull — full metric set; Analytics API resolved 2026-12-10 (live pull verified)

- **Entry:** `scripts/analytics_checkpoint.py --video-id ID
  --checkpoint-day 7|14|30 --out DIR [--studio-json FILE]
  [--end-date YYYY-MM-DD]` refreshes the existing OAuth token,
  pulls the full growth-plan metric set (below), merges the Studio
  read, and writes per-target verdicts vs the day-7/14/30 targets
  in docs/growth-30day-plan-2026-12-10.md (baseline 2026-12-10:
  50 views, 489 impressions, CTR 2.3%, 0 new / 60 total
  subscribers). Each Analytics query runs separately: a refusal is
  recorded per metric (`status: blocked`, HTTP status, blocker,
  exact Studio field), never as one blanket failure, and a target
  whose input is missing verdicts `not_evaluable` — no proxy is
  substituted (search views ≠ search impressions;
  engagedViews/views ≠ Shorts viewed-vs-swiped).
- **Blocker, resolved 2026-12-10:** earlier that day the pull was
  refused HTTP 403 `insufficientPermissions` — the token's scopes
  were `youtube.force-ssl` + `youtube.upload` only, without
  `yt-analytics.readonly`. The owner then re-consented with
  `yt-analytics.readonly` and enabled the YouTube Analytics API,
  and a live pull verified the fix the same day (30 days: 41
  views, 180 watch minutes, 0 subscribers gained). The dated
  blocker record, annotated with this resolution, is committed at
  the analytics-blocker record (archive tag `archive/closed-packets-2026-12-11`) (no
  credentials). The script needed no change; if access ever
  regresses it still records a refusal per metric in its dated
  output.
- **Metric coverage** (API = YouTube Analytics API, pulled
  automatically; Studio is read only for the `studio_only` rows —
  impressions, CTR, search impressions, Shorts
  viewed-vs-swiped — and as a fallback if an API query is ever
  refused):

  | Metric | Analytics API | Studio field (exact; studio-only or fallback) |
  |---|---|---|
  | views / watch minutes / avg view duration (7/14/28 d) | `views,estimatedMinutesWatched,averageViewDuration` | Analytics > Overview, range: Views / Watch time (hours) cards (`views_28d`, `watch_time_hours_28d`) |
  | subscribers gained/lost, new since baseline | `subscribersGained,subscribersLost` | Analytics > Audience, 2026-12-11..checkpoint: Subscribers net change (`new_subscribers_since_baseline`) |
  | subscribers total | Data API `channels.list?part=statistics&mine=true` | Analytics > Audience: Subscribers total (`subscribers_total`) |
  | traffic sources, search views/week | `insightTrafficSourceType` × views | Analytics > Reach, 7 d, traffic-source table: YouTube search row, Views (`search_views_7d`) |
  | search terms + count | `insightTrafficSourceDetail` filtered `YT_SEARCH` | Analytics > Reach: YouTube search terms table, every term (`search_terms` list) |
  | top video views 28 d | `video` dimension × views, sort -views | Analytics > Content, 28 d: Top content top Views (`top_video_views_28d`) |
  | Shorts views/engaged views (context only) | `video` × `views,engagedViews`, filter `creatorContentType==shorts` | Content > Shorts views column |
  | impressions 7/14/28 d | **no API metric** (`studio_only`) | Analytics > Reach, range: Impressions card (`impressions_7d/14d/28d`) |
  | CTR 28 d | **no API metric** (`studio_only`) | Analytics > Reach, 28 d: Impressions click-through rate card, % as shown (`ctr_28d_pct`) |
  | search impressions 7 d + baseline week | **no API metric** (`studio_only`) | Analytics > Reach, traffic-source table: YouTube search row, Impressions (`search_impressions_7d`; baseline week 2026-12-04..10 = `baseline_search_impressions_7d` — never recorded, day-7 target is `not_evaluable` without it) |
  | Shorts viewed-vs-swiped (median) | **no API metric** (`studio_only`) | Per Short: Content > Shorts > open Short > Analytics: Viewed vs swiped away viewed % (`shorts_viewed_vs_swiped_pct` list; script takes the median) |

- **Checkpoint procedure:** the day-7/14/30 crons
  (`growth-checkpoint-day7` 2026-12-17, `-day14` 2026-12-24,
  `-day30` 2027-01-09) pull the API metrics automatically by
  running the script; the only Studio read (editor-access
  account) is the studio-only metrics — impressions, CTR, search
  impressions, Shorts viewed-vs-swiped — supplied as one JSON
  object via `--studio-json`. The crons report the script's
  `evaluation` verdicts. Studio values fill only
  missing/blocked/studio-only metrics; an API value is never
  overwritten. Do not report Analytics API numbers that were
  never pulled. CTR -> packaging (2026-12-25): the day-2 (48h)
  and day-30 outputs carry `packaging_recommendation`
  (`timeledger.packaging-recommendation.v1`: CTR vs the 2.3%
  baseline and the 4% target -> action repackage / tighten /
  keep, or measure_first when CTR was not read), signed with
  the rest of the output; `scripts/distribution_record.py`
  carries it into the 48h row and the next episode's
  packaging.md answers it (docs/PRODUCTION-LINE.md station 1).
  Offline proof: `scripts/test_analytics_checkpoint.py`
  (fixture responses, 403-per-metric, Studio merge, target
  verdicts, packaging recommendation).

## Production

### Render (GitHub Actions main route, box backup)

- **Capability:** full-episode film render from the sealed shot list.
- **Route:** GitHub Actions is the main render route from Episode 17;
  the Boxes.dev box is the backup route. kit-builder is public, so
  Actions minutes are unlimited on the free allowance.
- **Proven:** parity calibrations completed 2026-12-08/09 across three
  episodes — box and Actions films agree on everything the viewer
  sees and hears (on-screen text word-for-word identical, audio
  identical); first main-route render was Episode 17.
- **Limits:** the two routes are **not byte-identical** — parity is
  judged on decoded frames, text regions and audio, never on file
  hashes across routes. Encode determinism holds only at threads=1;
  ABR+VBV at threads=3 is not repeatable, so parity thresholds are
  calibrated only on deterministic encodes. The box pauses when idle:
  a long box render needs periodic contact and a watcher, and a
  relaunch must first prove the old render pair is dead by PID.

### Archive image discovery (Arkivism)

- **Capability:** one search across 51 open archives (Library of
  Congress, Met, Smithsonian, Rijksmuseum, NASA, and others) for
  episode imagery, by plain-language description and visual
  similarity.
- **Route:** arkivism.com as the image stage's discovery front-end;
  every item backlinks to its original institutional record. Search
  needs no account.
- **Proven:** adopted 2026-12-05 and used from Episode 15 onward.
- **Limits:** its public-domain label is a pre-filter, **not proof** —
  the pool entry binds the licence from the original source page,
  never from Arkivism's label alone. Discovery success does not
  waive the per-image permission check.

### Thumbnails (Google Flow)

- **Capability:** thumbnail base image, agent-built, one per video (owner 2026-12-11).
- **Route:** Google Flow (flow.google.com) in the cloud browser on
  the owner's Pro account: New Project, model Nano Banana 2.1,
  aspect 16:9, outputs x4 (the x2 default must be changed). One prompt x4 = 4 images; project menu → Download project gives one zip.
  The agent then typesets the text itself at exactly 1280×720.
  Every prompt includes the phrase "YouTube Thumbnail".
- **Proven:** route verified end to end 2026-12-02 (4 JPGs at
  1376×768 per x4 generation, 0 credits charged); used per episode
  since (E13 on 2026-12-03, E14 on 2026-12-04).
- **Limits:** account-bound — the Pro subscription moved accounts on
  2026-12-04 after the first account's Pro was deactivated; verify
  the signed-in account holds Pro before a session. If none of 4
  variants fit, re-roll or revise the prompt; generation is free.
  Flow output is the base image only — text is never trusted to the
  image model.

### Final-film QC review (independent cold pass)

- **Capability:** cold first-viewer review of the finished film
  (factual, visual and audio defects) before the owner watches.
- **Route:** no named route is mandatory (docs/RULES.md A15;
  STAGE_RULES F7) — any independent reviewer route actually run
  counts, recorded by name. Known routes as actually used:
  Gemini web / AI Studio and Qwen (audio+video), on one
  compressed review copy (480p, ~17 MB for a ten-minute film)
  shared by all reviewers. Gemini Neon is reserved for
  consultations and bottlenecks, not routine QC.
- **Proven:** in continuous use through E15–E17 final reviews
  (2026-12-07 → 2026-12-10); E17 cold review found no factual error
  in the narration.
- **Limits:** web routes can
  fail provider-side — a failed review is recorded as incomplete, never
  reported as a pass, and the same compressed copy is reused for
  every reviewer so verdicts stay comparable.

## Publication

### YouTube API upload and metadata

- **Capability:** private-draft upload, captions, thumbnail,
  scheduling, and metadata updates (description, chapters, playlist
  membership) through the official YouTube Data API v3, with
  read-back verification.
- **Route:** `scripts/youtube_upload.py` with the channel-bound OAuth
  token (permanent, In-production app since 2026-11-20); channel
  binding verified via `channels.list` before any upload. Studio
  work (Test & Compare, location, recording date, comment pinning)
  runs in YouTube Studio under the editor-access account granted
  2026-12-03.
- **Proven:** every episode upload E11–E17; 2026-12-10 repackaging
  run updated descriptions E1–E17, added missing chapters and fixed
  playlist membership, all read-back verified, schedules untouched.
- **Limits:** the API **refuses title updates while a Test & Compare
  test is running** — executed 2026-12-10 on E1–E10, error
  `UPDATE_TITLE_NOT_ALLOWED_DURING_TEST_AND_COMPARE`. Title changes
  during a test are applied in Studio by editing the Test & Compare
  pairs. Studio also rejects a future recording date — set it on
  recording date. Studio post-upload order: docs/PRODUCTION-LINE.md
  station 7 (`studio_order`), its single home.

### Daily Shorts upload (youtube_upload `shorts` subcommand)

- **Capability:** two Shorts per day in the cadence slots (docs/RULES.md C16 is the one home of the times; manifest item `slot`: 1 or 2),
  private insert then scheduled `publishAt`, recording date =
  publish day, read-back verified; resume-safe via `uploaded.json`.
- **Route:** `scripts/youtube_upload.py shorts --batch-dir DIR
  --tags TAGS.json [--dry-run]` — manifest items carry file, date,
  episode, episode_id, title, hook, hashtags; tags are copied from
  the source episode; category 27; description line 1 is
  "Full episode: <url>". Each upload is registered with its
  episode_id and related video / 48h metrics "pending"
  (`scripts/shorts_registry.py record` fills them). Folded into the gated youtube_upload binding
  2026-12-10 (the runtime driver it replaces called the gated upload
  calls directly, which the WS4 gate proof refuses).
- **Proven:** batch 1 uploaded and scheduled 2026-12-11→17
  (DECISIONS 2026-12-10, publishAt read-back verified); the
  subcommand's dry-run against that batch reproduces its seven
  publishAt values exactly.
- **Limits:** related video and location have no API — Studio-only,
  set by the daily-short-verify cron. Never upload a Short file
  still being encoded (batch 1 lost two uploads that way);
  ffprobe-verify duration/dimensions/audio first. Publish time is
  computed in America/New_York, so the UTC instant shifts
  with EDT/EST (slot times: docs/RULES.md C16).

### Publication checklist — playlist read-back

- After an episode is added to its playlist(s), **read the membership
  back** (API `playlistItems` or the Studio playlist view) and verify
  the episode is present in at least one playlist before calling the
  publication step done; record the playlist name(s) with the
  publication record. A playlist add that was sent but never read
  back counts as not done.
- **Proven:** 2026-12-10 repackaging — new playlist "Central Banks &
  the Fed | Time And Ledger" created, membership gaps fixed
  (E2/E4/E6, E6), read-back verified; every episode E1–E17 is in
  ≥1 playlist. Playlists-before/after evidence:
  `runtime/growth/audit-2026-12-10/`.

## Consultation routes

### Infinall (Fable 5.2 / GPT-6.2 Astra, one voice family)

- **Capability:** external consultation/audit answers from Fable 5.2
  and GPT-6.2 Astra for شورا rounds, coding and reviews.
- **Route:** owner-provided Infinall account, signed in through the
  Secure Vault with an owner-relayed one-time code when needed.
  The two models return near-identical answers, so they count as
  ONE voice family in شورا, never two independent voices.
- **Proven:** provided 2026-12-03; access restored 2026-12-09 and
  Fable 5.2 answered the Episode 17 شورا round the same day.
- **Limits:** both models are live under a promotional unlimited
  tier that may end without notice — re-verify before planning a
  round around them. No GitHub connector exists on Infinall; never
  paste the production GitHub token there. Lumosel is out of the
  roster (HTTP 403 paid-plans-only, 2026-12-06; DECISIONS roster
  entry 2026-12-10) — do not route consultations to it.

### nanoMuse box agent (PAUSED by owner 2026-12-10)

- **State: paused.** Owner order 2026-12-10: turn it off for
  now. Service stopped on the box, the 1-minute keeper hook
  (`nanomuse-keepalive`) and the 5-minute keep-alive cron
  (`nanomuse-box-keepalive`) are disabled, and the project URL
  returns 503. Install and `~/nanomuse/.env` stay intact on
  `boxes-render-proj3`; the box may sleep.
- **Restart:** dvb exec to the box, then
  `cd ~/nanomuse && setsid nohup ./run-serve.sh >/dev/null 2>&1 < /dev/null &`
  then `dvb-onbox url claim nanomuse --take --json` on the box,
  verify `/api/health` from outside, and re-enable the keeper
  hook + keep-alive cron.
- **Capability:** an extra agent (nanoMuse 1.0.11,
  open-source) on the never-used box `boxes-render-proj3`, for
  background tasks that do not need a fast answer. Owner ruling
  2026-12-10: use it anytime for non-urgent work (superseded
  the same day by the pause above until he re-enables it).
- **Model:** free DeepSeek via the owner's Numes key
  (`deepseek/deepseek-v4.1-flash:free`, base
  `https://api.numes.ai/api/v1`); key lives only in the box
  `~/nanomuse/.env` (0600). Xingchi rejects nanoMuse as a client
  (403, listed coding clients only) — do not retry that route.
- **Invoke (agent):** dvb exec to the box, then
  `cd ~/nanomuse && .venv/bin/nanomuse run "<task>"`.
  Service: `nanomuse serve` on port 8787 via `run-serve.sh`
  (self-restarting). While running it needs the keeper hook +
  keep-alive cron (boxes pause when idle); both are disabled
  while paused.
- **Owner access:** the project URL is recorded in agent
  memory/vault, never in this public repo (removed
  2026-12-11, Batch 4); sign-in token is
  `NANOMUSE_SERVER_TOKEN` in the box `.env` — never commit it.
  Verified from outside 2026-12-10: `/api/health` answered ok
  with auth required.
- **Limits:** very slow (free model). Never put it on a
  deadline path, never give it credentials beyond its own key,
  and re-verify it answers before relying on a result.
