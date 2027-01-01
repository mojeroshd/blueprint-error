> Scope: owner decisions. Active rules: docs/RULES.md.

Visual owner verdicts belong in the [Studio catalog](https://github.com/mojeroshd/studio/blob/main/docs/CATALOG.md). This append-only register records Kit and Phase 1 decisions. An entry is evidence of only its stated scope, never a replacement for a hash-bound gate receipt.

Entry template (mandatory from 2026-12-10, audit root-cause fix): every new
entry that reverses or replaces standing wording carries a line
`active wording replaced:` naming each file/rule whose active text changed
and the superseded phrases removed, and the same change adds those phrases
as banned-string fixtures in `TOOLCHAIN/tests/test_rules_docs.py` so the old
wording cannot silently return to an active document. An entry without that
line has not finished replacing the old wording. Machine scope
(`reversal_template_errors` in that test file, verifier item 5): every entry
whose entry date (the heading's first date, or a recorded/strengthened date
a backfill heading names) is after 2026-12-10, and every undated entry
except the standing project-goal
entry carries the line, naming each file/rule changed or writing
`active wording replaced: none` when nothing was replaced; entries dated
2026-12-10 or earlier are not retro-failed.

# Owner decisions

## Project goal (standing)

Date: 2026-11-11. Scope: governs every advisor and agent proposal until changed by the owner. The owner's exact message in [this chat](https://app.notion.com/chat?t=41505dc66def80ee8f5200a9c6fd7b06), verbatim:

> «هدف ثابت پروژه: یک کانال انگلیسی یوتیوب دربارهٔ تاریخ پول و اقتصاد آمریکا. من موضوع می‌دهم و پنج تأیید؛ کیت یک ویدیوی ۹ تا ۱۰ دقیقه‌ای با ارائهٔ تجاری و بستهٔ انتشار تحویل می‌دهد؛ انتشار با خودم است. معیار موفقیت فعلی: سه ویدیوی منتشرشده تا ۲ دی ۱۴۰۵ (۲۳ دسامبر ۲۰۲۶). موضوع خوب یعنی تقاضای ثابت‌شده و یک سؤال روشن؛ شکاف اثبات‌شده لازم نیست. تا آن زمان کیت فقط برای رفع خرابی‌هایی تغییر می‌کند که جلوی تحویل ویدیو را می‌گیرند. درآمد یوتیوب و کیفیت انگلیسی نگرانی مشاور نیست. هر پیشنهادی که به این هدف کمک نکند به فهرست کارهای بعدی می‌رود.»

## Historical decisions imported 2026-11-10

The following original decision-section text is retained verbatim from the [last pre-consolidation handoff at 629dbd05](https://github.com/mojeroshd/kit-builder/blob/629dbd05/docs/ADVISOR_HANDOFF.md). The [preserved context at c6bd5a4](https://github.com/mojeroshd/kit-builder/blob/c6bd5a4/docs/ledger/task/docs-owner-context-history.md) also retains it. Earlier original handoff decisions appeared at [6918f41](https://github.com/mojeroshd/kit-builder/blob/6918f41/docs/ADVISOR_HANDOFF.md); later wording supersedes the historical status where it says so. Dates in the text are decision dates where explicitly given; otherwise the original date is not recorded here. Translations and owner-reported wording are not presented as original-language messages. The source history remains immutable.

- Owner standing decision, verbatim, 2026-11-08: «تصمیم ثابت: همهٔ رونوشت‌هایی که من می‌فرستم را با اسکریپت شخصی خودم از زیرنویس عمومی همان ویدئوی یوتیوب گرفته‌ام و بدون تغییر می‌فرستم.» For K04, record these as `owner_supplied`, obtained with the owner's personal script from the same video's public YouTube captions, and supplied unmodified. Cite this standing owner decision rather than asking again about transcript provenance. It does not establish original download dates, completeness, authenticity, or waive any other gate. Source: current owner chat.
- Owner decision for topic research: weight evidence of an audience gap equally with demand in final ranking; neither criterion replaces the other. See [topic research ledger](ledger/task/first-episode-topic-research.md).
- Owner decision on comment approvals: the owner-reported chat relay blocks bursts of messages, so use the implemented hash-bound consent manifest to approve multiple exact per-video plans in one sentence. This supersedes the older separate-message procedure below for that manifest route, not individual plan scope, request caps, 403 stops, or any other gate. See [friction log](FRICTION_LOG.md) and the topic research ledger.

- Owner decision, verbatim, 2026-11-08: «برای من مصرف کامل سهمیهٔ رایگان روزانه اشکالی ندارد؛ کیفیت پژوهش از صرفه‌جویی در سهمیه مهم‌تر است. این را در تصمیم‌ها ثبت کنید. هنوز موضوعی انتخاب نمی‌کنم.» Source: current owner chat. Free-tier limits and the existing scoped-consent, quota, no-retry and other gates remain in force; this preference is not approval of a particular research or comment plan.
- Owner decision, verbatim, 2026-11-08: «تأییدهای جداگانه برای نظرهای هر ویدئو را می‌پذیرم.» This accepts the procedure, not any individual video request. Advisor direction: complete expanded metadata research first; then show each actual single-video, one-request plan separately for individual owner approvals.

- Owner decision, verbatim, 2026-11-08: «معیار بسته شدن مرحلهٔ ۲ پذیرش من است، نه پذیرش Gemini؛ نظر Gemini فقط شاهد بررسی است. با پذیرشی که برای test-rehearsal-03-map3 دادم، مرحلهٔ ۲ بسته است.» Acceptance evidence: [Studio timeline ledger at 63d70e3](https://github.com/mojeroshd/studio/blob/63d70e3bc113d48c9d4dee1b9433b5345d2b76db/docs/ledger/task/rehearsal-03-timeline.md). No Gemini acceptance is asserted.

- Advisor transition, Rehearsal 03: the owner approved the exact six-sentence script and the episode-specific `EDITORIAL_TEST` decision together. Those approvals do not waive other gates. The platform review previously blocked ambiguous transcript provenance; the clarified route now records the proven supply date and the owner-stated unknown download date. The owner separately approved the research brief and limitations, and then approved the corrected ledger and unchanged text for Text Lock. Real EpisodePack validation and research binding passed; the full new owner-review packet matched the preview and the fresh review passed. Text Lock has been issued, narration exported, and an exact audio plan prepared. The owner declared both associated provider accounts free without payment methods. The former 2,000-request audio plan and its approval are superseded. After restore, the owner separately approved the 10-request plan and the documented auto-run completed once: one Gemini synthesis and one Groq ASR call returned HTTP 200, alignment passed with 100% coverage, and the resulting private checkpoint was uploaded and hash-verified. The owner explicitly confirmed all six actual listening checkpoints; the native confirmation and private checkpoint were verified. The owner separately approved private v3.1 handoff with six disclosed quotation gaps; the real nine-member package passed independent verification as EXPORTED_WITH_GAPS and was privately released. Studio received scoped approval to render and privately release the corrected video and did so as [test-rehearsal-03-map3](https://github.com/mojeroshd/studio/releases/tag/test-rehearsal-03-map3). The owner accepted and locked that exact version as the then-final result, as verified in [Studio main’s timeline ledger](https://github.com/mojeroshd/studio/blob/63d70e3bc113d48c9d4dee1b9433b5345d2b76db/docs/ledger/task/rehearsal-03-timeline.md); stage 3 is DONE. Studio locked the map, comparison and timeline catalog rows. The owner’s acceptance closes stage 2; Gemini acceptance is not recorded and is not the criterion. The owner deferred the remaining issues to later work, not changes to the accepted video or new gates. Public publication remains unapproved. See the [handoff task ledger](ledger/task/rehearsal-03-handoff.md). Evidence and verified private checkpoints are in the [research task ledger](ledger/task/rehearsal-03-research.md) and [audio task ledger](ledger/task/rehearsal-03-audio-plan.md).
- MVP findings and proposed fixes are in [Backlog](../PROJECT.md#backlog): derive the numeric quota grant from recorded standing approval and verified limits; combine the informed topic choice and editorial decision without dropping the demand test; and protect local artifacts with stage-bound verified private checkpoints. None of those fixes has been implemented or waives a gate. See [friction on the research branch](https://github.com/mojeroshd/kit-builder/blob/b2492f9e4836a5d503f46193b6b0c3adbf1e56d6/docs/FRICTION_LOG.md).
- Owner communication: short, plain spoken Persian, with reports beginning with a three-line maximum `برای صاحب کار` section; Gemini’s entire analysis must be in one plain code block. The owner-selected map look remains test-v9. The editorial demand filter remains in force; the approved `EDITORIAL_TEST` is specific to this unpublished episode and is not a waiver of research or other gates. See [audience selection](../TOOLCHAIN/RULES/audience-selection.md).

- On 2026-11-07 the owner chose the money behind the Transcontinental Railroad for Rehearsal 03 and stated, translated verbatim: "The test video must be a short MVP so the process is checked. This video will never be published. Our goal is to find possible bugs and fix them, to build a stable, repeatable path for the main videos in future." The requested script is about six sentences and 30–45 seconds; this is test-only scope, not permission to publish or a waiver of the existing gates.

- On 2026-11-07 the owner chose to build map, timeline/date and comparison scenes inside Rehearsal 03, one at a time on real source-supported handoff sentences, starting from Studio catalog rows; the owner chose the test-v9 route-map look. Rehearsals 01 and 02 are too short to carry all three scene types. Studio’s [map discovery](https://github.com/mojeroshd/studio/blob/b8a6f3d054871fb9163e105c9ec2539d4eb7b4e9/docs/ledger/task/lean-map.md) found no sentence in either handoff naming movement between two places: the closest, B2_C2, says “The bond lots were purchased by the New York agency of the Dominion Bank of Canada.” It names no destination, so a route would be unsupported. The Rehearsal 03 topic has been chosen; never add sentences without source support (K03).
- The lean document scene is locked at Studio main 2eac77551e7a22880c265b8fd449f4252b2a8be7 (private test-rehearsal-01-lean-doc3): full-width cover, vertical tilt, scanner edges cropped, 0.88 caption box on documents, gold C highlight 0.65 over the complete clause, abutting bands, soft bottom fade. Accepted by the owner on 2026-11-07.
- The lean photo template is locked at Studio main 62a01ff1ba0d50487e623fee5dde39c2aaa70f4a (private test-rehearsal-02-lean4): full-frame cover; text-heavy posters at cover scale with vertical tilt only; photos keep their round 3 moves; one fixed lower-third caption; 0.5 s dissolves; static 3 s institution end card; source URLs in release notes. Owner and Gemini accepted it on 2026-11-07. Change it only for a new owner complaint.
- Ready sources to search first before designing any scene (A16, S30): calesthio/OpenMontage (AGPL-3.0; documentary-montage pipeline, adopted for the photo template); Vincentwei1021/video-talkcraft (licence unclear, ideas only); Remocn/remocn (MIT; transitions, backgrounds, scenes); iart-ai/motion-skills (MIT; data-viz and explainer skills); zhuyansen/awesome-claude-video-skills (curated list); JuneYaooo/rea-video (reverse-engineers a reference video; paid-provider need unverified). Read at most three per round and render within the round.
- Owner-supplied Gemini review of lean4: "This now looks and feels like a professional historical documentary"; remaining items are "minor polish only". Owner decision, verbatim in translation: "In my view it is good. I trust you and Gemini; I agree with whatever you decide. Always tell Gemini to deliver its analysis inside a simple plain code block."
- Phase 1 completed an end-to-end new-topic rehearsal: the private `rehearsal-02-handoff-v3` release contains the verified v3 handoff. This is evidence for that rehearsal, not a guarantee for all future topics.
- Phase 2 uses the isolated lean render path for v3 handoffs (S50): ready Remotion templates, four delivery checks, and owner plus Gemini review after each video round. The private first result is `test-rehearsal-02-lean`. Owner-reported feedback: "Almost everything is good, but it keeps doing repeated zooms. It has no transitions either."
- Historical, owner-reported: round 2 was sent to Studio as `task/lean-render-2`, requesting varied motion, cross-dissolves, cropped scanner borders, smaller captions, a static end card naming institutions, and URLs in release notes. At the earlier verification, no `test-rehearsal-02-lean2` release or remote `task/lean-render-2` branch was found; the later lean3 and lean4 results supersede that status.
- The four separate hash-chained Phase 1 owner approvals remain: Text Lock, exact audio plan, listening and exact export hashes. The content-derived approval design was stopped: Kit Builder `task/content-approvals` remains unmerged history; lessons L203–L205 describe the gaps.
- The owner stated verbatim: “روی حساب‌های Gemini و Groq مربوط به این دو کلید هیچ کارت بانکی یا روش پرداختی وصل نیست و هر دو رایگان‌اند. ادامه بده.” This is the owner-declared free-tier basis for these keys; it is not an independently verified billing record, and it does not carry consent across a restore.
- Owner-reported free-tier decision, provided verbatim in translation: "I always use free plans and I am never charged. If the daily maximum is used up, it does not matter to me; I have credit again the next day." Provider use is free tiers only; request caps remain in code because the platform review declined removing them. The agent uses the kit's documented per-run caps (README) without asking the owner, never above that provider's free-tier daily limit. The actual account-specific limits and existing default values have not been verified to match; do not assume a free-tier setting guarantees no charges.
- Owner-reported licensing preference, provided verbatim in translation: "I work alone; do not worry so much about licences." It does not waive the active asset and tool licence rules. Image source URLs remain recorded for credits and release notes.
- Studio `task/photo-template` is unmerged history at `630ed3f`: the label-gate approach did not produce a video. Its last recorded blocker was rejection of a valid institutional record URL before rendering.

- Owner method for graphics (2026-11-08): owner-made textless AI images may serve as graphic backgrounds/props only; all text, numbers, charts and labels are rendered by code; historical photos and documents stay real archival. In the video-review Context line, describe graphic backgrounds accordingly.

## 2026-11-08 — Rehearsal 03 audio2 lock

Scope: exact private Rehearsal 03 audio2 sample, not other changes, a new render or public publication. Owner: “نسخهٔ audio2 را قبول می‌کنم و قفل می‌شود.” Evidence: [Studio owner-decision ledger, recorded 2026-11-08](https://github.com/mojeroshd/studio/blob/7b3ffbed0a9f7378bac858f24f84e8926f14b86b/docs/ledger/task/rehearsal-03-audio2-lock.md), [private release](https://github.com/mojeroshd/studio/releases/tag/test-rehearsal-03-audio2).

## 2026-11-10 — Publication material and owner-created thumbnails

Scope: publication-package draft; prompts for the owner, not agent-generated thumbnail images, publication, upload, or gate approval. Exact message, [this chat](https://app.notion.com/chat?t=414289fc81298047abd000a9791d14b4):

> «برای بسته انتشار نمیخوام خود ایجنت عکس‌های تامنیل رو بسازه. به جاش ۳ تا پرامپت بده که خودم با هوش مصنوعی نانوبنانا تامنیل‌ها رو بسازم.
> ۳ تا عنوان هم که مرتبط با تامنیل‌هاست بسازه. تصاویر باید کلیک‌بیت باشن ... تامنیل‌ها و تایتل‌ها باید از ۳ زاویه مختلف از دل ویدیو ساخته بشن.
> دیسکریپشن، تگ‌ها و سوال مخصوص پین کردن در کامنت‌ها رو بده.»

## 2026-11-10 — Silver round-five style lock

Owner: «چک کردم ویدیو خوبه.» Scope: the style of the four-shot private sample `test-silver-v31-chosen-style-05` only; not final-video acceptance, an entire episode, rights clearance or publication. Canonical visual verdict and evidence: [Studio catalog at 8ea0b73](https://github.com/mojeroshd/studio/blob/8ea0b73/docs/CATALOG.md), [owner-verdict ledger](https://github.com/mojeroshd/studio/blob/dea74fa/docs/ledger/task/style-lock-round5.md), [private sample](https://github.com/mojeroshd/studio/releases/tag/test-silver-v31-chosen-style-05).

## 2026-11-10 — SRT in the publication package

Scope: include subtitles in the publication package. Exact owner message, [this chat](https://app.notion.com/chat?t=414289fc81298047abd000a9791d14b4): «داخل بسته انتشار باید فایل SRT زیرنویس هم باشه» Studio supplies the rendered-cue SRT; Kit validates and packages it, but does not generate subtitle timing. This does not authorize upload or publication.

## 2026-11-10 — Owner-made thumbnail format

Scope: future thumbnail format and owner-made images, superseding the prior 1920×1080 JPEG-only and agent-made-image requirements, not publication or other gates. Exact owner message, [this chat](https://app.notion.com/chat?t=414289fc81298047abd000a9791d14b4):

> «تأیید می‌کنم قانون تامنیل تغییر کند به: نسبت ۱۶:۹، حداقل ۱۲۸۰×۷۲۰، قالب JPG یا PNG، حداکثر ۲ مگابایت، بدون بزرگ‌نمایی مصنوعی. تصاویر را خودم با نانوبنانا می‌سازم.»


## 2026-11-10 — Merge criteria and 1929 opening selection

Scope: advance merge approval under the specified test conditions; select the first ten sentences of the current draft for the one-minute opening and permit offline preparation and checks only. This does not grant Text Lock, provider access or publication. Exact owner message, [this chat](https://app.notion.com/chat?t=414b445c30b8807288bc00a9a7e8a127):

> «تأیید می‌کنم: ادغام هر کار بعد از پاس شدن آزمون‌های اصلی و آزمون‌های خود کار مجاز است، به شرطی که آزمون گسترده هیچ خطای تازه‌ای نسبت به نسخهٔ اصلی نداشته باشد؛ خطاهای قدیمی به‌عنوان بدهی ثبت‌شده باقی می‌مانند. همچنین ده جملهٔ اول متن فعلی برای شروع یک‌دقیقه‌ای انتخاب شود و فعلاً فقط آماده‌سازی و بررسی آفلاین انجام شود، بدون تماس با سرویس‌ها یا انتشار.»

## 2026-11-10 — Additional background images and opening visual approach

Scope: Studio may ask the owner later for additional owner-made background images for other concepts to reduce repetition. This is not a supplied image, asset clearance, render approval, Text Lock or provider authorization. Owner wording supplied verbatim in [this chat](https://app.notion.com/chat?t=414b445c30b8807288bc00a9a7e8a127):

> «برای اینکه تصاویر بک‌گراند مدام تکراری در ویدیوها نداشته باشیم، استودیو اگر نیاز داشت میتونه بعدا اطلاع بده که تصاویر بیشتر و جدید برای مفاهیم دیگه تحویلش بدم.»

Scope: the 1929 opening's proposed use of source-backed documents and one progressively built timeline, subject to source/rights verification and the existing review gates. This is acceptance by sending the prompt, not a separately quoted Persian owner statement, a Text Lock, render, or publication approval. Owner's exact prompt wording, [this chat](https://app.notion.com/chat?t=414b445c30b8807288bc00a9a7e8a127):

> The owner sent this prompt, accepting the advisor's proposal: the opening should show real archival documents where the
> cited source page exists, and one continuous timeline instead of separate timeline shots.

## 2026-11-10 — 1929 opening packet review reply (prior epoch)

Scope: the owner's actual reply to packet `6856e3cc1b105408857342d29a3c9e25a2a0b43dd3bf5c6c7cdf7775e3c87d7a`, Text Lock and free-tier speech synthesis and recognition within the shown caps. It does not approve paid services, retries, artwork, export or publication. Subsequent sandbox rollback required a restore into a fresh epoch; do not apply this old-packet reply or treat it as a current gate receipt. Exact owner message in [this chat](https://app.notion.com/chat?t=414b445c30b8807288bc00a9a7e8a127):

> «متن، منابع و قصد تصویری هر جمله در بستهٔ 6856e3cc1b105408857342d29a3c9e25a2a0b43dd3bf5c6c7cdf7775e3c87d7a را بررسی کردم. قفل متن و تبدیل گفتار و تشخیص گفتار در سقف رایگانِ نشان‌داده‌شده را تأیید می‌کنم.»

## 2026-11-10 — 1929 opening S007 change request

Scope: replace only the spoken S007 date form `1929-08` with `August 1929`; retain the other nine narration sentences. This is a change request, not Text Lock, provider consent or any other approval. The real owner message in [this chat](https://app.notion.com/chat?t=4142940933c98057bb4600a9d8fb06a1):

> «تأیید نمی‌کنم؛ درخواست تغییر: در جملهٔ ۷ به جای «1929-08» عبارت «August 1929» نوشته شود. بقیهٔ متن بدون تغییر بماند.»

## 2026-11-10 — 1929 opening revised packet review

Scope: the shown packet `722beab2c93c2c834974285d4d2d7fb993f21171e7cde9a5208da934595586a0`, Text Lock and free-tier synthesis and ASR within the shown caps; no paid service, retry, artwork, export or publication. Owner's actual standalone response in [this chat](https://app.notion.com/chat?t=4142940933c98057bb4600a9d8fb06a1): «تایید». The owner subsequently explicitly identified that message as the actual Text Lock reply for this packet and current epoch. Keep actual gate receipts in the private project, not Git; a later restore requires fresh consent.

## 2026-11-10 — 1929 opening listening review

Scope: all listening checkpoints and the described private v3.1 handoff for packet `77cc521147795f5d7d12e79ecd9c453923a08616c85420684ba3037b0a16cb10` in the current epoch; no video render or public publication. The owner's actual standalone response in [this chat](https://app.notion.com/chat?t=4142940933c98057bb4600a9d8fb06a1): «تایید». The owner subsequently explicitly identified that reply as passing all checkpoints and approving the described private handoff. Keep actual gate receipts in the private project, not Git; a later restore requires fresh consent.

## 2026-11-10 — 1929 opening Gate 4 MVP acceptance

Scope: the owner accepted Studio's `test-1929-opening-02` video (SHA-256 `fb02d3a1b7a349b479ef4fe02abdde4809861dc51d5063699e7fae93deb8e2f3`) as an MVP test to assess the end-to-end kit, not as publication or Gate 5 approval. The exact owner verdict and source reference are retained in the private Gate 4 receipt; see Studio owner-verdict record in [session](session://f6629409-33c9-819a-8e5c-00038893298b/41429409-33c9-804a-ac17-00a90951bc53), event 1776, and [release](https://github.com/mojeroshd/studio/releases/tag/test-1929-opening-02).

## 2026-11-10 — 1929 kit-launch test and future focus

Scope: the owner directs that the 1929 episode not be worked on further; the video was a kit-launch test, and the next focus is improving topic attractiveness and presentation. This is not publication approval. The owner supplied these exact decisions in [this chat](https://app.notion.com/chat?t=4142940933c98057bb4600a9d8fb06a1):

> «این ویدیو برام مهم نیست. هدفم این بود که مسیر باز بشه. حالا باید مدام بهترش کنم چون نه موضوع جذابه نه ارائه‌ی ویدیوها.»
>
> «این اپیزود رو دیگه کار نمیکنیم. فقط برای راه اندازی کیت بود و اصلا مهم نیست.»

The earlier request to upload the identified local checkpoint is superseded by the advisor decision to proceed without that lost snapshot and never reconstruct it. Preserve the previously verified private history; see the [checkpoint-loss record](FRICTION_LOG.md#friction-log).

## 2026-11-10 — Topic eras and credited imagery

Scope: future editorial direction and published visuals, not selection of a topic, permission for provider calls or publication. The owner's exact message in [this chat](https://app.notion.com/chat?t=4142940933c98057bb4600a9d8fb06a1):

> «چرا روی موضوعاتی کار میکنیم که هیچ عکسی در موردشون نیست؟ اینکه همش شد پاورپوینت.موضوعات رو تا تاریخ معاصر کنیم. عکس‌هایی که ذکر منبعشون مجاز هست هم استفاده کنیم. یعنی در عکس داخل ویدیو منبع ذکر بشه.»

Interpretation: consider any era through the present, still within the channel's US-connected focus; use actual S06-compliant public-domain, CC0, CC BY or CC BY-SA images, including US federal works where their actual rights qualify. Show the required source and license attribution on the relevant shot. Attribution by itself does not license an otherwise copyrighted image. S06's period accuracy and no-repeat requirements and other active rules remain unchanged. [Channel profile](CHANNEL.md); [offline diagnosis](ledger/task/first-episode-topic-research.md#offline-topic-discovery-diagnosis--2026-11-10).

## 2026-11-10 — Pre-topic discovery

Scope: pre-topic discovery using public video metadata only, within free-tier quota and code caps, without automatic retries; no comments, captions, transcripts, topic choice or publication. Exact owner message, [this chat](https://app.notion.com/chat?t=4148c179734e801f9cf200a9d7813439):

> «تأیید می‌کنم: قبل از انتخاب موضوع، پژوهش کشف موضوع فقط با اطلاعات عمومی ویدیوها (بدون نظرها، زیرنویس یا متن ویدیو)، فقط از سهمیهٔ رایگان و در سقف کد و بدون تلاش خودکار دوباره انجام شود. نتیجه فقط فهرست موضوع‌های نامزد است و انتخاب موضوع همچنان با خودم است.»

## 2026-11-10 — 2008 housing crisis topic selection

Scope: select candidate 1 and prepare the topic, research plan and limitations for review. This is not approval of the gate-1 packet, a topic receipt, provider execution, Text Lock or publication. Owner's exact message, [this chat](https://app.notion.com/chat?t=4148c179734e801f9cf200a9d7813439):

> «از جدول کشف موضوع، نامزد شمارهٔ ۱ را انتخاب می‌کنم: سقوط بازار مسکن آمریکا در ۲۰۰۸ و سرمایه‌گذارانی که آن را پیش‌بینی کردند. بستهٔ موضوع، طرح پژوهش و محدودیت‌هایش را آماده کنید تا بررسی کنم.»

## 2026-11-10 — Limited harm-ranked audit pass before topic approval

Scope: one limited pre-approval pass ranking backlog and existing extended-test failures by harm; root-fix threats to approval or data integrity and damage to the next episode. Other items stay listed. This is not topic-packet approval, permission to delete or skip tests, paid calls, or publication. Exact owner message, [this chat](https://app.notion.com/chat?t=4148c179734e801f9cf200a9d7813439):

> «تأیید می‌کنم: پیش از تأیید بستهٔ موضوع، یک دور محدود رفع ایراد انجام شود. فهرست کارهای بعدی و خطاهای قدیمی آزمون گسترده بر اساس میزان آسیب دسته‌بندی شوند. ایرادهایی که امنیت تأییدها یا درستی داده را تهدید می‌کنند یا اپیزود بعدی را خراب می‌کنند، از ریشه درست شوند و بقیه در فهرست بمانند. حذف یا کنار گذاشتن هر آزمون، تماس پولی و انتشار به تأیید جداگانهٔ من نیاز دارد.»


## 2026-11-10 — Witness capture integrity and catalog maintenance

Scope: require each witness video's ID, channel and view count to match that research's captured and dated evidence, rejecting missing or mismatched evidence; update the Studio catalog for new tools or changes to their use, not internal Kit tool bug fixes. This is not topic-packet approval, permission for provider calls or publication. Exact owner message, [this chat](https://app.notion.com/chat?t=4148c179734e801f9cf200a9d7813439):

> «تأیید می‌کنم: ۱) شناسه، کانال و تعداد بازدید هر ویدیوی شاهد باید با دادهٔ ثبت‌شده و تاریخ‌دار همان پژوهش یکی باشد؛ اگر نبود یا فرق داشت، بسته رد شود. ۲) فهرست ابزارهای استودیو فقط برای ابزار تازه یا تغییر کاربرد به‌روز شود؛ رفع ایراد داخلی ابزارهای کیت لازم نیست آنجا ثبت شود.»


## 2026-11-11 — Scoped GitHub authentication for bootstrap and Git

Scope: GitHub authentication for clone, fetch and push of `kit-builder` and `studio` only, using a command-scoped credential helper; not topic approval and not authorization for private-release download or restore. Exact owner message, [this chat](https://app.notion.com/chat?t=4151dd33284d80ff8d1100a9154779f3):

> «اجازه می‌دهم توکن پیوست‌شده برای ورود به گیت‌هاب در دریافت، به‌روزرسانی و ارسال به مخزن‌های kit-builder و studio استفاده شود؛ فقط از راه کمک‌کنندهٔ اعتبارِ محدود به همان فرمان و بدون نمایش در خروجی، آدرس یا تنظیمات گیت. این تأیید موضوع نیست.»


## 2026-11-11 — Private 2008 checkpoint restore, checkpoint uploads and conditional merges

Scope: download the specified 2008 project's existing private release checkpoint, verify its SHA-256, restore it to a new epoch, upload new checkpoints only to that same private release without replacing existing assets, and merge the two named branches only under the recorded merge criteria. Topic consent is required after restore. This is not topic approval or a topic receipt, permission for provider calls or public publication. Exact owner messages, [this chat](https://app.notion.com/chat?t=4151dd33284d80ff8d1100a9154779f3):

> «اجازه می‌دهم نسخهٔ خصوصی پروژهٔ ۲۰۰۸ از همان انتشار خصوصی دریافت و بعد از بررسی امضای دیجیتال در محیط جدید بازیابی شود، نسخهٔ پشتیبان تازه فقط در همان انتشار خصوصی بارگذاری شود بی‌آنکه فایل قبلی جایگزین شود، و دو شاخهٔ کار طبق شرط ادغام ثبت‌شده ادغام شوند. این تأیید موضوع، رسید موضوع، تماس با سرویس‌ها یا انتشار عمومی نیست.»

> Clarification of my first message: "restore requires fresh consent" meant provider/topic consent AFTER restore, not consent to restore. The restore itself is now authorized by my previous message.
>
> Authority now covers, in this task: download the manual checkpoint from private release project-RUN-20261110-first-real-episode-2008-e1, SHA-256 verify it, and restore it per RUNBOOK; upload new stage checkpoints to that same private release per RUNBOOK (never overwrite an asset); merge Kit task/harm-triage-pass and Studio task/kit-live-catalog-links under the 2026-11-10 merge criteria; re-prepare and show the 2008 packet.
>
> Still prohibited: provider/paid/quota calls, real topic receipt, publication, and test deletion, skip or quarantine.
>
> Continue steps 1-6 of my first message in this chat unchanged, then send the same stop message (full packet, standalone «تأیید» reply form).


## 2026-11-11 — Scoped gh authentication for private Kit releases

Scope: use the same setup token with `gh` under the RUNBOOK for checking, downloading and uploading private `kit-builder` release assets, limited to one command at a time, without output or storage elsewhere. This is not topic approval. Exact owner message, [this chat](https://app.notion.com/chat?t=4151dd33284d80ff8d1100a9154779f3):

> «اجازه می‌دهم برای بررسی، دریافت و بارگذاری نسخه‌های خصوصی مخزن kit-builder، همان توکن طبق مسیر RUNBOOK به ابزار gh داده شود؛ فقط برای همان یک فرمان و نه برای کل محیط، بدون نمایش در خروجی و بدون ذخیره در جای دیگر. این تأیید موضوع نیست.»

## 2026-11-11 — 2008 topic choice and handoff-branch merge scope

Scope: the previously shown current-epoch 2008 topic packet and its disclosed official free-tier research/comment scope; not Text Lock, audio, final-video acceptance or publication. The actual owner reply in [this chat](https://app.notion.com/chat?t=4151dd33284d80ff8d1100a9154779f3), verbatim:

> تایید

The private receipt itself remains in the project and its private checkpoint, not Git. The owner subsequently specified this merge scope in the same chat, verbatim:

> Merge docs branch task/harm-triage-handoff (c7b4a3f) under the owner's general 2026-11-10 merge decision («ادغام هر کار بعد از پاس شدن آزمون‌ها...», DECISIONS), after its tests pass.

## 2026-11-11 — 2008 competitor-video selection

Scope: select the three candidates qualified by the real 2008 research run for the owner to obtain and supply transcripts. This does not certify relevance, transcript content or any later gate. Actual owner reply in [this chat](https://app.notion.com/chat?t=4151dd33284d80ff8d1100a9154779f3), verbatim:

> سه ویدیوی رقیب همان سه نامزد واجد شرایطِ پژوهش خودت باشند؛ پیوند، عنوان و مدت هرکدام را در یک پیام بده تا متن‌شان را با اسکریپت خودم بگیرم و بفرستم.


## 2026-11-11 — Resume 2008 competitor selection

Scope: this continuation only; offline witness and competitor review, the specified private restore/checkpoint route, and conditional branch merges. This does not authorize provider calls, transcripts, Text Lock or publication. The owner's exact authorization, [current chat](https://app.notion.com/chat?t=415170b3b2798091bf8700a9e1731aff):

> Owner authorization, granted by me in this message and already recorded in DECISIONS 2026-11-11 (cite it there): use the attached Token.txt for GitHub clone/fetch/push to kit-builder and studio only through a command-scoped credential helper; for private releases, pass it to gh per command as GH_TOKEN="$(cat <token file>)" gh ... and never export it; download, SHA-256 verify and restore the 2008 private checkpoint; upload new checkpoints to the same private release without overwriting; merge task branches under the 2026-11-10 merge decision. Never print, log or hash the token.


## 2026-11-11 — Replacement 2008 competitor set and supplied transcripts

Scope: this replaces the competitor-video set recorded in the 2026-11-11 selection; relevance at the time of selection was judged from captured metadata only, not video contents. The exact owner message in [this chat](https://app.notion.com/chat?t=415170b3b2798091bf8700a9e1731aff), verbatim:

> «این سه ویدیو جایگزین انتخاب قبلی شوند: W-Q9AOp2FW8، U1dpWiZoiJU و Iwz0fhJWN9Q. متن هر سه را با اسکریپت خودم می‌گیرم و می‌فرستم.»

The owner subsequently supplied three associated VTT files and stated verbatim: “The three attached files are the owner-supplied transcripts for W-Q9AOp2FW8, U1dpWiZoiJU and Iwz0fhJWN9Q. Record them as owner_supplied under the 2026-11-08 standing transcript decision; do not ask about provenance again.” This states association and origin, not verified transcript completeness, factual correctness, provider permission or Text Lock.

## 2026-11-11 — Routine resume authorization and test/topic-check decisions

The actual owner reply in [this chat](https://app.notion.com/chat?t=415170b3b2798091bf8700a9e1731aff), verbatim:

> «تصمیم ۱ و ۳ را تأیید می‌کنم. تصمیم ۲ را تأیید نمی‌کنم؛ آزمون‌ها دوباره با این معیار دسته‌بندی شوند: آیا کدی که هر آزمون بررسی می‌کند هنوز در مسیر فعلی کیت استفاده می‌شود؟»

Decision 1 approved the previously shown standing routine authorization, verbatim:

> «اجازه می‌دهم برای ادامهٔ کارهای این پروژه، از فایل راه‌اندازی ارسالی من فقط برای دریافت و فرستادن تغییرات دو مخزن کیت و استودیو با روش امن و موقت، و برای دریافت، بررسی صحت، بازیابی و افزودن نسخهٔ پشتیبان به انتشار خصوصی همان پروژه بدون بازنویسی، و ادغام شاخه‌ها پس از گذر آزمون‌ها و شرایط ثبت‌شده استفاده شود. این اجازه شامل فراخوانی سرویس‌ها، هزینه، تأیید مرحله‌ها، حذف آزمون‌ها یا انتشار عمومی نیست؛ پس از بازیابی، برای هر کاری که به رضایت نیاز دارد، اجازهٔ تازه لازم است.»

Decision 3 approved the previously presented proposal: keyword matching selects candidates only; review their primary subject before counting, using the captured evidence and recomputing offline. Decision 2, retention pending a protection-equivalence review, was declined in favor of classifying each test by whether its code is used by the current kit route. No test deletion, episode work, provider call, gate approval or publication is authorized by these decisions. The owner subsequently directed that frozen EP2 producer code remains kept and the episode and FCIC re-read are paused.

## 2026-11-11 — 2008 off-topic review

Scope: the twelve recorded off-topic calls in the offline 2008 topic-check recount, including the borderline present-day comparison. This accepts the metadata-based calls; it is not transcript verification, a new episode angle, a production gate approval, or permission for provider calls. The actual owner message in [this chat]([REDACTED]/chat?t=415170b3b2798091bf8700a9e1731aff), verbatim:

> «فهرست ۱۲ ویدیوی کنارگذاشته را قبول دارم؛ مورد مرزیِ مقایسهٔ امروز با ۲۰۰۸ هم کنار بماند.»

## 2026-11-11 — Standing duration and presentation; 2008 question and topic choice

Scope: standing duration and presentation; the next episode's question; and topic choice, where the absence of a proven audience gap no longer independently disqualifies a topic if proven demand and a clear differentiated promise exist. This supersedes the hard audience-gap requirement in topic choice. It is not Text Lock, fresh provider consent, permission for paid calls, retries, caption downloads or publication. The owner's actual message in [this chat](https://app.notion.com/chat?t=41505dc66def80ee8f5200a9c6fd7b06), verbatim:

> «تصمیم ثابت: مدت هر ویدیو ۹ تا ۱۰ دقیقه است و ارائه باید در سطح تجاری باشد: موشن‌گرافیک، تایپوگرافی، حرکت دوربین، ترنزیشن و افکت‌های صوتی و تصویری جذاب. ویدیوی بعدی به یک سؤال جواب می‌دهد: اگر سقوط ۲۰۰۸ را درست پیش‌بینی می‌کردی، چرا باز هم ممکن بود ورشکست شوی؟ از این به بعد نبودِ شکاف اثبات‌شده دلیل رد موضوع نیست؛ تقاضای ثابت‌شده و یک وعدهٔ روشن و متفاوت کافی است.»

## 2026-11-11 — General impossible ASR timestamp rule

Scope: the owner approved the general rule below for all episodes; no new provider request, narration change, gate acceptance or publication is implied. Actual owner message, [this chat](https://app.notion.com/chat?t=41583aada13b80a7875100a98fcbc6a7):

> «تأیید می‌کنم: کلمه‌ای که زمان شروعش غیرممکن است، یعنی بعد از پایان صدا یا بیش از یک‌سوم ثانیه قبل از کلمهٔ قبلی، در هم‌ترازی کنار گذاشته و ثبت شود و جزو پوشش حساب نشود؛ بقیهٔ بررسی‌ها و شنیدن من بدون تغییر می‌ماند. این قانون برای همهٔ اپیزودهاست.»

## 2026-11-12 — One 2008 restore

Scope: this one restore only. The owner’s exact message in [this chat](https://app.notion.com/chat?t=4156d38a34f880f69ae400a92e164b8d), verbatim:

> «اجازه می‌دهم پروژهٔ ۲۰۰۸ از نسخهٔ پشتیبان CHECKPOINT\_FRONT\_RUN-20261110-first-real-episode-2008-e1\_manual\_3aa95ab0d33eedf7.zip بازیابی شود و جای بازیابی اشتباهِ بدون صدا را بگیرد. این اجازه فقط برای بازیابی است.»

The owner subsequently specified a clean project location and preservation of the incorrect restore; this does not authorize alignment or provider requests after restoration.

## 2026-11-12 — 2008 listening packet acceptance

Scope: the presented 2008 listening packet `3e7cc3f3ae57d113762015a4d46b5d0aee7846fbd65e262499914c034eef6320`, its 15 checkpoints, four disclosed handoff-only word-start projections and private v3.1 handoff export. This is the owner's reply to the shown packet, not independent proof of what was heard. It does not approve public publication, a new provider request, or a standing change to the 9–10 minute target. Actual owner reply in [this chat](https://app.notion.com/chat?t=4156d38a34f880f69ae400a92e164b8d), verbatim:

> «تایید»


## 2026-11-13 — 2008 Gate 4 route-test closeout and private Gate 5 package

Scope: the specified private video and Gate 4 route-test closeout only; not commercial-quality acceptance or public publication. The owner's exact message in [this chat](https://app.notion.com/chat?t=4165af1ec82680da99bd00a954ac1099), verbatim:

> دروازهٔ ۴ اپیزود ۲۰۰۸ را با ویدیوی خصوصی `test-2008-full-gate4-1080p-01` (`v31-full.mp4` با هش `4e7cd973f9141f891a1b4e357e078f7cb5b6a561086a4bb86d3c881b71a05ae1`) صرفاً به‌عنوان پایانِ تستِ مسیر می‌بندم تا به دروازهٔ ۵ برویم و تجربه‌ها را ثبت کنیم (کیفیت بصری تجاری نیست: متن اسناد نباید مات باشد، هایلایت نباید یک‌کلمه‌ای باشد، برای تصاویرِ خودم نباید `Source: Owner-supplied artwork` نوشته شود، و تعداد عکس‌های واقعی باید بیشتر و تکرار اسلایدها کمتر شود). این موارد را در فهرست اصلاحاتِ پس از دروازهٔ ۵ ثبت کن و همین الان بستهٔ انتشار خصوصی دروازهٔ ۵ (`draft.md`، `captions.srt` و `manifest.json`) را برای اپیزود ۲۰۰۸ بساز و تحویل بده.


## 2026-11-13 — 2008 Gate 5 route-test closeout

Scope: only the private MVP route-test package at commit `602201d93c54d8e42c69db72b4409baf2a710089`; this is not public-publication approval. The actual owner message in [this chat](https://app.notion.com/chat?t=4165af1ec82680da99bd00a954ac1099), verbatim:

> بستهٔ انتشار خصوصی دروازهٔ ۵ اپیزود ۲۰۰۸ (`draft.md`، `captions.srt` و `manifest.json` در کامیت `602201d93c54d8e42c69db72b4409baf2a710089`) را به‌عنوان پایانِ تستِ مسیر دروازهٔ ۵ قبول می‌کنم (این اپیزود آزمایشی است و منتشر نمی‌شود). این تصمیم را ثبت کن، شاخهٔ `task/2008-gate5-publication` را طبق شرایط C40 در `main` ادغام کن، و بلافاصله مرحلهٔ «اصلاح ریشه‌ای پس از دروازهٔ ۵» (`Fix pass after 2008 gate 5` در `PROJECT.md`) را آغاز کن.


## 2026-11-13 — S50 archival-document clarification

Scope: the S50 timing rule for archival document text and its highlight; this is not authorization for public publication or acceptance of a new render. The owner's exact message in [this chat](https://app.notion.com/chat?t=4165af1ec82680da99bd00a954ac1099), verbatim:

> اصلاحیهٔ قانون S50 را تأیید می‌کنم: در S50 تصریح شود که قانونِ عدم نمایشِ نام و عدد پیش از گفتار مربوط به گرافیک‌ها، نقشه‌ها، نمودارها، خط زمانی و زیرنویس است، اما متنِ چاپ‌شدهٔ اسناد آرشیوی از ابتدای نما کاملاً واضح و بدون تاری نمایش داده می‌شود و فقط نوار هایلایت روی عبارتِ کاملِ سند هم‌زمان با نشانهٔ گفتار ظاهر می‌شود. این اصلاحیه را ثبت کن و شاخهٔ `task/2008-post-gate5-fixes` را طبق شرایط C40 و C41 (ادغامِ اول در کیت‌بیلدر) در `main` ادغام کن.


## 2026-11-13 — Post-Gate-5 Kit Builder scoped completion

The owner completed the scoped Kit Builder portion and directed its C40/C41 merge. The Studio visual fix and same-task catalog update remain; the private route test is not approved for public publication. The owner message, verbatim ([chat](https://app.notion.com/chat?t=4165af1ec82680da99bd00a954ac1099)):

> دامنهٔ مرحلهٔ اصلاحاتِ کیت‌بیلدر در `task/2008-post-gate5-fixes` به همین مواردِ پیاده‌سازی‌شده و تست‌شده در `18a0354b22f816fdbbbaa36008d971f59ce05eaa` (راهنمای RUNBOOK، گزارشِ صدای اصلیِ جاسازی‌شده در `checkpoint.py`، ترتیب ادغام C41، اصلاحیهٔ S50، و پیام‌های راهنمای تأیید در L301 تا L303 با حفظِ رفتارِ فعلیِ `front consent` و `LEDGER_CHANNEL_DIR`) محدود و کامل است؛ این وضعیت را در `PROJECT.md` و دفتر کار ثبت کن و شاخهٔ `task/2008-post-gate5-fixes` را طبق شرایط C40 و C41 همین الان در `main` ادغام و شاخه را حذف کن.


## 2026-11-13 — Repository hygiene and five-gate lesson routing

Scope: the requested Kit documentation consolidation and merge under C40; not a new episode approval, render, provider access or public publication. The owner message, verbatim ([chat](https://app.notion.com/chat?t=4165af1ec82680da99bd00a954ac1099)):

> تأیید می‌کنم: ۱) فایل تکراری `docs/ADVISOR_SKILL.md` حذف شود؛ ۲) جدول `Read before each step` در `AGENTS.md` برای هر ۵ دروازه همراه با درس‌های کلیدی (`L290` تا `L303`) تکمیل شود؛ ۳) در `docs/CHANNEL.md` زمان نمونه‌ها به «سه نمونهٔ ۲۰ ثانیه‌ای» اصلاح شود و در `docs/CHANNEL.md` و `docs/RULES.md` (`[S23]` و `[S25]`) قوانینِ عدم نمایش `Source:` برای تصاویرِ خودم، توزیع عکس‌های واقعی آرشیوی در طول اپیزود، و ممنوعیت اسلایدهای متنیِ دوکلمه‌ایِ فاقد مکانیزم ثبت شود؛ ۴) بخش مرجع خطاها در `docs/RUNBOOK.md` و وضعیتِ `PROJECT.md` و `docs/ADVISOR_HANDOFF.md` با ادغام نهایی استودیو (`a3653cca0d9f4af6097dce0a58bb3bdb2c20b5f4`) به‌روز و طبق C40 در `main` ادغام شود.


## 2026-11-13 — Reusable explainer sample correction and delivery sync

Scope: the owner-reviewed earlier sample, the specified corrective sample, Studio C40 merge and Kit delivery-document sync. The corrected sample has not been accepted; this does not authorize public publication. The rights statement below is owner-supplied, not an independently verified author license grant. Visual verdicts and sample status remain canonical in the [Studio catalog](https://github.com/mojeroshd/studio/blob/bc3b1a080d2f104ad2f3bc7b1323e44c5d29ff34/docs/CATALOG.md); the quoted messages are recorded in the [Studio task ledger](https://github.com/mojeroshd/studio/blob/bc3b1a080d2f104ad2f3bc7b1323e44c5d29ff34/docs/ledger/task/reusable-explainer-templates.md).

> من اجازه برای هر چیزی دارم و دیگه هیچوقت نگران استفاده تجاری از لایسنس‌های مربوط به کدنویسی نداشته باش.

> ویدیوی ۲۰ ثانیه‌ای (`38136eeffcfbdbec3aae40d81d99ffcfa414422428fcd527154598c4a2150a2f`) را بررسی کردم؛ ۵ ایرادِ اثبات‌شده دارد که اجازه می‌دهم در همین شاخهٔ `task/reusable-explainer-templates` ریشه‌ای اصلاح شوند، نمونهٔ ۲۰ ثانیه‌ایِ اصلاح‌شده رندر شود، شاخه طبق C40 در `studio/main` ادغام گردد، و سپس در `kit-builder` فایل‌های `docs/DECISIONS.md`، `docs/LESSONS.md`، `docs/FRICTION_LOG.md`، `docs/PROJECT.md` و `docs/ADVISOR_HANDOFF.md` برای مشاور بعدی به‌روز و در `kit-builder/main` ادغام شوند. در مورد `anything2explainer` هم استفاده از آن برای ابزارِ داخلیِ کیت با ذکر منبع مجاز است.

> تصمیم من طبق C06: ۱) به سقفِ ۰.۳۰ در تستِ تنوع دست نزن؛ به‌جای آن در نمونهٔ ۴ نمایی، نمای اول (`B1_C8`: «۹۰ اوراق در سبد مرجع») را با قالبِ `ruled-list` (یا `contrast`، نه خط زمان و نه `unit-grid`) نمایش بده تا هر ۴ نمای نمونه ۴ قالبِ کاملاً متفاوت (`ruled-list`، `bar-compare`، `money-flow`، `unit-grid` با سهمِ دقیقِ `0.25 <= 0.30`) و ۴ تصویرِ پس‌زمینهٔ متفاوت داشته باشند؛ ۲) برای رعایت دقیقِ قانون S50 (عدم نمایش کلمه قبل از ادا شدن توسط گوینده)، برچسب‌ها را یا کلمه‌به‌کلمه در لحظهٔ ادا شدن هر کلمه ظاهر کن یا از خودِ کلمهٔ اولِ اداشده (`55` / `someone`) همراه با مکثِ کوتاهِ ۹ فریمی در انتهای `B6_C1` استفاده کن تا حداقل ۰.۹ ثانیه بعد از کامل شدنِ نمودار فرصت خواندن باشد؛ ۳) نمونهٔ ۲۰ ثانیه‌ای را رندر کن، شاخهٔ استودیو را طبق C40 در `studio/main` ادغام کن، و فایل‌های تحویل و تجربه را در `kit-builder/main` برای مشاور بعدی به‌روز و ادغام کن.


## 2026-11-13 — 1987 Black Monday topic selection and Gate 1 preparation

Scope: select Candidate 2 and prepare a v3.1 topic review packet and private recovery checkpoints; not acceptance of the packet, a topic receipt, provider execution, Text Lock or public publication. The owner's exact message, [this chat](https://app.notion.com/chat?t=41728cab52c9809295f400a945214b53):

> از جدول کشف موضوع، نامزد شمارهٔ ۲ را برای اپیزود واقعی اول انتخاب می‌کنم: «سقوط بورس در دوشنبه سیاه ۱۹۸۷ و چرخهٔ بازخورد فروش خودکار کامپیوتری (Black Monday 1987 and the feedback loop in automated selling)» با سؤال محوریِ روشن: «چرا سیستم‌های بیمهٔ پرتفوی که قرار بود سرمایه‌گذاران را از سقوط حفظ کنند، در ۱۹ اکتبر ۱۹۸۷ خودشان به موتور سقوط ۲۲ درصدی بازار تبدیل شدند؟» (مدت هدف طبق تصمیم ثابت: ۹ تا ۱۰ دقیقه، حدود ۱٬۵۰۰ کلمه). از فایل `token.txt` پیوست‌شده فقط طبق مجوزهای قبلی (DECISIONS) با credential helper رسمی برای کلون، دریافت و ارسال در هر دو مخزن استفاده کن، پروژهٔ v3.1 این اپیزود و بستهٔ بررسی دروازهٔ ۱ (`topic.txt`، `brief.txt` و `limitations.txt`) را آماده و چک‌پوینت خصوصی‌اش را آپلود و راستی‌آزمایی کن، و شاخهٔ ثبت انتخاب موضوع و دفتر کارش را طبق C40 در `kit-builder/main` ادغام کن تا بستهٔ دروازهٔ ۱ را بررسی و تأیید کنم.

## 2026-11-13 — 1987 Gate 1 packet approval

The owner reviewed the presented topic, brief and limitations for packet `e431c24bb74e756bbb8ab437c81d3fb560cf63f89cf8f8bb5da3f17e16513de0` and gave the actual standalone reply in [this chat](https://app.notion.com/chat?t=41728cab52c9809295f400a945214b53): «تایید». Scope: topic choice and official free-tier research and comment planning and execution within code caps and without automatic retries. Not Text Lock, paid services, captions, final-video approval or publication. The subsequent instruction refers to the reply as «تأیید»; preserve the actual reply's original spelling in the private receipt and consent.

## 2026-11-13 — 1987 editorial-test permission and transcript declaration

Source: [owner message](https://app.notion.com/chat?t=41728cab52c9809295f400a945214b53). Scope: this episode's editorial-test route and owner-supplied transcript; no source, transcript, audio, visual, Text Lock, or publication gate is waived.

> اجازه می‌دهم این اپیزود (`RUN-20261113-first-real-episode-1987-e1`) با وجود نتیجهٔ CROWDED در بررسی موضوع، طبق تصمیم ثابت ۱۱ نوامبر ۲۰۲۶ (کفایت تقاضای ثابت‌شده و سؤال روشن) در مسیر `editorial-test-route` با تصمیم `ALLOW_EDITORIAL_TEST` ادامه پیدا کند؛ سند دقیق این استثنا را بدون حذف هیچ‌کدام از دروازه‌های منبع، زیرنویس، صدا یا تصویر ثبت کن. همچنین فایل زیرنویس انگلیسی پیوست‌شده در پیام بعدی مربوط به ویدیوی `DYqKaCZlR1E` (`The True Origin of the 1987 Stock Market Crash: What Historians Get Wrong`) است که امروز (`2026-11-13`) با اسکریپت شخصی خودم از زیرنویس عمومی یوتیوب استخراج کرده‌ام (تاریخ دانلود اصلی نامشخص است: `unknown (owner-stated)`)؛ آن را طبق تصمیم ثابت ۸ نوامبر ۲۰۲۶ با منشأ `owner_supplied` ثبت کن، بستهٔ پژوهش (`EpisodePack`) را ببند، و متن کامل ۹ تا ۱۰ دقیقه‌ای (حدود ۱٬۵۰۰ کلمه) و بستهٔ بررسی دروازهٔ ۲ را بدون قفل کردن متن آماده کن.

## 2026-11-13 — Standing YouTube quota decision

Source: [owner message](https://app.notion.com/chat?t=41728cab52c9809295f400a945214b53). The owner authorizes use of the full free daily YouTube quota when it genuinely improves a decision. This does not remove existing code caps, free-tier boundaries, stop-on-error requirements, other gates, or the current task's prohibition on new provider calls.

> ثبت کنید که همیشه هم ایجنت‌ها و هم مشاور بدونن که محدودیتی در استفاده از YouTube API نیست. من اجازه میدم اگر لازم هست تمام اعتبار روزانه کامل استفاده بشه به شرطی که واقعا به تصمیم بهتر ما منجر بشه.

## 2026-11-13 — Topic consent before subsequent sandbox reset

Source: [owner message](https://app.notion.com/chat?t=41728cab52c9809295f400a945214b53). The actual reply was to the previously presented restored-epoch packet. A subsequent sandbox reset required another project restore, which opened a new epoch; this earlier reply is not represented as a fresh post-restore grant for that subsequent epoch.

> I approve free-tier official research and comment planning and execution for topic receipt 4a88ede7be8e98174e7a0424bb1288b578eb887d42d858f2df16238248e7c5f3, within code caps and without automatic retry.


## 2026-11-13 — Fresh topic consent after subsequent restore

Source: [actual owner reply](https://app.notion.com/chat?t=41728cab52c9809295f400a945214b53), after the most recent restore and the complete verifier packet were shown. This is the exact current-epoch reply; the current task still prohibits new provider calls.

> I approve free-tier official research and comment planning and execution for topic receipt 4a88ede7be8e98174e7a0424bb1288b578eb887d42d858f2df16238248e7c5f3, within code caps and without automatic retry.


## 2026-11-13 — 1987 offline source scope after GAO stop

Source: [owner message](https://app.notion.com/chat?t=41728cab52c9809295f400a945214b53). The owner directed use of the already-captured Federal Reserve article and Carlson paper, owner-supplied transcript and captured comments; do not retry the GAO document or use unseen GAO material. GitHub recovery, private checkpoints and push were subsequently explicitly requested; no new external research-source or provider calls are authorized. Studio owns visual sourcing and clearance; the owner did not approve any asset, Text Lock, audio or public release. Restoring a checkpoint still requires fresh scoped consent in its new epoch.

> توقف روی خطای ۴۰۳ سایت `gao.gov` درست بود؛ دیگر برای دریافت آن فایل تلاش نکن و هیچ ادعایی از محتوای دیده‌نشدهٔ GAO نیاور. همان منابع رسمی فدرال رزرو که از قبل در پروژه ذخیره شده‌اند (مقالهٔ تاریخ فدرال رزرو و پژوهش فدرال رزرو `200713pap.pdf` اثر Mark Carlson) به همراه زیرنویس و نظرهای ثبت‌شده برای این اپیزود کاملاً کافی هستند. بدون هیچ درخواست شبکه یا تماس بیرونی جدید، فقط با همین منابع ذخیره‌شدهٔ فعلی، دفتر ادعاها و بستهٔ پژوهش (`EpisodePack`) را کامل کن و ببند، پیش‌نویس کامل ۹ تا ۱۰ دقیقه‌ای (حدود ۱٬۵۰۰ کلمه) و بستهٔ بررسی دروازهٔ ۲ (`v31-shots`) را بدون قفل کردن متن آماده کن، و شاخه را طبق C40 در `kit-builder/main` ادغام کن. (پاک‌سازی حقوقی عکس‌ها و بررسی موجودی تصاویر طبق K08 بر عهدهٔ استودیو است و مانع بستن پیش‌نویس در کیت‌بیلدر نیست.)


## 2026-11-13 — Fresh topic consent after latest restore

Source: [owner's selected response in this chat](https://app.notion.com/chat?t=41728cab52c9809295f400a945214b53), after the current restore and complete verifier packet. This is the exact selected response; the owner separately restricts this continuation to existing sources without new provider calls.

> I approve free-tier official research and comment planning and execution for topic receipt 4a88ede7be8e98174e7a0424bb1288b578eb887d42d858f2df16238248e7c5f3, within code caps and without automatic retry.

## 2026-11-13 — 1987 Gate-2 rewrite and scoped recovery

The owner reviewed `draft-r2` packet `ed8b3cb61c0335e8c975e3b33c9ae39e9e22aba59939174c6949a5a575bfe12a` and explicitly did not approve Text Lock. The owner's verbatim instruction:

> پیش‌نویس `draft-r2` (بستهٔ `ed8b3cb61c0335e8c975e3b33c9ae39e9e22aba59939174c6949a5a575bfe12a`) را بررسی کردم و فعلاً قفل متن را تأیید نمی‌کنم. طبق تصمیم بازنویسی ۱۱ نوامبر ۲۰۲۶ و راهنمای داستان‌گویی (`story_craft.md`)، فقط با همان دو منبع ذخیره‌شدهٔ فدرال رزرو (مقالهٔ تاریخ فدرال رزرو و پژوهش کارلسون `200713pap.pdf`) و بدون هیچ تماس شبکه یا سرویس بیرونی، نسخهٔ `draft-r3` را با این ۴ اصلاح ریشه‌ای آماده کن: ۱) به‌جای تکرارِ ۲۰ بارهٔ جمله‌های سلب مسئولیت و ارجاع کلامی به «مقالهٔ کارلسون»، محدودیتِ علّی را فقط یک بار شفاف بگو و ستون فقرات روایت را با اعداد، تاریخ‌ها و وقایع مستندِ داخل همان دو منبعِ فدرال رزرو (هفتهٔ ۱۴ تا ۱۶ اکتبر، انباشت فروشِ انجام‌نشدهٔ جمعه، صبح دوشنبه ۱۹ اکتبر و تأخیر بازگشایی سهام و شکاف بازار آتی و نقدی، افت ۲۲٫۶ درصدی، و واکنش نقدینگی فدرال رزرو در صبح سه‌شنبه ۲۰ اکتبر) بساز و دفتر ادعاها و `EpisodePack` را با نقل‌قول‌های دقیق همان دو فایلِ ذخیره‌شده به‌روز کن؛ ۲) طول متن را به حدود ۱٬۵۰۰ تا ۱٬۵۵۰ کلمه (۸۸ تا ۹۲ جمله با میانگین ۱۲ تا ۱۶ کلمه) برسان تا در سرعت واقعی TTS به ۹ تا ۱۰ دقیقه برسد؛ ۳) در جملهٔ دوم به جای `1987-10-19` عبارت `October 19, 1987` را بنویس تا هیچ عدد و تاریخِ مبهمی در مبدل نماند؛ ۴) خودارزیابیِ امتیازدار (`hook`، چرخش‌های داستان، عدم تکرار، و تعداد سلب مسئولیت) و بستهٔ جدید دروازهٔ ۲ (`v31-shots`) را آماده کن و شاخه را طبق C40 در `main` ادغام کن.

The requested original word/shot/mean constraints are mathematically incompatible. In response to the actual clarification survey in this chat, the owner chose: `۱٬۵۰۰ تا ۱٬۵۵۰ کلمه با حدود ۹۴ تا ۹۷ جمله؛ میانگین حداکثر ۱۶`. For the conflict between no network and private recovery/push, the owner chose: `بله، فقط GitHub برای بازیابی خصوصی و عملیات مخزن؛ هیچ منبع یا سرویس دیگری`. This permits no additional historical-source or provider calls, no Text Lock, audio, render or publication. The current draft's literal month name also triggers a nonblocking mechanical advisory; do not hide it or weaken the check.

## 2026-11-13 — 1987 Gate-2 packet approval

Source: [owner's standalone reply in this chat](https://app.notion.com/chat?t=41728cab52c9809295f400a945214b53), following the complete r3 narration, source and visual-intent review packet `3aab5d481d1f2a3313e92e3ded9e5376a9d5d10b174ebdb074546f75c71dc4d9`, including the unresolved duration risk and free-tier synthesis/ASR scope. Exact owner reply:

> تایید

This approves the displayed Text Lock and bounded free-tier synthesis and ASR only. It is not listening acceptance, asset clearance, paid use, automatic retry, private handoff or public publication. All later gates remain in force.


## 2026-11-13 — 1987 Gate-3 listening and private handoff approval

Source: [owner standalone reply in this chat](https://app.notion.com/chat?t=41728cab52c9809295f400a945214b53), after the master audio, every listening checkpoint, the CP02 timestamp discrepancy and separate approximate location, all ten handoff-only timing projections, duration and private-handoff scope were shown for packet `fc90a869733fd9efc98f988e19fde34bff85c2369028ec2f51d7159e26c0c006`. The exact reply was:

> تایید

This authorizes the displayed listening acceptance, disclosed timing projections for private handoff only, and private v3.1 handoff; it does not authorize public publication or waive Studio visual and asset gates. The reply is a real owner decision, not independent evidence that the agent listened.


## 2026-11-13 — S50 SRT-only captions and stationary foreground graphics

Source: [owner approval](https://app.notion.com/chat?t=417d7478aaae803fab0100a996aa7964). Scope: S50 amendment and Kit-first C40/C41 merge; Studio implementation and catalog coordination follow separately. No render, acceptance, or publication is authorized by this decision.

> اصلاحیهٔ قانون S50 را تأیید می‌کنم: ۱) زیرنویسِ حک‌شده روی تصویر ویدیو (`hardsub`) وقتی `burnInCaptions: false` باشد حذف شود و فقط فایل زیرنویس `captions.srt` هماهنگ و کلمه‌به‌کلمه منطبق با متنِ تحویلی بررسی و تحویل شود؛ ۲) در تمام صحنه‌های گرافیکی، شکل‌ها و کادرها و میله‌ها و محورها (`SVG`) باید دقیقاً مثل متن‌هایشان در یک لایهٔ ثابتِ صفحه (بیرون از لایهٔ حرکت دوربینِ پس‌زمینه) قفل باشند تا هیچ کادر یا نموداری نسبت به متنِ خودش جابه‌جا نشود. این تصمیم را در `DECISIONS.md` و متن دقیق `S50` در `docs/RULES.md` ثبت کن و شاخه را طبق C40 و C41 (ادغام اول در کیت‌بیلدر) در `main` ادغام کن.


## 2026-11-13 — 1987 Gate-4 MVP route closeout and private Gate-5 draft

Source: [owner message](https://app.notion.com/chat?t=417d7478aaae803fab0100a996aa7964). Scope: the specified samples and validation video as a technical MVP route test, the runbook clarification and private handoff-timed draft only; no full 1080p render or public publication.

> دروازهٔ ۴ اپیزود ۱۹۸۷ را روی همان سه نمونهٔ `test-1987-samples-02` (`ece1a534a39429c497d28ddd2fc3c0307bc86c20`) و ویدیوی اعتبارسنجیِ زمان‌بندی کادرها (`5bbded2e5a30ebe49e4b10dd6997622709c2289aaa6b1c4165348077a4f86697` در `1a20dacf9172990db363a656839de7b2fd87f033`) صرفاً به‌عنوان تستِ فنی و MVP (بدون رندر کامل ۱۰۸۰p و بدون اجازهٔ انتشار عمومی) می‌بندم. ۱) در بخش `Studio` از `docs/RUNBOOK.md` تصریح کن که وقتی دروازهٔ ۴ به‌عنوان تستِ مسیر MVP بدون رندر کامل بسته می‌شود، تولید زیرنویس کامل ۹۶ نما (`captions.srt`) و فصل‌بندی از روی زمان‌بندیِ تأییدشدهٔ تحویلی (`HANDOFF_V31.zip`) با برچسبِ صریحِ «تست مسیر بدون رندر کامل» مجاز است؛ ۲) با استفاده از توکن گیت‌هاب پیوست‌شده (تماس با GitHub API و دانلود انتشار خصوصی `1987-black-monday-e1-handoff-v31` کاملاً مجاز است)، بستهٔ پیش‌نویس خصوصی دروازهٔ ۵ اپیزود ۱۹۸۷ (`draft.md`، `captions.srt` کامل ۹۶ نما و `manifest.json` با `scripts/publication_step.py --fixture`) را بساز، در `main` ادغام کن و متن کامل ۳ عنوان، ۳ پرامپت تامنیل و توضیحات را برایم نمایش بده.


## 2026-11-13 — 1987 Gate-5 route-test closeout and Studio asset bank

Source: [owner message](https://app.notion.com/chat?t=417d7478aaae803fab0100a996aa7964). The acceptance is for the private Gate-5 route-test draft only, not full-episode video acceptance or public publication. Studio reports the bank as private and its checks as passed; access and rights must be checked for future use. The bank release tag targets an ancestor of the named merged Studio main, not the main commit itself.

> بستهٔ پیش‌نویس دروازهٔ ۵ اپیزود ۱۹۸۷ (`draft.md`، `captions.srt` با هش `8a8572003990c7ba1ec8726cca71b92877e0e0e856a21278a5300cd5f49cf283` و `manifest.json` با هش `416e01936a588559fa677f12d069166859a85bd94317d5452ee0ce4a12654aba` در کامیت `051c4e7a2b787b1a3e0be94140a468599203c42f`) را به‌عنوان پایانِ تستِ مسیر دروازهٔ ۵ قبول می‌کنم (بدون انتشار عمومی). همچنین بانک دائمی موزیک و پس‌زمینهٔ کانال در استودیو (`studio-channel-asset-bank-v1` در کامیت `dbab49f08dcdd80aab3e12eb368cedfb3aeacb64` شامل ۹ ترک مجاز کتابخانهٔ صوتی یوتیوب و ۹ پس‌زمینهٔ اصلی من) ساخته و ادغام شد؛ این دو تصمیم را در `DECISIONS.md`، `PROJECT.md` و `ADVISOR_HANDOFF.md` ثبت و همگام‌سازی کن و شاخه را طبق C40 در `main` ادغام کن.


## 2026-11-14 — Sweet-Spot / Optimum workflow simplification

Source: [owner message](https://app.notion.com/chat?t=417d7478aaae803fab0100a996aa7964). This records the owner's standing workflow decision; runtime behavior and independent rights evidence are not established by the decision alone.

> تصمیم دائمی «ساده‌سازی و نقطهٔ بهینه (Sweet Spot / Optimum)» برای کل کیت: ۱) من هیچ کارت بانکی به هیچ سرویسی وصل نکرده‌ام و ایجنت‌ها هم دسترسی آپلود در یوتیوب ندارند (همهٔ خروجی‌ها فقط در مخازن خصوصی گیت‌هاب خودم است)؛ بنابراین تمام توقف‌ها و هشدارهای مربوط به سرویس پولی، صورت‌حساب، انتشار عمومی و استعلام مجوز `S41` برای بانک خصوصی استودیو (`studio-channel-asset-bank-v1`) و اسناد دولتی/عمومی آمریکا را حذف کن. ۲) در قوانین `C21`، `C40` و `K15` و `RUNBOOK.md`، الزام به اجرای تست‌های قدیمیِ `--extended` (و مقایسهٔ ۹۰ خطای قدیمی با `main`) و همچنین قفلِ هم‌زمانیِ بین دو مخزن در `C41` را کامل حذف کن؛ از این به بعد برای ادغام در `main` فقط پاس شدن تست‌های فعال و سبز (`test_rules_docs.py` و `run.py test` پیش‌فرض) کافی است و هر مخزن مستقل ادغام می‌شود. ۳) در `C06`، `C16`، `C17`، `C29` و `RUNBOOK.md` ثبت کن که ایجنت فقط در ۵ دروازهٔ اصلی صاحب کار یا خطای واقعی شبکه/API متوقف می‌شود؛ در صورت ریست شدن سندباکس (`restore` / `new epoch`) یا نیاز به ثبت `editorial-test-route` یا `front consent` در میانهٔ کار، ایجنت خودش به‌صورت خودکار با استناد به تصمیمِ ثبت‌شدهٔ صاحب کار در `DECISIONS.md` رکورد رضایت را در دورهٔ جدید ثبت و کار را بدون توقف ادامه می‌دهد. ۴) بخش `Backlog` در `PROJECT.md` را از یادداشت‌های قدیمی پاک‌سازی و کوتاه کن و این تغییرات را در `RULES.md`، `RUNBOOK.md`، `PROJECT.md`، `ADVISOR_HANDOFF.md` و `test_rules_docs.py` اعمال و در `main` ادغام کن.

## 2026-11-15 — 1835 debt payoff and 1837 panic topic selection

Source: [owner selection in the current Issue #1 task](https://github.com/mojeroshd/kit-builder/issues/1), verbatim: «صفر شدن کل بدهی ملی آمریکا در سال ۱۸۳۵ و بحران بانکی ۱۸۳۷». The owner selected discovery Candidate 3 for Real Episode 2 and requested a Gate 1 review packet addressing land sales, surplus redistribution, the Specie Circular and transatlantic credit as empirical research questions, not a settled causal claim. Scope: selection and packet preparation only; no acceptance of the packet, provider execution, Text Lock, audio, video or public publication.

## 2026-11-15 — Real Episode 2 Gate 1 approval and editorial-test route

- Owner verdict: «تایید.» as recorded in [Issue #1](https://github.com/mojeroshd/kit-builder/issues/1); receipt/consent response: `تایید.`. Scope: `RUN-20261115-national-debt-1837-e2`, Gate 1 packet SHA-256 `faba6bc5081a030c0f9650209b9f1b1407d3d607e2ef53a468e3654f9baa61ae`, its five actions `topic-choice`, `offline-research-plan`, `offline-comment-plan`, `official-free-tier-research`, `official-free-tier-comments`, within code caps (zero retries, no captions/transcript downloads, no paid services). No Text Lock, audio, video, final package or public publication approval is implied.
- The owner also authorizes `editorial-test-route` (`ALLOW_EDITORIAL_TEST`) for this run if topic-check is `CROWDED`, `THIN`, or `INSUFFICIENT`, under the standing Sweet-Spot decision. Preserve gates and rebind recorded approval after restore as required by active rules.

## 2026-11-15 — 1837 transcript provenance and offline Gate 2 preparation

Source: [owner declaration in Issue #1](https://github.com/mojeroshd/kit-builder/issues/1), invoked in [current chat](https://app.notion.com/chat?t=4197b79f535d8093ad3b00a9af049f23). The owner identifies the attached files as downloaded by them using DownSub.com, supplied on 2026-11-15, original download date unknown; accepts their coverage for content comparison despite the first file's unfinished closing sentence; and authorizes offline research, EpisodePack, draft and Gate 2 preparation using the captured sources, not Text Lock, TTS, publication or additional web/API requests. The owner also states in the current chat that DownSub.com is their standing source for downloaded subtitles and asks not to be asked again. This is owner-declared provenance, not independent authentication of source or completeness.

> تأیید می‌کنم: ۱) هر دو فایل زیرنویس پیوست‌شده (`9PsJ2Y2gqXo` با هش `d2197a383a0f3d9424a3a67cc86ae7041a15cd48427f876a42f4fb0169af1a76` و `9muRA10q9WI` با هش `fd7d178a44711dd201563288b2686b9014123ff39bb38c5e3f167d35d914da11`) توسط خودم از طریق سرویس `DownSub.com` دریافت و در تاریخ `2026-11-15` تحویل شده‌اند (`--supply-date 2026-11-15 --retrieval-method "DownSub.com (owner-declared)" --original-download-date "unknown (owner-stated)"`) و پوشش فعلی آن‌ها (با وجود ناتمام بودن جملهٔ خداحافظی انتهای ویدیوی اول در `27:14.960`) برای مقایسهٔ محتوایی کاملاً مورد قبول است؛ ۲) ادامهٔ پژوهش، ساخت جدول ادعاها (`claim_ledger`)، بستن `EpisodePack.zip` و نگارش پیش‌نویس سناریو و بستهٔ بررسی دروازهٔ ۲ (`v31-shots`) را به‌صورت کاملاً آفلاین و بر اساس همان منابع ذخیره‌شده در `evidence/sources/source-excerpts.md` (گزارش و جدول سالانهٔ خزانه‌داری آمریکا با رقم `$33,733.05` در برابر تسویهٔ بدهی‌های بهره‌دار، مجموعهٔ ۱۸۳۷ هاروارد، صفحات ۱ تا ۳ مقالهٔ NBER `w7528.pdf` و توضیحات کاتالوگ دو چاپ ۱۸۳۷ کتابخانهٔ کنگره) بدون هیچ درخواست وب یا API جدیدی کامل کن و در `kit-builder/main` ادغام کن تا متن کامل سناریو را در دروازهٔ ۲ بررسی کنم.


## 2026-11-15 — Standing subtitle provenance and 1837 Gate 2 preparation

Source: [owner instruction in Issue #1](https://github.com/mojeroshd/kit-builder/issues/1), reflecting the [owner chat](https://app.notion.com/chat?t=4197b79f535d8093ad3b00a9af049f23): «ثبت کن که همیشه منبع DownSub.com استفاده می‌کنم برای دانلود زیرنویس‌ها و دیگه هیچوقت از من این سوال رو نپرسه.» Treat DownSub.com as owner-declared for owner-supplied competitor subtitle files; do not ask again about the download method. The owner directs the default `unknown (owner-stated)` for the original download date; record any more specific owner-provided date instead and never invent a date. Use the actual UTC date the file was supplied. This declaration is not independent source authentication.

For this 1837 Gate 2 packet merge only, the owner waives legacy `check.py text`, external duration-plan packet rebinding, and pre-lock Studio asset checks; the active native draft/shot checks govern preparation. This does not waive the active authored, independently audited actual-script-bound duration plan before Checkpoint B/audio, source and asset verification, or the owner's Text Lock and later approvals. No synthesis, visual production, or publication is authorized.

## 2026-11-15 — Active reuse of agent experience

Source: [owner directive in Issue #1](https://github.com/mojeroshd/kit-builder/issues/1). The owner asks that acquired experiences be durably recorded and actively used by following agents instead of being stored unused, and that recurring trial-and-error by stage be identified for focused surgery. Scope: gate-specific lesson routing and offline diagnostics; existing consent, independent review, producer fingerprints, and actual owner gates remain in force. The directive is not Text Lock approval.

> تمام موارد و تجربیاتی که بدست میاریم رو برای همیشه تثبیت کن که دفعات بعد حتما رعایت بشه نه فقط ذخیره بشن بلااستفاده بمونن. ایجنت‌ها جوری تنظیم بشن که تجربیاتشون رو ثبت کنن و حتما ایجنت بعدی از تجربیات اول ایجنت قبلی استفاده کنه نه اینکه از اول آزمون و خطا کنه. از ایجنت‌ها بپرسیم کجاها در کدوم مراحل اشتباه زیاد میکنن تا به نتیجه درست برسن. این طوری میتونیم اون بخش‌ها رو جراحی کنیم اگر لازم باشه.

## 2026-11-15 — Real Episode 2 Gate 2 decision on corrected E2_R5

Source: [owner decision in Issue #1](https://github.com/mojeroshd/kit-builder/issues/1), reported at 2026-11-15 16:38 Asia/Tehran. The owner binds this decision to private Gate 2 packet ZIP SHA-256 `ad5ab38ccf9a4b5f9c9539ff47b42449f21615825954badd4523b34bdce9e0d4` and native packet SHA-256 `88d186e6657ef295d3f1da615a929490e6a753c12b8bca345e1fe25064c7324d`, containing script `d0ee6916b2dbc5592a18787dcf1c5bd2b0691100f06fead445aa7200005da5b3` and plan `9e1415352d6bfb3fadcc3f3ef68277ef81148c65ba288e64c3c6ef2726eb1db1`. The task states the scope is Text Lock of those exact bytes and the packet's listed free-tier synthesis and ASR within code caps; no paid service or public publication. Gate 3 listening acceptance is not included. Exact owner message:

> متن R5 رو تأیید می‌کنم (Text Lock)

## 2026-11-15 — Real Episode 2 refreshed Gate 2 approval

Source: [owner reply recorded in Issue #1](https://github.com/mojeroshd/kit-builder/issues/1), reported at 16:48 Asia/Tehran after presentation of the refreshed private Gate 2 ZIP `E2_R5_gate2_epoch6e1a9606_v1.zip`, SHA-256 `0e8099932cd35812bbb835d6f13ed06ef190ef4f7a16a858be7daa09f155a788`, and native packet SHA-256 `6e1a9606992ce5af77b24c76cfb1cd1d755e52cde67378e973d620c633a8c03e`. Scope: Text Lock and free-tier synthesis and ASR within code caps; no paid service or publication. Gate 3 listening acceptance is not included. Exact reply:

> تایید

## 2026-11-15 — Episode 2 R5 Gate 3 listening and private handoff

Source: [actual owner reply in this chat](https://app.notion.com/chat?t=419b206060aa8046816c00a9f4c05ed2), after presentation of the private listening ZIP `E2_R5_Gate3_listening_packet_bdd216fdb741_v1.zip` (SHA-256 `ddd189cd0d158a5f554ec536a04b21aa9e5acff1e8965c75f76d5e298f4b2fc8`), native packet `bdd216fdb741253f824a7965ffea728cc14f0355cda35334417bd488187d79c1`, master `d25203f74feab7d43a49b7145242da335522efd89a78133ccbd62d494ea58f97`, its 15 checkpoints, CP02 discrepancy, eight handoff-only projections, private v3.1 handoff scope, and actual duration 512.12 seconds below the 540–600-second reference. Exact owner reply:

> تایید

This accepts the shown Gate 3 scope and this disclosed duration for this episode, not a standing change to the duration target. It is the actual owner decision, not independent proof of what was heard. It does not authorize another provider request, video, render or publication.

## 2026-11-17 — Reproducible workflow priority and deferred discrepancy

Source: [owner continuation](https://app.notion.com/chat?t=41b98b1f5fad808a84fe00a9c3e00f71). The owner directs that work on correcting the historical-source discrepancy be set aside in favor of a sound, repeatable workflow and pipeline, with durable progress and experience records and self-review before delivery. The discrepancy remains unresolved; the instruction does not approve a changed script, unreviewed visuals, a final video or publication. Existing scoped gates continue. Exact instruction excerpt:

> از اصلاح اختلاف منبع تاریخی صرف نظر کن. مهم نیست. الان میخوام ورکفلو و پایپلاین صحیح و سالم برای کارهای تکرارپذیر بشه.

## 2026-11-18 — E2 final-gate acceptance (as-is) and publication decision

Source: owner reply in the main Muse on 2026-11-18, after reviewing the private full-episode candidate `test-e2-full-candidate-20261118-01` (video SHA-256 `47c1bc729ddbf8fd0bc8c2f42c4831d067c372d2e569bbd73052690d33ca1f3e`). Exact owner reply:

> دیدمش. خوب بود. البته هنوز کلی تصویر تکراری داره ولی فعلا ترجیح میدم همین طوری منتشرش کنم و بریم سراغ موارد بعدی.

This accepts the E2 candidate as-is at the final review gate, with the repeated-images reservation recorded and knowingly not fixed in this round. The owner will publish it himself; publication is his own action. This closes the E2 continuation task (Studio ledger, commit 695bee3).

## 2026-11-18 — All ten workflow-audit proposals approved for implementation

Source: owner reply in the main Muse on 2026-11-18, after the read-only workflow audit report (`docs/ledger/task/workflow-audit-01.md`, kit main c252b07) and a plain-language presentation of its ten recommended changes. Exact owner reply:

> هر ۱۰ پیشنهاد رو تأیید می‌کنم، انجام بده

Scope: implement the audit's ten recommended workflow changes (bootstrap manifest; consent surviving restore; topic-step inventory coverage; inventory-first mechanical gate at episode-plan construction; full-set staging dry-run at sample time with unconditional bought checks; documented chunked full-render path; one full-render approval rule; one Gate 5 draft run against the real E2 candidate; single status source with generated anchors; single-agent language pass) plus the two minor fixes named in the same presentation (consent expiry enforcement; failure-log location). For the full-render rule, the model is the one in the owner's own 2026-11-18 working method: a full private render only with his explicit permission, full-video acceptance separate; the contradictory automatic-render text is removed. This approval does not waive any episode gate and does not authorize publication.

## 2026-11-18 — Sub-one-third-second timing discrepancies are acceptable

Source: owner statement in the main Muse on 2026-11-18, after the Gate 5 real run failed closed on a 1 ms SRT cue overlap at a chunk seam. Exact owner words:

> از نظر من زیر یک‌سوم ثانیه چه زیرنویس چه موارد دیگه قابل قبوله و خیلی نباید سختگیری کنیم. چون در اپیزودهای قبل بارها دیدم چندین روز به خاطر کمتر از نیم ثانیه اختلاف دردسر کشیدم در حالی که بیننده اصلا متوجه اون اختلاف خیلی ناچیز نمیشه.

Scope: timing discrepancies strictly under one-third of a second (333 ms) in subtitle and alignment timing checks pass with a recorded note instead of failing the step. This loosens timing tolerance only; content checks (subtitle words must equal the locked narration) are unchanged. It generalizes the tolerance already present in the 2026-11-11 impossible-ASR-timestamp rule.

## 2026-11-18 — Bounded pre-episode cleanup scope

Source: owner reply in the main Muse on 2026-11-18 («پیشنهاد خودت رو انجام بده»), accepting the main agent's proposal. Scope: before the next episode, only (1) implement the sub-one-third-second timing tolerance in the timing checks, and (2) clean the remaining old three-agent code identifiers/paths recorded as the F10 follow-up. Explicitly NOT in scope: the 165 pre-existing extended-suite failures and retiring the legacy parallel dispatch paths (F14) — both stay recorded backlog until one actually blocks an episode.

## 2026-11-19 — Quality-tools adoption plan approved

Source: owner reply in the main Muse on 2026-11-19 («همین برنامه رو انجام بده»), accepting the plan presented from the 2026-11-18 deep-research findings. Scope: (1) install and integrate the genuinely new free tools — DepthFlow (3D motion on archival photos, as pre-render plates) and the official Remotion transitions/effects packages; (2) build one short sample on real episode material using the already-vendored Remocn components and shotcraft-style scenes plus the new tools, for the owner's opinion; (3) only the tools the owner approves from that sample become eligible in the Studio inventory manifest. Paid template packs (RenderComp, Onda) are NOT approved and stay deferred. Licensing is not a constraint per the owner's standing instruction.

## 2026-11-19 — Quality sample verdict: all techniques approved; frame rate stays 30

Source: owner replies in the main Muse on 2026-11-19, after reviewing the private sample `test-quality-tools-sample-20261119-01`. Exact owner words: «همشون رو میخوام. باز هم اگر موارد بیشتری هست اضافه کنیم.» and, on the frame-rate question, «همون ۳۰ فریم بمونه».

Scope: every technique demonstrated in the sample is approved and becomes eligible in the Studio inventory manifest — the vendored Remocn components, shotcraft-style depth-layer scenes, DepthFlow 3D photo plates, and the official Remotion transitions / motion-blur / light-leaks / noise packages. The 12 vendor diagram layouts were not in the sample and remain ineligible under the 2026-11-15 verdict until a new sample is approved. Paid packs (RenderComp, Onda) remain unapproved purchases. Frame rate stays 30 fps; no pipeline change.

## 2026-11-19 — E3 topic selection: the Panic of 1907 and the birth of the Federal Reserve

Source: owner replies in the main Muse on 2026-11-19. The owner opened the next episode («بریم سراغ ساختن اپیزود بعدی»), received the five-candidate Gate 1 shortlist (`docs/ledger/task/e3-topic-shortlist.md`), asked for the agent's recommendation with reasons («پیشنهاد خودت چیه؟ با دلیل بگو»), the agent recommended candidate 1, and the owner approved it. Exact approving reply:

> موافقم

Selected topic: the Panic of 1907 and the birth of the Federal Reserve. The one clear question: "In 1907 one 70-year-old private citizen, J.P. Morgan, was America's central bank — why did Congress decide the country could never again depend on one man?"

Scope: Gate 1 topic selection only. This is not a Text Lock, not a listening or video acceptance, and not publication approval; each later gate keeps its own separate owner decision.

## 2026-11-19 — Standing rule: story-craft review sheet in every Gate 2 independent review

Source: owner reply in the main Muse on 2026-11-19, approving the main agent's proposal to make the sheet a permanent, always-applied part of the Gate 2 flow. Exact owner reply:

> موافقم که اضافه بشه و همیشه رعایت بشه

Scope: for every episode, the independent reviewer of the narration text records a story-craft review sheet (TOOLCHAIN/RULES/story_craft.md) with eight items — hook quality, hook payoff, central question answered, per-beat forward pressure, question chain, escalation turns, written-for-the-ear spot checks, and full source-map coverage. Each item requires a pass/fail verdict plus quoted evidence from the script; bare ticks are invalid. Any fail means fix and re-review before the text is delivered for the owner's text approval. The sheet replaces free-form review notes; it is a recorded artifact of the existing independent review, not an additional owner gate. First application: the E3 (1907) narration in this same task.

## 2026-11-19 — E3 Gate 2: owner approval of the 1907 narration draft (not a Text Lock)

Source: owner reply in the main Muse on 2026-11-19, after receiving the independently reviewed draft narration for E3 (Review B: FIX-FIRST → fix pass → independent re-review DELIVER; story-craft review sheet 8/8 PASS). Exact owner reply:

> متن تاییده

Scope: approval of the draft narration as the base text for E3 (the Panic of 1907 and the birth of the Federal Reserve). This is explicitly NOT a Text Lock: at the time of approval the mandatory competitor content comparison (research-story v16) had not yet been run, and the lock waits for that comparison and for the owner's re-approval of any changes it produces. No synthesis, listening acceptance, visual production or publication is authorized by this entry.

## 2026-11-19 — Competitor transcripts: agent retrieval replaces owner supply; Gate 2 presentation guard

Source: owner messages in the main Muse on 2026-11-19. The owner asked why the competitor-transcript comparison had been run out of order (after the draft instead of before it), whether the kit's sequence itself is wrong and must be fixed, and stated why he had originally required owner supply and why that stop is no longer needed. Exact owner words:

> علت اینکه من خواسته بودم حتما خودم زیرنویس تحویل بدم این بود که اون ایجنت قبلی نمیتونست از طریق اسکریپت دانلود کنه. ولی اگر تو میتونی از خود سایت یوتیوب را هر روش دیگه‌ای دانلود کنی نیاز به این توقف در ورکفلو دیگه نیست.

Scope and effect:

- Retrieval: the agent now fetches competitor subtitles directly from YouTube or any working method (proven the same day via yt-dlp on both selected E3 videos, iBlwfpzrlyY and KZxW4d2Hfpw). Provenance is recorded as agent_fetched with method, retrieval date and exact-file SHA-256. The workflow stop for owner supply is removed; owner supply remains only as the fallback when agent retrieval actually fails, and the 2026-11-15 standing declaration (DownSub.com, owner-declared) remains the provenance record for files the owner himself supplies. Amended in the same task: K25 in docs/RULES.md, the v16 section of TOOLCHAIN/RULES/research-story.md, docs/RUNBOOK.md, README.md and docs/CHANNEL.md; the documentation test's workflow pin is updated to the new wording (C25).
- Sequence: the kit's stage order was already correct — the comparison precedes drafting and any Text Lock. The E3 failure was an execution omission (the Gate 1+2 coordinator's brief skipped the stage and the draft was presented without it), not a mis-sequenced kit. The comparison has since been run for E3 before any Text Lock; it produced exactly one narration delta (a Rockefeller sentence in B6, claim C31), which itself needs the owner's re-approval before the lock.
- Guard: so the omission cannot recur silently, a mechanical guard is added to the Gate 2 flow: `scripts/stage_preflight.py --gate 2 --review-ready --packet PACKET_DIR` now fails unless the episode packet holds a comparison record binding each preserved transcript by its exact SHA-256, or a recorded owner waiver of the comparison (regression tests in scripts/test_stage_preflight.py). The comparison remains mandatory before owner text-approval presentation and before any Text Lock.

This entry changes no owner gate and grants no episode approval beyond the scopes stated.

## 2026-11-19 — Full stage-gate system: one hash-bound episode state record, hard transition gates, no side routes

Source: owner message in the main Muse on 2026-11-19, verbatim: «همین طرح کامل رو اجرا کن» ("execute the full plan"), approving the complete stage-gate plan after the E3 comparison ordering failure. Scope and effect:

- **One state record per episode.** Each episode carries a single `episode-state.json` with its packet or project state (checkpointed project state, never scratch), recording the stages in order — topic, comparison, text_lock, voice, scene_sample, full_render, final_package. Each entry records the artifact path, its SHA-256, the date, and who recorded it; an entry is valid only while the artifact's current hash matches the recorded hash, and the record itself is sealed with a SHA-256 over its canonical form. Tooling: `TOOLCHAIN/SYSTEM/scripts/python/episode_state.py` (core) and `scripts/episode_state.py` (CLI: record / verify / status); recording a stage requires the previous stage present and intact.
- **Hard transition gates.** Before Text Lock (`script_locks.text_lock`), voice/TTS acquisition (`audioflow.workflow.run`), the full render (Studio `lean-render/stage_v31.py` full staging via `episode_stage_gate.py` — the owner-approved addition to Studio's closed render-gate list), and the final package (`scripts/publication_step.py`), the previous stage's entry must exist and its hash must match the artifact on disk; missing or mismatched is a hard stop with a plain-language reason. Gates check existence and integrity of evidence only, never quality judgments. Where no state record exists (episodes predating this system) the gates stay inactive. Tests: `scripts/test_episode_state.py` (record order, seal tampering, blocked-when-missing, blocked-when-changed, passes-when-valid, live Text Lock and publication wiring) and Studio `lean-render/test_episode_stage_gate.py`.
- **No side routes.** Kit `AGENTS.md` (Step 0 read path) now states that episode deliverables without the state record are invalid and no owner approval may be presented for off-pipeline work. The Gate 2 preflight (`--packet`) also reports the packet's episode-state status and fails on a stale or altered record.
- **E3 backfill.** Episode 3's record was created at its true current position on adoption: topic recorded (artifact `00_PLAN.md`), comparison recorded (artifact `comparison.md`), text_lock not recorded — the owner's draft approval is a base approval, not a Text Lock; the revised narration (one Rockefeller sentence in B6) still needs his re-approval before any Text Lock.

This entry changes no owner gate and grants no episode approval beyond the scopes stated.

## 2026-11-19 — E3 Text Lock: owner approval of the B6 delta and lock authorization

Source: owner reply in the main Muse on 2026-11-19, given through the options widget after the competitor comparison report was presented (exactly one narration change: the Rockefeller sentence in B6, claim C31). Exact owner reply:

> تغییر تأییده، متن رو قفل کن

Scope: the owner approves the B6 delta and authorizes the Text Lock of the current E3 narration bytes (`docs/ledger/task/e3-1907/narration.md`, 1,469 words; the spoken body is byte-identical to the draft he approved as a base plus the one approved sentence). The lock is executed through the gated tooling: Gate 2 packet preflight (`--review-ready --packet`) and the episode-state record, whose text_lock stage binds the locked artifact by SHA-256. This is a Text Lock only — it is not listening acceptance (Gate 3), not video acceptance, and not publication approval; each later gate keeps its own separate owner decision.

## 2026-11-19 — E3 Gate 3: owner consent for the bounded audio plan (synthesis + ASR)

Source: owner reply in the main Muse on 2026-11-19, given through the options widget after the exact bounded Gate 3 audio plan was presented to him (front project creation, local export of the locked narration, Gemini TTS synthesis and Groq Whisper ASR under the caps below, free tier only). Exact owner reply:

> تأیید می‌کنم، صدا رو بساز

Scope: the owner approves the bounded Gate 3 audio plan for E3 — create the front project and export the locked narration locally, then (a) synthesize the locked 1,469-word narration (`docs/ledger/task/e3-1907/narration.md`, SHA-256 `d409ccf4291a6cb5497c14d7ffd20d828519dabc892b3f611d9179c8c779ed7b`) with Google Gemini TTS (model per the channel audio rules, voice Charon), free tier only, at most 2 synthesis requests in total, no automatic retries; the narration text is the only data sent to Google; and (b) run Groq Whisper ASR (`whisper-large-v3`) on a 16 kHz mono FLAC derivative of the master, silence-split into chunks under 25 MB, under an explicit maximum ASR request count bound in the audio plan, for word alignment against the locked text. Local checks (ASR word-match, loudness, decoded duration against the 587 s duration plan) follow. This consent is synthesis and ASR only — it is not listening acceptance, not handoff approval, not video acceptance and not publication approval; the owner's listening decision remains a separate later stop.

## 2026-11-19 — E3 production route: native front route; ledger track superseded as the production path

Source: owner reply in the main Muse on 2026-11-19, given through the options widget after the Gate 3 execution stopped at the front-route evidence boundary and the two unblock paths were presented to him (native front route, recommended by the agent, vs a scoped exception for the ledger-track audio route). Exact owner reply:

> از مسیر رسمی بساز (پیشنهاد من)

Scope: Episode 3 (the Panic of 1907 and the birth of the Federal Reserve) is produced through the kit's native v3.1 front route. The ledger track (`docs/ledger/task/e3-1907/`) is superseded as the production path; its records remain the research and review evidence (Gate 1 shortlist and topic selection, primary-source research, claim ledger C01–C31, competitor comparison, story-craft review sheet, and the locked narration bytes, SHA-256 `d409ccf4291a6cb5497c14d7ffd20d828519dabc892b3f611d9179c8c779ed7b`). This decision authorizes the native topic-check/research execution for the already-selected topic under the route's code caps (official free-tier YouTube Data API capture with the owner-supplied YouTube API key, no automatic retries), the build of the real EpisodePack and the front project/draft from the locked narration without changing a single spoken byte, and presentation of the generated front review packet. It is not a Text Lock of the front packet, not listening acceptance and not publication approval: the front text-review gate still requires the owner's standalone approval bound to the exact front review packet, and the recorded Gate 3 audio consent (synthesis + ASR) is exercised only after that approval. No scoped exception to the front route is granted for E3.

## 2026-11-19 — Standing rule: no owner limit on API usage volume; full daily free-tier quota may be consumed for quality

Source: owner message in the main Muse on 2026-11-19, verbatim: «تو قوانین قبلا گفته بودم. من هیچ محدودیتی در استفاده از API نمیزارم. چون همشون رایگان هستن و سقف روزانه دارن. حاضرم تمام سهمیه هر روزم مصرف بشه ولی بهترین نتیجه رو بگیرم» ("I place no limitation on API use. They are all free and have daily caps. I am willing for my entire daily quota to be consumed, as long as I get the best result."). This is a standing rule for all episodes and projects, not an episode-scoped approval. Scope and effect:

- **No rationing.** Agents do not ration API calls and do not stop to ask the owner about call counts. Consuming the full daily quota of a free-tier service is authorized whenever it improves the result; the services' own daily quotas are the ceiling.
- **Raising plan bounds.** Where an existing plan- or receipt-level bound (for example a per-plan search-call bound, a retry bound, or a quota-unit reservation) would block a quality-improving call, the bound is raised through the toolchain's own re-planning/recording mechanism under this standing authorization. No check is bypassed silently: the raised bound is itself planned and recorded before the calls run.
- **Volume only.** This rule governs usage volume. What data is sent to which provider is unchanged and remains governed by the existing disclosures and consents; all services remain free-tier (no paid service is authorized by this rule), and integrity mechanisms that are not volume bounds (hash-bound receipts, one-shot attempt records, stage gates) are unaffected.

This entry changes no owner gate and grants no episode approval beyond the scope stated.

## 2026-11-19 — Standing directive: record every workflow path step by step (roadmap recording)

Source: owner message in the main Muse on 2026-11-19, verbatim: «برای اینکه دفعات بعد توکن کمتری بسوزونیم خیلی مهمه که مسیر و نقشه راه، قدم به قدم ثبت بشه تا با آزمون و خطاهای پی در پی گرفتار نشیم. ایجنت بعدی دقیقا بدونه مثلا در چه مرحله‌ای دقیقا از چه تنظیماتی توسط چه ابزاری استفاده کنه» ("So that next time we burn fewer tokens, it is very important that the path and roadmap be recorded step by step, so we don't get stuck in repeated trial-and-error. The next agent must know exactly, at each stage, which tool with which settings to use."). This is a standing directive for all workflow work, not an episode-scoped approval. Scope and effect:

- **Executable granularity.** Every workflow's path is recorded as it is executed — in the task ledger for the run at hand, and distilled into a permanent runbook where the next agent's Step 0 read path finds it (docs/RUNBOOK.md). Each stage records the exact tool and command shape, the settings/flags/environment that matter, the expected result, and the traps already paid for with their verified fixes.
- **No rediscovery.** A later agent executes from the record instead of re-deriving commands, settings or failure modes. Where the record and reality disagree, the record is corrected in the same run that finds the discrepancy.
- **First application.** The v3.1 front route: the step-by-step front-route runbook in docs/RUNBOOK.md ("Front-route runbook — step-by-step"), distilled from the E3 runs recorded in docs/ledger/task/e3-1907-comparison-20261119.md.

This entry changes no owner gate and grants no episode approval beyond the scope stated.

## 2026-11-19 — E3 front draft gate: owner-approved assessor semantics (option B) — declared roundings and a completed claim ledger; locked narration untouched

Source: owner reply in the main Muse on 2026-11-19, given through the options widget after the E3 front draft gate stopped with 47 assessor errors on the locked narration — every one a faithful spoken rounding of a sourced precise value, or a sourced number the claim ledger did not literally carry — and the three resolutions were presented (A: amend the narration's number phrasings and re-lock; B: root fix to the assessor and the ledger; C: keep E3 production on the ledger track and pause the front migration). Exact owner reply:

> گزینه B: اصلاح ریشه‌ای بررسی‌کننده و دفتر ادعاها

Scope and effect (recorded under the C03 owner-exception path for check-semantics changes):

- **Ledger completion.** The E3 front claim ledger is completed so every spoken number in the locked narration is carried by a mapped claim quantity: exactly, as a declared faithful rounding of a sourced precise value, or as a declared derivation from carried claims or sources. Every added quantity traces to an existing source (S1–S11) or to stated arithmetic on carried claims; no value is invented. Claim texts, sources, limitations and evidence statuses do not change, so the bound EpisodePack still binds.
- **Assessor semantics (general; no per-sentence or per-episode exceptions).** A numeric candidate in a factual sentence passes when it (a) exactly matches a mapped quantity by numeric value, (b) matches a rounding declared in the ledger data for that quantity (`declared_spoken_values`) and mechanically verified — at ledger validation and again by construction in the assessor — as the precise value rounded at the spoken precision (for dates, a declared precision prefix of the quantity's date), or (c) matches a declared derivation quantity added under the ledger completion. Anything unmapped or unverifiable still fails: the anti-fabrication protection is unchanged in strength, and an undeclared rounding fails exactly as before.
- **Supporting parser and grammar rules (same decision).** The review parser recognizes the standard fractional idiom "… and a half"; ungrammatical word-cardinal sequences (for example "one seventy") stay explicitly ambiguous and are never normalized into a quantity; purely grammatical number words in established constructions — determiner/pronoun "one" not followed by a unit, and the "first time" idiom beside the existing "first of all" / "at first" — are not quantity assertions.
- **Locked text untouched.** The locked narration bytes (`docs/ledger/task/e3-1907/narration.md`, SHA-256 `d409ccf4291a6cb5497c14d7ffd20d828519dabc892b3f611d9179c8c779ed7b`) do not change. This decision is not a Text Lock of the front packet, not listening acceptance and not publication approval: the generated front review packet still requires the owner's standalone approval bound to that exact packet, and the recorded Gate 3 audio consent is exercised only after it.

This entry changes no owner gate and grants no episode approval beyond the scopes stated.

## 2026-11-19 — E3 front Text Lock: owner approval of the front review packet (draft-r1)

Source: owner reply in the main Muse on 2026-11-19, given through the options widget in response to the front review packet shown to him — packet `FRONT/draft-r1/OWNER_REVIEW_PACKET.json` (front project `e3-1907-panic`, run_key `RUN-20261119-panic-1907-e3`), packet-file SHA-256 `f19547d8426642bb7291d4ef6fb19559bfc9ea4936f950940c6a9c9d2d6a0bf6`, shots SHA-256 `fabb0bb9b6b5cce7227e1cd2e3515e4a37b1635ab91184b2e361d4a3d9081625`, epoch `54f09dc2bdaa2c8517ffe041fe45e2caf083db95ef4b97fe9bd3b5362a70b43d`. The packet binds the same locked narration bytes as the ledger-track Text Lock (`docs/ledger/task/e3-1907/narration.md`, SHA-256 `d409ccf4291a6cb5497c14d7ffd20d828519dabc892b3f611d9179c8c779ed7b`; word identity 1,459 = 1,459 proven at draft). Exact owner reply:

> تأیید

Scope and effect:

- **Front Text Lock recorded.** The reply was recorded through the route's own path in the same epoch: `front prepare-review` (owner-attested answer, full scope, PASS) → `front review` PASS (receipt `FRONT/reviews/c6585022093057c6d627d36ef3eeb6b6ba9b4336c8f75b8965d41d08a8c7d81c/review.json`) → `front text-lock` issued (state TEXT_LOCKED; v3.1 shot receipt `90f1b4003e86808a3c86abde379005538b6eea98ef0efe47d17df3265bb88482`, shots SHA-256 `fabb0bb9…`) → the same reply recorded via `front consent` in the same epoch (status RECORDED, quota-units 0).
- **Scope is the front-packet Text Lock only.** This approval exercises the previously recorded Gate 3 audio consent (synthesis + ASR, as amended by the standing no-limit API rule) for voice production. It is **not** listening acceptance and **not** publication approval; both remain separate later owner decisions.

## 2026-11-19 — Adopted external practices: five surveyed repos cherry-picked at documentation level; claude-mem not adopted; no installs

Source: owner reply in the main Muse on 2026-11-19, given after a survey of six GitHub repos was read directly and presented to him with a per-repo verdict and a ranked shortlist of adoptable items. Exact owner reply:

> موارد مفید رو اعمال کن

Scope and effect (documentation and practice level only — no repository is installed, no code changes, no new gate; where an adopted practice and an existing rule conflict, the existing rule governs):

- **addyosmani/agent-skills — anti-rationalization skill anatomy.** The story-craft review sheet in `TOOLCHAIN/RULES/story_craft.md` gains a Rationalizations table (excuse → rebuttal) and a Red Flags list targeting the skip modes actually hit in production. The anatomy — Process, Rationalizations, Red Flags, Verification (evidence required; "seems right" is never sufficient) — is the documented standard for future custom skills, recorded in the RUNBOOK working conventions.
- **DietrichGebert/ponytail — reuse ladder and debt markers.** The reuse ladder (does it need to exist → already in the inventory or repo → standard library or native feature → installed dependency → one line → only then the minimum build) is recorded at Step 0 in `AGENTS.md`, generalizing the workflow-audit F1 inventory gate to code and tools. Deliberate in-code deferrals are marked `shortcut:` at the site and harvested into the task ledger (RUNBOOK working conventions).
- **obra/superpowers — post-mortem and two-stage review.** After any failed or burned run, the task ledger records an evidence-based post-mortem (what happened, the evidence, root cause, verified fix) before any retry of that step. Delegated work is reviewed in two separate passes: spec compliance first, quality second (RUNBOOK working conventions; AGENTS.md pointer).
- **mvanhorn/last30days-skill — Gate 1 social-demand supplement.** A Gate 1 brief may cite a social-demand sweep (engagement signals across public platforms such as Reddit, Hacker News and YouTube) as comparative-priority evidence alongside the primary sources and inventory coverage (`TOOLCHAIN/RULES/audience-selection.md`). It informs topic choice only, is not topic-check evidence, and may never support a narration claim. No tool is installed.
- **sickn33/agentic-awesome-skills — quarry only.** Its catalog index is searched before a new custom skill is written from scratch, and a single playbook may be adapted. No bulk adoption: the catalog is unvetted community material and importing it wholesale would contradict the curated, gate-tested skill set.
- **thedotmack/claude-mem — explicitly NOT adopted.** It is a closed parallel memory store (background worker, vector database, commercial account layer). All working state here must remain resumable from the repositories and owner-visible files; a second, closed memory would break that principle and reduce auditability.

This entry changes no owner gate and grants no episode approval beyond the scope stated.
## 2026-11-19 — E3 listening acceptance: owner approval of the Gate 3 master

Source: owner reply in the main Muse on 2026-11-19, given through the options widget in response to the delivered listening audio (an MP3 encode of the master, delivered at `~/workspace/your_files/e3-1907-narration-audio.mp3`) with the ask that approval means the audio is accepted and work moves to the visuals stage. Master: front project `e3-1907-panic`, `FRONT/AUTO_AUDIO/narration_master.wav`, SHA-256 `2e3b305435afb663e26503ba063e918d0dd0cb33117ea51682b21be814b0ef7d`, 540.76 s. Exact owner reply:

> تأیید

Scope and effect:

- **Listening acceptance recorded.** The v3.1 listening packet was prepared and verified to bind exactly this master and the produced alignment/checkpoints before recording (packet `FRONT/v31-listening-reviews/6eb887b6de703cde4a7c48c4f31c6695012028f97df130b210b0a2455d0e9003/packet.json`, packet SHA-256 `6eb887b6de703cde4a7c48c4f31c6695012028f97df130b210b0a2455d0e9003`; packet inputs bind `audio/owner/narration_master.wav` and the Remotion narration copy at `2e3b3054…`, `audio/ALIGNMENT_REPORT.json` at `ace0f56b…`, `audio/LISTENING_CHECKPOINTS.json` at `ab278d34…`, 15 checkpoints CP01–CP15, epoch `54f09dc2bdaa2c8517ffe041fe45e2caf083db95ef4b97fe9bd3b5362a70b43d`). `front v31-listening confirm` with the owner's actual reply and chat intent_ref produced listening receipt `FRONT/v31-listening-receipts/9279ad0d9fad0c18a8b7d343767b56e5e5a425235b5ae09c02bfcab390b426a7/receipt.json`, receipt SHA-256 `9279ad0d9fad0c18a8b7d343767b56e5e5a425235b5ae09c02bfcab390b426a7`, and a timing checkpoint (SHA-256 `4a5a3005f596d3ac962fe4ed7c4be9ba851dc28bbc3ce61ba3d72990d9f7a063`).
- **Scope is listening acceptance of this master only.** It authorizes the private v3.1 handoff export under this receipt and Gate 4 scene work (design + short samples). It is **not** full-render approval, **not** final-video acceptance and **not** publication approval; each remains a separate later owner decision.

## 2026-11-19 — E3 Gate 4 v3: owner verdict on samples -02 (pacing rejected) and owner-delegated Barney placement

Source: owner replies in the main Muse on 2026-11-19, reviewing prerelease `test-e3-scene-samples-20261119-02`. Verbatim substance: documents, the node-chain icon and the music bed are approved; pacing is NOT accepted — the first and second images' durations are «مثل قبله و اصلاح نشده» (like before, not fixed); and the Barney portrait choice is delegated: «انتخاب عکس بارنی با خودت».

Scope and effect:

- **Pacing verdict recorded.** The -02 round's pacing fix (a midpoint camera beat on long holds) is judged insufficient: the dwell durations themselves must move. The v3 round rebalanced the visual cut points in the episode plan (target 3–8 s per still, hard band 2.5–10 s, designated accent beats frozen, the opening pair B1_C1/B1_C2 not an accent exception) and delivered revised samples as prerelease `test-e3-scene-samples-20261119-03` for the owner's re-review. This is **not** full-render approval and **not** final-video acceptance; each remains a separate later owner decision.
- **Barney placement — owner-delegated decision (agent's choice, recorded as such).** Main slot B4_C8 gets the photographic portrait of Charles T. Barney by Pirie MacDonald (frontispiece, Twelfth Annual Report of the New York Zoological Society, 1907; via Internet Archive; "No known copyright restrictions"), credited on screen to the Internet Archive. The undersized painted portrait (424×792) is retired and used in no slot. The second Barney slot (B7_C12) keeps its existing pool visual — The Sun front page of November 15, 1907 ("BARNEY DEAD BY HIS OWN HAND"), verified by inspection — a distinct, gate-passing image that fits its beat exactly; it is neither the photograph nor the painting, and nothing is repeated.

## 2026-11-19 — YouTube private-draft upload route approved; Episode 2 is the first test

Source: owner replies in the main Muse on 2026-11-19. The owner asked for a way to upload finished videos directly from GitHub to his YouTube channel, with full episodes uploaded only after his approval and left as unpublished drafts; he then approved the proposed route (official YouTube Data API v3) and the first test on Episode 2. Exact owner replies:

> میخوام ویدیوها رو بتونم مستقیم از گیت‌هاب آپولد کنم کانال یوتیوب. چه راهکاری داری؟ اپیزودهای کامل بعد از تایید من آپلود بشن روی درفت بمونن و منتشر نشن.

> آره، راه‌اندازی کن و با اپیزود ۲ تست کن

Scope and effect:

- **Route.** After the owner's acceptance of an episode's final package, the agent downloads the approved video (and captions/thumbnail) from the episode's private mojeroshd/Studio GitHub release and uploads it to the owner's channel through the official YouTube Data API v3 with the publication package's title, description and tags. The upload is always `privacyStatus=private` (a Studio draft); the uploader hard-codes this and refuses any other status. **Publication is always the owner's own action in YouTube Studio**; this decision never authorizes the agent to publish.
- **Credentials.** Upload uses OAuth credentials from a Google Cloud project the owner creates under the channel's Google account (one-time setup; see the RUNBOOK section "YouTube private-draft upload"). The OAuth client JSON and refresh token live only in the protected location outside the repos (`~/workspace/user/files/`, mode 0600), like the other keys; values are never printed, logged or committed.
- **First test.** Episode 2 (already owner-accepted; package delivered) is the pilot upload once the one-time setup is complete. No upload happens before that setup, and no other episode is covered until its own acceptance.

## 2026-11-19 — Agent-made thumbnails (owner request)

Source: owner reply in the main Muse on 2026-11-19:

> اگه تصاویر تامنیل هم خودت بسازی خوب میشه. از چه روشی میتونی تامنیل‌ها رو بسازی؟

Scope and effect:

- The agent now produces the three thumbnail images itself (programmatic compositing over the episode's real period imagery, with code-rendered text), superseding the 2026-11-10 arrangement under which the owner made the images with Nano Banana from agent-supplied prompts. The exact deliverable contract is unchanged: exactly three images, 16:9, at least 1280×720, JPG/PNG, at most 2 MB each, three genuinely different source-supported angles paired with the three titles.
- First application: Episode 2's three concepts from its delivered publication package ("DEBT: ZERO", "$17.9M SURPLUS", "GOLD ONLY"), built from real E2 pool imagery. This grants no publication or upload approval by itself.

## 2026-11-19 — E3 Gate 4 v3 samples approved; full private render permission

Source: owner replies in the main Muse on 2026-11-19, given in response to the delivered v3 samples (private prerelease `test-e3-scene-samples-20261119-03`, SHA-256 `87b4d4bffaf9dcdc3b15802e81c689983c6ebb588921c2f7e1710e4b5907664f`) — the round that truly rebalanced the image dwell durations (opening pair B1_C1 8.00 s / B1_C2 8.70 s; episode max 9.43 s) and placed the Barney photographic portrait. Exact owner replies, in order:

> تاییده

> اجازه رندر کامل میدم

Scope and effect:

- **v3 samples accepted.** The Gate 4 sample stage closes on the v3 record (`docs/ledger/task/e3-1907/scene-sample-record-v3.json`, artifact SHA-256 `c23f037a0d34de3ddb7b85e62d0283ed7179dd7e3f2e4289fccf654a97fca678`, recorded in the episode state record): documents readable, node-chain icons uniform, music bed audible (≈24 dB under speech), dwell durations rebalanced, Barney photographic portrait in B4_C8, pool at 103 distinct images with zero repeats.
- **One full private render authorized.** Exactly one full private render of Episode 3 (1920×1080, 30 fps, Studio lean route, official chunked path) and delivery of the assembled candidate as one private prerelease for the owner's review.
- **Not included.** This is **not** full-video acceptance, **not** the Gate 5 final package and **not** publication approval; each remains a separate later owner decision. The owner publishes publicly himself.

## 2026-11-19 — E4 full delegation: the agent takes every decision for Episode 4

Source: owner reply in the main Muse on 2026-11-19, given after the agent proposed four Gate 1 topics for Episode 4 (the E3 render is still completing) and recommended topic A. Exact owner reply:

> این دفعه میخوام همه چیز رو به عهده خودت بزارم. همیشه بهترین تصمیم که صلاح میدونی رو بگیر و عمل کن تا آخرین مرحله‌ای که میتونی ادامه بده

("This time I want to leave everything to you. Always take the best decision you see fit and act, and continue to the last stage you can.")

Scope and effect:

- **Topic.** Acting under this delegation, the agent chose topic A of its proposal set: the Bank War of 1832 — Andrew Jackson's veto of the Second Bank's recharter and what happened to the country's money next. Episode question: "In 1832, Andrew Jackson killed America's central bank on purpose. What actually happened to the country's money next — step by step?" The choice is the prequel linking E2 (the Panic of 1837) and E3 (1907 and the birth of the Federal Reserve).
- **Decisions delegated.** For this episode only, the agent takes every production decision itself — research, narration lock, and the standard Gate 3 voice plan (Gemini TTS, voice Charon, style "Investigative, conversational"; Groq whisper-large-v3 ASR on a 16 kHz mono FLAC derivative; free tier only; narration text to Google and the audio derivative to Groq, the channel's established data scope) — and proceeds autonomously to the last stage it can reach. No per-stage owner approval is sought for E4; approvals the owner gave for earlier episodes are unaffected, and this delegation does not extend to any other episode.
- **What the delegation does not change.** The pipeline's integrity mechanics stand as built. The v3.1 front route's witness receipts validate the owner's message against a fixed set of standalone approval tokens; the delegation is a free-text instruction and is not such a token, and no reply is ever fabricated or re-interpreted to satisfy a witness check (the E3 precedent). Where a stage is mechanically reserved to such a token, the agent stops at that boundary, records the exact stop, and reports it — that is part of "the last stage it can" reach. The episode-state track (topic / comparison / text_lock records) is executed under this delegation, with the delegation cited as the authorization basis and the agent named as recorder.
- **Delivery point.** The produced narration audio is delivered to the owner as the listening copy (`~/workspace/your_files/e4-1832-narration-audio.mp3` when produced); his listening judgment, scene work, publication and scheduling remain later steps outside this entry.
## 2026-11-19 — Scheduled publication replaces the draft-only model

Source: owner decision in the main Muse on 2026-11-19, superseding the draft-only half of the "YouTube private-draft upload route" decision above (same day).

Scope and effect:

- **Scheduling model.** After the owner's acceptance of an episode, the agent uploads it private with `status.publishAt` set to the next free daily slot — one video per day at 16:00 America/New_York. The upload body still says `privacyStatus=private` and the uploader's never-upload-directly-public guard is unchanged; the owner's acceptance still precedes every upload. YouTube flips the video to public at the scheduled time; the owner can unschedule, reschedule or publish earlier himself in YouTube Studio.
- **First application.** Episode 2's pilot upload is scheduled for 2026-11-19 16:00 ET (`publishAt=2026-11-19T21:00:00Z`).
- **Tooling.** `scripts/youtube_upload.py upload` gains an optional `--publish-at` (strict ISO 8601 UTC, validated before any request). Without the flag, behavior is unchanged (a plain private draft).

## 2026-11-19 — E4 listening acceptance: owner approval of the Gate 3 master

Source: owner standalone reply «تایید» in the main chat on 2026-11-19 at 14:09 CST, in reply to the E4 listening-confirmation request for the delivered listening audio (an MP3 encode of the master, delivered at `~/workspace/your_files/e4-1832-narration-audio.mp3`, SHA-256 `82bea1f33cf4b7b2cc6a36d10f4a79770ea0e63bd332ee41806ba745ccdb318a`). Master: front project `e4-1832-bank-war` (`dce8ee9b-35fb-4779-b4d7-1bfe48ef7271`), `FRONT/AUTO_AUDIO/narration_master.wav`, SHA-256 `54903da09eb088d32e6b3de67dcbc119e600c4d2250aff416115df457f0e7f73`, 522.32 s. Exact owner reply:

> تایید

Scope and effect:

- **Listening acceptance recorded.** The v3.1 listening packet was prepared and verified to bind exactly this master and the produced alignment/checkpoints before recording (packet `FRONT/v31-listening-reviews/649b8ec4f5905c81cb7ba5b4a4c777f644806015450244643fbdeca4db728522/packet.json`, packet SHA-256 `649b8ec4f5905c81cb7ba5b4a4c777f644806015450244643fbdeca4db728522`; 15 listening checkpoints, no blocked shots). `front v31-listening confirm` with the owner's actual reply and chat intent_ref produced listening receipt `FRONT/v31-listening-receipts/cf29c8004ebed4916de54adb5e83e3ec32c553e0811d637b95e23d8672ced2ae/receipt.json`, receipt SHA-256 `cf29c8004ebed4916de54adb5e83e3ec32c553e0811d637b95e23d8672ced2ae`, and the project advanced to TIMING_ACCEPTED.
- **Scope is listening acceptance of this master only.** It authorizes the private v3.1 handoff export under this receipt and Gate 4 scene work (design + short samples). It is **not** full-render approval, **not** final-video acceptance and **not** publication approval; each remains a separate later owner decision. Episode 4 runs under the owner's full delegation for this episode; the listening confirmation itself was still his standalone approval, recorded verbatim as above.

## 2026-11-19 — YouTube OAuth: picker structure, Personal mode closed, weekly Testing fallback

Source: live Google OAuth consents and console attempts in the main Muse on 2026-11-19, taught and corrected by the owner after the first consent bound the wrong channel. Recorded the same evening under the GitHub-first recording rule below. Lesson L350.

Scope and effect:

- **Picker structure (never get this wrong again).** Google's account chooser lists the owner's Google Accounts by channel-style names, not by email. The entry for the owner Google account is **"What's going on?"**; select it FIRST, and only then does the brand-account list offer **"Your Money Your Life"** — the brand account of **Time And Ledger** (`UC60bHFNe0g4hlUEC1dyTdog`). Picking a different account entry binds the token to that account's channel: the first consent of 2026-11-19 bound "Sir Papion" (`UCxLUSU0MscxJirp2z3-7a_w`); that token was set aside (protected directory, backup filename) and is never used. The second consent, in the recorded order, verified by `channels.list` as `UC60bHFNe0g4hlUEC1dyTdog`.
- **Tooling fix.** `build_auth_url` in the YouTube uploader now uses `prompt="consent select_account"` (was `prompt="consent"`, which can skip the chooser), with its unit test updated; the `auth-url` command prints the picker order. After every `auth-exchange`, the token's channel is verified via `channels.list` before any upload.
- **Personal mode is permanently closed for this channel.** A dedicated Personal-mode OAuth client was created and probe-verified as valid, and consent still failed with `client_user_mismatch` in every variant — picking either chooser name, with a login hint, and in a clean incognito session signed in as the creator. A Personal-mode client can only ever represent the creator's personal identity, never a brand-account channel, and Time And Ledger lives on a brand account. Never retry Personal mode for this channel.
- **Publish app / Production is a dead end without an owned domain.** The Publish button is disabled: Branding is incomplete because the App Domain (homepage/privacy) fields require an owned domain, full verification also requires an owned domain, and github.io is explicitly rejected by Google's verification team. No permanent-free route exists for a brand channel.
- **Standing fallback.** The External (Testing) OAuth app is the route: refresh tokens expire after roughly one week, so each upload week takes one owner consent + code in the picker order above; the token is saved in the protected directory (`~/workspace/user/files/YouTube-OAuth-Token.json`, mode 0600) and covers that week's uploads. Token and key VALUES are never printed, logged, committed or recorded anywhere — existence and file locations only.

## 2026-11-19 — GitHub-first experience recording; search before declaring a blocker

Source: owner instructions in the main Muse on 2026-11-19 (20:10 CST), restating the search-first rule for the third time in one day. Lessons L348 (Wikimedia recipe) and L349 (search-before-blocker).

Scope and effect:

- **GitHub-first recording.** Every hard-won experience is recorded in the GitHub repos — kit lessons via `scripts/append_lesson.py`, owner decisions in this file, procedures in `docs/RUNBOOK.md`, evidence in task ledgers — not only in agent memory. The agent may be lost permanently; memory-only records die with it. Gap admitted 2026-11-19: the day's three big lessons (the Wikimedia 429 recipe, the OAuth picker structure, the Personal-mode closure) existed only in agent memory and local research notes, not in GitHub; this entry and its companion changes close that gap.
- **Search before blocker.** When a blocker appears, research the service's official documentation and credible sources BEFORE reporting it as blocked — including checking whether our own request shape (identity headers, pacing, parameters, account selection) violates the service's published rules. A limitation may be reported only after the search is genuinely exhausted, together with what was tried. Third instance the same day: the Wikimedia HTTP 429 was carried as a blocker for hours; its root cause was our own generic User-Agent (unidentified class, 10 req/min, progressive CDN-edge block) and the official recipe — descriptive User-Agent `TimeAndLedgerStudio/1.0 (https://www.youtube.com/@TimeAndLedger; the owner Google account)`, standard thumbnail widths only, concurrency 1, batched `imageinfo`, SHA-1 verification — is now in `docs/RUNBOOK.md`. The two earlier instances the same day (Publish-app wall, OAuth channel-binding wall) likewise had official solutions that surfaced only after searching.

## 2026-11-19 — Full autonomy: one video per day, produced and published without per-stage owner approvals

Source: owner instruction in the main Muse on 2026-11-19 (20:38 CST). Exact owner text:

> من میخوام هر روز به صورت خودکار ۱ ویدیو تولید و منتشر کنی. یعنی به اجازه یا تاییدهای من دیگه نیاز نداشته باشی مگر مواقع حساس، ضروری و مهم مثل حذف کردن ویدیو، کانال و گیت‌هاب یا مشکلاتی که حتی با سرچ کردن هم نمیتونی حل کنی. برای چک کردن فایل صوتی یا ویدیو قبل از انتشار هم اگر خودت نمیتونی محتوا رو ببینی سرچ کن ببین با API های رایگان جمینای نیازی داری که در اختیارت قرار بدم ازش کمک بگیری برای هر اپیزود. مثلا برای چک کردن تحقیق، روایت، صوت و تصویر یا هر جای دیگه

("I want you to automatically produce and publish 1 video per day. You no longer need my permission or approvals except in sensitive, essential, important cases such as deleting a video, the channel, or GitHub, or problems that you cannot solve even by searching. For checking audio or video files before publication, if you cannot see the content yourself, search whether free Gemini APIs can help — I can provide access — for each episode, e.g. for checking research, narration, audio and image, or anywhere else.")

Scope and effect:

- **Daily autonomous production and scheduled publication.** The agent produces one episode per day end to end and publishes it under the established scheduling model (decision "Scheduled publication replaces the draft-only model", 2026-11-19): private upload, `publishAt` to the next free daily slot, one video per day at 16:00 America/New_York. This generalizes the E4 full delegation (2026-11-19, recorded above as episode-scoped) to every episode.
- **Per-stage owner approvals are retired.** Topic choice, Text Lock, listening acceptance, sample and full-video review, and final package acceptance are no longer sought from the owner per episode. The stage gates themselves are NOT abolished: they remain as internal quality checks — the agent must still run and pass each gate and record it in the episode-state record exactly as before; only the owner-approval stop is removed.
- **Owner approval remains required ONLY for:** (1) deleting a video; (2) deleting the channel; (3) deleting GitHub repositories; (4) a blocker that remains unsolvable after genuine search (search-before-blocker, L349: research official sources first, and report only together with what was tried). Everything else proceeds without asking.
- **Pre-publication content QC moves to machine review — Gemini multimodal QC ADOPTED** (research landed 2026-11-19; design below). The checks the agent cannot perform itself — watching the rendered video, listening to the audio — are covered by Gemini API multimodal review per episode, using the same AI Studio API key as the Gemini TTS already in the pipeline (on file in the protected directory). Design: media reaches the model by **Files API upload** (the YouTube-URL route accepts public videos only, so it is unusable before publication); per episode, **4–5 batched requests** — one video pass (static 1 FPS sampling, high media resolution for text-heavy checks), one audio pass (verbatim transcript diffed against the locked script), one batched stills/thumbnail pass, and text checks (research, narration) made **against the episode's provided sources only** — free Search grounding is NOT available on the successor models and must not be depended on. Routine passes run on **gemini-3.5-flash-lite** (reported free quota ~500 requests/day); **gemini-3.8-flash** is reserved for a few consolidated passes (reported ~20 requests/day) — the binding limit is requests/day, not tokens. Known limits, recorded honestly: Google publishes no defect-detection accuracy benchmark; small or clipped on-screen text needs the high-resolution pass plus full-resolution stills; the audio pass cannot reliably catch mispronunciations that transcribe as the correct word; silence and music-level checks stay local (ffmpeg); duplicate-image detection stays mechanical (the existing no-repeat audit). **Validation gate:** the QC must first prove itself on Episode 3's five known owner-caught defects (see the E3 review record) before it is trusted as the sole pre-publication check; until it passes that gate, the existing automated checks (ASR word-match, mechanical gates, stills review) remain in force alongside it.
- **Standing technical exception (not an approval).** The weekly YouTube OAuth consent (Testing-mode refresh token, roughly one week) still needs one owner consent + code per upload week — a technical necessity recorded in the OAuth entry above, not a per-episode approval gate.

Conflicts flagged — recorded here, NOT reconciled by this entry; the rule texts below are deliberately left unchanged until a separate reconciliation pass:

- Kit `docs/RULES.md` **C16** defines five owner gates — (1) topic choice with research brief, (2) Text Lock, (3) listening acceptance, (4) video review acceptance, (5) final package acceptance — as owner approvals. In conflict with the retirement above; under this directive they operate as internal checks only.
- Kit `docs/RULES.md` **C06** ("Stop only for the five owner gates (C16) or an unrecoverable external API/auth failure (401/403/429)") — the stop set is replaced in effect by the sensitive-case list above.
- Kit `docs/RULES.md` **C17** exception and **S29**: a full private render runs only with the owner's explicit permission, sample approval never authorizes a full render, and the owner's acceptance of the full video is a separate decision at gate 4 (C16) — in conflict with autonomous full render and scheduled publication.
- The DECISIONS entry "Scheduled publication replaces the draft-only model" (2026-11-19, above) states "the owner's acceptance still precedes every upload" — superseded in effect by this directive; the scheduling model itself stands.
- Studio repo `lean-render/README.md` (scoped render approval; "Obtain the owner's acceptance of those samples before any full-length render"; "Do not add gates or infer approval") and Studio `AGENTS.md` ("Keep S50 and scoped approvals intact") — Studio-side wording is outside this kit entry's reach and is flagged for the same reconciliation pass.
- Mechanical boundary (a limit, not a conflict): the v3.1 witness receipts validate exact standalone owner tokens; this directive is a free-text instruction and is not such a token, and no owner reply may be fabricated or re-interpreted to satisfy a witness check (E3/E4 precedent). Any stage mechanically reserved to a token remains a stop-and-record boundary until the pipeline is deliberately changed; this entry changes no pipeline code.

## 2026-11-20 — Map-flow chain treatment adopted as the standard from Episode 5; standing motion-graphics directive

Source: owner replies in the main Muse on 2026-11-20 (America/Chicago). Reviewing a chain shot from the Episode 4 samples, the owner asked whether the two-big-black-boxes treatment is world-class; the agent's verdict was no (the boxes bury the photo, nothing visually flows, node text sizes are inconsistent), and the owner ruled the new treatment applies from Episode 5 and asked for short tests first. Exact owner reply:

> از قسمت ۵ طرح جدید رو اجرا کن ولی قبلا چتد تست کوتاه ۱۰ ثانیه‌ای از چیزی که میگی نشونم بده. اگر نیاز به دانلود قالب‌های جدید هست و اگر مطمئن هستی داخل ابزارهای خودمون نداریم میتونی سرچ کنی.

("Run the new design from Episode 5, but first show me a few short ~10-second tests of what you are describing. If new templates need downloading, and you are sure we do not have them in our own tools, you may search.")

After viewing the three delivered tests, the owner picked test 1 and added the standing directive. Exact owner replies:

> chain-test-1-map-flow.mp4 بهتر از موارد دیگه بودن.

> من از موشن‌گرافیک خیلی استقبال می‌کنم. اگر در ابزارهامون برای انتقال هر چه بهتر مفاهیم میتونیم از موشن‌گرافیک استفاده کنیم حتما استفاده کنیم.

("chain-test-1-map-flow.mp4 was better than the others." / "I really welcome motion graphics. Wherever we can use motion graphics in our tools to convey concepts better, we must definitely use them.")

Scope and effect:

- **The tests.** Three ~10-second tests of the proposed replacement for the two-big-black-boxes chain treatment, all on the same Episode 4 beat ("The federal money flowed out into a first group of twenty-three state banks" — the pet banks, 1833) with the real narration audio: (1) **MAP FLOW** — a period U.S. map full-bleed with a slow push-in, gold paths drawing themselves out of Washington to state points, bank markers stamping in, and a counter ticking up to a hero "23 STATE BANKS"; (2) **LIVING PHOTO, SMALL CARDS** — the bank-building photo kept as the living scene, a slim lower-third strip and a compact hero-number card; (3) **MINIMAL CHAIN** — the current design fixed: small pill nodes appearing one at a time, a gold line drawing itself between them, one consistent text size in every node. Delivered as prerelease `test-chain-design-20261120-01` in mojeroshd/Studio (each exactly 10.0 s, 960×540 @ 30 fps, verified by re-download + SHA-256).
- **Decision: test 1, MAP FLOW, is the standard.** From Episode 5 onward, chain/flow beats are treated by SHOWING the flow — animated gold path, counting numbers, markers, hero numbers — not by static text boxes over a dimmed photo. The tests were built entirely from the existing approved inventory (Remotion 4.0.534 and the Studio clone's machinery; path-draw, counter and stamp-in are plain Remotion/SVG): no external template was needed, so none was searched for, downloaded or bought. The only external asset is the map image itself — S. Augustus Mitchell / J. H. Young, *A New Map of the United States* (1835), public domain, fetched from Wikimedia Commons under the RUNBOOK recipe.
- **Episode 4 is unchanged.** Episode 4 keeps the current two-box chain design it was produced with; this standard takes effect from Episode 5.
- **Standing motion-graphics directive.** Wherever motion graphics convey a concept better, the pipeline must use motion graphics; static boxes or still photos are never the default when the concept can be shown moving. The directive is stated generally — it covers concept transfer across an episode, not only chain/flow beats.

Relation to earlier entries: this builds on the quality-tools adoption (2026-11-19 — Remotion packages approved and exercised) and changes no rule text; the treatment standard applies at Gate 4 scene design from Episode 5 onward.

## 2026-11-20 — Motion graphics and typography directive broadened: use everywhere they help; "Hollywood level" ambition

Source: owner reply in the main Muse on 2026-11-20 (America/Chicago), immediately after the map-flow entry above. Reviewing that directive, the owner ruled it must not stay limited to the cases named, stated the channel's quality ambition, and invited the agent's own suggestions for raising the level of the work. Exact owner reply:

> موشن‌گرافیک و تایپو گرافیک رو محدود فقط به مواردی که گفتی نکن. هر جایی که کمک میکنه حتما استفاده بشه. اگر هم پیشنهادهای بهتری برای بالاتر بردن سطح کار داری بده. میخوام کارمون در سطح هالیوودی باشه.

("Do not limit motion graphics and typography only to the cases you mentioned. Wherever they help, they must definitely be used. And if you have better suggestions for raising the level of the work, give them. I want our work to be at a Hollywood level.")

Scope and effect:

- **The broadening.** The standing motion-graphics directive (entry above) is not limited to chain/flow beats or to any other named cases: motion graphics AND typography are to be used anywhere in an episode where they help convey the content better. Static presentation is the fallback only where movement or a type treatment genuinely adds nothing.
- **The ambition.** In the owner's words, the work should be at a "Hollywood level" (در سطح هالیوودی). That is the stated quality bar for production decisions from here on: where a treatment choice trades effort against visible quality, the ambition argues for the higher-quality option within the approved inventory.
- **Agent suggestions presented (proposals, not owner rulings).** In the same exchange, at the owner's invitation, the agent presented five levers for raising quality, recorded here as agent proposals to be applied under the broadened directive where they fit: (1) per-scene sound design instead of one flat music bed; (2) kinetic typography everywhere — quotes, key numbers, chapter titles; (3) no truly static frames — camera movement or parallax on every photo — plus one signature cinematic color grade for the whole channel; (4) motivated transitions between scenes instead of plain cuts; (5) scene atmosphere — dust/smoke particles, dramatic light and shadow on photos.
- **Episode 4 is unchanged.** As with the entry above, this broadening applies from Episode 5 onward; Episode 4 keeps the design it was produced with.

Relation to earlier entries: this broadens the standing motion-graphics directive in the 2026-11-20 map-flow entry directly above and builds on the quality-tools adoption (2026-11-19); it changes no rule text.

## 2026-11-20 — Five quality levers approved as production standards from Episode 5; standing invitation for agent suggestions

Source: owner reply in the main Muse on 2026-11-20 (America/Chicago), immediately after the broadened-directive entry above. The owner approved the five agent-proposed levers in full and added a standing invitation for further suggestions. Exact owner reply:

> هر ۵ پیشنهادی که دادی رو تایید میکنم. اگر باز هم پیشنهادهای بهتری داری حتما با من به اشتراک بزار و مطرحشون کن.

("I approve all five suggestions you gave. If you have still better suggestions, definitely share them with me and raise them.")

Scope and effect:

- **The five levers are approved.** The five items recorded in the entry directly above as agent proposals — (1) per-scene sound design instead of one flat music bed; (2) kinetic typography everywhere — quotes, key numbers, chapter titles; (3) no truly static frames — camera movement or parallax on every photo — plus one signature cinematic color grade for the whole channel; (4) motivated transitions between scenes instead of plain cuts; (5) scene atmosphere — dust/smoke particles, dramatic light and shadow on photos — are no longer proposals: they are owner-approved production standards, to be applied under the broadened motion-graphics and typography directive wherever they fit.
- **Applies from Episode 5.** These standards take effect from Episode 5 onward. Episode 4 is unchanged and keeps the design it was produced with.
- **Standing invitation.** Whenever the agent has a better suggestion for raising the quality of the work, it must proactively bring it to the owner — not wait to be asked. Suggestions are still the owner's to approve or reject; the invitation changes who raises them and when, not who decides.

Relation to earlier entries: this converts the five agent proposals in the 2026-11-20 broadened-directive entry directly above into approved standards, and builds on the map-flow standard and the quality-tools adoption (2026-11-19); it changes no rule text.

## 2026-11-20 — Levers 6–9 approved (cold open, audio signature, voice direction, animated data); voice direction bound to AI Studio speech-generation controls

Source: owner replies in the main Muse on 2026-11-20 (America/Chicago), immediately after the five-levers approval above. Under the standing invitation, the agent presented four further levers (numbered 6–9 in the conversation); the owner approved all four and, for lever 8, specified the reference tool the direction must be based on. Exact owner replies:

> موارد ۶ تا ۹ هم تایید میکنم.

("I approve items 6 to 9 as well.")

> برای گزینه ۸ مطلع باش که من از ابزار لینک زیر استفاده می‌کنم و کارگردانی صدا رو بر اساس اون میتونی اعمال کنی.
> https://aistudio.google.com/docs/speech-generation

("For option 8, be aware that I use the tool at the link below, and you can apply the voice direction based on it.")

Scope and effect:

- **Levers 6–9 are approved.** Four further agent-proposed levers join the production standards from Episode 5, alongside the five approved in the entry directly above: (6) **cold open** — the strongest moment or question of the story comes in the first 30 seconds, before any introduction; (7) **channel audio signature** — a fixed short musical motif recurring at the open, at chapter turns and at the outro, as the channel's audio identity; (8) **voice direction for the narration** — the narration is directed rather than delivered in one flat style (bound to the AI Studio controls below); (9) **animated data** — charts and timelines move instead of appearing as static tables.
- **Lever 8 is bound to the AI Studio speech-generation controls.** The owner directed that voice direction be applied through the tool he uses: Google AI Studio speech generation (https://aistudio.google.com/docs/speech-generation). Per that documentation, Gemini TTS direction works two ways: (a) per-turn style metadata — `speech_metadata.style` carries emotion, delivery style, prosody, pacing and volume in natural language, while the transcript text stays strictly verbatim and the directions are never read aloud; and (b) inline angle-bracket vocal tags inside the text for point-in-time events, e.g. `<short pause>`. From Episode 5 the voice stage writes a direction layer: a style per section following the story's tension arc, plus pause tags at dramatic beats — replacing the single flat style ('Investigative, conversational') used through Episode 4.
- **Applies from Episode 5.** Episode 4 is unchanged: its voice was produced with the flat style and its design stays as produced.

Relation to earlier entries: this extends the 2026-11-20 five-levers approval directly above with four more approved levers and binds lever 8 to the documented AI Studio speech-generation controls; it builds on the broadened motion-graphics/typography directive and the map-flow standard (2026-11-20) and the quality-tools adoption (2026-11-19); it changes no rule text.

## 2026-11-20 — Full-autonomy refinement: production uncapped (build a buffer), publication capped at 1 video per day

Source: owner reply in the main Muse on 2026-11-20 (America/Chicago), refining the full-autonomy directive recorded on 2026-11-19. The owner separated the production pace from the publication pace. Exact owner reply:

> هر روز محدودیتی در تولید محتوا نداری. یعنی میتونی بیشتر از ۱ اپیزود تولید کنی که همیشه از برنامه جلو باشیم. اما روزانه حداکثر ۱ ویدیو در کانال یوتیوب باید پابلیش بشه.

("You have no daily limit on content production. That means you can produce more than one episode so we are always ahead of schedule. But at most 1 video per day must be published on the YouTube channel.")

Scope and effect:

- **Production is uncapped.** The 2026-11-19 autonomy entry set one pace — one video per day — for production and publication together. That limit no longer applies to production: the agent may, and should, produce more than one episode per day whenever capacity allows, so the channel always stays ahead of schedule with a buffer of finished episodes waiting for their publication slots.
- **Publication stays capped at a maximum of 1 video per day.** The cap is a hard limit on the YouTube channel: at most one video per day is published, in the established model — private upload, publishAt set to the next free daily slot at 16:00 America/New_York. A finished buffer never justifies publishing a second video on the same day.
- **The rest of the 2026-11-19 directive stands unchanged.** Production and publication still run with no per-stage owner approvals — the agent decides topic, research, narration, voice, scenes, render, package and scheduled upload itself — and the owner's approval is still required for the same sensitive cases only: deleting a video, the channel, or GitHub repos, and problems that stay unsolvable even after genuine searching.

Relation to earlier entries: this refines the 2026-11-19 entry "Full autonomy: one video per day, produced and published without per-stage owner approvals" — only the production pace is uncapped; the publication cap of 1 video per day and every other part of that directive remain exactly as recorded. It changes no rule text.

## 2026-11-20 — OAuth permanent route found: publish to Production without verification or an owned domain (2026-11-19 conclusion overturned)

Source: agent research on 2026-11-20, verified against official Google documentation only (developers.google.com, support.google.com); full report at `~/workspace/research_notes/oauth-production-no-domain-20261120/report.md`. The research was commissioned after the owner asked how YouTube uploads could stop needing him at all. Exact owner reply:

> برای اینکه برای آپلود کردن در یوتیوب دیگه نیازی به من نباشیه به نظرت از ابزارهای آنلاین رایگانی مثلا n8n یا ifff استفاده کنیم یا ارزش نداره و کار رو پیچیده‌تر میکنه.

("So that uploading to YouTube no longer needs me at all, in your opinion should we use free online tools like n8n or IFTTT, or is it not worth it and does it just make things more complicated?")

(The agent's answer on the tools stands: neither n8n nor IFTTT removes the weekly consent, because both ride on the same Google OAuth rules — the fix is in the app's publishing status, not in another tool.)

Scope and effect:

- **The 2026-11-19 conclusion is overturned.** The conclusion recorded on 2026-11-19 — that the Publish-app/Production route is a dead end without an owned domain and that no permanent free route exists for this channel — was WRONG. It conflated two different requirement sets: the domain-ownership proof (Search Console / DNS verification) belongs to **brand verification and scope verification**, not to **publishing**. Every official statement tying domain ownership to verification places that check inside the verification process; publishing itself requires only completed Branding.
- **Confirmed mechanics (official docs).** The 7-day refresh-token expiry is strictly a **Testing-mode** rule ("Using OAuth 2.0 to Access Google APIs — Refresh token expiration"). Publishing to Production requires completed Branding only: an application home page and a privacy policy link, whose domains must be listed under Authorized domains. An unverified Production app keeps working with a **100-user lifetime cap** (it cannot be reset) and an **"unverified app" warning click-through** at consent; Google explicitly blesses this pattern for personal use ("Exceptions to verification requirements — Personal use"). The remaining token-expiry causes in Production are revocation, six months unused, and the like — not a weekly clock. The channel being a Brand Account changes none of this.
- **A fresh consent after publishing is mandatory.** The existing token was minted under Testing and keeps its Testing terms — it will still die in 7 days. After the app is In production, the owner re-runs the proven consent flow once (picker: "What's going on?" first, then "Your Money Your Life"; channels.list must return Time And Ledger, per the 2026-11-19 entry) and the new token is durable.
- **The plan.** Branding home page = the public Studio repo, `https://github.com/mojeroshd/Studio`; privacy policy link = `PRIVACY.md` in that repo (created alongside this entry, so the link is live before the console step); authorized domain = `github.com`. Whether the console accepts `github.com` as an authorized-domain value is the one point the official docs neither grant nor forbid — the attempt itself settles it in seconds, costs nothing, and is fully reversible. Fallback if it is rejected: one of the owner's own Cloudflare domains with a small hosted page. No logo upload (name/logo display is what brand verification gates; it is not needed).
- **Standing caution: never submit for verification.** Never click "Submit for verification" / "Verify Branding". Verification is the only path that would demand the owned, DNS-verified domain and a scope review; this route deliberately never enters it.
- **Until the route is executed, nothing changes operationally.** The weekly Testing fallback (one owner consent + code per token week, token saved to disk) remains the operating route; this entry records the verified exit from it, not its completion.

Relation to earlier entries: this overturns only the closing conclusion of the 2026-11-19 entry "YouTube OAuth: picker structure, Personal mode closed, weekly Testing fallback" — the picker structure, the permanent closure of Personal mode, and the weekly fallback procedure in that entry all stand exactly as recorded — and corrects the same "dead end" statement in lesson L350; the operational form of this finding is recorded as lesson L351. It is also the resolution of the Publish-app wall first cited in lesson L349 (search-before-blocker): the official route existed and surfaced only when the official documentation was finally read end to end. It changes no rule text.

## 2026-11-20 — Upload app published to Production; permanent token minted; picker structure corrected (owner was right)

Source: executed live on 2026-11-20 (America/Chicago). The owner completed the console steps prepared from the research recorded in the entry directly above; the agent exchanged the fresh consent code and verified the result against the YouTube API before recording anything here. The owner had insisted, throughout the picker dispute, that "What's going on?" is the pick for this channel; the live `channels.list` result proved him right.

Scope and effect:

- **The app is In production.** The owner completed Branding on the existing "Upload to YouTube" project — application home page `https://github.com/mojeroshd/Studio`, privacy policy `https://github.com/mojeroshd/Studio/blob/main/PRIVACY.md`, authorized domain `github.com` (accepted by the console, settling the one point the official docs left open) — and clicked Publish app → Confirm. The Audience page then read "In production". No verification was submitted, and the standing caution stands: never click "Submit for verification" / "Verify Branding".
- **The permanent token is minted and verified.** A fresh consent was exchanged and `channels.list` returned UC60bHFNe0g4hlUEC1dyTdog "Time And Ledger"; the token is saved at `~/workspace/user/files/YouTube-OAuth-Token.json`. Because the app is In production, this token has no 7-day expiry; it persists unless revoked or unused for six months. **The weekly-consent era is over** — uploads no longer need the owner.
- **Picker structure corrected — the 2026-11-19 map is superseded.** The consent flow now shows ONE delegation screen, "Choose your account or a brand account", listing the Google account and all brand identities together. On this screen, selecting **"What's going on?"** binds the token to Time And Ledger (proven by the `channels.list` check above). Selecting **"Your Money Your Life"** bound the token to **"Sir Papion"** (UCxLUSU0MscxJirp2z3-7a_w); that token was set aside at `~/workspace/user/files/YouTube-OAuth-Token-SirPapion-backup.json` and must never be used for uploads. This corrects the picker description recorded on 2026-11-19 (a two-step chooser: account entry "What's going on?" first, then brand "Your Money Your Life") — that map described an earlier screen, not the current delegation screen. The owner was right all along; the agent's stale map caused a repeated argument and one wasted consent before the API check settled the question.
- **Standing rules going forward.** On the delegation screen, always pick "What's going on?" for Time And Ledger. Always verify a minted token with `channels.list` before any upload — the verification, not the remembered label map, is the authority.

Relation to earlier entries: this completes the plan recorded in the entry directly above (including its one open question — the console accepted `github.com` as the authorized domain) and supersedes the picker structure in the 2026-11-19 entry "YouTube OAuth: picker structure, Personal mode closed, weekly Testing fallback" for the current delegation screen; the Personal-mode closure in that entry stands, and its weekly fallback procedure is retired — kept in the record as history, no longer the operating route. It also corrects the picker line in the entry directly above, which repeated the old two-step selection. The operational lesson is recorded as L352. It changes no rule text.

## 2026-11-20 — Episode 5 Stage 1 completed under full autonomy: the Crime of 1873 (topic, comparison, research, narration, Text Lock)

Source: agent execution on 2026-11-20 under the owner's full-autonomy directive (2026-11-19, refined 2026-11-20 — production uncapped, publication capped at 1 video per day). No owner approval was sought or required for the topic, the comparison, the research, the narration or the Text Lock; the stage gates ran as internal quality checks, exactly as the directive prescribes.

Scope and effect:

- **Topic chosen by the agent: the Crime of 1873.** The Coinage Act of February 12, 1873 deleted the standard silver dollar from American money; seven months later Jay Cooke fell, the New York Stock Exchange closed for the first time in its history, and the longest contraction in the NBER record (65 months) began. The episode adjudicates the era's own accusation — a British bribe that bought the law — against the documents, and follows the money through the deflation transfer from debtors to creditors. It continues E4's closing thread (77 years with no central bank) into the era's other open question: not only who referees the money, but what the money is. Alternatives weighed and set aside, with reasons, are recorded in the packet brief (`docs/ledger/task/e5-1873/Episode_Research_Brief_1873-crime-of-73_E5.md`).
- **Stage 1 is complete and recorded.** Packet `docs/ledger/task/e5-1873/`: competitor comparison run BEFORE Text Lock (three transcripts fetched by the agent via yt-dlp — belangp, Shadow Archives, Professor Barth — hash-bound in `comparison.md`; the Gate 2 review-ready preflight verified the binding), research brief with sources S1–S8, a 29-claim ledger (C01–C29, including two declared derivations), narration of 1,466 words by the token rule, and the recorded independent review (`review.md`). Episode state: topic, comparison and text_lock recorded in `episode-state.json`; `verify voice` returns the gate OK. Production continues from the voice stage under the same directive; the voice stage itself was not started by this run.
- **The independent review bit, as designed.** Review 1 returned FIX-FIRST (story-craft sheet 6/8; no factual blocker in the spoken text) with seven required fixes — among them a ledger error (below), a misattributed request (the Seyd analysis was submitted at Rep. Hooper's request, not "Congress's"), a meaning-changing compression (silver's fall was not monotonic), and two flat beat closings. All seven were fixed and independently re-reviewed: sheet 8/8 PASS, verdict DELIVER. The completed sheet and both review passes are recorded in the packet, per the 2026-11-19 story-craft standing rule.
- **One correction binds later stages.** Friedman & Schwartz's 1869–79 figures: real national product grew ~6.8% per year; the ~3% per year figure is MONEY (nominal) national product. The 3% figure must never appear as a real-growth claim in this episode's graphics, description or package copy (claim C17, corrected at review).

Relation to earlier entries: this executes the 2026-11-19 full-autonomy entry as refined on 2026-11-20 and the 2026-11-19 story-craft review-sheet rule; it changes no rule text. Titles and thumbnail prompts for the episode were delivered to the owner with the run's report (thumbnail priority rule: the owner's own Nano Banana creations take priority; the prompts follow his prompt rules).

## 2026-11-20 — Gate rules reconciled with the full-autonomy directive: owner gates become internal checks

Source: the reconciliation pass deferred by the 2026-11-19 full-autonomy entry ("Conflicts flagged — recorded here, NOT reconciled by this entry ... until a separate reconciliation pass"). Authority: the owner's full-autonomy directive (2026-11-19, 20:38 CST) and its 2026-11-20 refinement (production uncapped; publication capped at one video per day in the 16:00 America/New_York scheduled slot). Doc-only pass over kit-builder and Studio; no pipeline code changed, and no technical quality gate (verification, read-back, no-repeat, sourcing) was weakened — those checks keep their full force and are executed and recorded by the agent.

Scope and effect — every conflicting passage was rewritten to the directive: owner-approval gates become internal quality checks the agent runs and records; owner approval survives only for the sensitive list (deleting a video, the channel or a GitHub repository; a blocker unsolvable after genuine search); the publication cap stays explicit.

Kit `docs/RULES.md`:

- **C16** — rewritten: the five gates (topic choice with research brief, Text Lock, listening acceptance, video review acceptance, final package acceptance) are internal quality checks, not owner approvals; the agent runs each, passes it on evidence and records the result in the episode-state record and this register. The rule now also states the pace (production uncapped; publication capped at one video per day, 16:00 America/New_York), the sensitive list, and the witness boundary: gate receipts are recorded by the agent, and where a legacy mechanism still demands an owner witness token the agent stops at that mechanism and records the boundary — never fabricating or re-interpreting an owner message.
- **C06** — the stop set is now the C16 sensitive list plus an unrecoverable external API/auth failure (401/403/429); the five-owner-gate stop is removed.
- **C17** — the full-render exception is now a boundary: a full private render runs only after the internal gate-4 checks pass (the recorded scene sample verified against the episode state), and the agent's recorded full-video check at gate 4 replaces any separate owner acceptance; no owner permission is sought.
- **S29** — the same replacement for the full native-resolution render: internal gate-4 checks; no owner permission, no separate owner acceptance of the full video.
- **A05** — the main-agent stop list names the C16 sensitive list instead of "a new owner approval, or an irreversible or public action"; scheduled publication within the daily cap is explicitly not a stop.
- **A15** — the criterion after a rendered test video is now the agent's recorded review against the full channel rubric (A08) and the machine QC; the 2026-11-08 owner-verdict criterion is superseded. A volunteered owner verdict is still recorded in this register and applied to the next Studio work, but no stage waits for it; the S50 (2) template brake is unchanged.
- **C38** — the closing sentence now limits owner approval to the C16 sensitive list (it previously named content and taste decisions, public publication and irreversible actions); production content and taste decisions are the agent's internal gate checks, and scheduled publication within the daily cap is authorized.
- **K06** — "listening acceptance" before handoff export is now the recorded internal listening check (alignment verification and machine review of the audio); the Text Lock precondition and the synthesis caps are unchanged.
- **K25** — the competitor comparison remains mandatory before any Text Lock; the former "before owner text-approval presentation" precondition is removed.

Kit `docs/RUNBOOK.md`:

- Full-render paragraph (chunked path): "(only with the owner's explicit permission, C17/S29)" → an internal gate-4 check under the full-autonomy directive, no owner permission.
- Gate 2 view: "Independent B review and Text Lock remain actual owner decisions" → recorded internal gate decisions, not owner approvals.
- Gate 4 view: the sample-approval / explicit-permission / separate-acceptance sentence → the internal gate-4 formulation (recorded scene sample verified against the episode state; the agent's recorded full-video check replaces separate owner acceptance).
- Gate 5 view: "without bypassing actual owner gates" → "without bypassing the internal gate checks".

Kit `docs/CHANNEL.md`:

- Operations paragraph: "one full native 1920x1080 render only after owner approval" → only after the internal gate-4 checks pass (no owner approval; C16/S29).

Studio `lean-render/README.md`:

- "One render round" intro: "before owner gates; its doctor view is diagnostic, not consent" → "before the gate checks; its doctor view is diagnostic, not a gate pass".
- Step 1: "the current scoped approvals" → "the current recorded gate state".
- Step 3: "obtain scoped render approval ... a full private render runs only with the owner's explicit permission, and full-video acceptance is a separate owner decision ... Do not add gates or infer approval" → pass the internal gate checks; a full private render runs on the passed internal gate-4 checks and full-video acceptance is the agent's recorded internal check; "Do not add gates" retained.
- Step 4: "only when separately authorized, deliver the complete private release" → "when the internal checks pass, deliver the complete private release".
- Layout-geometry note: "owner review" → "the recorded review" (planning never substitutes for the recorded review).
- Full-stage dry run: "Before samples are shown to the owner" → "Before samples are reviewed" (the full-stage requirement itself is unchanged).
- "Chunked full render" opening: the explicit-permission / sample-approval / separate-decision sentence → the internal gate-4 formulation; the episode-state stage-gate paragraph after it is unchanged (a technical evidence gate).
- Chunked path step 6: "for the owner's separate full-video acceptance decision" → the agent records the internal full-video check and proceeds to the scheduled upload under the daily publication cap.
- "Owner review method" section (heading kept — Studio `AGENTS.md` anchors to it): the owner-acceptance sentences → the agent reviews the three samples against the rubric and machine QC and records the result before any full-length render; a volunteered owner verdict is recorded and applied but never awaited. The 2026-11-12 standing decision on sample format (three 20-second samples) is unchanged.

Studio `AGENTS.md`:

- "Keep S50 and scoped approvals intact" → "Keep S50 and the internal gate checks intact"; the pre-1080p pointer now describes the agent's recorded review of the three samples.

Left unchanged, deliberately:

- This register's historical lines — the 2026-11-19 entry "Scheduled publication replaces the draft-only model" ("the owner's acceptance still precedes every upload") and the earlier draft-only entry ("Publication is always the owner's own action in YouTube Studio; this decision never authorizes the agent to publish") — are records of what was decided at the time. This register is append-only (C43) and supersession is recorded, not rewritten; the 2026-11-19 autonomy entry already recorded the scheduling line's supersession. The active wording is C16 as reconciled here: no owner acceptance precedes an upload.
- **C42** (backlog work "starts only after the owner's yes") governs whether off-roadmap work may start — a scope decision, not a per-stage production approval or an upload precondition; the directive does not clearly supersede it, so its text stands.
- The RUNBOOK's v3.1 witness and `front consent` mechanics, and the comment-collection scoped grants (including "fresh owner approval for that exact run" for the uncleared fallback route — a phrase the documentation tests assert), describe pipeline code and a policy-risk route, not episode stage gates. Under the 2026-11-19 entry's mechanical boundary they remain stop-and-record boundaries until the pipeline itself is deliberately changed; this pass changes no code.
- **S50 (1)** ("adding any other check requires the owner's explicit approval") governs changes to the closed check list — rule governance, not a production stage. **C29** and **K02** restore mechanics re-record already-recorded gate results without stopping and require no new owner message. **C35** governs rule adoption. None of these makes an owner message a precondition for a production stage or an upload, so none was rewritten.
- `docs/ADVISOR_HANDOFF.md` is a dated status snapshot that defers to `docs/RULES.md` rather than stating gate rules; its historical narrative (1987/2008 route tests) is preserved. Studio `docs/CATALOG.md` owner-verdict rows are the C43 verdict register — historical records, not standing gates — and are likewise preserved.

Tests: no test encoded an old conflicting rule, so no test was changed. Kit `TOOLCHAIN/tests/test_rules_docs.py` passes in full (12 tests) with these rewrites — its asserted phrases (the S50 clauses, the CHANNEL.md direction phrases, the cap literals, the comment-collection safeguards) are untouched. Studio has no documentation test; a grep of its code and tests confirms nothing asserts the replaced approval strings.

Relation to earlier entries: this executes the reconciliation deferred by the 2026-11-19 full-autonomy entry, applying that directive as refined on 2026-11-20 to every passage it flagged (C16, C06, C17, S29, the Studio gate wording, the owner-acceptance-before-upload line) and to the siblings found by grep (A05, A15, C38, K06, K25, the RUNBOOK gate views, CHANNEL.md operations, the Studio lean-render README and AGENTS.md). Where this entry and an older rule text disagree, this entry and the reconciled rules govern.
## 2026-11-20 — Gemini machine QC built and validated on E3's five defects (gate passed with stated limits)

Source: agent execution on 2026-11-20 under the full-autonomy directive and the adoption entry "Gemini multimodal QC adopted" (2026-11-19, above), which required the QC to prove itself on Episode 3's five owner-caught defects before being trusted. Full evidence: `docs/ledger/task/gemini-qc-validation-20261120.md`.

Scope and effect:

- **The tool exists.** `scripts/gemini_qc.py` (implementation `TOOLCHAIN/SYSTEM/scripts/python/gemini_qc.py`, standard library only) runs four batched passes per episode — video (Files API, high media resolution), audio (verbatim transcript diffed locally against the locked script), stills+thumbnails (one batched request, context sidecars), text (script vs the episode's provided sources only) — under a hard budget of 5 generate requests, enforced before anything is sent; `plan` prints the exact requests offline; HTTP 429 is a hard stop with a partial report. The API key stays in the protected directory and is never printed, logged or reported. 18/18 unit tests pass on recorded transports (no quota spent). The RUNBOOK carries the step-by-step section.
- **The validation gate passed in the strongest form the surviving evidence allows.** The defective E3 candidate -01 was deleted after the fix round, so no defective-era frames survive; the gate ran as (a) false-positive runs on the fixed master, (b) a true detection run for the one defect that was never fixed, and (c) defect probes re-introduced into real episode frames. Results: **D2 "TWO SPECULATORS" DETECTED on the real artifact** (`major generic_label`, quoting the narration's names against the label); **D1, D3, D4, D5 each DETECTED on their probes** (clipped label, overflowing credits, face out of frame, overlapping highlights — the last graded minor) and **none of the five areas flagged on the fixed master** — zero false positives across the stills pass and the completed video pass. The text pass returned PASS on E3's script (all 31 claims supported by the provided sources).
- **Recorded limits — the gate is not claimed beyond what was run.** Detection on the original defective frames themselves was impossible (evidence deleted) and is not claimed. The audio pass works but is a noisy flagger until the kit's ASR equivalence norm is ported into its local diff: on E3's known-good narration it produced 52 flags, 45 of them pure equivalence noise (number forms, initials, one systematic spelling), none a real error — it catches gross failures (dropped lines), not quiet ones. The high-resolution video generate was refused twice with provider HTTP 503s on both models on 2026-11-20 (capacity; every other pass succeeded) and completed at default media resolution; `--media-resolution default` is the recorded one-run fallback, and the stills pass — not the video sweep — is the primary fine-text detector, as the design already held.
- **Standing effect.** From the next episode, the Gemini QC runs as the pre-publication machine check with the stills pass as the primary visual gate; the existing mechanical gates (ASR word-match, no-repeat audit, loudness) remain in force alongside it. Two follow-ups are owed, in order: port the ASR equivalence norm into the audio diff, and re-run the high-resolution video pass on a future episode when the provider has capacity, recording the result in that episode's ledger.

Relation to earlier entries: this completes the validation gate set by the 2026-11-19 adoption entry; it changes no rule text and retires no existing check.

## 2026-11-20 — Levers 10–13 approved (hero moments, series motif, next-episode hook, scored music arc) from Episode 6 scene design; vertical Shorts deferred

Source: owner reply in the main Muse on 2026-11-20 (America/Chicago), under the standing invitation recorded in the five-levers entry above. The agent proposed four further quality measures (numbered 10–13 in the conversation) plus vertical Shorts as a later option; the owner approved the four. Exact owner reply:

> موافقم.

("I agree.")

Scope and effect:

- **Lever 10 — hero moments.** Each episode designates 2–3 peak story moments that receive disproportionate craft — DepthFlow parallax, scene atmosphere and full sound design — above the episode's baseline treatment. These are the moments viewers remember and clip; the scene design names them explicitly rather than spreading the extra effort evenly.
- **Lever 11 — series motif.** A recurring element runs across episodes so the catalogue reads as one series: the period map returns each episode and lights up the new region, and data is presented in a consistent "ledger" card style. New episodes reuse the established motif components instead of inventing a fresh visual identity each time.
- **Lever 12 — next-episode hook.** The final ~20 seconds of each episode plant the next episode's question. The production schedule is known a day ahead under the buffer model, so the hook can name the actual next story at zero extra production cost.
- **Lever 13 — scored music arc.** Music follows the same tension arc as the voice-direction layer (lever 8): it rises and falls with the story's beats instead of running as one flat bed under the whole episode. The music plan is written alongside the voice-direction layer, beat by beat.
- **Applies from Episode 6 scene design onward.** Episode 5's full-render brief is already locked and is unchanged by this entry; levers 10–13 first bind at Episode 6's scene design and at every later episode's corresponding stage (the next-episode hook and the music arc are written with the narration and voice-direction work of each episode from Episode 6 onward).
- **Vertical Shorts — considered and deferred, not adopted.** One vertical Short per episode, cut from the hero moment, was proposed in the same conversation as a later option. It is explicitly deferred until after Episodes 5 and 6 stabilize; no Shorts are produced under this entry, and adopting them later requires a new owner decision.

Relation to earlier entries: this extends the 2026-11-20 five-levers approval and the levers 6–9 approval above with four more approved production standards, numbered continuously (10–13) after the nine; it changes no rule text.

## 2026-11-20 — Owner review of finished Episode 5: voice direction reversed (flat delivery only), text-hold minimum, highlight rule tightened

Source: owner message in the main Muse on 2026-11-20 (America/Chicago) after watching the finished Episode 5 video in full, with frame screenshots from the video. His three findings, in his order: some on-screen texts do not stay long enough to be read; some highlights are not correct; and, "most important", the voice direction is unacceptable — per-section tone changes leave audible boundaries, where the model's own guidance is that it is smart enough to need no direction beyond small bracket-level effects on individual words or sentences, never a whole paragraph in a different tone from its neighbours.

Scope and effect:

- **Voice direction reversed — lever 8's per-section implementation is retired.** Differently-styled sections produce audible seams at the boundaries that listeners notice. New rule: one flat, consistent delivery for a whole episode — the E2–E4 pattern of a single style, or no style at all; the TTS model handles delivery itself. The only permitted direction is minimal inline bracket tags on individual words/sentences (for example a short pause at a dramatic beat). If delivery ever had to change mid-episode, the transition would have to be temporally spaced or smoothed so the boundary is inaudible; in practice, do not vary style per section. This supersedes the per-section voice-direction layer used in E5 and E6 (per-section `speech_metadata.style` on a tension arc) and point (1) of the L358 checklist (per-section styles closed by a constant baseline clause); L358's remaining points — mid-request placement of unstable phrases, the character-hygiene lint, pre-planned sentence-level cut points, clip-pass adjudication before any re-roll — stand unchanged.
- **Effect on E6 and E5.** E6's directed voice master (633.48 s, take-1 clean, zero genuine ASR deviations) is being re-recorded flat before E6's Monday 2026-11-23 publication; a clean transcript diff does not clear the seam defect (see L359). E5 ships as scheduled on Sunday 2026-11-22 with the directed voice as-is, unless the owner orders it pulled — deleting or replacing a scheduled video is on his sensitive list and is not done on the agent's own initiative.
- **Text-hold minimum.** On-screen typography must remain fully revealed for at least its reading time: hold ≥ words ÷ 2.5 per second, with a floor of ~1.2 s. Several E5 texts vanished before they could be read; scene design and render checks must verify the hold for every typography shot, not only that the text fits.
- **Highlight rule tightened.** Highlights cover exactly the words/lines the narration refers to at that moment, on body text only — never chapter titles, running headers, or whole-section bands. The owner still found violations in E5 after the first fix round, including a band over the statute's chapter-title lines (17 Stat. 424). This tightens L356: "exactly the narrated lines" now explicitly excludes titles, headers and section bands even when they sit inside the narrated passage's page region.

Relation to earlier entries: this entry reverses the voice-direction half of the 2026-11-20 levers approvals (lever 8 as implemented per-section) while leaving the other levers intact; lever 13's scored music arc stands, keyed to the story's tension arc as written in the narration plan rather than to a per-section voice-style layer. It tightens L356 (highlights/backing plates) and partially supersedes L358 (voice-stage checklist point 1). The full record of the seam evidence is lesson L359.

## 2026-11-20 — Read recorded experience first (owner standing rule)

Source: owner directive in the main Muse on 2026-11-20 (America/Chicago), issued while correcting the agent's per-beat TTS section splitting. The two-request synthesis cap [K06] had been standing in writing all along — `docs/RULES.md` [K06], `docs/CHANNEL.md`, and the E3 Gate 3 audio plan — and the agent's section workflow diverged from it for E4–E6 because the recorded rule was never re-read before that workflow was designed. The owner's point: recording experience that is never used is worthless; the agent must first read the previous recorded experience, and only then design its own methods.

Scope and effect:

- **Read first, then design.** Before designing any method or workflow for a stage, the agent first reads the recorded lessons, decisions and rules for that stage: `docs/LESSONS.md`, `docs/DECISIONS.md`, `docs/RULES.md`, the stage's toolchain rules, and prior episode ledgers.
- **Replacement must be explicit.** A new method may replace a recorded one only explicitly, with the reason recorded (in this register or the stage's ledger). Silent divergence from a recorded rule is a defect, as the [K06] case showed.
- **Standing, all stages.** This applies to every stage and to delegated work: briefs given to subagents carry the same instruction.

Relation to earlier entries: this generalizes the 2026-11-19 reuse ladder (AGENTS.md, code and tools) to methods and workflows. The triggering failure and its remedy are recorded as lesson L360. The rule is also stated in AGENTS.md's agent entry point, where future agents read before work.

## 2026-11-20 — Stage hard rules consolidated and machine-enforced: one checklist per stage, gate checks, no side routes

Source: owner approval in the main Muse on 2026-11-20 (America/Chicago) of the root-cause fix proposed after the [K06] break (lesson L360) and his read-first directive above. The owner asked for the root cause, not another promise: the two-request synthesis cap stood in three places and was still broken, because compliance depended on the agent remembering to read prose at the moment of design, and because production had drifted to side scripts outside the kit's plan and gate machinery that encoded the cap. Exact owner reply:

> باشه

("OK" — approving the three-part fix as proposed: consolidate the rules, machine-check them, and run production through that system only.)

Scope and effect:

- **Consolidation — `docs/STAGE_RULES.md`.** One canonical hard-rules checklist per production stage (topic, comparison, text, voice, scene design and samples, full render, publication): each rule one imperative line with its source. The checklist is the operational copy; the canonical text stays in the cited sources (RULES.md, CHANNEL.md, this register, the RUNBOOK, the toolchain rules, the lessons), which are not rewritten. Duplicates found and collapsed into single checklist lines: the synthesis cap (four homes: the K06 rule, CHANNEL.md operations, owner-audio.md, the E3 Gate 3 plan), the flat-voice rule (the reversal entry above, the owner-audio default, L359), render-only-after-sample (C17, S29, CHANNEL.md operations, the RUNBOOK chunked path), the competitor comparison (K05, K25, the story-craft sheet, the Gate 2 preflight guard), the title and thumbnail contract (K24, CHANNEL.md operations, the thumbnail policy), the captions-as-SRT rule (S50, the 2026-11-10 SRT entry, the RUNBOOK upload section).
- **Mechanical enforcement — the episode-state gate.** Records created by the tooling now carry a top-level stage-rules marker. On a marked record, sealing (`record`) or verifying a stage fails closed: the voice entry must carry the audio plan's synthesis-request count, read from the entry itself, and it must not exceed the cap — a missing count fails; every other hard rule of the stage must carry an attestation line in the entry (`done`, or `na` with a reason), complete and exact. A new `check` subcommand audits any single stage. The rule-id tables in the gate mirror STAGE_RULES.md, and a test parses the document and fails if the two drift apart.
- **Grandfathering.** Records without the marker (E2–E5, sealed before this change) verify exactly as before — existence and integrity only; a test loads the real E3, E4 and E5 records and verifies every transition against them. Recording new-format data (checks or attestations) into a legacy record opts that record into the system from that stage on, explicitly and on the record.
- **No side routes.** Production work runs through the plan and gate machinery only; a stage produced by a side script that bypasses the record is off-pipeline under the 2026-11-19 no-side-routes decision — now with the gate itself refusing to seal it.
- **Contradictions found, recorded, not silently resolved.** (1) `docs/CHANNEL.md` still says the owner approves the locked script before synthesis and confirms a short listening review after it — superseded in effect by the reconciled C16 (the gates are internal checks), but the sentence stands in the narration paragraph. (2) `TOOLCHAIN/RULES/thumbnail-policy.md` contradicts itself: its contract is three owner-made thumbnails, while its workflow section says the agent has made the images itself since 2026-11-19 and calls the owner-made arrangement superseded; the owner's current practice (his own creations take priority, agent images are the fallback) matches neither text cleanly. (3) The RUNBOOK route-at-a-glance still lists owner stops at the topic, script, listening, render and package steps, against the reconciled C16. Each is recorded here for a deliberate correction; none was rewritten by this change.
- **Incidental fix.** The RUNBOOK Gemini QC paragraph stated its request budget in a form the documentation test's cap-literal guard rejects — the suite was failing on main on that one line; it is reworded to name the code as the budget's home, meaning unchanged.

Tests: `scripts/test_episode_state.py` 26/26 (twelve new stage-rule tests, including the real legacy records and the document/code drift check); `TOOLCHAIN/tests/test_rules_docs.py` 12/12 (the new document is registered in its classification map). Task ledger: `docs/ledger/task/stage-rules-consolidation.md`.

Relation to earlier entries: this executes the remedy half of L360 and of the read-first entry above. It changes no rule's content — the caps, gates and standards are exactly the ones already standing; it changes where the operational copy lives and what checks it (the gate, not memory).

## 2026-11-20 — [K06] counting ruling: the cap counts planned main takes; proven-defect repairs counted separately

Source: owner approval in the main Muse on 2026-11-20 (America/Chicago), given in reply to the E1 voice-stage conflict report. The E1 voice run followed its recorded plan exactly — two main synthesis requests, one flat style — but the two mains carried six genuine, acoustically proven defects: "dollars" dropped after "billion" four times (the deterministic drop already met in E6), "prices" read as "crisis", and "brokers" read as "broker". Each defect was proven on the audio before any repair (token-span and frication evidence, in the episode's voice record), then fixed with a sentence- or fragment-level splice: seven repair generations in total, each verified after splicing, all logged. The gate's first reading of [K06] counted every generation against the cap of two, so the honest count (2 mains + 7 repairs) blocked sealing. The agent did not seal, did not declare a false count, and recorded the conflict at the end of the episode's voice.md. Exact owner reply:

> تایید

("Confirmed" — approving the proposed definition: the [K06] cap counts the planned main takes only; repairs of proven defects are counted separately.)

Scope and effect:

- **The counting definition.** [K06]'s cap counts the planned MAIN narration takes only. Repairs of acoustically PROVEN defects — sentence/fragment splices at pre-planned cut points, the repair route [K22] and checklist V6 already prescribe — are allowed and counted separately as repair requests. Every repair must be logged with its defect proof and its post-repair verification. Unproven or convenience re-generations remain forbidden, and the no-automatic-retry half of [K06] stands unchanged. This defines the count; it does not raise the cap — a third main take is as forbidden as before.
- **Checklist amended — `docs/STAGE_RULES.md`.** The V1 line now states the machine rule in the amended form: `checks.synthesis_requests` is the planned main-take count (present, ≤ 2); `checks.repair_requests` is present (≥ 0); when repairs occurred, `checks.repair_log` references the voice record file holding each repair's proof and verification. No other checklist line changes.
- **Gate amended — the episode-state machinery.** `stage_rule_errors` enforces the amended V1 on rules-bound records and fails closed: a missing count fails; main takes above two fail; repairs above zero without the repair-log reference fail. The CLI gains `--repair-requests` and `--repair-log`. Records without the stage-rules marker keep the old behavior exactly — grandfathered, existence and integrity only.
- **First application.** The E1 voice stage is sealed under the amended machinery with `synthesis_requests` = 2, `repair_requests` = 7 and the repair log referenced (the episode's voice.md and its synthesis journal). The conflict statement in voice.md stays as written — history is not rewritten; a resolution note citing this entry is appended to it.

Tests: `scripts/test_episode_state.py` 30/30 (four new: mains 2 + repairs 7 + log reference passes and verifies; mains 3 fail even with repairs logged; repairs without the log reference fail; a missing repair count fails — and the real E3/E4/E5 legacy records still verify every transition); `TOOLCHAIN/tests/test_rules_docs.py` 12/12. Task ledger: `docs/ledger/task/k06-counting-ruling.md`.

Relation to earlier entries: this refines the enforcement half of the stage-rules consolidation entry above, whose first implementation counted raw generations; the owner's ruling defines what the count means. It also puts into gate form what the owner's same-day voice-chunking correction already prescribed in prose: build the narration in at most two parts, and keep sentence-level splices for fixes.

## 2026-11-20 — Branch hygiene: main-only steady state in both repositories

Source: owner decision in the main Muse on 2026-11-20 (America/Chicago). The owner asked whether the task branches in mojeroshd/kit-builder and mojeroshd/Studio need to exist, and approved the proposed cleanup: harvest unique records into main, then delete, leaving only `main`.

Scope and effect:

- **The standing convention.** Each repository's steady state is a single `main` branch. A task branch is merged into main and deleted when its stage or work seals (the merge-and-delete half of C11/C40, now stated as the owner's standing expectation for both repos, not only where the rules already imply it). No branch is ever deleted while it holds records that exist nowhere else: unmerged records are harvested into main first, and a merge that conflicts is left untouched until its records are reconciled — the branch stays as the record's home in the meantime.
- **Execution (2026-11-21).** kit-builder: seven already-merged task branches deleted after ancestor verification; task/e3-topic-shortlist, task/e6-wildcat-stage1, task/e1-1929-stage1 and task/e1-1929-scene-design merged into main and deleted. Two branches were left in place under the rule above because their merges conflict: task/lessons-document-backplate-credit-20261118 (a stale lesson append; remedy per C37 is a fresh lessons branch re-running the append script) and task/e6-wildcat-scene-design (its episode-state.json extension collides with the stage-1 record merged in this cleanup; remedy is a state-record reconciliation via scripts/episode_state.py). Studio: the four E2-era task branches were audited for unique records, the unique records harvested into main under docs/ledger/archive/e2-branches/, and all four branches deleted. Tags and releases were not touched.

Relation to earlier entries: this makes C11's delete-after-merge the owner's explicit standing convention for both repositories and applies it retroactively to the accumulated branches; it changes no gate, cap or production rule.

## 2026-11-21 — Method reset: the FROZEN FORMAT v1 (owner approval after the E6 double rejection)

Source: owner directive in the main Muse on 2026-11-21 (America/Chicago). After watching the corrected E6 test file (-02), the owner rejected it again — blank black stretches the QC had detected and explained away, designed elements that never appeared, no audible music, credits under the bottom bar, a bad generated coin matte, and a repeating horn sting. He then stopped the -03 patch run and ordered a root-cause analysis instead of another patch («سطحی و کلیشه‌ای عمل نکن. عمیق تحلیل کن و ایرادهای مهمِ اثبات‌شده رو به صورت ریشه‌ای حل کن تا به یک مسیر ساده و قابل‌تکرار برسیم»). The proposed path — one frozen format of pre-tested shot templates, narration+music-only sound, fail-closed final-file checks that cannot be explained away, full-film frame review before delivery, samples as the owner's checkpoint, and Episode 6 rebuilt as the pilot of the method — was put to him with an external cross-check (Duck.ai Opus 5.5, vetted by the agent) and approved with «تایید».

Scope and effect:

- **The method.** Production runs on docs/FROZEN_FORMAT_V1.md: eight shot templates with hard in-code limits (TOOLCHAIN/FROZEN_FORMAT_V1), episodes as JSON shot lists (data, not code) behind a schema validator, a render-log appearance audit, deterministic text checks, final-file backstops (any black ≥1 s fails; audio/video duration parity; decoded frame count == plan), per-shot contact sheets reviewed in full, and golden template renders with pixel-diff on any template change. Every STAGE_RULES rule is triaged in that doc's appendix (construction / automated test / human watch, watch list ≤7); STAGE_RULES itself is unchanged.
- **Sound.** Sound effects are removed from episodes until the owner reinstates them; the two-note "gold motif" sting (motif.wav) is banned permanently. Episodes ship with narration + a music bed scored to the beat plan, mixed by the fixed recipe in the method doc (median per-moment margin ≈20 dB under speech, clearly audible in gaps, −14 LUFS).
- **Autonomy remains suspended.** Production stops at the test-sample stage: the agent delivers samples and waits for the owner + Gemini flaw list. No full render and no upload without the owner's word. The defective E6 upload DYdylHOoG3w stays private and unscheduled.
- **Pilot.** Episode 6 is rebuilt under the frozen format as the pilot (three sample segments, prerelease test-e6-pilot-samples-20261121-01); its earlier full_render/final_package records stand as superseded history and are not erased.

Relation to earlier entries: this supersedes the per-episode bespoke scene-design practice used for E1–E6 and the per-scene sound-design lever of 2026-11-20 (lever 1) for as long as the owner keeps SFX removed; the nine quality levers otherwise stand, now carried by the templates (heroes, motif, hook, music arc) instead of by per-episode code. The regression loop's root causes and the remedy are recorded as lesson L366.

## 2026-11-21 — Pilot iteration -02: rulings from the pilot samples review (owner + Gemini)

Context: the owner and Gemini reviewed the FROZEN FORMAT pilot samples
(test-e6-pilot-samples-20261121-01); Gemini's verdict was FIX with 14
findings, and the owner added three findings of his own. Every finding
was verified against the rendered file before any fix (14/14 confirmed
in substance; the table is in the E6 scene-sample record). The library
is now v1.1; the changes are recorded in docs/FROZEN_FORMAT_V1.md
(iteration -02 section) and the run as lesson L367.

- **The owner's hearing is the ground truth for the music bed.** The
  -01 bed measured 20 dB under speech with gap RMS ≈ −40 dBFS and he
  heard nothing. The bed now rides a deterministic envelope follower:
  gap level = narration average −13.5 dB (his 12–15 dB band), speech
  margins median 16.8–18.6 dB measured post-gain. A mix that measures
  "clearly audible in gaps" on paper but is inaudible on his speakers
  is a failed mix.
- **No black-screen shots.** A text-only shot on a near-black matte
  reads as a black screen to the viewer, whatever the design intent.
  KineticStatement and NumberCard require a real visual backing by
  construction, and check_render carries a per-shot midpoint
  brightness/variance gate for text-only shots.
- **Typography is word-by-word** for narration sentences (the owner's
  standing preference over grouped reveals), synced to ASR word
  timings; **credits sit bottom-left with a gold rule line** (his
  earlier style), inside the safe area, on a plate.
- **The on-screen credit text is content.** A credit naming an
  unrelated modern institution (the -01 samples showed "Palm Beach
  Police Department" over a wood texture) is a defect even when the
  image itself is fine; the validator rejects such credits, and every
  asset must fit its shot's specific narration line, not just its beat.
- **Counters never flicker.** An intermediate value holds ≥0.6 s
  (stepped values) or the count animates over ≥1.2 s; the -01 Oakland
  card's 0.3 s three-value sweep is unrepresentable in v1.1.
- **Autonomy remains suspended.** The -02 samples
  (test-e6-pilot-samples-20261121-02) are delivered and production
  stops again: no full render, no upload, until the owner + Gemini
  review them. DYdylHOoG3w stays private and unscheduled.

## 2026-11-21 — Pilot iteration -03: rulings from the second pilot review (owner + Gemini)

Context: the owner and Gemini reviewed the pilot samples -02
(test-e6-pilot-samples-20261121-02); Gemini's verdict was FIX (old
problems 1–7 gone, the counter still present, ten new findings), and
the owner added three findings of his own (counter, credit rule
position, early words) plus a third report that the music was still
inaudible to him. Every finding was verified against the -02 file
before any fix (8 confirmed, 2 partly, 1 not supported as a defect;
the table is in the E6 scene-sample record). The library is now
v1.2; the changes are recorded in docs/FROZEN_FORMAT_V1.md
(iteration -03 section) and the run as lesson L368.

- **A word reveals at its spoken onset — never before.** The owner
  asked whether words appearing before they are spoken is correct;
  it is NOT, and it is now a gated property: token integrity (one
  data entry per rendered token) in layout + validator, and
  tools/word_sync_audit.py comparing every word's reveal to its ASR
  onset (−0.05/+0.20 s) fail-closed, with teeth proven on the -02
  data. The -02 "not." defect was a data-entry/render-index mismatch
  (one entry holding two tokens + a silent renderer fallback), not a
  scheduling error.
- **Counters count.** Stepped value cards are removed from the
  format: a multi-value NumberCard counts continuously through
  anchors set on the spoken values, starting at the segment start.
  The -02 compromise (steps with 0.6 s holds) still read as a broken
  counter to the owner; this supersedes the -02 "counters never
  flicker" formulation — the invariant is now continuous counting,
  with the ≥1.2 s count-window rule unchanged for plain counts.
- **The credit's gold rule is a vertical bar at the left of the
  credit text** (owner ruling, correcting the -02 horizontal line on
  top of the plate), and the DocPage credit zone is reserved by
  construction: a document page — base box or push-in end state —
  may never enter it.
- **Music audibility is gated the way the owner hears it.** A bed
  that measures present full-band can be physically absent on small
  speakers (the -02 bed: 98.5% of energy <100 Hz; −49.6 dB rel after
  a small-speaker simulation). The format now carries
  tools/small_speaker_check.py as a fail-closed gate, and the bed
  recipe is spectrum-first (pad as glue + identifying content at
  300 Hz–5 kHz). The gate's thresholds are reasoned starting points,
  not validated standards; the owner's ear on the -03 samples is the
  final calibration, and a calibration pack is the agreed next step
  if he still hears nothing.
- **Autonomy remains suspended.** The -03 samples
  (test-e6-pilot-samples-20261121-03) are delivered and production
  stops again: no full render, no upload, until the owner + Gemini
  review them. DYdylHOoG3w stays private and unscheduled.

## 2026-11-21 — Pilot iteration -04: rulings from the third pilot review (owner)

- **The music recipe is a real track at the owner-approved ratio.**
  The owner rejected the -03 synthesized follower bed (audible but
  too loud and artificial) and calibrated the level himself on
  three 5-second tests, approving v3 («تاییده»): the bank track
  "Density & Time" by EBB — the track E5's shipped mix used — at
  the v3 bed:narration relationship, measured on the test's
  decomposed components as −13.83 dB (pooled bed RMS over
  narration-inactive 50 ms windows minus pooled narration RMS over
  active windows). The -03 small-speaker gate's LEVEL thresholds
  are superseded by this ear calibration; the gate keeps its
  spectral criteria and now takes the binding ratio from the
  finished mix (`--mix`). No synthesized bed, no follower, one
  constant gain — until the owner rules otherwise.
- **Mastering is one bus with a closed-loop gain solve.** Any
  per-segment loudness normalization measurably breaks a pooled
  bed:narration ratio (+3.28 dB dynamic / +2.41 dB linear on this
  material), so the samples mix is loudnormed once as a whole and
  the bed gain iterates against the mastered file's measured
  ratio. The delivered -04 file: −14.62 LUFS, TP −1.12 dBTP,
  ratio −13.32 dB (Δ +0.51 vs approved).
- **The DocPage zoom lands on the document's centre.** The push-in
  scales about the presented view's centre by construction in the
  layout engine; it is never re-aimed at a focus rect and never
  shifted to clear the credit (the view scales down instead).
  Aiming data travels via `props.crop` — the presented excerpt
  whose centre is the spoken lines — with focus/band coordinates
  in crop-view coordinates. A layout test in check_render.py
  asserts zoom centre == document centre on every DocPage shot.
- **Autonomy remains suspended.** The -04 samples
  (test-e6-pilot-samples-20261121-04) are delivered and production
  stops again: no full render, no upload, until the owner +
  Gemini review them. DYdylHOoG3w stays private and unscheduled.

## 2026-11-21 — Frozen Format v1.4: the Remocn port (owner-approved)

- **The owner's challenge, accepted.** The owner asked why the
  Frozen Format was built from eight new templates when 18 ready
  Remocn components already sat vendored in the Studio repo — and
  whether they had been deleted. Verified on disk: all 18 intact,
  never deleted, used in zero episodes; every episode plan waived
  them and no gate ever forced starting from inventory. He
  approved («تایید») the remedy: audit all 18 and port the useful
  ones into the library as hardened templates.
- **Verdicts (full 18-row table in docs/FROZEN_FORMAT_V1.md).**
  PORT: sankey-flow → MoneyFlow (first priority — the money-flow
  template the format was missing), waterfall-chart, slope-chart,
  area-compare, share-donut, time-breakdown, unit-grid. ADAPT:
  animated-bar-chart → BarChart (sourced labelled bars, not bare
  numbers), animated-line-chart → LineChart (period labels +
  mandatory first/peak/last callouts; flat series rejected),
  roadmap-timeline → TimelineChart (PM semantics stripped to dated
  chronology). DROP: candle-rally (hardcoded fictional data,
  live-market grammar), stock-scrub (phone-mockup trading app),
  ticker-tape (perpetual fictional marquee, no static-first
  instant), treemap-split (duplicates ShareDonut, worse
  legibility), versus-split (vendor logo hardwired; covered by
  SlopeChart/AreaCompare), redline-measure (UI-design QA overlay),
  marker-highlight (annotation-only device, not a shot grammar),
  quote-hero (below).
- **quote-hero: neither port nor merge.** QuoteCard already covers
  the documentary quotation and takes nothing from the testimonial
  rotator (its rotation grammar violates one-quote-per-shot; its
  highlight sweep is the marker-highlight device). QuoteCard is
  UNCHANGED — its golden re-rendered pixel-identical under v1.4,
  as did all eight v1.3 goldens (golden_diff PASS over 18 files).
- **Totals invariants are law for chart templates.** A chart whose
  parts do not sum to its declared whole is a false chart and is
  unrepresentable: MoneyFlow sources == target, WaterfallChart
  bridge closes, ShareDonut segments == whole, TimeBreakdown each
  side == its declared total — enforced in the layout engine AND
  the validator, proven by tools/negative_tests.py (each new
  template rejected by both layers on its signature violation).
- **Scope kept.** Library work only, on the pilot branch: the E6
  shot list, the -04 samples and all episode material are
  untouched; no merge to main (the merge still waits for the
  owner's acceptance of a samples version). Autonomy remains
  suspended.

## 2026-11-21 — Pilot iteration -05: rulings from the fourth pilot review (owner + Gemini cold)

- **A DocPage push-in must be VISIBLE: end zoom 1.5–2.0, centred.**
  The -04 centering fix overcorrected — credit protection stepped
  the zoom to 1.00–1.10 and the pages read as static. The zoom now
  clamps to [1.5, 2.0] in the layout engine; the target must be
  centred by the crop data or the shot is unrepresentable; credit
  protection scales the VIEW down, never the zoom below the floor
  and never by shifting. (Owner: «روی سند زوم نمیشه».)
- **A count's final value rests for its reading time.** After a
  NumberCard count lands, the final value holds fully visible for
  its D6 reading time before any fade or shot end — enforced in
  layout + validator. (Owner on -04: the number faded the moment
  it arrived.)
- **A highlight that is not in the data does not exist.** The -04
  sampled DocPages carried no band at all; bands are data (OCR
  line boxes, body lines only) and check_render now proves each
  band on the rendered pixels (warmth delta vs surround) —
  fail-closed. (Owner on -04: he saw no highlight anywhere.)
- **Bed self-leveling is approved as the standing music finish.**
  The owner approved the -04 level and asked for the track's own
  loud/quiet places to be evened gently. The bed alone is ridden
  (15 s windows, ±4 dB clamp, nothing narration-reactive) before
  the unchanged closed-loop ratio solve; the delivered file must
  still measure the approved ratio. -05 file: REL −13.63 dB
  (Δ +0.20), bed dynamic spread 27.21 → 19.21 dB.
- **Photo motion is gated on the camera path, not pixel diff.**
  Frame-diff was measured and rejected (it tracks texture, not
  travel — the frozen-reading coin shot scored high). Sampled
  PhotoFull/PhotoCard shots must declare a camera with path
  ≥ 0.14 and scale travel ≥ 0.10 in the manifest; the old seed
  drift (0.092) no longer passes for a sampled shot.
- **Statement placement varies by zone.** KineticStatement gains
  `statement.zone` (center/left/right/lower); word-by-word reveal
  and plates-behind-text are unchanged rulings — the variety is
  placement and footprint, and no two consecutive sampled shots
  share a treatment.
- **Scope kept.** Same three sample segments; no full render, no
  YouTube upload; DYdylHOoG3w stays private and unscheduled. The
  branch is not merged — that still waits for the owner's
  acceptance of a samples version.

## 2026-11-21 — Pilot iteration -06: land-and-hold, the credit trade-off reversed, band draw-on (owner)

Trigger: the owner's two verdicts on the -05 samples — (1) documents
start zooming from a very tiny size and cut away before they reach
full-screen and can be read; (2) the highlight appears all at once as
a complete rectangle, where the pre-pilot videos drew it as a strip
across the text, which was better. Gemini's cold review of -05
independently read the Senate page as tiny texture flashing by.
Method: red repro first (new `tools/docpage_readability.py` on the
delivered -05 artifacts — table in docs/FROZEN_FORMAT_V1.md), ranked
hypotheses tied to measurements, then a template-level fix only.

- **The push-in lands and holds (library v1.6).** The zoom's clock
  was the whole shot (landing ≈ 85% of every shot; holds 0.47–1.60 s
  against up to 2.80 s required). The layout engine now computes
  the landing time — `zoom.land_s = min(2.5 s, duration − holdNeed)`,
  holdNeed = the D6 reading time of the shot's caption floored at
  1.2 s (the -05 NumberCard formula) — records it in the manifest,
  and throws when the remaining zoom window is under 0.8 s; the
  renderer runs the spring over the landing window. The hold basis
  is the shot's own on-screen text, stated explicitly: the narration
  cue's reading time ≈ the whole shot by construction, so a
  post-landing hold equal to it is impossible in any shot that also
  zooms (the repro tool prints it as a reference column).
- **Documents start readable and land big.** Start/end size floors
  are gates (start ≥ 55% of frame width or ≥ 70% of height; end
  ≥ 85% on either dimension — a portrait page qualifies by height),
  enforced in layout and mirrored in check_render.
- **The end-state credit prohibition is REPLACED.** The -03/-04 rule
  barring the push-in end state from the credit rect was the proven
  cause of the tiny documents: it was satisfiable only by shrinking
  the view (B6_C2 viewScale 0.44; end footprint bottom at 967.7 px
  vs the inflated credit top at 967.8 px). From v1.6: the BASE box
  still may not enter the credit rect; credit protection may shrink
  the view only to 0.85; the end state may pass BENEATH the credit's
  0.92-opaque plate, and check_render section F proves the credit
  still reads on the end-state pixels (mean luma / glyph stddev
  inside the credit box). B6_C2 on -06: start 36.2%W × 77.2%H
  (was 18.6%W), end 72.5%W × 154.4%H (was 37.2%W), hold 1.20 s
  (was 0.47 s); credit box mean 36.8, std 38.1 — legible.
- **The highlight draws on.** `bandWindow.reveal` is now the draw
  window: the band sweeps left-to-right across the spoken lines on
  the baked spring (clip), tracked through the zoom; a draw span
  under 0.6 s is unrepresentable in layout + validator. The pixel
  proof is two-sided (check_render section D): the not-yet-drawn
  zone must measure COLD early in the draw (Δ +1.2 / +0.45 on -06)
  and the full rect WARM after it (Δ +18.4 / +26.7). Data change is
  one rule applied to the eight band shots' windows
  (`patch_pilot06.py`); no other data changed.
- **Scope kept.** Same three sample segments; audio chain untouched
  (deterministic rebuild of the approved recipe, REL −13.63 dB);
  goldens: only G-DocPage regenerated, the other 17 pixel-identical.
  No full render, no YouTube upload; the branch is not merged.

## 2026-11-22 — Constraint-driven adoption: exceptions register, gate-file commits, structured waivers, first ratchet (proposal P1–P6 as amended)

Source: owner approval in the main Muse on 2026-11-22 (America/Chicago), under his delegation rule of the same date: whichever items he, the coordinator and the other AIs approve are approved by him. The proposal (constraint-driven-kit-proposal.md, prepared from the constraint-driven-development adaptation in ~/workspace/custom-skills/) was reviewed by Gemini and by Duck.ai (Opus 5.5): no item was rejected by either reviewer, and their amendments below are part of the adoption. This entry is the F5 approval record for the checklist and gate changes it describes.

Scope and effect:

- **P1 — Exceptions register, machine-readable.** A waiver of a stage rule exists only as a row of the register: `docs/exceptions-register.json` (fields ID, Rule, Path, Reason, Owner, Expires) is the source the episode-state gate reads; `docs/STAGE_RULES.md` renders the same rows as a table for human readers, and the episode-state tests fail if the two drift. The owner named in a row is a named human (Nikita), never the agent. Renewal is a NEW row with a new reason, never an edited expiry.
- **P2 — Rule X2 points at the register.** X2 now requires a waiver "as a row in the Exceptions register (owner and expiry mandatory)". No other checklist line changes text.
- **P3 — Gate-file integrity, as a loud-commit mechanism (amended).** Any change to `docs/STAGE_RULES.md`, to `scripts/episode_state.py` or its core module, or to the Frozen Format limits, validators, negative tests or goldens lands in a commit that touches nothing else; the commit message carries the five-move summary (threshold moved / test made easier / checker silenced / work unfinished / exception appeared — each answered yes or no with one line); a loosening never shares a commit with the work it unblocks. The originally proposed five-move self-review as a prose ceremony is dropped (Duck's amendment): the separate, summarized commit is the mechanism. No git hook is required by this adoption.
- **P4 — Structured waivers in `episode_state.py` (amended).** An attestation answered `waived` must name a register row for the same rule; a missing owner, a missing or unparseable expiry, or an expiry before the stage entry's own date fails closed, as does a structurally defective register (including a third row for one rule+path — at most one renewal). Legacy is hard-defined: grandfathering covers records created before 2026-11-20, the cutoff in the module header, judged by the record's own entry dates; a markerless record may present a waiver at all only when every entry predates the cutoff. Records presenting no waiver verify exactly as before — all five real episode records (E1, E3, E4, E5, E6) produce byte-identical verification output to the pre-change baseline.
- **P5 — Register seeded with the standing waivers, tightly scoped (amended).** W1/W2: E1's review waivers W7 and W8, Path = the E1 text-lock record only, expiry = the earlier of E1's final seal or 90 days from adoption (recorded as 2027-02-20 with the earlier-lapse condition stated in the row, E1's final seal not yet having landed). W3: E6's Oakland County figure waiver, Path = that figure in the E6 text-lock record, expiry 2027-02-20. Owner on all rows: Nikita; approval date 2026-11-22.
- **P6 — First ratchet: music REL only (amended).** `TOOLCHAIN/FROZEN_FORMAT_V1/src/limits.json` gains a `ratchets` block recording the approved music bed-to-narration baseline (−13.83 dB, tolerance 1.5 dB — the owner's 2026-11-21 ear calibration, already enforced on the pilot branch); the recorded value may change only through a P3-style gate-file commit. The validator passes on the amended file.
- **Deferred (P6 remainder).** ASR genuine-deviation counts and golden-diff percentages are NOT ratcheted yet: their tolerances must come from measured spread across runs, and ASR counts must be normalized per minute before a ratchet means anything. Recorded here as a follow-up, not dropped.
- **Considered and not adopted.** Duck's stronger "guard the guards" option — a protected branch or an external checksum over the gate files — was considered and is not adopted now: the loud, separate, five-move-summarized commit is the proportionate step for a single-owner pipeline. It may be revisited if a second human or an untrusted contributor ever gains push access.

Tests: `scripts/test_episode_state.py` 44/44 (14 new: the waiver positive paths, the fail-closed negative set — unregistered, ownerless, expired, wrong-rule, third-row, unreadable register, post-cutoff legacy claim — the register/document drift check, and real-record invariance for E1 and E6); the Frozen Format validator passes on the amended limits.json.

Relation to earlier entries: this gives the stage-rules consolidation of 2026-11-20 the enforcement teeth its X2 waiver clause lacked, and applies the constraint-driven mechanisms (guard the bar itself; exceptions with owner and expiry; ratchets) adopted from the 2026-11-22 skill survey. It changes no threshold, cap or production rule beyond what is stated above; the Frozen Format pilot branch is untouched.
## 2026-11-22 — Skills archive in this repo: every custom skill also lives in `skills/`

Source: owner direction in the main Muse on 2026-11-22 (Asia/Tehran). The owner asked whether everything is recorded in GitHub so a next agent could continue, and directed that a folder be created in GitHub holding the files of every skill in use, so the skills can be handed to a future agent even if his access to the current agent is ever cut off: whenever a skill is added to the agent or to the toolchain, it is placed in that folder too. The agent confirmed and executed the same day.

Scope and effect:

- **The folder.** A top-level `skills/` folder in this repo now holds a byte-for-byte copy of every custom skill in the agent's working set (`~/workspace/custom-skills/`): codebase-design, constraint-driven-development, diagnosing_bugs, doubt-driven-development, retro, tdd, verification-before-completion, writing-for-agents — each folder whole, including its `SOURCE.md` / `ADAPTATION.md` / `references/` / `scripts/` companions where present. `skills/README.md` carries the inventory, each skill's purpose and provenance, and the sync rule. The one file not archived is `diagnosing_bugs/.write-lock`, a zero-byte transient lock file of the local skill manager, not skill content.
- **The sync rule (standing).** Whenever a skill is added to the agent's custom skills or to the toolchain, it is copied into `skills/` in the same change; a skill install is not complete until this copy exists. Edits to a skill are mirrored the same way. Product built-in skills are not copied: they ship with the product itself, so a future agent already has them.
- **What this does not change.** MEMORY.md and the profile files (USER.md, IDENTITY.md, SOUL.md, AGENTS.md) remain agent-local by design and are not part of this change; the durable project record continues to live in this repo's docs, lessons and ledgers as before. No skill's content was modified by this change — the archive is a copy, not an edit.

Relation to earlier entries: this extends the owner's GitHub-first experience-recording rule (2026-11-19) from lessons and decisions to the skill files themselves. It changes no rule text and no gate.
## 2026-11-22 — Skills batch: ten adoptions from survey reports F and G, three custom skills, two kit mechanisms

Source: owner approval in the main Muse on 2026-11-22 — «۱۰ تا رو هر جور خودت صلاح میدونی استفاده کنیم اگر واقعا نیازه. اگر مواردی هم باید خودت بسازی، بساز» ("use the ten however you see fit, if really needed; and if some things must be built by you, build them") — acting on the adoption shortlists of report F (obra/superpowers + addyosmani/agent-skills survey) and report G (ponytail + mattpocock survey), both in `~/workspace/studio-work/runtime/repo-review/`. Builds followed the established adaptation pattern (SKILL.md + ADAPTATION.md naming the upstream and exactly what changed) and the archive sync rule from the entry directly above.

Scope and effect:

- **Seven adapted skills** installed in the agent's custom skills and archived under `skills/` in this change: `subagent-driven-development` (obra — brief file as the single source of requirements, report-to-file contract, BASE before dispatch, fix-loop cap with parked-with-ruling exits, compaction-proof progress ledger; Claude-Code machinery replaced by this runtime's delegation and the kit task ledgers), `planning-and-task-breakdown` (addyosmani — the per-task block as the mandatory brief skeleton, the kit task ledger as the task-list target, never-overwrite-an-incomplete-plan; with obra writing-plans' Interfaces / Global Constraints / Review Focus blocks and mattpocock to-tickets' blocking-edges/frontier fields + expand–contract pattern merged in — neither writing-plans nor to-tickets installed standalone), `executing-plans` (obra — inline execution + completion contract + one final fresh review, scoped to well-specified low-risk kit work; the `Ruling:` line as the mid-run decision ledger; the standing owner stops explicitly override), `receiving-code-review` (obra, light — verdict triage wired to the three cold-review routes; settled owner decisions outrank reviewer suggestions), `writing-skills` (obra — the authoring standard: form matched to the failure, trigger-only descriptions, wording micro-tests against a no-guidance control; the per-edit pressure-scenario ceremony dropped), `ponytail-review` (ponytail — the findings format as the written standard for kit code reviews and subagent findings; complements, never replaces, the two-stage review), `ponytail` (ponytail, NARROW — only the `shortcut:` marker convention and the reuse ladder as a code-level inventory rule; the session-wide lazy ethos deliberately NOT taken, because a persistent smallest-change mode fights the frozen-format regime and the owner's world-class bar).
- **Three custom skills written from scratch** (no upstream; provenance marked in each): `cold-review` — the cold first-viewer review: the verbatim standing cold prompt, the three routes (Gemini web = sound + vision; ChatGPT web = visual second opinion only; Gemini API defect pass via `scripts/gemini_qc.py` under its per-episode budget), the fixed obvious-things checklist, and the triage rules (frame-verify every machine finding; the owner's eyes govern motion; a failed route is reported, never silently skipped). The skill states plainly that wiring the checklist as a STAGE_RULES gate remains a separate F5 item for the owner — it does not claim gate status. `lesson-retrieval` — the read-first rule as an executable procedure (search by symptom keywords, cite lesson numbers in briefs, replace a recorded method only explicitly with the reason recorded). `channel-taste` — the owner's settled visual rulings as a pre-delivery checklist, written as stable principles with pointers to the Frozen Format doc and limits.json as the living sources for numbers (no drifting values hardcoded).
- **Two kit mechanisms.** (1) `scripts/doc_drift_check.py` — the ONLY piece taken from addyosmani's documentation-and-adrs: classifies method docs/RUNBOOKs as current / stale / can't-tell by git commit order (merge-base ancestry against the newest change to the code each doc references) and never reports can't-tell as current. First run over the 18 top-level `docs/*.md`: 3 current, 10 stale (code changed after the doc — a review list, not a content verdict), 5 can't tell (no referenced code path). (2) `scripts/shortcut_debt.py` — ponytail-debt implemented as a tool, not a skill: harvests `shortcut:` / legacy `ponytail:` comment markers into a debt ledger and flags rows whose marker names no upgrade trigger (the `skills/` archive is excluded — it documents the convention). Parsing proven on a planted-marker file (2 markers, 1 flagged no-trigger); the first real run is a clean ledger (0 markers) — expected, the convention is adopted today.
- **Rule C44** added to `docs/RULES.md` (owner approval = this batch's delegation, per C35): the `shortcut: <limit>, <upgrade trigger>` marker convention at the exact line carrying a deferral, a trigger-less marker is a defect, and a pointer to the reuse ladder that already lives in AGENTS.md. The ponytail session mode is recorded there as not adopted.
- **Archive sync.** All ten new skill folders (17 files) copied byte-for-byte into `skills/`; `skills/README.md` inventory updated to 18 skills. Verified after merge by a fresh fetch and per-file SHA-256 comparison (the pattern of the archive build earlier today).

Tests and honest limits: `scripts/test_episode_state.py` 44/44 (untouched code, sanity pair). `test_rules_docs.py`: the same 1-of-12 failure as pristine origin/main (the markdown-review test); the sorted `Unclassified:` list was captured before and after and diffed — it grows by exactly the 17 newly archived skill files and nothing else. That growth exposes a standing gap: the doc test's exact-path classification predates the skills archive, so every archive sync extends the known failure's list while the failing-test count stays 1. The classification fix for `skills/` in `test_rules_docs.py` is recorded here as a follow-up for its own gate-file-style commit; it is NOT bundled into this sync. The default acceptance suite (`TOOLCHAIN/run.py test`) is not runnable in this VM (front setup unprovisioned — missing Python dependencies, the same environment limit recorded for Gate-2 preflight), so no full-suite result is claimed. No lesson is appended on main (the journal ends at L366; the pilot branch owns L367–L374 and an L375 input is already queued): this build's lesson — diff the unclassified list, not the failing-test count — is queued as the L376 candidate beside it.

Relation to earlier entries: this executes the two survey shortlists the owner approved today and extends the skills-archive entry directly above (the archive now holds 18 skills). It changes no production rule, threshold or gate beyond rule C44 as stated; the Frozen Format pilot branch is untouched.

## 2026-11-22 — Story format locked: eight sections (owner شورا decision)

Source: the owner invoked «شورا» in the main Muse on 2026-11-22 — «با توجه به نیچی و نحوه کاری که می کنیم بررسی کنید بهترین و تاثیرگذارترین قالب روایت رو پیدا، تنظیم و قفل کنیم» ("find, set and lock the best, most effective narration format, given the niche and how we work") — under the standing شورا rule he set the same day: the coordinator forms its own proposal, the other AIs at his disposal give theirs independently, and the coordinator synthesizes. The coordinator's proposal was written before the external answers were read; Gemini, ChatGPT and Duck.ai (Opus 5.5) answered the same context prompt without seeing it. The full council record — all four proposals and the synthesis — is `~/workspace/studio-work/runtime/repo-review/story-format-council-20261122.md`; its section 3 is the adopted text. This entry is also the F5 approval record for the STAGE_RULES addition below, ordered by the owner's «قفل کنیم».

The locked format (in `docs/STORY_FORMAT.md`): eight sections in order — The Exhibit (~6%), The Question (~5%), The Rules (~12%), The Machine (~22%), The Warning (~10%), The Break (~15%), The Ledger (~20%), The Echo (~10%) — shares of the ~1,500-word / 9–10-minute narration. Names, order and jobs are locked; shares may move ±5 points by story type (fraud → Machine up; monetary law → Rules up; panic → Warning/Break up); no section may be skipped without a waiver recorded as a row in the Exceptions register. Three editorial rules: explain a mechanism, not merely an event; investigate the distribution of gains and losses, not merely the collapse; the conclusion follows the evidence, never a predetermined moral. The Machine carries an anti-sag rule (every mechanical step tied to an actor, a document, an incentive); The Ledger settles the account on the recurring three-column card (paid / profited / bore the cost) with unknowns marked unknown on the card and in the narration, and whoever walked away clean named. Beats are retired as the top-level structure and remain a free writing unit inside sections.

Wiring, all in this change: `docs/STORY_FORMAT.md` holds the format. The story-craft review sheet (`TOOLCHAIN/RULES/story_craft.md`) now also records a section map — every beat assigned to one of the eight sections with approximate shares, skipped sections flagged — as a recorded field, not a ninth verdict item; the eight items are unchanged. `docs/STAGE_RULES.md` gains one line in the Text section, **X6** [attestation] (rule count 44 → 45), in its own gate-file commit with the five-move summary (it adds a requirement; no threshold moved, no test softened, no checker silenced). Because the gate enforces the attestation table exactly, X6 also entered `ATTESTATION_RULES` in the episode-state core — in its own gate-file commit — with an adoption-date scope (`RULE_EFFECTIVE_DATES`): the rule binds only text locks recorded on or after 2026-11-22, so already-sealed records are not retroactively invalidated; entries recorded earlier may carry the attestation, and unknown or duplicated lines still fail closed.

Tests: `scripts/test_episode_state.py` 46/46 (44 before; two added for the adoption-date scope; the real E1 and E6 records verify exactly as before — RealRecordsUnchanged passes). `TOOLCHAIN/tests/test_rules_docs.py` keeps its one pre-existing failure; its Unclassified list grows by exactly `docs/STORY_FORMAT.md` — the same standing classification gap recorded in the skills-batch entry above, not a new failure and not fixed here.

Relation to earlier entries: this supersedes the beat-based top-level narration structure assumed by the story-craft sheet's wording since 2026-11-19 (the sheet's eight items and its beat-level mechanics are untouched; beats now sit inside sections). CHANNEL.md is unchanged; whether it should point at `docs/STORY_FORMAT.md` is left as a noted follow-up, not bundled here. The Frozen Format pilot branch is untouched.

## 2026-11-22 — Cold review becomes a stage gate (rules D13/F7)

Source: the owner's explicit F5 approval in the main Muse on 2026-11-22 («اجازه میدم»), given in reply to the coordinator naming this exact pending item — wiring the cold-review checklist as a `STAGE_RULES` gate. Until this entry the cold review ran by coordinator discipline under the `cold-review` skill, whose closing note stated plainly that it did not claim gate status.

Scope and effect:

- **The requirement.** Delivery of a scene sample or a full render to the owner requires a recorded cold review OF THE EXACT FILE. The stage entry carries a structured `cold_review` record {`file_sha256`, `routes`, `triage_ref`}: `file_sha256` equal to the stage artifact's recorded SHA-256 (a re-render invalidates the review); `routes` including `gemini-web` — the Gemini web route is mandatory (it is the sound+vision reviewer), the ChatGPT web route is required when that route is available, and the Gemini API defect pass remains optional under its per-episode budget; `triage_ref` referencing the coordinator's recorded triage of every finding (accepted / rejected-with-evidence / sample-context).
- **Enforcement.** Rules D13 (scene_sample) and F7 (full_render), tagged `[machine]`, enforced in `scripts/episode_state.py` (core `TOOLCHAIN/SYSTEM/scripts/python/episode_state.py`): verification fails closed when `cold_review` is absent, when its `file_sha256` does not match the stage artifact's recorded hash, or when `gemini-web` is not among the routes. The record CLI gains `--cold-review` so the record is carried when a stage is recorded.
- **Cutoff, the P4 pattern.** The gate applies to stage entries dated on or after 2026-11-22, judged by the entry's own date; an entry with an unparseable date cannot prove it predates the gate and is gated. Entries dated before the cutoff and markerless legacy records verify exactly as before — all five real episode records (E1, E3, E4, E5, E6) produce byte-identical verification output to the pre-change baseline.
- **Skill.** The `cold-review` skill's closing note now records the gate status, and the kit archive copy (`skills/cold-review/`) is synced byte-for-byte in the same change, per the skills sync rule.

Tests: `scripts/test_episode_state.py` 54/54 on the merged main (46 after the story-format lock landed the same day; 8 new here: post-cutoff sample without `cold_review` blocked; matching-hash review with `gemini-web` seals and verifies; hash mismatch, missing `gemini-web` and missing `triage_ref` each fail closed; the full_render stage gated the same way; a pre-cutoff sample entry needs no review; a markerless legacy record unaffected even with post-cutoff entry dates). The gate files landed in their own commit under the P3 discipline, its message carrying the five-move summary (all five moves: no — a requirement is added; no threshold moves, no test eases, no checker is silenced, no exception appears).

Relation to earlier entries: this completes the F5 item the skills-batch entry above recorded as pending. It adds one requirement and changes no threshold, cap or production rule beyond what is stated; the Frozen Format pilot branch is untouched.
## 2026-11-22 — Pilot iteration -07: frosted plates, measured zones, three period assets (owner)

Trigger: the owner's decisions of 2026-11-22 on the convergent Gemini
+ ChatGPT cold reviews of -06. He FULLY AGREED with both convergent
findings — (1) three modern-reading assets clash with the film's
period world; (2) the black text plates are heavy and cover the
documents — APPROVED the coordinator's plate proposal as shown to him
in a before/after picture demo, and REAFFIRMED word-by-word reveal
exactly as it is (a middle-path typography demo was built at his
request and NOT adopted; the typography question is closed).

- **Plate treatment (library v1.7).** Text-backing plates (statement,
  caption, PhotoCard card, NumberCard value) are frosted:
  rgba(12,13,16,0.80) with a height-scaled backdrop blur, so the
  backing ghosts through; padding tightened (statement 28/20 -> 18/12
  at the 1080 scale, caption 24/13 -> 16/9, card 20 -> 14, value
  34/22 -> 24/14) so a plate hugs its text. The credit plate is NOT
  frosted (frozen form; the section-F legibility proof depends on
  it). Chart plates, the MapShot label plate and the QuoteCard plate
  are unchanged in this iteration — a recorded follow-up alignment,
  not scope silently widened. Every existing plate/credit pixel check
  stayed green with no per-shot tint strengthening.
- **Zone choice is measured.** A statement's zone is the legal zone
  whose plate rect covers the least backing content at the camera end
  state (edge density; new tools/zone_scan.mjs + the pilot's density
  pass; ties within 2% keep the current zone). -07 choices: B1_C4
  left, B1_C5 left, B1_C6 right, B1_C7 right, B1_C10 lower, B1_C12
  left, B6_C1 lower, B6_C3 left.
- **The three assets, identity-read.** B6_C6: the Oakland counter now
  counts over the reverse of the 1836 Gobrecht dollar (Smithsonian
  National Numismatic Collection, public domain). B1_C7: the HABS
  1937 photograph of a bank strong box standing open (Library of
  Congress, public domain). B1_C9: document-led — a DocPage on the
  commissioners' report's own p.321, the page that reports the
  window-glass substratum, with the drawn band on those lines.
  Forced consequence: B1_C6's backing (formerly that same page) moved
  to the companion HABS photograph of the same box, closed — no page
  repeats. No item needed escalation; sourcing rejects (a museum
  panel legible on the Darien-chest photo; the Wells Fargo porch
  pairing) are recorded in the method doc.
- **Scope kept.** Same three sample segments; audio chain frozen
  (the -06 solved stems; REL −13.63 dB on the delivered file);
  word-by-word reveal, the counter, DocPage land-and-hold and the
  drawn band untouched. Goldens: 5 regenerated for the plate
  treatment, 13 pixel-identical. Samples -07 delivered as prerelease
  test-e6-pilot-samples-20261121-07 (SHA-256 b2afadb3…00e8,
  redownload-verified). No full render, no YouTube upload; the branch
  is not merged.

## 2026-11-22 — E6 pilot iteration -08: grade 3 adopted as the library grade (v1.8); the three -07 review items fixed

- **The series grade is V3 WARM UNIFIED, adopted into the library
  (v1.8).** The owner was torn between the grade test's V2 and V3
  and asked the other AIs: Duck, ChatGPT and Gemini all picked V3;
  the coordinator concurred; the owner confirmed. The grade lives
  at the prep-time asset seam (tools/bake_grade.py; recipe in
  limits.json "grade") on the image layer only — GRADE_FILTER is
  neutralized to the test's form — with the reviewers' calibration
  conditions folded in (black-point lift ≈6.6%, cream ceiling
  ≈92.9%, documents/maps lightest and near-neutral, nothing warmer
  or more saturated than the test). Graphics identity proven on
  lossless stills (0/1,003 glyph pixels differ; the two unbacked
  goldens pixel-identical). Goldens: 16 regenerated as designed
  changes, 2 identical.
- **B1_C9's page furniture.** The glass page is the 1878 Pioneer
  Society reprint of the 1838 report; its "ANNUAL MEETING OF 1878"
  running head is now outside the crop (y 0.095–0.198) at both the
  start and the zoom end state, the band covers the one spoken line
  only, and the credit names the reprint. The original 1838
  printing was not fetchable in usable form; the crop route (the
  brief's fallback) was taken and recorded.
- **Segment-head fade.** The samples' fade-from-black is the film's
  opening only: segment data flags fadeIn on the first segment;
  internal joins are clean cuts (proof: join frames at full
  brightness, no black frame — the -07 file had a pure-black frame
  at each join).
- **Counter label.** B6_C6 "PAID IN — AGAIN" → "IN THREE PAYMENTS"
  (one $5,000 total, three pay-ins — the locked narration's own
  words; the 4-word alternative failed the final-value hold).
- **Scope kept.** Audio frozen (REL −13.63 dB delivered); all gates
  PASS; samples -08 prerelease test-e6-pilot-samples-20261121-08
  (SHA-256 1915647e…b90, redownload-verified). No upload; the
  branch is not merged. Cold reviews of -08 run through the
  coordinator's browser routes; the last Gemini API unit is
  reserved for the full render.

## 2026-11-22 — E6 full render delivered (library v1.9); private YouTube viewing copy

- **Completion order executed.** On the owner's order («اپیزود ۶ رو
  تکمیل کنیم بعد پروندش رو ببندیم»), E6 was rendered in full on the
  Frozen Format: 92 shots, 1920×1080, 16,552 frames, the sealed
  flat master; the approved music recipe across the whole episode
  (delivered REL −14.21 dB, Δ −0.38 inside the 1.5 dB ratchet;
  −14.67 LUFS; TP −1.14). All final-file gates PASS (method doc,
  full-render section).
- **Library v1.9 — two full-scope gate catches.** (1) The default
  backdrop camera (travel 0.07) sat below the library's own -05
  photo-motion floor (0.10) and failed on 35 shots at full-episode
  scope; the default is now 1.04↔1.20 (travel 0.16). (2) A
  document-as-evidence DocPage (narration names the document,
  quotes no line) declares `props.band_none` with its reason —
  validator-required, checker-honoured; an undeclared missing
  band still fails closed.
- **Counter three-cycle:** the -08 treatment stands (label "IN
  THREE PAYMENTS", one continuous count). Discrete payment events
  would need stepped holds (rejected by the owner's counter
  ruling) or per-payment amounts the record does not contain.
- **Delivery per the owner's 2026-11-22 rule:** full videos the
  owner must watch are delivered as PRIVATE YouTube uploads.
  E6: video `HiRxLd_L3ZE` on Time And Ledger (channels.list
  verified first), ★ title + package description, NO publishAt,
  NO thumbnail, NO captions — read-back verified. The rendered
  file + captions.srt are also kept in prerelease
  `test-e6-full-candidate-20261122-01` (SHA-256 2d18936c…c4a,
  redownload-verified). Scheduling/thumbnail/captions happen only
  after the owner's acceptance of the private video.
- **Cold review state:** the Gemini API video pass failed
  provider-side twice on the final file (503, then a dropped
  connection; 0 budget requests consumed — E6 remains 3/4). The
  web cold reviews run through the coordinator on the exact
  delivered file; the full_render episode-state record is sealed
  with its `cold_review` field (D13/F7) from those verdicts.
  The pilot branch is not merged in this run.

## 2026-11-22 — Voice method amendment: up to 5 pieces at breath points; whole-piece regeneration (owner)

The owner ruled (2026-11-22, after hearing a glued voice join at
"4 million dollars" in E6): narration may be generated in **up to
5 pieces**, split at **real breath points** so the joins are
inaudible; a defective piece is **regenerated whole** — word- and
sentence-level splices are **retired** as the repair method. This
supersedes the 2-part practice and the splice-repair rule. The
[K06] counting discipline still applies to the planned main
takes — the cap is now **5** — and repairs are counted separately
as whole-piece regenerations. Recorded with library v2.0
(flaw-fix build, F7): STAGE_RULES V1/V6 text updated to match in
the same build (the owner proposed this change himself — his F5
approval for the STAGE_RULES text change). Still outstanding and
flagged in the build report: `scripts/episode_state.py`'s machine
enforcement of the cap and docs/RULES.md [K06]'s "two planned
requests" wording need the matching change.

## 2026-11-22 — Banded DocPage landing: the band-in-frame requirement wins over end-at-page-centre (owner flaw list, F1)

The owner's first flaw on the finished E6: at the end of the
DocPage zoom the highlight band leaves the frame. Root cause
(measured): the -05 centre rule landed the zoom on the page
centre while the 1.5 zoom floor scaled the band about that
centre; on 8 of E6's 9 banded DocPages only 76–98% of the band
was visible in the landed state. Ruling for banded shots: the
end framing must keep the **full band inside the frame's safe
margins**; the landing follows the band (the view may shrink,
bounded by the start-size floors; the zoom may step below 1.5
only to the band-fit floor of 1.15), and this requirement wins
over end-at-page-centre. The centre rule continues to bind
band-less (focus) DocPages. Implemented in library v2.0
(layout + check_render banded-landing test + readability
margins).

## 2026-11-22 — Credits are bound to the pool record; chart credits name the data source (owner flaw list, F6)

The owner's flaw list carried two credit-label defects that ship
as-is on E6 and are binding from the next episode: chart plates
credited "generated in-house", and one shot credited with a raw
Wikimedia category string naming an unrelated entity. Audit of
the shipped data found the class is wider: `shot.credit` was
unbound free text — truncated pastes, a scraped page fragment, a
duplicated name, an HTML entity all reached the screen. Ruling:
(1) every credited shot's credit must **equal the pool entry's
recorded credit** for its asset (written once, at sourcing, from
the verified source page); the validator fails any drift.
(2) A chart's credit names its **data source**: chart shots
declare `props.source`, the credit renders from it, and a chart
shot carries no free-text credit. (3) Credit-shaped defects (a
"generated in-house" production note, a "Category:" string, an
HTML entity) fail by shape. Implemented in library v2.0.

## 2026-11-22 — Document-content declaration discipline extended to every template (owner flaw list, F4)

The owner's fourth flaw: many documents carry no highlight.
Audit of all 92 E6 shots: besides the 11 DocPages (9 banded, 2
with declared `band_none`), **15 shots show document content** —
a page or banknote whose text is the visual — in other templates
(PhotoFull, PhotoCard, NumberCard and KineticStatement backings)
with no highlight mechanism or declaration. Ruling: the pool
records each asset's `content_class` at identity-audit time; a
document-class asset shown in **any** template must either be a
DocPage carrying a band on the spoken lines or declare
`props.band_none` with the reason. The validator fails an
undeclared absence. Implemented in library v2.0; the E6 audit
list is in the method doc's v2.0 section.

## 2026-11-22 — Audit-fix build: mechanism choices recorded (four external audits, triaged)

The combined audit-fix build (branch `task/audit-fixes`) records
these mechanism choices, each implemented and tested in that
build; the triage itself is the working record
(`audit-20261122-triage.md` in the coordinator's runtime):

- **Voice count check binding date.** The [K06] machine count
  check binds voice entries dated on or after **2026-11-21**
  (`MACHINE_RULE_EFFECTIVE_DATES`, the RULE_EFFECTIVE_DATES
  pattern). E6's voice entry (2026-11-20) ran under the
  per-section pipeline method its voice.md documents — ten
  section takes for the shipped flat master — before the
  record-field cap was consolidated; its truthful counts
  (10 mains, 3 repairs) are recorded as data in the entry.
- **`na` ban set.** An `na` attestation is invalid for **D6 and
  D12** (rules stating a count, a duration or a measurement) on
  entries dated on or after **2026-11-23**. The E1 (2026-11-21)
  and E6 (2026-11-22) scene_sample D12 `na` entries are
  grandfathered as the documented old practice; no register
  waiver was fabricated for them, because the owner never
  approved one.
- **Media byte source.** A stage entry whose artifact is a
  git-external media file may carry `byte_source` {repo, tag,
  asset} naming the GitHub prerelease holding the sealed bytes.
  The byte binding is unchanged whenever the bytes are present;
  an absent artifact with a byte source reports `in-release`
  and gate errors name the source. Applied to E6's
  scene_sample/full_render entries.
- **Append-history grandfather.** Commit
  `2502dae639ec69d168baac2ce17ce9d47a626d16` (L374) bundled its
  method-doc section with the five derived append outputs
  before verify-history was enforced against history; it is
  named in `GRANDFATHERED_APPEND_COMMITS` in
  scripts/append_lesson.py. Every later append is a clean
  five-output commit; any new bundled append still fails.
- **Route clarification.** The production route is Frozen
  Format; the v3.1/lean route is legacy/reference (RUNBOOK,
  "Current route (2026-11-22)"). The YouTube OAuth token is
  permanent (app In production since 2026-11-20); the older
  weekly-Testing-fallback text in this register is superseded
  by the RUNBOOK recovery section, not edited — this register
  is append-only history.

## 2026-11-22 — Render route: GitHub Actions chunked rendering is primary; local machine and نوشن are overflow (owner)

Date: 2026-11-22. Source: the owner's render-infrastructure
order of 2026-11-22 (speed first in the trial-and-error phase:
bug fixes, then Actions, then overflow). Recorded by the
render-speed build; the method and proof live in
docs/FROZEN_FORMAT_V1.md, "Render speed (2026-11-22)".

- **Primary route.** Episode renders run as chunked GitHub
  Actions jobs on the kit repo (tools/render_chunks.py
  plan/chunk/join shapes; workflow versioned at
  TOOLCHAIN/FROZEN_FORMAT_V1/workflows/render.yml). Render
  inputs travel as a prerelease of the kit repo itself, so the
  workflow needs no credential beyond the built-in GITHUB_TOKEN
  and no API keys; QC gates run inside the join job, upload
  stays local.
- **Overflow.** When the Actions quota runs out, the
  coordinator's machine and the owner's نوشن environment render
  chunks with the same driver; tools/time_one_chunk.sh measures
  that environment before work is split to it.
- **Cost accepted.** The kit repo is private, so Actions
  minutes beyond the included 2,000/month are a paid cost the
  owner accepts for render speed. The public-render-repo
  alternative was NOT chosen: it would expose episode inputs
  before publication.
- **Install blocker (open).** The stored fine-grained PAT has
  no Workflows permission, so the workflow file cannot be
  pushed under .github/workflows/ from this environment
  (server-side rejection, 2026-11-22). Until the owner grants
  that permission or installs the file via the web UI, the
  route is proven by local simulation only and local rendering
  remains the working route.

## 2026-11-22 — Round-2 audit fix build: inputs hash pin, render-readiness packaging rule, accepted dispatch-ref residual risk

Date: 2026-11-22. Source: the delta audit (round 2) of the
audit-fix build and the render route; triage at
~/workspace/studio-work/runtime/repo-review/audit2-20261122-triage.md
(reports #1–#2; the owner confirmed the third report will not
arrive). Applied on branch task/audit2-fixes.

- **Inputs are hash-pinned end to end.** The render workflow's
  dispatch inputs carry the expected SHA-256 of the inputs zip
  (package_render_inputs.py prints it), and every job verifies
  the downloaded zip before extraction, failing closed on
  mismatch. The packager itself now refuses symlinks, traversal
  asset names and out-of-allowlist zip entries, and the chunk
  driver never certifies a stale chunk file.
- **Render-readiness is a packaging rule.** A package whose
  project cannot render — package.json not declaring
  @remotion/cli, or no packaged lock installing the `remotion`
  bin — fails at package time, not on every runner (E1 Actions
  run 45046116526 burned all 42 chunk jobs on an unprepared
  first package).
- **Accepted residual risk: workflow dispatch-ref trust.**
  workflow_dispatch executes the workflow definition from the
  dispatched ref, so anyone holding dispatch rights could run a
  modified workflow with the job's read token and reach repo
  content. GitHub offers no native main-only dispatch
  restriction. The exposure is accepted, not papered over: the
  repo is private, only the owner and the agent token can
  dispatch, the workflow's token is contents:read, and the hash
  pin above binds the inputs independently of the ref. Revisit
  if the repo ever goes public or gains collaborators.
- **Gate suites now also run server-side.** A CI workflow runs
  the pre-push hook's suites plus test_rules_docs on every push
  to main; the hook remains a local tripwire, no longer the only
  runner.
- **TimeLedger_CHANNEL/ stays in the checkout.** It is the
  channel working copy workflow_state.py resolves by default
  (repo-root/TimeLedger_CHANNEL when LEDGER_CHANNEL_DIR is
  unset), byte-identical to the kit defaults and re-seeded by
  the reader if absent; moving it would only recreate it.
  Lesson appends therefore keep running from clean worktrees,
  where the append guard's clean-tree requirement holds.

## 2026-11-22 — Repository visibility: both repos stay private

Date: 2026-11-22. Source: the owner's decision after the
public-repo question was put to him with the history-scan
results («مخزن خصوصی بمونه»).

- **Decision.** mojeroshd/kit-builder and mojeroshd/Studio
  remain private. The unlimited-Actions-minutes benefit of a
  public repo does not outweigh the exposure below.
- **Scan.** Both repos' full histories were scanned
  (1,420 + 1,064 commits): no committed secrets, keys or
  private-key material found (pattern scan of the local
  clones; GitHub-side-only content was not scanned).
- **The real exposure is the prereleases, not the code.**
  GitHub releases inherit repo visibility, and the
  render-inputs prereleases carry full unreleased narration
  text (data.json spoken lines); sample, thumbnail and
  caption prereleases would become public with the repos.
- **Quota is not pressing.** 127 of the included 2,000
  monthly Actions minutes used (owner's billing screenshot,
  2026-11-22), $0 billed. Revisit only if the quota actually
  binds.

## 2026-11-22 — Cold-review triage record: not stricter

Date: 2026-11-22. Source: the owner's ruling on the round-2
audit fix build's one deferred item («نباید سختگیرانه‌تر بشه»).

- The cold-review triage record keeps its current form. The
  round-2 auditor's proposal to require a per-finding
  id/verdict/evidence structure is NOT adopted: the gate's
  verdict-presence check stays as it is, and the sealed E6
  receipt is untouched. Round-2 fix item 7c is closed as
  not-to-do.

## 2026-11-23 — Correction to lesson L382's test count

Date: 2026-11-23. Source: the closing agent's own disclosure
on the L382 append (commit da04a05).

- L382's tested_remedy and evidence say "gate suites pass
  130/130". The count verified by the pre-push hook is
  **112 tests, OK**; 130 is the broader direct unittest run
  of the two test modules (scripts.test_episode_state +
  scripts.test_youtube_upload). Both runs had zero failures;
  only the attribution in L382 is wrong. The journal is
  append-only, so the correction lives here.

## 2026-11-23 — Root-fix build: pre-render funnel, template roots, render integrity, Remotion 4.0.546 (library v2.1)

Date: 2026-11-23. Source: owner approval of all six F5 items
(«هر ۶ مورد تایید», 2026-11-23), on the coordinator's list drawn
from lesson L382 and the shora #3 synthesis
(`runtime/repo-review/shora-20261122-prerender-gates.md`).

- The pre-render funnel is adopted as built: Stage A data gates
  (rendered-string deny-list audit, asset-binding audit,
  focal/face geometry, manifest plate-lead gate), Stage B
  rule-chosen probe timestamps, Stage C labelled contact sheets
  as the blocking review artifact, the full render last as
  confirmation. Gate-file changes land in separate commits with
  the five-move summary, per the P1–P6 adoption.
- Two calibration judgments are recorded with the build: the
  plate-lead allowance is 0.3 s (the design fade lead is ~0.17 s;
  E1's two adjudicated sub-second overlaps at 0.59/0.62 s exceed
  it and would now be data-normalized by construction, since the
  layout derives the window), and the KineticStatement D6
  alignment resolves toward words mode (no generic hold in
  groups mode; the static-first tail rule applies instead).
- check_render's Remocn-chart recalibration uses E1's
  adjudicated findings as the calibration set; thresholds that
  moved are named in docs/FROZEN_FORMAT_V1.md (library v2.1
  section) with their measured margins.
- The Remotion bump 4.0.534 → 4.0.546 is adopted as
  output-neutral (golden-verified 18/18 pixel-identical); the
  vendored @remotion/layout-utils is the 4.0.546 package.
- Named gaps accepted: the binding audit cannot catch a pool
  audit that itself bound a wrong-subject photo to its line
  (Stage C contact-sheet review is the designed catch); face
  geometry binds only where the pool records a face box;
  structured depicts/date pool fields are future work.

## 2026-11-23 — Early-detection layer: four pre-render defect checks (owner-approved)

The owner asked why defects keep surfacing only after the
render — "is there no way to catch them earlier, before spending
the time and tokens: photographing every frame, mathematical
methods, or other methods?" — and approved the coordinator's
4-method proposal the same day (main chat, 2026-11-23). The
build extends the شورا #3 funnel (2026-11-22) one stage earlier
on every axis; it adds checks, never template behavior:

1. **Manifest math checks** (no render): check_render.py
   section A now also fails a plate that covers text it does
   not back (the E7 court-DocPage credit under the caption
   plate), fails a plate with no identifiable content instead
   of silently skipping it, and lead-checks plates paired to
   their content by element id where geometry cannot pair
   them (the E7 NumberCard plate standing empty ~5 s before
   its count). Proof on shipped data: the E1 manifest yields
   exactly its three known residuals, unchanged; the corrected
   E7 manifest passes.
2. **Unexpected-text scan**: tools/unexpected_text_scan.py OCRs
   probe stills of non-document shots and flags every legible
   word that is neither the shot's declared on-screen text nor
   recorded in the pool asset's audit fields — a triage report,
   not a gate (period images carry legitimate text; the scan's
   job is that no visible word goes unseen). On the E7 samples
   stills it flags the "HOUSEKEEPING." running head the cold
   review later caught by eye. Measured cost: ~2–4 minutes per
   still on this VM (multi-pass tesseract; options must precede
   the input file or PSM is silently ignored — recorded in the
   lesson). It runs once per stage on probe stills and
   parallelizes per shot.
3. **Cold stills review** (stage rules D14/F8, [machine],
   owner-approved STAGE_RULES additions under F5): scene_sample
   and full_render entries dated on or after 2026-11-24 carry a
   `stills_review` record — the assembled stills pack's hash,
   the gemini-web route, a structured triage receipt, and the
   muted-probe readings — failing closed when missing or
   mismatched. The adoption date is deliberate: E7's in-flight
   scene_sample seals under D13 alone; every later entry,
   E7's full_render included, binds.
4. **Muted-viewer probe**: tools/build_stills_pack.py assembles
   the pack (all shots' stills; a shot without a still fails
   the build) and emits questions.json — for each NumberCard
   held final, MapShot completed route and chart completed
   frame, the question the reviewer answers from the picture
   alone, with the expected reading extracted from the
   manifest/shotlist. The stills cold prompt is a new fixed
   artifact in the cold-review skill, distinct from the video
   cold prompt.

## 2026-11-24 — E7 full render lands: Phase 1 library touch, font-measurement fallback finding, packager backdrop gap, stability path (شورا #4)

E7's full_render stage is sealed on the F8-fixed file
(`793b88bb…`; F7 triage: no accepted defect; F8 bound to the
rebuilt stills pack `432f53e6…`). Four records land with the
merge:

1. **Phase 1 library touch (templates.tsx / layout.mjs)** —
   KineticStatement plates are per-line: each line's plate hugs
   that line's measured width and grows with the reveal (owner
   ruling, 2026-11-23: a plate must hug in time and in space).
   CreditEl letterSpacing (0.6·s) is now recorded by the layout
   engine and used by the renderer and fitGuard (fixes credits
   clipped at their plate edge). Chart templates enter composed:
   backing, plate and element arrive together at frame 0 and the
   draw starts at min(reveal start, 0.15 s) — the
   background-flash class (owner, 2026-11-23) is closed at the
   template level; NumberCards were audited and needed no
   timing change. All 18 goldens re-rendered: 0.000% pixels
   changed. This touch ships as part of the current library
   line (v2.1); from the stability build onward, template
   changes ship only as batched releases between episodes.
2. **Font-measurement fallback finding** — the E7_32 fitGuard
   failure ("153" priced at 224.5 px against a 219 px box) was
   NOT a font-metrics error: regenerating font-metrics.json
   from the shipped @fontsource Playfair changed nothing (the
   woff2 decompresses to the measured TTF; digit advances
   identical). The failing price matches a 0.5 em-digit fallback
   serif (Liberation Serif): short strings (≤4 unique glyphs)
   can be measured against a fallback face when the webfont has
   not loaded, and the failure is chunk-position-dependent.
   Hardening (stability build): force the face load before
   measuring short strings. E7_32 itself renders correctly on
   the production route (verified, 167/167 frames).
3. **Packager gap** — package_render_inputs.py packs only
   data-named images plus grain.png, so the QuoteCard
   backdrops that sync_library.py copies into public/img
   (quote-bg-*.jpg) never reach Actions runners; a QuoteCard
   chunk 404s. Hardening (stability build): pack the synced
   backdrops. E7's affected chunk was rendered locally with
   the same tools and verified identically.
4. **Stability path (شورا #4, owner-approved 2026-11-24)** —
   recorded in full at runtime/repo-review/
   shora-20261124-stable-path.md. Adopted: machine-readable
   contracts (tested envelopes) for all 18 templates, with the
   validator rejecting out-of-envelope data in seconds and a
   recorded focal point required for photos; a generated edge
   grid rendered as stills on every library release; the
   episode still-preflight (the F8 review) moves BEFORE the
   full render; geometry checks in the validator; a
   determinism spot-check at join; template changes only as
   batched releases between episodes. STABLE = 3 consecutive
   episodes with zero template escapes, zero mid-episode
   library changes, and ≥98% first-pass chunk success. E7
   finishes on the pinned library; the stability build is the
   next release; E8 starts the qualification count.

**Library hardening list (coordinator-owned, for the stability
build)**: (a) force the font face load before measuring
≤4-unique-character strings; (b) packager packs the synced
QuoteCard backdrops; (c) render_pipeline_negative_tests
expectation mismatch (the driver fails closed via its
freshness branch; the test expects the probe branch's
message); (d) build_stills_pack.py — sheets print real spoken
lines and time windows (currently empty "SAYS:" / "0.0s-0.0s"),
questions.json reads ShareDonut title/values as the expected
reading (currently empty), probes ordered chronologically
with the held-final frame last.

## 2026-11-24 — Stability build lands as library v2.2 (شورا #4 implemented)

The شورا #4 package (DECISIONS 2026-11-24, E7 landing entry,
item 4) is built and merged. Contents: machine-readable
contracts for all 18 templates (`src/contracts.json`; the
validator rejects out-of-envelope episode data in seconds,
naming template + field + envelope); `tools/geometry_check.mjs`
(resolved-box checks without rendering — text fit, band/span
overlap, crop contains the focal at both camera ends); the
generated edge grid (`tools/run_edge_grid.py`, 64 boundary
cases from the contracts; tier 1 data/geometry, tier 2 rendered
stills; `--self-test` proves red→green); the still-preflight
moved BEFORE the full render (`tools/still_preflight.py`
writes a hash-bound preflight-record.json; the packager and
the full-mode render driver refuse data no matching record
binds); the determinism spot-check at join
(`tools/determinism_check.py`); and hardening (a)–(d) from the
E7 landing entry. All 18 goldens pixel-identical under v2.2;
limits.json changed only in the version string. Lesson L385
records how to run the v2.2 order. STAGE_RULES.md unchanged —
no gate change was needed: the stills-review record already
described a pre-render review; the tooling order now matches
it. E8 is the first episode under the v2.2 funnel and starts
the 3-episode stability qualification count.

Three build findings are recorded as decisions:

1. **Focal scope.** `focal_required` binds the photo-subject
   templates (PhotoFull, PhotoCard, NumberCard,
   KineticStatement, QuoteCard-with-asset, MapShot). The ten
   chart templates' assets are dimmed backdrops under the
   chart panel, not photo subjects; each carries a
   `focal_note` in contracts.json instead. Extending the
   requirement to chart backdrops is a one-line-per-template
   contract change if ever wanted.
2. **Width-bound fields.** For single-line fields (captions,
   map labels, card titles), the binding envelope is rendered
   width, not character count: a widest-glyph string at
   max_chars cannot fit at the minimum font size. Those grid
   cases are `expect: "reject-clean"` — the layout rejects
   them fail-closed with a fit error, never a silent overflow;
   realistic prose at the same max_chars passes. No limits
   values changed.
3. **Motion clips deferred.** شورا item 3's short low-res
   clips for motion-risky templates were NOT built: the
   scene_sample stage already renders motion samples of
   flagged segments before the full render, and the F7 video
   cold review judges motion on the finished file. The
   preflight's new work is the stills + record + refusal.
   Recorded here so the deferral is a decision, not a gap
   discovered later.

Coordinator verification at merge: the four new negative
suites and the grid self-test re-run green; the stored
render.yml needs no change (its gate step calls
render_chunks.py in --join-only mechanics mode, which the
refusal deliberately leaves usable; packaging — the gated
step — happens locally with the preflight record).

## 2026-11-24 — boxes.dev render capacity: manual checkpoint bypass adopted

The channel holds three paid boxes.dev Pro accounts
(boxes.dev account 1, boxes.dev account 2,
boxes.dev account 3; 300 box-hours/month each). The
vendor's automated project setup (`dvb agent-init run`)
stalls platform-wide at phase `remote_setup_running`, and
`devboxes create` then fails with `restore_failed` —
"Verified snapshot is unavailable for the latest project
snapshot" — reproduced identically on all three accounts;
a bug report was filed with the vendor on 2026-11-23.

Adopted route: bypass the stalled automation with the
vendor's own documented manual step. `dvb checkpoint
<project-alias>` captures the Template box snapshot; after
a short verification window (~2 minutes — an immediate
create still fails with the same error), `devboxes create`
succeeds. All three projects (boxes-render-proj,
boxes-render-proj2, boxes-render-proj3) were brought up
this way on 2026-11-24 and their boxes verified (4 vCPU /
~7 GB RAM / 100 GB disk, Node v22.23.5, ffmpeg 6.1.1,
libEGL.so.1 present); account 2's box additionally passed
a full render test on the proven E1 inputs (one 900-frame
chunk in 59.2 s at concurrency 2; two parallel chunks
frame-verified 900+900).

Standing rules for box use: files enter a box by chunked
`dvb exec --stdin` (`dvb cp` does not work from this
sandbox) with a remote sha256 check before use; renders
launch detached and are verified by decoded frame count,
never by a held connection; boxes are slept when idle
(sleeping is free, files persist). Account switching is
`dvb logout` plus a fresh `dvb setup` sign-in — the CLI
has no switch command. Boxes are overflow/parallel render
capacity beside the proven GitHub Actions route, not a
replacement — GitHub stays the main route. Lesson L386
records the route at executable granularity.

## 2026-11-24 — Library v2.3: the three E8 cold-review escapes fixed at the root; E8's stability qualification revoked

E8's first cold reviews (D13 video + D14 stills on the
samples) caught three template defect classes on the
delivered file, each frame-verified by the coordinator
against the delivered stills: (L1) the EndCard kicker
"NEXT" held as "NEX" with the T cut to a tick at the
960×540 sample scale (E8_66); (L2) a NumberCard declaring
"$64.5M" held "$65M" (E8_09); (L3) a LineChart final-point
label "95" sat inside the endpoint ring (E8_35). Every
pre-render layer (validator, layout, geometry, preflight)
had passed all three shots. Root cause, one class in three
costumes: layout and the renderer kept separate copies of
a rendering fact — the kicker's letterSpacing (layout
priced 6·s, the renderer applied a hardcoded 6 px; the
E7_47 credit fix had closed this exact hole for credits
and missed the kicker), the count formatter (integer-only
`Math.round` copies in the renderer AND in layout's
anchored check), and chart callout clearance (a fixed
10·s offset that never knew the renderer's absolute
marker/ring radii, leaving exactly zero clearance at the
final point).

Decision: fix all three in the shared library as v2.3 —
never as E8 data patches — each behind a red-first repro
(`tools/v23_negative_tests.py`: 7 expectations fail on
v2.2, all pass on v2.3). L1: layout records the priced
letterSpacing on the kicker element, the renderer reads
it back (the credit precedent); a full audit of spaced
fitted elements found the kicker was the only site where
the renderer could exceed what layout priced. L2: one
shared formatter in `src/layout.mjs`, decimals derived
from the declared text, used by both renderer count paths
and layout's anchored check, with layout failing closed
when a count's held string would differ from the declared
text. L3: edge-aware callout placement clearing the drawn
disc (r=10 endpoint ring / r=5.5 markers) by 4 px inside
the plot, failing closed when nothing fits. The edge grid
gains the three escaped shapes (decimal-count,
decimal-anchored, extreme-ends; 64 → 67 cases, tier 1
67/67). Goldens: 17/18 pixel-identical under v2.3;
G-LineChart alone regenerated (0.082% of pixels — its
callouts moved). STAGE_RULES.md and episode_state.py
untouched; no gate semantics change.

Consequence for the stable tag (شورا #4 definition,
2026-11-24): an escape revokes the qualification count.
E8 was qualification episode 1 of 3 under v2.2; it no
longer counts. The count restarts from the next episode
produced under v2.3. E8 itself finishes on v2.3 (the
scene fix round re-renders its samples on the new library
and the cold reviews re-run, per the D13/F7 rule that a
re-render invalidates the review). Lesson L388 records
the class: one source per rendering fact — recorded on
the element, or shared by import — never two copies.

## 2026-11-24 — Asset-mix gate (D15)

The owner, watching the finished E7/E8, caught what no gate
measured: the newspaper page had become the episode's default
wallpaper. Measured on E8's sealed data (shotlist + pool,
docs/ledger/task/e8-panic-1792/): 45 of 66 shots / 66.5% of
runtime were text pages (44 of them newspaper), used mostly
as FLAT BACKING under statements, cards and charts; only 1
shot was a true DocPage subject treatment; text-page flat
backing alone was 64.7% of runtime; non-text imagery was
24.2% (7 portraits, 6 place engravings, 2 maps) and
graphics-only 9.3%. No layer counted the mix, so a scene plan
could pass every gate while one asset class wallpapered the
episode.

Decision: the mix is measured and capped. A new shared
module, tools/asset_mix.py, computes the mix from shotlist +
pool data — buckets TEXT_PAGES_SUBJECT, TEXT_PAGES_FLAT,
PEOPLE, MAPS, OBJECTS_PLACES, GRAPHICS_ONLY, by shot count
and runtime — and still_preflight.py embeds it in the
preflight record as the asset_mix section. The cap is a
machine rule, D15 in docs/STAGE_RULES.md: text-page flat
backing at or under 40% of runtime for governed
scene_sample entries (first seal on/after 2026-11-24),
read by episode_state from the bound preflight record the
same way D6 reads window_gates.text_hold; a missing binding
or mix is BLOCKED. A DocPage subject treatment is not flat
backing and does not count against the cap. The only
exception is a row of the exceptions register waiving D15
for that episode — the era-bound story path (a story set
before photography may legitimately lean on print), validated
exactly as the existing 'waived' attestation path validates
its rows.

E8 itself is unchanged: the rule is prospective, E8's seal
is never re-opened by it, and E8's mix stands as the evidence
the rule was built from. The classifier reproduces the
owner's measurement on the sealed data exactly (flat 64.7%,
total text 66.5%, graphics-only 9.3%, subject 1 shot), pinned
by tools/asset_mix_negative_tests.py and the D15Machine suite
in scripts/test_episode_state.py, including the regression
pair that carries E8's real mix on a governed entry: it fails
unwaivered and passes with a register row.

## 2026-11-24 — DocPage camera variety: the push-in-only rule is amended (owner)

Watching E7 and E8, the owner ruled: every newspaper/document
page whose text appears only zooms in and out; the eye tires;
several document shots in a row repeat the same move. His
direction: pans left/right/up/down, or any better idea; fix at
the root for future episodes. E7 and E8 themselves are NOT
changed.

This amends the settled 2026-11-21 DocPage rule (push-in only:
end zoom 1.5–2.0 to the document's centre, starts readable,
holds at final size for the spoken lines' reading time). The
push-in keeps all of its rules and stays one option. The
library now carries five camera moves, declared per shot in
`props.camera_move` (absent = push-in): push-in, pull-out
(start framed on the first highlighted region, pull back to
the readable full view, then hold), pan-h, pan-v, and pan-zoom.
Every move is motivated by the highlight path: the framing
follows the region whose lines are being spoken, the opening
framing is readable, and the final framing holds for the last
lines' reading time; all moves reuse the land-and-hold window,
pans refuse a travel under the limits floor
(`docpage_pan_min_travel_frac`), and a pull-out refuses a full
view that fails the end floors. Assignment guidance by
document geometry is recorded in contracts.json and
docs/FROZEN_FORMAT_V1.md: tall page → pan-v; wide/multi-column
→ pan-h; one key region → push-in; dense full page → pull-out.

The validator fails two ADJACENT DocPage shots that declare
the same camera move (an undeclared move is a push-in), so
back-to-back sameness is unrepresentable; regression pair in
tools/fixbuild_adjacency_negative_tests.py (3 must-fail,
3 must-pass). One golden per move type ships with library
v2.4. Implementation: post-E8 fix build, workstream A2 +
the coordinator's adjacency commit; شورا record and build
entry below.

## 2026-11-24 — Corrections to earlier entries (as-run truth)

The audit rounds (4–7, 2026-11-24) found DECISIONS phrasings
that outrun what the tooling actually does. DECISIONS is
append-only, so the corrections stand here, not as edits:

- **Test counts (R5-#22/#24/#25 + R7-F6).** Earlier entries
  cite fixed test counts (112, 130) as if they were constants.
  They are not: counts move with every added test and are
  evidence only as-run, with the command and the date. The
  pre-push pair (scripts.test_episode_state +
  scripts.test_youtube_upload) ran 123 tests on 2026-11-24
  before this build and 197 at this build's integration;
  future entries cite as-run counts or none.
- **Edge grid tier 2 (R5-#22).** Tier 2 (one rendered still
  per pass-case) is OPT-IN (`--host`), not part of the
  standard grid run; entries implying it runs by default are
  corrected: tier 1 (validator + layout + geometry per case)
  is the release command.
- **Muted-probe readings (R5-#24).** The stills pack's
  expected muted-probe readings are PER-TEMPLATE in status
  (each template declares what its probe must show), not a
  single global expectation.
- **"Failing closed" scope (R5-#25).** Where entries say the
  F7/F8 media binding "fails closed", the accurate scope is:
  the gate fails closed on ABSENCE and on HASH MISMATCH of
  locally present bytes. A cold_review/stills_review media
  hash whose bytes live only in a Studio release
  (byte_source: "in-release") has no verification path in
  the gate — the uploader's binding of the uploaded file to
  the sealed full_render SHA is the publication boundary
  that covers those bytes. This build's episode_state now
  states that boundary in code (byte_source verified only
  when local/present) instead of implying more.
- **Focal scope (R6-F14).** The v2.2 entry's focal-scope
  sentence lists MapShot among the focal-bound templates.
  That is wrong: MapShot is NOT focal-bound and carries no
  focal_note — its geometry binds through the recorded path
  (this build: path points bounded by the contract margin,
  geometry resolved from the real path bbox). The focal list
  is PhotoFull, PhotoCard, NumberCard, KineticStatement,
  QuoteCard-with-asset.
- **The four v2.2 negative suites (R6-F17), named:** the
  stability build's "four new negative suites" are
  tools/contracts_negative_tests.py,
  tools/geometry_negative_tests.py,
  tools/edge_grid_negative_tests.py and
  tools/preflight_negative_tests.py.
- **Golden registry freshness (R6-F18-pin).** goldens.json's
  kit_commit is refreshed at every golden regeneration;
  library v2.4's regeneration (this build) does so.
- **boxes.dev account naming.** The 2026-11-24 boxes.dev
  entry names the three Pro accounts by email. Henceforth
  entries name them by label only — account 1, account 2,
  account 3 (in the order that entry lists them). History
  is not rewritten; the convention is forward-looking.

## 2026-11-24 — Post-E8 fix build (library v2.4): the consolidated audit fix list lands whole

Decided by شورا (2026-11-24) on the consolidated list from
audit rounds 4–7 (33 items: 22 tooling/wiring + 11
gate-semantics), with the E8 plate-timing root fix added.
شورا record: runtime/repo-review/shora-20261124-audit-fixes.md
(coordinator's proposal, the three council answers, the
binding synthesis of 12 decisions, the plate addendum).
Council chats: Gemini web
https://gemini.google.com/app/41402e2026633a98 · ChatGPT web
https://chatgpt.com/c/6b05c0ac-5b88-83ea-8798-184d6131d268 ·
Duck.ai (Opus 5.5)
https://duck.ai/?chatID=58d0a069-0616-4e1a-bb14-9031b357cf7c.
The build landed whole on branch task/post-e8-fix-build;
E9's scene stage does not start until this build and its
acceptance test pass (synthesis decision 1), and the gates
and templates then freeze for the stability count, which
starts at E9 under v2.4.

What landed, by synthesis decision: word-sync wired into
still_preflight as a fail-closed layer with the limits.json
tolerances, plus the window gates (plate lead per element,
text hold, band draw, count window, first reveal) as a
second new layer, stills provenance over the whole pack and
a record self-hash (decision 1 + plate trilogy part 3);
determinism_check rebuilt on frame-number extraction with
edit lists applied and key-frame probing (decision 6b);
the ADJUDICATED outcome model — six states
(PASS/FAIL/ADJUDICATED/NOT_APPLICABLE/BLOCKED/ERROR),
adjudications pre-registered and bound to check id +
artifact hash + episode, the join decoupled so segments are
preserved and failures surface in the run record (decision
2); date governance keyed to the FIRST-seal time with the
24-hour backfill/register rule and git cross-check,
grandfathering explicit (decision 3); one shared number
formatter + worst-case-string fit against the plate box
(decision 4); the face-box mandate scoped to detectable-face
photo subjects with a verified face_none at pool audit, and
focal-within-face geometry (decision 5); rendered=measured
chart binding (value↔valueText); evidence-label schemas for
the roles that carry one; D6 re-tagged [machine] and made
real through the preflight binding; the na restriction with
its non-exemptible list in STAGE_RULES (X1–X6, P1–P7) and
register rows for conditional na; V1 bound to the TTS
journal with completeness validated; the uploader's QC
semantics (AND + content validation, deliverable binding,
absent rights_status refuses); path-points bounded by the
contract margin after a survey of all stored data (315
points, 0 out-of-square; margin 0.0 declared); the
architecture option deferred, its drift test a required CI
check, and the ledger policing itself in CI (decisions
7–10). The plate trilogy: per-element plates in the
library, per-element lead in check_render section A and in
the preflight window gates. Plus the two owner workstreams
recorded in their own entries above (DocPage camera
variety; the D15 asset-mix gate).

Coordinator rulings made at integration (each in its commit
message with the five-move summary where a gate moved):
the worst-case fit target is the element's PLATE box (spill
into the plate's own padding is the padding's job; spill
past the plate is the defect — the edge grid's value-max
case now expects rejection); a QC verdict of FAIL refuses
the upload (INCOMPLETE stays non-blocking per recorded
practice); determinism FAIL at the join is recorded loudly
in gate_outcomes but does not block (R4-C names it a
spot-check; the 0.5% threshold is unchanged — on E8 the
frame-accurate checker still reports textured shots above
it, bake grain being the measured cause — while BLOCKED
and ERROR still block); verify_stage honours the same
byte_source in-release boundary the recursive re-hash
already applied (absent + byte_source verifies on rules;
absent without, or present-but-changed, fails); the plate
full-opacity frame is frames.from + 5 in BOTH plate gates
(the renderer's interpolation), so both report identical
leads; the join's outcome parser expands check_render's
real outcomes shape (the two workstreams' formats were
reconciled on the consumer side, proven against the real
E8 outcomes file).

Acceptance test (synthesis decision 6 + addendum), executed
on E8's real records against the merged build: (a) the new
face/focal checks fail the pre-fix E8_11 pattern — 6 mandate
violations on the pre-fix pool, E8_11 named; the sealed
record passes with the measured face box; (b) the repaired
determinism checker agrees with the frame-accurate table on
66/66 E8 shots within 0.001% (clean shots 0.000–0.047%);
(c) the E8_52 map line, pre-registered in an adjudications
file bound to the master SHA
350b017c9a9e75faa0b3b711ef49893e259bf570c59c95511697a30e84798248,
reports ADJUDICATED (section I) and does not fail the run —
the run's only FAIL is section A's new E8_09 catch, the
intended one; (d) E8_09's sealed manifest FAILS the repaired
preflight plate-lead gate (raw lead 3.767 s; 1 violation of
111 pairs) while every other E8 plate passes, and all other
window gates pass. Test counts as-run at integration: the
pre-push pair 199 tests OK; library negative suites,
window-gates, preflight, determinism, geometry, asset-mix,
adjacency (6/6), pipeline (28) and outcome (9/9) suites
PASS; edge grid 69/69; the CI ledger self-check runs 49
checks with exactly one failure — E5's sealed text_lock,
a TRUE X5 positive on a record that is never rewritten,
named in the CI step itself. One suite does not run in
this environment: text_scan_negative_tests.py needs a
tesseract binary that neither this VM nor CI provides
(pre-existing; the tool is untouched by this build).

Baseline: docs/ledger/stability-baseline-20261124.json
freezes the versions this build leaves behind — library
v2.4, the gate and validator commits, the rule inventory,
and the known exceptions (register rows W1–W3, the E8_52
adjudication pattern, the E5 named defect). Lessons
L389–L391 record the plate-timing class, the worst-case
fit, and the determinism extraction method.

## 2026-11-24 — Library v2.5: the E9 escape fix build; stability count restarts at E10

Decided by شورا (2026-11-24) after Episode 9's scene build
hit two v2.4 library defects that blocked the scene_sample
seal. شورا record:
runtime/repo-review/shora-20261124-v25-fix.md (coordinator's
proposal, unanimous council, binding synthesis of 6 points).
The build landed on branch task/v25-fix in three commits
(A: auditor, B: measurement, C: render check) plus this
release record. E9 itself is rebuilt on v2.5 by a separate
task (synthesis point 5, not part of this build).

What landed:

- **A — word_sync_audit pairing.** One expansion shared by
  the display and ASR sides (digit tokens pair with spoken
  forms), glued ASR atoms split on whitespace with evenly
  divided spans before pairing, spelling variants accepted
  ONLY via the episode's voice-stage adjudication record
  (hash-bound at preflight; unrecorded variants still fail),
  and the CLI accepts list-shaped ASR files. E9's 94
  false-fails clear with the record and nothing else changes;
  E1/E6/E7/E8 back-tests are byte-identical, known-bads
  still caught. tools/word_sync_negative_tests.py (14).
- **B — text measurement root fix.** The production font
  files (@fontsource 5.3.0 woff2) are vendored under
  assets/fonts/, SHA-256-pinned in src/fonts.json, and
  measured by tools/measure_fonts.py (hash-verified,
  conflict-refusing) — layout no longer prices the normal
  EB Garamond face with the italic cut's metrics. fitGuard
  probes each element with its own glyphs, never caches a
  failed measurement, deadband 0.5 px; single-line text
  renders nowrap. Proven in the real host at 1920×1080:
  both clipped E9 labels and stress labels (69 chars with
  apostrophes, currency, quotes, dashes) render in full,
  and a deliberately under-measured metric (×0.8) makes
  fitGuard kill the render with FIT FAIL on the exact label
  whose glyphs the old fixed probe lacked. Recorded
  calibration limit: fitText's deadband absorbs ~1%
  overflows at label sizes — fitGuard is the gross-error
  backstop, not the small-overflow catch.
- **C — check_render section J.** Rendered-ink completeness
  for single-line text elements, bearing-corrected from the
  vendored glyphs' ink bounds, fail-closed at
  gates.text_completeness_min_span_frac (0.88). On E9's
  original v2.4 renders it fails on exactly the two clipped
  labels; its first calibration false positive (E9_26's
  "11", wide-bearing digits) was frame-verified and fixed
  by the bearing correction, not by loosening the gate.
- **D — version 2.4 → 2.5** (src/limits.json, this entry,
  docs/FROZEN_FORMAT_V1.md v2.5 section, goldens registry:
  20 of 22 re-registered with diffs reported there; the
  EndCard/QuoteCard controls are byte-identical).

**Stability transition.** The v2.4 stability count closes
with ZERO counted episodes: E9, its first candidate, was
blocked by library defects before its scene seal, so no
episode ever counted under v2.4. Under this build E9
rebuilds and ships UNCOUNTED, and the stability count
restarts at E10 under library v2.5, on the same definition
(3 consecutive episodes, zero template escapes, zero
mid-episode library changes). Record:
docs/ledger/stability-baseline-v25-20261124.json; the v2.4
baseline file stands as history.

## 2026-11-24 — Library v2.6: the red-team fix build; stability count restarts at E10

The external red-team program's first harvest (two reports,
six findings) was verified finding by finding against v2.5 —
all six confirmed by independent code trace reproducing the
reports' outputs line-for-line (verification log:
runtime/red-team/verify-20261124/verification-log.md) — and
fixed in one build, one commit per finding, each red-team
fixture landing as a regression test. No template, src,
asset or golden change: the build is tools/ and scripts/
only, and all 22 goldens stand unmoved.

- **A1/A2 — word_sync_audit.** Number spelling covers the
  full realistic range (the ≥10000 raw-digit return
  false-failed "$12,500" and desynced the cursor); the
  apostrophe is significant for token identity ("We'll" no
  longer pairs with "Well", "it's" with "its"). One E9
  consequence, recorded for the E9 re-run (NOT fixed in this
  build — E9's packet is untouched): E9's voice-stage
  adjudication record stores the Connally possessive pair
  apostrophe-free ("connallys"/"connollys"); under v2.6 the
  audit of E9 with its record yields exactly one violation
  (E9_49, "Connally's" vs ASR "connolly's") where v2.5
  yielded zero. The record entry must be corrected to name
  the true pair when E9's gates re-run under v2.6. The code
  does not grandfather the old spelling.
- **A3 — window_gates text_hold.** Binding is by element
  identity (layout textWindow call sites), falling back to
  the strictest matching window — never the first text
  match.
- **A4 — check_render plate-lead.** Per-element lead over
  the union of contained and id-paired kids, window_gates'
  pairing rule; the two tools cannot disagree on the same
  input (proven on the fixture, E8's sealed manifest and
  E9's manifest).
- **B1 — caption floor, with a recorded calibration
  deviation.** validate_srt gains duration ≥ max(1.2 s,
  words ÷ rate) per cue. The build brief specified D6's
  2.5 words/s; measured evidence overrules the literal
  number: the delivered corpus (303 cues across E7/E8/E9)
  runs at the narration's own pace (median 2.73 wps, max
  5.36), and 2.5 would fail the majority of two sealed
  episodes' cues, contradicting the brief's own regression
  requirement. The rate is 6.0 wps (≈2.2× the fastest
  delivered cue); the 1.2 s floor is D6's min_hold_s
  verbatim; the 333 ms tolerance convention applies. The
  red-team fixture (one 100 ms cue) fails; E7/E8/E9 SRTs
  all pass. If a future episode's captions legitimately run
  faster than 6 wps, this constant — not the gate — is
  what gets revisited, with corpus evidence.
- **B2 — adjudications are proven, not asserted.** The
  mechanism reuses the repo's own seal pattern
  (episode_state._git_seal_errors): register tracked and
  clean as run; entry's introducing commit agreeing with
  recorded_on under the seal convention; entry commit not
  postdating the artifact's own entry into history (same
  commit allowed — the legitimate ride-along). The red
  team's fabrication sequence fails closed in both the
  uncommitted and the committed variant. E9 verdict:
  ADJ-E9-D11 / ADJ-E9-D40 VALIDATE (register and scene
  record committed together at 454bace on 2026-11-24, both
  segment hashes cited by the scene record in that commit)
  — no grandfathering was needed or applied. KNOWN
  RESIDUAL, accepted and recorded rather than papered
  over: a fabricator who re-commits the artifact itself
  together with a fabricated register in ONE commit is
  indistinguishable from the legitimate ride-along under
  this mechanism alone; doing so rewrites a sealed
  packet's committed history, which the episode-state hash
  chain (artifact + triage + state bound at seal) detects
  independently. The check is therefore one layer, not the
  only layer, and is documented as such.

**Stability transition.** The v2.5 stability count closes
with ZERO counted episodes: v2.5 landed the same day it was
built and no episode completed a counted run under it (E9,
its candidate, rebuilds uncounted). E9 ships UNCOUNTED on
v2.6 (its gates re-run under v2.6 in the separate E9 task,
including the A2 record correction above), and the
stability count restarts at E10 under library v2.6, on the
same definition (3 consecutive episodes, zero template
escapes, zero mid-episode library changes). Record:
docs/ledger/stability-baseline-v26-20261124.json; the v2.5
and v2.4 baseline files stand as history.

### Addendum (same day) — v2.6 scope additions: red-team harvests 2–4

Three more reports landed while the build was open (F1–F3,
C4, G1–G7; verification logs runtime/red-team/verify2/3/
4-20261124, every item confirmed by execution) and were
folded into this build as separate commits rather than a
v2.6.1, because the branch had not merged. The full
per-finding record is in docs/FROZEN_FORMAT_V1.md's v2.6
additions section. Decisions worth naming here:

- **C3 not changed, deliberately.** The workflow audit
  confirmed _git_seal_errors skips silently when a seal is
  absent from git history. Making the skip "visible" would
  require a warnings channel the verify API does not have
  (its contract returns blocking errors), and the skip
  paths are documented design: the gate also runs on
  exported packets with no .git and on records not yet
  committed, where there is no git clock to check against.
  Bolting prints onto a cached library call would change
  CLI output the suite asserts. Left as is; the trust-model
  items around it (attestation provenance, na scoping,
  cross-episode reuse) go to شورا as a design question
  before E10, per the audit's own framing — and the
  cold-review triage schema is NOT tightened (owner
  ruling, 2026-11-22).
- **G7 — the E8 retro-break is recorded, not repaired.**
  Root cause (evidence in the G7 commit): the v2.5 metrics
  correction itself. The credit-avoidance caption zone and
  the fit check are byte-identical at the v2.2 bump; under
  true metrics E8_47's credit re-measures +31.64 px wider
  and its caption no longer fits the zone it legitimately
  shrinks. Consequences, stated plainly: **the sealed E8
  shotlist cannot rebuild its manifest under v2.5+** —
  one shot of one sealed episode. Sealed E8 stands exactly
  as published (manifest, video, seals untouched); the
  builder stays fail-closed for all data, with NO legacy
  tolerance; any future E8 re-render would first shorten
  that credit or caption as a data fix under the then-
  current rules. The v2.5 acceptance's back-test claims
  were auditor runs and manifest re-measurements, never
  rebuilds, so no claim is corrected — but from this
  build on, "back-tested" must name WHICH tool ran.
- **B1's calibration and F3's thresholds are data, not
  doctrine.** Both were set by measuring the delivered
  corpus (303 caption cues; 22 golden pairs) and are
  recorded with their evidence next to the constants; if
  legitimate future data outruns them, the constants are
  revisited with new corpus evidence, never loosened ad
  hoc for a single episode.

## 2026-11-25 — Cold-review routes: AI Studio fallback authorized; Qwen added for short clips; Kimi dropped (owner)

- **Gemini routes (owner, 2026-11-25):** «مسیر جمینای رو هم از طریق وب و هم از طریق api میتونی انجام بدی. اگر نشد میتونیم از مسیر aistudio اقدام کنیم.» — when the Gemini API route fails on the provider's side (as it has since E9's scene stage: HTTP 503 on all four keys, zero requests consumed), the same Gemini review runs through **Google AI Studio** (aistudio.google.com, same Google account as the web route), recorded in stage records as `gemini-aistudio`, distinct from `gemini-api`. The web route remains the primary hear+see route.
- **Qwen added as route 4** after live qualification (lesson L401): chat.qwen.ai, model Qwen3.5-Omni-Plus, sound + vision on short clips only — the product's upload path rejects a full episode file (~31 MB failed five times; a 90-second 1.8 MB clip passed). Owner authorized the account on the ML.ai login account and an audio-only submission where video upload fails («اگر فقط فایل صوتی کارمون رو راه میندازه میتونی فقط صدا رو براشون ارسال کنی»).
- **Kimi dropped (owner, 2026-11-25):** «کیمی رو بی خیال شو» — no email sign-up exists (WeChat QR / phone / SSO only); the owner withdrew the route after an SMS code had been sent to his number but before it was used. No Kimi account was created.
- **File slicing adopted for focused re-reviews** (lesson L402): Google's 2026-11-23 file-slicing controls (time offsets + content layers in the API and AI Studio) are the standard shape for changed-window re-reviews once wired into `scripts/gemini_qc.py`; first full reviews stay whole-file and cold.

## 2026-11-25 — Group F decided: the cue-less final EndCard exemption is ADOPTED (v2.7 build)

- **Decision: ADOPT** the validator amendment first made on the E9 branch (commit bf71f1c) into the library: a shot with no cues is valid ONLY when it is an EndCard in the final position of the shotlist. The E9 fix batch restructured the ending so the last four narration sentences play over narrated shots and the EndCard itself is silent; without the exemption that ending is unrepresentable — the validator would force either narration over a static card (the defect the owner caught) or a cue pinned to a card that says nothing.
- **Evidence:** with the exemption ported to main, E9's shipped shotlist validates; two targeted mutations still FAIL — a cue-less shot mid-timeline, and a cue-less EndCard that is not in the last position. The exemption is one named shape in the validator, not a class: any other cue-less shot remains a violation.
- **Scope:** the exemption covers cue coverage only. The EndCard's own contract checks (text, hold, geometry) are unchanged, and the cold-review triage schema is untouched (owner ruling).

## 2026-11-25 — The trust model (شورا decision; built as v2.7 Group H)

- **Decision (شورا synthesis, 2026-11-25; the coordinator's proposal plus the Gemini, ChatGPT and Duck.ai/Opus replies, all answering all three questions):** the gates' trust problem is answered with re-derivation first and receipts second. Cheap deterministic checks are RECOMPUTED at seal time and their stored results are not evidence. Receipts cover only what cannot be re-run, and bind the executed tool files, the resolved gate config and the git state; sealing from a dirty tree is refused, and a receipt whose code, config or inputs no longer match the disk is stale and fails the seal. The required-gate manifest lives in code, never in the records being validated. Negative fixtures leave the per-seal path and run on gate code/config changes, with positive fixtures and one production-path tamper case. Hand-written corrections become loud overrides: append-only, bound to episode + artifact hashes, listed in the seal diff, tracked across episodes — and an override can never manufacture execution proof or flip a failed mandatory check. Applicability is derived from data where possible; BLOCKED is a distinct status from FAIL and from na. Every governed seal carries a human-readable seal diff.
- **What the council corrected in the proposal (recorded plainly):** executed negative tests inside every seal were overbuilt (all three replies, independently); receipts were demoted from the center to the non-recomputable set; config/threshold drift was ranked the likeliest drift form and made first-class.
- **As built (v2.7 Group H + C-RT04):** `episode_state.D6_GATE_MANIFEST`; still_preflight 2.7 writes the receipt; governed preflight records are tied to their inputs by hash (packet files found BY hash), self-hash verified, all four window-gate sections required; receipt-bearing records are re-derived at seal; legacy records verify at the binding level so sealed episodes are not retro-failed; the override command is `scripts/episode_state.py override`, with the kit override ledger at `docs/ledger/override-ledger.jsonl`. Fixtures: `scripts/test_trust_model.py` (12 cases). The harvest-6 forged preflight records fail under the new code; E9's sealed record validates.
- **Non-goals (unchanged):** no change to the cold-review triage schema (owner ruling); no signing keys or external attestation.

## 2026-11-25 — Era discrimination for the binding-level path (v2.7 fix round 1, harvest-7 N1 residual)

- **Decision:** the pre-receipt (binding-level) verification path in `episode_state._d6_trust_errors` applies ONLY to records whose own era markers predate the receipt era. The marker is the preflight record's writer version stamp: the receipt-era writer (still_preflight >= 2.7) always emits a receipt, so a record stamped >= 2.7 that carries no receipt is **BLOCKED** — never downgraded to stored-verdict acceptance. A BLOCKED item remains excusable by a loud override under the standing H6 rules (an override cannot flip a FAIL; a missing receipt on a current record is an evidence gap, not a proven forgery, so BLOCKED — not FAIL — is the honest status).
- **Why not the alternatives:** keying on absence-of-receipt (the v2.7 as-built behaviour) lets strip + re-seal downgrade a current record, because the self-hash is recomputable by whoever edits the record. Keying on the entry's seal date does not discriminate — legacy and current records are sealed on the same days (the trust-model fixtures date both 2026-11-25, and E9's genuinely legacy record was sealed the day the receipt writer shipped). The writer version stamp is written by the producing tool at creation, is present in every real record (E9's sealed record: "2.2"; the current writer: "2.7"), and a record with an absent or unparseable stamp still faces every binding-level check — it simply cannot be PROVEN current-era, so it is not refused on era grounds.
- **Version-stamp scope:** the stamp versions the preflight record FORMAT, not the library. It was "2.2" from the stability build until the receipt changed the format in v2.7 ("2.7"). Library v2.8 does not change the record format, so the stamp stays "2.7" and the era threshold stays >= 2.7. A future format change bumps the stamp with the change, and the threshold is revisited in the same commit.
- **Evidence:** harvest-7 ML.ai verify log (runtime/red-team/harvest7-mlai/verify-log.md, N1); fixture `scripts/test_trust_model.py` case 9 (a current receipt-bearing fixture record, receipt removed, self-hash recomputed: silently accepted pre-fix, BLOCKED post-fix, override-excusable); case 2 unchanged (legacy bound record passes at binding level); back-test — E9's sealed scene_sample entry validates clean under the fixed code.

## 2026-11-25 — Fix round 2 (library v2.9): band coordinates, per-reason excusal, register identity, D15 re-derivation, absolute binding threshold, proof wiring

- **Band coordinates follow the layout's convention (audit-5 B-F3).** When `props.crop` is set, band (and focus) coordinates are read in the crop view's coordinates — that is what `src/layout.mjs` renders (iteration -04 note) and what the data must mean. The validator converts the band into full-image space via the crop before comparing it to the measured text block. Any fixture or record authored in the old full-image-next-to-a-crop shape is wrong data, not an alternative convention: the one repo fixture found in that shape (fixbuild_adjacency) was corrected, not accommodated.
- **Loud overrides excuse named reasons only (audit-3 #4, audit-4 F7; amends the H6 application, not its principle).** Every BLOCKED item in the D6 trust check carries a reason key (inputs, gate_sections, receipt_stripped, dirty_tree, stale_tool, stale_config, layers, exit_status, rederive_failed). An override row excuses only the keys listed in its `excuses` field; a row without `excuses` excuses nothing. The v2.7 wholesale clearance let one override for a missing input also erase a dirty-tree and a stale-receipt BLOCKED. Overrides remain append-only, hash-bound, printed by check/verify, and can never flip a FAIL. Re-derivation at seal time now runs whether or not the receipt path is BLOCKED, so the would-be FAIL is always computed and visible.
- **The exceptions register's identity is part of the seal (audit-5 C-F7).** `EPISODE_STATE_EXCEPTIONS_REGISTER` is honoured only together with the test sentinel `EPISODE_STATE_TEST_SENTINEL` (the suites' fixture registers); production seals always read the repo register. Every seal diff records the register path and its SHA-256, so which register governed a seal is a fact of the record, not of the caller's environment.
- **D15 is re-derived, like D6 (audit-2 F2/F3).** The stored `asset_mix.text_flat_pct` is not evidence: the seal resolves the record's bound shotlist + pool by hash in the packet, recomputes the mix, and judges the cap on the derived value; unresolvable inputs are BLOCKED, a disagreement is a FAIL. `asset_mix.py` and `narration_assembly.py` join the receipt's tool manifest.
- **The asset-binding threshold is absolute (audit-5 D-4).** Two shared content words, for every episode line — the v2.7 `min(2, content words)` relaxation let a one-word line bind on its only word and a zero-word line bind on nothing. The relaxation survives only for pools the record itself marks `"synthetic": true` (the edge grid's generated pages). Consequence recorded in the v2.9 baseline: E8_49 ("Who profited?") now fails binding on sealed E8 data, joining E8_31; sealed E8 stands as published.
- **Proof wiring does not retro-fail sealed entries (audit-3 #12).** `proof_narration` is a machine check at text_lock for entries whose applicability date is >= 2026-11-26 (`PROOF_FROM`). Entries sealed before the wiring existed keep the attestation-level path — the same grandfathering bargain as the trust model's legacy level. From E10 on, every text_lock is proofed by machine.

## 2026-11-25 — Fix round 3 (library v2.10): face-overlap gate, quotes at text lock, samples record kind

- **Face detection is YuNet, local and offline (item B, owner-ordered after the E9_32 QC catch).** The detector is OpenCV Zoo's `face_detection_yunet_2023mar` (Apache-2.0), vendored into the toolchain assets (sha256 8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4) and run by `tools/face_overlap.py` at stills/preflight time over the placed key stills. Why YuNet: the Haar cascades detect NOTHING on the E9_32 frame (grainy B&W), while YuNet finds the face at 0.64 confidence; it needs no network, no account and no GPU. The rule: a subject face (score >= 0.5, box width >= 5% of frame) fails the preflight when the union of the shot's plate boxes covers >= 15% of it. Depictions on objects (coins, seals, statues, engravings) are adjudicated, never hard-failed and never silently passed: an episode-level adjudication file (rows {shot_id, kind: "depiction", face box, note}) is hash-bound into the preflight record, and a row of any other kind adjudicates nothing. A detector that cannot run fails the preflight closed. Seal wiring is era-keyed on the preflight record's writer stamp (>= 2.10), exactly like the receipt era, so pre-2.10 records verify as before; `face_overlap.py` is deliberately kept out of the flat receipt-tools manifest, whose loop runs for every receipt-era record.
- **Planned quotes are declared and checked at text lock (item D1, lab F-QUOTE-1).** The fidelity model is unchanged — a QuoteCard's text binds to the locked narration (validator A3), so a verbatim source quote the narration never speaks has no QuoteCard path. What was missing was early detection: the lab's three designed QuoteCards failed A3 only at scene stage, after text_lock and voice were sealed. The "planned quotes" input therefore lives in the text_lock evidence binding: a `quotes_plan` file (JSON list of {text, source}), hash-bound like every evidence file (the proof_allowlist pattern). Checklist rule X7 (attestation, na never valid, binds text locks from 2026-11-26) is the forcing function — the author must declare the plan or declare the stage done without one — and `_quote_plan_errors` is its mechanical half: a bound plan's every quote must align as a contiguous passage of the bound narration under A3's own alignment and must not drop its sentence's negation; a bound-but-malformed plan fails closed.
- **Samples packages carry their own record kind (item D11, lab F-PIPE-1).** A samples package is built from a proxy shotlist before any stills exist, so no preflight record can exist for it; the Actions join's blanket demand for `gates/preflight-record.json` made the samples stage impossible through Actions (E8/E9 used local joins silently). The packager's `--samples` mode writes `gates/samples-record.json` ({kind: "samples-package", + the packaged files' hashes}) — a different name and kind, so it can never be mistaken for a preflight record — and the workflow accepts either record, passing `--preflight-record` to the join only when one is present. The full-render gate is unchanged: a shotlist package without `--samples` still refuses to exist without its preflight record.
- **The preflight record format bumps to "2.10".** The 2.10 writer adds the face-overlap layer, the `face_check` section, the face-adjudications binding, and `manifest_540p_sha256` (item D3: layout feasibility is resolution-dependent, so the layout gate now also runs at 960x540 — the lab's S14 passed 1080p and threw at 540p). Per the version-stamp scope rule recorded in the v2.9 round, a format change bumps the stamp with the change; the face-era threshold is >= 2.10.

## 2026-11-26 — Singleton 43 (library v2.11, Batch 10): the upload and the visibility change are two acts

- **This entry supersedes the one-act form of the 2026-11-19 upload decision** (recorded above in its original form; history is not rewritten). Upload and publication are now separate acts with separate gates, because the one-act shape forced Episode 10's viewing upload through an interim side driver: the tool demanded a caller-asserted `--approved` flag on the upload itself, carried `publishAt` inside the insert body, and offered no visibility-change call at all.
- **The upload is a viewing upload.** `youtube_upload.py upload` takes no approval input (argparse refuses `--approved`/`--state`/`--publish-at`), and the insert body carries no visibility parameter: `build_video_body` has no `publish_at` parameter, privacy is forced `private` in the call, and `assert_private()` refuses a body carrying `publishAt` before any request. The emitted upload record states `purpose: "viewing"`, `approved: false` on its face — viewing is not Gate-5 approval.
- **Publication is the separate `set-visibility` act.** It runs only after `verify_state_record` verifies the sealed final_package record and the file's SHA-256 equals the sealed full_render entry (Batch 2's seal model, reused unchanged); a missing record or a hash mismatch refuses with zero update calls. The one `videos.update` construction emits exactly two shapes — publish-now, or scheduled with privacyStatus still private — and prints a visibility record binding the video sha, the final_package sha, and the exact status sent.
- **The interim driver is retired.** `runtime/e10/viewing-upload.py` is a tombstone containing no upload contract (original sha256 4b9d2dd3…53e, recorded in the Batch 10 ledger); its flow lives in the tool's `upload` command. First production `set-visibility` run: Episode 11, Gate 5.

## 2026-11-27 — Niche and style changes: the owner's hand stays open, and the record of how

- The owner asked whether the system being built leaves his hand open for a big later change — a different content niche, a wholly different presentation style (his example: all motion graphics and animated SVG) — and recorded his worry that the first agent promised the same on day one ("build the templates once and everything goes in the template") and months of running around followed instead.
- **Position recorded; the operative playbook is `docs/STYLE-AND-NICHE-CHANGE.md`.** The skeleton — the seal chain, the check-runner and its status model, the one-spec deliverable mechanism, chunked rendering and the decomposed join, the two-act upload contract — is indifferent to niche and style and never needs rebuilding for such a change. A niche change is small (playbook §3). A style change is a build project: the templates are the bulk of the system, so the road is open but not short, and no agent is to promise otherwise.
- **Why the day-one promise failed** is recorded in playbook §1: templates built without machinery that measures their own output, defects patched per episode instead of fixed by class, and no definition of "stable", so building had no finish line. The correction is the v2.11 machinery (prevention by design, planted-defect fixtures, class fixes) plus the stability counter — 3 consecutive episodes, zero template escapes, zero mid-episode library changes, ≥98% first-pass chunks, no unresolved FAIL/BLOCKED — which is the only judge of "stable". A style change resets the counter; a niche change does not.
- **Any future niche or style change follows the playbook's procedure:** the decision recorded here first, prior-art research before design, شورا where the standing arrangement applies, a new version line (never a library change in the middle of an episode), planted-defect fixtures per new template family, a one-line disposition of every format-bound check and spec value, one lab episode end to end before the first real episode, then the freeze rule.

## 2026-11-28 — Face-gate measurement: the seed-anchored box is ratified (v2.11 Batch 16, R-B16-G1/G2)

- **Decision (owner, «تایید», in reply to the v2.11 merge milestone):** face coverage in the face gate is measured against the seed-anchored derived face box, as built in Batch 16's Class G and merged to main at a3f4aa0: detections are assigned to a face by its seed detection; a detection extends the measured box only when its centre lies inside the seed box expanded by 25%; membership is judged against the seed, never against another member or a growing union. This supersedes OQ-12's literal "UNION of detections" wording. The ratified behaviour for genuine multi-detections of one face is preserved — the H10 same-face pair still unions, its centre inside the expanded seed. Rationale (batch-16.md §5): the re-check proved the transitive union dilutes the denominator — a 20% plate read 0.1333 and passed.
- **R-B16-G2 stands with it:** Batch 7's D1 grep assertions (no "zoom" in Section D) remain unmet by design — Section D maps the record's own spoken-line rects through the camera record while the band itself is oracle-measured; the phantom-rect defect D1 was written against does not recur.
- **Scope:** the face gate's measurement rule for future episodes. Shipped episodes are untouched. No code and no rule text changes — this entry records the ratification of behaviour the merged tree already implements.
- **Evidence:** `docs/ledger/task/v211/batch-16.md` §5 (Class G, as built) and §7 (R-B16-G1, R-B16-G2); merge commit a3f4aa0 (v2.11 merged to main).

## 2026-11-28 — Batch 17 design questions Q1–Q4 decided and built (v2.11)

- **Q1 — the seal is keyed (closes R-B16-S1):** the episode-state seal is an HMAC over the state chain, keyed from a file held outside the repos (`~/workspace/user/files/Seal-HMAC-Key.txt`, 0600; `TAL_SEAL_HMAC_KEY_FILE` overrides the location; an absent key is a refusal, never a fallback). Keying attests authorship only: an unkeyed chain proved integrity of content but could be recomputed by anyone who can write the files, so two typed files satisfied every binding check. With keying, the forged-chain constructions refuse. Built as B17-1/B17-2 (Segment A).
- **Q2 — flash qualification is whole-frame:** a flash qualifies on the whole frame's changing area against the WCAG bound (≥25% of the frame); the per-tile qualification path is DROPPED — tiles remain as diagnostics only. Built as B17-5 (Segment B) with the verdict constants code-owned (B17-4).
- **Q3 — sync verdict is an aggregate over tiled windows:** the word-sync check synthesises 2.5 s windows over the reference timeline, correlates envelopes per window, and issues ONE aggregate verdict with a one-frame tolerance — no single window can pass or fail an episode alone. Built as B17-9 (Segment B).
- **Q4 — the renderer environment is constructed, not inherited:** the render environment is built from an allowlist, and its fingerprint is the hash of the constructed dictionary — an environment difference is a record difference, never an ambient one. Built as B17-7 (Segment C).
- **Scope:** the Batch 17 library line; the merge to main and the library freeze that follows are the coordinator's step. Shipped episodes are untouched.
- **Evidence:** `runtime/v211-triage/batch17-design-v2.md` (the شورا-ratified design); `docs/ledger/task/v211/batch-17.md` Segments A–D build and acceptance records.

## 2026-12-02 — v2.12 item 1: narrow freeze exception for three tool files (owner approval 2026-12-01; the C35 record)

- **Decision (owner, 2026-12-01 ~21:52 EST, option (a)):** the v2.11 library freeze carries a narrow, recorded exception for three TOOL files only — `TOOLCHAIN/FROZEN_FORMAT_V1/tools/render_chunks.py`, `TOOLCHAIN/FROZEN_FORMAT_V1/tools/check_render.py`, and the frozen render workflow copy (`TOOLCHAIN/FROZEN_FORMAT_V1/workflows/render.yml`) — so the v2.12 programme's tool fixes (programme items 3 and 6: the Actions workflow repair and the checker fixes) may land in them. Template bytes are NOT excepted: `src/`, the contracts and the goldens stay byte-identical, hash-checked before and after any tool-file change under this exception.
- **Why an exception was needed at all:** the freeze allows library changes only for viewer-visible escapes in shipped episodes; the workflow repair and the checker fixes are tool repairs, not escapes. The alternative — new v2.12 copies of the tools superseding the frozen ones — was rejected: two live copies of the renderer/checker would recreate the duplicate-file disease the v2.12 programme exists to cure. Verification context (both repo-verified شورا reports, 2026-12-01): the D6 receipt hash gate does not cover these three files (it covers the preflight tools); `limits.json` and `deliverable-spec.json` ARE hash-gated and are not touched by this exception — gated spec values change only at episode boundaries.
- **Scope:** this entry is the C35 recording the v2.12 synthesis requires (docs/RULES.md [C35]: a permanent rule or exception exists only with the owner's approval, recorded here). It authorizes no template, contract or golden change, and no change to any sealed episode record.

## 2026-12-02 — Single-take voice is the standing rule (owner rule, in force since Episode 11)

- **Decision (owner standing rule, applied from Episode 11 and recorded here on the v2.12 item-1 pass, which found it had no DECISIONS entry):** an episode's narration is generated in ONE synthesis request — a single full take of the whole locked narration. A take carrying an acoustically proven defect is regenerated whole (counted as a repair, with the defect proof and the post-repair verification logged in the voice record); word/sentence splices remain retired (2026-11-22), and generation in pieces split at breath points — the method [K06] and STAGE_RULES V1 previously allowed, up to five pieces — is no longer used.
- **Applied:** Episode 11 and Episode 12 were both voiced under this rule (one Gemini TTS take each; E11's defective first take was regenerated whole). Cost data (takes, minutes, defects) is collected for the record, per the v2.12 synthesis's taste decisions.
- **Wording aligned in the same change:** docs/RULES.md [K06] and docs/STAGE_RULES.md V1/V6 now state the single-take rule. The episode-state machine count check's coded ceiling is still the legacy ≤ 5 bound of the 2026-11-22 amendment; the documents say so plainly and do not claim a coded ceiling of 1 — tightening the code is a tooling change, to be recorded when it lands.

## 2026-12-02 — E11/E12 publication ran under episode rulings; the named-FAIL path (v2.12 item 6) will make full_render machine-recordable

- **Record (no new decision):** Episode 11 (the Morgan–Belmont gold syndicate) and Episode 12 (Jekyll Island) were published under episode-scoped rulings (E11: `gate5-owner-ruling.md`, episode-only, expires 2027-02-28; E12: `gate5-council-ruling.md`) through a hand-executed route — the publication substance (upload, captions with read-back, metadata, playlists, scheduling) was performed and read-back verified through the YouTube API, and each packet carries its ruling and publication record.
- **Why the coded route could not run:** the coded publish path (`youtube_upload.py` set-visibility / upload --captions) requires a sealed `final_package` stage entry, which requires a machine-sealed `full_render` entry; both episodes' full renders carried final_gates FAIL outcomes (E12: bitrate below the floor and a flash finding, both adjudicated; E11 likewise under its ruling), and the frozen seal model has no entry for "FAIL, released by ruling" — so neither episode-state record carries `full_render` or `final_package` entries. The records are not rewritten: sealed entries stand as they are.
- **The fix is programme item 6 (P0, before E13):** a named-FAIL adjudication path — proven checker false positives only, never a genuine defect and never a hash/signature gate — recorded inside the signed run record with the original FAIL left visible and a `released_by_ruling` terminal status, so a future episode's `full_render` can be machine-recorded under a ruling and the coded publish route can accept it. Until that path lands, any Gate 5 publication follows the E11/E12 pattern: an episode-scoped ruling, hand-executed substance, full read-back verification, and the ruling + publication record committed in the packet.

## 2026-12-02 — Version-stamp divergence recorded (defect hunt 2026-12-02); gated stamps change only at episode boundaries

- **Finding (recorded only — nothing gated is changed by this entry):** the tree's version stamps diverge. `limits.json` (frozen tree) says "2.10"; `contracts.json` says "2.4"; the episode-state core's `LIBRARY_RELEASES['2.11']` is dated 2026-11-28 while the freeze commit it names (0b83fb36) is dated 2026-11-29. Found by the owner-demanded unknown-defect hunt (Hark round, 2026-12-02).
- **Rule recorded:** stamps that are hash-gated or era-load-bearing (`limits.json`, `deliverable-spec.json`, contract stamps, the `LIBRARY_RELEASES` table) change only at episode boundaries, in a change that names the divergence it closes and re-proves the affected records. Mid-episode stamp edits are prohibited: era logic keys on these values, and a silent stamp change can retro-invalidate sealed records.
- **Disposition:** the divergence is carried as a known item for the next episode boundary (before Episode 13 Gate 1), where the stamps are reconciled or the divergence is re-recorded with its reason. This entry changes no stamp, no code and no gated file.

## 2026-12-02 — v2.12 era rules: the EP2 verifier exception (the C35 record) and the tiered voice ceiling (شورا, all six voices)

- **شورا outcome:** both decisions below were decided by the standing council on 2026-12-02 — Xingchi Sol, Duck (Opus 5.5), Gemini Neon, Notion, Sim and Hark, every voice ACCEPT WITH AMENDMENTS — under the owner's advance agreement (2026-11-23). The synthesis is `runtime/v212-era-synthesis.md`; the replies are archived beside it. Two brief claims were corrected by the repo-connected voices and verified by the coordinator from the diffs: the projection writer became LF-only at bf7fe7c (2026-11-25, fix3/D12), NOT at Batch 9 (40bad4a changed no bytes); and the sealed ledger's 16 CRLF terminators are its header plus all 15 data rows (14 carry narration mappings), not 16 mapping rows.
- **Decision A — the exception (this bullet is its C35 record):** the sealed EP2 handoff ledger (`tests/fixtures/ep2/FRONT/handoff-ledger-72fcb523…/claims.csv`, SHA-256 72fcb523e38fd62a78c0e6a8fd29326a6ac1f75a580b4898b26743f1d65d1bb0, sealed 3e70d5c) can never byte-match the LF-only recompute, and the fixture charter forbids rewriting sealed bytes. The exception is exactly one artifact, pinned by that hash, in test code only: inside the existing `frozen_ep2_research` replay exception, the sealed bytes are verified against the recorded SHA-256 first (a mismatch fails outright, no tolerance reached), then byte-compared against the recompute written in the historical format (CRLF record terminators, LF inside cells) — equivalently, all 16 terminators CRLF, no CRLF inside a cell, and the terminator-normalised bytes equal to the LF projection. Production `front_text.verify_projection` is untouched and stays byte-exact for everything else; the tolerance keys on the hash, not the path, so copied fixture locations work. There is no era rule and no population of covered fixtures. Negative controls (extended_active suite `test_ep2_handoff_ledger`): flipped cell, one terminator turned to LF, tolerance applied to an unpinned project, and changed sealed bytes all BLOCK. `.gitattributes` gains `tests/fixtures/** -text` so an autocrlf checkout cannot change the fixture's bytes. After the fix, the acceptance rebuild reproduced its pin through the gated path (SHA-256 fe3a1298…, 19,633,404 bytes, K25 comparison PASS, 34 identical historical entries) — the pin had never before been reproduced through that path.
- **Decision B — the tiered voice ceiling (the recording the single-take entry above promised: "to be recorded when it lands"):** the [K06] machine count check now tiers on the entry's applicability date (governed entries key to their first seal, so a declared date inside the backfill window cannot pull a single-take-era entry back): applicability before 2026-11-21 — no count check, the recorded count stands (E1, E6); 2026-11-21 through 2026-11-28 — ceiling 5 (E7, E8, and the E9/E10/lab-v29 records, first-sealed 2026-11-24/25 with 5/5/4 requests, when their branches merge); from `SINGLE_TAKE_FROM = 2026-11-29` (Episode 11's first seal) — exactly one planned main synthesis request (zero fails, two fails), with whole-take repairs counted separately at every tier (E11's 1 main + 1 repair passes). No episode is named in the code; every precedent tier in the tree is date-keyed. Landed at the episode boundary, before Episode 13's voice stage.
- **Carried findings (recorded here so they are not lost; none is fixed by this change):** (1) the TTS journal cross-check collapses duplicate completed mains into a set — two OK main rows for one part against a record claiming one main returns no errors (probe-verified); a negative control is committed as an expected failure, and the fix is a separate change. (2) Under ceiling 1, a repair's defect proof is not verified — the check requires only a non-empty repair-log reference; the log's contents are never opened. (3) The pre-synthesis ceiling belongs in `front_audio.auto_plan` (the active dispatch route's only pre-request bound is still five parts) — item 6 scope. (4) Episode 12's voice record binds its journal and alignment by absolute paths from the sealing machine and fails the ledger self-check; a register row CANNOT unblock it (no register consumer exists in the two binding checks — verified by reading every consumer), so unblocking it needs a checker change with its own ruling (item 6); the sealed record is not rewritten and the bound files are intact in-packet with matching hashes. (5) `OWNER_PREFERENCES.json` still states `normal_synthesis_requests_up_to: 2`, contradicting the single-take rule for current episodes; flagged for disposition, not silently edited.

## 2026-12-02 — v2.12 item 6: the checker fixes (the C35 record)

- **شورا outcome:** the four decisions below were decided by the standing council on 2026-12-02 — Xingchi Sol, Duck (Opus 5.5), Gemini, Hark and Notion — under the owner's advance agreement (2026-11-23); Sim gave no ruling (its credit was exhausted mid-verification and the owner removed it from the roster the same day). The synthesis is `runtime/v212-item6-synthesis.md`; the replies are archived beside it. This entry is the C35 record for the coded exception in Decision 1 and the rule changes in Decisions 2–4. No sealed episode record is modified by this change; the only ledger-tree data changes are the exceptions-register row W5 and this entry.
- **Root-cause fix (before everything else):** the E12 voice failure was a checker defect, not only a recorder defect — `_artifact_path` resolved `(base / rel)` and tested containment, so an absolute `rel` discarded the base and passed wherever the sealing machine's own paths existed, failing everywhere else: seal-time and CI verdicts diverged by environment. `_artifact_path` now rejects any absolute path outright, and the recorder refuses absolute binding paths at record time across all bound fields. A negative control seals from a base that CONTAINS the absolute path — the shape that previously passed — and now fails at both doors.
- **Decision 1 — the coded relocation exception (register row W5):** when a voice binding (`tts_journal`, `narration_alignment`) is absolute, the two binding checks consult the exceptions register for a row scoped to the exact record, the voice stage, the named binding field, its recorded SHA-256 and the packet-relative replacement path; on a match the file is resolved inside the packet BY HASH (`_find_packet_file_by_hash`, symlink-contained) and then ALL normal checks run — nothing is skipped. The coded path applies only to entries first sealed before the root fix landed (2026-12-03). A pass through this path is a WAIVED pass, visibly: the checker emits a distinct `WAIVED` line and the ledger self-check counts waived separately from plain passes. Row W5 covers exactly Episode 12's voice record with its two recorded hashes; it is permanent for that sealed record because the record itself is never rewritten. Negative controls: no row, wrong hash, an absolute path in a third (unnamed) field, wrong stage, wrong record, missing replacement file, and a symlink escape all stay BLOCKED.
- **Decision 2 — row-level journal counting, closed take vocabulary:** the TTS journal cross-check no longer collapses completed mains into a set. It counts rows: exactly one OK main row per part, and OK mains == distinct parts == the claimed `synthesis_requests`. The take vocabulary is closed — `main`; `r<n>`/`repair<n>` repairs; `alias<n>` counted separately from repairs — and any other take value is an error. A second DISPATCH for `take=main` on the same part is an error (a re-synthesis is a repair take), and DISPATCH/FAIL rows without an OK count as neither mains nor repairs. The former expected-failure control for duplicate mains is now a normal passing test, with a twin dated in the single-take era. Carried consequence, recorded not silenced: Episode 10's sealed checks claim 6 repairs of which 2 are alias takes; under this vocabulary its record will count 4 repairs and fail the count check when its branch merges — the disposition belongs to that branch's merge-or-archive decision.
- **Decision 3 — the repair log is hash-bound and structurally verified:** for new governed-era seals (first sealed on or after 2026-12-03), `checks.repair_log` must be a hash-bound binding `{artifact, sha256}` resolved through `_artifact_path`; a bare string fails closed. The bound log is verified against the journal: each counted repair take needs a DEFECTIVE-DISCARDED row for the take it replaces and the final take an ACCEPTED row; the log holds exactly one "Repair N" section per counted repair, each with a defect-proof block and a post-repair-verification block; the counts are two-sided (sections present with `repair_requests == 0` fails). Episode 11's sealed record stays byte-unchanged: its existing narrative form (`voice.md`, "Repair 1" / "Defect proof." / "Post-repair verification.") passes a narrowly scoped compatible verification, proven by a test against E11's real record; Episode 12 (0 repairs) passes on count only.
- **Decision 4 — the single-take ceiling at the dispatch doors:** (a) ONE canonical voice dispatcher is committed (`TOOLCHAIN/SYSTEM/scripts/python/voice_dispatch.py`), built from the lineage of the per-episode runtime scripts that voiced E11 and E12 — the route that actually wrote both packets' DISPATCH/OK journals — with the ceiling inside it: a plan holding more than one part is refused, and a second main dispatch is refused once a main DISPATCH/OK exists; it runs in a dry/mocked mode with no provider calls. (b) `front_audio.auto_plan` binds the part count to the project's era ceiling — exactly 1, or the legacy bound 5 only when the episode record already holds a voice entry first sealed before `SINGLE_TAKE_FROM` (2026-11-29); no sealed record means 1 — read through the episode-state checker's own helpers, with no second date literal; `auto_run` passes the bound into synthesis, and the pre-dispatch re-plan re-asserts it before every provider request. (c) `front_text.tts_parts` defaults to the current-era rule: an over-cap narration errors naming the single-take rule instead of silently splitting; the 2-part split survives only behind an explicit legacy bound. (d) The audioflow planner's two-request allowance is now a parameter with its standing default unchanged (an approved plan covers at most two normal requests on the operator route); the front route passes its era bound through it. Mocked-sender tests prove: a 2-part plan dispatches ZERO provider calls at every door, one part proceeds, and the flipped-era project is refused at export, plan and run.
- **OWNER_PREFERENCES disposition (carried finding (5) of the era-rules entry, closed):** `tts.normal_synthesis_requests_up_to: 2` in `TOOLCHAIN/SYSTEM/config/shared/OWNER_PREFERENCES.json` STAYS 2, and is not a contradiction: it is the operator route's consent cap (an approved plan may cover two normal requests; a third requires a new decision — the same allowance Decision 4(d) parameterizes), a different quantity from the episode single-take rule. Episode voice synthesis no longer reads that preference at any door: the front route enforces the era ceiling in code and the canonical dispatcher enforces one part, so the preference neither describes nor governs current-era episode work. It is recorded here rather than silently edited, because the file is a policy record whose other consumers (the manager's export-consistency literal, the unified workflow) read it as the operator policy it is.

## 2026-12-02 — The three orphan episode branches are ARCHIVED, not merged (شورا)

- **شورا outcome:** the coordinator's proposal (archive) was put to the standing council on 2026-12-02 — Xingchi Sol, Duck (Opus 5.5), Gemini Neon and the two repo-connected forwarded reports — every voice ACCEPT WITH AMENDMENTS, under the owner's advance agreement (2026-11-23). Evidence: the packets-only merge rehearsal (scratch worktree, the exact CI ledger loop; `runtime/branch-merge-rehearsal.md`, raw verdicts under `runtime/rehearsal/`), the council synthesis (`runtime/branch-merge-synthesis.md`) and the two diagnostics (`runtime/branch-merge-diagnostics/`). The rehearsal price: baseline 59 checks / 0 failures / 1 waived; the three packets together would make it 79 / 9 / 1, the red set exactly the union of the individual sets, no baseline check flipped.
- **Decision:** the packets on `task/e9-topic` (E9, 1971 gold window, published), `task/e10-topic` (E10, Silver Thursday, published) and `task/lab-v29` (the v2.9 lab episode, never published) are NOT merged to main. They are archived in place on their branches, pinned by annotated tags and the full commit SHAs below. No sealed record is rewritten; the published episodes stand as published. Why they were never merged: no recorded decision kept them off main — they were produced before the merge-at-stage-record discipline, and the omission was found by the owner-demanded defect hunt of 2026-12-02.

| Packet | Branch | Tip (full SHA) | Archive tag |
|---|---|---|---|
| E9 1971 gold window | task/e9-topic | 86846a231e2ea22984904ed4b148b22c317d8673 | packet-e9-1971-gold-window |
| E10 Silver Thursday | task/e10-topic | 26d9ebf45db2bac941609ed57a5e662bd1e18c84 | packet-e10-silver-thursday |
| Lab v2.9 | task/lab-v29 | dbb070cc81f67247b5cfb3996e2062bb02a6951f | packet-lab-v29 |

- **The 9 red stage checks (complete inventory, as the rehearsal printed them):** E9 text_lock — evidence roles `checkpoint_b_audit`, `duration_plan`, `narration_map` bound under no registered content schema (INCOMPLETE), and no `quotes_plan` bound. E9 scene_sample AND E9 full_render — the same 18 `sheets[].sha256` mismatches (one defect counted at two stages; root cause below). E10 voice — journal shows 4 repair takes, the record claims 6 (semantics, below). E10 text_lock — 6 declared quotations not found verbatim in the packet source corpus (evidence gap, below); the quotes_plan X7 negation hit (false positive, below); evidence roles `duration_plan`, `narration_map` under no registered schema. E10 scene_sample — stale preflight receipt (`still_preflight.py`, `limits.json`, `face_overlap.py` all changed since it ran). E10 final_package — waiver IDs W4/W5 collide with main's register (on main, W4 is E11's D15 row and W5 is E12's RELOCATION row; on E10's branch they are its own P5/P6 rows) and cannot be resolved inside the packet. Lab text_lock — attestations cover X1–X6 only (X7 missing) and no `quotes_plan` bound. Lab scene_sample — stale preflight, and the bound preflight record carries no face-era content.
- **E9 pack hashes — root cause PROVEN, and the originals recovered:** the branch's `.gitattributes` line `docs/ledger/** text eol=lf` made git treat the JPEG sheets as text and rewrite their bytes (CRLF→LF) at commit. Proof: all 18 committed blobs contain ZERO CRLF pairs across 7.4 MB, where control JPEGs of similar size stored outside `docs/ledger/` in the same repo carry 2–4 each; and the ORIGINAL sheets survive on the production machine (`runtime/e9/wordorder-work/pack-new/`) and match `pack.json` 18/18 (sheet-00: original 327,673 bytes with 2 CRLF pairs; committed blob 327,671 bytes with none — the delta is exactly the converted pairs). So `pack.json` was correct at seal time, the mismatch existed from the first commit that carried the pack, and E9's scene/render reviews cannot be tied to the committed sheets — only to the recovered originals, which are preserved with this decision (below). The seal step is not defective.
- **E10 negation — adjudicated FALSE POSITIVE:** the flagged quotation is "administrative problems", an in-text quotation (not a QuoteCard). Its locked sentence keeps the negation in the main clause ("…because of 'administrative problems,' it could not meet the call within twenty-four hours"); the quoted phrase's meaning is not reversed, and nothing erroneous reached the published audio or screen. The X7-A3 heuristic is clause-blind — it flags any negation in the locked sentence outside the quoted span. It is recorded here as a checker false positive, NOT as a defect of the published episode.
- **E10 quotations — an evidence gap, not proven misquotes:** the packet binds no source corpus (only `source-map.md`), so the X5 check cannot find the quotations in the packet; that is not proof they are absent from the original sources. Independent spot verification at decision time: quotation 1 (SEC staff report, *The Silver Crisis of 1980*, pp. 3–4) was verified verbatim against the report by a repo-connected council voice, and quotation 6 ("Unconscionable", the Tiffany & Co. advertisement) was verified against its cited source by the coordinator. Quotations 2–5 were not independently re-verified — the report's full text was not openly reachable through the routes available at decision time. No correction to the published episode is warranted on this record.
- **E10 voice count — a counting-semantics incompatibility, not a false record:** the count of 6 was valid when sealed — E10's own voice log names the two alias takes "repair 5" and "repair 6", because any non-`main` take then counted as a repair. Item 6's closed take vocabulary (this file, 2026-12-02) counts aliases separately, so the historical record reads red only under the newer vocabulary.
- **Branch code — this decision adopts NO additional code:** both code changes riding on the branches already reached main independently — the silent-EndCard exception (v2.7 Group F, commit 6c4f4455, adopted from the E9 fix-batch amendment bf71f1c; the E9 record's "FLAGGED, NOT ADOPTED … PENDING" note is thereby settled) and the D6 status reader (`str(...).upper()` in the episode-state core). E10's branch register/STAGE_RULES files are NOT adopted. Two non-packet items ARE adopted by the landing change: the lab's FRICTION_LOG entries 245–256 are copied into this repo's log (provenance marked at the copy), and E10's channel-taste band-margin checklist row is cherry-picked into `skills/channel-taste/SKILL.md` (the operative skill already carries the same row).
- **Preservation:** branch protection and rulesets are unavailable on this repo's plan (API 403), and any write-holder could delete or move a `task/*` branch — so preservation is the three annotated tags above (each tag's message names this entry), the full SHAs recorded here (a moved or deleted tag is detectable against them), and a separately verified git bundle of the three tips plus the recovered E9 original sheets, held outside GitHub in the owner's files (`~/workspace/user/files/archive-2026-12-02/`). A git bundle does not contain GitHub release assets; the three E9 render-inputs pre-releases remain on GitHub.
- **Rules adopted for future episodes:** (1) waiver IDs are episode-scoped from Episode 13 (e.g. `E13-W1`) — global sequential IDs allocated on unmerged branches collide, as W4/W5 did; the checker side of this rule queues with the checker item below. (2) An episode branch must be merged or explicitly archived before the next episode clears Gate 1.
- **Queued checker item (does not block Episode 13 Gate 1):** narrow the X7-A3 negation check so it flags only negations that govern the quoted span. Controls required: E10's "administrative problems" sentence must pass, and a genuine negation loss must still fail. TWO implementations carry the heuristic — the text-lock check in the episode-state core and the FROZEN `validate_shotlist.py` — and the frozen copy changes only under freeze authority; no price is recorded until an implementation review scopes both. No historical packet is rewritten and no episode is re-rendered for this item.
- **Version stamps — the boundary disposition owed by the 2026-12-02 stamp entry, discharged here before Episode 13 Gate 1:** the divergence (`limits.json` "2.10", `contracts.json` "2.4", `package.json` "1.0.0"; the `LIBRARY_RELEASES['2.11']` date vs its freeze commit's date) is RE-RECORDED with its reason: those stamps are hash-gated or era-load-bearing, sealed records key on them, and reconciling them without re-proving every affected record would risk retro-invalidating sealed packets. Reconciliation is deferred to the next change that re-proves the affected records; until then the stamps stand as recorded.
- **`.gitattributes` fix in the landing change:** image/binary extensions under `docs/ledger/**` are marked binary, so no future packet commit can repeat the E9 conversion. Existing blobs are untouched — no renormalization is run, and the ledger self-check is re-run on the landing commit to prove the baseline is unchanged.

## 2026-12-03 — v2.12 item 6 REMAINDER: the named-FAIL adjudication path, the ruling publish route, the encode floor, D12 measured, the CLI repair-log binding

- **شورا basis:** the item-6 synthesis (`runtime/v212-item6-synthesis.md`, FINAL) named this remainder as owed before Episode 13 Gate 5: the adjudication/publish path from the original v2.12 synthesis (item 6), the D12 measurement, and the episode_state CLI defect the core build left behind. This entry records what was built; no sealed episode record is modified, and the path is NOT applied retroactively to E11, E12 or the v2.11 gates.
- **The named-FAIL adjudication path (checker false positives ONLY):** a proven checker false positive may be released by ruling; a genuine defect, a hash-gate failure and a signature failure may not — the `final_gates` gate and any check naming a hash/signature binding are unreleasable by construction in the shared module (`TOOLCHAIN/FROZEN_FORMAT_V1/tools/adjudication.py`, the one home of the shape rules; the apply tool and the seal both validate through it). Each release binds the named check (gate + check_id), the checker version (the checker file's SHA-256, verified current at apply time), the film hash, the shot, hashed evidence files, the root cause and a hashed regression case; sign-off is complete only when every seated شورا voice AND the owner accepted. `adjudicate_run_record.py` verifies the run record's seal signature first, validates every release before writing anything (releasing X never releases Y; an expired release is rejected), then lands — in order — the checker-defect tickets, the exceptions-register rows (JSON and the STAGE_RULES.md table written from one string), and the run-record mutation LAST, re-signed: the entry's outcome becomes `released_by_ruling` with the original FAIL preserved (`original_outcome` + the untouched detail). ORDERING RULE: an adjudication is applied BEFORE the full-render record binds the run record's hash, because re-signing changes the record's bytes. The seal (`episode_state._final_gates_binding_errors`) re-validates every release field by field — register row standing via `_applicable_rows`, evidence present in the packet by hash, ticket binding resolving by hash.
- **Checker-defect tickets (the negative-control rule):** adjudicating a check that carries planted negative controls (the controlled metrics: `highlight`, `doc_zoom_centre`) opens a checker-defect ticket at the same time (`docs/ledger/checker-defects/`), and the seal refuses ANY later episode's full_render while another episode's ticket is still open — the fix lands before the next episode, or the next episode does not seal.
- **Checker fixes that ride with the path:** the highlight oracle now measures a band only against a band-off render of the SAME shot and frame (`check_render --band-off-segments`; `render_chunks` produces the references from a variant project copy whose one band-paint expression is forced to opacity 0 — the frozen library is never touched, and a missing/duplicated anchor refuses production). No usable reference is UNDETERMINED (a new INCOMPLETE channel in the outcomes, seal-blocking, never a FAIL) — the cross-shot fallback that false-failed 14 honest E12 bands is deleted, and the segment-boundary case (a band with no full-opacity frame inside its shot) is explicit. `doc_zoom_centre` is scoped by the manifest-DECLARED move: a declared pan is judged as a pan (constant zoom, travel on the declared axis only) with an anti-relabelling control — a "pan-v" whose zoom changes is rejected as a mislabelled zoom; push-in/pull-out keep the −04 centre test. E12's five pan-v FAILs were this defect.
- **Encode floor:** the render pin is 9M PLUS a guaranteed floor in `render_chunks.py` (never in the hash-gated spec/limits — the spec floor stays 8000 kbps): after the render, every chunk's average video bitrate is measured the final_gates way, and any segment with a sub-floor chunk is re-encoded whole (segment-uniform profile, so the join's chunk contract survives) with x264 HRD filler at escalating targets until every chunk measures at/above the floor; total failure fails the invocation closed. Measured basis: a black 1080p chunk at the plain 9M pin averages 19 kbps (the E12 failure shape); the filler mechanism holds ~9,000 kbps on the same material. The re-encode is pinned to ONE ffmpeg thread: a multithreaded x264 encode is not bit-deterministic across runs on a shared-quota host (proven by re-encoding one chunk twice), and the W2 clean comparison judges an incremental build against a clean build frame for frame — the batch16 A-C7 control caught exactly this before landing.
- **The ruling-accepting publish route:** `youtube_upload.verify_state_record` accepts a Gate-5 ruling record in place of a sealed final_package (the E11/E12 hand-executed pattern): the full_render stage verifies instead of final_package, the video hash must still equal the sealed full_render deliverable, and the ruling document carries the SAME content contract as a final-package record (QC accounting, deliverable binding, rights, repair note — one factored checker, `_verify_package_contents`, so the ruling route can never become the softer route) PLUS a `ruling` block {owner, basis}. The ruling file's SHA-256 is hash-bound into the report and the visibility record (`approval_route: "ruling"`, `ruling_sha256`; `final_package_sha256` is null on this route). Captions bind through the ruling document under the same spellings.
- **D12 resolved — the RULE text stands, the checker now enforces it:** STAGE_RULES names three 20-second samples at 960x540; E12's record declared 1920x1080 and was marked done — the contradiction is resolved in favour of the rule (per the synthesis rule that measurable attestations are MEASURED, not declared). D12 is a machine rule for governed entries dated on or after 2026-12-04: the gate probes the samples file the record binds by SHA-256 (960x540, 30 fps, 60 s, three 20 s windows at the beginning, middle and end of the episode) and fails on any declaration/probe disagreement. The 2026-12-04 era date is deliberate: Episode 13's scene_sample was sealed 2026-12-03 under the attestation form, owner-approved, before this check existed, and no sealed record is retro-failed. The era keys on the entry's declared production date (the D13 discipline — declared dates are policed by the backfill rules), not on the first seal: a first-seal keying would make every historical chain re-recorded after the era date owe a measurement its production never took. The 1080p-stills half of D12 was already measured by the D14 machinery.
- **The CLI defect:** `scripts/episode_state.py --repair-log` passed a bare string where the gate requires the `{artifact, sha256}` binding; the wrapper now builds the binding exactly as `--tts-journal`/`--narration-alignment` do (E13's voice entry had to be recorded through the core API because of this gap). Regression: `RepairLogCli` records a governed voice entry through the CLI with a repair log and verifies the exact binding; the pre-fix code fails it.

## 2026-12-03 — Item 6 remainder landing: two review notes recorded

- **Note (a) — where the doc_zoom_centre anti-relabelling control lives, and why:** the control (a declared "pan-v" whose zoom changes is rejected as a mislabelled zoom) lives in `check_render.py`, at Gate-5 check time — NOT in `validate_shotlist.py` at Gate-4 validation time. The reason is mechanical, not preferential: `validate_shotlist.py` is hash-bound by the sealed Episode 11 and Episode 12 receipts, and the chart-admission revert proved that any edit to it re-opens that wall — the sealed records read stale forever. The control is therefore placed where it can actually run: no seal can pass over the control where it lives in `check_render.py`, because Gate 5's checks execute against the rendered film and the manifest-declared moves at check time. Recorded at landing so no future change "tidies" the control into the validator and silently breaks the sealed receipts.
- **Note (b) — adjudication release expiry: a known documentary gap, bounded:** a release's expiry prong reads "or the episode's final package, whichever comes first", but that prong is enforced through the recorded `expires` date ONLY. No mechanism invalidates a release at the moment the final package seals. This is recorded as a known documentary gap: the enforced date is the binding bound, and the final-package prong is descriptive until a mechanism exists. No sealed record is affected; the gap is carried openly rather than papered over.

## 2026-12-03 — Adjudication path HARDENING: the red-team round's proven attacks closed (branch v212/adjudication-hardening)

- **Basis:** the focused red-team round of 2026-12-03 (two independent Track-B verifications, a Track-A verification against the git objects, and executed constructions in `runtime/redteam-2026-12-03/proofs.md`) proved the landed item-6 remainder checked FORM, not truth: constructions 1/1b/1c (a fabricated release for a genuine FAIL — self-declared sign-off roster, shot never bound to the check, the film itself as evidence and regression case, 2099 expiry, checker named as a different tool — plus join_proof packet-identity releasable through the denylist), 2a/2b (a seal with check_render never run, or with stub-shaped PASS entries), 3 (a ticket written outside the scanned tree), 4b (a ticket status-flipped or deleted with no fix), 5 (the legacy ADJUDICATED outcome bypassing the machinery) were all PROVEN against main @ 134b344. The path was ruled DO NOT USE until hardened. This entry records the hardening build; the path remains unused for E13 (its flagged items go the شورا-ruling route) until this branch lands and the شورا accepts it.
- **Fix 1 — ALLOWLIST:** the never-release denylist (`NEVER_RELEASE_GATES` + the signature/sha256 token scan) is replaced by an allowlist in `adjudication.py`: only (check_render, content metric) pairs in `RELEASABLE_METRICS` can be released. final_gates, join_proof (packet-identity, seams, chunk-contract, parameter-sets), assembly, determinism and clean_compare FAILs are unreleasable by construction.
- **Fix 2 — shot binding:** a release's `shot_id` must equal the shot embedded in its `check_id` (`<section>:<shot>:<metric>`), enforced in the shared `validate_release` — so at apply AND at seal.
- **Fix 3 — checker identity:** `GATE_CHECKER` fixes gate→checker (check_render → check_render.py); the release's tool must be exactly that filename. The apply tool resolves it inside the tools directory; the seal RE-READS the canonical checker file and compares its hash with the release's binding.
- **Fix 4 — evidence relevance:** evidence may not be the film file or the run record itself — by name in `validate_release`, by hash at apply and at seal. At least one evidence artifact must be a checker-produced artifact for the check (a frame capture named for the shot, the band-off reference segments, or the checker's outcomes file), verified against the file the hash actually finds. The regression case is no longer a packet file: it must name a test in the repo's suite (`<repo-relative .py>::<test name>`, the file's hash bound, the test name present in the file — `adjudication.verify_regression_case`, shared by apply and seal) and must differ from every evidence artifact.
- **Fix 5 — authoritative roster:** sign-off seats come from `TOOLCHAIN/FROZEN_FORMAT_V1/tools/council_roster.json` (seats: coordinator, Xingchi, Duck, Gemini, Hark, Notion, ML.ai, Lumosel; owner: Nikita). A release whose seated voices are not exactly the roster, or missing any seat's ACCEPT, refuses at apply and at seal; the apply tool writes the register row's owner from the roster, and the seal checks the row's owner against it.
- **Fix 6 — expiry:** `expires` must be after `recorded_on` and at most recorded_on + 90 days (`MAX_EXPIRY_DAYS`), in the shared validation.
- **Fix 7 — tickets:** `--ticket-dir` must resolve to exactly the canonical checker-defects directory derived from the register path (the directory the seal scans); anything else refuses at apply, so a ticket can no longer be written where no seal will see it. At seal, a non-open ticket must carry a hash-linked fix binding (`fix: {artifact, sha256}` naming the closing test/commit record in the repo); a bare status flip fails the seal, and a deleted ticket a release binds fails through its binding resolution.
- **Fix 8 — legacy ADJUDICATED (choice recorded):** the SEAL side was chosen over changing the producer — check_render's `--adjudications` outcome model is untouched (its own suites judge it), but an ADJUDICATED run-record entry now stands at seal only with a bound release passing the same hardened validation as `released_by_ruling`; a bare ADJUDICATED entry blocks. Consequence: the legacy pre-registration route no longer seals a full render on its own — a FAIL it covers must be re-run without `--adjudications` and released through `adjudicate_run_record.py`, or the episode goes the ruling route.
- **Fix 9 — check_render presence:** `render_chunks` records a checker-identity gate entry (`check_render:checker`) binding the invoked checker's file hash and the film hash; `--check-render` refuses any path other than the canonical checker — with ONE explicit exception: the negative-test harnesses' stub route under `TAL_CHECK_RENDER_TEST_STUB=1` (set only by those suites), and even then the identity entry binds the stub's true hash, so a stub-produced record can never seal. The seal requires exactly one identity entry whose checker hash equals the canonical check_render.py as it stands and whose film hash equals the sealed deliverable.
- **Fix 10 — detail binding:** the apply tool binds `detail_sha256` (the hash of the FAIL entry's detail) into the stored release; the seal recomputes it from the entry — a detail edited after the release breaks the seal.
- **Standing tests (every proven attack is now a fixture):** seal side — `scripts/test_episode_state.py::AdjudicationPath` gains the construction tests (fabricated release, join_proof unreleasable, wrong checker tool, seal without check_render, detail edit, ticket flip without fix, legacy ADJUDICATED, deleted bound ticket) and its happy-path fixture now satisfies the hardened contract. Apply side — `v212_item6r_negative_tests.py` gains the fix 1–7 refusal cases incl. the outside `--ticket-dir`. Driver side — `render_pipeline_negative_tests.py` gains the stub-refusal case. The red-team's own `prove_main.py` harness, re-pointed at this branch, reports constructions 1, 1b, 1c, 2a and 2b REFUTED (its later constructions' setups mint pre-hardening releases and stop there; those attacks are covered by the standing tests above). Baseline before the build: test_episode_state 215 OK, item6r 0 failures; after: recorded in the build report.
- **Addendum fixes (forward 3 + the frontier-model attack on the fix list itself, 2026-12-03):** two further proven items and four strengthenings were folded in before landing. **Fix 11 — ticket episode binding:** the apply tool now refuses unless the run record AND `--episode-record` both live inside the packet being adjudicated and the record's own episode slug names the adjudication's episode — forward 3's construction (apply A's release with B's record; the ticket then reads as B's own and B's seal exempts it) is dead. **Fix 12 — band-off map binding:** the driver binds the band-off reference map's hash in the checker-identity entry; the seal verifies the map in the packet is the map the checker consumed, and any highlight verdict requires a bound, resolvable map — a swapped map fails. **Fix 13 — apply-time reproduction:** applying a release re-runs the canonical checker on the release's own `checker_run` inputs (packet-relative shotlist/manifest, plus segments/band-off/spec when a check needs them) and refuses unless the named check FAILs again in the fresh outcomes — a fabricated FAIL entry or fabricated checker cannot be applied. **Fix 14 — checker from the commit:** the seal resolves the canonical checker's blob from the git commit that last touched the episode record and requires the release's binding to equal THAT hash (disk state is the fallback only where no git history resolves). **Fix 15 — roster from the commit + floor:** the seal likewise reads `council_roster.json` as of the record's commit; the validity floor the attackers named is owner + at least two rostered voices ACCEPT — this build keeps fix 5's stricter rule (exactly the roster seated, every seat ACCEPT), which implies the floor. **Fix 16 — ticket closure by test:** a non-open ticket's fix binding must name a regression test in the suite (the same `<file>::<test name>` hash binding as a release's regression case, verified by `adjudication.verify_ticket_fix`); a binding to an unrelated file or commit closes nothing, and CI running the suite green is the test's execution proof.
- **Threat model (stated plainly, as the attackers demanded):** the seal-key holder is the owner's own agent on the owner's box — trusted by design. NO binding in this path stops the key holder: a holder who wants to forge a release can mint every field, sign the record, and seal it. What the bindings actually defend against is the failure mode that really happened — a careless or confused release (wrong shot, wrong checker, stale roster, hidden ticket, fabricated-looking paperwork) passing because the machinery checked form instead of truth — and they make every release and ticket a structured, hash-bound object that lands in git history. That history is the second defence: an append-only transparency log the owner can audit, with CI re-verifying every sealed record on every push. The system does not pretend the cryptography restrains the key holder; it makes the key holder's actions legible, reproducible (fix 13) and reviewable after the fact.
- **Not closed here:** the Actions-side findings (forged chunk evidence — chunk evidence is consistency, not provenance; the unsigned Actions run record) belong to the actions-smoke hardening, not this branch. The Surface-3 closed-packet receipt is still a design, to be built with the receipt properties the round named (authenticated closure, Merkle root over the packet, commit+blob binding).
## 2026-12-03 — v2.12 item 3, phase 1: the Actions route repaired (three defects) and smoked; go-live waits on item 6 + a parity-tolerance ruling

- **Scope executed (synthesis item 3, phase 1 only):** the two proven Actions defects fixed at the root under the 2026-12-02 C35 exception (render_chunks.py + the frozen render.yml copy; template bytes — 82 files under src/, goldens/, assets/, vendor/ + package.json — hash-identical before and after), each with standing regression tests; a ≥2-chunk smoke of a past episode's sealed inputs through the same driver on GitHub Actions with the full gate suite on the joined output; resource extrapolation recorded in `runtime/actions-smoke-report.md`. The full past-episode parity re-render is phase 2 and was NOT done. Branch `v212/actions-smoke` (de93339, 48ad7fc, 1fb6006, this entry) is NOT merged by the phase-1 task; the coordinator lands it after review.
- **Defect 1 (Notion #8):** render.yml's join called `--join-only`, deleted in B17-7a. Deeper (Sim, verified): a default-mode join silently re-renders any chunk whose carry fails. Fix: the driver gains `--carry-only` — every planned chunk must carry on evidence verified against the current inputs, else the invocation refuses before the bundle, naming each chunk and its reason (new `carry_refusal`); render_one refuses too; `--chunk` combination refused. The workflow joins with `--carry-only`, proves the zero-chunk refusal in a negative-probe step before every join, and verifies from the run record that the join rendered nothing.
- **Defect 2 (Sim, verified):** the plan/render jobs set up no Python (runner default 3.12; the frozen copy's join pinned 3.12) while the toolchain requires 3.13 in every job. Fix: setup-python 3.13 in all three jobs; both copies byte-identical (batch-15 B15-A4, red on main over exactly this drift, passes on the branch).
- **Synthesis element:** the timings step rewrote the HMAC-signed run record with a plain json.dump, destroying the signature. Timings now ride `out/run-record.timings.json`, a sidecar referencing the record's SHA-256; the record's bytes are never touched (run 47048380855's sidecar hash = the downloaded record's hash). The seal key was NOT sent to GitHub secrets; Actions records are produced unsigned and are verified + signed locally (phase 2 mechanics).
- **Defect 3 (proven BY smoke run 47047372275):** the Q4 input fingerprint binds the constructed renderer environment, PATH included; setup actions prepend their toolcache dirs, so the join job's different setup order built a different PATH string than the render jobs' — a different input hash — and the join refused all 7 chunks it was meant to carry (build-graph diff: of 15,191 encoder files, only `<env:renderer>` differed). Latent since B17-7: the route could not complete a join at all. Fix (route level; the Q4 semantic is untouched): every job runs the same setup order (checkout → setup-python → setup-node), recorded as load-bearing in the workflow header; fix3 pins the invariant. A driver-side canonicalization (binding resolved binary paths instead of the raw PATH string) would retire the class but changes a شورا-settled fingerprint semantic — flagged for the شورا, not taken.
- **Smoke evidence:** run 1 (47045821806, lab inputs) — plan + 9/9 renders green; the join refused at §H: the lab's 2025-11-25 preflight record binds no data_sha256 (pre-B17), and its shotlist predates Class I band grammar, so the lab is NOT smoke-eligible without a deliberate content port (recorded; the sealed package and packet were not modified). Run 3 (47048380855, E12 SegA sealed inputs, 7 chunks) — probe green; all 7 chunks carried (join rendered zero chunks, proven from the record); all five join proofs PASS; SegA assembled (194,456,802 B); check_render ran in full (4,070 s) and recorded exactly 12 FAIL lines, every one inside E12's known item-6 set of 19 proven checker false positives (doc_zoom_centre ×5 data-side, highlight ×7 on SegA's frames) — the join's red exit is that adjudicated debt alone. final_gates on the joined segment (local, box-smoke pattern) FAIL (9): four audio lines are segment-shape facts (assembly is local by design), the container lines are the stream-copy join's shape, the bitrate line (7,902 kbps vs the 8,000 floor) is item 6's encode class — the box's own SegA measures 7,907,742 bps, the same miss — and one flash line (the flash topic is closed by the owner; reported as data only).
- **Parity (smoke condition):** framemd5 bit-identity does NOT hold between the Actions encode and the box encode (1/5,904 frames) — different encoder builds (runner ffmpeg vs the box's; node 24/3.13.18 pinned by the workflow vs the box's v22.23.5). PSNR over all 5,904 frames: average 42.25 dB (min 33.46 dB) — the same frames within encoder quantization (L380's distinction). Hark's phase-2 go-live condition names segment frame hashes matching the box render: phase 2 must rule the tolerance (hashes, a pinned encoder build, or a PSNR floor) before it can be judged. [Correction, 2026-12-07, parity audits 1–3: the 33.46 dB figure quoted here is the all-channel `psnr_avg` minimum, not PSNR-Y. On the luma channel the same measured good pair gives PSNR-Y min 31.72 dB, avg 40.54 dB, with 782 of 5,904 frames below 38 dB — so the interim floors the ruling once contemplated (never below ~36–38 dB) fail a known-good film and are STRUCK. The cause is also corrected against this entry's own "different encoder builds" line: external audit 3 (executed, hash-verified) proved the encoder is the SAME binary on both routes — Remotion 4.0.534's bundled FFmpeg n7.1 / x264 r3222, identical hashes in the box record, the Actions record and the npm tarball. The divergence is the pinned encode's NON-REPEATABILITY: VBR target 9M with VBV (maxrate 25M, bufsize 31250k) through a multithreaded x264 — two encodes of the same pixels on the same machine differ (audit 3: same-machine min PSNR-Y 42.29 dB; changing only threads 3 vs 6 on real E12 SegA reproduced per-frame PSNR-Y min 33.38–34.78 dB against this smoke's 33.46). The remedy is fix ZERO of the 2026-12-07 parity-build entry at the end of this file (the encode made deterministic before any calibration), not a tolerance.]
- **Extrapolation (measured):** 900-frame chunk render mean 117.3 s (0.130 s/frame); check_render 0.689 s/frame dominates. E13 (~17,700 frames, 20 chunks): matrix wall ≈ 4 min, join ≈ 3.6 h (checker-bound) vs the 6 h job cap, total ≈ 280 billed minutes per full render, film ≈ 583 MB. Fallback trigger unchanged: any full-render gate failing on Actions → the box renders E13.
- **Phase 2 is blocked on:** item 6's named-FAIL adjudication path (no real episode's join can be machine-green without it — E12's 19 lines are the proof) and the parity-tolerance ruling above. Branch CI: ci.yml cannot run on a `v212/*` branch with the current PAT (push filter main/episode/**, no PR permission, no workflow_dispatch trigger) — the touched suites were run locally (render-pipeline FULL PASS, fix3 ALL PASS, B15-A4 PASS-on-branch vs FAIL-on-main; B12-3/B15-A3 reproduce identically on pristine main in this environment) and the binding acceptance proof is the post-merge main CI run, as with chart admission.

## 2026-12-03 — v2.12 item 3 hardening: the Actions carry/join red-team fixes (Surface 1)

- **Source:** the 2026-12-03 focused red-team (Codex verification run + the deep-verification forward, both in `runtime/redteam-2026-12-03/replies/`). Every fix below is on `v212/actions-smoke` under the same C35 exception (render_chunks.py + the two render.yml copies); template bytes untouched. Each proven attack became a standing test or a workflow probe.
- **Fix 1 — argument injection (critical, Codex A2):** plan.json's `final_gates.plan_frames` was expanded unquoted (`--plan-frames $PLAN_FRAMES`, inside `$GATEARGS` word-splitting), so `30 --clean-compare --force` dispatched clean_compare before the carry preflight and spawned a full-mode driver without `--carry-only` that renders. Now plan.json is schema-validated at every job's start (types are exact — a string plan_frames refuses), PLAN_FRAMES reaches the driver only as ONE quoted argument inside a bash array, and no `$GATEARGS`/`$SEGARG` expansion survives anywhere in the workflow. A hostile-plan probe on every run exercises the join's own argument path with the hostile value and demands an `invalid int` refusal with no build and no segment; fix3 executes the extracted validator against good and hostile plans, and the driver suite pins the single-argument refusal.
- **Fix 2 — vacuous carry green (Codex C1):** `--carry-only --plan` returned success before any carry check. The combination (and `--carry-only --clean-compare`) is now refused at argument time; a plan print carries nothing and can no longer report a carry success.
- **Fix 3 — plan binding (Codex A1):** chunk evidence now binds `plan_hash` (derived from data.json's FULL segment list + fps + chunk size, so subset joins and their chunk jobs agree); `load_chunk_evidence` refuses a missing or mismatched plan hash under a plan-bound join. A chunk rendered under plan P1 cannot carry into plan P2's join — proven by a standing negative test where SegA's inputs are unchanged and only the plan differs. The render job now passes `--chunk-frames` explicitly, so its plan is the dispatched plan.
- **Fix 4 — version pinning (forward-2 Attack 2):** exact pins Python 3.13.9 / Node 24.11.1 in all three jobs, `runs-on: ubuntu-24.04` (never -latest), the plan job gained the uniform setup order (checkout → setup-python → setup-node) plus ffmpeg, and its misleading `input_hash` print is removed (the plan job installs no project dependencies, so an input hash enumerated there matched nothing; `plan_hash`, derived from data alone, is printed instead). The input fingerprint additionally binds the resolved tool versions (node --version, ffmpeg -version first lines), and the join's timings sidecar records the runner image (ImageOS/ImageVersion) as the join evidence's image identity.
- **Fix 5 — fingerprint portability (Codex A3):** the fingerprint form of the renderer env (`renderer_env_fingerprint`, used only for hashing — subprocesses still receive the literal `renderer_env()`) normalizes HOME and TMPDIR literals and HOME/TMPDIR/toolcache PATH prefixes to placeholders. What remains environment-bound, by design: the non-placeholder PATH entries and their order (the Actions setup-order guarantee is unchanged), the allowlisted locale/TZ/node-option values, and the tool versions of Fix 4.
- **Fix 6 — the wart:** the "Verify the join rendered nothing" step now runs `if: always()`, so the zero-render proof is read even after a red join.
- **Smoke run 47101701608 — POST-MORTEM (recorded before the retry):** plan ✓, 7/7 renders ✓, hostile-plan probe ✓ (refused at `invalid int`, nothing built), zero-chunk probe ✓ — but the join refused 3 of 7 chunks on input-hash mismatch. Evidence (downloaded artifacts): the refused and carried chunks bind the SAME plan_hash (0480e635…) — Fix 3 held — and the ONLY differing encoder entry between a carried and a refused chunk is `<env:renderer>`. Root cause: the hardening had put the runner image (ImageOS/ImageVersion) INTO the fingerprint; GitHub's runner pool is heterogeneous during image rollouts, so chunks rendered on a different image build than the join's could never carry — the image is not a render input. Fix: the image is recorded in the join evidence only (the timings sidecar, as this entry's Fix 4 states), never fingerprinted — a standing test now pins fingerprint invariance to ImageOS/ImageVersion. Tool versions stay bound (they ARE render inputs). The fingerprint's components are now also recorded in the run record's build graph, so a future mismatch is decomposable from artifacts instead of inferred from a bare hash. The "verify join rendered nothing" step, now `if: always()`, correctly reported "nothing was proven" for the refused join.
- **Hardening smoke re-run (47103512418, @ 8ee6d5f):** plan ✓, 7/7 renders ✓, plan.json validation ✓ in every job, hostile-plan probe ✓, zero-chunk probe ✓, join carried all 7 chunks rendering zero (verify step, now `if: always()`, ran and passed), all five join proofs PASS with seams frame-exact over 5,904 frames, and check_render recorded exactly run 3's 12 known item-6 FAIL lines and nothing new — the route is hardened and the smoke verdict matches run 3's shape. Full record: `runtime/actions-smoke-report.md` (hardening section).

## 2026-12-03 — Template-expansion rules recorded under C35 (شورا 2026-12-01)

- **Why this entry exists:** the template-expansion rules were adopted by the شورا on 2026-12-01 (unanimous, owner confirmed) but were never recorded in DECISIONS — they lived in the council vote and in uncommitted runtime synthesis. Under RULES.md C35 a permanent rule exists only once it is recorded here, so as of the two repo-connected verifications of 2026-12-03 the rules were not legally in force. They are recorded now, unchanged, and bind from this entry.
- **The rules:** (1) new templates arrive only through the v2.12 additive programme — new names and contracts; existing templates are never modified in place. (2) One admission per window. (3) Each admission is demand-pulled: it is pulled by a verified claim in a real episode's ledger, never by the template's availability. (4) A candidate is never on a real episode's critical path — no episode waits on, or is blocked by, an unadmitted template. (5) Sunset: a template unused for 6 episodes after its admission leaves the active set.

## 2026-12-03 — AnimatedLineChart admission revert: the reason, recorded after the fact

- **The gap:** the AnimatedLineChart admission landed on main (`8f407e28`, `eba73192`) and was reverted (`3915cafa`, `39d045fb`, 2026-12-02). Neither revert body gives a reason, and no DECISIONS entry recorded one — two independent repo verifications (2026-12-03) confirmed the reason exists nowhere in either repo. It is recorded here, after the fact, so the re-landing condition is a decision of record and not runtime-only knowledge.
- **The reason:** the admission's integrity depended on the closed-packet receipt mechanism. That mechanism was designed (the Surface-3 receipt properties named in the 2026-12-03 adjudication-hardening entry) but not built; landing the chart on main ahead of it left the admission resting on an integrity mechanism that did not exist. The revert was the programme decision recorded in `runtime/v212-shora-synthesis.md`: the admission comes back only with the mechanism it depends on.
- **Re-landing condition:** re-landing waits on the closed-packet receipt build, and the re-landing change must carry with it: the friction-258 `band_none` fix (the validator self-contradiction a document-backed chart hits — F4 requires `band_none`, the chart's strict grammar rejects it), a document-backed chart golden (the admission goldens were photo-backed, which is how the contradiction escaped the lab), and the E13+ BarChart ban record. Until re-landing, AnimatedLineChart is admitted on `episode/e13` only; main's 19 contracts stand as counted in C1 of the 2026-12-03 verifications.

## 2026-12-03 — Lab screening adopted (شورا 2026-12-03): the lab screens, admission stays one at a time

- **شورا basis:** the owner's proposal (2026-12-03) to test every unused template in one synthetic "lab episode" instead of waiting a full episode per change, attacked and verified by two repo-connected voices against the live repos plus the coordinator's synthesis. Both verifications returned ADOPT WITH AMENDMENTS; this entry records the amended form. The recorded lab-episode rule (`docs/STYLE-AND-NICHE-CHANGE.md`, DECISIONS 2026-11-27) is scoped to style/niche changes and does not by itself license this use — this entry is the licence, with its own terms.
- **What the lab is:** a synthetic episode may SCREEN many candidates together in one short film. Its output is "screened", never "ready": screening earns a candidate nothing but knowledge. Admission stays one template at a time under the template-expansion rules recorded above (additive, demand-pulled by a verified claim, never on a critical path, sunset) — a lab pass does not admit, batch-admit, or pre-admit anything, and "ready" is earned only by a candidate surviving its first real episode under probation.
- **The lab runs on real inputs, not the synthetic flag:** the lab must NOT use the validator's synthetic pool flag — a `synthetic` pool relaxes the asset/narration shared-word threshold and exempts DocPage from comparison with the asset's real aspect (`validate_shotlist.py`), so a lab run under it would prove less than a real episode demands. The lab uses real document scans, real photos, and real-cadence narration (real script density) run through real ASR, so document geometry, face checks and word-sync are genuinely exercised.
- **N/A honesty:** every gate that goes N/A or is omitted on the synthetic episode (face-overlap with no photographic faces, X5/X7 and claim binding against a self-written corpus, Gate 1 topic/comparison, final_package P1–P7, the stability counter) is listed in the lab record with checked-item counts. An N/A or an exemption is never reported as a pass.
- **Shared-code fixes leave the lab:** any fix a screening surfaces in shared code (the chart dispatcher, shared layout sets, the validator) exits the lab as its own separate C35-recorded change, with all prior goldens re-proven — the lab never modifies an existing template in place.
- **Screening results expire:** each screening result binds to the library commit and the gate versions it ran under, and is void when either changes (the lab-v29 precedent: its inputs were later found NOT smoke-eligible as the gates moved).
- **Exclusions:** the 8 Remocn components dropped by decision (DECISIONS 2026-11-21 — CandleRally, StockScrub, TickerTape, TreemapSplit, VersusSplit, RedlineMeasure, MarkerHighlight, QuoteHero) stay excluded from screening; reviving one needs a new decision, not a lab slot.
- **Packets:** lab packets stay off main's ledger — tag-pinned, like `packet-lab-v29` — so a screening can never be mistaken for a sealed episode record.

## 2026-12-03 — AnimatedLineChart RE-LANDED on main: the re-landing condition is satisfied

- **What landed:** branch `v212/chart-admission`, rebuilt on main @ 21eeaba — the two reverted admission commits re-applied verbatim (40d882c, 41fef85), then the re-landing change (fb19392: band_none + A3 code; 3456ff4: the document-backed golden + coverage; this entry).
- **Condition check, against the 2026-12-03 revert-reason entry above:** (1) the closed-packet receipt build is landed on main @ 21eeaba, CI green, the receipt-verify chain fully proven in CI (run 47165945561); (2) the friction-258 `band_none` fix is carried in its root form — the declaration admitted in the contract (contracts.json `band_none_declaration`), the validator's whitelist and the builder's PROP_KEYS; (3) a document-backed chart golden is carried — G-AnimatedLineChart-Doc (Series A over doc-b3c3-statute-sec3.jpg, `band_none` declared), with the F4/grammar pair as standing tests and an edge-grid case (grid 80/80); (4) the E13+ BarChart ban record returns with the admission (validator rule + the FROZEN_FORMAT_V1.md v2.12 section).
- **Also carried (flagged by E13's fix round for this landing):** the A3 y-axis inset — the plot's left edge insets by the widest tick label; on the golden series the labels previously crossed the plate edge by 3.4 px (Series A) and 57.4 px (Series B) and now land 8 px inside; both AnimatedLineChart goldens regenerated (golden_diff 0.609% / 1.477%).
- **Additive discipline held:** no existing template's code changed — the only builder touched is AnimatedLineChart's own new module; the other registered goldens re-rendered 0.000% except the environment noise recorded at the original admission (G-LineChart 0.033%, G-DualLineChart 0.272%; registry PNGs unchanged).
- **Friction record:** entry 258 itself stays on episode/e13's FRICTION_LOG (it is the E13 Gate 4 record and merges back with the episode branch); this entry is main's resolution record, so the number is not duplicated on main.
- **Probation:** unchanged from the admission — the template is on probation through its first episode (E13).

## 2026-12-03 — W7 (E11/E12 D6 receipt staleness): شورا ruling issued, evidence bundle built and PASSING, registration BLOCKED on a checker-mechanism gap

- **The wall, restated:** the AnimatedLineChart re-landing (above) edited `validate_shotlist.py` and `limits.json`; the sealed E11/E12 scene_sample D6 receipts hash-bind both files, so the ledger self-check reports both receipts stale (CI run 47178749211: 59 checks, 2 failures, 1 waived; every other job green). The published episodes are never rebuilt and never re-sealed.
- **شورا ruling (2026-12-03):** Xingchi Sol, Fable 5.2 and GPT-6.2 Astra (one voice family) each ruled ACCEPT WITH AMENDMENTS — grant waiver W7 as an evidence-backed waiver: exact scope binding (episodes, stage records, D6 receipts, admission commits, before/after file hashes), machine-checkable proof that no validation applicable to E11/E12 changed, the staleness finding kept visible as waived debt (never suppressed, receipts never marked fresh), fixed expiry 2027-03-03, no automatic renewal, no re-sealing, no rebuild. Basis classification: "hash staleness from a non-applicable additive admission" — explicitly NOT a general "additive changes are safe" exemption; future gate-code edits need their own evidence and ruling.
- **Evidence bundle (built, all proofs PASS):** `docs/ledger/waivers/W7/` — revisions.json (pre-admission 21eeaba; admission commits 40d882c + fb19392; admission revision 3fc2558; both receipts record the pre-admission hashes exactly); audit_structural_diff.py + audit-output.json (AST proof: removing exactly the enumerated additions — `import re`, the template name in three sets, the E13+ BarChart ban block guarded by episode >= 13, the single AnimatedLineChart grammar branch carrying the `band_none` whitelist entry — leaves an AST identical to pre-admission; limits.json deep-equal after removing the single added key); check_nonapplicability.py + nonapplicability.json (neither sealed shotlist uses AnimatedLineChart; every template used is known to the pre-admission validator; `band_none` predates the admission); run_replay.py + replay/ (dual-version replay: byte-identical VALIDATOR PASS outputs for both episodes at both revisions).
- **Why W7 is NOT registered here:** the register cannot carry this waiver today. `episode_state.py` reads `docs/exceptions-register.json` only for attestation waivers and for D15's dedicated machine path (`_d15_waiver_errors`); `_d6_machine_errors` never loads the register, and the only D6 staleness excusal (packet loud overrides) is sealed shut for these entries by the Batch-17 seal-time binding (`overrides_sha256: null` at seal; any overrides.json created now is inert — test B17-H5b). Probed empirically: a D6 register row changes the check output not at all. A register-only W7 would be a paper waiver and main would stay red. Remedies, for a fresh ruling: (a) build a D6 register-waiver path analogous to `_d15_waiver_errors`, bound to this bundle's identities, then register W7 on it; (b) restructure the admission's grammar/limits out of the two bound files; (c) revert the admission landing. Full record: `docs/ledger/waivers/W7/README.md` ("Mechanism finding").
- **Follow-up (parked, not part of this landing):** replacing whole-file hash binding with versioned/entry-level binding (Astra's condition) is a separate future architectural item.

## 2026-12-03 — W7 REGISTERED: D6 register-waiver path built (remedy (a)); four-file correction to the bundle above

- **Four-file correction (material):** the entry above states the admission edited two bound files. It edited FOUR: `build_stills_pack.py` and `src/layout.mjs` also changed, and both receipts bind them. They were never reported because the D6 trust check breaks at the first stale tool (validate_shotlist.py). The full receipt-bound surface was enumerated by hashing every bound file at 21eeaba and 3fc2558: exactly those four differ; every other receipt tool, deliverable-spec.json, deliverable_spec.py and face_overlap.py are byte-identical. The bundle is extended accordingly (revisions.json; audit_structural_diff_2.py + audit-output-2.json — AST proof for build_stills_pack.py, exact anchored-segment reconstruction for layout.mjs, PASS; run_layout_pack_replay.py + replay/layout-pack-summary.json — dual-version layout + stills-pack replay, PASS, reproducing the sealed manifest/manifest-540p/pack hashes). The two-file claim in the earlier entry stands corrected, not edited.
- **Remedy (a) built and approved by the coordinator:** `episode_state.py` gains a dedicated D6 register-waiver path (`_d6_register_waiver` / `_d6_waive_staleness` / `public_waiver_notes` scene_sample leg), analogous to the D15 path but bound to the mismatch itself: the row carries a `d6_staleness` binding (exact records + sealed preflight binding hashes, causing commits 40d882c + fb19392, ALL FOUR files' before/after hashes, evidence-bundle path + content digest) and the checker re-verifies every bound value at check time. A row binding only a subset of the four files is inert by construction. The path's first draft bound only the two reported files and could never have verified against the real surface — the surface check would have failed closed on the two hidden files; it was widened before registration. No existing checker behaviour is weakened: the `_d15` path is untouched, non-target BLOCKED items stand, and a stale_tool finding for any unbound tool stands.
- **Registration:** row W7 in `docs/exceptions-register.json` (rule D6, owner Nikita, expires 2027-03-03) with the matching `docs/STAGE_RULES.md` row (drift test green). W7 waives exactly the E11/E12 scene_sample findings; both checks print the WAIVED W7 line with the underlying four-file mismatch verbatim and the receipts remain STALE, never fresh. (Register numbering note: W6 lives on episode/e12 only and is not on main; W7 is the next free id here.)
- **Proof:** negative battery — 16 unit tests (scripts/test_episode_state.py, D6StalenessWaiver: subset binding inert, foreign path inert, tampered bundle byte, wrong before/after hash, expiry, wrong episode/record/preflight scope, staleness beyond the bound set, entry removed → BLOCKED returns, non-target items stand) plus the same six mutations probed against the REAL register entry (all fail closed; files restored byte-exact). Full episode-state suite 241 tests OK locally; the binding proof is the CI run on the landing (ledger self-check 0 failures, both findings WAIVED).

## 2026-12-03 — Lab template-fix programme: owner C35 freeze exception for Route A (shared machinery) + fix-design v2 adopted (ADOPT WITH AMENDMENTS)

- **Decision (owner, 2026-12-03 18:14 EST):** the owner granted a new C35 freeze exception for Route A of the lab template-fix programme — «استثنا را می‌دهم؛ اصلاح مشترک انجام شود» ("I give the exception; do the shared fix"). This entry is the C35 recording RULES.md requires: the build may not land on the oral grant alone, and this entry lands before/with the first Route A commit on branch `task/lab-fix-build`.
- **Scope of the exception — exactly seven files:** `TOOLCHAIN/FROZEN_FORMAT_V1/src/layout.mjs`, `TOOLCHAIN/FROZEN_FORMAT_V1/src/chart.mjs`, `TOOLCHAIN/FROZEN_FORMAT_V1/src/templates.tsx`, `TOOLCHAIN/FROZEN_FORMAT_V1/tools/validate_shotlist.py`, `TOOLCHAIN/FROZEN_FORMAT_V1/tools/check_render.py`, `TOOLCHAIN/FROZEN_FORMAT_V1/tools/build_manifest.mjs`, `TOOLCHAIN/FROZEN_FORMAT_V1/tools/still_preflight.py`. Any further file requires its own amendment to this exception. The exception covers ONLY the shared-machinery changes specified in fix-design v2 (amendments A1–A16): cue/anchor binding and its validator + render proofs, anchor-bound tolerances, the per-shot dual-resolution envelope derivation, the pre-layout face stage, the pixel floor, progression/freeze bounds, superseded-name refusals, and the shared disciplines v2 names. It does NOT authorize: any change to `limits.json` or `deliverable-spec.json` (hash-gated; mechanism constants ship as named code constants under this exception and are promoted into `limits.json` only at the E14 episode boundary — v2 A15); any change to a shipped template's own geometry, paint or timing (those fixes travel Route B, as successor templates under new names, one admission at a time); any change to a sealed episode record.
- **Why an exception was needed:** the freeze (FROZEN_FORMAT_V1.md:2839-2840; DECISIONS 2026-12-02 C35 entry) allows library change only for viewer-visible escapes in shipped episodes, and the 2026-12-02 exception covers three tool files only, with template bytes expressly NOT excepted. Route A changes shared template machinery in `src/` and the gate tools; the lab-screening entry's "shared-code fixes leave the lab" rule (2026-12-03) requires a C35-recorded change but creates no exception to the freeze. The شورا attack round on fix-design v1 (nine voices; synthesis in the lab packet, `docs/ledger/task/lab-screen-2026-12/build/synthesis.md`) proved the gap; the owner closed it with this grant.
- **Corrected inventory the programme builds on (v2 §0):** two of the eight screened templates HAVE shipped — MoneyFlow (E8 shot E8_12, sealed; E9 ×1) and SlopeChart (E9 ×1, published). The protected in-use set for every golden-preservation proof is six names: LineChart, BarChart, AreaCompare, AnimatedLineChart, MoneyFlow, SlopeChart. Per-element paint timing already exists (`templates.tsx` `stag(i,n)`), index-derived and not cue-bound; labels ride one global fade (`(u-0.55)/0.45`) — that is the defect the mechanism fixes. The mapped finding set is 26 distinct accepted/partial items, not v1's 17.
- **Adoption:** fix-design v2 (`docs/ledger/task/lab-screen-2026-12/build/fix-design-v2.md`, amendments A1–A16) is adopted as the programme spec, verdict ADOPT WITH AMENDMENTS (the attack round's verdict). Proof standard (v2 §0.5): multi-frame goldens at reveal start/mid/end for every chart golden, frame-by-frame re-renders of the sealed shipped chart shots (E8_12; E9's MoneyFlow and SlopeChart shots; the E10/E11 chart shots), manifest-JSON identity for non-mechanism payloads (byte-identity is this programme's own stricter bar, checked on manifest JSON — golden_diff drifts on zero-code re-renders), adversarial payloads that fire every data-branching branch the programme touches, and a planted failing fixture for every new check. Successors are named original + "2" and are admitted one at a time; a superseded original is refused for new episodes by episode number (the E13+ BarChart-ban pattern, v2 A3). No episode may use a successor before the A15 limits promotion lands at the E14 boundary; the lab may.
- **Sequencing (v2 A15):** Stage 0 baseline + this record; Stage 1 Route A shared mechanism with its proof set; Stage 2 the eight successors, one at a time; Stage 3 lab-2 re-screen on fresh (off-specimen) data with the pass bar of v2 §4.5 as amended (zero accepted template-level findings; lab-only classifications fixed in advance by finding ID: M7, M15 specifics, M18's authored strings).

## 2026-12-03 — Architecture audit: SIMPLIFY IN PLACE; closed packets are hash-only; D6 direction reversed (migration step 2)

- **شورا basis:** seven independent audits of the production architecture (2026-12-03) converged 7/7 — simplify in place; do not rebuild the production engine; do not expand the control apparatus. The production spine (templates; layout that throws at build; the validator and stills; claim and quote checks; single-take voice; owner viewing) and lab screening are kept whole — they hold the only real catch record. The owner's governing caveat binds the whole programme: effectiveness and usefulness outrank simplicity — no control with a proven catch record is cut. Synthesis of record: `runtime/architecture-audit-2026-12/synthesis.md` (with per-audit deltas in the same folder).
- **The D6 direction is REVERSED.** The in-flight build — extend the D6 waivable surface to five files and register one combined waiver superseding W7 — is stopped and does not land. It treated the symptom: a closed episode blocked because today's gate code no longer matches its receipts. The same wall was hit three times independently (the AnimatedLineChart re-landing, the lab-fix Stage 1 edit to `still_preflight.py`, and this audit round), and the surface is the wrong unit anyway — the receipt-tool list omits imported helpers (`number_normalizer.py`, `check_runner.py`), so any hand-maintained file list leaks. The amended ruling and its Codex attack-check are archived in `runtime/lab-fix-2026-12/` as the record of why.
- **What this change does (migration step 2):** closed/published packets — the nine records listed in `docs/ledger/closed-packets.json` (E1, E3–E8, E11, E12; every published episode with a record on main) — are verified by their recorded artifact hashes ONLY. `episode_state.py`'s shared check set returns empty for a listed record; the verdict is carried by verify_stage's hash family (the stage artifact's recorded SHA-256, the whole-record artifact re-hash, the seal chain, date and receipt-chain order) — none of which reads today's gate code. Recording into a closed packet is refused: a closed packet is never rewritten. A record not listed is open and keeps the full check set, unchanged. When a future packet closes, its path is appended to the list in the same change that records the closure.
- **Register reduction, same change:** rows W5 (RELOCATION) and W7 (D6 staleness) are REMOVED from `docs/exceptions-register.json`, with the mirrored rows removed from `docs/STAGE_RULES.md` (drift test green). No new waiver row is added — the E12 voice pass and the E11/E12 scene_sample passes now stand on the packets' own hashes, not on any exception; the ledger self-check's waived count goes from 1 to 0. The editorial rows W1–W4 remain as plain decisions. The register's numbering collision is fixed: the reasons of W1 and W2 cited a second, internal E1-review numbering ("waiver W7" / "waiver W8") that collided with the register's own W7 — they now read "E1 review waiver 1 of 2" / "2 of 2" in both renderings. The D6 staleness and relocation CODE stays in `episode_state.py` for open packets (an open packet whose receipts go stale re-runs its preflight; it no longer has a register row to stand on) — machinery removal is migration step 7, not this step.
- **Planted proof (the attack becomes the standing test):** unit class `ClosedPacketsHashOnly` (scripts/test_episode_state.py) — the closed list names real records; every closed packet verifies hash-only at every recorded stage; with the rule set rigged to raise, a closed verdict still passes (the verdict path never consults today's gate code); a tampered artifact hash and a broken seal chain are still caught by the hash family; recording into a closed packet is refused with the record's bytes unchanged; fixture (unlisted) records are never closed. Branch experiment, run before this landing: a comment appended to `TOOLCHAIN/FROZEN_FORMAT_V1/tools/still_preflight.py` on the build branch, the ledger self-check re-run — 59 checks, 0 failures, 0 waived, identical to the unedited run; the edit was then reverted (it is not part of this change). Before this change the same class of edit produced the 2 D6 failures.
- **Corrections to the coordinator's own brief, recorded with this programme (synthesis §9):** (1) "charts must move linearly" was never the recorded rule — the written rule is ease-out with overshoot forbidden, and the library's critically damped spring cannot overshoot; the spring is not a defect and no successor work may cite a "linear rule". (2) The register inventory was misstated in the audit brief (main held W1–W5 + W7, with the colliding W7/W8 numbering inside W1/W2; W6 lives on episode/e12) — the register file is the source of truth. (3) "Nobody noticed CI" was structural, not a lapse: CI only ever ran after landing (0 PRs ever) — PR-gated landings are migration step 3 and may need the owner's hand on token scope/settings.
- **Language correction, permanent (synthesis §4):** the seals are unkeyed SHA-256 hashes. They detect change against a trusted reference; they authenticate nothing and are not tamper-proof. No document may describe them as tamper-proof.
- **Remaining migration steps (synthesis §10):** 3 — PR-gated landings + red notification; 4 — H1/H2 regression tests generalised to every remaining binding list; 5 — upload-hash binding (the uploaded file's sha256 must equal the checked file's); 6 — lib-2.12 (the six remaining chart successors finished as ordinary library work, not under freeze-exception rulings); 7 — seals/era simplification (era logic and the unused Ed25519 layer removed). Steps 3–5 are independent once this step lands.

## 2026-12-03 — Architecture audit migration step 5: the upload is bound to the checked file

- **The hole (audit-6, attack #1; synthesis §8):** the uploaded file's SHA-256 was not tied to the checked file. `cmd_upload` took no state input for the video itself (the record was consulted only when captions were bound), hashed the file only AFTER the upload finished, and stored that single hash; an upload record written any other way carried no checked-file hash at all, and `set-visibility` never asked for one. A file swapped between the final check and the upload went up under the checked file's identity, and no record showed two hashes that could disagree.
- **What this change does:** in `TOOLCHAIN/SYSTEM/scripts/python/youtube_upload.py` — (1) a new resolver `checked_deliverable_sha256(state_path)` verifies the full_render stage and reads the checked file's recorded hash through the one existing resolver (`sealed_deliverable_sha256`); it is identity, not approval (no final_package, QC or ruling judgement), and it refuses when the record does not verify or carries no deliverable hash — a missing recorded hash is a refusal, never a pass (INV-1). The checked hash needed no new recording point: it already lives inside the sealed full-render record document. (2) `cmd_upload` with `--state` hashes the file BEFORE the upload and refuses, before any network call, when it differs from the checked hash; the upload record now stores `video_sha256` (the file sent, hashed before the upload began — previously hashed after it finished) AND `checked_sha256` (null, stated on the record's face, when no `--state` was given). The viewing doctrine is untouched: no approval is read or taken on this path. (3) `cmd_set_visibility` refuses an upload record that carries no `checked_sha256`, one whose checked hash differs from the sealed deliverable hash, or one whose own two hashes disagree — so an unbound upload can be viewed but never scheduled. (4) The visibility record stores `checked_sha256` AND `uploaded_sha256` alongside the existing fields, so equality is visible in the publication record itself. `verify_state_record`'s report gains `checked_sha256` (the sealed deliverable hash it already establishes). No episode_state machinery, register row or closed-packet behaviour changes; no new waiver.
- **One recorded doctrine narrowed, deliberately:** v2.12 item 2's re-pin said a named `--state` on upload "is consulted only when --captions binds captions to the seal", and fixture B10-2 asserted an unreadable state path is tolerated. That tolerance is exactly the decorative binding this step exists to kill, so B10-2 now carries a real (hand-sealed) state record for its legal-`--state` leg and a bogus-path refusal leg; its pinned point — no flag combination makes an upload public — is unchanged. The batch10 fixture upload record and the B17C-3.9c fixture record carry the `checked_sha256` their honest paths always implied.
- **Planted proof (the attack becomes the standing test):** unit class `UploadBindingTests` (scripts/test_youtube_upload.py), driven end-to-end against real sealed records — the checked file uploads with both hashes equal in the upload record; a swapped file is refused before any network callable runs; a missing state record is refused; a real set-visibility shows `checked_sha256` == `uploaded_sha256` in the visibility record; an upload record with no checked hash is refused with no update call. Two ordering tests pin the same refusals at the seam level, and B10-5 asserts both hashes in the real CLI's visibility record.
- **Scope note:** E11–E13 were published by the packet publication-record route and are closed history (hash-only since step 2); this binding governs the tool route from E14 on, which is where the synthesis places it (step 5's proof names a normal E14 upload).

## 2026-12-04 — Architecture audit migration step 7: the unused Ed25519 receipt layer is removed; era logic is KEPT on proven live use; seals stand as sha256 + stage order

- **The Ed25519 packet-receipt layer is REMOVED — non-use verified first, per the deletion discipline (no blind deletions).** The v2.12 receipt build (phases 1–2; phase 2 = commit 925c498) shipped a DSSE/Ed25519 closed-packet receipt system: a Merkle-root receipt library, an operator CLI, a production keyring, a signed revocation chain, CI attestation production and a `receipt-verify` CI job. The audits' claim — built, never consulted, 0 receipts issued — was re-verified against the code and the full history before anything was deleted: (1) across ALL git history (`git log --all --diff-filter=A`), the only files ever added under `receipts/` and `keys/` are `keys/receipt-keyring.json` and the empty `receipts/REVOKED.jsonl`, both in the build commit itself — no `*.receipt.json` was ever added on any branch, so zero receipts were ever issued; (2) `episode_state.py` contains no reference to `packet_receipt` — the seal path never consulted the layer (grep-verified); (3) the layer's only consumers were its own parts — its CLI, its two test modules, the CI `receipt-verify` job, and one file-classification row in `TOOLCHAIN/tests/test_rules_docs.py`. Nothing else in either repo references it (Studio: none; `TOOLCHAIN/run.py`: none; the pre-push hook: none). Removed in this change: `scripts/packet_receipt.py`, `scripts/packet_receipt_cli.py`, `scripts/test_packet_receipt.py`, `scripts/test_packet_receipt_cli.py`, `keys/receipt-keyring.json`, `receipts/REVOKED.jsonl`, the `receipt-verify` job in `.github/workflows/ci.yml`, and the classification row for the deleted chain file. Historical mentions of the receipt-verify job in build records (FROZEN_FORMAT_V1.md, lab records, waiver readmes) are history and stand as written. The owner's private key file (`~/workspace/user/files/Receipt-Ed25519-Key.pem`) is untouched and stays where it is; no code refers to it now. Closed packets do not miss the layer: since step 2 their verdict is the seal chain's hash family, which never read a receipt.
- **Era logic is KEPT — a recorded deviation from synthesis §4/§10 step 7, on proven live use.** The synthesis grouped "era logic" with the dead machinery; the evidence does not support removing it. The era apparatus is the recorded owner rule of 2026-11-22 — a hard rule adopted after a stage entry was sealed does not retroactively invalidate that entry — implemented as date/version-keyed applicability (`RULE_EFFECTIVE_DATES`, `GOVERNANCE_CUTOFF`, `LEGACY_CUTOFF`, the cold/stills review cutoffs, `SINGLE_TAKE_FROM`, the `LIBRARY_RELEASES`-derived `PROOF_FROM`/`FINAL_GATES_FROM`, `D12_MEASUREMENT_FROM`) plus content-derived era discrimination (`_is_receipt_era`, `_is_face_era`). Live use, proven: E13's packet is OPEN (it sits on episode/e13, is in no closed list, and that branch carries no closed-packets list at all) and its scene_sample entry is dated 2026-12-03; `D12_MEASUREMENT_FROM` = 2026-12-04 exists precisely so that entry keeps the attestation form instead of being retro-failed by the measurement rule. Removing the era keying would retro-fail a published episode's open packet — the same harm class step 2 ended on main, moved to a branch. Standing test classes pin the behaviour (`EraVoiceCeiling`, `DateGovernance`, `D12Measurement` — including `test_pre_era_entry_keeps_the_attestation_form` — `ColdReviewGate`, `StillsReviewGate`, `NaRestriction`), several of them born as red-team/harvest attack fixtures; deleting the machinery would delete the standing tests with it. What step 2 changed is the blast radius: closed packets never reach the era paths (their verdicts are hash-only), so the era machinery no longer holds published history hostage — what it still guards is open packets carrying older-shape entries. Under the deletion discipline (proven use stays), it stays. Precondition for any future removal, recorded so it is not re-litigated from scratch: close or migrate every open old-shape packet first, E13 included, and re-run the attack fixtures against whatever replaces the era floors.
- **Kept, with reasons — systems that share vocabulary with the removed layer, not machinery:** `TOOLCHAIN/SYSTEM/scripts/python/artifact_security.py` is a SEPARATE Ed25519 system (detached owner authorization for the front/handoff machinery), imported by `channel_contract.py`, `manual_chat.py`, `module_acceptance.py`, `owner_setup.py`, `owner_state.py`, `project_workflow.py`, `research_bridge.py` and `scoped_requests.py` and pinned by the SYSTEM tests — live, and not part of the packet-receipt build. `TOOLCHAIN/SYSTEM/scripts/python/v31_gate_receipts.py` (v3.1 gate receipts) shares no code with `packet_receipt`. The seal chain's hash family itself (`state_sha256`, the `prev_digest` chain, per-artifact SHA-256, stage order) is the sha256 + stage-order core the synthesis keeps — it is what closed-packet verification runs on, and it is unchanged by this step.
- **Language rule, restated and grep-verified (synthesis §4):** the seals are unkeyed SHA-256 hashes. They detect change against a trusted reference; they authenticate nothing, and no document may describe them as tamper-proof, immutable or signed. The grep for this step finds no live claim to fix: the only "tamper-proof" occurrences in live docs are denials (`TOOLCHAIN/RULES/channel-execution.md`: "Local hashes are not a tamper-proof signature"; `TOOLCHAIN/RULES/production-readiness.md`: "not a claim of tamper-proof enforcement") and the step-2 correction entry itself; `episode_state.py`'s own documentation already states the distinction. Historical entries stand as written.
- **Proofs on this change:** unit suites (`scripts.test_episode_state` + `scripts.test_youtube_upload`) 354 tests OK — the count is unchanged, the receipt suites were separate modules run only by the removed CI job; rules-docs suite 12 tests OK (the deleted chain file's classification row removed with it); ledger self-check 59 checks, 0 failures, 0 waived — identical to the pre-change baseline. Migration step 7 is the last build step of the synthesis plan; step 3's PR-gating outcome stands as recorded in `runtime/architecture-audit-2026-12/step3-note.md`.

## 2026-12-04 — v2.12 item 9 landed: the preflight's ASR stream is bound to the sealed alignment (post-audit cleanup chain, item 2)

- **The recorded spec.** Item 9 as adopted in the v2.12 شورا synthesis: the independent-alignment check goes ON in production preflight; as amended in the same synthesis — preflight must bind + verify the actually-consumed stream against the sealed alignment, with a negative control (a swapped alignment must FAIL). Until today the check existed only inside episode-side derivation scripts (the lab's and E13's `make_corrected_asr.py` cross-check the raw master at derivation time); `still_preflight.py` itself consumed whatever `--asr-words` file it was handed, stamped its hash, and audited it — a different stream than the sealed one would pass whenever its timings happened to line up (the E11/E12 defect class the item names).
- **What this change does.** `still_preflight.py` gains an asr-binding layer that runs before every other layer, on a single read of the stream bytes (executed == verified == stamped, INV-2; the word-sync layer reuses those bytes). `--alignment` (the sealed `narration-alignment.json`) follows the F-39 doctrine exactly: absent → PREFLIGHT INCOMPLETE, exit 3, no record. The consumed stream binds in one of two modes: **master** — its sha256 IS the alignment's `asr_sha256`; **derivative** — a corrected stream, binding only through its derivation log (explicit `--asr-log`, else the `<stream stem>-log.json` sibling), whose `raw_asr_sha256` and `sealed_alignment_asr_sha256` must both name the sealed master and whose `item9_crosscheck` must be PASS (the shape the episode correctors already write). Any broken link FAILs at asr-binding, before layout or geometry spend work on unverified timings. The record gains `asr_master_sha256`, `asr_binding` (the mode) and `asr_correction_log_sha256` (null in master mode); `asr_words_sha256` is unchanged and remains the consumed (derivative) hash.
- **Negative controls, standing.** New suite `TOOLCHAIN/FROZEN_FORMAT_V1/tools/asr_binding_negative_tests.py` (7 cases, all PASS): GOOD master, GOOD derivative; BAD missing `--alignment` (INCOMPLETE, exit 3); BAD swapped alignment (the spec's named control); BAD derivative with no log; BAD log naming a different master; BAD log without a PASS cross-check. Every in-repo preflight caller fixture was migrated to the binding (batch1, batch14, batch17_a, preflight / asset-mix / window-gates negative suites): each writes its own sealed alignment for its fixture stream and passes `--alignment`; the window-gates missing-`--asr-words` case supplies the alignment for the same reason it already supplied the narration — the missing stream, not the binding, is that case's variable.
- **Scope notes.** The interpolated-token half of the synthesis's item-9 text (flagging in the cue data, >2%-per-segment FAIL) is NOT part of this landing: it lives on the derivation side, where the correctors already record `interpolated_tokens` in the derivation log; no preflight-side threshold is invented here. `still_preflight.py` is a receipt tool — its hash changes with this landing; closed packets are hash-only (migration step 2), so no published record re-opens, and no open packet carries a preflight receipt yet.

## 2026-12-04 — X7-A3 narrowed: only a negation that governs the quoted span flags (post-audit cleanup chain, item 3)

- **The recorded spec.** The queued checker item from the 2026-12-02 verification round (this file, E10 adjudication): narrow the X7-A3 negation check so it flags only negations that govern the quoted span; controls — E10's "administrative problems" sentence must pass, a genuine negation loss must still fail; two implementations carry the heuristic (the episode-state core's X7 quote-plan check and the frozen `validate_shotlist.py`). No historical packet is rewritten and no episode is re-rendered for this item.
- **What this change does.** The scan now lives in ONE place: `validate_shotlist._dropped_negation` expands the aligned run to its sentence bounds exactly as before, splits the sentence into clause segments (a segment ends after a token carrying , ; or : punctuation, or at a standalone dash token), and returns the first dropped negation that sits in a segment the run itself touches. The validator's `negation_check` and episode_state's `_quote_plan_errors` both call it — the state core's inline copy of the scan is deleted, so the two carriers cannot drift apart again. A negation in another clause of the same sentence (the E10 shape: the "not" of the main clause vs a quote inside a subordinate reason phrase the comma closes) no longer flags; a same-clause loss (the E8_59 shape) still fails.
- **Controls, standing.** Validator battery (`fix2_validator_negative_tests.py`): the pre-existing A-F2 pair (same-clause drop FAILS, kept negation passes) plus the new E10 control — quote "administrative problems" against "The Treasury said that, because of 'administrative problems,' it could not meet the call within twenty-four hours." passes. Episode-state suite (`QuotePlanWiring`): the pre-existing same-clause drop test plus `test_other_clause_negation_passes` on the same E10 sentence. The v2.7 consolidated battery reads 52/55 on this tree and 52/55 on the un-narrowed baseline (identical three suite-level failures — local environment path errors in the window_gates/preflight battery entries and one trust-model case; pre-existing, unrelated). Ledger self-check unchanged: 59 checks, 0 failures, 0 waived.
- **Residual limit, recorded honestly.** Governance is clause locality, not parsing: a negation separated from the span only by a parenthetical comma pair ("It was not, as the record shows, a refusal…") now passes. That is the recorded trade of the narrowing — the alternative was the clause-blind rule whose only corpus firing was a proven false positive.

## 2026-12-04 — B15-H H8 faststart plant fixed at its cause: the fixture file carried a second, unplanted media defect (post-audit cleanup chain, item 5)

- **The failure.** `scripts/test_v211_batch15_h.py`, plant `media.faststart`: the moov-last file FAILed media under the shipped spec (as planted), but the `media.faststart=false` mutation did not flip the media leg to PASS. The gate code was never at fault — with the mutation applied, the faststart failure disappears from the leg's output; what kept the leg at FAIL was a second failure the fixture file carried all along: `stream start offset |0.0667 − 0.0000| = 0.0667s > parity bound 0.050s` — the Batch 16 start-offset shape. The plant was therefore doubly dishonest: its first leg passed partly for the wrong reason (the leg would have FAILed even with no faststart check), and its second leg could never pass.
- **Root cause.** The one-shot `_noise_mp4` encode cannot produce a file whose only media defect is moov placement. With B-frames, the muxer writes the x264 encoder delay as a video stream start offset (66.7 ms at this recipe's settings); with `-bf 0` / zerolatency it instead stretches the first frame interval by the AAC priming (21.1 ms), tripping the fps and frame-grid legs; stream-copy remuxes re-derive the offset from the B-frame DTS structure, and the muxer normalises audio starts to 0 in every construction tried (six constructions measured before the fix — the evidence trail is the helper's docstring in the suite).
- **The fix (fixture construction only; no expectation changed, no gate code touched).** New helper `_moov_last_mp4` in the same suite builds the plant file the way production builds a deliverable: video encoded alone with `-bf 0` (no reordering delay, no second timeline to compensate against), audio encoded alone as ADTS with the priming frame dropped (render_chunks' priming-frame drop in miniature), then a stream-copy mux with `-use_editlist 0` and no faststart flag. Measured on the built file: both streams start at 0.000000, the frame grid is uniform, no edit list, moov after mdat — under the shipped spec the media leg FAILs with the faststart failure as its ONLY reason, and under `media.faststart=false` it PASSes. The full B15-H suite reads ALL PASS.

## 2026-12-04 — A15 promotion landed: the mechanism constants live in limits.json; "the marker threshold" struck by ruling; check_render's MECH_* stay OUT

- **The order and the block.** Fix-design v2 §4 (A15) sequenced the mechanism constants: named code constants under the Route A exception, lab-2 proof, then promotion into limits.json at the E14 episode boundary — no episode may use a successor before the promotion lands. At the E14 boundary the promotion stopped on a record defect (E14 friction log, 2026-12-04): §4's list orders promotion of "the marker threshold", a constant that does not exist, and the lab record's "MECH / MECH_*" phrasing left check_render.py's seven proof constants undecidable in-or-out. Both questions were ruled by the coordinator as design authority; the ruling was put to Xingchi Sol via the Codex route as the شورا check with the full evidence packet (runtime/e14/a15-codex-packet.md) — the run died on the gateway (reconnect failures, then "rate limit exceeded: Upstream rate limit exceeded", empty answer) and, per the standing 429 hard-stop rule, was not retried. The ruling below therefore stands on the coordinator's proposal with the check recorded as NOT RUN; it may be revisited if a later check refutes it with evidence.
- **Ruling (a) — "the marker threshold" is struck; the stub width is promoted.** You cannot promote a constant that does not exist. The phrase occurs in exactly one place in the repo — the A15 list itself. A5's prose third band ("painted width ≥ MIN_PAINT_PX but small enough to read as absence → marker treatment") was never implemented and never quantified: shipped layout marks only value == 0 (the M16 zero marker) and refuses 0 < width at 540p < MIN_PAINT_PX_540; A5's own summary-table row names only those two behaviours. The band is recorded here as an UNIMPLEMENTED DESIGN NOTE, not a constant: if it is ever wanted, it is a successor-revision design task that must first quantify "small enough to read as absence". What the code actually carries — the zero-marker stub width, an unnamed literal `14 * s` at layout.mjs (TimeBreakdown2 M16) — is a real value and was promoted with the rest as `zero_marker_stub_w_px_at_1080` (14), consumed as `MECH.ZERO_MARKER_STUB_W_PX`.
- **Ruling (b) — check_render's MECH_* proof constants stay OUT of limits.json.** REGION_SETTLED_MAD, REGION_ARRIVED_MAD, MAGNITUDE_RTOL, INK_THRESHOLD, LABEL_ASSOC_TOL_PX, LABEL_TOUCH_GAP_PX and GROUP_OVERLAP_FRAC are the independent checker's own proof thresholds: they decide whether rendered pixels prove what the builder claimed. limits.json is the design contract the builder and the pre-render validator are gated by; moving the checker's thresholds into the builder's contract would let a contract edit silently loosen the proof that exists to catch the builder (gates computed independently of the builder). §4's normative enumeration never listed them; the lab record's "MECH_*" phrasing was shorthand, and its carry-forward section is corrected by this landing. They remain named constants in check_render.py.
- **What landed.** `src/limits.json` gains a "mech" section with the 12 mechanism constants at their shipped values (early_tol_s 0.25, label_late_tol_s 0.2, draw_cap_s 2.5, min_reveal_s 0.35, tail_max_s 3.0, freeze_max_s 3.0, shot_lateness_budget_s 1.0, elements_per_cue_cap 4, min_paint_px_540 3, distinguish_min_px 4, plate_min_occupancy 0.6, waterfall_col_max_px 260) plus zero_marker_stub_w_px_at_1080 14; `src/limits.mjs` regenerated by tools/sync_library.py (the toolchain's own generator). `src/layout.mjs`: the MECH block is now references into LIMITS.mech — no literal values remain — and the M16 stub reads MECH.ZERO_MARKER_STUB_W_PX. `tools/validate_shotlist.py`: its seven mirrored constants load from the gated file (module-level load from the default limits path; main() rebinds them from the --limits file actually loaded and fails closed if that file carries no "mech" section). No value changed anywhere in the move; limits.json "version" stays "2.10" for the same reason — this is a relocation at the sanctioned boundary, not a format change, and golden identity is its proof.
- **Proofs on this change:** unit suites (scripts.test_episode_state + scripts.test_youtube_upload) 355 tests OK; ledger self-check 59 checks, 0 failures, 0 waived; labfix suites ALL PASS (validator / layout / check_render / face-stage negatives and all eight successor suites); lab-2 fixtures ALL PASS (incl. F-D, the A5 floor on TimeBreakdown2); edge grid PASS; rules-docs suite 12 tests OK. With this landing the A15 order is discharged: episodes may use the lib-2.12 successors under their pinned library_version.

## 2026-12-04 — Root-fix gates: the zoom-framing gate and the EndCard gate (owner order after the two E14 catches)

- **The root cause, one sentence for both defects.** E14's Gate 4 passed every machine check while (1) two portrait shots zoomed onto the neck/chin (E14_01 Cleveland focal y 0.48; E14_61 Morgan) and (2) the closing EndCard promised "THE PANIC OF 1907" — already Episode 3 — when the next unproduced topic was the Bank Holiday of 1933. Every existing check compared the artifact against the design's own outputs (the spec's focal against the spec's framing, the card against the shotlist that carried it); no check compared the artifact against an INDEPENDENT record (the recorded face's eye band; the series' published catalogue and production queue). The 1907 defect had additionally been flagged in writing during E12's topic prep and recurred anyway: a standing lesson held as prose does not bind. Both fixes are therefore gates that fail closed, not new prose.
- **Gate 1 — zoom framing (`TOOLCHAIN/FROZEN_FORMAT_V1/tools/zoom_framing_check.py`, still_preflight layer `zoom_framing`).** For every full-bleed photo/map carrier whose camera moves and whose cover-fit overflows vertically, the dominant recorded face (largest derived height at the camera's end state; engaged at ≥ 0.25 of frame height) is judged through the face layer's own photo chain. Prong (a) EYE_TARGET: the frame centre at the settled end state, mapped into raw asset pixels, must sit at the eye height (YuNet landmark mean when `face_overlap.eye_path` trusts the landmarks, else the eye-band centre 0.355) within 0.25 face heights — Y only; X is composition. Prong (b) NATURAL FRAMING, added by the owner's refinement of the same day, which rejected the E14_61 cure (a re-crop centring the face so a centre-zoom "lands on the eyes") as gaming the measurement: (b1) END_FACE_FILL — the end-state derived face height must be ≤ 0.75 of frame height (E14's natural head-and-shoulders ends cluster 0.27–0.62; the disputed fills measure 0.94 / 1.11 / 1.24); (b2) START_HIDES_BODY — when the asset extends ≥ 0.10 face heights beyond the face box on a side, the start frame's visible window must reach beyond the box on at least one such side; (b3) ASSET_FACE_CROP — the recorded face box must occupy < 0.60 of the asset's height (E14's natural assets measure 0.02–0.35; the cure crop measures 0.82). Scope is declared in the module, never silent: static cameras, region (bbox) carriers, and the no-vertical-overflow class (banknote portraits — the focal y is a physical no-op there) are recorded OUT_OF_SCOPE with their reason; a missing asset or an unrunnable detector is INCOMPLETE (exit 3), never a pass.
- **Gate 2 — EndCard (`TOOLCHAIN/FROZEN_FORMAT_V1/tools/endcard_check.py`, still_preflight layer `endcard`; record `docs/series-catalogue.json`).** The catalogue is the canonical series record the check needed: `published` E1–E13 in order (E3 = Panic of 1907; aliases recorded where a published episode is known by another name — E7 "Ship of Gold", E9 "The Nixon Shock", E13 "The Gold Order") and the ordered `queue` of unproduced topics with their card titles, head = The Bank Holiday, 1933. Every titled EndCard in the shotlist must (a) match no published topic or alias and (b) equal the queue head's card_title (comparison normalised for case, punctuation and a leading "THE"). A titled card with a missing or unreadable catalogue is INCOMPLETE, never a pass; an EndCard with no title makes no promise and records NO_CARD, so lab and fixture preflights stay green. Maintenance point: the episode TOPIC stage updates the catalogue (docs/STAGE_RULES.md T5; the rule also lives in the catalogue's own `maintenance` field) — a committed topic leaves the queue (out-of-order commits move it to the head), publication appends it to `published`.
- **Seal side (H9 pattern, present-only).** still_preflight's receipt now also binds the two new gate modules, and the record's layers carry `zoom_framing` and `endcard` verdicts; `episode_state._d6_rootfix_errors` enforces each (layer, tool) pair ONLY when present — a present verdict must read PASS and its tool hash must equal the file on disk; exactly one half of a pair present is BLOCKED as stripped (the B17-2 pair-agreement rule). The new layers were deliberately NOT added to `D6_GATE_MANIFEST['receipt_layers']`: that would retro-block every record sealed before this fix, E14's included. Unit class `RootFixBindings` (6 tests) pins tolerated / clean / FAIL-verdict / stale-tool / stripped-tool / stripped-layer.
- **Planted proofs, standing (`TOOLCHAIN/FROZEN_FORMAT_V1/tools/root_gates_negative_tests.py`, 16 expectations, all hold; the fixture geometry is E14's recorded measurement, packet @ episode/e14 3ca59fb).** Gate 1: E14_01 pre-fix FAILs EYE_TARGET (ΔY +0.459 band path; the episode's own landmark measurement recorded +0.434, same verdict); E14_61 pre-cure FAILs EYE_TARGET (+0.529) and END_FACE_FILL (0.944); E14_61 cured — the gaming case — PASSes prong (a) (+0.038) and FAILs prong (b) on END_FACE_FILL (1.237) and ASSET_FACE_CROP (0.808); E14_21 Carlisle, the natural framing, PASSes every prong (ΔY +0.000, end 0.624); a synthetic frontal face proves the landmarks eye path is live. Gate 2: against the E13-era catalogue (published E1–E12, queue head "Panic of 1893") E13's card "THE PANIC OF 1893" PASSes; against the current catalogue E14's pre-fix "THE PANIC OF 1907" FAILs BOTH prongs (matched published episode 3; expected "THE BANK HOLIDAY"), the corrected "THE BANK HOLIDAY" PASSes, and "THE GOLD ORDER" FAILs prong (a) by alias (episode 13). The preflight fixture suite gained the wiring proof: its GOOD run supplies its own catalogue (head "THE LEDGER") and a wrong-head catalogue fails the run at the endcard layer with no record written.
- **Two honest deviations, recorded plainly.** (1) Under the refined Gate 1, E14_01's POST-fix framing (focal y 0.185) passes prong (a) (ΔY −0.049) but FAILs (b1): its end frame is still a face fill (1.107), because a portrait asset under cover-fit at zoom 1.20 cannot show head-and-shoulders full-bleed. The original acceptance line ("post-fix must PASS") is superseded by the owner's refinement for prong (b); the gate is NOT retro-applied to E14's sealed record — E14's remedy for both shots is the pool/carrier route (a wider source or a non-cover treatment), decided at the episode level, and E14_61's as-built cure stands in the record as a framing the new gate refuses. The floor-bound post-fix residuals E14 shipped under recorded authoring floors (E14_12 +0.879, E14_18 +0.574, E14_27 +0.511, E14_68 +0.375, E14_71 +0.674) would likewise fail prong (a) on a future preflight of that shotlist; they are sealed history, not re-opened. (2) The full acceptance command (`TOOLCHAIN/run.py test`) could not run on this VM — the front-dependency recipe rejects the local Pillow build (a version pin, not a code failure); the binding proof is the CI run on the pushed commits, and every suite that runs locally was run: unit suites 355 tests OK, rules-docs OK, ledger self-check 59 checks / 0 failures / 0 waived (identical to the pre-change baseline), and the eight preflight-adjacent negative suites (asr_binding, asset_mix, fix3_wordsync, labfix_face_stage, window_gates, render_pipeline, preflight, root_gates) all exit 0 with zero FAILs.

## 2026-12-04 — Gate repair round: post-mortem on the root-fix gates' first day (three + one external red-team reports, all attacks executed at 22dd2ba)

- **What happened.** Within hours of the root-fix landing (22dd2ba), four external red-team reports attacked the two new gates against the real code and the real E14 packet. Confirmed breaks: the zoom gate never ran on real input (ZF-1, critical); a hand-written `manual_face` row displaces the real face in the dominant-face selection (ZF-2, confirmed independently by three reports); `NO_DOMINANT_FACE` aggregates to a layer PASS (ZF-3); face fill is bounded only at the end state, so a zoom-out can open on a 0.995 face fill (ZF-4 in report 1's numbering); landscape assets are scope-excluded although a zoom still crops them vertically (ZF-5); the EndCard subline is never read (EC-1); a stale or arbitrary catalogue is accepted — any `--series-catalogue` file, its hash unbound, the default the episode worktree's own copy (EC-4 / report 3 attack 4); a NEXT card under any template other than exactly `EndCard` is never seen (report 3, break 3); a malformed catalogue entry crashes `assess_card` with AttributeError instead of INCOMPLETE (report 3, attack 6); a punctuation-only card title and a punctuation-only queue `card_title` both normalise to the empty string and compare EQUAL → PASS (report 4, new); and the seal accepts a preflight record with both new layers stripped (report 1, item 11).
- **Why the landed proofs missed every one of them.** The standing proofs (root_gates_negative_tests.py, 16 expectations) exercised the PURE assessors — `assess_shot` and `assess_card` — on recorded geometry and synthetic catalogues. They never ran the ADAPTER (`run_zoom_layer` / `run_endcard_layer`) against a real manifest, never tested AGGREGATION (how an assessor state becomes a layer status), never tested the seal against a stripped record, and never attacked the provenance of the gates' own INPUTS. Every break lived in one of those untested seams: (1) manifest semantics — layout.mjs gives EVERY full-bleed photo element a full-frame bbox, so the adapter's `if el.get("bbox")` region branch swallowed all 70 of E14's photo/map carriers (0 checked, layer PASS — even with the pre-fix E14_01 neck zoom restored, and even with a missing assets folder); the pure tests fed the assessor faces directly and never saw a manifest. (2) Aggregation semantics — the assessor's NO_DOMINANT_FACE ("never a verdict") was true of the function and false of the layer, whose status logic counted only FAIL/INCOMPLETE states and let NO_DOMINANT_FACE aggregate to PASS. (3) Input provenance — manual_face rows are written by the same authoring step the gate judges; merged into the detector's faces and reduced to the single largest box, a larger fake box hid the real face (a chin zoom went from FAIL dy +0.961 to PASS dy 0.000). The catalogue had the same shape of hole: the gate judged the card against whatever file it was handed, and the record stored only the file's PATH, so the seal could not tell the canonical catalogue from a stale or substituted one. (4) Text the gate never read — the subline and kicker, the card's template name as the scan's only trigger, normalisation edge cases (non-ASCII stripped/split; the empty-string collision), and entry-shape validation (a null published entry crashed the assessor the layer could not convert to INCOMPLETE).
- **Evidence weighing on the two disputed points (recorded so the repair is sized by proof, not by alarm).** (a) Homoglyphs: report 4 tested the ORDINARY homoglyph (a Cyrillic О in the card title alone, clean catalogue) and it FAILED (NOT_NEXT_IN_QUEUE) even before this repair; report 3's homoglyph PASS required the queue head ITSELF to carry the same homoglyph — a poisoned catalogue. The repair therefore keeps normalise folding (NFKD + diacritic stripping + confusable folding — cheap, and it closes the split-token evasion "Pánic" → "P NIC") but records that the LOAD-BEARING fix for that variant is E3: the catalogue's sha256 bound into the preflight record and verified at seal time against the canonical catalogue on main, so a poisoned or stale catalogue copy cannot silently stand in for the record. (b) End-state sampling: report 4 traced the photo chain and found u = 1 lands exactly (the spring is clamped and normalised to settle at 1); report 3 measured the RENDERED last frame instead — frame 89 of 90, u = 89/90 — and found a real, if tiny, divergence at the fill threshold (gate 0.749900 PASS vs rendered 0.750020, a 0.02 px difference). Both readings are correct about different objects: the chain's settled state is u = 1, but what reaches the screen is frame 89. The gate now evaluates the actual last rendered frame (Z6) — ranked lowest of the repairs, kept because a gate must judge the artifact that ships, not the limit it tends to.
- **The standing structural answer.** Every successful attack becomes a standing test (the rule this landing itself invoked), and the suite gains an ADAPTER-LEVEL section: the red-team inputs verbatim, run through run_zoom_layer / run_endcard_layer on E14's real manifest and shotlist entries — the chain manifest → adapter → assessor → aggregate → record that the first proofs never traversed. A future gate proof that exercises only a pure assessor is, by this record, an incomplete proof.
- **Residuals, recorded honestly.** (1) The seal's `_face_manual_errors` still only traces a recorded manual face back to its adjudication row; it cannot prove a face EXISTS at the recorded coordinates. After Z2 a manual row can only ADD a judged face — every engaged face is judged, so an injected box can cause a refusal (a false FAIL), never a pass — but the provenance gap itself stands, and a future item-9-style re-detection proof for manual_face rows is the honest closure. (2) The EndCard gate reads card props (any template) — a NEXT promise carried only in narration or in a non-card text element is still outside it (report 1, EC-5); that surface belongs to the fresh-eyes factual viewer pass, not to this gate. (3) The catalogue hash binding proves the preflight and the seal read the SAME catalogue; the catalogue's content truth still rests on T5 maintenance at the topic stage and the publication read-back — the binding removes substitution and staleness between the two reads, not error at the source.

## 2026-12-04 — Gate repair round: the fixes (five red-team reports; every attack a standing test first)

- **Order of work, as mandated.** Post-mortem first (the entry above), then every attack input became a standing test (red), then the fix turned it green. The standing suite (`root_gates_negative_tests.py`) gains the adapter-level section and the supplement-2 section; the seal cases live in `scripts/test_episode_state.py` (`RootFixEraBindings`). Landings are separated per gate file. Era discipline holds throughout: nothing below retro-blocks a sealed record — the ledger self-check over every sealed episode-state record still reads 59 checks, 0 failures, 0 waived, identical to the pre-repair baseline.
- **Z1 — the gate runs on real input.** `zoom_framing_check.is_region_carrier`: a manifest bbox is a region only when SMALLER than the frame; layout's full-frame bbox on a full-bleed element is not a region. The adapter census on E14's real manifest is a standing test: 0 of 70 photo/map carriers region-skipped; E14_01 pre-fix FAILs EYE_TARGET through the whole chain; the post-reframe state is judged (it FAILs the fill prongs, per the recorded prong-(b) deviation — judged, not skipped); E14_21 PASSes.
- **Z2 — every face is judged.** `assess_shot` assesses EVERY recorded face; a violation on any judged face fails the shot; `dominant` survives as reporting only. Report 3's verbatim injection (real face dy −1.929 alone, fake manual box dy 0.000 alone) FAILs at both the assessor and the adapter. The recorded residual stands: the seal traces a manual face to its adjudication row but cannot prove a face exists there; after this repair an injected box can cause a refusal, never a pass.
- **Z3 — absence is never a pass.** On an in-scope photo/map carrier, NO_DOMINANT_FACE and detector-no-face aggregate to INCOMPLETE in the adapter. The only attestation of absence is a `no_face` adjudication row (a new adjudication kind this repair introduces; like the existing kinds its truth rests on the recorder, and the seal binds the adjudications file by hash). Three pre-existing suites whose fixtures run the preflight on genuinely faceless backings (the preflight fixture's solid T-PHOTO; E8_55's text page, in the window-gates and asset-mix suites) now record that attestation — no expectation in them changed.
- **Z4 — fill is bounded at the start too.** START_FACE_FILL applies the same 0.75 cap at frame 0 (one cap for both states: the start of a zoom-out is a framing the viewer sits in exactly as the end of a zoom-in is). Supplement S4's verbatim input (start fill 1.0329, which passed on START_HIDES_BODY's any-side reading) FAILs on this cap — recorded here as the S4 disposition: the fill cap, not a stricter b2, is the fix, because a framing that opens on a face fill is refused whatever the window shows.
- **Z5 — scope is a property of the whole chain.** `carrier_scope`: in scope iff the camera moves AND the chain's max scale (cover × max scaleFrom/scaleTo) times the asset height exceeds the frame height. The only out-of-scope class left is proven inert — the whole asset height visible at every instant (tx-only moves on a short asset; the banknote class). The fourth report's exact geometry (2000×1000 @ scaleTo 1.8) is a standing case, judged and FAILing EYE_TARGET.
- **Z6 — the last rendered frame.** `assess_face` evaluates frame round(duration×fps) − 1. Ranked lowest of the repairs, per the post-mortem's weighing: the chain settles at u = 1 exactly, but frame 89 of 90 is what ships, and at the threshold the readings differ (0.749900 vs 0.750020 — the report's input is the standing case).
- **E1 — the whole card is read.** Prong (a) scans kicker, title AND subline of every card, matched as word-boundary MENTIONS (a topic named inside a subline's sentence counts — the report's subline carried the published title as a phrase, and whole-field equality alone missed it; the repair's first run proved that and the matcher was corrected before landing). The scan runs even when the title is empty (the supplement's variant: the false title sat in the subline of an untitled card).
- **E2 — the template name is not the trigger.** `find_cards` scans any shot whose card props carry text; NEXT cards (EndCard template OR a NEXT kicker) are judged in full, other cards take prong (a). Batch 2's titled-card rule (a different layer, not yet on main) is not duplicated.
- **E3 — the catalogue is bound, and a self-tease is refused.** `run_endcard_layer` records `catalogue_sha256` (the hash of the catalogue file it actually read); the seal verifies it against the canonical catalogue on main for post-effective entries (below). `assess_card` refuses a NEXT card naming the catalogue's `in_production` topic (SELF_TEASE — the unpopped queue head).
- **E4 — normalise folds; empty is never a match.** NFKD + diacritic stripping + Cyrillic/Greek confusable folding; a value with letters the folding cannot resolve, and any value that normalises to empty (the fourth report's "!!!"/"???" collision), is INCOMPLETE. The post-mortem's weighing stands: folding is defence-in-depth; the load-bearing fix for the poisoned-catalogue variant is E3's hash binding.
- **E5 — malformed shapes are refused, never crashes.** `load_catalogue` validates entry shapes (dict entries, string topic/card_title, string lists for aliases) → CatalogueError → the layer's INCOMPLETE. Both the null entry (report 3) and the string entry (supplement S9) are standing cases, as is a card carried as a bare string (no card, no crash).
- **E6/S1 — the bindings are mandatory at seal, era-gated.** `episode_state._d6_rootfix_era_errors`, called from `_d6_trust_errors` OUTSIDE the receipt branch (a stripped receipt still faces it): for scene_sample entries whose applicability date is on/after `ROOTFIX_BINDING_FROM` (2026-12-05), both layer verdicts and both receipt-tool hashes are REQUIRED present and value-checked, and the endcard section's catalogue_sha256 must equal the canonical catalogue's. Pre-effective entries keep the present-only behaviour of `_d6_rootfix_errors`. The post-effective stripped record (supplement S1's exact attack: both halves absent) is refused with five `rootfix_binding` blocks; the pre-effective twin is untouched.
- **S2 — prong (a) sees the year-stripped short title.** `_name_forms`: a published name is also compared with its year dropped, but ONLY when the year is an appositive suffix (", 1910"). The first implementation stripped any trailing year and the repair's own control caught it: "Panic of 1907" → the fragment "PANIC OF" mention-matched E14's own "THE PANIC OF 1893" — a year woven into the name is its identity, not a suffix. Year-reordered short titles travel as recorded catalogue aliases (E3 gains "1907 Panic", a genuine common name for the episode's event). Standing cases: "JEKYLL ISLAND", "EXECUTIVE ORDER 6102", "THE 1907 PANIC" all FAIL prong (a) against the real catalogue, and the day-after case (the Bank Holiday published while its queue head still holds it) FAILs on the stripped form alone.
- **S3 — a static camera is judged on its single framing.** In the adapter: a static carrier whose chain still crops the asset height is enumerated and assessed; if a face engages, the verdict stands (the report's case — E14_01's asset at scaleFrom == scaleTo == 1.4, focal y 0.48, end fill 1.29 — FAILs); if none engages it stays OUT_OF_SCOPE with the reason recorded. A static carrier whose chain never crops is untouched.
- **S5 — enumeration at the chain's magnification.** `run_zoom_layer` passes `chain.max_scale()` to `enumerate_backing` (cached per asset+magnification), the parity the face layer already had. Standing case: a face the stub returns only above magnification 1.5 is found and judged.
- **S6 — DocPage carriers and adjudicated faces.** Doc elements are judged through `face_overlap.doc_chain` (the assessor takes an injected chain; heights read the y scale, widths the x scale) when a portrait on the page engages — the standing case FAILs EYE_TARGET at dy +0.414 through the doc chain; a portrait that never engages, or none, leaves the page OUT_OF_SCOPE with the reason recorded (a document is not expected to carry a face, so Z3's INCOMPLETE does not apply there). Detector faces matched (shot + IoU ≥ the face layer's adjudication threshold) by depiction or false_face rows are recorded as excluded on every carrier kind, never judged as the subject — the standing pair shows the subject's PASS standing with the printed face beside it.
- **S7 — the face must stay in the frame horizontally.** Prong (a2) EYE_TARGET_X: at the end state the judged face's centre must lie inside the frame's horizontal span and at least half its width must be visible. X position remains a composition choice; only disappearance is refused. The standing case is inside the validator's legal bounds (txTo = 10, the maximum): violations == [EYE_TARGET_X] exactly. The report's txTo 95 case is outside the validator's bounds and cannot be authored; the module-level hardening for malformed cameras is S9's.
- **S8 — the raw title must be clean.** A NEXT card whose raw title carries characters beyond letters, digits and spaces is INCOMPLETE ("!!! THE BANK HOLIDAY ???" laundered through normalise into a queue match before); the queue head's card_title is held to the same standard. A published name on a dirty card still FAILs prong (a) first — the stronger signal wins.
- **S9 — degenerate inputs are named refusals.** A zero recorded scale raises a named ValueError in the assessor; the adapter converts FaceDataError (missing camera keys), ValueError and ZeroDivisionError into INCOMPLETE with the reason recorded. No traceback reaches the preflight run.
- **Controls that held, re-verified.** The fifth report's held controls still hold under the repaired code (Cyrillic А on prong (b) FAILs; "— PART 2" suffix FAILs; double-THE FAILs; published punctuation/case/alias variants FAIL), and the original 16 proofs plus the E13/E14 real-card controls pass unchanged. Suite state at landing: root-gates suite — all expectations hold (16 original + adapter section + supplement-2 section); unit suites 368 tests OK (361 at the base + 7 era-binding tests); preflight-adjacent negative suites (preflight, window_gates, asset_mix, asr_binding, fix3_wordsync, fix3_face, labfix_face_stage, render_pipeline, harvest7, v212_item6r, gate, negative_tests, stills_pack) all PASS; ledger self-check 59 / 0 / 0. The binding full-acceptance proof is the CI run on the pushed branch (the front-dependency recipe still rejects this VM's local Pillow build — a version pin, not a code failure — as recorded at the root-fix landing).
- **Residuals, plainly.** (1) The `no_face` attestation and the manual_face provenance gap share one shape: the seal binds the adjudications file by hash but cannot prove what the backing truly carries; a false attestation is an authoring fraud the hash cannot see — the same trust the depiction/false_face kinds already stand on. (2) The EndCard gate reads card props; a NEXT promise carried only in narration or a non-card text element remains outside it (the fresh-eyes pass's surface, as recorded in the post-mortem). (3) The catalogue hash binding proves the preflight and the seal read the same catalogue; content truth still rests on T5 maintenance and the publication read-back. (4) S7's containment line (centre inside, half the width visible) is this repair's operationalisation of "substantially inside"; no red-team case sits near the line itself.

## 2026-12-04 — Root-fix batch 2: the prose-only sweep's convergent gaps, closed as gates (two external audits + the prose-only sweep, 2026-12-04)

- **The pattern this batch kills.** Two independent external audits and a prose-only sweep converged on the same defect class: protections that existed as PROSE — a banned-claims list in a Gate 1 document, a licence rule, a banned sound named in an old record, a catalogue maintained by attestation, a fresh-eyes review with no record slot — while the machine checked only the artifact against the design's own outputs. Each item below converts one prose protection into a check that fails closed, with planted-defect proofs as standing tests (the batch-1 discipline: a deliberately wrong input must FAIL, the correct one PASS). Commits on main: 860986f (item 1), 99edba6 (item 2), 72fcbcd (item 3), 730590e (item 4), 8d927cc (item 5), 975327a (item 6), 49aaf11 (item 7). Item 8 was NOT built — see its paragraph.

- **Item 1 — claims-value binding (validator).** Before: a chart's claim id was checked only as a non-empty string (validate_shotlist.py) and the X3 ledger mapping was an attestation; no numeral anywhere was compared to the claim ledger. Now `check_claim_bindings` (wired into the validator; still_preflight passes the packet's claim-ledger.csv, an explicit --claims wins): every element that DECLARES a claim id must resolve to a real ledger row, and its displayed number must be a number that row states, judged by the existing numeric-anchor machinery (scale/precision: $41.3M satisfies a row stating $41,340,181; one altered digit fails). Ledger numbers are extracted from the WHOLE row — episode ledgers carry unquoted commas inside figures, so a row's values are joined on commas before extraction. Bindings present with no ledger supplied is INCOMPLETE, never a pass, on episode shotlists (the obligation is episode-scoped — see the verification correction below: the edge grid's grammar fixtures carry claim ids with no ledger in existence). Coverage, stated honestly in the check itself: only elements declaring a claim id are bound — today only AnimatedLineChart points carry the field in real data, and the E12/E14 shotlists carry zero claim keys, so on current episodes the binding count is 0 and the check certifies exactly that; untagged free-text numerals remain covered by X3 + the fresh-eyes pass (item 3), not by this check. Proofs (claim_binding_negative_tests.py, all pass): E11's real ledger binds its exact and scaled values; a one-digit alteration FAILs; a nonexistent id FAILs; bindings without a ledger are INCOMPLETE; E14's real chart set PASSes with the binding count asserted = 0.

- **Item 2 — banned-claims scan (validator + preflight).** The structured form is `banned-claims.json` in the packet — {patterns: [{id, match, negated_by}]} — bound at the text-lock record by the existing evidence-hash mechanism (no episode_state change). The scan (validator; preflight derives the file beside the shotlist) matches normalised (case/whitespace/dashes/figure-commas) substrings per SENTENCE over the sealed narration, the cue texts, and every string in every shot's props. A hit whose sentence carries a recorded refutation marker (negated_by) is a refutation, not a violation — E14's narration names "500 banks failed" only to refute it in the next sentence. E14's file carries 13 patterns transcribed from its Gate 1 B1–B9 list; B8 and B2's label rule are recorded judgement-only, NOT patterns (a pattern for them would false-fire on legitimate text). Proofs (banned_claims_negative_tests.py, all pass): planted "Over 500 banks failed" FAILs; on-screen "THE DOW FELL 24%" FAILs; the bare form without its refutation marker FAILs; E14's real narration + shotlist PASS; a misshapen file is refused.

- **Item 3 — factual_review record slot (episode_state, rule D16 [machine]).** The cold-review skill's fresh-eyes factual pass (batch 1) had no record slot — nothing bound it. scene_sample records now carry a `factual_review` block {file_sha256, routes, triage_ref, triage_sha256} bound by D13's exact hash mechanism, required by new rule D16 for episodes whose TOPIC entry is dated on/after **2026-12-05**. The era date is the day AFTER E14's topic entry (2026-12-04, verified in its record): a 2026-12-04 cutoff would retro-block E14, which the batch forbids; the STILLS_REVIEW_CUTOFF day-after pattern is the precedent. The era keys on the topic entry's DECLARED date (fallback: the topic applicability date; a fragment with no topic entry keys on the sample entry's own date; an unparseable date applies the gate — fail closed). Proofs (test_episode_state FactualReviewGate, 4 tests, all pass): a post-effective record without the block is refused; with it, passes; a hash mismatch blocks; a pre-effective record stays clean. EnforcementDrift gained the D16 firing case.

- **Item 4 — catalogue verification at publication.** tools/catalogue_check.py holds two pure functions (no network I/O, CI-safe): compare_catalogue judges the catalogue's published list against the channel's uploaded video ids — the only stable bridge key, since titles are A/B marketing text — flagging missing_from_channel and unclaimed_uploads; legacy entries with no video_id are reported as entries_without_id, never silently passed. append_published performs the publication append {n, topic, aliases, video_id} + queue removal and refuses double publication. Wiring: youtube_upload set-visibility gains opt-in --catalogue/--catalogue-topic (inert for every existing caller; the 80-test FakeTransport suite passes unchanged); after the visibility update it appends, writes the catalogue back, re-reads the channel's uploads through the existing read-back route (the playlist walk extracted into _channel_upload_ids), compares, and binds the verdict into the VISIBILITY_RECORD — a mismatch is flagged loudly in the record, not hidden and not fatal, because the video is already public/scheduled at that point. Proofs (catalogue_check_negative_tests.py, all pass): missing published video flagged; extra upload flagged; exact match clean; append moves the topic queue→published with its id; double publication and double-claimed video_id refused.

- **Item 5 — licence allowlist + titled card (validator + preflight).** The validator now checks EVERY pool asset's license against the D4 allowlist on every run — families Public domain / CC0 / CC BY / CC BY-SA / generated in-house (version and punctuation are not identity; CC BY-NC and CC BY-ND are refused by name). The check has two halves with two scopes (fix commit 017d362, after the first landing's post-mortem): a PRESENT license outside the allowlist fails in every pool in every era — a recorded CC BY-NC is a positive rights defect; COMPLETENESS (a missing license is a violation) is era-keyed on the shotlist's declared episode number, enforced from episode 14 on — the first landing made missing a violation everywhere and the full-suite run caught it retro-failing E8's sealed packet (its pool carries licenses on 4 of 61 assets; E12 is 77/77 and E14 74/74, both verified), the exact harm the closed-packet hash-only ruling exists to prevent. And in the preflight's EndCard layer, an EndCard shot with an empty title FAILs when the shotlist declares its episode identity (the BarChart-ban scoping); lab/fixture shotlists keep NO_CARD, and the exception is recorded in endcard_check's docstring. Proofs (license_endcard_negative_tests.py, all pass): CC BY-NC FAILs under e8 and e14 shotlists alike; a missing license FAILs under e14 and is not retro-failed under e8; E8's real sealed pool produces no violations; PD / CC0 / CC BY 2.0 / CC BY-SA 4.0 / in-house PASS; E12's real pool PASSes; an episode shotlist's untitled card FAILs, a fixture's records NO_CARD, "THE BANK HOLIDAY" PASSes against the real catalogue. The asset_mix and window_gates suites — whose GOOD controls preflight E8's sealed packet end to end — pass again and stand as the regression proof of the era scope.

- **Item 6 — horn-sting hash-ban (preflight).** The banned motif was prose (DECISIONS 2026-11-21; FROZEN_FORMAT_V1.md; channel-taste) plus a hash in E6's record that nothing enforced. tools/audio_denylist.py denies BOTH recorded forms by content hash — the original motif.wav (0ae652e2…4baa) and the -02 bank's re-leveled copy (8c465707…1341), the form that actually aired — and still_preflight's new audio_denylist layer hashes the packet directory's audio files plus any --audio-file assets; a match fails the preflight before any record is written, and NO_AUDIO is recorded honestly when nothing was presented. The module joins the receipt under the H9 pattern. Residual, recorded in the module: a re-encode evades a hash ban; the human ear in the taste checklist remains the backstop. Proofs (audio_denylist_negative_tests.py, all pass): the module's banned set re-derived from the E6 record equals it exactly (drift fails the test); a fixture file whose hash is denied is flagged FAIL under an innocent filename (a file cannot be fabricated to a given SHA-256, so the planted case plants the fixture's own hash on a test denylist; the production hashes are proven by the provenance case); a clean file PASSes; an empty target records NO_AUDIO.

- **Item 7 — doc honesty + drift.** (a) The repo copy of the channel-taste skill had drifted from the working copy by exactly two additions, both owner rulings recorded only in the working copy: the E12 one-clean-band highlight item (the sweep's row 11 — the ruling claimed it was recorded; at main it was absent) and the entire E11 Composition/viewer's-eye section. Synced repo ← working (the batch-1 cold-review direction); the copies are byte-identical now, and cold-review's two copies were re-verified byte-identical. (b) STORY_FORMAT.md's header claimed the format is "Enforced at Text Lock by X6" — X6 is an attestation (presence/shape only). The wording now says what actually holds it; no section-marker machinery was built, per the batch's scope.

- **Item 8 — duration: NOT BUILT, on the ruling's own text.** The sweep cited DECISIONS 2026-11-11 ("every video 9 to 10 minutes") as a hard bound. The operative sources the current rules cite reframe it as soft: TOOLCHAIN/RULES/story_craft.md v17 states 9–10 minutes (540–600 s) is "a planning reference, NOT a duration/word/beat quota", and TOOLCHAIN/RULES/adaptive-duration.md states "No automatic floor or ceiling… or duration-driven new synthesis". The 2026-11-11 register entry was never amended in-register — that tension is recorded here — but a check built on the register text would contradict the operative adaptive-duration regime (E14's accepted master is 645.05 s, outside 540–600). Per the batch's own rule (hard bound only → build; ambiguous/soft → report and skip), no audio-master length check was added. If the owner wants a hard bound, the fix is a one-line ruling amendment naming the numbers, and the check follows it.

- **Verification.** Unit suites (scripts.test_episode_state + scripts.test_youtube_upload): 365 tests OK (361 at the batch-1 baseline + the 4 new FactualReviewGate tests). Rules-docs suite: 12 tests OK on the final tree. Lesson ledger: append-only history PASS (220 append commits). Frozen-format negative suites: 32 run locally — all PASS except validator_fuzz, whose single failure (the unmutated E8_47 caption-fit control, a local font-metric difference) is PRE-EXISTING at the 22dd2ba baseline on this VM, verified by running the same suite in a pristine worktree of the base commit: identical verdict before and after this batch, so it is an environment artefact of this machine, not a regression; CI is the binding proof for it. CI correction (post-mortem, fix commit bf22ff7): the landing runs 47426988199 / 47428166583 were first reported SUCCESS on a piped watch whose exit status was the pipe's, not gh's — in fact their gate-suites jobs passed but their EDGE-GRID jobs failed: item 1's unscoped no-ledger INCOMPLETE failed all seven AnimatedLineChart grid cases, whose claim ids are template-grammar data with no ledger in existence. The INCOMPLETE is now episode-scoped (it fires only on shotlists declaring an episode identity; the binding itself runs on any shotlist whenever a ledger is supplied), the grid passes locally exactly as CI runs it (105/105, EDGE GRID: PASS), and the binding proof for this batch is CI run 47431399233 on the corrected main (2900728): SUCCESS, both jobs (edge-grid + gate-suites), verified with gh's own unpiped exit status and a job-level cross-check.

## 2026-12-04 — R8-F4 root fix: NumberCard2 — the count's plate is sized to the count's widest enumerated string

- **Post-mortem (the defect).** The frozen NumberCard sizes its value plate from the DECLARED final string (fitText on props.value.text; plate = the final string's box + 2×24px padding), while the renderer counts CONTINUOUSLY through every intermediate value. For digit-mixed figures the widest intermediate is wider than the final string — in Playfair 900 the digit mix, not the magnitude, sets the width. The R8-F4 worst-case-fit gate (post-E8 fix build) enumerates every frame string of the count through the shared formatter and fails the layout closed when the widest exceeds the plate: a correct gate over a defective construction, whose only honest outcomes were a shortened count (gaming the enumeration the gate exists to protect) or a static card. E14 hit it on four of its six counting cards (design amendment 15: S2/S4/S30/S70's widest intermediates measured 14.5–61.0px over their final-string plates) and shipped them static as a recorded downgrade; the owner rejected static on sight in the samples and ordered the animation restored. Earlier episodes never tripped the gate because their figures happened to be zero-heavy — the final string was already the widest in its range. The defect is in the SIZING, not the gate: the gate is unchanged by this fix.
- **The fix (design).** A successor template, **NumberCard2** (additive; the frozen NumberCard is not modified in place): for a counting card (value.anchors or value.count), layout FIRST enumerates the count's frame strings — the identical enumeration the R8-F4 gate runs (same shared formatter, same frame instants) — takes the widest string, and fits the value box to THAT string (fitText over the widest string; same font, start size, minimum size and max width). The plate is then the widest string's box plus the same padding, so every string the count can ever draw fits its plate BY CONSTRUCTION; the R8-F4 gate still runs and now verifies the construction instead of refusing the card. measureText is linear in font size, so the widest string is the widest at every size and one fit prices the whole sweep. If the widest string cannot fit the max width even at the minimum font, fitText throws and the layout fails closed at design time — no static fallback exists anywhere in the path. A non-counting NumberCard2 card behaves exactly as NumberCard. The renderer is the shared NumberCard component: it draws the count's current string centred in the value box, and the box's centre is unchanged — only its width follows the widest string. At rest the final string sits in a box sized for the widest intermediate; the plate carries at most the widest-minus-final slack (E14's four cards: 15–90px across the whole plate) — the recorded price of an honest count, against the alternative of a number clipped by its own plate mid-count.
- **Registration (mirroring the Stage-2 successors, one entry per place).** contracts.json (contracts.mjs regenerated by sync_library.py): NumberCard2 with NumberCard's contract verbatim. src/layout.mjs: SUCCESSOR_BASE gains NumberCard2 (its limits resolve from NumberCard's entry) and the shared NumberCard case branches on the template name only for the fit source. tools/validate_shotlist.py: SUCCESSOR_BASE / SUCCESSOR_TEMPLATES / REAL_IMAGE_TEMPLATES gain the name. src/templates.tsx: NumberCard2 renders through the NumberCard component. tools/edge_grid.mjs: NumberCard2 runs NumberCard's envelope cases; the value-max case's expectation flips (the anchored 999,999,999 count the original refuses now fits by construction) and a new case carries the fail-closed boundary. **NumberCard is NOT superseded** (no SUPERSEDED_TEMPLATES entry): the original is not defective for static cards or for counts whose widest string fits its plate (E14_33/E14_54 run it today), so the plain name stays admitted at every episode; NumberCard2 is the construction for counts whose sweep outgrows the final-string plate.
- **Proofs.** The successor suite
  (tools/labfix_successor_numbercard2_tests.py) ALL PASS —
  the four E14 figures animate free + anchored with every
  enumerated frame inside the value box, the original
  still refuses the three overflowing counts, the
  unfittable sweep fails closed, static manifests are
  identical under both names. Edge grid 113/113 (tier 1 +
  self-test; 105/105 at the pre-fix baseline). Golden
  manifests byte-identical on all 26 goldens at
  1920×1080; at 960×540 the goldens doc fails identically
  on both trees (pre-existing). Negative suites ALL PASS;
  unit suites 372 tests OK. Lab-3 screen:
  docs/ledger/task/lab-screen-2026-12/lab-record.md
  (SCREENED-CLEAN, conditional on the E14 adoption
  preflight). Landed on main at 79c0c3d (implementation
  cd883ce + screen record 79c0c3d), tagged lib-2.13;
  binding CI run 47438498541 — success, both jobs
  (gate-suites, edge-grid).
- **Correction (same day, at the E14 adoption):** lib-2.13's
  templates.tsx carried a render-time defect no
  layout-level proof could see — the NumberCard2 alias sat
  AFTER the TEMPLATES map that references it, so the module
  threw "Cannot access 'NumberCard2' before initialization"
  on the adoption's first stills render. The Lab-3 verdict
  had been recorded conditional on exactly that layer. The
  alias moved into the successor-alias block before the
  map; the successor suite gained a standing source-order
  proof (every TEMPLATES entry declared before the map;
  red on the broken order, green on the fix). The repair
  landed on main at d8908df, tagged **lib-2.14** (lib-2.13
  stands as the defective landing's marker), binding CI
  run 47440299716 — success, both jobs. E14 adopts
  lib-2.14.

## 2026-12-05 — check_render §J false positive on NumberCard2 count-ups: expected span is the string's own ink (lib-2.15)

- **Post-mortem (the defect).** §J (text completeness) derived its expected ink span from the manifest bbox width (`bbox.w / width_safety_factor − edge bearings`), i.e. it assumed the displayed string fills its box. That model predates NumberCard2 (lib-2.14, the R8-F4 root fix), which sizes a count-up's value box to the count's WIDEST enumerated string so the plate never reflows mid-count. A final value with narrow digits therefore inks less than its box by design. E14's Gate 5 smoke proved it on the real segment (SegA.mp4, sha b8efc209…): E14_04's "$41,340,181" (three narrow "1" glyphs) rendered complete inside its plate — frame-verified — yet §J failed it: rendered ink 762px against a box-derived expectation of 886px (86.9% < the 0.88 floor), while the string's own measured ink is 770px (762/770 = 0.99). The other three NumberCard2 cards passed only by arithmetic (ratios 0.906–0.939); in the full film only E14_04 would fail. The defect is in the CHECKER, not in NumberCard2 (its widest-string sizing is the fix and is unchanged) and not in the render path (box fonts, scale and box width verified correct against the pinned metrics).
- **The fix.** §J's expected span is now the displayed string's measured ink — advance width minus the first glyph's left bearing and the last glyph's right bearing, from the same hash-pinned font metrics the checker already loads — computed by the new pure helper `check_render.text_ink_expected_px`. For a normal label whose box is sized to its text the value barely changes; for count-ups the whole false-positive class is gone. One formula changed; the 0.88 floor, the UNJUDGEABLE fail-closed path and every other section are untouched.
- **Proofs.** Both directions were proven on the real smoke segment by the Gate 5 agent's scratch runs (patched checker in the box probe dir; outcomes at runtime/e14/full-render/probe-outcomes.json): (A) real manifest → overall PASS, all sections A–K; (B) tampered manifest (E14_04:value text "$41,340,181,000") → overall FAIL, §J only, rendered 762px of 1115px. Those scratch proofs are now the library's own standing tests in `tools/labfix_check_render_negative_tests.py` (four "J ink:" cases driving `text_ink_expected_px` with the real pinned playfair900 metrics and the real E14_04 numbers: the final string's own ink ~770px vs the ~886px box-derived value; the narrow-digit final PASSes under the new formula while the same numbers FAIL under the old box formula, which the test also asserts; the widest enumerated string "$88,888,888" inks wider than the final, which is why the box is wider; the over-long tampered string still FAILs). Suite: 21 checks ALL PASS (17 prior + 4 new); `check_render_outcome_negative_tests.py` ALL PASS.
- **Landing.** Ships as **lib-2.15**. E14's episode pin and packet are untouched: Gate 5 re-smokes against lib-2.15, and the episode's addendum route (as with lib-2.14 for its four NumberCard2 cards) names the checker version at the re-smoke.

## 2026-12-05 — Root-fix round 3: the re-attack's surviving holes, closed

Six external re-attack reports on the repaired gates (reports 1/3/5/6 executed, report 2 traced, report 4 executed against a pre-repair head) were worked as one round: every proven attack became a standing test (red) before its fix (green). Era discipline held throughout: nothing retro-blocks E14's seal, its in-flight render, or E13's publication; every new strictness keys to episode ≥ 15 or topic dates ≥ 2026-12-05.

- **Claim binding — designated values + status + coverage (validator).** Binding no longer accepts any number appearing anywhere in a ledger row (the 1890 statute-date attack). Ledgers may carry a `claim_value` column naming the row's ONE designated value; from episode 15 a bound element must match the designated value exactly, a row without one refuses its bindings, and a packet whose ledger lacks the column is INCOMPLETE at the validator. Pre-existing rows keep the documented whole-row legacy mode. Binding also respects row status in both modes: values from dropped/contradicted/rejected/removed/withdrawn/unresolved rows never validate, and the superseded brief-half values of a corrected row (the "- CORRECTED" split) never validate — $65M against C12, the row that rejects it, now fails. Coverage (episode ≥ 15): every plotted/displayed figure (chart points, slopes, timeline money milestones, NumberCard/NumberCard2 values in any carried form) must carry a claim id or the validator is INCOMPLETE. NumberCards are bindable at all now (a value dict carrying text + claim is value-checked; pre-fix nothing fired when E14_04 was set to $65,000,000 in the attack). The banned/claims scans see the displayed figure as one joined string per shot, and sentence splitting is decimal-aware ("$4.34" no longer cut by the "." split). **E14 is grandfathered**: its charts carry no claim ids (bindings=0, recorded honestly) — they were verified by the external factual rounds instead; the coverage and designated-value rules engage from E15.
- **NumberCard family dispatch (P11).** The validator and the stills-pack probes keyed on the literal "NumberCard" and were blind to NumberCard2 (ten one-field mutations, zero violations). Both now dispatch on the shared NUMBERCARD_TEMPLATES family — asset requirement, real-backing requirement, claim binding, focal requirement, the value rule and the window accounting — and the stills pack asks its amount question for NumberCard2 values.
- **Catalogue — backfill + honest verdict.** All thirteen published entries (E1–E13) now carry video_id, each VERIFIED against the channel's actual uploads playlist through the OAuth read-back route (token bound to Time And Ledger; 13 uploads, an exact 1:1 match, no unclaimed uploads) before being written. compare_catalogue is honest: with a read-back performed, entries without a video_id make the verdict NOT ok (reported unverifiable); with no read-back the verdict reports read_back False and is never ok; a duplicate video_id claimed by two published entries is itself a comparison failure. **Known residual, accepted**: a fabricated canonical catalogue passes its own digest check (the attestation class) — the backstop is this backfill plus the publication-time channel read-back, not the digest. Publication ordering (P14): set-visibility validates the catalogue's shape FIRST and fails closed; pre-fix a misshapen catalogue surfaced only inside the post-publication catalogue step, after the video was already public.
- **Licence — canonical grammar (premise corrected).** Prefix acceptance ("CC BY THIS IS NOT A LICENSE" passed) is replaced by a canonical grammar: enumerated full-string statements, one optional trailing provenance parenthetical, strict version tokens; NC/ND token families are refused by name. The report's premise that "E14's pools still pass" under the old matcher was FALSE — the old startswith matcher refused six real E14 strings ("No known restrictions (Library of Congress)", the Flickr Commons "No restrictions", the Morgan syndicate-book line); E14 was insulated only because its branch toolchain predates the allowlist. The new grammar passes every licence string in every repo pool BY ENUMERATION (a standing test resolves every pool string in the repo), including the syndicate-book statement, whose family is PD by the enumeration's own entry — and refuses the garbage forms ("Public domain claim, unverified", "CC BY 4.0 NoDerivatives", "CC BY 4.0 — all commercial reuse prohibited") by name.
- **Episode identity — fail closed.** The parsed episode number is cross-checked against the shot ids' consistent E## prefix: a mismatch is a hard violation and the requirements engage on the ids' number; episode-shaped ids with an absent or unparseable episode field are INCOMPLETE, never silently legacy (deleting the field used to disable the ledger requirement, the BarChart ban, licence completeness and the untitled-EndCard FAIL). Chosen form: mismatch = violation (the packet contradicts itself — a defect, not missing data); absence = INCOMPLETE (the check cannot run — the era's fail-closed shape for unjudged inputs).
- **Banned scan — variants + refutation records.** Normalisation expands M/K/B abbreviations and spelled-out numbers ("five hundred banks collapsed" is catchable; the B1 near-variant "500 banks collapsed" pattern added). Pre-era packets keep the interim rule: a refutation marker excuses only when it PRECEDES the phrase in the same sentence (the marker-after attack and the professes-ignorance variant both fail). Post-era packets (episode ≥ 15): every occurrence is flagged; an occurrence is excused only by a refutation RECORD in the packet's banned file quoting the exact sentence and a distinct refuting sentence present in the same source — a reviewed record, not a string heuristic. A post-era run with no --banned file is INCOMPLETE. **Finding (P2b), recorded, E14 untouched**: the real E14 packet has NO banned-claims.json — the file batch 2 described as packet-level lives only as the tools fixture; still_preflight passes --banned only when the file exists, so the machine scan never ran on the real E14 packet. E14's cleanliness rests on the fixture scan over the same narration text plus the external factual rounds. The file is not added to E14's packet: it would disturb the seal, and the era machinery makes the omission impossible from E15 on.
- **Zoom scope (P1/P9/P13) and adjudication receipts (P6).** Region-ness no longer hinges on an exact full-frame bbox: a carrier is a region only within a 2.5% frame tolerance AND with no camera record; the 1919×1080 rewrite attack now comes back engaged and judged. A static camera whose cover-fit crops the asset is IN scope (the crop is a framing decision); only a static camera showing the whole asset is out — reports 1 and 6 conflicted on this rule and execution settled it (below, V2). A manual box may never be the SOLE basis of a PASS: a PASS outcome with no judged detector faces is INCOMPLETE, and depiction+no_face combinations on one shot demand receipt-shaped rows (named decider, parseable unexpired expires). ALL adjudication kinds now enforce expiry — the real face-adjudications.json carried expires fields nothing read; an expired row is void. The DocPage branch gained the Z3 equivalent: a no_face attestation contradicted by a pool-recorded portrait is INCOMPLETE, not OUT_OF_SCOPE.
- **EndCard scope (P4).** find_cards now judges a closing-zone shot whose ANY text prop carries a NEXT promise (a KineticStatement's props.statement included), not only props.card dicts; the report's E14_76-shaped input FAILs with ALREADY_PUBLISHED.
- **Audio denylist (P7).** Selection is by role and content, not extension: an explicitly passed file is hashed by designation whatever its suffix; a directory walk hashes media suffixes (extended set incl. .mp4/.wma/.caf) and any file whose magic bytes sniff as audio. The banned bytes renamed .wma/.caf/.mp4 — previously never hashed, NO_AUDIO over them — now FAIL.
- **Registration proof (P8) and anchor range (P12).** The TEMPLATES source-order check is replaced by an EXECUTING proof: esbuild bundles src/templates.tsx against a real render stack, the bundle is imported, TEMPLATES.NumberCard2 must be a function, and a mutation control (the declaration moved after the map) must be caught on import (TDZ throw under webpack semantics; an undefined registration under esbuild's wrapping — never a function). Where no render stack is findable the proof prints a named SKIP line; it never silently passes. Anchors must lie within the count's endpoint range, refused at design time (the 999,999,999,999 middle anchor). The hyphen-range envelope is closed with it: the count formatter is sign-coherent (a negative value's sign prints once, ahead of the currency mark — the old construction printed "-$-50" and made every negative-final anchored count undeclarable), the renderer draws through the same formatter, and anchored counts crossing zero and descending counts build with every enumerated frame string fitting by construction.
- **Preflight record — ledger/banned hashes bound (post-era).** For engaged episode ≥ 15 the preflight record now carries claims_sha256 and banned_sha256 of the files the validator actually consumed, so the Gate-4 chain binds them. **Seal residuals, recorded**: the strip+rehash case is the documented threat model (the seal defends against accidental divergence; git history is the transparency log) — not redesigned. V1 VERDICT: E14's ledger on disk differs from its text-lock-era copy by EXACTLY the recorded amendment chain (rows C28–C38, appended by the recorded fix round 02ca01b and bound by seal amendment f70f489) — nothing unrecorded. V2 VERDICT: E14's sealed preflight record contains no zoom_framing/endcard layer at all (its branch pins the pre-root-fix toolchain), so no sealed "E14_21 PASS" exists — the repair round's PASS was a lab fixture; E14_21's real camera is MOVING (scale 1→1.1), and re-run through the current adapter it judges INCOMPLETE with its depiction row and PASS without rows; the static-camera escape was proven real on a forced-static variant and is closed by P9.
- **Fixture repair (era boundary).** The gate-suites fixtures in scripts.test_episode_state recorded scene_sample entries sealed at the wall clock with pre-binding (v2.2-shaped) preflight records; on 2026-12-05 the ROOTFIX_BINDING_FROM boundary made the bindings mandatory and eight tests failed on the calendar alone (reproduced identically on the pristine base — the lib-2.15 landing's red run 47471086127 is this same failure). The repair uses the codebase's own mechanism: the affected classes pin the module clock (_set_clock_for_tests) to the last moment of the era their fixtures were authored in — whole-chain pins, since first seals are non-decreasing along the chain — while the binding machinery's own era tests (RootFixEraBindings) drive the check directly on explicit dates, unpinned, and stay meaningful. This round's landing is therefore also lib-2.15's binding green run.

## 2026-12-05 — Quick list (§2o) + Studio retirement completed (§2c)

The whole-system synthesis programme's quick list and the Studio-retirement item land together (branch task/quick-list-studio-retirement). The render/checker files were another track's and are untouched here.

- **check-e7-full.yml deleted.** The scratch workflow fired only on the nonexistent branch task/e7-full-render, hardcoded a /home/hatch runtime path, and said "Scratch — drop at merge" in its own header. Its one historical run is recorded in the E7 ledger, which keeps the reference as history.
- **stage_preflight --packet: the honest split.** Packet mode refused at every gate except Gate 2 --review-ready, so the Gate 1/3/4 briefs' --packet step was a ritual refusal (logged at E5 G1, E14 G3, E14 G4). The code's two jobs are now separate functions: the competitor-comparison guard (check_packet_comparison) is a Gate 2 presentation check and still runs only with --packet --review-ready at Gate 2 (refused by name elsewhere); the episode-state staleness report (check_packet_state) is gate-independent and now runs at ANY gate when --packet is given without --review-ready, preceded by a DIAGNOSTIC-ONLY line stating the comparison guard did NOT run — the same vocabulary as the draft checks' skipped-work line. Standing tests in scripts/test_stage_preflight.py: state-only runs at Gates 1/3/4/5 succeed on a packet with no comparison record at all (proving the guard did not run); --packet --review-ready at Gate 4 still refuses.
- **TOOLCHAIN/run.py environment door.** run.py refuses at startup, by name, outside the pinned environment: Python 3.13 for EVERY entry (the E14 face-stage suites died deep with "cv2 is not importable" under system 3.12, identically on pristine main), and cv2 importable for the render/face-driving entries (studio-build, render-host, review, channel, resume doctor, the default manager path). front/test/handoff/friction are exempt from the cv2 half only: front provisions the dependency target itself and the acceptance runner assembles child environments from it — CI's own run.py interpreter runs the acceptance command with no cv2 importable in-process, so a blanket cv2 refusal would break the provisioning route it protects. The guard is environment_refusal(argv, version_info, cv2_ok), unit-tested in scripts/test_cli_friction.py with synthetic environments.
- **Suites clean their own scratch.** The recorded failure: 15 GB of accumulated runtime/tmp scratch filled the volume and killed the E14 samples build (exit 120, no traceback). child_test_environment now redirects TMPDIR into the caller's scratch directory alongside PYTHONUSERBASE/XDG_CACHE_HOME/etc., so tempfile-using children write inside the runner-owned directory that is cleaned on exit even when a child is killed (assertion added to the shared-environment test). The two tools suites that called bare tempfile.mkdtemp with no cleanup (root_gates_negative_tests._endcard_layer, fix2_pinning_negative_tests.load_mutated) register their directories for atexit removal. text_fit_negative_tests already paired its mkdtemp sites with finally/rmtree (verified, unchanged); run_edge_grid's kept-for-inspection directory is deliberate and stays.
- **still_preflight input type check.** The text/JSON inputs (--narration, --alignment, --asr-words, --shotlist, --pool, --cues, --data) are type-checked at the door: a file whose head carries a known binary signature (WAV/FLAC/MP3/Ogg/MP4/MIDI) or is not UTF-8 text is PREFLIGHT INCOMPLETE (exit 3, Class M1 vocabulary), naming the flag and the actual kind — never a deep UnicodeDecodeError from inside a layer (the recorded case: the episode WAV handed to --narration). Standing case in preflight_negative_tests.py; proven on this VM by direct execution against the suite's own fixture (the suite's GOOD-path cases fail identically on pristine main in this environment — the cv2/YuNet provisioning gap CI covers — so the new case was executed standalone here and runs in-suite under CI).
- **EBB music bed migrated.** The bed ("Density & Time", EBB) existed durably only in the Studio release studio-channel-asset-bank-v1; episode builds read an unversioned runtime copy. It now lives at TOOLCHAIN/FROZEN_FORMAT_V1/assets/music/ with the bank's manifest, SHA256SUMS and the YouTube Audio Library terms copied byte-identical beside it, plus a migration README. sha256 of the migrated bytes: 107b34b0728532172f1ea42dcb57aaff12f7e99322183dd6db7c41e001cf9135 — verified identical to the release's SHA256SUMS entry and manifest record. Provenance unchanged: "Owner supplied; owner-transcribed YouTube Audio Library licence; owner-only private workspace." The bank's other tracks were not migrated; they remain in the Studio release archive. sync_library copies only assets/quote-backdrops/ into host projects, so the bed is not vendored per episode.
- **Pinned runtime definition vendored.** TOOLCHAIN/FROZEN_FORMAT_V1/bootstrap/package.json (sha256 66cf5a3f892452fc4c4c7e5070b702dce12ac5eabd2d7da6f3b44e395e6c9afd) and package-lock.json (sha256 933e8c84eae11ab8ab4d9d938131b5cedf7b94f02d67468c75eef40df25a7099) are byte-for-byte copies of the pair bootstrap_sandbox.py used to read from a Studio checkout, in a directory holding only the pair (plus its README), per the recorded lockfile discipline. The package name is unchanged so npm ci behaviour is identical.
- **The three Studio defaults removed.** bootstrap_sandbox.py pins only the kit-builder origin (a widened repository set is refused by name; standing test), reads the vendored pair, installs into dependencies/runtime/node (was studio-node), and its spec keys are package_sha256/package_lock_sha256 — an existing sandbox's marker therefore demands a fresh workspace, which is the designed migration behaviour. youtube_upload.py DEFAULT_REPO is now mojeroshd/kit-builder (only that default changed in the uploader; standing test). publication_step.py REAL_RELEASE_PREFIX now names kit-builder releases, with the fixture self-cancelling messages updated; scripts/test_publication_step.py pins the new prefix. README.md and docs/RUNBOOK.md bootstrap/restore text updated to the one-repo route.
- **Clean-setup proof (the point of the retirement).** A fresh bootstrap was run in a clean workspace (runtime/bootstrap-proof/ws) whose ONLY repository source was a bare mirror of this branch's head — no Studio repo existed anywhere in the run. It completed: kit-builder full clone, hooks installed, pip install of the lock + extras, npm ci from the vendored lock, Remotion browser ensure, and verify_dependencies all passed; the sandbox contains no studio directory; .bootstrap-spec.json records exactly the vendored pair's hashes; with activate.sh sourced, the sandbox environment imports cv2 5.0.0 and Pillow 13.0.0 and TOOLCHAIN/run.py starts and answers. First attempt FAILED on a pre-existing defect the proof existed to catch: front-requirements.lock pinned Pillow==11.3.0 (a0279e7) against PY_EXTRAS' Pillow==13.0.0 (bf2cbb2), an unsatisfiable pair for any fresh install (existing sandboxes skip install via their marker, which is why it survived). The lock now pins Pillow==13.0.0, the version the working kitdeps environment carries; fixed in its own commit with the post-mortem.
- **Studio repo.** A retired banner goes at the top of its README (retired for production; Frozen Format lives in kit-builder only; kept as a read-only archive of historical releases). The repo is not deleted and its releases stay.
## 2026-12-05 — Programme item (a): Gate 5 speed — per-chunk input scoping, seeked checker extraction, per-shot outcome cache, parallel deliverable gate, hung-chunk watchdog

The whole-system synthesis (§2a) measured the terminal checkers at 3–6.5 h/episode and a 6-chunk fix round re-rendering all 21 chunks (~4.5 h). This landing closes the item's four mechanisms; the oracle definitions (highlight reference frame, doc_zoom_centre) are untouched — they are item (b).

- **Chunk reuse by actual inputs (render_chunks).** `chunk_inputs` is per chunk, not per segment: the data scope is the segment record cut to the shots overlapping the chunk's [start, end] plus the one-shot transition neighbours that touch the chunk's own boundaries (the preceding shot only when the first overlapping shot starts AT the chunk's first frame; the following shot only when the last overlapping shot ends AT its last frame — a neighbour further away cannot paint into the chunk's frames; on E13 this boundary-exact reading is the difference between the recorded 6 affected chunks and a 7th invalidated through a shot two positions away). The templates scope is the shared sources plus the dedicated module of each template the slice uses (`TEMPLATE_MODULES` — today only AnimatedLineChart's module, whose exclusivity is grep-proven against templates.tsx/layout.mjs by a standing test; an unregistered module stays global, so a missing registration fails toward MORE invalidation, never less). The assets scope is only the public/img files the slice's shots reference (the asset record is read from the inner shot object, where the packaged data.json actually carries it) plus the three-file QuoteCard backdrop bank for an asset-less QuoteCard. SYNC.json is carved twice: the enumeration binds its CONTENT (the canonical form drops kit_commit, whose churn on a byte-identical re-sync used to invalidate every chunk), and the chunk scope excludes it entirely (its files/assets maps are pure functions of files the scopes already bind; binding it per chunk re-globalised every single-file change — proven during this landing's proof, below). The encoder scope drops the walk of all ~15,191 node_modules files (and the run record's 2.1 MB build graph with it) and binds package-lock.json's hash plus the Remotion binary's version — **superseding Batch 16's H13 rule** (a lockfile proves what was requested, not what is installed): the governed install routes (box bundle, Actions join) build node_modules FROM the lockfile via npm ci, so the lock + the executor's version are what executes; the batch15_h H13 test now asserts the new contract in both directions. A chunk still carries only when its scoped inputs AND its output bytes verify (the evidence loader's chunk-file SHA-256 check is unchanged). **Proof on E13's recorded fix-round inputs** (the original project from the run's inputs.zip; the after-state rebuilt from the fix record: E13_11/E13_23 focal corrections in their shot records, the chart module from the episode branch — byte-verified different — and the re-sync SYNC.json): the old code invalidates 21/21 chunks; the new code invalidates EXACTLY the 6 recorded chunks (SegA-001800-002699, SegA-002700-003599, SegB-000900-001799, SegB-003600-004499, SegC-000900-001799, SegC-001800-002699) and marks the other 15 reusable. The synthetic direction is a standing test (gate5_speed_tests.py): a one-shot change invalidates exactly its chunk + the boundary-transition neighbour chunks; an unreferenced asset and a kit_commit-only SYNC change invalidate nothing.
- **Checker speed (check_render).** All ~11 frame-extraction sites now go through one seeked helper (`extract_frame_png`: input-seek to half a frame before frame N−1, keep the second emitted frame) replacing the unseeked `select=eq(n,N)` decode-from-zero. `-vsync 0` is load-bearing: without it the image2 output's CFR alignment DUPLICATED the first emitted frame on E13's film (timescale 90000, scenecut keyframes) and frame 17000 came back as 16999 — caught by the deep-frame spot check (framemd5 pts proved the decoder's own sequence is 16999, 17000, …; with `-vsync 0` the extraction is byte-identical to the select form at frames 17000 and 17712 on the real film, and the standing test now encodes with the film's own conditions so the class cannot return silently). **Verdict parity is the acceptance bar and it holds**: on E13's original film (SegA's first 8 shots, frames 0–2161, the recorded gates), old checker 12m22s vs new checker 2m31s — overall, exit code, all eleven section outcomes, the failure-line set and the incomplete-line set IDENTICAL. Cross-checked against the episode's recorded outcomes: the E13_07 photo-motion failure reproduces line-for-line; the two highlight lines differ by input, not by code (recorded FAILs were measured against band-off references that do not exist locally; both local runs read them INCOMPLETE identically); the recorded A:E13_08 doc_zoom_centre line is a branch-era checker line main does not produce (that judgement lives in the preflight zoom layer now) — absent from both local runs alike.
- **Per-shot outcome cache (check_render + driver).** The driver computes each shot's render digest from the chunk files that fed the join (carried chunks keep their bytes, so their shots' digests survive a fix round) and hands the checker the digests plus the previous run's cache file. A shot whose digest matches its cache entry is replayed — its recorded failure/incomplete lines re-enter at the same loop position a fresh measurement would have produced them, its section-B probe verdict is restored for section C, and the lines pass through the current run's own adjudication resolution. The cache is honoured only under an exact header match (checker, spec, limits, shotlist, manifest, band-off and adjudications hashes); section A and the whole-film gates are never cached. Proof on the same E13 slice: the replay run re-measured only the shot overlapping the changed chunks (19s vs 2m31s fresh) and its outcomes are canonically IDENTICAL to the fresh run's; the cache-enabled fresh run is identical to the no-cache run.
- **Parallel deliverable gate (render_chunks).** When final_gates will run (audio master bound, plan confirmed, full join, final.mp4 present), the driver now launches it in a thread before the check_render block and the final_gates block awaits it; the gate command is built once, every record write stays in the main thread, and the verdict path is unchanged. The two gates judge different artefacts and share no data; serially they cost their sum (E13: 4,651 s + 6,020 s).
- **Hung-chunk watchdog (render_chunks.run_render).** Chunk renders run under a poll: no output growth AND a process-group CPU rate under 2% of one core over the whole window (TAL_RENDER_HANG_SECONDS, default 600) means HUNG — the group is killed and the driver fails loudly. The CPU test is a rate over the full no-growth window, so a busy worker throttled on a loaded box is never mistaken for a hung one (the first form of this test used an absolute 1 s CPU threshold and killed a spinning worker on this contended VM — the rate form is the fix, and the standing test runs all three worker shapes: hung, busy, producing). This mechanises the standing rule E11's ~9 h loss wrote; the bundle and probe subprocesses keep plain run() (the proven hang site is the chunk render).
- **Standing tests.** `tools/gate5_speed_tests.py` (25 checks: scoping in both directions, the registry guards, extraction parity on a film-like encode, the three watchdog shapes, the cache cycle incl. header-mismatch) — ALL PASS. Affected suites re-run: batch11 ALL PASS; batch15_h ALL PASS (with the H13 rewrite above); batch17_c 86/86; labfix + outcome-negative checker suites ALL PASS; render_pipeline_negative_tests PASS. No episode packet, no library template and no oracle definition was touched; the E14 box job's bundled toolchain is unaffected.
## 2026-12-05 — Programme item (b): the two wrong oracles' remainder, gate_outcomes classes, the verify-and-sign bridge, thumbnail before publishAt

The whole-system synthesis (§2b, incl. Addendum 3 / A9.2) closes. The two oracle mechanisms themselves were replaced on 2026-12-03 (commit 08dd8f9, v2.12 item 6 remainder); this landing proves them on real inputs, closes the one scoping gap the proof exposed, and builds the three missing pieces around them. No verdict definition changed beyond the two named oracles; no episode packet was touched (E12/E14 records were consumed as fixtures only, never modified).

- **Highlight oracle — real-input proof (E12).** Band-off references were produced from E12's own sealed project (14 references, one per banded shot, via the production `--band-off` mode) and the current checker was run over E12's actual film. Under the pre-fix oracle the recorded run read all 13 warmth measurements at delta 0.0–4.5 (FAIL, reference = the next shot's first frame); with the same-shot band-off reference, 8 of the 13 read 6.5–22.9 (PASS). The remaining 5 read 3.0–4.3 — proven a cross-pipeline raster term, not a band defect: the film was rendered 2026-12-01 by the E12-era pipeline and the references today, and 73% of the pair's changed pixels lie OUTSIDE the band rect, concentrated on glyph/page edges (flat regions agree to <1 unit), which inflates the oracle's diff-bounds to page size and dilutes the warmth mean. On same-pipeline pairs (with-frame and band-off frame both rendered today from E12's project — the production condition, since the driver renders film and references in one run) all 8 measured shots read delta 28.5–39.6 with tight true band bounds (e.g. E12_24: 561x112, delta 33.3, vs 619x884 / 3.7 cross-pipeline). E14's Gate 5 §D passed on every banded shot under the same production condition. The containment-family lines in the film run are computed inside the inflated bounds and fall with them; E12_40's containment line reproduces identically on the same-pipeline pair (painted bounds agree across pipelines), so it is a property of E12's sealed data — already adjudicated at E12's Gate 5 — not of the oracle's reference, and the closed packet is not reopened. Negative direction stands: the item6r fixtures (band-off reference of another page → FAIL; no reference → UNDETERMINED, never a verdict) plus the gate still biting at low measured warmth.
- **doc_zoom_centre — pan-zoom scoping (the residual gap).** The Dec-3 scoping covered pan-h/pan-v; a declared **pan-zoom** still fell through to the push-in centre test in the band-less branch, and its band was judged whole at the end state. The layout's pan-zoom lands on the LAST spoken region, whose centre is by construction not the document centre (contracts.mjs camera_move) — E12's three band-less pan-zooms passed only because their last region happened to be the page centre. check_render section A now scopes pan-zoom by its declared intent: the camera record's own consistency (both end states present; the move actually travels or actually zooms — the anti-relabelling control; the ≥0.25 zoom-change rule stays with the visible-zoom test that already reads the same states), and a banded pan-zoom's band is judged half-and-half at the declared from/to states on the axis the states actually travel, exactly as a pan's is. Proof on real inputs: the current checker over E12's sealed manifest (79 shots, 30 doc elements incl. 11 pan-zoom and the five recorded pan-v false FAILs) — section A PASS, 0 fails; and over E12's full film with segments — section A PASS again. Standing tests in v212_item6r_negative_tests.py: an honest band-less pan-zoom landing off-centre (E12_20's real cam values) passes; a "pan-zoom" that neither travels nor zooms is rejected; a banded honest pan-zoom passes. All pre-existing doc_zoom cases hold unchanged.
- **gate_outcomes classes (adjudication).** The adjudication record may now carry `gate_outcomes` class entries — {class_key `<gate>:<metric>:<slug>`, gate, metric, covers (an explicit check_id list, or omitted = every FAIL of the class in the record), root_cause, checker, checker_run, film_sha256, evidence, regression_case, seated_voices, sign_off, recorded_on, expires}. `adjudication.validate_class_entry` judges the shared fields once (allowlist, fixed checker map, film hash, checker-artifact evidence, roster-exact sign-off, 90-day expiry — fixes 1/3/4/5/6 hold per class identically); the apply tool resolves the cover set against the record's standing FAILs (a covered check that does not stand at FAIL refuses; same-class FAILs left uncovered are printed as still standing, never silent), expands each covered check into an ordinary instance release carrying class_key + class_covers + class_sha256 (canonical hash of the class's defining fields), and runs every instance through the ENTIRE existing pipeline — validate_release, checker-version, fix-13 reproduction, evidence by hash, register row, checker-defect ticket. The record gains a `gate_outcome_classes` table {class_key, gate, metric, covers, root_cause, register_ids, class_sha256}; the seal (`_released_outcome_errors`) additionally requires every class-carrying release to match that table — hash recomputed from the release's own class fields, cover set naming the check, register id among the class's ids — so a release wearing a class it does not belong to refuses. The prose ruling is now a rendering: `render_gate_ruling.py` generates it from the record (class sections with the original FAIL details quoted from the record, individual releases, still-standing FAILs), never the source. Standing tests: gate_outcomes_class_negative_tests.py (11 checks — happy path discharging two same-metric FAILs while another class's FAIL stands, partial cover, ghost cover, self-declared roster, 2099 expiry, unreleasable class, hash binding, ruling render) and four seal-side cases in scripts/test_episode_state.py::AdjudicationPath (clean seal; missing table blocks; hash mismatch blocks; cover omitting the check blocks).
- **verify-and-sign bridge.** New command `verify-and-sign-run-record` (TOOLCHAIN/SYSTEM/scripts/python/verify_and_sign_run_record.py + scripts/ wrapper): takes a remote unsigned run record + the film + the packet and signs locally ONLY after the seal's own verification, reused from episode_state (never re-implemented): already-signed refuses (nothing to bridge), a non-verifying signature refuses (rewritten after signing); recorder shape (_run_record_errors); the film's SHA-256 must equal the final_gates entry's bound hash; exactly one final_gates:final with outcome PASS (unreleasable — a failing final gate refuses); no blocking siblings; released siblings pass _released_outcome_errors (with --episode-record for the register binding, required when such entries exist); checker identity binds the canonical check_render.py as it stands now + the film hash; the band-off map resolves in the packet when bound or when highlight verdicts exist (fixes 9/12); spec hash equals the in-force spec; the bound preflight record is present by hash, self-verifies, and declares no FAIL verdict; the film hash names a file present in the packet. Signing uses render_chunks' write discipline (seal_key.sign_record + canonical bytes). Standing tests: scripts/test_episode_state.py::VerifyAndSignBridge (8 — sign + full seal consumption via _final_gates_binding_errors; tampered film; mismatched preflight; blocking sibling; failing final_gates; already-signed; forged signature; film outside the packet). **E14 end-to-end (real inputs):** the bridge REFUSES E14's actual unsigned record against the delivered film — the record binds the broken assembly's hash 01bc5cb1…, the delivered (repaired) film hashes 6a98d2a0… — and, on a labelled construction carrying E14's real outcome set with the film hash pointed at the delivered film, refuses again on its standing final_gates FAIL. The preflight binding verifies POSITIVE on the real inputs (the packet's preflight record is found by the bound hash f3fa5520…, self-hash verifies, no declared FAIL verdicts). The honest content of the proof: no signable record exists for the delivered E14 film — the repair was local and never produced a recorder record — and the bridge exposes exactly that gap instead of papering over it; E14's publication therefore still travels the ruling-record route, and the bridge is the route for every future box/Actions record.
- **Thumbnail before publishAt (youtube_upload).** `set-visibility` gains `--thumbnail`: after the caption read-back and BEFORE the videos.update that sets publishAt (or publishes), it calls thumbnails.set on the still-private, still-unscheduled draft and binds `thumbnail_sha256` into the visibility record — the order whose absence cost E13 two HTTP 403s and a manual Studio step. The manual order is recorded in docs/RUNBOOK.md's publication section (thumbnail on the unscheduled private draft first, then the schedule, whichever route sets it). Standing tests in scripts/test_youtube_upload.py::VisibilityOrderingTests: thumbnails.set is observed before the publishAt update and the record carries the thumbnail's hash; a thumbnail failure means the update never happens.
- **Suites.** v212_item6r_negative_tests 0 failures (incl. the 3 new pan-zoom cases); gate_outcomes_class_negative_tests 11/11; scripts.test_episode_state 304 OK (incl. the 4 class + 8 bridge cases); scripts.test_youtube_upload 85 OK (incl. the 2 ordering cases); test_rules_docs 12/12 (run in two parts on this VM — the suite is slow under contention; the RUNBOOK-touching test_runbook_front_commands_match_cli_parser is among the passes). scripts/test_v211_batch10.py shows 3 fixture errors IDENTICALLY on the pristine base in this environment (pre-existing local limit, owner-verification fixtures; not a regression). The standalone adjudication_hardening file named in the item-6 record does not exist as its own file — its constructions live in the item6r suite and AdjudicationPath, both green above.

## 2026-12-05 — Programme item (d): voice, text-side — pronounceability lint, the mechanised rounding distinction, single-capture dispositions with a generated repair log

The whole-system synthesis (§2d / §4, Option 1 — nine audit voices plus the owner's own measurement) closes. The single-take rule, the no-splice rule, the digit-accuracy acceptance rule and the 10-attempt ceiling are untouched; no sealed voice record was modified (E12/E14 records were consumed as fixtures only). Generation was never the bottleneck — E14's 13 takes spanned 31 min 53 s elapsed — the lottery was the text, and the clerical re-entry around the seal was the rest.

- **Pronounceability lint (new tool, advisory by design).** `pronounceability_lint.py` (TOOLCHAIN/SYSTEM/scripts/python/ + scripts/ wrapper) runs at the Gate 2 → Gate 3 boundary, BEFORE the lock seals, over the narration's spoken body (the story format's eight sections; production apparatus in the same file — E12's word-count table — is not speech and is excluded). It names the measured garble loci as findings: `long-digit-string` (a digit-form figure of 7+ digits; high at 9+), `decimal-tail` (a long figure whose decimal tail is read digit by digit — E14's cents class, .53 heard as .25), `season-year-phrase` (the "(in the) summer of YYYY" shape — flipped to 1894 in six of E14's thirteen takes), and `figure-cluster` (3+ figure tokens in one sentence, low). Small counts and word-friendly decimals are not loci (E14's 158/503 counts and the 18.4 rate never garbled). The lint ADVISES: exit 0 means it ran, exit 2 means it could not run; findings are recorded as the episode's report artifact (--report JSON), never a lock failure and never a dispatch block — the rewrite happens on the draft, which is the only place a wording fix is cheap. **Proof on E14's actual locked text** (fixture: TOOLCHAIN/tests/fixtures/progd/e14-narration.md): all six measured loci are flagged — the silver total 168,674,682.53 (long-digit + decimal-tail), $64,873,024.06, $83,042,347, $58,633,295.71 (each long-digit; the two with cents also decimal-tail), the key figure $62,315,400 (as key-figure-full-read, below), and "In the summer of 1893" (season-year). **Control:** E12's narration (figures in word form) yields zero figure tokens and zero findings — the lint discriminates the text, not the episode.
- **The rounding distinction, mechanised.** The episode declares its figures in a spoken-figures manifest beside the narration claim map: {exact, claim, key, spoken} per figure — the story's key figure read in full once (key: true), every other figure spoken rounded while the screen and the ledger keep the exact value, and a verbatim quotation's figure marked "quoted": true (X5 forbids rewriting it; the lint notes it at low severity instead of calling for a rewrite). Against the manifest the lint checks the distinction itself: `key-figure-full-read` (a declared key figure standing in digit form — the deliberate full-read locus; the advice is the synthesis's 10–20-second pronunciation pre-flight on that line before the full take, and a known key figure draws no generic rewrite advice), `rounding-not-applied` (a non-key figure still standing in digit-by-digit form — the rewrite to its declared spoken form is named in the finding), `unmarked-figure` (a figure token no entry covers), `spoken-form-missing` (a non-key entry whose exact form is gone but whose declared spoken form is not findable either), `stale-marking` (a key entry whose exact form does not stand in the text), and `rounding-declared-not-applied` (a declared spoken form that itself carries the exact digit string). **Proof:** over E14's locked text + the manifest E14 would have declared (fixture authored from the sealed claim map; key = the contract's $62,315,400), every figure that actually garbled is called for rewrite (rounding-not-applied on 168,674,682.53, $64,873,024.06, $83,042,347, $58,633,295.71 — 28 such findings in all), the key figure is flagged full-read at both its occurrences, the quoted $100,000,000 is noted low, and the marking is complete: 31 figure tokens, zero unmarked/stale/missing findings.
- **Single-capture dispositions + generated repair log (new tool).** `voice_dispositions.py` (same locations) makes the journal the single capture point the audits prescribed. `adjudicate` appends the ONE adjudication row for a take — in the gate's existing vocabulary (status ACCEPTED / DEFECTIVE-DISCARDED, the rows episode_state's V1 journal check and Decision-3 repair verification already read; E14's journal carries such rows, but they were written in one batch at seal time, all with one timestamp) — with structured `defects` [{locus, expected, heard, proof}] beside the basis. It refuses, writing nothing: a take with no completed OK row; a take already adjudicated (recorded once, when decided); a defective verdict with no proven defect or an incomplete one; an accepted verdict carrying defects or lacking the audit basis. `render` generates the repair log from the journal — the disposition table plus exactly one '## Repair N' section per repair take, each '**Defect proof.**' block from the replaced take's adjudication and each '**Post-repair verification.**' block from the replacement take's own — and refuses to render a repair whose replaced take carries no adjudication row, rather than fabricating a proof. **Proof on E14's real record** (fixtures: the sealed journal, episode-state record and voice.md): the generated sections replace the hand-written tail of voice.md in a copy, the record is rebound to the copy in memory, and the gate's own `_tts_journal_errors` + `_repair_log_errors` pass CLEAN — exactly as they pass over the sealed original (the baseline is asserted too). Substance: all 13 takes are accounted for (12 DEFECTIVE-DISCARDED + r12 ACCEPTED); every garbled token the sealed record names appears in the generated section for its take (silver 168,647,682.53 / 168,644,682 / 168,674,482.53, reserve $64,873,324.06, liabilities $83,042,247 and $80,042,247, February bonds $58,632,295.71 / $58,333,295.71, the cents .25, the year 1894 at its six takes, and r11's dropped 'four hundred' group), and the acceptance lands in Repair 12's verification block as in the sealed record.
- **Suites.** TOOLCHAIN/tests/test_pronounceability_lint.py (13 tests) + test_voice_dispositions.py (11 tests) — ALL PASS, registered in front-test-boundary.json as extended_active (24 rows; the default ACCEPTED pins are untouched and select_groups/validate_suite_source_registry pass). Affected suites re-run: test_voice_dispatch 7/7; scripts.test_episode_state + scripts.test_youtube_upload (the CI-required pair); TOOLCHAIN/tests/test_rules_docs.py. No episode packet, no gate definition and no journal-format rule was changed: adjudication rows were already the gate's vocabulary, and the new row writer emits exactly that shape (part/take/status) plus the structured defects the gate does not read.

## 2026-12-05 — lib-2.16: chart label reserve (DualLineChart2) + the acoustic-onset binding — two owner-found E14 defects fixed at the root

The owner caught both defects watching E14's delivered film (Gate 5): (1) in E14_35 the first-point value labels sat essentially on the chart plate's left edge; (2) in many places a kinetic word appeared well before the narration spoke it and waited on screen. His ruling: E14 publishes as-is; both defects are fixed at the source so they cannot recur. E14's packet and film were consumed as fixtures only — never modified.

- **Defect 1 — diagnosis (measured).** E14_35 (DualLineChart2, "THE RESERVE, MONTH BY MONTH"): the plate spans x 63.36–1856.64, the plot x 99.36–1820.64; the first-point callouts (~$101M / $100M) sit flush at the plot's left edge (36 px from the plate; the film's ink measures ~30 px), the first axis label MAR 1893 starts at x 57.59 — **5.77 px OUTSIDE the plate** — and SEP 1893 ends 3.36 px from the right edge. Root cause, one sentence: `chartScaffold` insets every chart plot by a fixed 36·s per side while DualLineChart2 **centres** its first/last-point callouts and axis labels on their points, so the label's own half-width was never reserved inside the plate, and no gate measured chart label boxes against the plate.
- **Defect 1 — fix.** `layout.mjs` gains `dualLineReservedPlot`, applied in the DualLineChart2 dispatch only: the plot is narrowed by the widest start/end label half-width (first/last-point callout widths and first/last axis-label widths via the builder's own `measureText`, plus the 11 px endpoint marker reach) plus the new margin `limits.json mech.chart_label_plate_margin_px_at_1080 = 40` (read through `MECH.CHART_LABEL_PLATE_MARGIN_PX`), plus a 0.5 px round2 quantization guard (the point→label round2 chain measured 0.015 px of dust on E14_35's SEP 1893). `limits.mjs` is regenerated from limits.json by the sync formula — recorded plainly: a first build with the constant present in limits.json but not yet in the generated mirror produced NaN plot geometry and a joint-solver failure that looked like solver fragility; it was neither (with the mirror regenerated, the same data builds), and the mirror step is part of this change. The original DualLineChart and every other template keep the scaffold's plot untouched.
- **Defect 1 — standing check + proof.** New `tools/chart_plate_margin.py` (still_preflight layer `chart-plate-margin`, margin from the same limits key): every label/callout box of an enforced kind is measured against its own shot's chart plate; a box inside the margin fails the preflight. Scope is kind-pinned (`ENFORCED_KINDS = DualLineChart2` — a kind joins only with a matching layout reserve; other kinds are measured and counted, not failed). On E14's sealed manifest: **FAIL, 6 violations on E14_35** (axis label −5.77 px; both first callouts and both last-side boxes at 36.00 px). On a fresh build of E14_35's own shotlist data with the fixed layout: **PASS, 0 violations** — binding gaps 40.49–40.50 px, first callouts at 82.27 px (centred on their points again), plot inset 82.27 px left / 73.13 px right. Golden proof: all 26 golden manifests byte-identical before/after (the golden DualLine shot uses the original template; the successor has no golden). Standing suite `tools/chart_plate_margin_negative_tests.py` ALL PASS (sealed-manifest red case, corrected-build green case, boundary at margin ±0.5 px, unenforced-kind scope, missing-plate fail-closed).
- **Defect 2 — diagnosis (measured).** For every text-carrying shot, each word/group reveal (shotlist `at`) was compared against (a) its ASR stamp — the reference the pipeline itself uses — and (b) its acoustic onset, derived from the narration master's measured silences (ffmpeg silencedetect −42 dB for the diagnosis; the shipped module reproduces the interval set in pure stdlib). Against the stamps: lead > 0.05 s on **0 of 929** words-mode words (the sealed preflight's word_sync PASS is genuine — against that stream). Against the audio: **45 words lead by > 0.10 s, 30 by > 0.20 s, 18 by > 0.35 s, 10 by > 0.50 s, worst 0.95 s** (E14_12's first group "The answer is a machine — and Congress built it.", stamped 66.66, spoken 67.61); the owner's example E14_13 "Start": stamped 70.50, spoken 71.44 (0.94 s; the master carries a measured silence 70.55–71.44 in front of it). 24 of 59 KineticStatement shots carry a > 0.20 s offender; the offenders are sentence-initial words after pauses (The/How/Start/Who/And/Now…). Root cause, one sentence: Whisper stamps a post-pause word at the pause's start (its segment/atom start), `narration_assembly` emitted reveal times from those stamps, and `word_sync_audit` certified the shotlist against the same stream — the pipeline's only timing reference was the stream carrying the error, so no gate ever compared a reveal against the audio. (This is L239's unimplemented check, now built with an acoustic reference.)
- **Defect 2 — fix.** New shared module `tools/acoustic_onsets.py`: silence intervals from a PCM WAV (10 ms frames, threshold/min-silence from the deliverable spec's new `word_sync.acoustic_silence_threshold_db = -42` / `acoustic_min_silence_s = 0.08`, registered in deliverable_spec.py's closed schema) and `refine_onset` — a stamp at a measured pause's head (within a 0.10 s guard) refines to the pause's end; a pause starting inside the span, or running past the span's end + 0.25 s, does not move the onset (the genuinely spoken word before E14's pause keeps its stamp — pinned in the suite). `narration_assembly` (words + groups, via `assemble_shotlist`) emits `at` from refined onsets when silences are supplied; `word_sync_audit.audit(..., silences=...)` judges early/late against the same refined onsets, so assembly and audit agree by construction, and a violation names the acoustic onset and the stamp it replaced. `still_preflight` locates the master by the sealed alignment's `narration_sha256` among the packet's audio files and any `--audio-file` assets, computes the silences once, and supplies them to BOTH layers; applicability is derived from the data (Class M1): a packet with no text-carrying statement shots proceeds unmeasured as before, but text-carrying shots with no locatable or unmeasurable master make the preflight **INCOMPLETE** — the binding fails closed. The record gains an `acoustic_onsets` section; both new modules join the receipt (H9 pattern). Sibling loading follows the module's own rule (loaded by file location with an import-system fallback, like `_normalizer`) so the pinning suite's copied-module harness is unaffected.
- **Defect 2 — proof on E14's real data.** Audit of the sealed shotlist + corrected ASR + the real master's silences: **41 violations over 939 acoustically checked reveals**, naming the owner's examples (E14_13 "Start" 0.94 s; E14_12's group 0.95 s); without silences the same audit reads 0 violations (the circular pass, reproduced). The same shotlist re-assembled with silences audits at **0 violations**; E14_13's "Start" reveal moves 70.50 → 71.44 s, the measured spoken onset. Standing suite `tools/acoustic_onset_negative_tests.py` ALL PASS (20 checks: synthetic-WAV measurement + 24-bit refusal, the refinement rule and both guards, a committed excerpt of E14's real master at 69.0–73.5 s reproducing the "Start" refinement, words-mode and groups-mode audit red/green, assembly emission).
- **Suites.** New: acoustic_onset_negative_tests ALL PASS; chart_plate_margin_negative_tests ALL PASS. Re-run: labfix_successor_dualline2_tests ALL PASS; word_sync_negative_tests 21/21; fix2_wordsync + fix3_wordsync PASS; edge grid 113/113 + self-test; scripts.test_episode_state + scripts.test_youtube_upload 389 OK. v27_negative_tests 51/55 — identical verdict and identical four suite-level failures on the pristine base in this environment (frozen battery negative_tests/window_gates/preflight + trust-model; the GOOD-path preflight fixtures die at the zoom-framing layer on both trees — the recorded YuNet provisioning gap CI covers). preflight_negative_tests: FAIL sets byte-identical to pristine (same zoom-framing environment death; the word-sync layer passes on both, and the new acoustic block reports not-applicable on its no-text fixture). fix2_pinning_negative_tests crashes identically on pristine (its mutation harness resolves src/ against the temp dir under this TMPDIR — pre-existing); the deliverable-spec schema rejection it first showed is fixed by the schema registration above. No episode packet, no sealed record and no other template was touched. Landing: tagged **lib-2.16**; episodes pin it from E15 on.
## 2026-12-05 — Programme items (e)+(m): the one sample path — sample-stage web review removed, windows from one implementation, the atomic full-mix builder with one completion manifest

The whole-system synthesis (§2e + §2m) closes. Measured basis: across E13+E14 the sample-stage web reviews produced ZERO accepted defects (E14: five sample cuts, each reviewed on two routes plus stills; E13: 9 findings, 0 accepted; many were hallucinations that needed ASR controls to refute), while everything frame-changing came from the owner, the deterministic checks or the factual sweeps — and E14's Gate 4, whose largest sink was this review loop, took 9h55m. The FINAL-film review is a different instrument (E13's caught 3 accepted defects) and is untouched. Two era lines hang on one date, 2026-12-06 — the day after this landing, the D12_MEASUREMENT_FROM pattern — both keyed like D12's (the declared production date, falling back to the first seal): SAMPLE_WEB_REVIEW_REMOVED_FROM and SAMPLE_MANIFEST_FROM. E14's scene_sample (sealed 2026-12-04) and every earlier record verify exactly as before (A/B proof below); no sealed record was modified.

- **The sample-stage web review is removed, not made optional (item (m)).** For scene_sample entries in the new era, `_cold_review_errors` (D13) and `_stills_review_errors` (D14) return no requirement; `record_stage` REFUSES a cold_review/stills_review kit for such an entry, naming the removal; docs/STAGE_RULES.md D13/D14 are rewritten as removed-at-this-stage with the replacement named (the deterministic pre-cut checks — the stills pack is still assembled and measured by the stills/preflight machinery before the cut — the D16 factual pass over the full packet, and the owner's viewing of the finished film), their ids and [machine] tags preserved so the doc↔code tables cannot drift. F7/F8 at full_render bind at every date, proven by standing test. An entry whose date cannot be determined still owes the review (fail closed). The sample stage's review from now on is the deterministic checks + D16 + the owner's viewing.
- **One window implementation (item (e), first half).** `sample_windows.py` (TOOLCHAIN/SYSTEM/scripts/python/) is the single implementation of the D12 windows: beginning [0, 20 s], end [T−20 s, T], middle cue-snapped (largest cue boundary at or before midpoint−10 s; smallest boundary at or after start+20 s; the unsnapped midpoint-centred edge stands when no boundary exists on a side). episode_state's D12 constants DERIVE from it and `_d12_probe` delegates to its probe; the builder cuts exactly its output; the seal recomputes from it. Hand-verified against E14 and pinned by standing test: from the real cue boundaries around E14's middle (cue E14_059 starts 315.109, E14_062 ends 335.169) it computes [315.109, 335.169] against the sealed record's [315.112, 335.178] — agreement within 0.009 s.
- **The atomic full-mix builder + one completion manifest (item (e), second half).** `build_samples.py` (same home, + scripts/ wrapper) replaces the per-episode hand builders. It CONSUMES the hash-bound full mix + narration + cues (declared hashes verified; a mismatch is refused, never silently used) and MEASURES full-mix-ness — pooled mix level over narration-inactive 50 ms windows must exceed −45 dBFS (a narration-only file measures digital silence there and is refused; the approved E14 mix measures −29.17 dBFS) — instead of re-deriving the mix recipe, which stays the audio build's job. Window videos are rendered fresh from the frozen pilot or supplied hash-bound, each probed against its window (a duration mismatch is refused as stale/wrong — the E14 stale per-window reuse class, mechanised). Assembly is E14's verified recipe (concat stream copy; the mix sliced at the windows and encoded ONCE; 960x540, libx264 crf 20, AAC 160k, +faststart), verified before promotion (probe shape + per-window decoded-vs-master RMS within 0.25 dB). Publication is atomic: a fresh run-scoped temp dir per build (stale reuse impossible by construction), promotion excerpt-map → samples → manifest LAST via os.replace, so a failed or interrupted build publishes nothing and consumers read the set only through the manifest. The manifest (`timeledger.samples-completion-manifest.v1`) carries the cue spans it used, the measured outputs, the full-mix measurement and the input identity — SHA-256 over the mix/narration/cues/window-video hashes, the windows, the encode parameters and BOTH toolchain module hashes — and `verify_published` recomputes that identity from live inputs at consumption, so a changed input makes a published set stale and refused. The record's deliverable block is GENERATED from the manifest (`--record`), never declared beside it. A free-space guard refuses before any output when the out filesystem cannot hold 6× the inputs + 512 MB (the synthesis §2e rider).
- **The seal consumes the manifest.** For manifest-era entries the D12 measurement additionally requires the deliverable block's `completion_manifest` {file, sha256} (absent/unresolvable = BLOCKED), recomputes the windows from the manifest's recorded spans through the shared implementation and compares them against both the manifest's windows and the record's declared excerpts within 0.6 s (disagreement = FAIL), binds the manifest's measured samples hash to the deliverable block, and — when the bound preflight record carries `cues_sha256` — requires the manifest's cues hash to equal it. Honest limit, recorded: pre-manifest-era packets bind no cues in the packet, so their windows keep the historical property checks only; the recompute binds from the manifest era on, where the manifest carries the spans.
- **Proof on E14's recorded sample stage.** The new builder ran on E14's real inputs (mix sha ddfb1319…, the sealed narration 406d86b1…, cues 9c14b405… — the hash the sealed preflight record binds — and the three recorded window videos): computed windows match the sealed excerpts within 0.009 s; the output probes IDENTICALLY to the sealed declaration (960x540, 30 fps, 1802 frames, 60.067 s) and its decoded audio matches the master slices within 0.03 dB per window; `verify_published` with live inputs is clean. The output is NOT byte-identical to the sealed file (f6310d24… vs a760c350…) and this entry does not claim otherwise: the sealed file was cut at the old hand plan's edges (315.112/335.178), the new path cuts at the shared implementation's (315.109/335.169) — the inputs changed by exactly the window edges the item exists to unify, so probe + decoded-audio equivalence is the honest equivalence. A scratch packet carrying the published set + a scene_sample entry dated 2026-12-06 seals with D12 clean through the manifest and ZERO D13/D14 errors (its only errors are the minimal fixture's unrelated missing bindings: no preflight, no attestations, D16 with no topic entry). A/B: E14's real scene_sample entry through `stage_rule_errors` under pristine f6021f0 vs the new code — error sets IDENTICAL (5 = 5, all pre-existing local-resolution artefacts). Interrupted-build and changed-input behaviour are proven by the standing builder tests, not by this one-off.
- **Suites.** scripts/test_episode_state.py gains SampleWebReviewRemoval (7 tests: gate clean new-era, gate blocks pre-era, undated fails closed, F7/F8 untouched, recorder refuses both kits new-era, recorder accepts them pre-era) and D12CompletionManifest (8 tests: valid manifest clean; missing binding BLOCKED; manifest absent BLOCKED; tampered windows FAIL; output-hash mismatch FAIL; declared excerpts diverging FAIL; cues hash vs preflight FAIL; pre-era entry needs no manifest). TOOLCHAIN/tests/test_sample_path.py (14 tests: window recompute incl. E14's real numbers, fallback, refusals; builder happy path + verify, changed-input staleness + new identity, interrupted build publishes nothing and leaves a prior set intact, narration-only refused, hash mismatch refused, stale window video refused, free-space guard, deliverable block generated from the manifest) — registered in front-test-boundary.json as extended_active (14 rows). Full runs: scripts.test_episode_state + scripts.test_youtube_upload 404 tests OK; test_rules_docs 12 OK; the CI ledger self-check over every docs/ledger/**/episode-state.json on main: 59 checks, 0 failures. One defect found and fixed inside this item's own build: the builder's first mix probe required a video stream and would have refused every audio mix — it now falls back to the format duration (the only mix measurement the window calculation needs).
## 2026-12-05 — Gate repair round 4: face containment, the queue prong over every rendered surface, the in-production writer, two V1 closes, and the blocking catalogue comparison (re-attacks 3+4+5+7, all executed on f6021f0)

Three further external re-attacks of the repaired zoom/EndCard gates were worked as one round; every proven input is a standing test (red on the pre-fix tree, green on the fix). E14 is untouched — it publishes as-is; everything below protects E15+.

- **Face containment (zoom_framing_check).** The gate had eye-target, fill and crop prongs but no containment prong: the third report's portrait (1022×1536, camera 1.0→1.35, focal (0.45, 0.256), face y500 h319.3) ends with the face box at y 455..1265 on a 1080 frame — 184.8 px of the face below the frame — and passed. New prong (b4): at BOTH camera states, a judged face's frame-space box must lie inside the frame (FACE_OUT_OF_FRAME with the measured overflow in px; FACE_FULLY_OFF_SCREEN when the box misses the frame entirely; EYE_OUT_OF_FRAME when the eye point itself is off-frame). Tolerance 0.5 px (below one raster row, above float noise). Reach: photo carriers judge every face whose derived height at a state reaches 0.10 of frame height (the materiality line — below it the box is a background speck the face layer owns); doc-chain faces keep the judged-only reach (a DocPage's subject is the page; a printed portrait the camera travels away from is not broken framing). This reach closes the fourth report's Z-A (a face off-screen at both states returned PASS — "unengaged"), Z-B (end fill 0.2499 with the eyes off-frame passed on the fill technicality) and Z-C (a chin-cut static frame at 0.74 fill). The S7 standing case's legal-bounds pan now fails on containment as well as eye-target — the refusal is strengthened, recorded in the suite. No-regression control, executed: the E12 and E14 recorded manifests through run_zoom_layer on pristine vs fixed code — layer FAIL→FAIL on both; the only shot-state changes are INCOMPLETE→FAIL on shots whose previously unjudged secondary faces genuinely clip or sit off-screen (E14: _09/_33/_42/_46/_54/_75; E12: _74); **no PASS shot flips** (E14_01, zero overflow, still PASSes). Boundary note, recorded plainly: on the third report's exact input the attacker's reconstruction read dy −0.2499 (inside tolerance) while the production chain measures dy −0.25013 (EYE_TARGET fires by 0.0002); the containment verdict does not depend on that hair — overflow_end measures 184.79 px under both.
- **The queue prong reads what renders (endcard_check).** The queue-order prong read only the NEXT card's title, and the published-name scan only props.card fields. Now: (b2) judges EVERY field of EVERY card against the effective queue beyond the head (NOT_NEXT_IN_QUEUE, recording matched_queue + matched_field); the scan covers every rendered text surface — card fields, captions, statement text — whether or not a card exists on the shot (a decoy props.card can no longer hide the on-screen promise). The marker family is PROMISE_MARKERS (IN OUR NEXT FILM / IN THE NEXT EPISODE / IN OUR NEXT VIDEO / IN OUR NEXT EPISODE / COMING NEXT / COMING UP / NEXT TIME / NEXT WEEK / UP NEXT / NEXT), matched in any position in any field, with the separator family after a marker (• · : / – — - or whitespace); plain whitespace joins only when the remainder is display-case, so prose ("Next morning, the chain…") never becomes a promise while "NEXT THE PANIC OF 1907" does. Name forms gain the year-reordered form computed from a name's own trailing year ("Crash of 1929" → "1929 CRASH") and the pluralised PANIC form ("PANICS OF 1907"); E1's recorded aliases gain "The Great Crash" in docs/series-catalogue.json. Full-name mention matching only — the prose controls pass.
- **No-card obligation — ownership (E-E).** validate_shotlist shapes an EndCard if present (at most one, last) but never requires one; the obligation therefore lives in THIS layer: a shotlist declaring an episode identity (non-empty string or positive integer) with no judged card returns state NO_CARD with status INCOMPLETE and a reason naming the layer as owner. Undeclared fixtures keep NO_CARD/PASS. A declared episode whose EndCard carries no judged text remains FAIL.
- **The in-production writer (E-F).** SELF_TEASE existed but nothing wrote `in_production`, so an episode's own topic still headed the queue and promising itself passed. The lifecycle now has one writer per transition: catalogue_check.start_production (pure; moves the queue entry into in_production; idempotent for the same topic; refuses a second concurrent production, a published topic, or a topic not in the queue) is called by episode_state.record_stage for topic stages — a topic stage dated on/after PRODUCTION_CATALOGUE_FROM (2026-12-06) REQUIRES the --catalogue-topic/--series-catalogue pair and is refused without it; earlier topic stages record as before. append_published clears a matching in_production (queue → in_production → published). The EndCard assessor judges against the EFFECTIVE queue (in_production excluded): the in-production episode's correct promise is the next queue entry after itself; promising itself fails SELF_TEASE.
- **V1 — two claims reproduced in substance and closed.** (i) The seal did not re-derive layer verdicts: a record whose layers claim PASS over a FAIL section, self-hash recomputed, was accepted by the era check. _d6_rootfix_era_errors now cross-checks, as non-excusable FAILs: layers.<name> must equal the record's own zoom_framing/endcard section status, and each section's status must equal the verdict derived from its own cards/shots. Executed refusal: "the preflight layer endcard reports PASS but the record's own endcard section reports FAIL". Residual, stated plainly: a record fabricated consistently throughout remains the attestation class the trust model already records (the seal is an unkeyed sha256 by design; the seal-key holder is the owner's own agent, trusted by design; git history is the transparency log) — not redesigned. (ii) One unsigned overrides.json row DID clear all five rootfix refusals of a stripped post-cutoff record: the five blocks carry the key rootfix_binding, which was not in NON_EXCUSABLE. NON_EXCUSABLE now also contains rootfix_binding and stale_catalogue; the standing test (OverrideCannotExcuseRootfixBindings) shows the five refusals standing over a row naming every excuse key. The genuine E14 packet was also verified read-only: its scene_sample entry (2026-12-04) predates the rootfix era and its record carries no zoom/endcard sections — the era machinery does not apply to it, and nothing about E14 changes.
- **Catalogue-vs-channel comparison is BLOCKING (W3, settles V2).** The comparison existed (catalogue_check.compare_catalogue) but ran in the publication route as a post-hoc warning after the visibility change. youtube_upload's set-visibility now sequences append → compare → visibility: the catalogue step runs after channel verification and the caption read-back and BEFORE the thumbnail and the videos.update; a non-ok verdict raises, naming the verdict (incl. unclaimed_uploads), and the visibility change is never committed; the verdict is bound into the visibility record as catalogue_verification. append_published is idempotent for the same (topic, video_id) pair, so a blocked publication re-runs cleanly once the disagreement is resolved — E14's scheduled append flow (2026-12-08) is unaffected in shape: append first, then compare, then visibility. Standing tests (CatalogueBlockingTests): the fifth report's simulation (one unclaimed upload, SIMULATED_NEW_PUBLICATION) blocks with update_video_status never called and the upload named in the error; the control publishes with the verdict bound ok.
- **Stale catalogue at the layer — decision reaffirmed.** The EndCard layer judges the catalogue file it is handed; a hand-edited internally-consistent catalogue passes the layer and is refused by the SEAL's SHA pin (proven in reports 1–3). That split is by design and is NOT moved into the assessor: freshness of the canonical file is the seal's control, and channel-truth is now the blocking publication comparison above.
- **Suites.** root_gates_negative_tests ALL PASS (incl. the ROUND 4 section: Z8 assessor+adapter+inside-control, Z-A/Z-B/Z-C, N1/N2/N3, W1/W2, E-A four wordings, E-B caption+decoy, E-C/E-D + prose control, E-E declared string/int, E-F self/next); license_endcard_negative_tests ALL PASS; catalogue_check_negative_tests ALL PASS (incl. start_production lifecycle); scripts.test_episode_state 312 OK (incl. RootFixEraBindings cross-checks, OverrideCannotExcuseRootfixBindings, ProductionCatalogueMarking); scripts.test_youtube_upload 88 OK (incl. CatalogueBlockingTests); the shipped-ledger self-check over docs/ledger runs 59 checks, 0 failures under the new code and catalogue. preflight_negative_tests fails IDENTICALLY on pristine b54519d in this environment (its harness subprocess never writes the record file on this root VM) — not a regression; CI is the binding proof for that suite. Every new standing test was also run against the pristine base: all fail there (the escapes), all pass here.
- **Seventh re-attack addendum (same round, executed on f6021f0 through the real layers).** Z-D (logic order): assess_face returned early on `not engaged` BEFORE the eye-target/body/crop prongs — a judged zoom-out face (start 0.348, end 0.2489, dy +7.420, aimed at the feet) went unjudged; the return now keys on `not judged`, so every prong runs on a judged face (the attacker's fixture reproduces dy 7.4203 and fails EYE_TARGET, assessor and adapter). Z-E (eyes): EYE_OUT_OF_FRAME now judges BOTH eye points — recorded landmarks when the face layer's eye path trusts them, else the box's eye band (0.30/0.70 at band-centre height) — replacing the single centre point a half-out face could pass; the attacker's fixture fails containment, and a straddle construction (end box [−138.4, +266.6], centre +64.1 inside, left band eye −16.9) proves the eye rule itself. Z-F (attestation erases measurement): a depiction/false_face row may no longer exclude the carrier's DOMINANT judged face — such a face is judged and the row is recorded on its record as a contradicted claim (adjudication_claim); secondary faces beside a judged subject (S6X) and never-engaging faces keep the exclusion path, so the P13B receipt discipline survives only for a claimed face that never engages. Two standing expectations were superseded with reasons recorded in the suite: P9 (the depiction-rowed static framing is now a judged PASS on E14_21's real framing — round 3's INCOMPLETE was the floor when the alternatives were erasure or nothing) and P13B (the pair over the only, dominant face now judges it). E-G/E-H/E-I were re-proven against this round's code and are standing adapter tests: the kicker-less PhotoCard whose title carries the promise (PhotoCard renders no kicker — detection keys on rendered fields), NEXT EPISODE added to PROMISE_MARKERS, and the double-tease subline failing on both names (mechanically derived year-reorder "1929 CRASH" + queue[2] mention), with the unrelated-prose control passing. **Sweep effect on the recorded manifests, reported plainly, nothing loosened:** E12 unchanged; E14 gains exactly two transitions — E14_21 INCOMPLETE→PASS (its depiction row no longer erases its dominant face; the judged framing passes, as round 3's unrowed run already showed) and E14_72 INCOMPLETE→FAIL (a depiction-claimed dominant face, end_h 0.370, now judged: EYE_TARGET, dy +0.298 against the 0.25 tolerance — a real miss the attestation was hiding). E14's packet and film are untouched; both findings are E15+ protection working as designed.

## 2026-12-05 — Programme item (f): authoring-time validation — the design-time cap pre-check and small-batch validation on the draft cue→shot mapping

The whole-system synthesis (§2f) closes; the design-time cap pre-check is the E13 lesson parked 2026-12-02 ("run a cap pre-check on the draft mapping at design time so splits and re-templating are designed, not patched"), demanded again by three audits. Measured basis: E13's first shotlist build failed the frozen validator with 25 violations in five classes (statement caps, tail rests, the NumberCard 12-char cap, focal/face audits, asset binding — the recorded list is build/validator-run1.txt on episode/e13), every one computable from the cue→shot mapping before sourcing or rendering, and all found only after the whole 75-shot design was written, so the fix was a redesign round; E14's first pass was 70 findings over 33 of 75 shots in one batch.

- **One implementation, two moments.** The four per-template blocks that carry the design classes were extracted VERBATIM from validate_shotlist._main_inner's per-shot loop into module-level functions — check_numbercard_design (value cap, anchored-count span, final-value and label holds), check_statement_design (statement word/char caps, word/group timing integrity, both tail rules), check_endcard_design (title/subline caps + card holds; the last-shot position rule stays in the loop — it is a whole-shotlist property), check_complexity (complexity budgets + the static-first contract). The validator calls them exactly where the inline code stood; no cap, constant or message changed. Proof of behaviour preservation: the full validator's output on the sealed E13 and E14 packets is BYTE-IDENTICAL before/after the extraction, and tools/negative_tests.py is byte-identical too (its one failure — an R8-F4 layout-side expectation — is pre-existing on pristine 3fc1ff8 in this environment).
- **The pre-check is a driver, not a second checker.** tools/design_precheck.py imports validate_shotlist and calls its per-shot functions — the extracted four plus check_asset_binding, check_focal_face, check_face_record, check_rendered_strings, check_value_text_binding and check_text_fidelity (statements AND quotes against the locked cues, so a planned QuoteCard is validated against its narration passage at design time) — over the DRAFT mapping: the builder's assembled shotlist + pool + cues, accepting the frozen pool shape or the pool-src list shape the design stage holds. The mechanism constants follow the loaded limits file through the same A15 rebinding the validator performs; a limits file without the mech section fails closed. Every violation is reported in the validator's own words, all at once. Whole-shotlist properties (coverage/tiling, EndCard position, no-repeat, claim/banned scans, mechanism bindings) are deliberately NOT in the pre-check — the full validator remains the build backstop for them, unchanged.
- **Small batches are the same tool.** check_design(..., only=[ids]) (CLI: --shots) checks only the named batch — an unknown id is itself a violation, never a silent skip — so the episode builder validates each batch as it is assembled and the full draft before writing the frozen files. The harness wiring is recorded in docs/FROZEN_FORMAT_V1.md (the build sequence beside the validator paragraph): the builder calls check_design() per batch and stops on a FAIL; only a clean full-draft pre-check proceeds to sourcing/prep/render.
- **Proof on real data.** (i) E13 leg: the run-1 shotlist was never committed (the redesign replaced it), so the standing fixture (TOOLCHAIN/tests/test_design_precheck.py, 6 tests, registered extended_active in front-test-boundary.json) rebuilds the defects from the RECORDED run-1 evidence — the quoted Fort Knox audited line/narration, E13_16's recorded focal (0.30, 0.30) and face box (0.21, 0.18)-(0.26, 0.25), E13_14's recorded face centre (0.49, 0.20), E13_30's exact holds (1.08 s / 1.92 s against the 2.40 s requirement), E13_39's 0.76 s count span — and the pre-check reproduces all five classes with the validator's messages (E13_16's proximity message verbatim); the corrected twin of the same fixture passes clean. (ii) Sealed mappings: the pre-check PASSes E14's sealed mapping (76 shots, with its real assets dir) and E13's sealed mapping (62 shots) — the designs as fixed are clean on the design classes. (iii) A synthetic draft with one planted violation per class fails in ONE run naming all five classes and nothing outside them; the CLI end-to-end test shows FAIL exit 1 listing everything, then PASS exit 0 on the corrected data. (iv) Suites: test_design_precheck 6/6 OK; scripts.test_v211_batch4 (imports validate_shotlist) ALL PASS; the CI unit suites and rules-docs run with this landing (see the commit's CI).
- **Not in this item (recorded, not silently dropped).** The synthesis §2f rider — removing the summary→script→shotlist transcription step so the authoring brief is generated from the canonical claim rows — is an authoring-workflow change at Gate 1/2, not a validation move; it is NOT built here and remains open beside item (f)'s validation half, which this entry closes. The stage_preflight --packet rider of §2f was already executed in the quick list (Track A).

## 2026-12-05 — Verification fix round 2: the unified checks attacked again — licence parentheticals, scale-blind binding, figure shapes, banned-scan normalisation, the mandatory catalogue step, and the audio verdict at the seal

A further external verification (executed on main at b6a31dd and on the real E14 packet) proved ten more gaps in the checks the earlier rounds built; each proven input is a standing test. E14 is untouched (publishes as-is by the owner's decision); every fix protects E15+. Item 4 of the original round was verify-only and its verdict is recorded first.

- **Item 4 VERDICT (executed, round 4's W3 claim CONFIRMED).** On current main, `cmd_set_visibility` runs `_catalogue_step` (append → compare) BEFORE `update_video_status` and raises on a non-ok verdict; the standing CatalogueBlockingTests pass (an unclaimed upload blocks with the upload named and the visibility call never made; the control publishes with the verdict bound into the record; a re-run after a block is not wedged). The b71507f-era refutation (opt-in, post-upload, warning-only) no longer describes the code.
- **Item 1 (licence versions).** The version token is pinned to the Creative Commons versions that exist (1.0, 2.0, 2.5, 3.0, 4.0); CC0 is admitted bare or as CC0 1.0 only. 'CC BY 9.9', 'CC0 9.9', 'CC BY-SA 9.9', 'CC BY 999999' refuse; every licence string in the repo's real pools still passes (enumerated in the standing test).
- **Item 1 extended (licence parentheticals).** The trailing parenthetical may carry only provenance: a parenthetical containing a rights or uncertainty word (NonCommercial / non-commercial, NC, ND as tokens, probably, pending, unverified, claim, uncertain, unknown, unclear, not cleared) refuses — 'CC BY 4.0 (NonCommercial)', 'Public domain (probably)', 'CC0 (pending confirmation)' all failed before this round and refuse now. Word-boundary matching keeps real provenance clean ('National Numismatic Collection' carries no NC token). **E13's newspaper string is named here as required:** '1933 US newspaper via Internet Archive microfilm collection; renewal-era copyright not documented — owner decision 2026-12-02: evidence use inside the video only, never thumbnail/promotion' — the only non-'Public domain' string in E13's pool, REFUSED by the pre-round grammar. It is admitted EXACTLY as written in `_LICENSE_ENUMERATED` under its own family ('owner-decision evidence use (enumerated)'): it records an owner decision (2026-12-02) for evidence use inside the video only, never thumbnail/promotion, with renewal-era copyright undocumented — it is NOT a rights clearance, and the general grammar is not loosened for it. The standing test enumerates the real strings from the e12/e13/e14 packets (branch strings embedded verbatim).
- **Item 2 (props-level claim).** `_claim_bound_elements` also yields the props dict itself when it carries a claim key; a props-level placement of a superseded value refuses exactly as the element-level one does, and a correct props-level binding passes.
- **Item 3 (qualifier binding, with the strictness sharpening).** When a ledger row states its value as a bound (vocabulary: more than / at least / over / nearly / under, parsed from the claim text and the claim_value cell — never the source column), the shot's labels must carry the bound's screen form AT FULL STRICTNESS: more than / over → OVER or MORE THAN; at least → AT LEAST or OR MORE; nearly → NEARLY; under → UNDER, OR LESS or LESS THAN. 'OR MORE' on a more-than row FAILS (it admits the equality the bound excludes). Proven on E14_33's shape (C18, 'more than $147,000,000'): bare count fails naming OVER, 'OR MORE BY JULY 15, 1893' fails, 'OVER $147,000,000 BY JULY 15, 1893' passes; unqualified rows unaffected. The qualifier regex also folds abbreviated scales ($147M) after the item-6 anchor fix below.
- **Item 5 (status allowlist).** The refusing-status deny-list is replaced by an allowlist of bindable status heads — verified, confirmed, corrected, supported (the standing word is the status's first token; the ledgers annotate it: 'verified (Gate 2: …)'). A row binds only when its status is empty (the pre-status-column shape) or its head stands; every other recorded status refuses BY NAME — including 'superseded', which the deny-list omitted and which bound clean. Standing tests: 'superseded' and an invented status refuse; the C12 legacy refusal still fires; on E12's real ledger exactly the standing-status rows bind. Recorded wrinkle: E11's ledger status column is column-shifted junk for many rows (unquoted commas in claim text — 'reserve table', 'bond table'), so those rows now refuse by name; E11 is sealed and its bindings never run in production (its standing tests pass status=None). E13's ledger lives on its episode branch, not in this repo; the enumeration control runs on E12 + the E14 fixture.
- **Extension 1 (catalogue topic labels).** `compare_catalogue` now also judges each published entry's topic label against the channel's REAL title for that video_id (read back via playlistItems snippet titles; `_channel_uploads` returns id+title, `_channel_upload_ids` is its projection). Matching rule, chosen after live measurement: marketing titles carry no topic phrase for 7 of 13 verified episodes, so phrase-mention matching would refuse the real catalogue; the rule is (a) when the topic/aliases carry number tokens, the title must share at least one, and (b) the title must share at least one non-stopword content token with the topic/aliases (normalised with endcard_check's own normalise()). A disagreement lands in `title_mismatches` and BLOCKS in the same append → compare → block sequence. Live proof (2026-12-05, the toolchain's own OAuth route): 14 uploads read back; the real catalogue passes with zero mismatches; a planted 'The Bank Holiday, 1933' label on Jekyll Island's video ID refuses. Scope, stated plainly: this is a tripwire against fabricated or swapped labels, not a semantic proof that a title 'means' its topic.
- **Item 6 (scale/unit-blind binding).** `_numeric_anchor_match` no longer tries every power-of-1000 scale: a display binds only at the scale its own valueText declares (core × unit scale, tolerance = its own precision at that scale); with no valueText the value stands at its own precision. '$41.3M' still binds the $41,340,181 row (a rounding at coarser precision, same unit and magnitude) and '$97.0M' binds its $97,030,000 row; '$41.3B', '41.3%' and '$41,340' refuse; a bare 41.3 never binds a millions row. The element's own value field must agree with its text's core, and a valueText in an unknown unit binds nothing (fail closed). Root fix beside it: `_anchor_numbers` now expands abbreviated scale suffixes before canonical tokenisation — canonical_tokens yields ['num<65>', 'm'] for '$65M' (the suffix never folded), so rows stating '$65M' yielded only the mantissa 65, which the old scale-searching matcher had papered over; '$65M' now yields 65000000 (folded) AND 65 (the raw mantissa the corrected-row refusal deliberately also matches). Residual, recorded: the ROW side still carries no unit — a row stating a bare '25' matches a '25%' display whose own scale is 1; the proven escapes were magnitude/unit confusions on the display side and are closed.
- **Item 7 (coverage/binding shapes).** `_label_figure` defines the figure a label presents: a $ figure anywhere, or a leading count followed by what it counts ('503 BANKS SUSPENDED'). Dates are not figures: a bare number with nothing after it, a bare year, a year-led label, and a number followed by a month name are date markers; dates inside credits ('Annual Report 1893, p. 47') and folio numbers ('p. 47') are never flagged (standing controls). `_figure_elements` now flags PhotoCard title/subline figures and count milestones alongside money milestones; `_element_display_number` falls back to the label/title/subline figure, so a timeline milestone BINDS through its label (it 'couldn't bind at all' before). Coverage era unchanged (binds from E15).
- **Item 8 (banned-scan normalisation).** Three escapes closed at the normalisation layer: (i) newlines fold to spaces before sentence splitting — a banned claim split across a line break is one sentence again (the decimal-point protection is unchanged); (ii) every number expression canonicalises to one token ('65,000,000' ≡ '$65M' ≡ '65 million' → '$num<65000000>'; a percent keeps its marker; the closing '>' anchors the value's end, so '$6,500,000' does not hit the $65M patterns and 'Dow fell 24.5 percent' still does not hit B5, and '$4.34' keeps its decimal protection). A scaled expression emits the bare core token AND the folded token, and a scaled pattern is also tried in a collapsed (folded-only) form — so B4's 'profit of $4.34' still fires on '$4.34 million' (round-3 P10's standing test) while the full-number form of a scaled pattern now fires too; (iii) each shot's prop strings are scanned joined in JSON key order AND in reverse (the value/label swap): 'RESERVE' + '$65,000,000' now hits '$65 million reserve', and a value-first NumberCard hits 'Dow fell 24%'. E14's real refutation passage still passes (pre-era marker excuse; post-era record mode), and the whole banned-claims suite stays green.
- **Item 9 (catalogue step mandatory in the scheduling route).** From episode 15 (era key on the episode number in the VERIFIED state record's own slug, bound into the verify report — never a caller flag), `cmd_set_visibility` refuses to set or confirm a publishAt without --catalogue + --catalogue-topic in the same invocation. E14 was scheduled through the status-only route before this mandate and is grandfathered by the key (its Dec 8 cron runs the append+compare as a read-back — unchanged). Standing tests: E15 without the catalogue step refuses before any visibility call; E15 with it publishes; E14 without it still publishes.
- **Item 10 (audio denylist at the seal + symlinked dirs).** (a) The directory walk is os.walk-based and REFUSES a symlinked directory outright (the fail-closed form, chosen and recorded): the scan reports FAIL with the refused dirs named, and still_preflight's audio layer fails on it. Path.rglob never descended into a symlinked dir, so audio behind one was never hashed. (b) Era-keyed from episode 15 (AUDIO_SEAL_FROM_EPISODE), `_full_render_preflight_errors` requires the bound preflight record's layers.audio_denylist to be PASS: FAIL refuses outright; NO_AUDIO or a missing layer is INCOMPLETE (absence is never a pass), never a silent skip. E14 reports NO_AUDIO and is grandfathered by the era key. Standing tests cover both halves.
- **Note only (no build, recorded residual).** The audio denylist is an exact-byte hash ban: a re-encode of the banned sting escapes it BY CONSTRUCTION. No fingerprinting is built. The sting can only enter via an added audio file, and the audio build binds approved-asset hashes — that binding, plus the owner's ear, is the recorded backstop. (audio_denylist.py's docstring already states this residual; this entry carries it into the decision record.)
- **Recorded non-goals (unchanged).** Credit-to-source binding and chart source-line truth remain editorial, owned by the factual sweep — not machine-bound here. The consistently-fabricated seal record remains the recorded attestation residual (unkeyed sha256 by design; the seal-key holder is the owner's own agent; git history is the transparency log). Figure-coverage INCOMPLETE binds from E15 (the era decision stands; E14's unbound figures are grandfathered).
## 2026-12-05 — Programme item (g): the determinism spot-check, normalised, relocatable and blocking (lib-2.17)

The whole-system synthesis (§2g) closes. Measured basis: E14's Gate 5 spot-check ran with the stills dir passed explicitly and returned FAIL as measured — 27 of 76 probes within the raw 0.5% line, 49 over — while every examined case was identical content, so the check could only ever be advisory noise (R4-C). The diagnosis below was measured on E14's real probe set (the deliverable film + the sealed preflight record, all 76 key stills hash-verified), reproducing the box recheck's raw verdicts exactly before any redesign (e.g. E14_24 57.32%, E14_55 28.95%, E14_73 13.71%).

- **Class (a) probe-frame phase — the dominant class, benign.** The true match sits −13..+4 frames from the nominal key frame. Shots whose bound frame is the shot's second-to-last frame escape the still extraction's holdback rule and were probed ~11 frames late, inside the exit animation (one frame past the shot end the diff is ~97% — the next shot). The KineticStatement shots E14_10/27/30/39/51/53 all match at −8..−11 at ≤2.1% raw. A re-render sampling a moving camera or a kinetic reveal at a neighbouring frame is the same content; the check now searches a temporal window (spec: 16 frames before / 4 after the nominal key frame, clamped to the shot's own frames) and reports the match offset per probe.
- **Class (b) raster/encode noise on fine detail — benign, judged structurally.** At their matched frames, fine-detail shots (banknote engraving, dense statute text, map linework) still flip up to ~28% of pixels past delta-8 (E14_55, a MapShot, 27.86%), while 32×18 block means agree to ≤1.94 gray levels across all 76 probes and no block disagrees by >10 gray levels. Gain/offset normalisation was tested and REJECTED (it barely moved E14_55 and made E14_17 worse, 0.98→9.36). The judge is therefore structural, at the selected frame: block-mean and block-outlier caps, a 96×54 thumbnail mean/outlier pair, an edge-disagreement cap (gradient>40, dilation 1, guarded off when the edge union is <0.3% of pixels), a raw ceiling of 40% as a sanity bound, and plateau-aware selection (the argmin raw frame's band, then the structurally cleanest frame in it — plain argmin mis-picks E14_17, whose plate region differs by a constant ~1% of pixels at every offset).
- **Class (c) "E14_73's fixed geometric offset" — the brief's claim is REFUTED.** E14_73 is not a geometric offset: the film alternates states frame-to-frame on that page (11.33% on alternate frames, 0.29% on matched frames) and phase correlation measures shift (0,0) at every matched frame on the whole E14 set. It is the phase class. Geometric-offset handling still exists because a real moved crop must be refused: phase-correlation translation is measured per probe, a shift ≤6 px is compared on the shifted overlap, and a larger shift FAILs as a different crop (planted control below).
- **Class (d) — FOUND BY THE NEW CHECK, NOT BENIGN: timeline displacement.** Three probes (E14_50/51/53, all SegB KineticStatements) match nothing in their windows (best raw ~97.6%) yet their stills exist in the film at raw 0.00–0.23%, displaced −258..−454 frames (8.6–15.1 s) from the record's bound positions, while their neighbours (E14_49/52/54) match at offset −1. The content is identical; the TIMING the record binds is not the film's timing. This is a genuine record↔film disagreement, and the check refuses to normalise it away: a window wide enough to absorb seconds of displacement would also pass re-timed or reordered shots, which is exactly the drift this gate exists to catch. On E14's real set the normalised check therefore passes 73/76 and fails these 3 — consistent with the FAIL the Gate 5 record itself carries (E14 was ruled and scheduled as-is by the owner; nothing about the sealed episode changes).
- **Relocatable.** determinism_check resolves the stills itself: an explicit --stills-dir, else the record's recorded stills_dir when it exists on this machine, else the stills beside the record (record_dir/stills or record_dir/<recorded basename>), else the record's provenance forms. Every key still is sha256-verified against the record's bound key_still_sha256 before use — a mismatch is a FAIL (altered reference), never a silent comparison against a substituted image. Exit codes are a contract: 0 pass / 1 drift / 2 INCOMPLETE (no probes, no resolvable stills, a probe without its still, unreadable input), and every run prints `determinism summary: compared=<n> matched=<m> failed=<f>`. Extraction is batched (100 frame numbers per ffmpeg call): a single select expression naming every window frame of every probe (~500 terms per segment) exhausts the filter graph's memory on this toolchain's machines — measured on the E14 set. Proof: the E14 set above ran from a copied record + stills in a fresh directory, the copy's recorded stills_dir pointing at a nonexistent path, from a different working directory.
- **Blocking, era-keyed.** render_chunks always invokes the tool when a valid (self-hash-verified) preflight record with probes is bound. For records created on/after 2026-12-06 (DETERMINISM_BLOCKING_FROM; a missing/unreadable created date fails closed) a FAIL fails the join and an un-runnable check is BLOCKED and fails the join; the gate_outcomes entry carries probes_compared parsed from the tool's summary. Pre-era records keep the R4-C accounting exactly (FAIL recorded, loudly printed, non-blocking) — sealed E12–E14 records are never re-judged. The episode-state machine rule F9 mirrors the join: a full_render entry dated on/after 2026-12-06 stands only when its bound render record carries a determinism spot-check PASS with probes_compared ≥ 1. A record carrying no probes at all keeps its NOT_APPLICABLE (it is not a preflight record).
- **The threshold model lives in the spec.** The deliverable spec's determinism group replaces diff_threshold_pct with window_before_frames 16, window_after_frames 4, band_epsilon_pct 0.25, raw_ceiling_pct 40.0, block_mean_max 4.0, block_bad_pct_max 2.0, thumb_mean_max 10.0, thumb_bad_pct_max 2.0, edge_disagree_pct_max 20.0, shift_max_px 6 — registered in deliverable_spec.py's closed schema, written up in docs/DELIVERABLE-SPEC.md. Calibration margins against the measured benign maxima (blk_mean 1.94, blk_bad 0, raw 27.86): the block caps sit ~2× above the worst benign reading; the thumbnail mean cap was raised from a first-cut 5.0 to 10.0 after the standing fixture showed encode shift on flat colour reaching 7.0 at the matched frame (the block metrics, not the thumbnail, are the digit-change catchers). The tool's --threshold-pct override is removed — one model, in the spec, or none.
- **Planted controls (all refused).** Swapped asset (another shot's still): FAIL. Changed card value (value bar shortened in the still): FAIL by the block judge. Moved crop (still translated 30 px): FAIL, measured shift (−30, 0) reported as a different crop. Hash-tampered still: refused as an altered reference before comparison. A tampered solid-white still: FAIL on every metric. Standing fixtures: determinism_negative_tests gains PHASE (still 11 frames before the bound last frame → PASS at offset −11), RELOC, MISSING (exit 2), PLANT-HASH, PLANT-NUMBER, PLANT-CROP beside the E8 edit-list/crossfade cases; render_pipeline_negative_tests gains the governed trio (PASS with probes_compared=1 recorded; FAIL blocks the join exit 1; unresolvable stills BLOCKED exit 1) and its legacy record is re-dated pre-era so the R4-C case keeps testing the pre-era path; scripts.test_episode_state gains the F9 class (6 tests).
- **Suites.** determinism_negative_tests ALL PASS; render_pipeline_negative_tests ALL PASS; scripts.test_episode_state (incl. the new F9 class) and the rules-docs drift test run with this landing (see the commit's CI). Landing: tagged **lib-2.17**; episodes pin it from E15 on. No episode packet, no sealed record and no template was touched.

## 2026-12-05 — Programme item (h): truthful completion markers + spec↔manifest parity (lib-2.18)

The whole-system synthesis (§2h) closes. Two recorded defects, both of the same shape — a record claimed something the underlying steps never established.

- **Truthful completion markers (FRICTION 257).** The v2.12 golden admission render failed all five DocPage goldens (`LimitError: props.band is deleted`) and the render loop still wrote ALLDONE and exited 0; that round fixed the ad-hoc host script by convention. The marker inventory across the repo: no in-repo code wrote ALLDONE (the loop lived in the pilot host); the episode Gate 5 `driver.sh` scripts touch `driver.done`/`smoke.done` on every exit path — those copies are archived inside sealed packets and are records, not machinery, so they are not rewritten; `build_samples.py`'s completion manifest (item (e)) and `render_chunks.py`'s signed run record were already truthful and are untouched. The fix is one implementation, `tools/completion_marker.py`: `finalize(directory, steps, expected_outputs)` writes `ALLDONE.json` — a JSON record carrying every step's outcome and the counts — only when ≥1 step was recorded, every step succeeded, and every expected output exists; any other outcome writes `FAILURES.json` naming the failed steps and missing outputs and REMOVES a stale `ALLDONE.json`, so a success marker over a failed step is impossible by construction rather than by discipline. `verify` re-derives the truth at consumption (a present FAILURES marker, a missing/malformed/bare marker, a step list containing a failure under a complete status, counts disagreeing with the step list, an expected output since deleted — all refused). The CLI (`finalize`/`verify`) is the contract a shell driver calls instead of `touch driver.done`; watchers key on the pair (ALLDONE.json = finished+complete, FAILURES.json = finished+failed named inside, neither = still running). `tools/render_goldens.py` mechanises F257's own site: the in-repo golden driver (host copy + library sync, the edge-grid tier-2 mechanism) records one step per REGISTERED golden — rendered AND its PNG present in the output dir — and lets the marker decide the exit code; a run that cannot start exits 3 with a FAILURES marker naming the setup step. Registering a rendered set into goldens/ stays the recorded library-version step it has always been.
- **Spec↔manifest parity (the NumberCard kicker class).** E14's six NumberCards (E14_02/04/31/33/54/70) carried a `props.kicker` each; the layout consumes `value` + `label` only, so the authored text never reached the screen and no gate compared what the shot data carries against what the layout draws. `tools/spec_parity_check.py` makes that comparison per shot: every carried display field's text must appear in the built manifest's elements, and every emitted text element must trace to a carried field; both directions are named per shot and template. Carried fields are classified fail-closed — display / declared non-display data (chart and flow data subtrees, camera/focal/focus/docAspect geometry, `band_none`, enums) / unclassified, and an unclassified field is itself a divergence, so a future field cannot ride along unjudged the way the kicker did. One waiver, named: the EndCard kicker ELEMENT, whose text is a format constant from limits (`kicker_text`), not shot data — and a carried EndCard kicker whose text differs from that constant is still named on the carried side. Wiring where the other design-time checks live: the classification half runs inside `design_precheck` at authoring time (a new unclassified field is a design violation on a draft), and the full check runs as still_preflight's `spec_parity` layer with the module in the receipt (H9 pattern). Era keying follows the standing pattern (the validator's episode-number parse): refusals bind from episode 15 (PARITY_FROM_EPISODE); earlier packets are recorded findings in the preflight record (`layers.spec_parity = FINDINGS` with the divergences in the section), never a refusal — no sealed record changes verdict.
- **Proof.** On E14's recorded shotlist + manifest the check judges 391 fields/elements and names EXACTLY the six kickers — the standing recorded finding for E14, which publishes as-is per the owner's ruling; the same data re-declared as episode 15 refuses (CLI exit 1). The golden set (26 shots, 20 templates, manifest built fresh by the layout) is clean: 111 fields/elements judged, 0 divergences. Planted controls, all refused: five failed renders under a would-be ALLDONE (the F257 shape, incl. stale-marker removal), steps-ok-but-output-missing, zero recorded steps, a bare touched ALLDONE, a forged marker (failure inside a "complete" status; counts tampered), an output deleted after a good run, a PhotoCard `card.kicker` never drawn, a rendered element no field declares, an unclassified carried field, a carried EndCard kicker differing from the drawn constant, a shot missing from the manifest, and render_goldens' cannot-run path (exit 3 + FAILURES marker). Standing suites: `tools/completion_marker_negative_tests.py` and `tools/spec_parity_negative_tests.py`, both ALL PASS; chart_plate_margin_negative_tests ALL PASS; test_design_precheck 6/6; scripts.test_episode_state + scripts.test_youtube_upload 430/430. Local limit, stated plainly: preflight_negative_tests fails in this VM at the zoom-framing layer (YuNet detector finds no face on the fixture carrier) IDENTICALLY on the pristine eb7e8bd tree and on this branch — a pre-existing environment gap upstream of the new layer, not this change; CI is the binding proof for that suite. No episode packet, no sealed record and no template was touched; the NumberCard kicker layout divergence itself remains the separate library item it already was — this item makes the class impossible to miss, it does not redraw the card. Landing: tagged **lib-2.18**; episodes pin it from E15 on.

## 2026-12-05 — Programme items (i)+(j): the YuNet ingestion cap + preserved-material source types (lib-2.19)

The whole-system synthesis (§2i/§2j) closes. Two per-episode workarounds become standing mechanisms; no episode packet, sealed record or template was touched by either half.

- **(i) The ingestion cap lives in the detector's home, not in the assets (F19).** E12's answer to the OOM kills was per-episode: rewrite the backing assets at 4096 px, originals preserved. The standing fix caps INGESTION inside `tools/face_overlap.py` instead (`INGESTION_CAP_LONG_EDGE_PX = 4000`): `_cap_for_detection` downscales a COPY for detection only, the pass set runs on the capped copy (its scales are ratios and keep their meaning; the tiles magnification likewise), and every detection is remapped back to raw coordinates through the existing `_remap` before any consumer sees it — `enumerate_backing`, both redetection paths and `detect_faces` all inherit it, and the enumeration result gains an `ingestion` record (capped / factor / native size / detection size) with an `ingestion-cap` entry in the pass list. The redetection params id is NOT bumped: the recorded boxes do not move (below), so existing adjudication rows re-derive to the same verdicts; the params' input description now names the cap. The asset file is never modified and no packet is rewritten — the cap binds future ingestion only.
- **Measured basis (real oversized assets, this VM, cv2 5.0.0).** The E13 Supreme Court ORIGINAL (10008x7752, 77.6 MP) is OOM-KILLED uncapped (exit 137 — F19 reproduced live); through the landed code it completes: 93 faces, peak RSS 1.31 GB, ingestion record {capped, factor 0.3997, 10008x7752 -> 4000x3098}. Capped-vs-native agreement was measured where both paths can run: on the Morgenthau portrait's 5000 px form the dominant face agrees at IoU 0.9104 with worst edge delta 7.2% of face width and worst eye delta 3.9%; on its 6000 px form all faces >=100 px wide matched 6/6 at IoU >= 0.5. The standing tolerances carry ~1.3x headroom over the measurement (IoU >= 0.85, edges <= 10% of width, eyes <= 5%); a broken remap errs by the cap factor itself (20%+ at 5000 px), so the suite cannot pass on a wrong mapping. Recorded limit, not enshrined: the SMALL-face bands of a dense crowd photo are scale-sensitive (the 6000 px Supreme Court derivative's marginal faces do not correspond one-to-one across scales) — inherent to YuNet at different scales, and the gate's REVIEW BAND exists for exactly the marginal band; the pinned claim is the gate-visible one (dominant and strong faces, and every face on a portrait-class backing). In-test upscaling was rejected as a specimen generator (a x2 cubic upscale of the true Cleveland original manufactured spurious multi-box unions); the standing fixture is a real oversized scan downscaled once (`tools/fixtures_cap/morgenthau-portrait-5000.jpg`, from the E13 sourcing portrait at 8156x10254).
- **Standing tests (i).** `tools/face_ingestion_cap_negative_tests.py` (16 checks, ALL PASS): the cap fires on the 5000 px fixture with the recorded factor; `_detect_on_image` is instrumented at the gate's own seam to prove the detector never sees an input over 4000 px AND that the uncapped control feeds it the 5000 px native (the instrumentation is not vacuous); dominant-face agreement; every strong (>= 0.7) face matched both ways; `detect_faces` returns the dominant face in raw coordinates; an under-cap image's face lists are identical with and without the cap; the asset is byte-identical after every run. The existing face suites (fix3, labfix, root_gates) pass unchanged; preflight_negative_tests fails in this VM identically on the pristine tree (its harness subprocess never writes the record file as root) — environmental, CI is the binding proof.
- **(j) Source type is a recorded property of preserved material, checked where the mislabel did its damage (F20).** The defect site is the ledger-packet comparison guard in `scripts/stage_preflight.py` — the same guard whose "binds 3 transcripts" line on E14 certified descriptions as transcripts, and whose absence of types forced E13's Gate 2 re-record. The fix is deliberately THERE and not in episode_state: the state machine's comparison entries bind comparison.md + the M1-M3 attestations only, and adding a type check at verify time would re-judge sealed E11-E14 entries; the guard is the presentation gate where the record is consumed. Vocabulary: transcript / description / summary / notes. Resolution per preserved file, in order: (1) the provenance sidecar `transcripts/manifest.json` (schema `timeledger.preserved-material.v1`; file/sha256/type required) — a stale hash, a missing file, a duplicate, or a type contradicting the file's own name marker all FAIL; (2) the recorded `-<type>` name marker the sealed packets already carry; (3) the format — a .srt/.vtt carrying `-->` cue timings is a transcript by construction; (4) otherwise UNTYPED, and an untyped preserved item FAILS the guard as INCOMPLETE with the fix named in the message (an untyped file is never silently a transcript). The front-project path's own provenance machinery (research_stage transcript_origin / WAITING_OWNER_TRANSCRIPTS) already records types for its path and is not duplicated; (j) covers the ledger-packet path only, and no transcript fetcher is built — `transcripts/` stays the standing intake folder for real transcripts when they are retrievable (a plain-text transcript export is typed through the sidecar, since its format alone proves nothing).
- **The comparison record's own claims are scanned.** Typed transcript count T: a numeric claim ("3 transcripts", "three transcripts") above T FAILS; with T = 0, an unnegated assertion that transcripts were retrieved/bound/preserved/used/fetched/obtained FAILS. Both shapes are read per sentence and disarmed by a negation in the same sentence — the honest records say "transcripts were NOT retrievable" and "no transcript was retrieved", and a scan that cannot hear the negation refuses the truth. Two measured traps are recorded in the code: the numeric pattern refuses digits glued to a longer alphanumeric token (E13's binding lines put a SHA-256 ending in digits directly before `transcripts/c1-...` — the hash is not a count; the first real-packet run caught this), and the sentence-level negation is a recorded conservatism limit (a compound sentence mixing an assertion with an unrelated negation is outside the mechanical claim; the record is hash-bound into the stage record and read at Gate 2 — the scan's job is the plain mislabel, not adversarial prose). The guard's report now prints the typed counts separately ("binds 0 transcript(s), 4 description(s), 0 summary(ies), 0 note(s)").
- **Proof (j).** Ten planted cases in `scripts/test_stage_preflight.py`'s PacketComparisonSourceTypes class (suite 32/32 OK): mislabelled comparison over descriptions refuses; a spelled numeric claim above T refuses; an untyped item is INCOMPLETE; manifest/name conflict, stale manifest hash, manifest entry for a missing file and an invalid type all refuse; a manifest-typed plain-text transcript passes AS a transcript. On the sealed packets extracted from their branches, the guard passes E13 as typed (0 transcripts / 4 descriptions — the required proof), E14 (0/3), E11 (0/3), E1 (3 real .vtt transcripts, format-typed) and E3 (2 transcripts). E12's packet preserves no transcripts/ material at all and fails this guard identically before and after (its Gate 2 evidently never ran this presentation path) — pre-existing, unchanged, and a sealed packet is not edited to satisfy a new guard. The intake convention is written into TOOLCHAIN/RULES/research-story.md's ledger-packet paragraph.
- **Landing.** Tagged **lib-2.19**; episodes pin it from E15 on. No AGENTS.md lesson is added: both rules live where a future agent reads them at the moment of use — the cap in face_overlap.py's own docstring/constants and the typing convention in research-story.md — plus this entry.

## 2026-12-05 — Gate repair round 5: the last two escapes of the lib-2.19 re-attack — a catalogue label laundered by its own aliases, and an invented title promised under a marker

The executed re-attack on lib-2.19 (23 inputs through the real adapter, the real seal function and the real detector) refused 21 and proved two escapes, one in each half of the catalogue/EndCard pair. Both are closed here; every successful attack is now a standing test.

- **Escape 1 — the topic↔title comparison judged the entry's names as one union (catalogue_check).** Verification round 2 made compare_catalogue judge each published entry's topic label against the channel's real title, but `_topic_matches_title` pooled the topic and all aliases into one token set and asked the pool for one shared number and one shared content token. Replacing E1's topic with the fabricated "The Gold Order" on the real video_id QAsjhzQA2xg therefore PASSED: the entry's true aliases ("1929 Crash", "The Great Crash") supplied both shared tokens (with the aliases cleared, the same label blocked). The fix judges every name on its own (`_name_matches_title` / `_topic_label_failures`): the topic itself must pass the title-consistency test, and EVERY recorded alias must independently pass it too — an alias is another name for the same video, so a fabricated alias is the same hole as a fabricated topic. A mismatch record now names the failing names (`failed_names`). The per-name rule keeps the recorded two halves — a name carrying number tokens must share at least one with the title; the name must share at least one link token (content or number) with the title — with one measured reconciliation: E7's topic "Panic of 1857" meets its channel title "The Gold Ship That Sank an Economy (1857)" on the shared YEAR alone (the marketing title names the story, not the panic; the recorded alias "Ship of Gold" corroborates the same video), so a shared number token counts as a link. Under the strict content-only reading the real catalogue's E7 would fail its own control; under the landed rule the whole real catalogue (E1–E13, verbatim read-back titles) passes unchanged, the attacker's laundered topic blocks naming "The Gold Order", and a fabricated alias under a true topic blocks naming only the alias. Proof through the real path: the laundered real catalogue driven through `cmd_set_visibility` (mocked read-back of the 13 real uploads + the new video) raises before `update_video_status` is ever called, with the mismatch bound in the error; the undoctored catalogue publishes with `catalogue_verification.ok` and zero mismatches. Standing tests: catalogue_check_negative_tests (the two round-5 cases beside the real-catalogue control).
- **Escape 2 — the EndCard prongs policed only names the catalogue knows (endcard_check).** Prong (a) matches published names and prong (b2) matches queued names; a marker-carried promise naming an INVENTED title matched neither and passed — subline "Next: THE GLASS STEAGALL ACT" under a correct "THE BANK HOLIDAY" title returned PASS. New prong (b3) makes the marker machinery's extraction the trigger: a title extracted from ANY rendered field (`_promised_titles` — a field-opening marker's remainder and every inline marker's remainder, under the same separator discipline the loose-surface scan uses; card fields were the gap because `_loose_next_card` skips props.card) must BE the effective queue head under the head's name forms. Published names keep prong (a)'s precedence (a promised title that is a published name is skipped here — (a) already failed the card for it); queued-but-not-head and unknown titles fail NOT_NEXT_IN_QUEUE. The prong runs for NEXT and non-NEXT cards alike (a marker in a PhotoCard subline is a rendered promise regardless of the card's classification) and only when an effective head exists — an empty effective queue stays the INCOMPLETE paths' case. Controls, all standing in license_endcard_negative_tests: the head promised in the subline passes; prose after a marker word that the extractor treats as no-title ("Next morning, the chain held.") keeps its PASS — no control from rounds 3–4 changed verdict. The attacker's shapes (subline, kicker, and non-NEXT PhotoCard) all fail NOT_NEXT_IN_QUEUE with matched_field naming the field.
- **Suites.** catalogue_check_negative_tests, license_endcard_negative_tests, root_gates_negative_tests (the 11 original regression inputs and every round-3/4 section), claim_binding_negative_tests and banned_claims_negative_tests all hold; scripts.test_youtube_upload 92 OK; scripts.test_episode_state OK. No sealed record was re-judged and no episode packet was touched.
- **Landing.** On kit main over lib-2.19; episodes pin it from E15 on. No AGENTS.md lesson is added: both rules live in the checkers' own docstrings (the (b3) prong in endcard_check's header, the per-name rule in catalogue_check's) plus this entry.
## 2026-12-05 — Programme item (k): era machinery re-keyed to episode numbers (lib-2.20)

The whole-system synthesis (§2k) closes, in the settled A7+A8+A9 form: the era machinery is KEPT, its activations are re-keyed from calendar dates to episode numbers, and no new date constants are added. Form 2 (collapse to two modes) was considered and NOT adopted. The defect closed is the mixed state: strictness keyed partly to "episode ≥ 15" and partly to "topic dates ≥ 2026-12-05", so a rule's force depended on when a record happened to be sealed rather than on which episode it belongs to — and a date arriving on the calendar alone once changed verdicts with no code change (the A8 finding).

- **One dual-key helper.** `episode_state._era_reached(day, from_date, ep_num, from_episode, none)`: whenever the record carries an episode identity (its own `episode` slug, parsed by `_episode_number_of_slug`), the EPISODE NUMBER decides — `ep_num >= from_episode`, in both directions (an episode key also overrides a post-threshold date). The date comparison survives only as the fallback for records carrying no episode identity, and each caller passes its mechanism's existing fail-closed polarity (`none`) explicitly, so an identity-less record is judged exactly as it was before this item. `stage_rule_errors` computes the record's episode number once and threads it into every converted callee.
- **Converted (episode threshold · former date key).** MACHINE_RULE_EFFECTIVE_FROM {('voice','V1'): 7} · 2026-11-21 — RULE_EFFECTIVE_FROM {('text_lock','X6'): 7 · 2026-11-22; ('scene_sample','D6'): 5 · 2026-11-20; ('topic','T5'): 14 · 2026-12-04} — NA_FORBIDDEN_FROM_EPISODE 7 · 2026-11-23 — EVIDENCE_FROM_EPISODE 7 · 2026-11-23 — COLD_REVIEW_FROM_EPISODE 6 · cutoff 2026-11-22 — D12_MEASUREMENT_FROM_EPISODE 14 · 2026-12-04 — SAMPLE_WEB_REVIEW_REMOVED_FROM_EPISODE 15 and SAMPLE_MANIFEST_FROM_EPISODE 15 · 2026-12-06 — ROOTFIX_BINDING_FROM_EPISODE 15 · 2026-12-05 — FACTUAL_REVIEW_FROM_EPISODE 15 · 2026-12-05 — DETERMINISM_GATE_FROM_EPISODE 15 (episode-state F9) · 2026-12-06 — PRODUCTION_CATALOGUE_FROM_EPISODE 15 · 2026-12-06 — SINGLE_TAKE_FROM_EPISODE 11 · 2026-11-29 (both episode_state sites AND `front_audio.synthesis_ceiling`, which keeps its seal-date fallback for identity-less calls) — ALIGNMENT_FROM_EPISODE 11 · 2026-11-26 — render_chunks DETERMINISM_BLOCKING_FROM_EPISODE 15 · 2026-12-06. Every threshold was derived from the measured applicability dates of the real records (the split evidence: each threshold sits exactly where the real records split under the date key — e.g. voice V1: E6 sealed 2026-11-20 < key, E7 2026-11-23 ≥ key). The two era BLOCKED message texts that named the rootfix date now name the episode key first (no real fixture reaches those messages — verified against the baseline capture).
- **The render_chunks half needed one new recorded fact.** Preflight records carried no episode identity, so `still_preflight` now writes `"episode": _engaged_episode(shotlist)` into the preflight record — an input-derived fact about the bound shotlist, whose hash the record itself binds, not a free self-stamp a record could use to exempt itself. `_determinism_governed` keys on that field when present; pre-existing records (which carry no episode field) keep the `created`-date verdict, undated failing closed exactly as before.
- **Stays date-keyed, with reasons (named, not silent).** (1) GOVERNANCE_CUTOFF with D6_MACHINE_FROM / D15_MACHINE_FROM / TTS_JOURNAL_FROM and `_markerless_governed`: governance classifies the record's own provenance (seal format + date, red-team-hardened) and is the substrate the applicability date itself derives from — episode keying would be circular; its real population (E1–E8 date-only seals) is exactly the records whose era must be read from their seals, and new episodes are governed by construction. (2) STILLS_REVIEW_CUTOFF 2026-11-24: E7 straddles it BY DESIGN (scene_sample sealed 2026-11-23 exempt, full_render 2026-11-24 binds — the cutoff was set as the day after the decision precisely to split the in-flight episode's two entries); any episode key flips one of E7's verdicts. Only the sample-path removal inside that function took the episode key. (3) LEGACY_CUTOFF 2026-11-20: classifies markerless records created before the record system; its real population (the E1/E3-era records) carries NO episode identity in the record (the `episode` field is empty — verified on the e1-1929 and e3-1907 records), so there is no key to convert to. (4) PROOF_FROM / FINAL_GATES_FROM / RULE_EFFECTIVE_DATES ('text_lock','X7'): release-derived — they key an entry against the toolchain's own release history via LIBRARY_RELEASES ("a lock sealed on the release day binds"); an episode in flight across a release day is exactly the case episode keying cannot express, and X7 additionally binds governed entries unconditionally already. (5) RELOCATION_SEALED_BEFORE / REPAIR_LOG_BINDING_FROM 2026-12-03: seal-moment boundaries — whether a seal could only have been made by tooling that already carried the fix; a fact about the seal's moment against code history, not the episode's era. (6) Register/waiver row windows and adjudication receipt windows are applicability DATA recorded in the rows themselves, judged by `_applicable_rows` — content, not code constants; out of scope by kind. Already episode-keyed before this item (unchanged): CLAIM_DESIGNATED_FROM_EPISODE 15, CLAIM_COVERAGE_FROM_EPISODE 15, BANNED_RECORDS_FROM_EPISODE 15, LICENSE_COMPLETENESS_FROM_EPISODE 14, PARITY_FROM_EPISODE 15, still_preflight parity + claims binding (≥15), CATALOGUE_MANDATORY_FROM_EPISODE 15, AUDIO_SEAL_FROM_EPISODE 15.
- **Proof — verdict-identical on every real record.** Before any edit, `episode_state.py check` was captured for every stage of all 11 packet fixtures in the repo (the docs/ledger records E1, E3–E8, E11, E12, the scripts/fixtures E7/E8 records, and the E13/E14 packets extracted from their episode branches — E13's packet explicitly included, per the hard constraint that its still-open records must not change verdict). After the conversion the same capture is BYTE-IDENTICAL: the before/after verdict diff is EMPTY (284 lines, including E13's and E14's extraction-artefact lines, which name files rather than hashes and so are untouched by the edits). No fixture migration was needed anywhere.
- **Standing tests.** `scripts.test_episode_state.EraRekeyDualKey` (6 tests): the helper decides by episode in both directions against held pre-threshold dates and keeps the date verdict + fail-closed polarity for identity-less records; D12 machine-era and the sample-manifest binding fire at their episode on a 2026-11-20 entry and not before; F9 fires for episode 15 on a 2026-12-05 entry (before its date key) and not for 14; at stage level, an E15 record on a pre-era date keeps D12 OUT of its attestation set while the identical E13 entry keeps D12 as an attestation; render_chunks' `_determinism_governed` decides by the record's episode field both ways and falls back to `created` for pre-existing records. Suites: scripts.test_episode_state + scripts.test_youtube_upload 436/436 (430 baseline + 6 new); the negative suites (root_gates, license_endcard, claim_binding, banned_claims, catalogue_check, audio_denylist, determinism, spec_parity, gate_outcomes_class, completion_marker, render_pipeline) all hold. Local limits, stated plainly: preflight_negative_tests fails in this VM with the identical FileNotFoundError on the pristine ad282c6 tree (its harness subprocess never writes the record file as root) — environmental, CI is the binding proof. test_rules_docs' single local failure was traced to an unclassified `.pytest_cache/README.md` left in the worktree by a local pytest run; with the artefact removed the test passes — the full suite's binding proof remains CI, as for the sibling rounds.
- **The standing rule (lesson L511).** From E15 on, a new era activation names an EPISODE NUMBER, never a calendar date. A date-keyed activation may be added only where the mechanism's subject is the record's own provenance, the toolchain's release history, or a seal's moment — and the reason is recorded where the constant is defined.
- **Landing.** Tagged **lib-2.20**; episodes pin it from E15 on. No episode packet, sealed record or template was touched; E13's records are judged exactly as before (the empty verdict diff above is the proof).
## 2026-12-05 — Gate fix round 6: engagement over dominance, era keys judged by the strictest evidence, markers read as rendered — the thirteen claims of re-attacks A/B on lib-2.20

Two executed external reports attacked main @ ad282c6 (lib-2.19): report A (52 claimed new escapes across the framing, EndCard, catalogue, seal and audio surfaces) and report B (a narrower re-attack whose item 6 proved, with exact boxes, that a depiction row could still erase a judged face). Programme (k) and gate round 5 landed after the attacks, so every claim was re-verified by execution against current main (986d9a6) before any fix: of the thirteen claims, eleven reproduced, one was already closed by round 5, and one is the recorded tripwire residual. Every reproduced claim is closed at the root and is now a standing test through the real path; the claims that are the attestation class by construction are recorded below with their executed evidence, not fixed.

- **Claim 1 — engaged-face erasure (CLOSED).** Round 4 protected only the DOMINANT judged face: a depiction/false_face row excluded any other detector face, and the exclusion reached further than the face's own exemption — report B's E14_01 run excluded the detector's actual Cleveland face (judged, end fill 1.11, five violations unrowed) because a larger spurious box outranked it; report A's N1/N1b excluded faces BELOW the fill line (0.10–0.25) whose containment the widened reach judges (cut by the frame, FAILing unrowed), and in N1 the emptied faces list read as NO_FACE, which a receipt-shaped no_face row then turned into a proven OUT_OF_SCOPE and a clean seal. The test is now ENGAGEMENT, in two tiers (`still_preflight.assess_and_record`): a face the fill prongs judge at either state is judged whatever the rows claim, dominant or not; a face below that line is excluded only when its own provisional assessment is CLEAN — the moment containment records a violation on it, the face is judged with the claim recorded as contradicted (`adjudication_claim`). What the exclusion still covers is exactly a face's own exemption: an unjudged face no prong reaches (the S6X contained print, the P13 tiny print) keeps it, proven by the surviving controls. The S6X standing expectation is rewritten as a ROUND-6 SUPERSESSION (the engaged print at end fill 0.267 is judged now — the same geometry the expired-row case always expected to FAIL when judged) beside a new sub-engagement contained-print control. Standing tests: root_gates R6-Z1 (report B's exact boxes on E14_01's real manifest entry; the rowed face's violations are byte-identical to the unrowed control's), R6-Z2 + control (N1 and the surviving OUT_OF_SCOPE), R6-Z3 (N1b), and the S6X pair.
- **Claim 2 — episode-name era switch-off (CLOSED, both sites).** A record name not matching `e(\d+)` switched off the episode-15 rules at the two sites (k) did not convert: the publication route's catalogue mandate (`youtube_upload.cmd_set_visibility` read `_ep_num is not None and _ep_num >= 15`) and the seal's audio requirement (`episode_state` read the same fail-open shape). Both now key on the era logic: the episode number decides whenever the record carries one; an identity-less record falls back to its sealed entry date (the route reads the final_package date verify_state_record now carries in its report; the seal reads the entry date through `_era_reached` with the audio pair completed — `AUDIO_SEAL_FROM = '2026-12-05'`, the date half every sibling episode-15 mechanism already had); an undatable identity-less record takes the strict polarity. Executed before the fix: 'ep15-bank-holiday', 'e15_bank_holiday', '' and None all published with no catalogue step and sealed with no audio verdict; after: all refuse/are INCOMPLETE, E14's parseable slug is untouched at both sites, and a pre-era identity-less record (dated 2026-11-22) is judged exactly as before. Standing tests: scripts.test_youtube_upload `test_unparseable_slug_without_catalogue_refuses`; scripts.test_episode_state `AudioSealAbsentIdentityRound6` (4 tests). Two fixture stubs that modelled a report with NO episode field at all (a shape no real record produces) now carry the pre-mandate slug their fixtures model; the BoundaryTests sealed fixtures (identity-less, dated 2026-11-25) pass unchanged on the date fallback.
- **Claim 3 — MapShot focal (CLOSED).** The zoom gate judged `props.focal` on map elements, but MapLayer renders the map centre-crop (objectFit cover, no objectPosition): with focal y 0.0 the gate PASSed a framing whose rendered form puts the face fully off-screen (measured dy 2.353). Fixed at the source, on the validator's own settled scoping (FOCAL_TEMPLATES already excludes MapShot — focal geometry is a photo concept, and PhotoBg is the template that honours it): layout.mjs no longer emits focal on map elements (focalFor still validates its shape; the validator range-checks props.focal for every template), and the adapter judges map carriers with focal=None in both the zoom and face layers, so a stale or foreign manifest carrying one is judged as rendered. The one golden MapShot carries no focal, so golden manifests are byte-identical. Standing test: root_gates R6-Z4 — the map carrier FAILs FACE_FULLY_OFF_SCREEN at exactly the rendered dy (2.353); the photo control with the same focal keeps its PASS.
- **Claim 4 — invisible characters (CLOSED in part; leet recorded as attestation).** The fold stripped combining marks and folded homoglyphs but kept the invisible characters, and marker detection read the RAW text while name comparison read the folded text — so "N<soft-hyphen>EXT", "NEXT<ZWSP>", a Greek Nu in the marker, and promised names split by a soft hyphen or ZWSP all escaped (all executed PASS before the fix). The fold now strips U+00AD, U+200B, U+2060 and U+FEFF at the single source (`endcard_check._fold`, which catalogue_check shares), and marker detection (`_marker_in_field`, `_promised_titles`, `_loose_next_card`) runs on the folded text. All seven executed shapes now FAIL. The leet forms (report A's "THE PANIC OF I9O7", "THE PANlC OF 1907") are NOT fixed and are recorded here as the attestation class: no fold for them exists today, and creating one would rewrite legitimate digit/letter distinctions the catalogue itself relies on ("Executive Order 6102"); writing I9O7 for 1907 on one's own episode card is a deliberate disguise of one's own text, the class the trust model already records — the seal-key holder is the owner's own agent and git history is the transparency log. Standing tests: license_endcard R6-E1…E5.
- **Claim 5 — marker variants (CLOSED; one part already closed by round 5).** "Coming soon:" and "Next up:" were not markers, "›" was not a separator, and the comma-joined tease ("Next time, the Panic of 1907.") extracted nothing. PROMISE_MARKERS gains COMING SOON and NEXT UP; the separator family gains › and | (in `_SEPARATOR_CHARS` and the inline pattern). The comma is a WEAK separator, closed by a new extraction (`find_weak_next_cards`, merged by the adapter only for shots the strong scans produced no loose card for): a marker + comma extracts a card ONLY when the remainder mentions a name the catalogue knows (published, queued or in production, under every derived form), after which the ordinary prongs judge it — "Next time, the Panic of 1907." FAILs ALREADY_PUBLISHED, "Next time, the Black Friday." FAILs NOT_NEXT_IN_QUEUE, and the prose controls ("Next time, the auditors arrived.", "Next morning, the chain broke.") keep their PASS, standing. Report A's "AND NEXT:" case was already closed by round 5's prong (b3) — re-verified executed, no new work. Standing tests: license_endcard R6-E6…E11.
- **Claim 6 — name split across fields (CLOSED).** A published name split across the title/subline boundary ("THE PANIC" / "OF 1907") matched no single field. assess_card now also judges a synthetic JOINED field (the present fields in kicker/title/subline order) under the mention prongs (a), (b2) and (c); the equality prong and (b3) do not read it ((b3) on joined text would take the head title plus subline as one promised title and refuse every legitimate card), and (b2) does not double-report a hit the title alone already names (the equality prong owns a NEXT card's title). Standing test: license_endcard R6-E12 (FAIL ALREADY_PUBLISHED, matched_field 'joined'); the E14_75 control (R6-E14) keeps its PASS.
- **Claim 7 — alias-less published topic (CLOSED).** A published episode with no recorded aliases escaped prong (a) under its year-less rewording ("The Debt Payoff, undone." — E2 has aliases []). `_name_forms` gains the woven-year BASE form ("The Debt Payoff of 1835" → "DEBT PAYOFF") only when the normalised base carries at least two words: a one-word base is the fragment the S2 note refuses ("PANIC", "CRIME", "CRASH" stay excluded — across the real catalogue the rule adds exactly one form). Standing tests: license_endcard R6-E13 + the R6-E14 control.
- **Claim 8 — stale_tool excusal (CLOSED).** One unsigned override row excusing 'stale_tool' removed the ROOT-FIX tools' staleness refusals along with the receipt tools' (executed: five staleness BLOCKED items, one row, all gone) — an override could silently un-apply any later gate fix to a record sealed against the old code. The root-fix sites now emit their own key, 'rootfix_stale_tool', which is NON_EXCUSABLE; the receipt tools keep 'stale_tool', which a binding row still excuses — the override's legitimate domain. Standing test: scripts.test_episode_state `D6OverrideBindingRound6.test_binding_row_cannot_excuse_rootfix_stale` (a binding row naming both keys: the root-fix staleness stands, the receipt staleness is excused).
- **Claim 9 — override row binding (CLOSED).** D6 override rows were matched on gate + preflight hash only; expiry, episode and date were never read (executed: an expired row, a wrong-episode row and a no-expiry row each excused stale_config). A row now counts only if it names THIS record's episode and carries a parseable expiry on/after the entry's date — the conventions every other waiver surface in the file already keeps ("no expiry, no waiver"). A row failing either binding is inert AND named in the notes (loud, not silent). No overrides.json exists in any real packet, so no sealed verdict can flip. Standing tests: `D6OverrideBindingRound6` (expired / wrong-episode / no-expiry rows inert with notes; the binding row excuses). The round-4 OverrideCannotExcuseRootfixBindings fixture now gives its row the binding shape, so its refusals stand on the NON_EXCUSABLE keys themselves, not on inertness.
- **Claim 10 — audio walk permissions (CLOSED; the forged audio PASS in the same class is attestation, recorded).** The denylist walk used os.walk with its default error handling, which discards a failed directory listing: a banned file inside a chmod 000 folder was silently skipped and the scan recorded PASS (executed as an unprivileged user: state PASS, hits []). The walk now routes listing errors through its error hook into `refused`, a file whose selection or hashing raises OSError joins `refused` too, and the scan FAILs — a scan that cannot read a tree cannot certify it, the same semantics as the symlink refusal. Standing test: audio_denylist_negative_tests' round-6 case (executed as nobody via setpriv where the suite runs as root; in-process where it does not; CI exercises it unprivileged). The same class's forged `layers.audio_denylist = PASS` over a FAIL section is NOT fixed: the audio layer has no section content in the record for a V1-style agreement check to re-derive from, so a record fabricated consistently throughout remains the attestation class — recorded here with the round-4 V1 entry.
- **Claim 11 — layer/section disagreement variants (CLOSED).** Round 4's V1 agreement engaged only on the writer's exact shapes (a string status AND a non-empty items list in the exact verdict vocabulary). Six executed variants of a layer PASS over a failing endcard section passed the seal: status deleted, status as a list, a card state of PASS with its violations list kept, the items renamed to another key, an empty cards list beside untitled_endcards 1, and a card state of 'FAILED'. The checks now engage whenever a section PRESENTS verdict content (a status key, the items key, or untitled_endcards), refuse a verdict section with no readable status or no items list, and derive the state from what the writer records: a non-empty violations list is a failure whatever the state claims, and a state outside {PASS, OUT_OF_SCOPE, INCOMPLETE} derives FAIL. A section presenting NO verdict content (the era fixture's hash-only endcard section) keeps the round-4 behaviour — the binding judges it. Standing tests: `RootfixSectionAgreementRound6` (all six shapes FAIL; the consistent record and the hash-only section stay clean).
- **Claim 12 — record_stage catalogue paths (CLOSED in the era; the era/backfill behaviour recorded as by design).** In the marking era, a topic stage now binds the CANONICAL catalogue and a topic belonging to this record: before this round the marking was written into whatever file the caller named (a scratch copy marked cleanly, the canonical catalogue untouched — executed) and any queued topic was accepted for any record (an e15 record marked 'Black Friday, 1869' — executed). record_stage refuses a non-canonical `--series-catalogue` and a topic sharing no token with the record's episode slug, both era-scoped by the pair gate's own era test (pre-era records and identity-less fixtures keep the old behaviour; the ProductionCatalogueMarking fixtures point the canonical seam at their fixture catalogue, which plays the canonical role in their world). Report A's remaining item-5 shapes are by design and stay: the (k) conversion already closed the date-only path for episode-keyed records (an e15 topic stage requires the pair whatever its date), and the 24-hour backfill window for identity-less records is the recorded backfill apparatus working as designed. Standing tests: `RecordStageCatalogueBindingRound6` (canonical marking records; scratch path refused before any write; wrong topic refused).
- **Claim 13 — tripwire label (VERIFIED, residual recorded, no code change).** "One Man Saved the Banks, 1907" as E3's topic passes compare_catalogue against the channel's real titles — executed on current main, `ok = True` with zero mismatches, and the real catalogue passes unchanged. The label is built from the channel title's own words ("The Panic of 1907: One Man Saved the Banks") minus the topic's defining word; the per-name rule certifies that a label is CONSISTENT with the video's real title (shared number token, shared content tokens), not that it is identical to the recorded topic — the module's own recorded scope ("a tripwire against label fabrication, not a proof of title quality"). Tightening it to require the topic's defining content word would break the E7 control, whose real topic ("Panic of 1857") meets its real title ("The Gold Ship That Sank an Economy (1857)") on the shared year alone; the task's constraint and the round-5 reconciliation both keep that rule. The precise residual: a catalogue label rearranged from the channel title's own words, minus the topic's defining word, passes the publication tripwire; catching it is a semantic judgement the tripwire does not claim to make.
- **Already closed before this round (re-verified, no work).** Report A item 5(b) — a topic stage recorded without the catalogue pair escaping the marking: closed by (k) for episode-keyed records (the pair is required for e15 whatever the date); 5(c) — the 24 h backfill window: by design (above). Report item 1c (the chin-at-edge 0.06 px pass) is the recorded B7′ tolerance, out of scope by the brief.
- **No-flip proof.** scripts.test_episode_state 365 OK and scripts.test_youtube_upload 93 OK (both including the round-6 classes); the standing negative suites root_gates, license_endcard, catalogue, claim_binding, banned_claims, audio, determinism, spec_parity, completion_marker and render_pipeline all hold; the full tools sweep runs 43/53 green, and the ten red suites (asset_mix, face_ingestion_cap, fix2_pinning, fix3_face, labfix_face_stage, preflight, text_completeness, v27, validator_fuzz, window_gates) fail BYTE-IDENTICALLY on a pristine 986d9a6 worktree — the recorded environment class (YuNet provisioning in this VM), not regressions. The root_gates census over E14's real manifest holds, E14's full shotlist still PASSes the EndCard layer (E14_75/E14_76 clean), and the episode_state suite's real-record classes hold. E14 itself is untouched and publishes as-is per the owner's ruling.
- **Landing.** Tagged **lib-2.21**; episodes pin it from E15 on. The general rules this round adds, recorded as lesson L512: an attestation may exempt only what no prong reaches (engagement, not dominance); an absent identity is judged by the strictest applicable evidence — the episode number first, then the record's own date — never by the loosest reading; a gate reads every surface in the same folded text its comparisons use.

## 2026-12-05 — Programme item (n): per-episode build scripts promoted into the toolchain, parameterised by packet (lib-2.22)

The whole-system synthesis (§2n, finding F25) closes for the families that repeat: the build glue that was copy-pasted into every episode packet's build/ now lives ONCE in `TOOLCHAIN/SYSTEM/scripts/python/`, parameterised by the packet. An episode's differences are DATA in its packet — `build/build-spec.json` ({episode, id_prefix, fps, total_end, endcard_hold, master_sha256, expect_words, expect_sentences}), `build/pool-build.json` (fragment list, asset→cue map, overrides, derived/recrop notes, credit fixes, drop-face set, identity corrections, the face_none attestation text/date) and the design `spec.py` the packet already carried — never a code branch on an episode name, never a forked script copy. Sealed packets (E11–E14) are untouched: their archived build/ copies stay exactly as they are, the reproduction record of what actually ran.

- **Inventory (build/ code across E11–E14, measured).** Repeating families (≥3 episodes, same job): build_shotlist (E12/E13/E14; 21–29 changed lines between copies, all paths/constants/library deltas), build_samples (already promoted by items (e)+(m) as `build_samples.py` — not redone), make_cues (E12/E13/E14), make_corrected_asr (E12/E13/E14), gen_pool_src (E12/E13/E14), measure_faces (E12/E13/E14), face_check_shots (E12/E13/E14; identical except paths), prep_project (E12/E13/E14), render_stills (E12/E13/E14), gate5 push/pull/driver shells (E11–E14). Below the bar: build_audio (E12/E13 only — E14 carries none), process_assets (E13/E14 only). One-offs, left in their packets: publish_e13_phase1/2/2b/3, schedule_e14, cap_asset_sizes (its job is the (i) ingestion cap now), extract_stills, make_claim_ledger, make_contact_sheets, make_line_maps, measure_faces_2.
- **Promoted (6 tools).** `build_shotlist.py`, `build_cues.py`, `build_corrected_asr.py`, `build_pool_src.py`, `measure_faces.py`, `face_check_shots.py` in `TOOLCHAIN/SYSTEM/scripts/python/`. Each takes the packet + runtime dirs as arguments; the kit root defaults from the tool's own location. The implementations are the E14 (newest) copies with paths/constants lifted into the packet data: the shotlist builder loads the packet's spec.py by path (registering itself under the name `build_shotlist` first, the name older specs re-import); the pool builder is E14's fragment-merge shape (E12/E13's code-as-data pool scripts, 36–40 KB, are the older shape and stay in their packets).
- **Proof — E14's real packet driven end-to-end, byte-identical.** E14's packet (from episode/e14) plus its real runtime inputs, with build-spec.json/pool-build.json carrying exactly the constants/literals the sealed scripts held (the pool data extracted mechanically by AST from the sealed gen_pool_src.py, the one hand-mapped entry being its docstring-recorded 403→493 identity correction): build_cues → cues.json sha256 9c14b405… and captions.srt b49d8b5c…, both byte-identical to the production files; build_corrected_asr → asr-corrected.json 202eb16a… and asr-corrected-log.json bb4e0557…, byte-identical; measure_faces (52 assets, the toolchain's current face_overlap) → face-measurements.json 2a9dfa3c…, byte-identical; build_pool_src → pool-src.json 166ca392…, byte-identical; build_shotlist → shotlist.json 350273e6… and pool.json 10a29074…, byte-identical to the SEALED packet outputs on episode/e14. face_check_shots executed on E14's recorded state reproduces the recorded verdicts (E14_01 PASS with its adjudicated false-face row; E14_61 PASS; status PASS) — it writes no artefact, so its proof is execution against the packet's preflight record, stated as such.
- **Held, with the measured reasons (not forced).** prep_project: its output is a living project tree (the frozen pilot), not a sealed artefact — the on-disk pilot carries post-prep fix rounds (library pins, re-solves), so no sealed output exists for a byte proof to bind to; promoting it unproven would be exactly the claim this item forbids. render_stills: its sealed stills live outside the repo and were produced across multiple fix rounds with delete-and-re-render steps (the standing delete-before-re-render rule), so the recorded process is not a single clean run a toolchain proof could reproduce; a full 228-still re-render is the Gate 4 render path itself, not a proof harness. push/pull/driver shells: their effect is a remote box transfer, not a reproducible artefact — nothing byte-comparable exists; the render driver they invoke (render_chunks) is already toolchain. build_audio and process_assets: below the ≥3-episode bar (above). Each stays in its packet, available for a future item to promote with its own proof.
- **Standing test.** `TOOLCHAIN/tests/test_episode_build_path.py` (registered extended_active, the (e)/(f) precedent): a synthetic minimal packet (8 cues, 2 pool assets, a 3-shot spec) driven through the five writing CLIs end-to-end as subprocesses; the produced shotlist's sha256 is pinned (7b2115e7…), a missing build-spec is refused by name, and a credit carried only by pool-build.json data lands unchanged — a future toolchain edit that breaks packet-driving, or smuggles an episode value back into code, fails the suite.
- **Noticed en route, recorded not fixed (this item is relocation only).** The episode copies' docstrings carry stale episode names (E14's build_shotlist header reads "E12 shotlist builder"; E12's render_stills header reads "E11") — the copies drifted in their comments as in their constants, which is the defect class this item removes; the toolchain copies carry corrected headers. No gate/checker behaviour changed anywhere in this item.
- **Landing.** Tagged **lib-2.22**; episodes pin it from E15 on. From E15, a packet carries build-spec.json + pool-build.json + spec.py as data and NO build-script copies; a new episode that forks one of the six tools instead of parameterising it is the defect this item exists to prevent.

## 2026-12-05 — Library remainder: DualLineChart2 front-1 labels paint; the banned-claims scan matches a figure on either side of its noun phrase

The two small residuals the remediation programme carried as its library remainder, each proven open by execution before this round: item G (accepted in E14's triage — DualLineChart2 callouts at the front fraction never paint) and the banned-scan word-order hole (proven by the executed verification round on lib-2.19 against the single pattern '$65 million reserve'). Both are closed at the root; neither touches a sealed packet.

- **Item G — front-1 callouts never paint (CLOSED).** Root cause: layout stamps each DualLineChart2 label with its point's draw-front fraction (first point 0, last point 1 — the M5 contract, asserted by the standing suite), and the painter faded a label in over the progress window [frontFrac, frontFrac + 0.05]; for the final point that window is [1, 1.05], past the end of the draw, so its opacity was 0 at every frame — the last point's value callout AND the series name anchored at the same point (same dl2 stamp) never painted, in every DualLineChart2 render to date. The ramp now lives in one shared function, `dl2LabelOpacity` in `src/chart.mjs` (the frontAt precedent: the painter calls it, the tests sample the same call), anchored at min(frontFrac, 0.95) so the window completes no later than the draw itself — a front-1 label fades over the draw's last 0.05 and stands at full opacity exactly when the front arrives; fractions up to 0.95 keep their original window exactly (proven against the legacy formula on a grid). `templates.tsx` paints with it; layout data is unchanged. **Render proof (executed):** a fixture DualLineChart2 shot (the labfix flat/moving pair) rendered through `render_goldens.py` + the pilot host at frame 150, pristine library vs fixed library: the four front-1 labels gain ink ('$100M' +832 px, 'FULL' +435, '$35M' +598, 'SPOT' +470, pixel-diff inside each label's manifest box), the front-0 and front-0.51 control boxes change 0 px, and the whole-frame diff (2,335 px) equals the sum over the four front-1 boxes exactly — the change is confined to the labels that never painted; crops confirm '$35M'/'SPOT' now read at the final point. The 26 golden manifests stay byte-identical (the build manifest over golden-props hashes 5c1f7246… before and after; the goldens carry no DualLineChart2, and layout is untouched) and the registered golden PNG set is untouched. Standing test: `labfix_successor_dualline2_tests` gains the ramp contract (every fraction complete at prog 1; the front-1 window over [0.95, 1]; legacy equivalence up to 0.95).
- **Banned-scan word order (CLOSED).** Root cause: number normalisation canonicalised a banned figure to one token, but matching stayed a written-order substring per sentence, so a figure matched only on the side of its noun phrase the pattern happened to write — 'the reserve was $65,000,000' escaped '$65 million reserve' while '$65,000,000 reserve' hit, and an author had to enumerate a claim's word orders by hand (E14's B3 carries three). `check_banned_claims` now matches through `_scan_form_hit`: (a) the form's tokens in written order, contiguous and token-aligned, with edge punctuation stripped from both sides (the blindness the substring test had to a trailing comma, kept exactly); (b) for a form carrying one contiguous figure run, the figure and the rest of the phrase on EITHER side of each other, anything else in the sentence allowed between them. The returned offset is the earliest matched component's start, so the refutation-marker rule (a marker must precede the claim) judges reversed occurrences by the same order as written ones — a marker before a reversed occurrence excuses it, a marker after does not (both standing). Two report-cardinality consequences, recorded: one occurrence under two wordings of the same claim is ONE violation (a per-sentence reported-id set in `check_banned_claims`; an excused wording never shields another), restoring the pre-fix counts the standing tests encode; and the two join sources (key-order, swapped) now EACH report a cross-field claim, where before only the join that happened to form the phrase did — the item-8iii expectations are updated to assert exactly that. Standing tests: `banned_claims_negative_tests` gains the swap block against a list carrying ONLY the figure-first pattern (the mechanism itself, not E14's hand-enumerated siblings): the proven residual sentence FAILs B3, figure-first-noun-later FAILs, and the controls hold — the true figure ($41,340,181), the figure without its noun, the noun without its figure, and 'the Dow fell 24.5 percent' against B5 all stay clean.
- **No-flip proof.** The scan run over the real E11–E14 packet texts (each packet's narration + every shot's prop strings + both joins, E14's structured list, sources assembled exactly as the validator assembles them) reports 0 violations before and 0 after — no new hit on real text. The standing suites root_gates, license_endcard, claim_binding, banned_claims, catalogue and spec_parity all hold, and the full tools sweep (117 suites) is exit-code-identical before/after on the two trees. E11–E14 are untouched.
- **Landing.** On main over lib-2.22, untagged (the round-5 precedent: fix rounds between programme tags land untagged); episodes pick the fixes up at their next library pin.

## 2026-12-05 — E15 Gate 4 toolchain fixes: split refutations bind in the narration; a boundary atom cannot steal a cue's opening match

Two defects E15's Gate 4 design stage proved against the toolchain itself — E15 is the first episode under the post-era (record-mode) banned-claims discipline and the first whose corrected-ASR derivation hit the boundary geometry — each closed at the root. Neither touches a sealed packet; E15's own packet keeps its records exactly as sealed (the validator now reads them as written).

- **Defect 1 — a refutation record could not excuse a split occurrence (CLOSED).** Root cause: `check_banned_claims` judged a post-era refutation record per scan source — the quoted sentence and its refuting sentence had to stand in the SAME source text — but E15's narration quotes a banned claim in one cue and refutes it in the next (B2: cue 035 quotes, cue 036 refutes; B1: cue 099 quotes, cue 100 refutes), so the cue carrying the quote, and the shot carrying the quote as a lone prop string or a joined text, flagged even though the narration scan itself passed (executed on E15's real packet: exactly 4 violations — cues E15_035/E15_099, shots E15_28/E15_77). The record now binds the occurrence IN THE SEALED NARRATION: `check_banned_claims` takes the narration text and computes coverage once — a record covers its occurrence only when the narration carries the quoted sentence with the quoted refutation as its very next sentence (the narration's own next breath) — and a covered occurrence is excused in every source, recognised by its tokens contiguously (a joined source glues neighbouring fields onto the quoted sentence: E15_28's swapped join runs the reversed word fields straight into the statement text, so the fragment's sentence is longer than the occurrence it carries). A record whose refutation does not actually follow the quote in the narration — absent, earlier, or separated from it — excuses nothing in any source; a quote with no record still fails per-source; with no narration supplied, the standalone per-source discipline applies unchanged. Proof (executed): E15's real packet through the full validator — the 4 violations clear and the rest of the output is byte-identical (the one standing INCOMPLETE, the claim ledger's missing claim_value column, is untouched); the scan over the real E11–E14 packet texts (sources assembled exactly as the validator assembles them) reports 0 violations before and 0 after. Standing tests: `banned_claims_negative_tests` gains the split-refutation block (the split quote excused in the cue, the prop string, both joins and the narration; an unrecorded occurrence of the same phrase fails per-source; the record struck → the quote fails in the narration, the cue and both joins while the covered quote still passes; a refutation separated from its quote by another sentence excuses nothing anywhere; a record for an occurrence the narration does not carry excuses nothing).
- **Defect 2 — the corrected-ASR derivation let a boundary atom steal a cue (CLOSED).** Root cause: build_cues rounds each cue's span start to whole milliseconds and sets the previous cue's span end to it, so the NEXT cue's opening atom can start up to half a millisecond before this cue's span end; `build_corrected_asr` bucketed atoms by start alone, so E15_065's opening 'In' (starting 0.08 ms inside E15_064's span) entered E15_064's form stream, difflib anchored the cue's opening unit to that stray form, and the cue's four timed tokens ('1931,', 'nearly', 'twenty-three', 'hundred.') went unmatched and collapsed at 289.0169 — inside the next cue; the cue came out wordless while its own atoms sat timed inside its span. The derivation now drops a form slice beginning inside the span's final half millisecond (the span-rounding quantum) from the cue's stream and logs it with the cue's dropped forms — a slice there is the next cue's opening atom by the alignment's own timing, and it cannot consume a match in this cue. The narrower test matters: a centre-of-slice rule was measured and rejected — E14's own padded end atoms ('chose.', 'notes.') have centres past their span ends and are their cues' real last words. Proof (executed): E15 re-derived from its sealed inputs — E15_064's five tokens carry sane in-span stamps ('nearly' matched at its own atom, 'hundred.' ending at the digit atom's end) and the ONLY other change in the file is E15_065's opening 'In' start moving 289.0169 → 288.967, its own span start: that entry's current value is the defect's own artefact (the stream-wide non-regression clamp had pushed it up to the collapsed pile's position), so no fix that repairs the cue can leave it standing; every remaining entry is byte-identical. E14 re-derived from its sealed inputs is byte-identical, whole file. Standing test: `test_episode_build_path.EpisodeBuildPath.test_corrected_asr_boundary_atom_cannot_steal_a_cue` (registered extended_active) drives the real E15 063–065 atom geometry as a three-cue packet through the CLI — in-span stamps, the matched 'nearly', the next cue's opener at its own span start, the stray logged as dropped; it fails on the pre-fix builder.
- **No-flip proof.** The full tools sweep (64 suites) is exit-code-identical before/after: 53 green on both trees, 11 red on both (asset_mix, face_ingestion_cap, fix2_pinning, fix3_face, labfix_face_stage, negative_tests, preflight, text_completeness, v27, validator_fuzz, window_gates — the recorded YuNet-provisioning environment class in this VM, not regressions). scripts.test_episode_state + scripts.test_youtube_upload: the failure sets are identical on the pristine and fixed trees in this VM (5 pre-existing environment failures, the recorded root class; CI is the binding proof). TOOLCHAIN/tests/test_episode_build_path 4/4 under the provisioned python3.13 (the two measure_faces tests need cv2, absent for the system python in this VM — the same environment class), and the acceptance registry validates with the new test registered (default + extended group selection intact). E11–E14 packets untouched.
- **Landing.** On main over the library-remainder commit, untagged (the fix-round precedent); episodes pick the fixes up at their next library pin. The repo AGENTS.md "Step 0 bootstrap" was not run — this task's brief was self-contained, per the standing practice recorded in the (h) and round-6 entries.

## 2026-12-06 — Date-bomb repair: fixtures that inherited the run date or carried a fixed horizon, defused across the test corpus

CI run 47594664030 on ed38748 went red at the pre-push step in exactly five `scripts.test_episode_state` tests. Root cause, one disease in three shapes: a test fixture whose verdict is judged against a date the fixture does not control — the run date at seal time, `date.today()` at check time, or the first-seal date of a record the fixture seals with the live clock — while the fixture itself either declares no date (so the record inherits the run date) or carries a fixed calendar horizon written when that horizon was comfortably future. The production rules are correct in every case; the fixtures were the defect. No production code is touched in this round.

- **The five reported failures (all pre-mandate fixtures; each now carries its date).** `test_verify_missing_stage_blocks`, `test_no_pin_stays_absent`, `test_text_lock_blocked_without_comparison` recorded a topic stage with no date and no episode identity, so the entry took the run date and the round-4 E-F catalogue-pair mandate (topic entries of episode 15+, date fallback 2026-12-06) fired ahead of the leg under test. Each models a pre-mandate record (its assertions assume the record/order/attestation legs speak), so each now records with the explicit 2026-11-19 date + the fixture register's W-BF backfill row, the `record_all` pattern of their own classes. `test_record_without_attestations_blocks` and `test_incomplete_attestations_block` — where the undated record call is itself the subject — wrap the call in the file's documented `pinned_clock` defusal instead, so the call under test stays byte-identical and only the clock it seals against is pinned to the pre-mandate era. None of the five modelled a post-mandate identity-less record, so no expectation was updated to the post-mandate reading.
- **The sweep.** The whole corpus (`scripts/test_*.py` + `TOOLCHAIN/FROZEN_FORMAT_V1/tools/*tests*.py`, 102 files) was executed under libfaketime at 2028-01-01 — past every era fallback date in the rules (the last is 2026-12-06) and past every fixed horizon the corpus carried (the last was 2027-05-01) — and every fake-clock failure was diffed against the same suite at the real clock on the same tree. Five more bombs of the same disease surfaced and are fixed: (1) `Waivers.test_one_renewal_row_is_allowed` — the W-RENEW register row carried a shipped-style 2027-05-01 horizon, but a governed entry's waiver is judged on its first seal (`_applicability_date`), i.e. the run date; the row now takes `register_row`'s never-expiring default, the remedy that helper's own docstring prescribes. (2) `D6StalenessWaiver` + its subclass `BindingListHardening` (4 tests) — the fixture W7 row's `EXPIRES = '2027-03-03'` mirrored the shipped row, but `_d6_staleness_waiver_row` judges expiry against `date.today()`; the constant is now 2999-01-01 and the two boundary tests (`test_expiry_day_itself_still_waives`, `test_expired_no_waive`) derive their explicit `today` from the constant instead of hardcoding the day and its successor. (3) `gate_outcomes_class_negative_tests` and (4) `v212_item6r_negative_tests` — each built its one live adjudication release with fixed recorded_on/expires pairs (2026-12-05→2027-03-05; 2026-12-03→2027-03-03); the checker refuses a release expired against `date.today()` and caps expiry at recorded_on + 90 days, so both builders now derive recorded_on = today, expires = today + 90 days — live at the cap on any run date (their expired-release controls, which mutate the built dict to 2000-01-01, are unaffected). (5) `test_v211_batch2` A1 face fixtures + `root_gates_negative_tests` R6-Z2 — live adjudication/no_face rows carrying `expires: '2027-01-01'`, judged against run-date seals; both now carry 2999-01-01, the live-row convention both files already used everywhere else (batch2's deliberately expired control keeps its explicit 2026-11-01 override; root_gates' dead rows keep 2000-01-01).
- **Verified not bombs (the diff discipline).** Every other fake-clock failure reproduced identically at the real clock (the recorded YuNet-provisioning environment class: asset_mix, face_ingestion_cap, fix2_pinning, fix3_face, labfix_face_stage, preflight, text_completeness, v27, validator_fuzz, window_gates, negative_tests R8-F4, batch6's geometry errors, cli_friction, trust_model 26/31, batch1's render_chunks write_text flag, batch10, fix3_packet_csv, text_scan's lost-OCR environment failure after this VM's replacement), or was a faketime artefact of the method itself: render_pipeline / batch11 / batch12 chunk-evidence checks compare file mtimes against the process clock, which libfaketime splits (files keep kernel mtimes) — under any real date the two agree, so no fixture is at fault. The slow batch tail (5, 7, 8, 8f, 13–17) that could not complete a fake-clock run inside this VM's timeouts carries no fixed future horizon at all by static inspection — the only 2027 literal in it, batch9's `classify_skip` entry, is judged against an explicitly pinned `today = '2026-11-26'` and is safe by construction; CI's acceptance run is their executed proof.
- **Proof.** `scripts.test_episode_state` is green at the real clock AND under the 2028 fake clock (365/365 both); the unit pair (episode_state + youtube_upload) is 458/458 at the real clock; each fixed suite above is green at both clocks. The repo AGENTS.md "Step 0 bootstrap" was not run — this task's brief was self-contained, per the standing practice recorded in the (h), round-6 and E15-fix entries.
- **Landing.** On main over ed38748, untagged (the fix-round precedent).

## 2026-12-06 — Gate fix round 7: a name must carry a content token of its own, the closing surface is a promise surface, an undeterminable era fails closed, and the woven reorder drops its stopwords — the four escapes of the executed re-attacks on 467b287

Three executed re-attacks on main @ 467b287 (the round-6 re-attack prompt's report plus a third report forwarded later) proved four escapes; supplied sections C, E, F, G, H1/H2, I, J of the first report held and are not re-opened. Every item was reproduced on the pristine tree before fixing, and each fix is the distinction the evidence supports, not the instance's shape.

- **Item 1 (A3) — a bare-year catalogue label reached the visibility call.** Round 5's per-name rule lets a shared NUMBER token serve as the identity link (the reconciliation that lets E7's "Panic of 1857" meet "The Gold Ship That Sank an Economy (1857)" on the year). A published entry whose topic is ONLY the year ("1929", real video_id, channel title "Why Did the Stock Market Crash in 1929?") therefore compared clean and `cmd_set_visibility` proceeded. Fix in `catalogue_check._name_matches_title`: a name must carry at least one content (non-number, non-stopword) token of its own to be a name at all — a bare-number label fails against every title. E7's topic carries "panic", so its control passes unchanged; "The Crash of 1931" still refuses on the year. Proven through the real set-visibility sequence (mocked read-back): the "1929" case blocks with `title_mismatches` before any `update_video_status` call; the real catalogue still compares clean.
- **Item 2 (B3) — a bare invented title passed on the closing card.** Reproduction first, through `still_preflight.run_endcard_layer` against the real catalogue (head: THE BANK HOLIDAY): marker-carried promises FAIL in every position (title/subline/kicker, mid-list and closing — round 5's prong (b3) holds, including the exact shape round 5 recorded); a BARE invented title ("THE GLASS STEAGALL ACT") PASSed only in the CLOSING position (sole card, or last after a plain card), and PASSes mid-list by design. The gap is exactly the closing surface: (b3) triggers on the marker machinery's extraction, and a bare title extracts nothing. Fix: prong **(b4)** in `endcard_check.assess_card` — a non-NEXT card in the closing position (the last card-bearing shot, marked `is_closing` by `find_cards`) whose title normalises to a name that is neither the effective queue head nor a published name gains NOT_NEXT_IN_QUEUE with `matched_field` "title"; published titles stay prong (a)'s alone (no double-report), the head's own title passes, and a bare title mid-episode keeps its PASS (content for the factual pass, not a queue promise). Every round-4/5/6 EndCard control keeps its verdict.
- **Item 3 (NV-1/NV-2) — the marking era was judged against the module's `date` CLASS.** Root cause, deeper than the attack's own wording: in `episode_state.record_stage`'s marking block the era test read `_parse_date(date)` — the bare name `date`, the imported `datetime.date` class — so it parsed to None on EVERY record. Parseable slugs were saved by the episode key (round-6 tests passed); a mangled or identity-less slug (e15_bank_holiday, ep15-bank-holiday, "") detected no era at all, and the canonical-path + slug/topic checks never engaged — the topic stage marked into a scratch catalogue and sealed, for string dates and date-object dates alike. Fixes in `episode_state.py`: (a) `_parse_date` accepts `datetime.datetime` and `datetime.date` instances; (b) `record_stage` normalises an instance `on` to its ISO string before storing (previously an object `on` was refused by the backfill hard rule as unparseable — a shape-refusal, now judged on its real day); (c) the marking block judges the entry's own declared date (`parsed`) with `none=True` — an era that cannot be determined takes the strictest treatment, the polarity round 6 applied at the publication and seal sites — and the pair-mandatory era test takes the same polarity. Proof: all three mangled slugs now refuse the scratch catalogue (string and date-object forms) and demand the pair when none is passed; controls keep their exact verdicts — a pre-mandate identity-less record (dated 2026-12-05) still records into scratch by the (k) date fallback, an e14 slug declared 2026-12-06 still records (episode key governs), and the attack's D-controls (publication + seal demanding the pair) still hold. Standing class `RecordStageMarkingEraRound7` (9 tests).
- **Item 4 — the woven reorder kept its article.** The round-4 reorder of "The Crime of 1873" derived "1873 THE CRIME" — a phrase nobody writes — so the alias-free E5 escaped prong (a) under its natural woven name "1873 CRIME" (layer PASS, `matched_published: null` on the pristine tree). The per-episode sweep found the class is wider: E9's "1971 CLOSING GOLD WINDOW" missed the same way. Fix in `endcard_check._name_forms`: the reorder also joins in its woven shape — year to the front, the base's stopwords dropped (`_WOVEN_STOPWORDS`, the catalogue checker's family). The year anchors the form to its episode alone, so dropping stopwords cannot widen it onto another name — the reason the fragment ban (bare "CRIME") does not apply to a year-carrying form. Proven per-episode over the whole real catalogue: every published name's woven form now FAILs matched to its own episode (E5 → 5, E9 → 9, the other eight year-carrying names unchanged), and a bare year in prose ("In 1873, the mint stopped.") is not a woven form — the correct NEXT card keeps its PASS.
- **No verdict flip.** The standing suites that judge real packets all hold: root_gates (incl. the E14 census), license_endcard (incl. the real-pool and E14_75 controls), catalogue, claim_binding, banned_claims, audio — plus the unit pair (episode_state + youtube_upload). Every successful attack above is now a standing test through the real adapter (catalogue suite round-7 block, endcard suite round-7 blocks incl. the whole-catalogue woven sweep, `RecordStageMarkingEraRound7`, `CatalogueBlockingTests.test_bare_year_label_blocks_before_visibility`).
- **Landing.** On main over 467b287, untagged (the fix-round precedent); lesson L514. The repo AGENTS.md "Step 0 bootstrap" was not run — this task's brief was self-contained, per the standing practice recorded in the (h), round-6 and date-bomb entries.

## 2026-12-06 — Gate fix round 8: position-bound banned coverage, category-based fold, distinguishing-token marking, absence-is-never-a-pass at the seal, the catalogue link rule, era identity, dead map focals, the waiver horizon, and the text-first ASR partition — the escapes of the third and fourth executed re-attacks (on 467b287)

Two executed re-attacks (the third report, reattack3.pdf, and a fourth forwarded report) proved the escapes below against 467b287 / round-7 main. Every item was reproduced by execution through the real path on current main before fixing; each fix is the distinction the evidence supports. Items are in the reports' numbering.

- **Item 1 (I4) — banned-claim coverage recognised an occurrence by its tokens.** The ed38748 split-refutation coverage excused ANY occurrence whose tokens matched a recorded refutation, so an unrecorded verbatim twin of the recorded banned quote — planted in a cue, a shot's joined text, or a caption — escaped (0 violations in all three surfaces, reproduced). Fix in `validate_shotlist.check_banned_claims`: coverage binds the recorded occurrence's POSITION. Refutation records are consumed in narration order against the sentence stream; each covered occurrence records its narration sentence index and cue (the cue map is a token-stream alignment of cues to narration sentences — difflib over owner-tagged tokens, majority vote per sentence, because narration.md's markdown headings glue to body sentences and a sequential pointer desynchronised on real data). An occurrence is excused only from its own position: the same sentence index (narration), the same cue (cue source), or a cue the shot itself carries (shot source), and only as the recorded fragment itself (equality, a contiguous sub-run, or the bounded swapped-join glue whose extra words come only from the recorded sentence + refutation pair). No position map supplied → fragments excuse nothing (fail closed). Controls: the real E15 packet's full validator output is byte-identical to its pre-fix baseline (38 pre-existing violations from missing optional inputs, 0 banned); the standing banned suite holds with a new round-8 block (twins in all three surfaces, the no-map fail-closed shape).
- **Item 9 — banned-scan punctuation + the superset sentence.** The number regex's optional space sat outside the dollar group, so a figure right after ", " / ": " / "; " glued to the preceding word ("in the house, 435" → one token) and escaped; a recorded quote with an affirming clause appended escaped because coverage matched a superset sentence. Both fixed at the same root as item 1: the space moved inside the dollar group (group indices unchanged), and the position-bound excuse requires the recorded sentence itself, not a superset — an affirming clause's words are in neither the recorded sentence nor its refutation, so the swapped-join allowance refuses it. E14's refutation passage and the standing suite stay green.
- **Item 10 — two FALSE REFUSALS closed.** A recorded quote split across two lines of the same card was refused though the joined text carries it, and a quote in curly quotes was refused. The scan's normalisation now folds ‘’“” to straight quotes, and the card-level join + position-bound fragment rule reassembles a quote split across the card's own lines. Control: an UNRECORDED banned quote split the same way still fails.
- **Item 2 — invisible characters, second wave.** The fold stripped an enumerated denylist of four format characters; ZWNJ (U+200C), ZWJ (U+200D), U+2063, U+034F and U+180E all survived it (reproduced in markers and names). Fix in `endcard_check._fold`: strip by Unicode category — every category-Cf character wholesale, plus U+034F (a combining joiner, category Mn with combining class 0, named explicitly) — no enumerated list remains. Real-data control: `run_endcard_layer` output over all five real shotlists (E11–E15) against the current catalogue is byte-identical before/after.
- **Item 3 — promise forms.** "Next »", "Next →", "Next film:" and the comma form carrying an invented title escaped. The separator family gains » and →; the marker family gains NEXT FILM; the comma form is extracted under the same discipline as the other inline forms (title-cased, ≥2 words, ≥1 content word) and judged by prongs (b3)/(b4). Prose controls keep passing ("Next morning, the chain held." extracts nothing). Two latent defects found en route and fixed: a bare multi-word marker's own tail was re-read as a remainder title ("NEXT EPISODE" → "EPISODE"), and loose-surface titles kept their terminal period, tripping the raw-title INCOMPLETE for the wrong reason.
- **Item 4 — band_none decoys.** Evidence first: band_none NEVER renders — no renderer reference exists in templates.tsx; contracts.json and the chart source record it as "a declaration, not a visual prop — the layout ignores it", and the validator's STRING_SKIP_KEYS already treats it as non-rendered. So the field is dead, and the rule is named by that evidence: a promise text sitting in a dead field is refused at validation. `endcard_check` gains `_NON_RENDERED_KEYS` (mirroring STRING_SKIP_KEYS) so dead keys no longer feed the loose/weak surfaces, and `find_dead_field_promises` forces the layer to FAIL with a DEAD_FIELD_PROMISE violation when a promise marker sits under a band_none key. Real-data control: no real E11–E15 shotlist carries a dead-field promise (all real band_none values are prose reasons); the endcard layer dump is byte-identical before/after.
- **Item 5 (H3) — record-stage topic binding strength.** A wrong topic ("First Bank of the United States, 1791") was accepted for e15-bank-holiday on the single shared word "bank". Fix in `episode_state.record_stage`'s marking block: the catalogue is loaded before the binding, topic-token document frequency is computed over the catalogue's own published + queue + in-production topics, and a shared token binds only when DISTINGUISHING — a year both sides carry, or a token with df ≤ 2. When the slug carries a year, the topic must carry the same year. Controls: "The Bank Holiday, 1933" binds e15-bank-holiday and bank-holiday-1933; "First Bank, 1791" refuses. The binding judges slugs carrying an interpretable identity (a year token or a catalogue-vocabulary token); a slug with neither is identity-less in the round-6 sense and stays under the canonical-path + pair-demand rules (the ProductionCatalogueMarking fixture's tempdir slug keeps its verdict).
- **Item 6 (H5/H6/H7) — eNN-less and underscore slugs.** The slug parser required a word boundary after the digits; "_" is a word character, so 'e15_bank_holiday' yielded NO episode number and every episode-keyed mandate fell back to the date key, where a pre-era declared date switched them off inside the backfill window (H5: no pair demanded; H6: scratch marking accepted — both reproduced). `_episode_number_of_slug` now accepts a hyphen, underscore or space as the separator (a digit run glued to a letter, 'e15bank', still declares nothing). With the parser fixed, H5 demands the pair and H6 refuses the scratch catalogue by the episode key alone. H7's permanent exemption is closed by item 5's binding, which no longer requires an episode number to run.
- **Item 7 (NV-7) — audio denylist walk.** An unreadable file with a non-media extension escaped: `_sniffs_audio` swallowed the read error into False, and the walk only collected is_file() entries, so a dangling symlink escaped too (both reproduced; the unreadable shape proven as user `nobody`, since permissions do not bind root). Fix in `audio_denylist.collect_audio_files_checked`: the walk classifies by content, not name — the sniff is factored into `_sniff_head` over bytes the walk opens itself; an open that fails lands the file in `refused` whatever its name, and an entry that is not a file but exists (a dangling symlink above all) is refused, never skipped. Controls: real trees scan clean; the chmod-000 standing test stays green.
- **Item 8 (NV-8) — seal absence shape.** An endcard section reduced to {catalogue_sha256} — status and cards deleted, hash kept — sealed clean under a stamped layer PASS: every agreement check skipped a section presenting no verdict content, and the catalogue-hash check read the kept hash and passed (reproduced through `_d6_rootfix_era_errors`). Fix: in the era's agreement loop, a stamped layer verdict whose section is missing entirely, or presents no verdict content, is a FAIL — absence is never a pass. Two standing fixtures modelled the attack shape as legitimate and were repaired to model real records (RootfixSectionAgreementRound6's hash-only test now asserts the refusal; RootFixEraBindings' `_full` fixture now records full sections, as every real preflight writer does). Sealed real records keep their verdicts: pre-era records return before the loop, and real preflights always write full sections.
- **Item 11 (V1/V3/V5) — zoom attestation class: BY DESIGN, no code change.** Verified by execution (fill sweep over face heights 20–700 under the real camera/focal fixtures; engaged-face control with bare depiction + no_face rows): no ENGAGED face rides the rows — an engaged face is judged whatever the rows claim (FAIL with the claim recorded as contradicted), and the exemption covers exactly clean sub-engagement faces, where the rows convert an otherwise-INCOMPLETE shot (no dominant face judged) into OUT_OF_SCOPE. That conversion is the designed exemption for attested depictions (a face in a banknote engraving, a tiny print), recorded here with its evidence; a comment at the exclusion site in still_preflight.py was corrected to say precisely this (it previously claimed the rows "change no verdict", which is wrong for the scope conversion). Standing tests R6-Z2 (control) and P13 already assert the exemption's edges.
- **Item 12 — the catalogue LINK rule.** A name carrying its own content tokens still linked to an episode on the year alone or on marketing words: "Silver Thursday, 1929" and "Wildcat Banking 1929" linked to E1's title on 1929; "Why Did Silver Thursday Happen" linked on WHY/DID; "Black Friday, 1933" likewise over a 1933 title (all reproduced through `catalogue_check._name_matches_title`). Fix: the number-link is REMOVED from the name rule — a name passes on a shared CONTENT token only, and question/marketing function words (WHY, DID, DOES, HOW, WHAT, WHEN, WHO, WHICH, WAS, WERE) are stopwords, not content. The one legitimate year-only case is restored at the ENTRY level by identity from the record: a failing name still passes when it IS the episode's recorded topic (the first catalogue entry claiming the video), carries a content token of its own, and shares its year with the title — E7's "Panic of 1857" exactly. An appended or duplicate entry claiming an existing video gets no identity pass and is flagged by name. Controls: the real catalogue compares clean; round 7's bare-year label stays refused (a bare number carries no content token, recorded or not); A4b's "The Bank Holiday, 1869" stays refused. Boundary, recorded plainly: a fabrication written into the canonical entry's OWN topic field is indistinguishable from a legitimate paraphrase topic inside this pure function — its provenance control is the recorder binding (record_stage is the catalogue's only writer), not title resemblance.
- **Item 13 (D-NEW1/D-NEW2) — era switch-off by lying identity.** Closed mechanically where the machinery can see the lie: (a) a slug claiming an episode number the canonical catalogue already lists as published is REFUSED where identity is established (a fresh record, or its topic stage) — a published identity is a refusal, not a downgrade; (b) the audio seal mandate now keys its era on the entry's APPLICABILITY date (its first seal for governed entries) instead of the declared date, so a declared date backdated one day inside BACKFILL_TOLERANCE no longer switches it off (reproduced on pristine HEAD: the governed, backdated entry sealed with no audio verdict demanded; after the fix the missing layer is INCOMPLETE); (c) an identity-less topic record made while the catalogue marks a production underway must mark too, whatever its declared date says — the catalogue's own state outranks the declared identity. What remains attestation-class, recorded plainly: a slug claiming the NEXT unpublished number (e14 while E15 is in production, before E14's publication appends it) cannot be numbered against the catalogue, whose in-production entry names a topic, not a number; if such a record supplies the in-production topic, start_production refuses the second marking, and the publication route's catalogue comparison is the backstop. The seal-side mandates that key on the record's own episode number are only as strong as the slug the recorder chose — that choice is the recorder's attestation.
- **Item 14 — MapShot focal is dead data.** A MapShot declaring focal {0.05, 0.95} passed on range alone. Evidence: the map renderer (templates.tsx MapLayer) draws objectFit 'cover' with NO objectPosition — a centre crop — layout emits no focal on map elements, and the zoom layer already judges maps at the centre (round 6). The gate must judge what renders: `validate_shotlist.check_focal_face` now refuses a MapShot focal that is not the centre {0.5, 0.5}; centre and absent pass, PhotoCard/PhotoFull behaviour unchanged. REAL MISS FOUND: the in-production E15 packet declares non-centre focals on E15_07 ({0.736, 0.3162}) and E15_39 ({0.5, 0.4}) — dead data that never rendered; the validator now flags exactly those two (the packet's other 38 baseline violations are unchanged). E15's Gate 4 continuation must drop or centre those two declarations.
- **Item 15 (G-NEW) — the override horizon.** A fully-bound D6 register row expiring 2027-06-01 waived a stale_config block in December 2026 — a far-future expiry is a permanent waiver in disguise. The designed shape is verified sound in every other leg (record, episode, preflight binding, before/after hashes, evidence bundle). Bound added: `WAIVER_HORIZON = 90 days` in episode_state.py — the register's own rows run about a quarter (W1–W4, written late November 2026, expire 2027-02-20/27) — and a D6 waiver whose expiry lies beyond today + the horizon is inert. Controls: the correct waivers keep waiving (the D6StalenessWaiver fixture's expiry is now the near-term 2026-12-31; its '2999-01-01' eternal expiry was the attack shape and is retired); the report's 2027-06-01 row is inert and both blocked pairs stand. Examined and NOT changed: the general register path (`_applicable_rows`) judges expiry against each entry's own on_date by design; its real rows sit at the same ~90-day practice bound, and a horizon anchored there would inert W4 for the historical entries it legitimately covers.
- **Item 16 (J-NEW) — the ASR partition follows the sealed text.** BOUNDARY_EPS closed only the exact rounding quantum: a next-cue opener stamped 0.6 ms / 2 ms / 10 ms early was bucketed into the previous cue by its start and its own cue went wordless (all three shapes reproduced against the pristine builder: opener interpolated at the span start, 9/10 tokens matched). Fix in `build_corrected_asr.py`: the time partition and BOUNDARY_EPS are gone — the whole atom stream is expanded once, the whole unit stream is aligned to it once with the same difflib matcher, and each cue's forms are the forms that alignment assigns to its own units; time survives as a CHECK (a matched form outside its cue's span is logged in `out_of_span_matches`, never re-bucketed). All three shapes now match 10/10 with the opener at its own atom. Real-data controls, measured: the word sequence is identical on E14 and E15 rebuilds; E15's 063–065 take the fixed geometry the standing fixture asserts (the on-disk E15 stream was still the pre-ed38748 derivation — 064's five tokens piled at 289.0169 inside 065 — and is superseded when Gate 4 rebuilds). The brief's "E14 rebuild byte-identical" control does NOT hold and is recorded as such: 12 E14 entries change (86 on E15), every one a previously-stolen opener recovering its own atom (≤0.3 ms, except two ~50 ms early-stamped pairs) — the sealed outputs encode the theft the directed fix removes, so byte-identity with them is not a property a correct partition can have. The ed38748 standing test was updated to the new mechanism's stamps (its defect assertions — no collapse, no wordless cue — are preserved and strengthened) and a J-NEW standing test covers the three early-opener shapes.
- **No other verdict flip.** Standing suites green: episode_state (390 tests, incl. new RecordStageBindingRound8 + EraIdentityRound8 classes), youtube_upload (94), root_gates, license_endcard, banned_claims, catalogue, claim_binding, audio, determinism, spec_parity, completion_marker, fix2 validator, and the build-path ASR tests. Known environment gaps are identical on the pristine tree (preflight_negative_tests' YuNet provisioning crash; test_episode_build_path's two cv2-dependent tests; test_rules_docs is CI-bound). Real-fixture controls: E15 validator output differs from baseline ONLY by item 14's two proven MapShot misses; the endcard layer over E11–E15 is byte-identical; the E15 banned scan stays at 0.
- **Landing.** On main over 6c09097, untagged (the fix-round precedent). The repo AGENTS.md "Step 0 bootstrap" was not run — this task's brief was self-contained, per the standing practice recorded in the (h), round-6, round-7 and date-bomb entries.

## 2026-12-06 — Designated-mode value sets and the E15 designations sidecar: the designated check runs on a sealed column-less ledger

Episode 15's Gate 4 part 2 stopped at the validator: designated mode (from episode 15) could not run, because E15's sealed claim ledger (sha256 4bda5f18…, sealed at text lock) carries no `claim_value` column — so no preflight record was written, the scene_sample stage could not be recorded, and the sample was not built. The coordinator's ruling was NO waiver: a waiver would silence the one check that binds on-screen figures to the ledger. The check was fixed so it RUNS on the real ledger; the sealed ledger is byte-untouched.

- **Value sets (the mode's shape).** As built, designated mode accepted exactly ONE value per row, while E15's rows bind several (C02: 1,350 / 2,293 / 1,453; C06: 25 / 37 / 48; C22: 5,387 / 7,350 / 12,737). The designated map's values are now SETS. A `claim_value` cell lists the row's binding values `;`-separated — the ledger's own list punctuation — and each item must be one declared value at its declared scale (`_designated_form_value`: a leading bound qualifier is stripped, the qualifier itself still binds through `_row_qualifiers`), or the ledger is misshapen and fails closed. A displayed value binds when it matches ANY member of its row's set at the displayed precision; a number the row merely states but does not designate (C02's years 1930/31/32) fails, exactly as the 1890 statute date fails.
- **The designation source for a column-less ledger: a SIDECAR, not a derivation.** Two wirings were evaluated. (ii) A validator-side derivation from the sealed rows was rejected on the evidence: designation is an authored act — which of a row's stated numbers are its BINDING values cannot be recovered from prose, because the claim text mixes values with years and sibling quantities (C02 states 1930/1931/1932 beside its three counts; C04 states $1.63B / $300M / $1.7B as sibling measures beside its designated $1.8B). A derivation designating every number in the text IS whole-row matching — the hole round-3 fix 1 closed. (i) The sidecar keeps designation authored and makes it provable: `claim-designations.json` in the packet, `{claim_id: [written forms]}`, where every form must appear VERBATIM in its row's own standing claim text (machine-checked at load: a corrected row designates only from its standing half; a form that is a fragment of a larger figure — '25' inside '250', '34' inside '15.34' — is refused; an unknown claim id, an empty forms list, or a form that is not a declared value all fail closed). A ledger that already carries the column refuses a sidecar: two designation sources for one row are a conflict, never a merge. `still_preflight` derives the sidecar beside the shotlist exactly like `--claims`/`--banned`, passes it to the validator, and binds its SHA-256 into the preflight record (`claim_designations_sha256`) beside `claims_sha256`/`banned_sha256` — the sidecar is a Gate 4 record input, and a post-binding edit is visible at seal time.
- **Proof (executed).** On E15's real packet every one of the 20 bound elements verifies against the sidecar designations — the qualifier bindings included (C28's MORE THAN on E15_05's label, C21's NEARLY on E15_69/E15_76) — and the planted alteration (S47's milestone carrying 2,294 instead of 2,293) FAILs naming C02. Standing tests in `claim_binding_negative_tests`: the value-set column (members pass; the undesignated year and the one-digit alteration fail; misshapen cells fail closed), the sidecar refusals (unstated form, unknown id, larger-figure fragment, brief-half form, empty/non-list forms, the column-conflict), E15 fixtures byte-copied from the sealed ledger, and a CLI end-to-end (neither source → the designated INCOMPLETE, reproduced; sidecar → VALIDATOR PASS; altered value → FAIL). No verdict change on E11–E14: their era is not designated — their ledgers' designated maps are still None and the legacy path is untouched.
- **Forward rule (from episode 16).** The claim ledger is authored WITH the `claim_value` column at Gate 1 — value-set cells where a row binds several figures. The sidecar is E15's bridge only, not the standing shape: a sealed ledger that predates the column is never edited to gain it, and no later episode inherits the bridge.
- **Landing.** On main over 5304441, untagged (the fix-round precedent). The repo AGENTS.md "Step 0 bootstrap" was not run — this task's brief was self-contained, per the standing practice recorded in the (h), round-6, round-7, round-8 and date-bomb entries.

## 2026-12-06 — the acoustic master locator: the journal, not the text hash (E15 Gate 4, second toolchain blocker)

- **What blocked.** E15's full still_preflight — the first to reach the lib-2.16 word-sync layer on a real packet (E14's preflight record predates the layer) — reported INCOMPLETE: no WAV matched the sealed alignment's `narration_sha256`. Root cause, proven at the source: `narration_alignment.py` defines `narration_sha256` as the sha256 of the locked narration TEXT file, and the episode seal binds `text_lock` to it; the lib-2.16 locator in `still_preflight` searched the packet's WAVs for that hash. No WAV can ever match a text hash — the layer could not run on any real packet, only on fixtures whose alignment carried a WAV hash in that field.
- **The fix.** The master WAV's sealed identity is the packet's TTS journal: its OK entries bind each take's WAV by hash and its ACCEPTED entry names the sealed take. `acoustic_onsets.accepted_master_sha256` reads it (exactly one accepted master hash, else None — the caller fails closed). Verified against both real journals to hand before the fix was written: E15 (take r2 → 0df223a0…, its master) and E14 (take r12 → 406d86b1…, its master). `still_preflight` derives `--tts-journal` beside the shotlist like `--claims`/`--banned`, locates the master by that hash, and binds `master_sha256` into the record's `acoustic_onsets` block. The layer's polarity is unchanged: no locatable master → INCOMPLETE, never a pass.
- **Standing tests.** `acoustic_onset_negative_tests` gains the locator cases both ways: the accepted take's hash resolves; no ACCEPTED entry, an accepted take without an OK hash, two different accepted hashes, a malformed line, and an empty journal all name no master. The end-to-end proof is E15's real preflight run on episode/e15 (the layer completes against the real master and the real journal).
- **Landing.** On main over 0103227, untagged (the fix-round precedent). The repo AGENTS.md "Step 0 bootstrap" was not run — this task's brief was self-contained, per the standing practice recorded in the (h), round-6, round-7, round-8, date-bomb and designated-mode entries.

## 2026-12-06 — Gate fix round 9: the zoom layer calibrated to the camera's one target, unsatisfiable geometry named as one design verdict, containment scoped to the shot's recorded faces — and the E14 control that contradicts the gate's own fixtures, reported instead of satisfied

The zoom-framing layer (lib-2.21-era machinery) had never run end-to-end over a real packet: E14's production preflight predates it, and E15 is the first packet to reach it. Run standalone over both real shotlists on 83f8594 it FAILed E15's design (32 violations) and FAILed E14's shipped, owner-approved shotlist (30 violations, 13 of them EYE_TARGET) — a gate that fails the shipped good episode is miscalibrated by definition. Every root cause below was established by execution against the real manifests, the real face records and the rendered stills before any code changed; the chain model itself was verified faithful to the renderer and is untouched.

- **(a) Prong (a) bound every engaged face; a camera has one target.** On E14, most EYE_TARGET verdicts sat on the dominant face of statement-backdrop compositions whose rendered stills are good head-and-shoulders framings (E14_12, E14_71: eyes at 0.19–0.22 of frame height — dy measures centre-vs-eye-line, so a lawful backdrop framing reads as a miss), and on secondary faces no camera was aimed at. Fix in `zoom_framing_check.assess_shot`: the target is the ONE face the camera is authored on — the pooled face containing the focal point when exactly one does (E15_05's twin examiners: dominance alone picked the un-aimed twin by 0.00007 of frame height; the focal sits inside the aimed man's box at his eye line), else the dominant engaged DETECTOR face (a larger manual box may not displace the real detector face — the Z2 discipline). Prongs (a)/(a2) bind the target only; dy is still MEASURED and recorded for every judged face. Round-6 protections stand: an engaged face still may not be erased by attestation, and a non-target engaged face leaving the frame is judged by containment, not by the eye-target prong.
- **(b) Algebraic unsatisfiability flooded per-prong violations no authoring could satisfy.** The camera is scale-about-centre + tx (no ty), so at the end state the reachable frame-centre interval is affine in focal_y ∈ [0,1] — its endpoints decide reachability. When the target's eye line sits outside that interval (widened by TOL_DY), the target's verdict is now the SINGLE design verdict `EYE_TARGET_UNREACHABLE`, with `reachable_dy` on the record: the shot is unsatisfiable-as-authored, the author re-treats it, and the layer still FAILs. E15_58 (the brief's control) yields exactly that one verdict, reachable dy [0.68, 1.73] on its real geometry. Three standing fixtures' geometries proved unsatisfiable by the same algebra and their expected letters move to the design verdict — Z-A (off-screen at both states; reachable centre [675, 2925] vs eye 277.5), Z-D assessor + adapter (dy +7.420 stands on the record; focal 0.95 already near the legal extreme) and Z-E part 2 (unsatisfiable by 6 px: the asset's scaled height equals the frame height, so the focal is vertically inert) — while the eye-band rule Z-E exists to prove is re-proven on a satisfiable geometry as R9-Z7, and Z-B's satisfiable eye-out control is untouched.
- **(c) Containment bound incidental faces at 0.5 px — 48× inside the chain's own proven transform-error bound (24 px, `face_overlap.TRANSFORM_ERROR_BOUND_PX`).** Containment now binds the faces the shot's records are about: the adapter passes the face stage's recorded boxes per asset (`recorded_boxes_by_file`, IoU ≥ 0.5 match), and a face binds when it is recorded or is the target. The tolerance is the proven 24 px bound. An unrecorded, non-target detection (a magnification-only find in a crowd or a printed page) is measured and reported on the record as `incidental_findings`, never bound. The EYE_OUT_OF_FRAME point test keeps its own pre-round-9 pixel line (EYE_OUT_TOL_PX = 0.5): the 24 px bound governs a box's overflow, where the model's placement error lives; an eye centre past the edge is not rendered, and the Z-E attack pinned an eye 17 px out as lost. FACE_FULLY_OFF_SCREEN binds the target, or a face the focal point itself sits inside that is off-screen at both states (the subject walked out of its own close-up); a non-target face exiting cleanly under a zoom-in is not a cut.
- **Materiality corollary (the Z3 polarity, completed).** A carrier whose detected faces are all immaterial previously sealed INCOMPLETE forever — the crowd carriers could never be attested clean, because a no_face attestation over a face-bearing asset is refused. `assess_shot` now reports `material_face_present`: a face reaching 0.20 of frame height at either state, or a focal-aimed face reaching the 0.10 containment floor. The adapter's NO_DOMINANT_FACE mapping follows it: material → INCOMPLETE (Z3 unchanged); immaterial-only → OUT_OF_SCOPE with `scope_proven` on the measured maximum, never on an attestation.
- **The E14 control, stated plainly.** The brief's control — E14's shipped shotlist PASSES the calibrated layer end-to-end — conflicts with the gate's own standing evidence and cannot be met without repealing prongs the fixtures forbid repealing: the round-6 fixture MORGAN_CURED pins E14_61's shipped asset geometry (822×590 crop, face share 0.81, end fill 1.15) as a FAIL (END_FACE_FILL + ASSET_FACE_CROP), and E14_72's dy +0.298 was recorded in E14's production as a zoom miss. Weakening the gate to force the control would repeal both. The calibration was therefore landed honestly and E14's residuals itemised: 30 → 20 violations. Seven are design verdicts on backdrop/banknote compositions whose focal is vertically inert (E14_09, _12, _14, _18, _24, _33, _72 — the shipped framings are lawful; the geometry simply cannot centre those eye lines, which is what the design verdict now says in one line instead of a flood); four are satisfiable EYE_TARGET verdicts (E14_27, _30, _68, _71); four are E14_61's fixture-pinned geometry; four are recorded-bystander containment on E14_42/_75. E14's INCOMPLETE count fell 52 → 34 — every remaining one is the no-face attestation class, which E14's sealed packet predates; the packet is not rewritten. E15: 32 → 22 violations over the same 11 FAIL shots, each now an actionable design item for the episode's own fix round.
- **The face-overlap rule over a dense crowd — verified, not weakened.** The rule judges PER FRAME: each statement group's plate occluders are the per-line bboxes at their recorded frame ranges, not a whole-shot envelope. E15_02's start still proves the plate renders at its full recorded bbox from the group's first frame (the full-width frosted plate is visible while only the first words have revealed), so the manifest record is the rendered truth and a covered crowd face is a really covered face. The demand stands; where no face-clean placement exists (E15_02, E15_57), the DESIGN changes in the episode's fix round — the rule does not move.
- **Standing tests.** `root_gates_negative_tests` gains R9-Z1 (target scoping both directions), R9-Z2 (E15_58's real geometry → the single design verdict; a reachable face mis-aimed keeps plain EYE_TARGET), R9-Z3 (the neck-aimed E14_01 input: satisfiable, EYE_TARGET, never the design verdict), R9-Z4 (recorded cut binds at 146 px; the identical incidental cut is reported, not bound; a recorded 12 px cut inside the proven bound is no violation), R9-Z5 (all-immaterial crowd carrier OUT_OF_SCOPE on the measurement; one 0.21 material face keeps INCOMPLETE), R9-Z6 (a non-target face exiting cleanly is not bound; the same face as target binds FACE_FULLY_OFF_SCREEN), R9-Z7 (the eye-band rule on a satisfiable straddle). The full root-gates suite is green; `preflight_negative_tests` fails identically on the pristine tree (the recorded YuNet-provisioning environment class), not a regression.
- **Landing.** On main over 83f8594, untagged (the fix-round precedent); lesson L516. The repo AGENTS.md "Step 0 bootstrap" was not run — this task's brief was self-contained, per the standing practice recorded in the (h), round-6, round-7, round-8, date-bomb, designated-mode and acoustic-locator entries.

## 2026-12-06 — Lean release contract in the record path: advisory verdicts are recorded, not blocking (scene_sample record path + RULES C03/C44)

The شورا lean release contract (recorded in this file and in the coordinator's memory, 2026-12-06) left one mechanical contradiction: the scene_sample seal reads its D6/D15 verdicts from a bound still-preflight record, and the preflight writer stopped at the first advisory-class failure — on E15, the validator's focal-face audit (5 findings: E15_02/06/13/50/57) — so no preflight record existed and the stage record was refused, although every blocking-class layer (claim binding, licence records, ASR/word-sync binding) had passed. This landing makes the record path speak the contract, honestly: no verdict is fabricated, no checker's logic, thresholds or the focal-face audit itself changed.

- **The writer (still_preflight.py).** Three layers are advisory-capable. (a) The validator: a FAIL whose parsed violations are ALL stamped by the focal/face audit ("focal/face audit" / "focal-face audit") — parsed from the FAIL header's own count, cross-checked — is recorded with its real FAIL verdict and the violation strings verbatim as findings, and the run continues; an INCOMPLETE marker anywhere in the output, an unparseable output, or one unstamped violation (a claim, licence or contract failure; the audit's own absence shapes — a malformed focal, a dead map focal, an unreadable image — carry no stamp) stops the run exactly as before. (b) face_overlap and (c) zoom_framing: FAIL and INCOMPLETE verdicts are recorded with their real verdicts and one finding string per recorded violation / incomplete reason, and the run continues. Everything else keeps the stop behaviour: the face stage's NO_LEGAL_PLACEMENT dispositions, FaceDataError (malformed face-layer input is a data error, not a finding), layout, geometry, word-sync, assembly, the window gates, chart plate margin, spec parity, the stills pack, band fit, the EndCard and the audio denylist. The record's `layers` carry the three layers' REAL verdicts; an `advisory` section — `{"contract": "lean-release-contract/2026-12-06", "layers": {name: {"findings": [...]}}}` — is stamped only when an advisory layer actually reported, and sits inside the record's self-hash, so it cannot be appended after the run. A run with no advisory findings writes the record's exact pre-contract shape.
- **The seal (episode_state.py).** One validating predicate, `_advisory_marking`: the section must name the contract, carry a non-empty findings list of non-empty strings, and — for the validator — every finding must carry the focal/face audit's stamp; any other layer is never eligible. The excuse applies only inside the D6 trust path: the receipt-layers loop (validator), the face-era face_overlap verdict leg, the finding legs of `_face_content_errors` (via `advisory_face`; the adjudication-receipt legs stay strict), and the zoom_framing verdict legs of `_d6_rootfix_errors` / `_d6_rootfix_era_errors` (the EndCard verdict is never excused). Two content cross-checks bind the marking to the record's own sections: face findings must number exactly the record's face violations plus its incomplete reasons, and zoom findings on a FAIL must number the record's zoom violations — a marking listing fewer findings than the record carries excuses nothing. Absence is never an advisory pass: a missing verdict stays BLOCKED, an advisory verdict with no valid marking refuses exactly as before, and the excused verdicts are reported — in the seal's notes and as ADVISORY lines from `public_override_notes`, so `check` output names them.
- **The Gate 5 boundary, deliberate.** `_bound_preflight_verdict_errors` (the full_render seal) and `_derived_face_status` are NOT extended: they still derive FAIL from an advisory-marked record. Whether the contract extends to the full render is the Gate 5 step's own decision, taken with the finished film in view — this landing's scope is the scene_sample record the contract was blocked on.
- **The standing rules text (Job 2).** RULES C03's "never loosen checks" clause and C44's closing anti-minimal rationale are replaced by the contract's admission rule: a check may be simplified, demoted or retired only on evidence (its yield ledger — real catches / false fails / minutes on the critical path); a new check enters in shadow and earns blocking only after passing every shipped owner-approved episode plus one real catch; during an episode the toolchain is frozen. The owner's standing order of 2026-11-11 — until 23 December the kit changes only for breakages that block video delivery — is recorded here as SATISFIED AND SUPERSEDED by this contract: the contract is that order generalised (the freeze the order imposed for one period is now the standing per-episode rule, and between episodes the gate layer changes on evidence, not on escapes). No test pinned the old C03/C44 text (verified by search); no code behaviour changed in this job beyond the record path above.
- **Proof (executed).** The validator run on E15's real packet returns exactly the 5 focal findings and the writer's classifier extracts all 5, returns None on a non-focal FAIL and on a FAIL+INCOMPLETE output. Fourteen standing tests (`LeanReleaseContract` in scripts/test_episode_state.py): the predicate's refusals (wrong contract, empty findings, ineligible layer, unstamped validator finding), the content-coverage cross-checks, the root-fix excuse (zoom excused, EndCard never), and the record path itself over a re-derivable fixture — the record succeeds with advisory findings on all three layers while the blocking layers pass, succeeds clean, and refuses on a blocking layer failed (word_sync FAIL), a blocking layer missing, an unmarked face FAIL, and a validator marking carrying a non-focal finding. Full local run: 498 tests OK (scripts.test_episode_state + scripts.test_youtube_upload); root_gates_negative_tests holds.
- **Landing.** On main over d6f77ae, untagged (the fix-round precedent); lesson L517. The repo AGENTS.md "Step 0 bootstrap" was not run — this task's brief was self-contained, per the standing practice recorded in the (h), round-6, round-7, round-8, date-bomb, designated-mode, acoustic-locator and round-9 entries.

## 2026-12-06 — D12 seal judges windows by the builder's contract: the cue-snapped middle may run long (E15 Gate 4, delivery-blocking machinery fix)

- **What blocked.** E15's scene_sample record could not be written (packet amendment A51): the sample builder's own `sample_windows.compute_windows` over E15's sealed cue spans returns windows 0–20 s, 285.8869–314.5959 s (28.71 s), 573.38–593.38 s — the middle is forced long because cue E15_069 runs unbroken 304.9559–314.5959 s and windows must start/end on cue boundaries — while the seal demanded exactly 20 s per excerpt and a flat 60 s total against the builder's 68.71 s samples file. Executed proof before any code changed: `validate_windows` on the builder's own output returned `['excerpt 2 spans 28.71s, not a 20-second sample']`. The builder and the seal disagreed on the builder's own sanctioned output; no episode-content change could satisfy both, so the stage record could not be written and Gate 5 could not start.
- **Why this fix is sanctioned mid-episode.** The owner's standing order (2026-11-11) and the lean release contract (2026-12-06) freeze checker changes during an episode EXCEPT breakages that block video delivery. This is one, with executed proof: the contradiction is in the machinery, not the episode — E15's content satisfies the builder's contract exactly (the manifest's declared windows are compute_windows' output to the digit).
- **The fix (three spots, one principle — validate against the producer's contract, never against nominal constants the producer's algorithm does not guarantee).** (1) `sample_windows.validate_windows`: with cue spans given, a window stands iff it equals compute_windows' recomputation from the same spans — the shape properties are not re-judged on that path (the middle window's length FOLLOWS from the cue snap). Not a weakening: a hand-cut window that disagrees with the recomputation still refuses, and an edge cutting a cue mid-sentence disagrees by construction. The no-spans property path (the pre-manifest era's hand-declared records) is byte-for-byte unchanged. (2) `episode_state._d12_machine_errors`: the expected samples total follows from the record's declared excerpt windows (their sum) instead of the flat 60 s constant, which remains only as the fallback for a record whose excerpts do not parse. (3) The same function's per-excerpt 20-second demand no longer fires on the manifest path, where `_d12_manifest_errors` judges the declared excerpts against the manifest's windows and those against compute_windows; off the manifest path the 20-second rule stands as written. No other checker, threshold or verdict logic changed. docs/STAGE_RULES.md D12's "60 s in total" phrase is corrected to the windows-sum wording.
- **Standing tests.** `test_sample_path.SampleWindows` gains the E15 shape (spans carrying the ~9.6 s unbroken cue straddling the middle window's target end): the builder's output validates; a hand-cut exact-20 s middle refuses; a mid-cue cut refuses. `test_episode_state.D12CompletionManifest` gains the full E15-shaped manifest set (28.71 s middle, 68.71 s file) measuring clean through `stage_rule_errors`. Local suites: test_sample_path 17 OK; D12 classes 16 OK; full test_episode_state 406 OK.
- **Landing.** On main over 6be8802, untagged (the fix-round precedent); lesson L518. The repo AGENTS.md "Step 0 bootstrap" was not run — this task's brief was self-contained, per the standing practice recorded in the (h), round-6, round-7, round-8, date-bomb, designated-mode, acoustic-locator, round-9 and lean-contract entries.

## 2026-12-06 — Lean release contract reaches the render: the B17-1 consumers share one advisory predicate (E15 Gate 5, delivery-blocking machinery fix)

- **What blocked.** E15's Gate 5 smoke failed at render_chunks rc=1 (box 12:08 UTC): "preflight record reports failure and cannot feed a render: layer validator reports FAIL; layer face_overlap reports FAIL; layer zoom_framing reports FAIL … (v2.11 Batch 17, B17-1)". The push had completed (extract ok, npm ci rc=0, verify-inputs rc=0); the full driver never started. The record is E15's real clean-tree preflight record (bound in build/preflight-record.json, sha256 11a6f773…): all blocking layers PASS; the three FAILs are the advisory class, recorded with their real verdicts under the lean contract's `advisory` section. No episode-content change could satisfy the refusal — the episode was correct and the render consumer was reading the record with the pre-contract rule.
- **Why this fix is sanctioned mid-episode.** The owner's standing order (2026-11-11) and the lean release contract (2026-12-06) freeze checker changes during an episode EXCEPT breakages that block video delivery. This is one, with executed proof: the render cannot start, and the seal would refuse the full_render record next (see below). The c7bb683 landing deliberately left this boundary for Gate 5 ("Whether the contract extends to the full render is the Gate 5 step's own decision, taken with the finished film in view"); Gate 5 is here, and the decision is: it extends, on the same predicate, no further.
- **The gap: one rule, two consumers, two answers.** B17-1 is enforced in two places that had drifted apart. (1) render_chunks.preflight_verdict_problems — the render consumer, which refused the E15 smoke. (2) episode_state._bound_preflight_verdict_errors — the seal-side mirror, called from _final_gates_binding_errors (stage_rule_errors) when the run record's final_gates entry binds the preflight the render consumed; it would have refused the full_render seal after the render ran. The c7bb683 predicate itself (_advisory_marking plus the face/zoom covers) lived only in the seal, so the render path could not apply it — and the frozen tools never import the SYSTEM tree (still_preflight.py:560, by design), so the render path could not have imported the seal's copy at all.
- **The fix (one shared predicate, three small consumers).** (1) New TOOLCHAIN/FROZEN_FORMAT_V1/tools/lean_contract.py — pure stdlib, no imports: the contract id, ADVISORY_LAYERS, FOCAL_AUDIT_STAMPS, advisory_marking / face_advisory_covers / zoom_advisory_covers moved verbatim from the seal, plus excused_layers (validator: marking alone; face_overlap/zoom_framing: marking plus findings covering the record's own sections — the exact excuse the seal's D6 legs and public_override_notes apply). (2) render_chunks.preflight_verdict_problems imports it as a sibling (the deliverable_spec/seal_key pattern) and skips the excused layer FAILs; window gates and the receipt exit_status keep their full force. (3) episode_state.py loads it lazily through the same frozen-tools path pattern as the check runner; its _advisory_marking / _face_advisory_covers / _zoom_advisory_covers become thin wrappers (all call sites and tests unchanged), the contract constants are read from the module, and _bound_preflight_verdict_errors excuses exactly the same layers — the seal and the render cannot disagree about the same record again. (4) still_preflight.py was NOT re-pointed: the first version of this fix moved its duplicated LEAN_RELEASE_CONTRACT / FOCAL_AUDIT_STAMPS literals onto the shared module, but that changes still_preflight.py's hash — and the D6 trust check binds the receipt's tool hashes against the files on disk, so the re-pointing would have staled E15's sealed preflight receipt (7324e699…) and BLOCKED the already-recorded scene_sample check (the CI ledger self-check runs episode_state.py check over every recorded stage) and the full_render record (its previous-stage check re-verifies scene_sample). The duplication stays, by design: still_preflight.py is receipt-bound, the shared module is not. No checker logic, threshold, audit or verdict changed; no episode content changed.
- **Proof (executed).** On E15's real record (validator 5 findings, all focal-stamped; face 57 findings = 56 violations + 1 incomplete reason; zoom 17 findings = 17 violations; box copy byte-identical to the packet copy): both consumers return [] — the record feeds a render and seals. Negatives, identical on both consumers: unmarked advisory FAILs list all three layers; a blocking FAIL (geometry) lists only it; short face findings list only face_overlap; an unstamped validator finding lists only validator; a failing window gate / non-complete receipt still refuse. Standing tests: LeanReleaseContract gains 5 (_bound_preflight_verdict_errors: marked advisory [], unmarked refuses, blocking-only listing, short-face coverage, window-gate/receipt); test_v211_batch17_a.py gains b17_1_render, 10 checks (R1–R6b) including the render↔seal agreement on every fixture. Local suites: test_episode_state 411 OK (406 + 5 new); test_v211_batch17_a.py 66/73 — the 7 failures are identical on the pristine 06bcbf0 tree (B17-A1-1/A1-7b/A1-11/A1-11b/A2-5b/A11-6/H5 — pre-existing environment/state class, not a regression; all 10 new checks pass).
- **Landing.** On main over 06bcbf0, untagged (the fix-round precedent); lesson L519. The repo AGENTS.md "Step 0 bootstrap" was not run — this task's brief was self-contained, per the standing practice recorded in the (h), round-6, round-7, round-8, date-bomb, designated-mode, acoustic-locator, round-9, lean-contract and D12 entries.

## 2026-12-06 — Encode floor keeps the native track timescale: the filler re-encode no longer poisons the assembly concat (E15 Gate 5, delivery-blocking machinery fix)

- **What blocked.** E15's Gate 5 full render completed (21 chunks, 3 segments, assembly) but the assembled film failed final_gates (rc=1): video duration 200.26 s against 593.39 s of audio, fps 88.858 against the spec's 30, video frame 6003 off the file's constant frame grid by 132.6 s. The film's frames and audio were both right (frame_count 17801/17801 PASS, loudness −14.74 LUFS PASS, sync worst window lag +0.0000 s, check_render PASS with 0 blocking) — the container's video timeline was collapsed onto the first segment's duration. No episode-content change could satisfy the refusal.
- **Root cause (measured on the render box).** Native chunks carry track timescale 1/90000 (probed on un-floored chunks). SegB and SegC fell below the 8000 kbps encode floor, so their chunks went through `filler_reencode_command`, whose unpinned ffmpeg encode emits timescale 1/15360. The floored segments therefore joined at 1/15360 beside SegA's 1/90000, and the assembly's stream-copy concat (the ffmpeg concat demuxer) over mixed-timescale inputs collapses the later segments' timestamps. Reproduced exactly with the episode's own segments: the plain concat probes 200.24 s; forcing the concat's output track timescale does NOT repair it; rewrapping the two 1/15360 segments to 90000 first and running the same concat probes 593.3667 s over 17801 frames. Uniformity of track timescale is the invariant every concat in the pipeline silently assumes; the floor re-encode was the one producer breaking it.
- **Why this fix is sanctioned mid-episode.** The owner's standing order (2026-11-11) and the lean release contract (2026-12-06) freeze the toolchain during an episode EXCEPT breakages that block video delivery. This is one, with executed proof: the render completes but the deliverable is unwatchable as assembled, and the defect is in the machinery, not the episode.
- **The fix.** `filler_reencode_command` gains `-video_track_timescale 90000`, with the measured comment at the site. No checker, threshold, gate or episode content changed. render_chunks.py is bound nowhere in E15's sealed preflight receipt (the receipt binds still_preflight.py, untouched here), so no recorded stage stales.
- **Standing test.** `v212_item6r_negative_tests` (its encode-floor section already ran the command for the bit-determinism contract) now also probes the re-encode's output: time_base must be 1/90000. The suite is green end-to-end (0 failures).
- **Re-render note.** The floored chunks already on the render box measure above the floor, so a plain re-run's floor pass would skip them and keep the 1/15360 bytes; the box's SegB/SegC chunks, their evidence and the joined segments were deleted, so the fixed pipeline re-renders those chunks and re-encodes them under the pin. SegA (never floored) is reused as rendered.
- **Landing.** On main over 6651d35, untagged (the fix-round precedent); cherry-picked to episode/e15 for the Gate 5 re-render; lesson L520. The repo AGENTS.md "Step 0 bootstrap" was not run — this task's brief was self-contained, per the standing practice recorded in the (h), round-6, round-7, round-8, date-bomb, designated-mode, acoustic-locator, round-9, lean-contract, D12 and B17-1 entries.

## 2026-12-07 — Actions parity, build phase: the ruling recorded, fix ZERO (encode determinism), the packager's audio master + determinism stills, the conformance checker, and the route gaps (three executed audits; no run dispatched)

Commissioned by the owner after E15's delivery opened the between-episodes window ("if it is needed and you judge it right, give a prompt for my agents; do it yourself too"). Three external audits were executed against main 66d1abb — the coordinator's own plus two owner-forwarded, then a third, deepest one (real E12 package end-to-end + 31 checker cases) that CORRECTED the first two on the central fact. This entry records what the build phase landed; the parity re-render itself is a later step and was NOT dispatched in this round.

- **The parity ruling, recorded in-repo (it lived only in the شورا record).** A render route goes live on DECODED-FRAME CONFORMANCE against a same-run box reference with a pinned decoder: every frame compared on PSNR-Y / SSIM-Y / MAD-Y, PLUS a text-region gate (per-box PSNR-Y/SSIM-Y, OCR identity between routes, edge-sharpness ratio ≥0.95×). Bit-identity is REJECTED (an environment property, not a quality property); a bare PSNR floor is REJECTED. Thresholds are calibrated from the distribution over 3 full episodes before go-live. **Tolerance rule (audit 3, fix order item 1):** floors for a run are set from PRIOR measured runs only — calibrating a floor on the run being judged is circular and banned (audit 3's executed proof: the faint-logo film set its own floor at 24.4 dB).
- **The 33.46 dB classification, corrected twice.** The figure in the 2026-12-03 item-3 entry is the all-channel `psnr_avg` minimum, not PSNR-Y; on luma the same good pair measures PSNR-Y min 31.72 dB, avg 40.54 dB, 782 of 5,904 frames below 38 dB. The interim floors (PSNR-Y never below ~36–38 dB) are STRUCK — they fail a known-good film. The first correction's "different encoder builds" is itself WRONG and is corrected at line 2734: audit 3 hash-verified the SAME encoder binary on both routes (Remotion 4.0.534's bundled FFmpeg n7.1 / x264 r3222 — box record, Actions record and npm tarball identical). The divergence is the pinned encode's non-repeatability, next item.
- **Fix ZERO — the encode made deterministic BEFORE any calibration.** The pinned chunk encode (VBR 9M, VBV maxrate 25M / bufsize 31250k, preset medium, via Remotion) is not repeatable under multithreaded x264: the VBV/threaded-lookahead path races. Executed evidence, all on real chunk frames: audit 3 (same binary both routes; same-machine pair min PSNR-Y 42.29 dB; threads 3 vs 6 on real E12 SegA reproduced 33.38–34.78 dB against the smoke's 33.46); this round's own matrix on the downloaded SegA-5400-5903 chunk (run 47103512418's artifact, pulled before its 2026-12-10 expiry) — system ffmpeg 8.1.2: pinned pair DIFFER (sha 0aff341a… vs bac7c789…), threads-1 pair BIT-IDENTICAL (6cc5b51f… twice, size between the two threaded outputs, PSNR 48.13 dB against them), no-VBV pair bit-identical (8c245ed0… twice, +13% bytes), CRF-18 pair bit-identical; production bundled FFmpeg n7.1 (240 frames): pinned pair DIFFER (3ec73770… vs 63a2dd47…), no-VBV pair bit-identical (eb4fe9fa… twice). **The pick: threads=1, VBV kept.** Dropping VBV measured equally deterministic but was rejected — it breaks the spec/producer agreement Batch 16 Q6 binds (spec maxrate 25000 / bufsize 31250 = the producer constants) to fix a threading problem by amputation. Remotion 4.0.534 exposes no encoder-thread option (source-verified in the installed renderer: the only threads flag governs OffthreadVideo decoding), so the pin is enforced by CPU affinity, proven end-to-end through the real CLI on this machine (unrestricted small-comp renders identical; `taskset -c 0` + `--concurrency=1` renders bit-identical, 7fb88a21… twice, and Remotion's concurrency validation itself counts affinity CPUs — `--concurrency=3` under a one-CPU mask refuses). Landed in render_chunks.py: `ENCODE_DETERMINISM = "threads-1"`; every render thread pins itself to one assigned CPU (`pin_render_thread`, called from `run_render`; the band-off wrapper pins + restores); the driver forces `--concurrency=1` for renders (an explicit higher value is overridden, loudly); the jobs default is unchanged. Standing tests in v212_item6r_negative_tests (pin present, VBV pair still carried, pin_render_thread executes to a one-CPU mask) — suite green (54 PASS). Consequence to watch at the parity re-render: single-tab renders are slower per chunk; --jobs is the lever.
- **Fix 1 — the Actions join can now assemble a film.** `package_render_inputs.py` gains `--audio-master F`: the master ships at `gates/audio-master.m4a` (an .m4a source byte-identical; any other source transcoded once to AAC-LC 256k / 48 kHz; the packaged bytes must PROBE as AAC in an M4A-family container or the build refuses — a WAV renamed .m4a refuses). A full package without a master prints a loud segments-only WARNING. The vacuous pass lived ONLY in workflow YAML (both render.yml copies): the verdict step exited 0 with "no final.mp4 in this run" — it now FAILS when a master was packaged but no film exists; the exit-0 path remains only for master-less segments-only runs. Standing suite `packager_audio_master_negative_tests.py` (23 checks, incl. executing the extracted verdict step in four states) — ALL PASS; fix3_packager_negative_tests still ALL PASS (workflow copies byte-identical).
- **Fix 1b — the package carries the determinism stills (audit 3).** A governed preflight record's join runs the determinism spot-check against key stills the Actions package never carried, so E15+ blocked at the join. The packager now resolves the record's probe stills through determinism_check's own relocatable chain (`--stills-dir`, the record's stills_dir, beside the record) and ships them at `gates/stills/<key_still>` beside the packaged record; a missing still or a `key_still_sha256` mismatch refuses at packaging time, not at the join. Covered in the same 23-check suite.
- **Fix 2 — the conformance checker exists.** `tools/film_parity_check.py` (CLI: `python3 tools/film_parity_check.py FILM_A FILM_B [--text-boxes boxes.json] [--full-text-stride S] [--expect-frames N] [--fps F] [--tile-cols 16] [--tile-rows 9] [--out report.json]`; exit 0 measured / 1 refused / 2 environment). Spec, pinned from the audits: alignment by PRESENTATION TIMESTAMP (per-frame PTS probed, normalised by each stream's first PTS — the documented 0.066667 s B-frame offset cannot shift pairing — quantised to the frame grid; both grids must be identical 0..N-1 and durations equal within one frame, else REFUSED; audit 3: index matching on an unverified grid measured 4.75 dB); per-frame PSNR-Y / SSIM-Y / MAD-Y **and PSNR-U / PSNR-V** (chroma — a Y-only read passes gold→green text and a grey film); WINDOWED worst cases (2 / 12 / 150-frame sliding windows — averages alone pass a 2-frame black flash, a 400 ms freeze, 14 one-frame-late frames, one spliced frame, ~180 s of black at episode scale); a 16×9 TILE leg (audit 1's executed counterexample: a removed 24×24 graphic still measured 38.07 dB globally — the tile holding it collapses); a TEXT leg in two parts (declared boxes with per-box PSNR-Y/SSIM-Y, plus `--full-text-stride` full-frame OCR so an undeclared label — audit 3's chart label changed 40→49 — is still compared); an AUDIO leg (presence, per-second RMS difference, FFT waveform cross-correlation for delay/wrong audio — an envelope-correlation first version was replaced after the standing tests proved it cannot tell two carriers apart under one envelope); a PLAN leg (frame count + the duration identity that refuses the L520 timeline-collapse class). OCR is ADVISORY evidence under a stated tolerance rule (two-pass PSM 6+11 consensus over the sibling scanner's token normalisation — letter tokens only, so the $1,000,000 → $1.000.000 raw-text failure class cannot occur; SOLID = conf ≥ 40; tolerated = equal solid sets with symmetric difference ≤ max(1, 5%)); tesseract absent → NOT_RUN, never a fake pass. **No floor is baked in** — the tool reports distributions (min / p0.1 / p1 / median / mean / max + ten worst frames per metric); floors come from prior runs' records per the tolerance rule above. Standing suite `film_parity_negative_tests.py` — ALL PASS (30 checks: identical, encoder-noise, removed-graphic, one-frame-shift, wrong-word, PTS offset + grid hole/duplicate, chroma swap, black flash, audio identical/delayed-300 ms/wrong/missing, undeclared label, three refusals), run with tesseract 5.3.4 present so the OCR legs executed for real.
- **Fix 3 — route gaps in the workflow (both copies, byte-identical).** ffmpeg is PINNED (`ffmpeg=7:6.1.1-3ubuntu5`, the ubuntu-24.04 archive build every measured run used; the fingerprint binds `ffmpeg -version`, and an unpinned install let an archive update between jobs change it — if the archive stops serving the pin, setup fails loudly in every job; no fallback, deliberately). The join job gains `timeout-minutes: 300` (Dec projection ≈3.6 h vs the 6 h platform cap it previously died at silently). Uploads: the always() segments artifact now also carries `out/band-off/*.mp4`, `out/band-off-segments.json` and `out/check_render-outcomes.json` (the hand-off evidence), and the final film uploads on ANY outcome (`if: always()`, `if-no-files-found: ignore`) — this supersedes Batch 15's artifact withholding: the gate is the local verify-and-sign bridge, which consumes the film + record and itself refuses a record whose final gate failed; withholding only stranded the bridge (no signable record could even be attempted from Actions output) and strands the parity checker, which needs the film wherever the run landed. The verdict step still fails the RUN on a missing/non-PASS verdict. The workflow header's stale route paragraph is corrected (Actions is the standing route in the trial phase, owner 2026-12-06).
- **Join work is visible in the run record.** The band-off reference production is now timed and recorded as its own phase (`gates:band-off-references`, with outcome + reference count) instead of hiding inside `gates:check_render`; the encode-floor phases (`encode-floor:<seg>`, which already existed as phases) now carry their `seconds`. (Audit 3's "count as no render phase" was half right: floor phases existed but were untimed; band-off renders had no phase at all.)
- **Remotion version alignment — verified, no code change.** The repo's production pin is already 4.0.546 (TOOLCHAIN/RULES/delivery.md:190-191; goldens.json records the 4.0.534 → 4.0.546 bump as verified output-neutral, 18/18 goldens pixel-identical; the vendored layout-utils and the test fixtures are 4.0.546). The 4.0.534 in the Dec smoke was the E12 PROJECT's era lock, not a toolchain pin; the remaining 4.0.534 package.json files (bootstrap handoff sample, skills examples, tests/probe) render no episodes. The alignment requirement therefore lands on the re-render task: both routes must run the SAME project lock, and re-packaging E12 at the current 4.0.546 host is the aligned choice.
- **Stale docs corrected in the same round.** docs/FROZEN_FORMAT_V1.md's two `--join-only` passages now name `--carry-only` (the flag was deleted in v2.12 item 3; the dated 2026-11-22 live-proof narrative keeps its historical wording); DECISIONS line 2734 carries the inline correction above; docs/CONTROL-PLAN.md:94 (S42) no longer names the boxes the default route; TOOLCHAIN/RULES/delivery.md:39 no longer calls the Actions workflow "optional manual".
- **Named OPEN item for the re-render task (audit 1, blocker 2).** The Dec hardening smoke's record carries 12 known check_render failures; the parity re-render must define its artifact/verdict expectations BEFORE dispatch (the checker in this entry reads film files wherever a run produced them, so this does not block the build — it blocks a careless dispatch). Also still unanswerable locally: whether the dispatch token holds Workflows+Actions scopes today, and a measured full-episode join time (Dec projection ≈3.6 h against the new 300-minute timeout — the re-render will measure it).
- **Calibration status.** SSIM-Y and MAD-Y have never been measured on a real pair; the coming re-render is calibration episode 1 of 3. Nothing in this round sets a floor. The same-run box reference for the re-render must record its x264 header / thread count / Chrome version (audit 3, fix order item 5) — with fix ZERO landed, both routes encode threads-1, so the reference and the Actions film should differ only by route, not by encode noise.
- **Landing.** Branch task/parity-fixes off origin/main 66d1abb; suites: packager_audio_master_negative_tests ALL PASS (23), film_parity_negative_tests ALL PASS (30), v212_item6r_negative_tests green (54 PASS), fix3_packager_negative_tests ALL PASS; CI verified green after landing (recorded in the landing report). The repo AGENTS.md "Step 0 bootstrap" was not run — this task's brief was self-contained, per the standing practice recorded in the (h), round-6, round-7, round-8, date-bomb, designated-mode, acoustic-locator, round-9, lean-contract, D12, B17-1 and L520 entries.
## 2026-12-07 — DocPage camera is layout geometry: the wrapper-div transform is deleted (document shake, owner report)

- **What the owner saw.** In all episodes, when a document scene comes in, the document shakes severely — worst from the right side of the image. He approved E15 as-is the same day and ruled, for the remedy: if fixing it would be patchwork, DELETE the error-causing factor instead of compensating around it («اگر وصله پینه‌ای میخوای برطرف کنی شاید بهتر باشه عامل خطا رو کلا حذف کنی») — no post-render stabilizer, no snap/compensation band-aids. This entry is that ruling's first application.
- **Root cause (measured on the films, sub-pixel phase correlation on document strips, consecutive frames at 30 fps).** DocPage push-in shots on heavily downscaled scans (portrait scans shown at ~0.40x native) render in two alternating resampling states on alternate frames: a ±0.6–1.2 px 15 Hz square-wave oscillation, amplitude growing with distance from the transform origin, present through the whole hold. Worst measured: E15_42, right strip ±1.21 px over frames 70–333 (hold frame-to-frame MAD ~18.9 grey levels on the raw series; ~16% of pixels change by >8 levels every hold frame). Also measured on E15_15/26/38/56 and on E14 (E14_20: ±0.96 px). The smooth component matches the analytic spring prediction exactly — the spring, its baked table and the layout's camera endpoints are excluded. Not the encoder (static holds elsewhere in the same encode are bit-stable) and not the player (measured in decoded frames). The states are per-render-page raster states of the transformed wrapper-div layer: the identical shot rendered at concurrency 1 is bit-stable (hold RMS 0.001 px), and the alternation reproduces locally through the real pipeline at concurrency 2 with the baseline code (E15_42: hold resid RMS 0.625/0.983/1.213 px across left/centre/right strips, matching the film's 0.628/0.979/1.211).
- **Routes measured and rejected (the ruling applied).** (1) The brief's first route — move the transform from the wrapper div onto the Img itself (the PhotoBg pattern): implemented and rendered; the alternation is unchanged (right-strip hold RMS 1.214 px). (2) Pre-scaling the asset to its end-zoom raster width on top of (1): still shaking (0.729/0.987/1.079). (3) Concurrency 1 renders clean but is a compensation, not a removal — and it lives in render settings, not the template. Each of these leaves a transformed layer rasterizing a heavily downscaled scan, so the two states remain possible; per the owner's ruling they are patches around the cause, not its removal.
- **The fix (kit c1c95c7, templates.tsx, DocPage only).** The wrapper-div camera transform is deleted as the DocPage mechanism. The camera is kept as one affine in doc-view coordinates and expressed as LAYOUT geometry: the wrapper is placed and sized by the affine (left/top = doc box + b, width/height = doc box × scale) with its original overflow hidden, and the page image is painted into that box in normal flow — no transformed layer exists anywhere in DocPage, so the two raster states cannot occur. The affine is the same one the layout already computed, so every document point lands where it landed before. The band rides inside the wrapper in doc-view percentages exactly as before; its segment border and the page shadow are scaled explicitly by the camera scale (the deleted transform used to scale them). Caption, credit and plate layers are outside the wrapper and untouched.
- **Proof (executed, real input, real pipeline, concurrency 2).** E15_42 re-rendered with the fix: hold resid RMS left/centre/right 0.001/0.001/0.001 px (baseline 0.625/0.983/1.213), hold MAD 0.081/0.083/0.080 (baseline 4.44/1.07/3.90) — the clean-shot band; the move's smooth component still tracks the spring prediction and the move-phase velocity judder (±24% around the smooth velocity on the baseline) is gone. Appearance: the fixed hold frame lies between the two old states under phase correlation (no systematic shift); the paper spans exactly the affine width (1184 px = 646.88 × 1.83; the old raster states measured 1182) at the identical centre. E15_01 (previously clean push-in) unchanged: hold RMS 0.003, MAD 0.058, matching its film values. E15_18 (pan-v) unchanged in motion (RMS 0.001); its page geometry is identical (paper width 1260 px in both renders, centre within 1 px) — the residual full-frame difference is a constant sub-pixel sampling-phase offset of the texture (~0.9 px), the same class the defect itself produced between its two states. Goldens: the five DocPage goldens regenerated (kit db816c7) — golden_diff vs the previous renders 0.097–9.384% of pixels, diffuse letter-edge resampling (largest-component solidity 0.02–0.53), the highlight band's bounding box identical within 1 px on every golden; all 21 other goldens byte-identical.
- **Standing test.** `tools/docpage_motion_stability_tests.py`: builds a synthetic fine-texture downscaled scan (1603×2141, hairline strokes — a coarse page measured clean even on the broken code, so the fine recipe is load-bearing), renders one 6 s DocPage push-in in the full E15_42 shot configuration (focus, caption plate, long credit, grade stack — each proved necessary for reproduction) at concurrency 2, and fails if the hold alternation exceeds the clean level (dx RMS > 0.05 px or MAD > 0.5), or if the render barely moved. Red/green proof at landing: baseline library RMS 1.2845 px / MAD 33.17 (FAIL, exit 1); fixed library RMS 0.0002 px / MAD 0.002 (PASS, exit 0). Exit 3 (cannot-run) when node/node_modules/cv2/PIL are absent — an environment gap is reported, never converted into a pass.
- **Scope.** E15 itself is NOT re-rendered or re-uploaded: the owner watched it, approved it as-is («تاییده», 2026-12-07) and scheduled it; the fix lands for future episodes. No checker, threshold or gate changed; render_chunks.py and package_render_inputs.py untouched (the concurrent parity-fixes build owns them this round).
- **Landing.** On branch task/docpage-shake-fix over main 66d1abb, rebased onto the parity landing 01e4e1a before merge: fix c1c95c7, golden registration db816c7, this record, and lesson L523 (rebound from L521 — the parity build took L521/L522 in the same window; the append tool's rebind resolved the collision). The repo AGENTS.md "Step 0 bootstrap" was not run — this task's brief was self-contained, per the standing practice recorded in the (h), round-6, round-7, round-8, date-bomb, designated-mode, acoustic-locator, round-9, lean-contract, D12, B17-1 and timescale entries.

## 2026-12-07 — Music rotation: the full bank migrated; the mix takes a per-episode pick from Episode 16 (owner order 2026-12-06)

- **The order.** The owner, 2026-12-06: the Studio asset bank holds his YouTube Audio Library tracks, placed there to be used randomly across videos, but they were never used — do not delete the folder; make the pipeline use it (recorded in the repo census, runtime/repo-census-2026-12-06.md, music correction).
- **Root cause of non-use.** The 2026-12-05 migration brought only `EBB-Density-and-Time.mp3` into `TOOLCHAIN/FROZEN_FORMAT_V1/assets/music/`, and every episode mix build (the per-episode build_mix/build_audio line, E11 to E15) hardcodes that one track, read from the unversioned runtime/e3/bank copy. Episodes 1–15 therefore all shipped with EBB's "Density & Time" — the rotation the bank existed for was unrepresentable in the mix path.
- **The bank completed.** The other eight tracks were fetched from `mojeroshd/Studio` release `studio-channel-asset-bank-v1` (AETHER, CAVERNS, Hostile Planet, LITE-BRITE, Maestro Tlakaelel, Rapid Unscheduled Disassembly, TORSION, Your Suggestions), each verified against the bank's `SHA256SUMS` before landing (8/8 OK, sizes equal to the release listing; in the folder, all nine tracks plus the manifest and terms verify against `SHA256SUMS`). The folder README is rewritten in the same commit; the bank's manifest, SHA256SUMS and terms were already byte-identical in place from the 2026-12-05 migration.
- **The pick.** New tool `TOOLCHAIN/FROZEN_FORMAT_V1/tools/music_bed.py`: the bank's `SHA256SUMS` is the registry and every named track is hash-verified before any pick — a missing or altered track refuses the pick, never a silent drop from the rotation. The draw is `random.Random("music-bed:<episode>")`, seeded by the episode id: the same episode always picks the same track (a fix-round rebuild keeps its music) while episodes draw independently — E16 draws Maestro Tlakaelel, E17 draws AETHER, and E16..E40 cover all nine. The episode mix build records the pick dict in its mix-record.json (`music_pick`, beside the human-readable `bed` line). Levels are untouched: the bed still runs at the approved REL −13.83 dB recipe with loudnorm −14.5 LUFS (limits.json; tools/small_speaker_check.py).
- **Proof (executed).** Standing suite `tools/music_bed_negative_tests.py`: 11/11 PASS (the real bank verifies and equals the manifest's music set; EBB's hash equals the 2026-12-05 migration record; determinism; variance; tamper and missing refusals; the CLI both ways). End-to-end on the real recipe — E15's build_mix with only the bed source swapped to the pick, 90 s synthetic narration: E16 (Maestro) converged on iteration 1 (REL −14.0 dB, LUFS −14.5, TP −1.4); E17 (AETHER; initial gain −16.60 dB, a very different bed level) converged (REL −14.01, LUFS −14.51, TP −1.62); an E16 re-run in a fresh directory produced a bit-identical mastered mix (sha256 3902c0b9…), and each mix-record.json records its pick. Existing audio suites compared against a pristine e8fc208 baseline: identical verdicts (packager_audio_master ALL PASS; the audio_denylist round-6 and two asset_mix expectations fail identically on the baseline in this root environment — pre-existing, not this change).
- **Scope.** E15 is sealed and scheduled; nothing of it was touched. The rotation binds from E16's mix build, which consumes the pick exactly as the scratch proof ran it.
- **Landing.** On main over e8fc208: 3b765a1 (task branch task/music-rotation, pushed, fast-forwarded, deleted local+remote); CI run 47958531584 on 3b765a1 SUCCESS. This record and lesson L524 follow in the records commits. The repo AGENTS.md "Step 0 bootstrap" was not run — this task's brief was self-contained, per the standing practice recorded in the (h), round-6, round-7, round-8, date-bomb, designated-mode, acoustic-locator, round-9, lean-contract, D12, B17-1, L520, parity and DocPage entries.
## 2026-12-08 — Actions parity re-render, calibration episode 1 of 3: E12 rendered on both routes in one window and measured with the conformance checker (distribution recorded; no floor set; NOT bit-identical)

Executed under the build-phase entry above (2026-12-07): the same E12 package rendered on GitHub Actions and on the box in the same run window, then compared with `tools/film_parity_check.py`. Expectations were written into the run record BEFORE dispatch: the parity verdict judges ROUTE AGREEMENT (the checker's legs on the film pair), never the episode's known gate findings; the pair is valid wherever both films exist; no pass/fail floor exists for calibration.

- **One package, both routes.** `render-inputs-e12-parity.zip`, 507,078,034 B, sha256 774f9ee3d60f989592066965d4797da64e6b826a6c8553bedb2c224242f3c8b9, built with the new packager from the sealed E12 packet: audio master at `gates/audio-master.m4a` (E12 mix, packaged sha bc9a758e…), 79 determinism stills at `gates/stills/`, plan SegA 5904 + SegB 6013 + SegC 6012 = 17,929 frames. Published as prerelease `e12-inputs-parity1` on mojeroshd/kit-builder. Both routes ran the SAME project lock: production pin Remotion 4.0.546 with a clean generated lock (zero `"link": true` entries) — the E12 era 4.0.534 lock was not mixed into either route. `--verify-inputs` re-derivation passes.
- **The two locally-unanswerable questions, answered.** (1) The dispatch token holds Workflows + Actions scopes: the dispatch was accepted. (2) Full-episode join time is measured: Actions join job 11:23:11Z → 14:02:38Z (2 h 39 m wall; run-record attribution wall 9,444 s) — far inside the new 300-minute join timeout.
- **Films.** Box: sha256 ebe8ae1b33de7a9248cb6924924d92ef8e94384786e7323e7527d31c12adbc72, 769,126,540 B. Actions: sha256 3154f3af2134db245f4e9ae95832d921a3108b8eba0ab9764064d2801b96e668, 769,041,666 B. **Not bit-identical** — the hashes differ; the sizes differ by 84,874 B (0.011%). Both films were pulled and hash-verified locally; the Actions film was additionally pushed to the box and hash-verified there for the checker runs.
- **Environment evidence (audit 3, fix order item 5).** Both films' first-GOP x264 headers are identical in settings: core 164 r3108 (Remotion's bundled encoder), threads=1, lookahead_threads=1, CBR 10000, VBV 10000/20000 — fix ZERO's threads-1 pin holds in the films themselves on both routes. Box: node v22.23.5, python 3.12.3, ffmpeg 6.1.1-3ubuntu5 (the pinned build), 4 CPUs, project Remotion CLI 4.0.546. Actions join env fingerprint (run record): python 3.13.9, node v24.11.1, ffmpeg 6.1.1-3ubuntu5.
- **Gate outcomes — the episode's findings, NOT parity findings, identical in shape on both routes.** check_render: the same 14 blocking highlight FAILs (E12_20/21/22/23/24/26/27/28/29/30/31/38/40/60; oracle numbers near-identical — E12_40's painted bounds differ by 1 px between routes, a direct trace of the small pixel divergence). final_gates: frame_count / av_parity / silence / black / loudness / media / sync_offset PASS, flash=FAIL, on both routes. determinism spot-check FAIL on both routes (box record: 79 compared, 76 matched, 3 failed). join_proof: every leg PASS (packet-identity / seams / chunk-contract / parameter-sets / container per segment; assembly bake + container PASS over 17,929 packets); encode_floor PASS (3 segments needed the filler re-encode). The Dec smoke's known-failure class is confirmed as the same appearance class, now 14 at full-episode scope; per the pre-dispatch framing it does not contaminate the parity verdict.
- **The Actions join job's FAILURE is a gate-outcome failure — not quota, not a join error (established from the job's own log, 2026-12-08, after the owner reported the account quota exhausted).** Join job 146596136366 logs zero mentions of quota / billing / payment / spending; its only `##[error]` is the generic exit-code-1 annotation at 14:01:51Z, printed after the completed gate verdicts (check_render outcomes line at 12:39:11Z; final_gates checks line and FAIL outcome at 14:01:51Z); steps 17/18/20/21 then SUCCEEDED, including both artifact uploads — the film, outcomes, band-off references and run record all arrived on the failure path, as the build phase designed. Minutes exhaustion stops jobs from starting; it does not make a running driver print completed verdicts and exit 1 one minute before its successful uploads. No re-run was dispatched: the pipeline is deterministic, a re-run reproduces the same rc=1, and parity needs nothing from it. (CI was observed healthy again the same night — SUCCESS at 00:58 UTC — consistent with a billing-cycle roll; it changes nothing above.)
- **The checker distribution (two full runs on the box; the pixel legs reproduce exactly across runs).** Alignment: PTS grids verified identical (0..N−1), durations equal within one frame, 17,929 frames paired. **Identical frames: 8,920 of 17,929 (49.7%).** PSNR-Y (n=9,009 non-identical frames): min 34.50, p0.1 35.09, p1 35.55, median 43.56, mean 44.45, max 93.30 dB. SSIM-Y: min 0.9232, p0.1 0.9265, p1 0.9308, median 0.99975, mean 0.98902, max 1.0. MAD-Y: median 0.0372, mean 0.6314, max 3.2894. PSNR-U: min 50.06, p1 50.42, median 57.23, mean 58.84 dB. PSNR-V: min 48.42, p1 48.65, median 59.04, mean 60.45 dB. Windows: worst 2-frame @2036 (mean MAD-Y 3.257, PSNR-Y 34.98 dB), worst 12-frame @2027 (3.185 / 35.14), worst 150-frame @1980 (2.880 / 35.92) — the largest divergence is one passage, frames ~1980–2036 (≈66–68 s). Tiles (16×9): worst-tile MAD-Y median 0.141, mean 0.952, max 7.926 at frames 5414–5419 (≈180 s); worst-tile PSNR-Y min 26.69, p1 31.23, median 40.59 dB. The divergence is concentrated in specific passages and tiles, not spread as uniform noise.
- **Text leg.** Declared boxes (59, derived from the sealed E12 manifest): pixel leg — 26 boxes pixel-identical; worst box PSNR-Y 40.65 dB; SSIM-Y min 0.9884, median 0.9986; MAD-Y max 1.449. OCR leg — 58 of 59 identical; the single "different" (E12_57:value-label) is a tesseract confidence artefact, proven against its own pixel leg (PSNR-Y 51.63 dB, SSIM-Y 0.9984): one route's crop read the words cleanly (confidence 95+) while the other's garbled the same words at confidence 53–70. Full-frame OCR (60 frames at 10 s stride): 33 identical / 27 "different" — instrument noise, not text divergence: on the dense-document frames the differing tokens are low-confidence garble on BOTH sides (mean confidence ≈30, symmetric differences of hundreds to thousands of pseudo-words); on the cleanest sampled frame both sides read 146 words at confidence ≈95 with a 4-word symmetric difference of single-letter flips. At document density this leg cannot resolve text identity; the declared-box leg is the operative text instrument. The parity ruling's edge-sharpness ratio was not separately measured — the checker as built carries per-box PSNR-Y/SSIM-Y instead; noted as a spec-vs-tool gap for the calibration series, not silently substituted.
- **Audio leg: sample-equivalent.** Both films 597.653375 s, length difference 0.0 s, RMS identical, per-second RMS absolute difference 0.0 at every percentile over 597 s, zero-lag correlation 1.0000001, delay 0.0 ms.
- **Checker instrument findings (calibration data about the tool; NO tool was changed — the between-episodes backlog takes them).** (1) The text leg keeps ONE box per frame (`wanted` keyed by frame): boxes sharing a frame are silently dropped and then refused with the misleading text "frames beyond the decoded count" (run 1 refused on exactly this; the input-side cure — staggering paired boxes +2/+4 frames — is measurement-equivalent and was applied). (2) The box bundle's flattened `tools/` layout breaks `unexpected_text_scan.py`'s `parents[2]/SYSTEM/scripts/python` bootstrap: both OCR legs ran NOT_RUN until `csv_io.py` was staged at the computed path on the box (sha256 f97181d1…, identical to the repo file; environment-only cure). The bundle should mirror the TOOLCHAIN/ tree. (3) The full-frame OCR leg's verdicts at document density are tesseract-noise-dominated (above). (4) A checker run does not survive this VM's session replacements (a local run was SIGTERM'd at 64 minutes with no report — the tool writes only at the end); calibration runs belong on the box, where runs 2 and 3 executed (each ≈3.5 h).
- **Calibration-1 verdict.** The routes are **not bit-identical**, and that is stated plainly. The encode is no longer the divergence source: fix ZERO holds in both films' own headers, and the build phase's same-machine evidence showed threads-1 pairs bit-identical — so the remaining divergence enters BEFORE the encoder, in the rendered pixels, and it is small and concentrated: half the frames bit-identical, the rest at PSNR-Y median 43.56 dB with a worst passage at 34.50 dB, text regions ≥40.65 dB with OCR identity 58/59 plus one proven artefact, audio sample-equivalent. On this episode the routes AGREE at every level the parity ruling judges — decoded-frame conformance, text regions, audio — while not being bit-interchangeable. **No floor is set**: this is calibration episode 1 of 3, and floors come from the distribution across all three, never from the run being judged. Episodes 2 and 3 are still required before any go-live decision. For the record, the Dec smoke's 33.46 dB was an all-channel minimum on a partial scope; this run's PSNR-Y minimum is 34.50 dB over a full episode — recorded as data, not compared as a verdict.
- **Landing.** This entry on main over e8fc208, untagged. Run record, both checker reports, the join job log and the extracted Actions records live under `~/workspace/studio-work/runtime/actions-parity-2026-12-07/rerun/` (RUN-RECORD.md; parity-report.json — run 2; parity-report-full.json — run 3 with OCR legs; join-job.log; actions-records/). Actions run 47808164404; join job 146596136366; artifacts final-film 16068126606, rendered-segments 16067588099. The repo AGENTS.md "Step 0 bootstrap" was not run — this task's brief was self-contained, per the standing practice recorded in the (h), round-6, round-7, round-8, date-bomb, designated-mode, acoustic-locator, round-9, lean-contract, D12, B17-1, timescale and parity-build entries.

## 2026-12-08 — Lean release contract migration, Step 0: the check inventory settled by direct counting (93 distinct production checks, 74 blocking), the register's errors corrected on the record, plain hash manifests for the closed packets, and E13's closure located — its closed-list append blocked, with proof, on the packet not being on main

Step 0 of the adopted lean-contract migration (the design round of 2026-12-08: six category results replace layer-level release decisions; era keys and the seal/anti-tamper layer are deleted between episodes; closed packets stay hash-only). Step 0 is inventory and legacy boundary only: it settles the counts the migration will be built on, by direct counting and reading of the code — not by vote among the designs — and it changes no gate, tool or threshold. The register (built at 08ec3d09) was counted against main 9461d356: main had moved exactly one records commit past the register's head, and every counted file's size and line count matches what the register recorded at 08ec3d0 (validate_shotlist.py 6,119 lines; episode_state.py 9,361 lines; youtube_upload.py 104,059 bytes), so the move affects no count. The full inventory and yield baseline live under `~/workspace/studio-work/runtime/check-simplification-design-2026-12-08/step0/` (inventory.md; yield-ledger-baseline.md; closed-packets-status.md; hash-manifests/).

- **The total: 93 distinct production checks (74 blocking).** By the register's own counting rule (each named check once, at its home table; an enforcement point that re-judges the same check is not double-counted): 74 blocking, 9 advisory, 1 shadow-in-effect (film_parity_check), 1 measurement-only (asset_mix; its cap is D15), 8 with no production consumer. The register's 91 omitted two currently-binding machine checks. **V1** (voice synthesis take count): STAGE_RULES.md V1 carries the [machine] tag; episode_state.py holds `MACHINE_RULES = {'voice': ('V1',)}` with its effective-date/episode keys, reads `checks.synthesis_requests`, and front_audio.py enforces the same cap through `synthesis_ceiling(root)`. **F9** (join determinism spot-check): render_chunks.py's determinism governance (`DETERMINISM_BLOCKING_FROM = "2026-12-06"`, `DETERMINISM_BLOCKING_FROM_EPISODE = 15`) runs the spot-check at the join; STAGE_RULES.md F9 carries the [machine] tag; it is not one of final_gates' 8 (different home file). The 74 blocking decompose as: 15 still-preflight layers, 33 validator internal checks, 11 check_render sections, 8 final_gates gates, 7 stage-only machine rules (D12, D15, D16, F7, F8, V1, F9).
- **The register's other errors, settled the same way.** STAGE_RULES.md carries **44 [attestation] rules and 10 [machine] rules** (54 rule lines counted directly) — the register's 37/8 omitted P1–P7 from the attestation sum and D13/D14 from the machine sum. The seal-machinery table (register §7) has **19 rows**, not the 15 its own summary claims. docs/exceptions-register.json holds **exactly W1–W4** at this head (W1–W3: X2 on e1-1929/e6-wildcat text_lock; W4: D15 on e11-morgan-belmont scene_sample), all four on already-closed episodes; the register §1's "W1–W7+" is wrong. final_gates.py pins **4 top-level threshold constants** (AV_PARITY_MAX_ABS_S, LOUDNESS_MIN_LUFS, LOUDNESS_MAX_LUFS, TRUE_PEAK_MAX_DBTP) and **8 SYNC_\* constants** serving the non-default sync_offset gate — not the register's "three code-pinned constants", and not the designs' "4 + 7" either. Test-suite files count 242 at this head (the register said 239 at 08ec3d0; the delta is consistent with test files added between the two heads and is recorded, not traced).
- **catalogue_check DOES have a production consumer — register §2.7 is corrected.** Verified directly in youtube_upload.py at 9461d356: `_catalogue_check_module()` loads the frozen catalogue_check module, `CATALOGUE_MANDATORY_FROM_EPISODE = 15`, and the catalogue step runs it on the set-visibility route. Its audit half (published list vs uploads) still has no recorded firing, and the state-machine half is also consumed by the seal and endcard_check; it stays in the no-consumer class only in the register's narrow sense (no check verdict is consumed). The "no consumer" wording must not be carried into Step 1: any era-key deletion must rewire this publication consumer, not just delete the constant.
- **Validator: 33 main checks + the 7 focal/face family (40 named).** The "32" figure in one design is not sustained — no 32-row enumeration was ever produced, and register §2.3's main table counts directly to 33.
- **The focal/face split is per finding, not per check name.** lean_contract.py's `advisory_marking()` excuses a validator FAIL only when EVERY finding in the record's marking carries the `focal/face audit` / `focal-face audit` stamp; one unstamped finding leaves the whole validator FAIL blocking. Read against validate_shotlist.py's actual violation messages: **stamped throughout** — face-in-frame's geometric finding and focal–face proximity (advisory-eligible). **Split by site** — face-box shape: the malformed-pool-box finding inside `check_focal_face` IS stamped, the invalid-box finding at the mandate site is NOT. **Unstamped, stay blocking** — focal range shape (malformed `props.focal`), MapShot focal-is-dead-data, the scoped face-box mandate, the contract focal-required rule, and the unreadable-asset-image finding inside the face-in-frame function. The register §10's blanket "7 advisory" is therefore wrong, as is design 9's "2 core / 5 advisory"; design 7's structural list is confirmed and refined. Recorded wording gap: the lean_contract docstring's own summary does not mention that the malformed-face-box finding inside `check_focal_face` carries the stamp.
- **Examined and NOT added (no 94th check).** gemini_qc.py is a tool, not a distinct gate: its stage rule P5 is [attestation] (counted in the 44), and in episode_state.py "gemini" appears only as the cold-review route name inside the F7/D13 review records — no machine consumption of a gemini_qc verdict exists; its real E15 catch is recorded in the yield ledger under final-film viewing. D6's computation is the window-gates text_hold sub-gate (counted inside the window-gates layer; the seal reading the preflight's result is an enforcement point). Acoustic onsets are part of the word-sync layer, not a separate layer.
- **One convention left open, explicitly.** D13/D14 are [machine] rules that at this head bind only historical window entries (scene_sample entries dated [2026-11-22, 2026-12-06) and [2026-11-24, 2026-12-06)); for current entries they are REMOVED. The 93 total excludes them. A convention that counts era-window-only rules as distinct checks gives 95. This is a definition choice for Step 1 to adopt explicitly, not a counting error either way.
- **The yield baseline does not authorise any demotion on its own.** The baseline was built from the register's fired-evidence only, keeping production catches, retrospective catches, false positives and machinery-gap INCOMPLETEs apart ("no firing found" is not proof a check ran). It contains **no critical-path minutes at all**, and five-episode exposure is established for only some checks. Under the adopted condition — no demotion, merge or retirement lands until its yield ledger (real catches / false fails / minutes, actual exposures) is complete — **nothing is demoted, merged or retired on this baseline alone**.
- **Closed packets: plain hash manifests generated, zero mismatches.** For each of the 9 listed packets, and for E13 (below): the state record's self-seal was recomputed with the seal's own canonicalisation read from episode_state.py (`_seal`: record minus `state_sha256`, canonical JSON, SHA-256) and every recorded stage artifact's SHA-256 compared against the bytes at the pinned commit. Result: **10/10 self-seals recompute; 61 in-repo artifacts byte-verified; 0 mismatches**; 3 artifacts are recorded-only (E1's and E6's films/samples live as mojeroshd/Studio release assets, not in this repo; their recorded hashes are carried into the manifests verbatim and marked). The manifests live in the Step 0 folder (`step0/hash-manifests/`). The episode_state.py CLI itself was not run end-to-end (it expects the full working-tree layout); the recomputation executed is the verifier's core operation, not a re-judgement of any packet against today's gate code.
- **E13: closure located; the closed-list append is BLOCKED in this landing, with executed proof.** E13 (EO 6102; video C-9568b9wqU; published 2026-12-05) closed on the archive pattern: its publication record sits on episode/e13 @ 99af30ce07ebdf85a9b461edc71100cbb0315ff0 (`docs/ledger/task/e13-eo-6102/publication-record.md`; owner viewing + approval 2026-12-03; captions 75/75; scheduling executed by hand under the Gate 5 coordinator ruling because the sealed route could not run — the record holds 5 stage entries and no full_render/final_package entry, the box run record being unsigned, the same limitation as E11/E12/E15). A hash manifest was generated from its branch record (self-seal recomputes; all 5 recorded artifacts byte-verified). But the packet is **not on main**: main's `docs/ledger/task/` holds no e13-eo-6102 record. Appending its path to docs/ledger/closed-packets.json on main was tested in a scratch tree and **breaks two standing tests**: `ClosedPacketsHashOnly.test_closed_list_names_real_records` (every listed path must be a real record in this tree — assertion fails on the E13 path) and `test_every_closed_packet_verifies_hash_only` (errors: "Episode state record missing or unsafe"). The temporary append was reverted; nothing was landed in that state. Per the closed list's own comment ("append its record path here in the same change that records the closure") and the Step 0 status record, the append lands as a **Step 1 action, in the same change that brings E13's closure record onto main**. No E13 packet file was modified and nothing was re-sealed.
- **E14 and E15 are not closable yet.** E14 (video Mps-0B6Wbnc) publishes 2026-12-08 16:00 ET and E15 (video 8rJ3FRsYJVE) on 2026-12-10 16:00 ET; both packets live on their episode branches. No manifests were generated for them: they are open packets, and generating "closed" manifests now would misstate their status.
- **Scope.** Records only: this entry and no other file. No gate or tool code changed, no threshold moved, nothing deleted, no packet touched.
- **Landing.** On main over 9461d356, untagged (task branch task/step0-records, pushed, fast-forwarded, deleted local+remote). The repo AGENTS.md "Step 0 bootstrap" was not run — this task's brief was self-contained, per the standing practice recorded in the (h), round-6, round-7, round-8, date-bomb, designated-mode, acoustic-locator, round-9, lean-contract, D12, B17-1, timescale, parity-build and parity-calibration entries.

## 2026-12-08 — Lean release contract migration, Step 1 (first action): E13's closure record brought onto main and E13 appended to the closed-packets list, in the same change

Step 0 (entry above) recorded the append as blocked, with executed proof: the closed list names bare record paths and the standing tests require every listed path to be a real record in main's tree, while E13's record lived only on episode/e13. This change performs exactly the unblock Step 0 recorded — the closure record comes onto main and its path is appended to docs/ledger/closed-packets.json in the same change, per the list's own comment ("append its record path here in the same change that records the closure"). Nothing else changes: no gate or tool code, no threshold, no deletion, and no E13 record file is modified or re-sealed — the brought-over files are byte-identical copies of the branch blobs.

- **What was brought over: exactly the six files the hash-only verification reads.** For a closed packet, verify_stage's verdict is carried by its hash family only (stage_check_errors is empty for closed records by the carve-out; the chain, date and receipt-chain checks are in-record computations): load()'s self-seal over the record, the stage's own artifact, and _all_artifacts_errors over every recorded stage artifact. E13's record holds five stages, so the complete set is: docs/ledger/task/e13-eo-6102/episode-state.json (the record), research-brief.md (topic), comparison.md (comparison), narration.md (text_lock), voice.md (voice), build/scene-sample-record.json (scene_sample). Sub-bindings the record also names (text_lock evidence files, voice checks, preflight record, review triage files) are not read by the closed-packet hash family and were not brought over; they remain on episode/e13.
- **Byte-identity, proven two ways.** Each brought-over file's git blob id equals its blob id at episode/e13 @ 99af30ce07ebdf85a9b461edc71100cbb0315ff0 (episode-state.json 74e93384…, comparison.md 25941686…, build/scene-sample-record.json 6b34b4eb…, narration.md 9f33e9fa…, research-brief.md 53017e84…, voice.md 93771148…), and each file's SHA-256 equals the Step 0 manifest (step0/hash-manifests/e13-eo-6102.sha256) exactly — the record itself c35092c7521615d392a61530da9ca6f9bf54269c9d9742866f414799e3e3944e.
- **The closed list.** One path appended — docs/ledger/task/e13-eo-6102/episode-state.json — in the file's existing single-line format, after e12-jekyll-island. The list now names 10 packets. E13's closure facts are unchanged from Step 0: published 2026-12-05 (video C-9568b9wqU), closed on the archive pattern, its full closure record (publication-record.md and the rest of the packet) remains on episode/e13.
- **Proof (executed locally).** ClosedPacketsHashOnly: 6/6 pass on the landed tree — including test_closed_list_names_real_records over all 10 listed paths and test_every_closed_packet_verifies_hash_only for every stage of all 10 packets. The full scripts.test_episode_state suite: 411/411 pass. CI verification is pending, stated plainly: at landing time the GitHub account was refusing all runs at start (zero steps executed, no logs) — an account-level state recorded in the parity entry above, not a test result; the local suite results above are the proof of record until CI accepts runs again.
- **Scope.** Records only: the six brought-over files, the one-line closed-list append, and this entry. The E13 branch is untouched; no packet was re-judged against today's gate code (the hash-only verdict never consults it — that is the carve-out's standing test).
- **Landing.** On main over 053ab721, untagged (task branch task/e13-closure-on-main, pushed, fast-forwarded, deleted local+remote). The repo AGENTS.md "Step 0 bootstrap" was not run — this task's brief was self-contained, per the standing practice recorded in the (h), round-6, round-7, round-8, date-bomb, designated-mode, acoustic-locator, round-9, lean-contract, D12, B17-1, timescale, parity-build, parity-calibration and Step 0 entries.

## 2026-12-08 — Registry fix round: catalogue_check's force was misrecorded in the Step 0 inventory and the Stage 1 registry — corrected (counts 75/81), deciding-member NOT_APPLICABLE semantics, and the documented error type

Four external audits of the Stage 1 registry landing (main 897bc08) were run against the pinned commit; three could execute, one read only. They converged on one real misclassification and three small defects, and every item below was verified from the code by the coordinator before the fix was written. This is a between-episodes machinery correction: nothing consumes CHECK_REGISTRY or category_report yet, so no episode behaviour changes.

- **The real defect: catalogue_check blocks today, and was recorded as not blocking.** The Step 0 inventory (entry above) corrected the register's "no consumer" wording but kept the narrow claim that "no check verdict is consumed", and the Stage 1 registry entry carried that claim into `blocks_today: False`. It is wrong. Read at 897bc08 in `TOOLCHAIN/SYSTEM/scripts/python/youtube_upload.py`: `_catalogue_step` sets `verdict["ok"] = bool(verdict.get("appended")) and verdict["comparison"]["ok"]`, where the comparison is `cc.compare_catalogue(...)` — catalogue_check's own verdict — and `cmd_set_visibility` raises `UploadError` ("publication is blocked before any visibility change") when that verdict is not ok, before the `update_video_status` call. The step is mandatory from episode 15 (`CATALOGUE_MANDATORY_FROM_EPISODE = 15`) on the set-visibility route. The registry entry now records `blocks_today: True` with a note stating exactly this, and catalogue_check leaves the "no production consumer of their verdict" group (seven tools remain in it; the id and its position are unchanged). The Step 0 inventory's settled counts are therefore corrected: **75 blocking outside the focal/face family, 81 per-entry `blocks_today=True` in total** (was 74/80). The 93 total is unchanged.
- **Deciding-member NOT_APPLICABLE.** `category_report` let a core/subordinate member marked NOT_APPLICABLE count toward a category PASS (proven on the landed code: F7 NOT_APPLICABLE with everything else PASS gave final_viewing PASS). A deciding fact cannot be "not applicable": for core/subordinate members, NOT_APPLICABLE now makes the category INCOMPLETE. Advisory/shadow handling is unchanged; the docstring wording that promised PASS on "PASS / NOT_APPLICABLE" was corrected with the code.
- **Error type.** An unhashable verdict (e.g. a list, as a hand-built record can carry) raised a bare TypeError from the frozenset membership test, where the docstring promises ValueError. Ids and verdicts are now type-checked as strings before lookup and raise ValueError otherwise.
- **Test-side corrections.** The registry suite's MACHINE_RULES extraction regex (`\{(.*?)\n\}`) over-matched into ATTESTATION_RULES — the literal closes on its last entry's line, so there is no standalone closing brace to stop at; the extraction is now bounded between the `MACHINE_RULES = {` and `ATTESTATION_RULES` markers. Two guards were added: every one of the six categories has at least one deciding (core/subordinate) member, so a vacuous PASS stays unreachable; and a mechanical text probe of youtube_upload.py (in the suite's existing style) derives catalogue_check's force from the code — the `_catalogue_step` composition and the not-ok raise before the visibility change — so the corrected entry cannot silently drift back.
- **Proof.** Red first: with the new/adjusted expectations in place against the unfixed module, the registry suite failed exactly 6 expectations (the two counts, catalogue_check in the blocking set, the two NOT_APPLICABLE expectations, the unhashable-verdict ValueError). After the module fix: **50/50 expectations PASS** (the 39 Stage 1 expectations as updated + 11 new). The pre-existing suites that touch this module are unchanged: LeanReleaseContract + ClosedPacketsHashOnly, 26/26 OK, the same verdicts as before the fix. The lean_contract.py diff touches only the appended registry/report region (first hunk at line 180); the original 153 lines are byte-identical.
- **Scope.** Exactly the four audit items: `TOOLCHAIN/FROZEN_FORMAT_V1/tools/lean_contract.py`, its registry test file, and this entry. No other file's behaviour changed; no threshold moved; nothing deleted; no packet touched.
- **Landing.** On main over 897bc08, untagged (task branch task/registry-fix-round, pushed, fast-forwarded, deleted local+remote). The repo AGENTS.md "Step 0 bootstrap" was not run — this task's brief was self-contained, per the standing practice recorded in the Step 0 and Step 1 (first action) entries above.

## 2026-12-08 — Registry fix round 2: the focal/face stamp escape closed in the original lean-contract predicate, the recount completed (93 was incomplete — A4 + three preflight runner guards; 97 entries, 79/85 blocking), the report CLI refuses duplicated ids, and the registry suite is wired into CI

A further external audit of the Stage 1 registry landing (main 897bc08, executed in /tmp copies) found one pre-existing escape in the ORIGINAL lean-contract code, two registry-completeness defects and a CLI hole; the coordinator's verification agent then executed each claim against the pinned commit before any fix was written (one audit claim — that the advisory layers stop on findings — was REFUTED by the same verification: the three cited still_preflight stop sites fire on malformed input or an unsound PASS, never on a finding). This round fixes exactly the four verified items. Unlike fix round 1, item 1 changes the pre-Stage-1 region of lean_contract.py — the original predicate itself — and that is called out here and in the commit, as the brief required.

- **Item 1 — the stamp escape (the serious one; pre-existing production code).** `advisory_marking` excused a validator FAIL when every finding CONTAINED any of `FOCAL_AUDIT_STAMPS` as a plain substring. Executed reproduction on the landed code: the blocking finding `shot E99_01: asset file gone (focal/face audit).jpg missing from pool — blocking` WAS excused (`excused_layers` returned `['validator']`) — the stamp smuggled inside a filename defeated the gate, at every consumer of the one predicate (the seal and the render path both delegate to it). Root fix: the match is anchored to the audit's EMISSION SHAPE. Enumeration of every stamped emitter in the toolchain finds exactly one — `validate_shotlist.py`'s `check_focal_face` — and all four of its formats END the finding with a parenthesised group opening with the stamp: `(focal/face audit)`, `(focal/face audit, root-fix build)`, `(focal/face audit, root-fix build; the E1 Fisher class)`, `(focal-face audit, post-E8 fix build; the E8_11 class)`. `FOCAL_AUDIT_STAMP_RE` accepts exactly that shape and nothing else; the stamp inside a filename, in prose, or mid-finding no longer marks a finding. Proofs: (a) the smuggled reproduction no longer excuses (`excused_layers` → `[]`); (b) all four genuine formats, quoted from the emission sites, still excuse — standing cases in the registry suite's new test_stamp_matching; (c) on the REAL E15 preflight record (episode/e15 packet, build/preflight-record.json) the excused set is IDENTICAL before and after the fix: `['validator', 'face_overlap', 'zoom_framing']`; (d) LeanReleaseContract stays green (26/26 with ClosedPacketsHashOnly). Recorded residual, out of this round's scope: still_preflight.py's writer-side `_focal_advisory_findings` keeps its own substring copy — it can only write a marking the tightened predicate then refuses at the seal/render consumers, so no excuse path runs through it.
- **Item 2 — the settled 93 was incomplete; the registry now holds 97.** (a) **A4 proof_narration** is machine-enforced and appeared in NO count: `episode_state.py`'s `_proof_errors` (via `_stage_check_proof`, in the shared stage check set) runs `tools/proof_narration.py` — US spelling, doubled words, grammar-slip classes — on the bound narration at text_lock record AND verify, era-gated by `PROOF_FROM` (the library 2.9 release date; earlier entries verify exactly as before); violations block. It has no STAGE_RULES.md line and is not in ATTESTATION_RULES — episode_state itself calls it "Rule A4's mechanical half (v2.9, item 17)". New entry `stage.a4_proof_narration`, blocks_today=True, category=None BY DECISION, with the reasoning in its note: the six categories judge claims against sources, licences, framing, speech-to-text sync, the render and the final viewing; the proof judges none of those — it judges the locked narration text's own spelling and grammar, consulting no source and no audio — so forcing it into claim_binding or word_sync would misrecord what it checks; the assignment is flagged for the authority stage. (b) **The three preflight runner guards**, unlisted until now: missing `--narration`, missing `--alignment`, and an empty shotlist (still_preflight.py, the v2.11 Class M1 / v2.12 item 9 block before the ASR binding) each abort the run with PREFLIGHT INCOMPLETE / exit 3 BEFORE any layer runs and write no record. They enter as `preflight.missing_narration`, `preflight.missing_alignment`, `preflight.empty_shotlist` — role precondition, category None, blocks_today=True. They are not layers: the registry suite's mechanical layer extraction stays scoped to the record's layers dict, as before. **Recount, computed from the registry itself: 97 entries; 79 blocks_today=True outside the focal/face family; 85 per-entry in total** (was 93 / 75 / 81 after fix round 1).
- **Item 3 — the report CLI erased a FAIL behind a duplicate.** `_report_cli` did a plain `json.load`; a duplicated id kept its last value (executed on the landed code: a record with core `preflight.word_sync` FAIL followed by PASS exited 0). The CLI now parses with an `object_pairs_hook` that raises ValueError on any duplicate key, and the CLI refuses such a record with exit 2 and the reason on stderr. A standing CLI case in the registry suite covers it.
- **Item 4 — the registry suite ran nowhere.** Verified before the fix: ci.yml's gate-suites steps, the pre-push hook and `run.py test`'s boundary file all lack `lean_contract_registry_tests.py`, so the green CI run on the Stage 1 landing could not have executed it. The gate-suites job now carries an explicit step, `Lean-contract registry suite`, in the neighbouring steps' style; this landing's CI verification (below) confirms the step EXECUTED, not merely that the run is green.
- **Proof.** Red first: the updated registry suite against the unfixed module failed exactly 11 expectations (the 97-entry coverage and the 79/85 counts, A4 and the guards in the blocking set, the CLI duplicate case, and the four stamp-escape cases); the coordinator-side reproductions for items 1 and 3 were also executed directly on the landed code before the fix. After the fix: **registry suite 62/62 expectations PASS**; LeanReleaseContract + ClosedPacketsHashOnly 26/26 OK; the full CI unit suites (scripts.test_episode_state + scripts.test_youtube_upload) 505/505 OK; the frozen-tools suites over the render/preflight advisory path (gate_outcomes_class_negative_tests, preflight_negative_tests, render_pipeline_negative_tests, gate5_speed_tests, v212_item6r_negative_tests) all PASS. The lean_contract.py diff outside the registry region is exactly item 1's predicate change and item 3's CLI change — the first 153 lines are no longer byte-identical to the Stage 1 parent, BY DESIGN, and only there.
- **Scope.** Exactly the four items: `TOOLCHAIN/FROZEN_FORMAT_V1/tools/lean_contract.py`, `TOOLCHAIN/FROZEN_FORMAT_V1/tools/lean_contract_registry_tests.py`, `.github/workflows/ci.yml`, and this entry. No threshold moved, nothing deleted, no packet touched, no consumer rewired — CHECK_REGISTRY and category_report still have no production consumer.
- **Landing.** On main over de56859, untagged (task branch task/registry-fix-round-2, pushed, fast-forwarded, deleted local+remote); CI verdict and the new step's execution are verified from the run itself and recorded in the run report to the coordinator. The repo AGENTS.md "Step 0 bootstrap" was not run — this task's brief was self-contained, per the standing practice recorded in the Step 0, Step 1 and fix-round entries above.

## 2026-12-08 — Preflight door check refused valid UTF-8 when a multi-byte character straddles the 8192-byte sniff cut — fixed under the lean contract's delivery-blocking exception (E16)

E16's Gate 4 stopped at a proven delivery blocker in the frozen toolchain. `still_preflight.py`'s door check (`input_type_error`, 2026-12-05) sniffs each text/JSON input by decoding its first 8192 bytes strictly. E16's sealed narration.md is valid UTF-8 (11,023 bytes, decodes whole), but an em-dash (e2 80 94) sits at bytes 8191–8193, so the truncated slice ends mid-character and the decode fails: the door refused the sealed narration as "not UTF-8 text". The refusal is PREFLIGHT INCOMPLETE and writes no record, and without `--narration` the preflight is INCOMPLETE by design — so no preflight record can exist and the scene_sample stage cannot be recorded. No content-side fix preserves the seal (the narration is sealed byte-for-byte). This is the lean contract's one mid-episode machinery exception — a breakage that blocks video delivery — and the change is scoped to exactly this defect.

- **The fix.** On `UnicodeDecodeError`, the door now excuses the failure only when it is the cut's own artifact: the error is "unexpected end of data", its position is within the last 3 bytes of the slice (a UTF-8 character is at most 4 bytes), and the file continues past the slice (its size exceeds the slice length). Any other decode failure refuses exactly as before: a genuinely non-UTF-8 head still refuses, and a short file that itself ends mid-character still refuses (its truncation is the file's own, and excusing it would re-open the deep bare UnicodeDecodeError the door check was built to prevent).
- **Proof.** Reproduced on the real sealed narration before the fix (door verdict: "not UTF-8 text"; after: accepted). Standing tests added to `preflight_negative_tests.py` beside the existing WAV door case: a valid UTF-8 file with an em-dash straddling byte 8192 is accepted (RED on the pre-fix tree — the suite's only failure), a non-UTF-8 head is still refused, and a short file ending mid-character is still refused. After the fix the full suite passes (PREFLIGHT NEGATIVE TESTS: PASS, run under the runtime Python 3.13; under system 3.12 the suite stops earlier on the known cv2 environment artefact, before this code).
- **Scope.** Exactly two files: `TOOLCHAIN/FROZEN_FORMAT_V1/tools/still_preflight.py` (the door check only) and its negative-test file. No threshold moved, no other check touched, no packet modified by the fix itself.
- **Landing.** On main over d858c1c, untagged (task branch task/preflight-door-utf8, pushed, fast-forwarded, deleted local+remote); the fix commit is then cherry-picked onto episode/e16 (never a merge of main into the episode branch) so the episode's frozen toolchain carries it. The repo AGENTS.md "Step 0 bootstrap" was not run — this task's brief was self-contained, per the standing practice recorded in the entries above.

## 2026-12-10 — THE FLIP: the lean six-category system decides; the old seal decides nothing new (owner ruling)

Owner ruling, 2026-12-10 09:20 EST, verbatim: «گور بابای اون ده‌ها روش قدیمی. روش جدید رو تست کنید تمومش کنیم دیگه. کشتید منو» — drop the old dozens-of-checks system, test the new six-category system, and finish. This overrides the deferred-flip / E18-parallel-run plan: E18 runs under the new system only. No shadow run, no agreement wait.

- **Tested before flipping (executed on main eb436e4, pre-flip tree).** Unit suites 545/545 OK (episode_state + youtube_upload + ws5_conversions + redteam_landed + gating_producers); lean-contract registry, adversarial corpus (licence/stamp forgeries), yield ledger, honest producer, release recompute, conversion checks: ALL PASS; edge grid 113/113. The complete honest packet releases `ok` through release_check + gating producers (standing test `test_producer_document_releases`); attack shapes refuse — declared PASS outside its producer document, inconsistent findings under a PASS verdict, NOT_APPLICABLE abuse (whole-registry NA refuses), licence forgeries, hash mismatch, unbound/plain verdict documents, duplicate ids. E17's real packet under the new producers reads honestly, not as a pass: D12/D16/A4/package-metadata PASS; record-integrity/attestation/adjudication INCOMPLETE (full_render stage not recorded in that state record); preflight-binding INCOMPLETE (no render tree supplied); seal-trust FAIL (receipt stale against today's gate code). E17 shipped under the old seal; that read is the new tool on an old packet, not a retroactive judgement.
- **What decides now.** From episode 18 (and unknown identity dated in the flip era), `release_check` recompute — six categories + preconditions + carve-outs, final_gates re-run on the exact film bytes, independent cold pass + owner approval bound to the film hash — is the only release decision on the upload/set-visibility route. The state record contributes hash-only identity (seal hash + deliverable hash); `verify_stage` rule-clean judgement and the package QC/rights contract no longer gate a new episode, and a Gate-5 ruling cannot substitute for the recompute. Catalogue append/compare still runs and is bound into the visibility record, as bookkeeping: reported, not deciding. Caption hash binding + read-back and the 16:00 publish slot remain identity/cadence bindings.
- **flip_blockers(): 31 → 0, each dispositioned.** The nineteen advisory/shadow blockers (focal_face.face_box_shape, focal_face.face_in_frame, render.assembly, render.chunk_evidence, render.encode_floor, render.join_proof, stage.d15_asset_mix_cap, stage.f8_stills_pack_review, stage.f9_join_determinism, stage.text_lock_evidence, stage.tts_journal_binding, stage.v1_voice_synthesis_take_count, stage.voice_alignment_binding, stage.voice_repair_log, stage.x7_quote_plan, upload.caption_binding, upload.qc_block, upload.release_record, upload.rights_status) carry disposition `advisory`, blocks_today=False: they still run and report (advisory_findings + non_category), they do not block. Their viewer protection is carried by the deciding members of the six categories (licence allowlist/binding, claim binding, framing mandates, word-sync, final_gates/check_render, cold pass + owner). check_render.* (11) and stage.f7 are resolved as derived producer records: check_render verdicts count only from check_render.py's outcomes document (a declared PASS now reads INCOMPLETE — closed at the flip, standing test added), F7 is derived by release_check from the validated cold-pass/owner record. D12 stays deciding (render_integrity, gating producer); D15/F8/V1/F9 are advisory and no longer stage-blocking errors in `stage_rule_errors` from episode 18.
- **What was removed from the deciding path.** The old seal's release authority for new episodes; the nineteen blockers' release force; catalogue comparison's blocking force for flip-era episodes; the ruling route for flip-era episodes. Nothing was deleted from the record machinery: episode_state remains the evidence the gating producers compute from, and pre-flip closed/published packets (E15–E17 scheduled) keep the legacy sealed route and hash-only verification exactly as before.
- **Counts.** Registry 127 entries; blocks_today 111 → 92 (87 outside focal/face); blocking_today set empty; flip_blockers() empty by construction — a future advisory/shadow blocker without disposition, or a gating id without producer, re-appears there automatically.

## 2026-12-10 — Daily Shorts (owner order): one Short every day at 16:20 ET, batch 1 scheduled 2026-12-11→17

Owner order 2026-12-10 10:31 EST, verbatim: «هر روز شورت منتشر کن» — after the analytics read the same morning (50 views / 489 impressions in 28 days; browse+suggested = 6 views; search the only working source). Shorts are the discovery route; the weekly-Short plan is superseded by daily.

- **Rule.** One Short per day at 16:20 America/New_York. Each stands alone: hook in the first 2 seconds, one self-contained moment (a number, a quote, a reversal — never a trailer), span ends on a caption-cue boundary, vertical 1080x1920 scale-to-fit on blurred fill (recipe: runtime/shorts/NOTES.md), description carries the full-episode link + hashtags, tags copied from the source episode, category 27, recording date = publish day (API), related video + location United States set in Studio (no API for either). Cron `daily-short-verify` (16:30 ET) verifies today's Short went public, sets the Studio-only fields, reports one Persian line with view count, and cuts+schedules the next batch of 7 when fewer than 3 scheduled remain.
- **Batch 1** (uploaded private→scheduled, publishAt read-back verified): 2026-12-11 `gsDdvYzTe9w` E13 "In 1933, keeping your own gold became a federal crime"; 12-12 `FPxjoH2hwAU` E16 "Gold hit 162½ by noon. Minutes later it was 133"; 12-13 `IvquhuWks7c` E12 "Six men rode south with no last names — to design America's money"; 12-14 `rUWGabocJHY` E11 "Morgan's own book closed the account with one word: Closed"; 12-15 `PI6ZraIT6uQ` E17 "America certified $37,468,859.97 it could not move"; 12-16 `UmX2husk5Y0` E14 "Nobody stole the gold. It left through the front door"; 12-17 `LeJjCE-vEDw` E15 "Ford refused — and the bank rescue died on the table". With e15-short1 (2026-12-10) that is eight consecutive days.
- **Lesson recorded:** never upload a Short file still being encoded — two truncated uploads (E14/E15 spans) were auto-removed by YouTube processing and re-uploaded from finished files; ffprobe-verify duration/dimensions/audio before every upload.

## 2026-12-10 — Growth 30-day plan, days 1–3 executed: query-first repackaging, demand-audited topic list, stop-list

Four external answers converged (owner-forwarded ×2, Duck Opus 5.5, Gemini Neon) on the 2026-12-10 analytics baseline (50 views / 489 impressions / 2.3% CTR in 28 days; search 18 views the only working source; browse+suggested 6). Full record: `docs/growth-30day-plan-2026-12-10.md`; raw evidence in `runtime/growth/audit-2026-12-10/`.

- **Demand audit.** 25 candidates scored (demand/competition/fit) from web search + YouTube API competitor statistics. The niche is flooded with new AI-documentary channels at 2–27 views/video; small-channel outliers are news-hooked (Volcker 414,599 views/862 subs) or non-English (Bretton Woods 21,784/209). Next 10 after E18, in the one production order the same day's comment-mining re-ranking settled (below) and `docs/series-catalogue.json`'s queue carries: Greenbacks (`what were greenbacks`), Volcker shock, Bretton Woods, Panic of 1873, First Bank 1791, FDR gold price 1934, Panic of 1819, Cross of Gold, Petrodollar, Savings & loan crisis — each with its exact target query in the record. Autocomplete/Trends remain Gate-1 steps (no browser in this run).
- **Repackaging (API, read-back verified).** Query sentence prepended to all E1–E17 descriptions; chapters added to E1/E7/E10/E12 from their caption files; new playlist "Central Banks & the Fed" (PLcqanZenIgSA: E8/E4/E3/E12); playlist gaps fixed (E2/E4/E6 → Gold & Silver, E6 → Panics & Crashes). Titles: every episode has Test & Compare running and the API refuses title updates during a test (executed error `UPDATE_TITLE_NOT_ALLOWED_DURING_TEST_AND_COMPARE`); the 16 query-first titles in the record must be applied in Studio by editing the T&C pairs. Schedules untouched.
- **Shorts.** Cron `daily-short-verify` body updated: batch 2+ cuts are 25–40 s, hook in first 2 seconds, no CTA ending.
- **Checkpoints.** Day 7: search impressions ≥2×, ≥5 search terms. Day 14: ≥1,500 impressions/14 d, search ≥15 views/week, Shorts median viewed ≥55%. Day 30: ≥5,000 impressions/28 d, CTR ≥4%, ≥25 new subs, ≥1 video >150 views.
- **Stop-list.** No routine Reddit/Quora link posting (daily human browse stays silent/read-only); no owner/agent views on the channel account during the test; no daily title churn (judge after ≥100–200 impressions, same source); no topics outside the scored list until day-14 evidence (E18 finishes).

## 2026-12-10 — Competitor comment mining + content-gap table is a standing step in every topic audit

Owner asked 2026-12-10 whether competitors' comments are analysed
and content gaps found; the honest answer was no — the comparison
stage existed per episode, comment mining did not. Built same day
(record: `docs/growth-30day-plan-2026-12-10.md`, competitor
section; raw evidence
`runtime/growth/competitor-intel-2026-12-10/raw.json`).

- **Standing rule.** Every topic audit, before text lock, includes:
  (1) top competitor videos for the episode's target query,
  (2) their top comments via the official YouTube Data API
  `commentThreads.list` (order=relevance, bounded request count
  recorded in the audit; no Innertube, no scraping, no transcript
  downloads — K25 stands), (3) a content-gap row — what top videos
  cover, what they miss, what our primary-source angle adds — and
  (4) audience wants/requests/corrections from comments fed into
  the angle. The comparison stage consumes this table; a topic
  with no comment evidence (competitors at ≤4 comments) is
  recorded as such, never dressed up.
- **First run evidence.** 7 queries, 24 videos, 262 comments.
  Comment volume exists only where distribution happened (5 videos
  carry nearly all of it); 19 of 24 competitors sit at ≤4 comments.
  Audience wants, ranked: present-day stakes/then-vs-now ledger;
  who-paid/who-got-rich with a tracked object; documented moral
  verdict (distrust pre-installed — answer with paper trail, never
  conspiracy); invited personal memory; clarity + format hygiene
  (background music and AI voice are the named complaints);
  fact-check precision and next-topic requests.
- **Re-ranking applied.** After E18: Greenbacks, Volcker shock
  (4→2, proven news-hook demand), Bretton Woods, Panic of 1873
  (2→4, weakest evidence), First Bank 1791, FDR gold price 1934
  (8→6, chains "gold revaluation"), Panic of 1819, Cross of Gold,
  Petrodollar, S&L crisis. EndCard names follow this order from
  E19 on. Cadence unchanged by owner ruling 2026-12-10: three
  long-form per week plus Shorts/topic/title work — the
  one-per-week advice assumed a solo creator.

## 2026-12-10 — Competitor step upgraded: transcripts required (owner rebuke)

Owner ruling 2026-12-10: he provided the YouTube API, Gemini and
competitor tools; transcripts are freely obtainable; analysing
competitor coverage from descriptions/chapters only was
insufficient. This amends the competitor standing rule recorded
earlier today (which said "no transcript downloads — K25 stands";
that reading was wrong — the agent-fetched transcript route with
provenance receipts has stood since 2026-11-19).

- **Standing rule (amended).** Every topic audit, before text lock,
  includes: (1) top competitor videos for the target query,
  (2) **their transcripts** (captions fetched agent-side; VTT +
  clean text + SHA-256 manifest stored with the audit evidence;
  a video with no captions is recorded as transcript-unavailable,
  never analysed from its description as if spoken), (3) top
  comments via the official YouTube Data API, (4) a content-gap
  row built from spoken content — claims, exact numbers, sources
  named in speech vs absent, unsupported/dubious assertions, hook
  and structure, what is missing — and (5) audience wants fed into
  the angle. The comparison stage consumes this table.
- **First transcript run.** Same 24 videos as the comment run:
  23/24 transcripts obtained; `U5IyUFqUN88` ("Century of
  Enslavement", 153k views) has no captions at all. Record:
  `docs/growth-30day-plan-2026-12-10.md`, transcript-upgrade
  section; evidence
  `runtime/growth/competitor-intel-2026-12-10/transcripts/`.
  Topic order unchanged; angles sharpened (Greenbacks four-hands
  ledger, Volcker four-rates + two-sided ledger, Bretton Woods
  balance-sheet not hotel retelling, 1873 loss-ledger, FDR
  revaluation accounting with the three gold pots separated).

## 2026-12-10 — Repository visibility: public only while the Actions quota requires it; audit prose sweep (owner ruling)

Owner ruling, 2026-12-10, verbatim: «به خاطر سهمیه فعلا مشکلی با عموم بودن ندارم ولی هر موقع سهمیه ریست شد خصوصی کار می‌کنیم» — no problem with the repo being public for now because of the quota; when the quota resets, work private again.

- **Visibility rule.** The repository is public only while the GitHub Actions quota requires it (public-repo Actions minutes are unlimited; the private free allowance was exhausted and no card is on file). **Trigger: when the quota resets, the repo returns to private.** Public is a quota expedient, never the standing state. No active rule hard-gates work on the repo being private while this ruling stands; the former `PRIVATE=true` release gate is removed.
- **Never-list (while public, every release asset is public).** These may never enter a public release or the repo: credentials, tokens, API keys or the seal key in any form; the owner's non-public personal data; unreleased episode film, narration audio or script packages. A checkpoint or handoff containing any of those stays local until the repo is private again (docs/RULES.md K09).
- **Prose brought to the flipped reality in the same sweep.** RULES C03/C16/A15 and the STAGE_RULES era gates now state the six-category release decision from Episode 18, the nineteen advisory checks, and the owner's approval bound to the film hash; the retired named-web-route cold-review mandates (F7/F8) are removed — the independent cold pass on the exact file is what is required. Cadence in C16/P1: three long videos per week (Tue/Thu/Sat 16:00 America/New_York) plus one Short daily at 16:20 America/New_York; the one-video-per-day cap is removed. Voice cap is one number everywhere: one whole take, up to 10 attempts, then rotate to the next Gemini key. Sound: no sound effects, horn motif banned, music bed covers the whole film. K01/K08 describe the current end-to-end kit pipeline (pool, shot list, guarded render, scheduled publication) instead of forbidding it. S26/CHANNEL name Playfair Display, the face the render loads. PROJECT.md is rewritten to the current roadmap state (its Episode 2 current step was dead text; preserved in git history). C22/A14 agree: plain short Persian final-result reporting to the owner, ids and hashes only in English briefs, ledgers and commits.
- active wording replaced: docs/RULES.md C16/C17/C22/C38/A05/A15/K01/K06/K08/K09/S26/S27/S47, docs/STAGE_RULES.md header/V1/D1/D13/D14/F3/F7/F8/P1/P6, docs/RUNBOOK.md current-route/cold-review/checkpoint/cadence lines, docs/CHANNEL.md narration/typography/sound/operations, docs/AGENT-DOCTRINE.md owner section, docs/ADVISOR_HANDOFF.md standing duties, PROJECT.md whole roadmap. Superseded phrases removed and banned by fixture in TOOLCHAIN/tests/test_rules_docs.py: "one video per day", "within the daily cap", "next free daily slot", "repository must be private", "Both repos stay private", "versioned private GitHub releases", "the Gemini web route is mandatory", "the ChatGPT web route is required", "up to two synthesis requests", "at most five synthesis requests", "Bodoni Moda", "tie sparse varied sound effects", "SFX varied, sparse", "do not render or publish video", "Do not deliver an image or asset list", "DONE_WITH_CONCERNS", "The owner approves the locked script".
## 2026-11-30 — Search-first growth strategy adopted (backfill, recorded 2026-12-10); strengthened 2026-12-10: demand evidence is a Gate-1 required artifact, minimum-impressions rule for Test & Compare

Backfill: this decision was taken 2026-11-30 (شورا 5/5, adopt with
amendments, owner confirmed) and lived only in memory until the
2026-12-10 audit found it missing from this record. Recorded now
without changing its content; the 2026-12-10 strengthening below is
new and dated as such.

- **Search-first strategy (2026-11-30).** Topics are chosen
  search-first: a researched 12-topic backlog is kept ready so
  production never idles waiting for research, and titles are
  query-first — written around the exact query a viewer types, not
  around the episode's internal name for its subject. One Short per
  week at adoption (superseded 2026-12-10 by daily Shorts, recorded
  above); link seeding in permitted places after Episode 11
  publishes; catalogue repackage of the back catalogue; continue
  this channel, no fresh channel; promotional commenting under
  other videos ruled out (YouTube treats it as spam).
- **Demand evidence is a Gate-1 required artifact (2026-12-10
  strengthening).** No topic locks at Gate 1 without recorded
  demand evidence for its exact target query: YouTube autocomplete
  completions for the query stem, Google Trends direction for the
  query, and outlier evidence (small-channel videos on the query
  with views far above their subscriber base), each recorded with
  date and source in the topic audit before text lock. A topic
  whose demand evidence is missing or negative is recorded as
  such and does not lock on editorial enthusiasm alone. The
  2026-12-10 demand audit (25 candidates scored, entry above) is
  the first run under this rule; its autocomplete/Trends leg was
  still open at recording and remains a Gate-1 step, not an
  optional extra.
- **Minimum-impressions rule for Test & Compare (2026-12-10).**
  Start a Test & Compare only when the video can plausibly gather
  at least **3,000 impressions within the test window** (about
  1,000 impressions per variant across three variants). Below
  that, publish the single best title/thumbnail pair and spend
  the effort on the next video instead. Reasoning: at CTRs of
  2–4%, 1,000 impressions per variant yields roughly 20–40 clicks
  per variant — the smallest count at which a real CTR difference
  between variants can begin to separate from noise; a few
  hundred impressions total cannot resolve any plausible
  difference, so the test consumes the packaging decision without
  returning evidence, and (recorded 2026-12-10, entry above) it
  also locks the title against API correction while it runs. The
  channel baseline at adoption is 489 impressions in 28 days
  channel-wide, so new uploads are below the threshold until
  impressions grow; tests already running are left to finish or
  be ended deliberately in Studio, not churned. The threshold is
  a working rule, revisited when channel impressions change by an
  order of magnitude.

## 2026-12-10 — December owner orders landed in the record: agent-made Flow thumbnails, Studio steps are the agent's, music covers the whole film, one review copy, packs live in GitHub, competitor audit shape

Audit finding 2026-12-10: the orders below were settled with the
owner during December but lived only in memory/standing files, so
repo text (thumbnail policy, channel-taste skill) still described
the superseded arrangements. Each order is recorded with its own
date; this entry lands them, it does not re-decide them.

- **(a) Thumbnails are made by the agent in Google Flow (owner
  rule changed 2026-12-02, superseding the 2026-11-30 owner-made
  rule and the 2026-11-10/2026-11-19 arrangements recorded
  above).** Route: flow.google.com, signed in as
  the Flow/Gemini Pro account (Pro; account changed 2026-12-04 after
  the agent account's Pro was deactivated). New Project; model Nano
  Banana 2.1; aspect 16:9; outputs x4 (the x2 default must be
  changed). Every thumbnail prompt contains the phrase "YouTube
  Thumbnail" at its start or within its text (owner rule
  2026-11-30, still in force). Per episode: 3 titles + 3
  thumbnails; one prompt per thumbnail at x4 = 12 images in one
  project; prompts queued back-to-back without waiting for each
  render; Download Project exports one zip; the agent picks the
  best image per thumbnail and re-rolls or revises the prompt if
  none of the four fit (generation is free on this account,
  verified 2026-12-02). The agent typesets the text itself,
  crisp, at exactly 1280×720. The owner no longer renders
  thumbnails himself. `TOOLCHAIN/RULES/thumbnail-policy.md` and
  the channel-taste skill are corrected to this arrangement in
  the same change; the measurable contract there (exactly three
  JPG/PNG, 16:9, at least 1280×720, at most 2,000,000 bytes) is
  unchanged.
- **(b) Studio steps are the agent's (owner grant 2026-12-03).**
  The agent Google account holds EDITOR
  access to the channel; all YouTube Studio work is the agent's,
  never a click asked of the owner. Standing order of operations
  per video: set the **base custom thumbnail FIRST, then**
  configure Test & Compare (uploading the base thumbnail after
  configuring the test wiped options 2 and 3, learned
  2026-12-07; verify by reopening the edit page); location
  **United States**; recording date set **on publication day
  only** (Studio rejects a future recording date, learned
  2026-12-07 — never block the Studio step on it); guide comment
  posted **and pinned** by the agent. Test & Compare itself is
  started only under the minimum-impressions rule recorded in
  the entry above.
- **(c) Music bed covers the whole film, from Episode 18 (owner
  rule 2026-12-10, on approving E17).** E17's 6.5 s silent
  EndCard tail ships as-is for that episode only. From E18 on,
  when a music track ends, the NEXT rotation track is placed on
  the timeline; the bed never runs out before the film ends.
- **(d) One review copy for all AI reviewers (owner order
  2026-12-08).** For cold review of a finished film the agent
  makes ONE low-size copy — 480p small, about 17 MB for a
  ten-minute film — and uses that same copy for every AI
  reviewer; the agent itself uploads it to the reviewers and
  brings back their results, never handing the owner a link or a
  prompt to run himself. Basis: E15's 47 MB copy worked for
  Gemini and ChatGPT but Qwen refused it repeatedly; the 17 MB
  copy worked for all three. The cold-review skill carries this
  rule from the same change.
- **(e) Packs live in GitHub, never as chat attachments (owner
  order 2026-12-10: «از این به بعد دیگه فایل برای من نفرست. داخل
  همون گیت‌هاب بزار و داخل پرامپت بگو که خود ایجنت‌ها برش دارن.
  همیشه یادت باشه!»).** Every evidence/design pack for external
  agents is committed into the repo (kit-builder,
  `docs/audit/<pack-name>/`) and the prompt names the repo path
  and commit and tells the agents to fetch the files themselves.
  Pack files and zips are not attached to the owner again. First
  instance: migration red-team pack at
  `docs/audit/migration-redteam-pack-2026-12-10/` on main @
  ace6a67.
- **(f) Competitor audit shape (standing rule, entries above
  dated 2026-12-10, clarified here).** Before text lock, every
  topic audit carries competitor transcripts, top comments, and
  a content-gap table built from spoken content. There is **no
  three-video cap** on the competitor set: the set is the top
  competitor videos for the target query, sized by the query's
  real competition (the first runs used 24 videos across 7
  queries), with the bounded request count recorded in the
  audit. Any older text capping competitor analysis at three
  videos is superseded by this shape.

## 2026-12-10 — Stop-list amended: Quora/Reddit seeding restored (owner order); daily human browse stands

The growth stop-list recorded earlier today said "No routine
Reddit/Quora link posting". The owner reversed that item the same
day, verbatim: «برش گردان، ادامه بده» — bring it back, continue
it. Seeding on Reddit and Quora is restored under the standing
human protocol: browse first, wait about ten minutes, then post;
never log in and post immediately; genuine, permitted
participation only, profiles and activity reading human, nothing
fabricated; promotional commenting under other videos remains
ruled out. The daily human browse stands unchanged (owner order
2026-12-09: about one minute total, 2–3 read-only pages on each
of Reddit and Quora daily, no posting/commenting/voting/
following during the browse itself, silent on normal runs). The
rest of the stop-list (no owner/agent views on the channel
account during the test; no daily title churn; no topics outside
the scored list until day-14 evidence) is untouched by this
amendment. `docs/growth-30day-plan-2026-12-10.md` stop-list is
amended in the same change.
- active wording replaced: docs/growth-30day-plan-2026-12-10.md
  stop-list item "No routine Reddit/Quora link posting" (struck
  through and marked reversed by this entry; the daily human
  browse wording stands unchanged). The superseded phrase is
  banned by fixture in TOOLCHAIN/tests/test_rules_docs.py so it
  cannot return to an active document as standing guidance.

## 2026-12-10 — Per-video checklist before text lock (owner order)

Owner order 2026-12-10: before text lock, the agent presents a
per-video checklist and every item is either done-with-evidence
or explicitly not-done with the reason — no silent gaps. The
checklist home is `docs/PER-VIDEO-CHECKLIST.md`; its items:
topic + exact query + demand evidence (Gate-1 artifact, entry
above); competitor comments read (with transcripts and the
content-gap table); content gap stated; 3 query-first titles;
3 thumbnails (agent-made in Google Flow, order (a) above, or
their prompts/plan recorded where images follow text lock);
angle + hook; Shorts plan. A checklist with an item neither
evidenced nor explained does not pass text lock.

## 2026-12-10 — Council roster current state (audit fix)

Seats: coordinator, Xingchi (Sol), Duck (Opus 5.5), Gemini (Neon for council/bottlenecks), Hark (via owner), Notion, ML.ai, Infinall (Fable/Astra, one voice family). Sim removed 2026-12-02; Lumosel removed after HTTP 403 paid-plans-only 2026-12-06. Active wording replaced: AGENT-DOCTRINE roster list and council_roster.json seats.

## 2026-12-10 — Dead-cluster deletion round (workstream 11, fixer H)

Owner order 2026-12-10. Every deletion below was grep-proved on
5c6eaf89 first: no live imports or callers. Anything still referenced
by live code was kept and is named as kept.

- **Innertube comments collector (v1.3.1) — route deleted, package
  kept.** The official YouTube Data API `commentThreads.list` route
  is standing (entry above; CAPABILITIES competitor-comments), so
  the Innertube comments fallback has no value to live-test: it is
  not cleared (no shared quota ledger, continues after network
  failure, undocumented API without express permission — RUNBOOK
  comment collection order, updated in this round). Do not run the
  collector's comments mode. The package itself was NOT deleted:
  its transcript-import/native-gate half is referenced by live code
  (research_bridge native transfer, owner-transcript tests,
  distribution inventories modules.json/package-membership/
  source-inventory, acceptance pins) — removing it is a separate,
  larger change, reported to the coordinator.
- **front_research/front_cli/v31 dispatch — live, kept whole.** The
  front dispatch is the active front-half CLI (front_route, kit.py,
  research_stage import it; every v31 module is reached from
  front_cli). The quota transport yt_outlier depends on
  (yt_outlier.quota, v31_quota check_caps, front_comments official
  API route) is untouched.
- **Deleted, no live references:** dispatch_runner, run_rollup,
  quota_guard (tool.quota_guard registry entry removed, 127→126;
  yt_outlier's own quota_guard function is unrelated),
  contact_sheets (superseded by build_stills_pack), zone_scan,
  time_one_chunk, lesson_routing (its --check passed today; nothing
  runs it), classify_suite_inventory + classify_test_inventory
  (+tests, +test-inventory-02 fixtures), trace_ep2_inventory,
  provider_models_check (+README section), project_authority
  (+test), verify_environment (environment-manifest verify line now
  points at the acceptance command). Historical references remain
  in ledger docs, CONTROL-PLAN (as-built record) and the v211 batch
  suites, which CI and the acceptance boundary do not run.
- **studio_status — live, kept.** front_route imports the SYSTEM
  module; scripts/studio_status.py is its CLI wrapper.
- **Lumosel — verified out of the roster.** council_roster.json
  seats carry no Lumosel; active docs mention it only as dead/
  removed (AGENT-DOCTRINE, roster entry above). Historical ledger
  mentions stand.
- **DownSub — provenance label only.** K25/RUNBOOK/stage_preflight
  already label owner-supplied files `DownSub.com (owner-declared)`;
  no agent route retrieves through it. Recorded in CAPABILITIES.
- **doc_drift_check + shortcut_debt — kept, weekly cron.** Both run
  clean today (doc_drift: 26 docs, 8 current / 10 stale / 8 can't
  tell; shortcut_debt: 1 marker, 1 no-trigger). Cron
  `weekly-doc-drift-shortcut-debt` runs them weekly against
  origin/main and reports the stale/no-trigger counts.
- **Routes recorded in CAPABILITIES:** Google Flow thumbnails and
  commentThreads were already recorded (verified); Infinall route
  and Daily Shorts upload added. Shorts tooling folded into the
  gated youtube_upload binding as the `shorts` subcommand (the
  runtime upload_shorts.py driver bypassed the WS4 gate proof and
  hardcoded paths); dry-run against batch 1 reproduces its seven
  publishAt values exactly.
## 2026-12-10 — Face/zoom authority: advisory stands, promotion refused on executed calibration (owner order, workstream 11)

- **Question.** The owner-found defect classes — E16 portrait zooms aimed at the photo's centre, not the eyes; E17 number plates over portrait mouths/chins — are exactly what `face_overlap` and `zoom_framing_check` judge. May they block from E18/E19? Lean-contract rules: two shadow episodes before blocking; a check that fails a shipped, owner-approved episode is miscalibrated.
- **Shadow served.** Both layers executed-and-reported, never blocking, since the lean contract of 2026-12-06 (`ADVISORY_LAYERS`; registry role `advisory`, `blocks_today: False`): E15, E16, E17 — three episodes, past the minimum. Shadow time is not the blocker.
- **Calibration (executed).** The sealed preflight records are the runs of this exact code over the shipped packets (check code unchanged since 2026-12-05/06, before both records; markings re-validated 2026-12-10 under current `lean_contract.advisory_marking`). E16 (owner approved as-is 2026-12-09): face FAIL, 67 findings/24 shots; zoom FAIL, 47 violations/22 shots. E17 (owner approved as-is 2026-12-10, built with eye-aimed camera paths): face FAIL, 108 findings/22 shots (E17_53 alone 42); zoom FAIL, 28 violations/13 shots. Full evidence: `docs/audit/mlai-fixprogram-verification-2026-12-10/calibration-facezoom.md`. The yield ledger records 0 reconciled runs — no confirmed-catch evidence either.
- **Verdict.** Advisory stands for both layers; no promotion from E18/E19. Blocking today would have refused both owner-approved films — miscalibrated as whole-layer gates by the contract's own definition, even though the true defects sit inside the findings.
- **What would promote.** (1) Per-rule precision audit against the owner-approved E16/E17 frames, recalibrating or scoping the flooding rules (EYE_TARGET_UNREACHABLE is a design verdict, not a defect; statement/crowd carriers need their own scoping). (2) Two further shadow episodes with zero false fails on the owner-approved cut. (3) Human-confirmed catches in the yield ledger during that shadow. Promotion then, per layer or per rule, on that evidence only.

## 2026-12-10 — ML.ai use-or-lose: verification audits of the fix program (owner order, workstream 11)

- **Rule.** The ML.ai unlimited window ends ~2026-12-24. Its standing job until then is verification audits of the fix program — one run per landed fix branch or merged round — and the owner is informed of every use (what was run, what came back). ML.ai runs in the browser by the main agent/owner; no token or API key is ever pasted there.
- **Pack.** `docs/audit/mlai-fixprogram-verification-2026-12-10/` (PROMPT.md + MANIFEST.md + calibration evidence), file list at main 5c6eaf89, import closure machine-checked (23 modules, sizes verified). The prompt tells the agent to fetch from GitHub itself; nothing is attached or sent as a file.

## 2026-12-10 — Public-repo privacy sweep: delete now + delete after render (owner decision)

- **Finding.** While the repo is public for Actions quota, the render route's inputs prereleases (unreleased narration audio + script) and film artifacts were publicly downloadable — E17/E18 inputs and full films before publication, ~7 GB of older packs, plus personal account addresses in docs. This broke the K09 never-list in practice.
- **Owner decision.** Delete now + delete-after-render (not box render, not immediate privatisation). Executed 2026-12-10: 30 releases deleted (e17/e18 inputs, parity/smoke inputs, sample packs, lab-v29, E1/E6/E7/E8/E9 inputs, segments); E17 run 48454769531 and E18 run 48647188602 artifacts deleted (48 artifacts); API read-back verified — only the three audit packs remain (final-redteam, recheck, audit-pack-v210, exempt by design), artifact counts 0.
- **Standing rule.** Artifact retention 1 day; render.yml cleanup job deletes the inputs prerelease at join end (any outcome); agent deletes run artifacts right after the local film pull and verifies 0. Personal addresses scrubbed from HEAD docs to role names; git history still contains them until privatisation/history rewrite — recorded plainly, not claimed erased.
- active wording replaced: RUNBOOK repo-visibility line extended with the render-privacy rule; render.yml header/retention/cleanup; personal addresses in DECISIONS/RUNBOOK/PER-VIDEO-CHECKLIST/skills/journal/ledger replaced by role names. Standing test: `test_public_repo_render_privacy_bounds` in `TOOLCHAIN/tests/test_rules_docs.py`.

## 2026-12-10 — Comparison floor raised per selected competitor from E19; E18 recorded honestly (verifier items 2 + 5)

- **Finding (item 2).** The audit-seal comparison check (from E18) demanded *a* typed transcript artifact and *a* comments artifact in the packet, not coverage of the selected competitor set. E18 sealed under it with **1 of 5 selected competitors' transcripts and 6 comments in total**. That is the honest E18 record: pre-floor era, sealed as-is, **not re-judged** under the raised floor and not dressed up as full competitor coverage. The gap analysis for E18 rests on that thin evidence; nothing in this entry rewrites it.
- **Floor (from episode 19, era-gated in `episode_state._comparison_evidence_errors`; the release recompute calls the same function, so the floor binds there too).** The comparison entry names every selected competitor in `comparison_evidence.competitors` (non-empty, none twice; exact 11-char video_id). Per selected competitor: a typed (origin/method/date), SHA-256-bound transcript artifact preserved in the packet, **or** a recorded no-captions record {method, date, detail} — captions sought, none exist; a description is never a transcript; **and** a comments artifact from the standing commentThreads route (`scripts/comment_mining.py`, `timeledger.comments.v1`, 1 quota unit per competitor) bound by SHA-256, the binding's `route` and the artifact's own source both naming commentThreads, the artifact's `video_id` matching the competitor, and the recorded `count` equal to the comments actually preserved. Zero comments recorded honestly as count 0 over an empty list passes — the floor is evidence per competitor, not a comment quota; a count the artifact does not carry, or empty-text rows inflating it, refuses. An exceptions-register row waiving M1 still stands in place of the evidence. E18 and every earlier/identity-less record are exempt from the floor.
- **Catalogue (item 5).** `catalogue_consistency_errors` now flags a scheduled entry whose `publish_date` is before today by the calendar alone, with or without a channel read-back (`today=` injectable for testability, default the real today; publishing today is not past-dated; a scheduled entry with no parseable `publish_date` flags too — it cannot prove it is not past-dated).
- **Standing tests.** `ComparisonFloorGate` + `test_catalogue_past_dated_scheduled_flags` in `scripts/test_episode_state.py`: E19 missing one transcript refuses; no-captions record (with honest zero comments) passes; comments count below the preserved evidence / missing binding / empty-text rows refuse; wrong route (binding or artifact source) refuses; E18's 1-transcript + 6-comments shape still passes at E18 and refuses at E19; past-dated scheduled entry flags the day after its publish date, not on it.
- active wording replaced: STAGE_RULES M1 extended with the E19 floor; PER-VIDEO-CHECKLIST competitor item names the per-competitor floor; RUNBOOK publication-verification paragraph extended with the past-dated flag.

## 2026-12-10 — Claim verification completes BEFORE text lock (owner rebuke; E18 B-3)

- **Finding.** E18's narration said 1779 emissions were "nearly as much again" as 1778's sixty-three million; the sourced figure is ~$99M. The error was caught only by the factual pass after narration, scenes and a render — forcing re-lock, re-narration and re-render. Root cause: X3 (map every claim/number to the ledger) was attestation only, and the first machine factual pass sat at scene stage (D16). Nothing required a completed claim verification before the text locked.
- **Rule (from episode 19, era-gated in `episode_state._claim_verification_errors`).** The text_lock seal machine-checks rule X8: a typed, dated, hash-bound claim-verification artifact (`timeledger.claim-verification.v1`) bound to the exact locked narration bytes, every claim verdict supported/corrected/removed against a named source, no unresolved claims — or an exceptions-register row waiving X8 for this record's text_lock stage. The seal refuses otherwise, so a wrong figure fails before narration spend. E18 and every earlier/identity-less record are exempt and never re-judged.
- **Lesson.** A check that runs after the expensive stages is not a gate, it is a post-mortem. Verification order is part of correctness: cheapest decisive check first.
- active wording replaced: STAGE_RULES X8 added as machine rule; PER-VIDEO-CHECKLIST claim-verification item added before text lock.
## 2026-12-10 — One production line, ticked stage by stage, machine-enforced from E19 (owner order)

- **Owner order.** One explicit step-by-step production line with a checklist per stage; no stage advances until its checklist is ticked complete. Every episode kept finding a new defect because this did not exist as one enforced line (E18: a wrong figure caught only after narration + scenes + render).
- **Audit.** What existed: STAGE_RULES per-stage rules with attestation presence machine-checked (declared, not evidenced), some machine evidence checks (T6 demand, M1 comparison floor, D12/D16, F7), and PER-VIDEO-CHECKLIST as prose no seal read. No single ordered line; research/claims, images/licences, owner viewing, publish and seeding/Shorts had no ticked station of their own.
- **The line.** `docs/PRODUCTION-LINE.md`: topic+demand → competitor audit → research verified → text lock → narration → images/licences → scenes → sample → render → final checks → cold review → owner viewing → publish → seeding/Shorts, mapped onto the seven state stages, each item naming its required evidence.
- **Enforcement.** From episode 19 every stage entry carries `line_checklist` with exactly its stage's items, each ticked `done` with a hash-bound evidence artifact preserved in the packet or `waived` on an applicable exceptions-register row (rule `LINE:<stage>:<item>`). `_line_checklist_errors` runs inside `stage_rule_errors`, so record, verify and the previous-stage gate all refuse an unticked stage — an unticked stage blocks recording the next. E18 and earlier exempt, never re-judged. Standing tests: `ProductionLineChecklist` in `scripts/test_episode_state.py` (per-stage refusal, fully-ticked pass, unticked/unknown, evidence shapes, waiver row, era exemption).
- active wording replaced: none — new document docs/PRODUCTION-LINE.md; STAGE_RULES and PER-VIDEO-CHECKLIST gain a pointer to the line; no standing wording superseded.

## 2026-12-10 — Scatter-audit Batch A: docs dead weight + contradictions (fix program)

- **What landed.** (1) `docs/PER-VIDEO-CHECKLIST.md` deleted; its unique pre-text-lock items (presentation rule, Gate-1 script routes, competitor comment detail, Flow thumbnail procedure, Arkivism detail, Studio order, packs-in-GitHub, Shorts plan shape) moved into `docs/PRODUCTION-LINE.md` stations 1–2, 5 and 7; all live references repointed (CAPABILITIES, STAGE_RULES T6, gate1_topic_check, episode_state comments, rules-docs tests). (2) RUNBOOK legacy v3.1 body (route-at-a-glance owner stops, operational-recovery/consent invariants, New-project v3.1 gates + Phase 1 commands, Front-route step-by-step) moved verbatim to `docs/archive/RUNBOOK-legacy-v31.md` with a historical header; `docs/RUNBOOK.md` keeps the current route only (798 → ~206 lines), its publication paragraph now states set-visibility = six-category recompute on the exact film bytes, E18+ hash-only identity, old final_package seal decides nothing, and owner wording is final-viewing-only with the agent running reviewers itself on one 480p ~17 MB copy. The legacy route-view consumer (`front_route.py`) reads the archive; its tests copy and mutate the archive. (3) AGENTS.md reading order is RULES → PRODUCTION-LINE → that station's STAGE_RULES section; the gate table into legacy TOOLCHAIN/RULES is deleted (lesson routing's one home is `stage_preflight.py` LESSONS; the RUNBOOK friction table copy is deleted with it). (4) One home per rule: owner stops (RULES C16; copies in README, RUNBOOK, AGENT-DOCTRINE, executing-plans skill fixed/scoped out of production); titles/thumbnails (RULES K24: three concepts prepared, Test & Compare only at ≥3,000 expected impressions else single query-first pair; STAGE_RULES P4, CHANNEL, PROJECT aligned); music bed (STAGE_RULES D10 flat-bed contradiction deleted, now RULES S27 rotation-track wording); render privacy (RULES K09 gains the render-window rule, RUNBOOK carries the procedure); voice (RULES K07 + STAGE_RULES V2/V3: gemini-3.8-flash-tts, Charon, style exactly "Investigative, conversational"; CHANNEL points at K07); source labels (`agent_fetched` added to RULES K04 and STAGE_RULES T3, the two label lists); S50 retired (deleted from RULES; A15 and STAGE_RULES F5 repointed to C03, P3 to the RUNBOOK caption rule); D13/D14 full removed-rule text deleted to one-line REMOVED notes (ids kept, machine inventory unchanged); exceptions register single source = `docs/exceptions-register.json` (STAGE_RULES markdown table deleted, pointer left; episode-state test now asserts no markdown copy); skills/README cold-review entry = final-film F7/F8; executing-plans owner-stop text scoped out of production; PROJECT.md/ADVISOR_HANDOFF stale episode status removed (`docs/series-catalogue.json` is the single live status); HANDOFF_SPEC private-repo wording fixed (public while the Actions quota requires). (5) DECISIONS.md removed from all required-reading lists (AGENTS, ADVISOR_START, RUNBOOK resume, AGENT-DOCTRINE, STAGE_RULES cross-stage line); the file and its history stay.
- **Skipped, with evidence.** TOOLCHAIN/RULES archiving and moving `thumbnail-policy.md` to docs/: NOT done. Verified by grep over tracked files: all 230 files under TOOLCHAIN/RULES are referenced by the distribution inventories/pins (`TOOLCHAIN/SYSTEM/source-inventory.json`, `package-membership.json`, `modules.json`, `change-map.json`, `reference-nonkit.json`, `config/shared/RUNTIME_INPUT_PINS.json`, `docs/FILE_ACCESS_INVENTORY.json`); thumbnail-policy is a live contract but also a pinned runtime package member (`modules.json` maps `RULES/thumbnail-policy.md` into the kit package, outside-tree docs/ cannot serve as that source). Archiving/moving breaks consumers that cannot be cleanly updated inside a docs batch, so per the batch rule only the provably unreferenced part would move — there is none — and everything stayed, recorded here. The AGENTS gate-table pointers into it are gone regardless.
- **Note.** STAGE_RULES.md's gate-file-integrity paragraph asks for a commit touching nothing else; this owner-ordered batch necessarily lands the doc consolidation as one commit, recorded here rather than silently.
- active wording replaced: docs/PER-VIDEO-CHECKLIST.md (deleted; items in docs/PRODUCTION-LINE.md); RUNBOOK legacy v3.1 body + owner-stop route-at-a-glance + friction table (archived/deleted; "owner stop: yes", "the owner reviews every rendered test video directly" banned in test_rules_docs); AGENTS gate table into TOOLCHAIN/RULES; STAGE_RULES D10 "never run one flat bed under the whole episode" (banned phrase), D13/D14 full text, exceptions markdown table, P4 "Ship exactly three"; RULES S50 (deleted), K04/T3 label lists without agent_fetched, K24 without the 3,000-impression rule; HANDOFF_SPEC "network access to this private repository" (banned phrase); skills/README cold-review "rendered samples" entry and executing-plans standing-owner-stops text; PROJECT/ADVISOR_HANDOFF episode-status copies. Banned-string fixtures in `TOOLCHAIN/tests/test_rules_docs.py`.

## 2026-12-10 — Scatter-audit Batch B: dead machinery deleted (fix program)

- **Gemini API QC deleted.** `scripts/gemini_qc.py`, `TOOLCHAIN/SYSTEM/scripts/python/gemini_qc.py` and `scripts/test_gemini_qc.py` are gone, with their consumer paths: the v27 suite's G2 transcript-diff cases + suite entry, and test_v211_batch3's GeminiGrammar class + parity legs (the number normalizer and word-sync grammar keep their own direct suites). STAGE_RULES P5 is rewritten to the current final-check reality (final checks + independent cold pass inside the six-category decision; the typed F7 evidence at final_package from E18 stands); the P5 id stays so register rows W6/W8 and old attestations remain readable history. RUNBOOK's Gemini machine QC section is replaced by the final-film cold-pass routes; the cold-review skill's Gemini API route is deleted (Gemini web + AI Studio fallback, ChatGPT web, Qwen web remain), and the doubt/receiving/constraint/executing-plans skills name Qwen web as the third route instead. What deliberately remains: `youtube_upload._verify_package_contents` still validates the historical `gemini_qc_video_pass` accounting block — verified by reading the caller, it runs only on the pre-flip sealed/ruling approval routes (flip-era packets take the hash-only report and never reach it), so deleting it would weaken a closed-era check, not remove dead machinery. Historical mentions in ledger docs, CONTROL-PLAN, FROZEN_FORMAT_V1, LESSONS and the cold-review eval records stand as history.
- **CI runs each suite once.** The unit-suites step no longer re-runs `scripts.test_episode_state` + `scripts.test_youtube_upload` after the pre-push hook step already ran them; the hook's command list stays the single source for its suites (episode_state, youtube_upload, append_lesson verify-history) and the unit step lists only the suites the hook does not run. No coverage lost; a shared list across ci.yml/hook/run.py was not attempted — run.py's acceptance selection is a registry, a different mechanism, and merging them is the risky refactor the batch rule excludes. `TOOLCHAIN/run.py` help no longer advertises `legacy check`; both `check` and `legacy` now point at the historical recovery record (`docs/ledger/task/external-static-audit.md`), the archived legacy runbook and the current RUNBOOK, still exiting 2.
- **Identity-less records fail closed on the production line.** `_line_checklist_errors` no longer returns [] for a record with no parseable episode identity: a numbered E18-and-earlier record stays exempt, but an identity-less entry declared on/after the line's adoption date (2026-12-10), or undatable, is subject to the line and refuses unticked — it cannot prove the pre-line exemption. Identity-less entries declared before that date stay exempt and are never re-judged: verified in the ledger sweep set, the closed E1 (episode '') and E3 (episode '') records are dated 2026-11, and the fixture chains declare pre-line dates; a backdated declared date already needs a BACKFILL register row at record time, so the exemption cannot be minted silently. Standing tests: `ProductionLineChecklist.test_identityless_line_era_record_fails_closed` + `test_identityless_pre_line_record_stays_exempt`.
- **Explicit transitions cover comparison and scene_sample.** `TRANSITIONS` is now derived from `PREVIOUS` in stage order (comparison, text_lock, voice, scene_sample, full_render, final_package) — one source, no second list to drift — so the CLI `verify` accepts comparison and scene_sample and `verify_previous` gates starting them (verified: the core already accepted both via PREVIOUS; only the tuple/CLI excluded them). Standing test: `StageRules.test_comparison_and_scene_sample_are_transitions` (missing topic blocks comparison, missing/violating voice blocks scene_sample, clean topic passes through the CLI).
- active wording replaced: STAGE_RULES P5 "Run the Gemini machine QC…" and F6/RULES A15 "the machine QC"; RUNBOOK "Gemini machine QC" section; cold-review skill route 3 "Gemini API defect pass" (Qwen renumbered 3, AI Studio fallback moved under Gemini web); doubt-driven/receiving-code-review/constraint-driven/executing-plans Gemini-API route mentions; ci.yml unit-suites step re-running the hook suites; run.py help "Legacy check is isolated: run.py legacy check"; episode_state comment "identity-less records likewise [exempt]" and the four-item TRANSITIONS tuple; scripts/episode_state.py verify usage line. Skills SHA256SUMS regenerated.

## 2026-12-10 — Scatter-audit Batch C (1/3): typed line ticks + real X8 validation (fix program items 9-10)

- **Typed line ticks (item 9).** `_line_checklist_errors` no longer accepts any hash-true file: each of the 24 items validates its typed producer artifact (`LINE_EVIDENCE_SCHEMAS`). Derived items bind the specialised validator's own record — demand_evidence a T6 Gate-1 artifact bound in `demand_evidence`, competitor_transcripts_comments a transcript/comments artifact bound in the M1 `comparison_evidence`, claims_verified the X8 claim-verification artifact bound in the entry, sample_built the D12 samples-completion manifest, factual_pass/cold_review the D16/F7 triage file hash-bound in the review record. The other 18 items are human judgements/records and carry typed receipts `timeledger.line-<item>.v1` (episode, date, recorded_by, item fields, bound script/audio/film hashes; owner viewing binds the exact film sha256 and names the owner; titles/thumbnails/story/quotes/single-take/alignment/listening/images/scenes/render/final-checks/publish/Studio/seeding receipts validate their named fields, e.g. Charon + exact style + one take, 3 distinct titles, prompts containing "YouTube Thumbnail", Arkivism Y/N with licence+source per image, music covering the film, Studio thumbnail-first/location/pinned read-back, publish privacy private/scheduled with captions verified, Studio video_id matching publish). The same artifact file or sha256 bound to two distinct items refuses; `LINE_SHARED_EVIDENCE` is empty (no producer is genuinely two items' evidence) and any future sharing must be declared there with its reason. No line item was removed for lack of a producer: every item either derives from an existing producer or is a human judgement converted to a typed receipt (listed above). One removal: the doc-only `packs_in_github` item in PRODUCTION-LINE.md was never in the code table (24 items, not 25 — the brief's count was the code's); it is deleted from the doc, and the packs-in-GitHub rule stands as STAGE_RULES P6 attestation (conditional work with no per-episode producer). The generic evidence.md fixture now fails; fixtures produce minimal valid typed artifacts per item, with negative tests for same-file-for-all, same-file-two-items, wrong schema, and wrong script/film hash binding. Line ticks remain workflow evidence: they gate stage sealing, they are not added to the six-category release decision.
- **X8 real validation (item 10).** The claim-verification artifact must bind the packet claim-ledger.csv by hash; verified ids must stand in the ledger, every ledger claim must be verified or exempted with a reason (or removed/banned in ledger status), claim and ledger sources must be real locators (URL or named document/archive pinpoint — "not a source" and ledger self-pointers refuse), verdicts supported/confirmed/corrected/removed with unresolved empty, and every digit figure in the locked narration must bind a ledger value via the existing X3 narration-numbers machinery (`conversion_checks.x3_narration_numbers` + `ledger_values_from_csv`, reused not rebuilt) or carry a figure exemption with reason. Negative tests model the E18 wrong-1779 pattern ($177.9M narration vs ~$99M ledger) and the placeholder source. E19+ binding unchanged; E18 and earlier never re-judged.
- active wording replaced: PRODUCTION-LINE.md tick contract (hash-bound evidence → typed producer artifact/receipt, same-file refusal, derived bindings; doc-only packs_in_github item deleted); STAGE_RULES X8 artifact shape (claim_ledger binding, locator sources, narration-figure accounting).

## 2026-12-10 — Scatter-audit Batch C (2/3): attestation deletion E19+ (fix program item 11)

- **Count correction.** The brief said 37 attestation lines remained; counted against code there were 38 after the E18 WS5 conversions (44 attestation rules − 6 converted). M1 was machine-enforced from E18 (audit seal; per-competitor floor E19) yet still attested and tagged `[attestation]` — it joins the converted set, deleted from E18. That leaves 37, matching the brief once M1 is classified truthfully.
- **Deleted from E19 (22, typed line covers):** T2 (X8 ledger binding), T5 (catalogue_updated receipt), M2 (content_gap receipt), X1/X2 (story_review receipt, unresolved empty), X3 (X8), X5/X7 (quotes_verified receipt — quote substring of narration + source locator machine-checked — plus quotes_plan gate; this supersedes the WS5 keep-until-x5-decides note because the typed receipt now carries the check), V2/V3/V4 (single_take receipt: model/voice/style exact, one request, narration hash), V5 (listening_check), V7 (alignment_checked counted exclusions), D1/D9/D10 (scenes_built hero moments / EndCard question / music-covers-film fields), D4 (images_licences receipt), F2/F3 (render_complete route/chunks), F6 (cold_review derived tick), P4 (titles_3 + thumbnails_3 + studio_order receipts), P5 (final_checks + cold_review + owner_viewing ticks). Deleted lines are not demanded from E19 and refused if present; E18 and earlier keep the attestation form exactly as sealed, closed packets never re-judged.
- **Kept attested at E19+ (15, named one by one in `ATTESTATION_KEPT_REASONS`):** T1 topic quality, T3 input-origin labelling, T4 entity fidelity, X4 duration plan, X6 story format, V6 whole-take repair judgement, D2 motif, D3 map flow, D5 credit/AI-image per-shot rules, D7 highlight placement, D8 one-job scenes, D11 cold-open/motion, F4 no-re-encode (F9 advisory), F5 check-list governance, P6 conditional packs/releases. Each has no line/producer coverage today; none kept silently.
- **Tags match code.** STAGE_RULES gains the `[line]` tag; converted rules (M1, M3, F1, P1, P2, P3, P7) are tagged `[machine]`; kept rules stay `[attestation]`. Both docs tests parse all three tags and pin them against MACHINE_RULES + CONVERTED + LINE_COVERED + kept partition, so drift fails CI.
- active wording replaced: STAGE_RULES attestation header (adds `[line]` + converted-machine note); M1/M3/F1/P1/P2/P3/P7 tags `[attestation]` → `[machine]`; the 22 line-covered rules' tags `[attestation]` → `[line]` with the E19 deletion note; WS5 X5/X7 keep note superseded by the typed quotes receipt.

## 2026-12-10 — Scatter-audit Batch C (3/3): registry honesty (fix program item 12)

- **One published blocking number: 88 checks block release today** — 73 deciding members of the six categories + 11 preconditions + 4 carve-outs, computed by `lean_contract.release_blocking_ids()` (exactly the set `release_ready()` gates on), stated in docs/RULES.md C03 where the six categories are defined, and pinned against the code by the registry tests so it cannot drift silently. Before this, the only counts were 127 registry entries / 93 `blocks_today=True`, neither of which was the release count: 6 of the 93 were bookkeeping (stage-seal/channel-operation blockers that never decide release) and the labels did not say so. Now every `blocks_today=True` row outside the release set carries bookkeeping disposition (registry-test invariant; no advisory row blocks), so blocks_today is truthful under the flip. Release semantics unchanged: everything that blocked release still blocks; nothing advisory was promoted except X8 below, whose seal already blocked the episode upstream.
- **Four seals registered (127 → 131 entries, 93 → 96 blocks_today):** `stage.x8_claim_verification` — claim_binding subordinate, deciding from E19, `na_allowed` below the era, gating producer emits its verdict from `_claim_verification_errors` (NOT_APPLICABLE at E18 so no E18 release is blocked by a check that never governed it); `stage.t6_demand_evidence` — operational bookkeeping (demand is not a six-category fact; blocks the topic seal, reported, never decides release); `stage.production_line` — operational bookkeeping (typed line ticks are workflow evidence gating stage sealing, explicitly not release blockers); `stage.m1_comparison_floor` — named for honesty, blocks_today False because its release force is counted once at `stage.m1_comparison_evidence`, whose computation includes the floor (the focal/face counting pattern; registering it as a second blocker would double-count).
- **Minutes + yield wiring verified, already present (no rebuild):** `still_preflight.RunRecorder` appends one `preflight-runs.jsonl` line on every run with per-layer verdicts and measured seconds (monotonic timings at layer boundaries); `build_yield_ledger.py` converts seconds to critical-path minutes (unknown, never 0, when timing is missing); recording `final_package` for a ledger packet rebuilds `docs/ledger/yield-ledger.md` first and a failed rebuild blocks the record (RUNBOOK episode-close, verifier item 7). Yield-ledger suite green. No mass deletion of the existing checks now.
- **Sunset recorded** in RULES C03 and here: a check with zero confirmed catches by Episode 20 close is deleted, not demoted; the yield ledger is the evidence and no deletion/demotion lands without its completed row (five real exposures + recorded minutes).
- active wording replaced: RULES C03 (adds the 88 blocking number + bookkeeping definition + E20 sunset); lean_contract registry header counts (127/93 → 131/96 with the release-count definition); gating-producer id set ten → eleven (X8 added).

## 2026-12-10 — Scatter-audit Batch D (1/4): E14–E17 hash-frozen as closed packets

- **Verified before acting.** Catalogue on main: E14 (Panic of 1893) and E15 (Bank Holiday) published; E16 (Black Friday, 2026-12-12) and E17 (Panic of 1837, 2026-12-15) scheduled after owner approval. Each episode branch (`origin/episode/e14`…`e17`) carries a complete `episode-state.json` with the same five sealed stages as the already-frozen E13 packet (topic, comparison, text_lock, voice, scene_sample), and every recorded stage artifact's SHA-256 matches the branch bytes exactly (checked per artifact, 20/20).
- **Frozen.** For each of E14–E17, only the record plus its five recorded stage artifacts were copied from the episode branch tip to main (6 files per episode, ~230 KB total; branches not merged wholesale, no build trees, no render inputs) and the record path appended to `docs/ledger/closed-packets.json` (10 → 14 closed packets). From here these four packets verify by recorded hashes only and are never re-judged against today's gate code, exactly like E1/E3–E8/E11–E13.
- **Proof.** Ledger sweep (the CI command) over main: 84 stage checks, 0 failures (64 before, +20 from the four packets); `scripts.test_episode_state` 459 OK; rules-docs 15 OK.
- **Not frozen, with reason.** E2, E9, E10 are published but predate the episode-state system — no record exists anywhere, so there is nothing to hash-freeze; they are not re-judged by any code path (no record, no check). E18 is in production and deliberately not included.
- active wording replaced: none — `docs/ledger/closed-packets.json` extended per its own standing instruction ("when a packet closes, append its record path here"); no rule text superseded.

## 2026-12-10 — Scatter-audit Batch D (2/4): CI ledger sweep lifecycle made explicit and proven

- **Verified, not rebuilt.** The lifecycle split the brief asked for already exists (2026-12-03 migration): `episode_state.stage_check_errors` returns no rule errors for a record listed in `docs/ledger/closed-packets.json`, and `verify_stage` still runs the hash family (artifact SHA-256s, seal chain, dates, receipt chain) for every record. The CI ledger sweep therefore already gives closed packets hash-only verification and open records the full current rules; membership in `closed-packets.json` is the explicit lifecycle source. No verdict code changed in this step.
- **What was missing was end-to-end proof, now standing tests** (`ClosedPacketsHashOnly`, 6 → 8 tests): a byte-copy of the real frozen E17 packet listed as closed passes every stage, and one corrupted artifact byte then fails `verify_stage`; the identical bytes unlisted are judged by today's rules and block (E17's text-lock evidence lives outside the frozen packet). The CI sweep step now states the lifecycle in its comment and prints the closed-packet count, so a reader sees which records are hash-only.
- **Proof.** Ledger sweep on main: 84 checks, 0 failures, all 14 records closed, zero open records on main (E18's open record lives on its branch, untouched, where the same sweep judges it under full rules). `scripts.test_episode_state` 461 OK; rules-docs 15 OK.
- active wording replaced: ci.yml ledger self-check step (lifecycle comment + closed-count line added; sweep command and verdicts unchanged).

## 2026-12-10 — Scatter-audit Batch D (3/4): era-branch deletion STOPPED, recorded as next program

- **Gate condition not met as written.** Batch D3 was conditional on every closed episode E1–E17 being hash-frozen, with any explicitly-recorded unfreezable episode stopping the step. D1 froze every episode that has a record (14 packets: E1, E3–E8, E11–E17), but E2, E9 and E10 are published with no episode-state record anywhere — recorded unfreezable in the D1 entry above. Under the batch's own condition, D3 does not run. No era code was deleted; main is unchanged by this step.
- **Second, independent reason: E18 is mid-flight.** E18's record (on its branch, untouched) has five stages sealed (topic…scene_sample, 2026-12-10); full_render and final_package still have to seal, and main-side code must accept both the sealed five and the remainder. The era branches are exactly what distinguishes E18's form (attestations kept where E19 deletes them, no line checklist, no X8, audit seal from E18) from E19's. Deleting pre-E18 branches while E18's last two seals are pending risks the one live episode for a cleanup that loses nothing by waiting until E18 closes and freezes.
- **Boundary map for the next program (verified against code 2026-12-10).** `episode_state.py` is 11,894 lines. Era activation is one mechanism (`_era_reached`, 15 call sites): episode number ≥ threshold when the record carries identity, calendar-date fallback only for identity-less records. Pre-E18 thresholds (always true for E18/E19, dead for every real record once E1–E17 are hash-only): LEGACY_CUTOFF 2026-11-20, COLD_REVIEW E6, NA_FORBIDDEN/EVIDENCE/MACHINE_RULE V1/RULE_EFFECTIVE E7, GOVERNANCE_CUTOFF 2026-11-24 (D6/D15/TTS_JOURNAL), STILLS_REVIEW 2026-11-24, ALIGNMENT/SINGLE_TAKE E11, D12_MEASUREMENT E14, ROOTFIX_BINDING/FACTUAL_REVIEW/DETERMINISM_GATE/PRODUCTION_CATALOGUE/AUDIO_SEAL/SAMPLE_* E15, PROOF_FROM/FINAL_GATES_FROM (library-release dates), REPAIR_LOG_BINDING 2026-12-03, RELOCATION_SEALED_BEFORE 2026-12-03. Must stay while E18 is open, deletable only after E18 freezes: AUDIT_SEAL/CONVERTED_ATTESTATION/STRUCTURED_TRIAGE from E18. Permanent current ruleset: COMPARISON_FLOOR/DEMAND_EVIDENCE/CLAIM_VERIFICATION/LINE_CHECKLIST/LINE_COVERED_ATTESTATION from E19. External consumers of era names: `endcard_check.py` (ROOTFIX_BINDING_FROM, comment), `front_audio.py` (SINGLE_TAKE_FROM), `lean_contract.py` (PROOF_FROM); ~365 date-pinned lines in `scripts/test_episode_state.py` plus v211 batch suites pin era behaviour and must be retired case by case, each deletion proven by the full episode_state + ledger sweep + registry suites. Identity-less records are the sharp edge: collapsing a pre-E18 era to always-on changes their verdicts (fail-closed direction), which is a deliberate decision for the next program, not a side effect.
- **Next program, in order:** (1) E18 publishes → freeze its packet like D1 (15 closed); (2) owner/parent ruling that E2/E9/E10 (no record, nothing to re-judge) do not block era deletion, or a record is minted for them; (3) delete pre-E19 era branches in sub-steps, one mechanism family per commit, CI green each; (4) end state: one E19+ ruleset + hash-only closed verifier.
- active wording replaced: none — no code or rule text changed; this entry records the stopped step and its evidence.

## 2026-12-10 — Scatter-audit Batch D (4/4): batch record

- **Landed:** D1 hash-freeze E14–E17 (14 closed packets, sweep 84/0); D2 ledger-sweep lifecycle explicit in CI + end-to-end proof tests (corrupted closed artifact fails, same bytes open block). **Stopped:** D3 era-branch deletion, gate condition unmet (E2/E9/E10 unfreezable, no record) and E18 mid-flight — boundary map and next-program order in the D3 entry above. Six-category release semantics untouched; E18 branch, render inputs and run untouched; closed episodes never re-judged.
- active wording replaced: none beyond the D1/D2 entries above.

## 2026-12-11 — Verification round-2 Batch 1: production blockers

- **Verified by execution before acting.** (1) `youtube_upload._verify_package_contents` refused an E19-shaped package carrying no `gemini_qc_video_pass` block when called directly; the flip-era upload route (episode 18+) bypasses it via the hash-only report, so the refusal was latent in the shared package contract, not on the E19 upload path — deleted either way, below. (2) E18's open record (episode/e18 branch, read-only) against main code: comparison refused (`attestation M1 is not accepted from episode 18` — E18 sealed comparison WITH M1 on 2026-12-10, before Batch C applied the deletion from E18), scene_sample BLOCKED on D6 receipt staleness (`word_sync_audit.py` edited after the seal), and full_render refused on the same staleness class (`check_render.py` checker-identity edited after the seal). (3) Line-checklist duplicate evidence was per-stage only: `seen_artifacts`/`seen_shas` reset on every `_line_checklist_errors` call.
- **Gemini QC accounting deleted entirely, legacy route included.** `_verify_package_contents` demands and reads no `qc_status` and no `gemini_qc_video_pass` block (sealed and Gate-5 ruling routes alike); a stale block in an old package is inert history. Deliverable-hash binding, per-asset rights and the repair note stand. Registry row `upload.qc_block` deleted (131 → 130 entries; it was shadow/non-blocking, so the 88-check release count is unchanged). Waiver rows W6/W8 deleted as dead: E12/E13 are closed hash-only packets, never re-judged, so nothing can cite them. C15's `gemini_qc` example, the CAPABILITIES Gemini-API-QC limits wording and the cold-review skill's API-route wording removed. Standing tests: E19-shaped package without a QC block passes the verifier; legacy sealed and ruling packages without QC accounting pass; stale/garbage/FAIL blocks are inert.
- **E18 not retro-blocked.** M1's attestation deletion moves from E18 to E19 (`CONVERTED_ATTESTATION_FROM_EPISODE_BY_RULE`; every other converted rule keeps E18) — the per-competitor floor it rests on binds from E19, and E18's sealed comparison keeps its M1 attestation form. Gate-code/config/spec staleness no longer invalidates an already-sealed entry (`_entry_already_sealed`: the entry is exactly the sealed entry inside a record whose seal hash verifies): D6 receipt staleness (`stale_tool`/`stale_config`/`stale_spec`) and the full_render spec/checker-identity comparisons stand down for sealed entries, while substance checks (verdicts, re-derivation, bindings, root-fix staleness, dirty tree, stripped receipt) and every new or changed entry face current code in full. Both consumers (`stage_rule_errors`, gating producers) apply the same boundary. Proof: E18's record re-checked read-only against the new main code — all six sealed stages verify OK; the E18 branch was not modified.
- **Cross-stage duplicate evidence refuses.** `seen_artifacts`/`seen_shas` seed packet-wide from every other stage's done line ticks in the record; items are named `stage:item`. There are no shared-evidence exceptions (`LINE_SHARED_EVIDENCE` stays empty): factual_pass/cold_review triages, titles_3/studio_order, images_licences/scenes_built, final_checks/cold_review and owner_viewing_approval/publish_scheduled were considered and refused — each pair is two distinct judgements. Standing test: one triage file ticking both `scene_sample:factual_pass` and `full_render:cold_review` refuses.
- Six-category release semantics unchanged; closed episodes E1–E17 never re-judged; E18 film/render/upload untouched, nothing scheduled or published.
- active wording replaced: STAGE_RULES P5 (QC accounting deleted, W6/W8 deleted) and attestation header (M1 deletion from E19); RULES C15 example; CAPABILITIES final-film QC limits; cold-review skill what-leaves-the-house; RUNBOOK ruling-route contract; PRODUCTION-LINE duplicate-evidence rule (packet-wide, no exceptions).

## 2026-12-11 — Verification round-2 Batch 2: X8 real coverage (items 4–6)

- **Verified by execution before acting.** (4) `figures_in("Sixty-three million in 1778, and nearly as much again in 1779.")` returned `[]` and X3 read PASS against a 63M/99M ledger — narration is written in words for TTS, so the E18 defect class was invisible to the digit scan. (5) `_is_source_locator("https://example.invalid/report")` and `_is_source_locator("Annual Report 1895 p. 3")` both returned True — locator acceptance was shape-only. (6) Identity-less records returned `[]` from both `_claim_verification_errors` and `_demand_evidence_errors` at a line-era date; figure/claim exemptions accepted any free-text reason ("ok"); a missing narration file skipped the hash binding and figure accounting; any applicable X8 register row waived the whole check silently.
- **Spelled-out figures bind like digit figures (item 4).** `conversion_checks` gains `spelled_figures_in` (units/teens/tens/hundred/thousand/million/billion/trillion, hyphenated, "a million", "half a million", "two point five million", percent; bare unit pronouns and ordinals are not figures), `years_in` (bare digit/spelled years in date positions), and `comparisons_in` ("nearly as much again", "twice as much", "doubled", …). X3 judges all three; the shadow CLI supplies ledger-stated years, X8 additionally supplies declared comparisons. A bare year is accounted by a ledger claim stating it (`ledger_years_from_csv`, removed claims excluded) or a `date` figure exemption; a comparison is declared in the artifact's `comparisons` against a verified ledger claim. Ledger claims written in words designate their values. Standing tests: the exact E18 wrong line FAILS, the corrected line ("…ninety-nine million in 1779") PASSES, a spelled wrong figure ("Seventy million") FAILS — in both the conversion negative suite and the X8 gate suite.
- **Source authenticity (item 5).** Shape-only locator acceptance ends at X8: the artifact carries `sources`, one source-evidence record per source {id, locator, snapshot {artifact, sha256}, pinpoint [, transcription]}; the snapshot is hash-bound in the packet and the quoted pinpoint (≥4 words / 20 chars) must substring-match the snapshot text, or its transcription for a binary snapshot/photo. Every non-removed claim references its source via `source_evidence`; claim and ledger source strings must match the referenced locator; one snapshot file/hash cannot serve two sources. Fabricated hosts (example.invalid/.example/.test/.localhost, example.com/org/net) are not locators anywhere `_is_source_locator` runs. Negative tests: fabricated URL, invented pinpoint ("Annual Report 1895 p. 3" with a pinpoint absent from its snapshot), and missing snapshot all refuse.
- **Exemptions and fail-closed edges (item 6).** Free-text figure/claim exemptions are deleted: an exemption stands only on a fixed reason code (claims: `not-in-narration`, `duplicate-of-verified` naming the verified claim; figures: `date`, `episode-number`, `section-reference`, `page-reference`, shape-checked against the figure — a money figure cannot be date-exempted) or an applicable `X8-EXEMPTION` register row. Identity-less records fail closed in X8/T6 exactly like the production line (`_episode_era_binds`: judged by declared date, exempt only when provably pre-adoption, so the closed identity-less legacy records stand). A missing locked-narration file is an X8 failure, not a silent skip. The whole-check X8 waiver is narrowed: the register row must be stage-scoped to this record's text_lock, carry a parseable `approved` date, and be named in docs/DECISIONS.md.
- **Era boundary intact.** All of the above binds from episode 19 (identity-less: line-era dates); E18's sealed stages, film, render and private upload are untouched and E18 is never retro-blocked; closed episodes are never re-judged; six-category release semantics unchanged (X8 already blocked the text_lock seal upstream; no registry row added or promoted).
- active wording replaced: STAGE_RULES X8 (spelled figures/years/comparisons, source-evidence snapshots + pinpoints, exemption reason codes, narrowed waiver, identity-less fail-closed) and T6 (identity-less fail-closed); PRODUCTION-LINE `claims_verified` evidence line; episode_state X8/T6 era comments ("identity-less exempt" deleted); conversion_checks X3 docstring boundary ("spelled-out figures are the manifest surface" deleted).

## 2026-12-11 — Verification round-2 Batch 3: kill self-attestation receipts (items 7–9)

- **Line receipts deleted (item 7).** The 24-item line becomes 19 enforced items, each binding its producer/read-back artifact directly: series-catalogue snapshot, titles file, 3 thumbnail image files measured 1280×720 from their headers, `quotes_plan`, `tts-journal.jsonl` (one main DISPATCH naming gemini-3.8-flash-tts/Charon/"Investigative, conversational", one completed main take), sealed `narration-alignment/1`, `pool.json` (D4 licence families + real `license_provenance` locators, hashing to the bound preflight `pool_sha256`), the still_preflight record (self-hash true, the bound record itself), the full-render record + its bound run record's exactly-one `final_gates:final` PASS on the exact film, `youtube_upload_record`, and the new `youtube_studio_readback` producer (`youtube_upload.py studio-readback`: videos.list + captions.list; Studio-only facts the API does not serve are advisory notes, never claimed). No `timeledger.line-*` JSON is evidence any more; a receipt-shaped file refuses (standing test). Judgement items with no tool producer — `content_gap`, `angle_hook`, `story_review`, `listening_check`, `seeding_shorts_plan` — are advisory notes, not ticks; ticking one refuses as an unknown item. Kept attestation rules: zero `[attestation]` blocking at E19+ — each former rule is line-covered by a producer artifact or advisory with its recorded reason in `ADVISORY_ATTESTATION_REASONS` (M2/X1/X2/V5 with their judgement items; D1 hero craft and D10 music-cover have no blocking producer; V6/F4 and the rest as recorded); an attestation line for a line-covered or advisory rule at E19+ is refused, absence passes. E18 keeps the attestation form it sealed under.
- **Owner approval (item 8).** The `'saeed'`/`'owner'` who-string check is deleted. Approval evidence is the verbatim owner approval message text + its date + the exact film sha256 (`timeledger.owner-approval.v1` on the line; `owner_view.owner_message/date/film_sha256` at release recompute), recorded only from an actual owner message in chat. Honestly stated in docs/PRODUCTION-LINE.md: the repo alone cannot authenticate the message's origin — the chat record is the audit trail; what the schema refuses is an agent-typed approval with no quoted owner message (standing tests both sides). E18 keeps its identity form, never retro-blocked.
- **Publish path enforces the line (item 9).** `set-visibility` from Episode 19 refuses unless every stage passes `episode_state check` under current rules; the hash-only identity branch is deleted for E19+ (E18 keeps the flip route exactly; identity-less line-era records take the strict polarity). `stage.production_line` is classified truthfully as a release carve-out (gating producer emits its verdict; NOT_APPLICABLE below E19 under its registry grandfather entry). Honest numbers, both pinned by registry tests against docs/RULES.md C03: **89 checks block release** (73 + 11 + 5 carve-outs), **96 checks block something today** (all `blocks_today` rows). Stale wording fixed: eighteen former blockers (nineteen at the flip, minus Batch 1's deleted `upload.qc_block`) in RULES/RUNBOOK/STAGE_RULES/PROJECT and registry comments; `upload.publish_slot` note states the two lanes (long Tue/Thu/Sat 16:00 ET, Shorts daily 16:20 ET); `FLIP_FROM_DATE` corrected 2026-12-16 → 2026-12-10 (the flip ruling date — identity-less records dated 2026-12-10..15 no longer take the legacy route).
- **Executable E19 order** (recorded in docs/PRODUCTION-LINE.md station 7): seal through full_render → private viewing upload with captions attached/read back (caption hash binds in the full-render record until final_package seals; caption binding verifies stages through full_render) → owner viewing + verbatim approval → Studio read-back → final_package seal → set-visibility re-verifies every stage, release recompute and slot.
- Era boundary intact: everything binds from episode 19 (identity-less: line-era dates); E18's film, render, branch and upload untouched, nothing scheduled or published by this batch; closed episodes never re-judged.
- active wording replaced: PRODUCTION-LINE rewritten (19 producer-bound items, advisory notes, owner-approval honesty, station-7 order); STAGE_RULES tag header ([attestation] historical, [advisory] added, 21 rules retagged with reasons) and production-line paragraph; RULES C03 (89/96, eighteen); RUNBOOK/PROJECT counts; registry production_line/publish_slot notes.

## 2026-12-11 — Verification round-2 Batch 4 (final), landing 1: docs contradictions sweep (item 10)

- **One truth per rule.** C16 names the production-line stations (the five-gates wording and the legacy witness-token stop are deleted — legacy consent/witness mechanisms create no owner stop); C17 is the single home of the full-render boundary (S29/F1/RUNBOOK point to it); C18 is the single provider-error rule (401/403 stops the route; 429/quota stops the attempt, honours Retry-After/recipe backoff, Gemini keys rotate without asking; only exhaustion is C06's unrecoverable stop — C06/C15/K06/V1/RUNBOOK/STAGE_RULES point to it); K09 is the single render-privacy rule (F3's chunk-prerelease wording deleted); studio post-upload order lives only in PRODUCTION-LINE station 7 (`studio_order`), packs-in-GitHub only in STAGE_RULES P6 — RUNBOOK/STAGE_RULES/CAPABILITIES/PRODUCTION-LINE point instead of restating, and the rules-docs suite now pins the single homes.
- **Owner-wait deleted.** K25: a competitor-transcript retrieval failure is recorded and work continues; the agent never sends the owner a request and waits (README/CHANNEL/stage_preflight aligned). Comment collection: a fallback route is the agent's own recorded decision under full autonomy, never fresh owner approval. Cold review: no named route is mandatory anywhere (CAPABILITIES "Gemini ladder" renamed; the skill's only-route and closing gate-status wording replaced; sample-stage wording is scene-station wording). X5/X7 era truth stated once: attestation stayed at E18, line-covered from E19, attestation refused.
- **RUNBOOK leftovers.** Legacy header pointer now names the archive only; the Gate 4/5 paragraphs are scene-station / pre-flip-ruling wording; the nanoMuse section states PAUSED with keep-alive disabled (it previously claimed an active 15-minute keep-alive, contradicting CAPABILITIES) and the box access URL is removed from RUNBOOK and CAPABILITIES — it sat in the public repo; URL/token live in agent memory/vault and on the box. The cold-review skill's Qwen account identifier is likewise removed. History before this commit still contains both until the repo is private or history is rewritten.
- **Stations in the preflight.** `stage_preflight.py --station <topic|comparison|text|voice|scene|render|publish>` is the primary spelling (lesson routing mapped by STATION_ROUTE); `--gate <1-5>` parses only as a legacy alias for old records, mutually exclusive with `--station`. AGENTS.md and the rules-docs entry test name `--station`; standing tests run every station and refuse both/neither/bogus.
- **TOOLCHAIN/RULES archive: blocked by pins, recorded not forced.** 230 of its paths are pinned in each of package-membership.json, source-inventory.json and FILE_ACCESS_INVENTORY.json; the experience-journal path is pinned by the rules-docs suite and append_lesson; distribution.py closes over the tree; story_craft/thumbnail-policy/owner-audio are live cited sources. Moving it (thumbnail-policy included) is the era-deletion program. Instead docs/TOOLCHAIN_HISTORY.md now states plainly that owner-stop/consent/gate wording inside TOOLCHAIN/RULES is historical under C16, naming the live exceptions. HANDOFF_SPEC's v3.1 consent sentence is legacy-scoped the same way.
- Counts unchanged (89 block release, 96 block something, eighteen former blockers); E18 film/render/upload untouched, nothing scheduled or published; closed episodes never re-judged.
- active wording replaced: RULES C06/C15/C16/C17/C18/K06/K25/S29; STAGE_RULES cross-stage, T5/T6, X5/X7, F1/F3, P4; RUNBOOK legacy pointer, autonomy, comment fallback, Studio/chunked-render, ruling, studio-order and packs pointers, nanoMuse; CAPABILITIES station-1, cold-pass route, studio-order pointer, nanoMuse access; CHANNEL/README K25; AGENTS station preflight; HANDOFF_SPEC v3.1 consent; cold-review skill routes/status; TOOLCHAIN_HISTORY archive blocker. Removed phrases are banned-string fixtures in `TOOLCHAIN/tests/test_rules_docs.py`.

## 2026-12-11 — Verification round-2 Batch 4 (final), landing 2: closed-packet proof + CRLF exemption (item 11)

- **Adding a closed packet requires proof.** `episode_state.closed_packet_proof_errors` validates the real `docs/ledger/closed-packets.json` on every read (cached on file stamps): each entry must be an episode packet record path, its seal chain must verify (record seal hash via load(), predecessor chain, receipt-chain order), and its episode must carry a publication record in `docs/series-catalogue.json` — published with a video_id, or scheduled with a publish_date (E16/E17 closed while scheduled). An in-production episode (E18 executed as the attack: refused, no publication record), a fabricated episode, a foreign path, or a tampered seal fails every check loudly; hand-editing the list alone closes nothing. The test-sentinel override list stays exempt (fixture copies are not episodes) under the existing sentinel discipline. The real 14-packet list proves clean; closed episodes are still never re-judged against gate code — proof reads their own seals and the catalogue only.
- **CRLF exemption.** Five closed-packet claim-ledger CSVs (E1/E3/E4/E5/E6) carry CRLF in their sealed blobs; the ledger `text eol=lf` rule made a fresh autocrlf clone rewrite them and show phantom modifications. They are now `-text` in `.gitattributes` — no conversion in either direction, blob bytes and recorded hashes unchanged (executed: CRLF blob bytes hash to the blob via the exempt path, and do not via a non-exempt ledger CSV path). Open-packet CSVs keep `eol=lf`.
- Counts unchanged (89/96/eighteen); E18 film/render/upload untouched, nothing scheduled or published.
- active wording replaced: closed-packets.json comment (proof requirement); episode_state closed-set header and X5/X7 era comment.

## 2026-12-11 — Batch 4 CI fix: acceptance pin follows the comment-fallback rule

- Landing 1's CI failed in the acceptance command only: `TOOLCHAIN/tests/test_audit_scope.py` still pinned the deleted "fresh owner approval" comment-fallback wording in the RUNBOOK. The pin now asserts its absence and the agent-decision wording. Post-mortem: the docs sweep grepped active prose but not acceptance-suite pins of that prose; the grep now covers TOOLCHAIN/tests, scripts and tests.
- active wording replaced: none (test pin only).

## 2026-12-11 — TOOLCHAIN/RULES archived (owner order: «دیگه معطل نمیمونیم»)

- **The pins were ours to fix, not a blocker.** Batch 4 recorded the archive as pin-blocked; the owner ruled no more postponing. Executed inventory: 230 files; live citations were the experience journal (AGENTS/README/RULES/ADVISOR_START, stage_preflight, append_lesson, rules-docs suite), thumbnail-policy (thumbnail_contract, STAGE_RULES P4), story_craft (STAGE_RULES X4, STORY_FORMAT); the rest was inventory-pinned only (package-membership, source-inventory, RUNTIME_INPUT_PINS, reference-nonkit, modules.json role exports) or historical (ledger/audit/FILE_ACCESS strace record).
- **Moves (renames preserved, 229 pure renames + archive README):** journal → `docs/experience-journal.jsonl`, thumbnail contract → `docs/thumbnail-policy.md`, story craft → `docs/story_craft.md`, remaining 227 files → `docs/archive/TOOLCHAIN-RULES/` with an ARCHIVED disclaimer. Every active citation, inventory key, module source (`../docs/...` relative to TOOLCHAIN) and pin key updated; manager.safe permits exactly the `../docs/` escape; distribution/profiles accept the new member paths. Historical records (ledger, audit packs, DECISIONS history, FILE_ACCESS_INVENTORY strace record) keep their original paths as evidence — this entry is their supersession note.
- **append_lesson** verifies historical append commits at the old journal path and new ones at the new path (standing rules-docs suite). Standing test `test_archived_toolchain_rules_not_live`: TOOLCHAIN/RULES absent, live files present, archive disclaimer present, no active doc cites the archive as live rules.
- Pre-existing, not caused here: legacy kit packaging was already stale at the parent commit (source-inventory lists 341 absent TOOLCHAIN/QUALITY paths; manager render stops on a missing Banner.jpg asset; 88 runtime pins already stale). Recorded, not silently regenerated beyond the files this move changed.
- active wording replaced: AGENTS/README/PROJECT/RULES/ADVISOR_START journal path; STAGE_RULES P4/X4/V3 sources; RUNBOOK/STORY_FORMAT/FROZEN_FORMAT_V1 citations; archive README disclaimer.
## 2026-12-11 — Flash advisory reaches main: producer, registry and release recompute agree

- **Defect (executed on E18).** The flash report-only demotion (owner ruling 2026-11-30) had landed only on the episode branch's producer: final_gates printed `flash=ADVISORY-FAIL` and exited 0, but release_check's checks-line parser accepted only PASS/FAIL pairs, so every flip-era release recompute refused with "duplicate or malformed check pairs (['flash=ADVISORY-FAIL'])" + "no verdict for final_gates.flash" — and the missing-verdict message unconditionally appended "(sync_offset needs --audio-master)", blaming a flag the command had supplied. On main the producer and registry still treated flash as a blocking core gate, so no consumer set agreed.
- **Fix at the root, every consumer in one round.** final_gates on main: `ADVISORY_CHECKS = {flash}` — the measurement runs, a failure prints `flash=ADVISORY-FAIL` plus the report-only detail, and never enters the fail list or exit code (a pass prints plain PASS; ADVISORY-PASS is not producer vocabulary). Registry: `final_gates.flash` role advisory, disposition advisory, blocks_today False. release_check: ADVISORY-FAIL parses only for an advisory/shadow-role registry entry and maps to the FAIL verdict — recorded in advisory_findings/non_category, deciding no category, never blocking release_ready and never reading as PASS; ADVISORY-FAIL on a deciding gate and ADVISORY-PASS refuse as malformed; a plain flash=FAIL is handled by the same registry role. The missing-gate hint names --audio-master only when sync_offset itself is missing. Honest numbers: **88 checks block release** (72 + 11 + 5), **95 block something today**, pinned in RULES C03 and the registry suite.
- **Audio-master wiring verified, not dropped.** set-visibility `--audio-master` → `_release_recompute_step` → `release_check(audio_master=…)` → `run_final_gates` → final_gates `--audio-master` was intact; standing tests now pin each hop (youtube_upload suite, release_check suite) so the wiring cannot silently regress.
- E18 branch, film and upload untouched; nothing scheduled or published by this fix; closed episodes never re-judged.
- active wording replaced: RULES C03 counts (88/95) and flash report-only clause; lean_contract registry flash row and count comments; final_gates flash docstring.

## 2026-12-11 — Legacy kit packaging inventory/locks regenerated (owner order: no postponement)

- **Rot, verified by execution** (worse than the archive entry's partial count): source-inventory listed 1,298 paths of which 682 were absent (341 TOOLCHAIN/QUALITY, 221 SYSTEM, 63 tests, 57 ARCHIVE legacy) and 625 actual TOOLCHAIN/root files were unregistered, so `profiles.inventory()` failed on the first missing path; runtime pins held 624 locks of which 180 pointed at absent files and 76 were stale hashes; modules.json carried 216 dead sources (incl. Banner.jpg/Logo.jpg — the whole SYSTEM/assets tree is gone, no copy in the repo) and 71 stale release hashes. Nothing in CI checked any of it, which is how it rotted.
- **Repair.** Inventory and package-membership regenerated from the actual tree (1,240 entries; existing classifications preserved, new production files runtime, tests maintenance); dead entries deleted. Runtime pins rebuilt from actual bytes (940 locks). modules.json dead rows pruned (756 → 540, expected_targets 1,048 → 769) and release hashes refreshed. Brand assets: Banner.jpg/Logo.jpg/Banner.previous.jpg references removed from BRAND_DIRECTION (files absent, nothing to restore from) and manager brand validation now iterates only declared assets. `profiles.inventory()` passes on the real tree (1,240 files).
- **Standing test** `test_packaging_inventory_and_locks_match_tree` in the CI rules-docs suite: inventory paths all exist, membership keys equal inventory, pins exactly cover runtime members with matching bytes/sha256, module sources exist with matching hashes, declared brand assets exist.
- **Not rewritten:** WORKING_RECIPE historical bindings still point at the deleted proven-svg package/lock under SYSTEM/assets — historical commitments are never recalculated (runtime_pins docstring); pins were rebuilt around them, and full package projection still stops there. Recorded, not hidden.
- active wording replaced: none (inventory/lock data + manager brand-asset loop).

## 2026-12-11 — final_gates binds from GitHub Actions; local whole-frame decode never blocks scheduling (owner order)

- **Owner order, verbatim:** «مگه قرار نشد از توان سیستم گیت‌هاب استفاده کنیم؟ الان که ریپو پابلیکه محدودیت سهمیه نداریم» — after E18 scheduling burned ~4.3 hours across three local set-visibility runs, each killed inside final_gates' whole-frame decode (the advisory flash leg alone measured 3792 s inside Actions run 48704744687; the film itself was owner-approved and untouched on YouTube: private, no publishAt).
- **Root cause.** The release recompute re-ran final_gates locally on the exact bytes even though the Actions render join had already run final_gates on those same bytes and printed `file_sha256=` + the verbatim `checks:` line in the run log. The local re-run duplicated CI evidence at VM speed, and long local jobs die on VM replacement — so an advisory check's decode blocked scheduling three times.
- **Fix.** release_check accepts an `actions_final_gates_evidence` verdict document: packet binding (episode/inputs_sha256/tool_commit), schema 1, positive run_id, conclusion success, film_sha256, plan_frames, and the verbatim checks line parsed by the same parser as a local run. The snapshot hash must equal film_sha256, plan_frames must equal the packet's, every final_gates id must be present, duplicates/malformed pairs refuse, a deciding FAIL refuses, flash=ADVISORY-FAIL stays advisory. Anyone with repo access can verify the line against the run log (`gh run view <run_id> --log`). With no evidence document the local re-run remains the route. The six release categories are unchanged; only where the final_gates measurement ran changes. Standing tests in release_check_negative_tests.py: honest evidence releases with a runner that raises if local decode is touched; wrong hash / missing check / no run_id / failed run / deciding FAIL / wrong plan_frames / wrong binding all refuse.
- **Standing rule.** While the repo is public and Actions unlimited, heavy whole-film measurement runs in Actions (render route already does); local whole-frame decode must never again block scheduling when Actions evidence exists for the exact film hash.
- active wording replaced: RUNBOOK publication paragraph + command comment ('final_gates re-runs on the exact bytes' / 'final_gates re-runs on the exact film bytes' removed, added as banned-string fixtures); youtube_upload recompute comment/help; release_check docstring re-run bullet. DECISIONS history (2026-12-10 flip entry) keeps its original wording as evidence; this entry supersedes it.

## 2026-12-11 — Release recompute packet assembly: three root-cause fixes found by E18 scheduling

- **Carve-out grandfather contradiction.** release_ready accepts a carve-out NOT_APPLICABLE under its registry na_allowed entry (production_line below episode 19, Batch 3), but release_check's problem list refused it unconditionally — E18, the first flip-era packet, could never release. The problem list now encodes the same grandfather rule.
- **Producer-record toolchain binding.** Verdict documents emitted mid-production (still_preflight record, check_render outcomes) carry the toolchain that ran them; later fixes during the same episode move the release binding, so tool_commit equality refused every such packet (E18 preflight e7853b52 vs binding 7f7ee69b) or invited re-stamping. Producer records now bind by episode + inputs_sha256 with tool_commit named; release-assembly documents (gating, conversion, generic, Actions evidence) keep full equality. Wrong inputs or an unnamed toolchain still refuse.
- **check_render Actions evidence.** check_render ran in the Actions render join on the exact film bytes (640 s, CHECK PASS, 0 blocking outcomes); its outcomes file was deleted with the run artifacts under the privacy rule, leaving the subordinate render_integrity verdicts unproducible locally without re-decoding. An actions_check_render_evidence document (packet binding, run_id, conclusion, film_sha256, verbatim log lines proving CHECK PASS + zero blocking outcomes) now supplies those verdicts, verifiable against the run log — same owner ruling as final_gates evidence above: heavy measurement runs in Actions, local decode never blocks scheduling.
- Standing tests for all three in release_check_negative_tests.py.
- active wording replaced: none (release_check behaviour + docstring only; RUNBOOK wording from the entry above already covers Actions evidence binding).

## 2026-12-11 — Caption binding spoken-stream reconstruction (E18 scheduling)

- **Defects, executed on E18.** (1) The alignment reader expanded token `words` spans as if they partitioned the narration; spans overlap where canonicalization rewrites earlier tokens, so E18 read 2070 word times for 2020 narration words and refused. (2) narration.md carries 274 header-note words + 7 markdown headings before/among the spoken text; caption validation mapped cue words from word zero. (3) The packet SRT carried tiling bounds (span_start/span_end), not the spoken cue bounds the contract requires — cue 1 [0, 4.70] vs spoken [0.16, 4.30]. (4) validate_srt's end bound was jointly unsatisfiable where alignment token times overlap the next sentence by more than overlap tolerance + construction bound (4 E18 cues).
- **Fixes at the source.** The reader recomputes spans with the producer's own canonical_spans, verifies the artifact token stream/spans against the sealed narration exactly, assigns each narration word the first timed token covering it, and returns the spoken stream (from the first timed word, heading lines excluded — E18 exactly the 1732 cue words). validate_srt's end lower bound follows the overlap clamp (next start + 333 ms). E18 captions.srt rebuilt with spoken bounds from the sealed alignment (same 103 cue texts, merge/extend floor logic); the served track is updated to the same bytes before scheduling.
- Standing tests: test_youtube_upload CaptionTests spoken-stream fixture (header + heading + overlapping span), test_publication_step overlapping-spoken-spans clamp.
- active wording replaced: none (behaviour + comments only).

## 2026-12-11 — Era deletion program opened; E2/E9/E10 disposition; family 1: attestation era deleted

- **Gate conditions now met.** E18 is scheduled (2026-12-17) and closed/frozen hash-only (15 closed packets: E1, E3–E8, E11–E18), so the Batch D3 stop conditions are discharged. The program deletes pre-E19 era branches family by family, one commit per mechanism family, CI green after each before the next; end state is one E19+ ruleset plus the hash-only closed verifier. E19 (in production on episode/e19) is not touched and its sealed verdicts are preserved: every collapse keeps the E19-side semantics exactly, and identity-less open records fail closed under the one ruleset (the Batch D3 boundary map's deliberate decision).
- **E2/E9/E10 disposition (ruling recorded).** E2 (The Debt Payoff of 1835), E9 (Closing the Gold Window, 1971) and E10 (Silver Thursday) are published (series catalogue, video_id present) with no episode-state record anywhere — they predate the state system. Nothing re-judges them: there is no record to hash-freeze, no seal to re-derive, and no record is minted for them retroactively. They do not block era deletion. If a record-less episode directory is ever gated, the legacy-marker / fail-closed absence route is the only surface, exactly as today.
- **Family 1 — attestation era deleted.** Zero attestation rules block in the one ruleset, so the era machinery that decided WHEN an attestation line was demanded, deleted or excused is gone: `CONVERTED_ATTESTATION_FROM_EPISODE` (+ per-rule M1 table + `converted_attestation_from_episode`), `LINE_COVERED_ATTESTATION_FROM_EPISODE`, `ADVISORY_ATTESTATION_FROM_EPISODE`, `RULE_EFFECTIVE_DATES`/`RULE_EFFECTIVE_FROM_EPISODE`/`_rule_binds`, `NA_FORBIDDEN_*`, `NA_NEVER_RULES`, and the attestation-only `_na_register_errors`. `_attestation_coverage_errors` is now the refusal itself: absent/empty `attestations` passes, any line (done/na/waived, machine/line/advisory/unknown) is refused at every episode number and date. The classification tables (converted/line-covered/advisory + reasons) stay — they name WHY each former rule needs no tick and pin STAGE_RULES tags. The exceptions-register waiver authority (`_waiver_errors`/`_applicable_rows`) stays for the checks that still name rows (line items, T6/X8, D6/D15, backfill). `status()` no longer re-derives rules against a closed packet (hash-only, like verify). Era-pinned tests retired/rewritten case by case; real closed records (E1/E6/E7/E8/E11) now assert the hash-only route instead of direct rule re-derivation. Registry counts unchanged: 88 block release, 95 block something (`stage.attestation_coverage` still blocks — it now blocks an attestation line's presence).
- active wording replaced: STAGE_RULES enforcement header ([attestation]/[line]/[advisory] + na paragraphs); episode_state header stage-rules/waiver paragraphs; scripts/episode_state.py --attestations help; lean_contract attestation_coverage note.

## 2026-12-11 — Era deletion family 2: governance + markerless grandfathering deleted

- Deleted: `LEGACY_CUTOFF`, `GOVERNANCE_CUTOFF` and its aliases
  (`D6_MACHINE_FROM`, `D15_MACHINE_FROM`, `TTS_JOURNAL_FROM`),
  `_is_governed`, `_markerless_governed`, `_uses_waiver`, the
  markerless grandfather exit in `stage_rule_errors`, the
  `legacy-recorded` status, and the gating producers' legacy
  vacuity. Applicability keys to the first seal at every date;
  the backfill refusal, D6/D15 machine rules, TTS journal
  binding, alignment/repair bindings, D6 trust era floors and
  the X7 quote-plan regime bind every open entry.
- Markerless open records are judged by the one ruleset and
  recording into one stamps the marker; the shipped markerless
  packets (E3/E4/E5) are closed and hash-only, so no sealed
  record is re-judged. E19 (identity-bound, marker present,
  seals current) is unchanged in every verdict.
- Era-pinned tests retired/rewritten case by case: pre-cutoff
  D6/D15/journal/quote-plan exemptions now assert the rule
  binds at every date; the E7/E8/E9 voice-shape grandfather
  tests are deleted (E7/E8 closed hash-only; E9 has no record
  and nothing re-judges it, per the family-1 disposition).
- active wording replaced: episode_state header (markerless +
  waiver + date-governance paragraphs), `stage_rule_errors`
  docstring, gating-producers header, docs/STAGE_RULES.md
  applicability bullets. The legacy-no-record marker mechanism
  (`LEGACY_MARKER`) is retained for now: it is the fail-closed
  surface for a record-less episode directory, named in the
  E2/E9/E10 disposition.
- Completion (CI 48832136554 red on a9c1e522): the
  acceptance fixture `test_auto_audio_route.gate_record`
  modelled a legacy-era record with no episode identity;
  under the one ruleset it failed the production line
  closed. The fixture now carries its legacy identity
  (`e17-synthetic-fixture`) — the record it models was
  always a pre-line episode. No verdict code changed.
- Completion, second half (CI 48835551583 still red):
  with identity present the comparison entry then failed
  the backfill check closed — it carried no declared
  date or first seal. The fixture entry now carries
  both (2026-11-20), the shape a sealed entry reads.
- Completion, third half (CI 48837210121 still red):
  identity `e10` also made the synthesis ceiling read
  the legacy tier (episode key below single-take), so
  the current-era flip never fired. The fixture identity
  is `e17`: pre-line and pre-audit-seal, post-single-take.
- Completion, fourth half (CI 48838448799 still red):
  `e17` also made the ceiling single-take at the legacy
  stage, so the legacy two-part plan never formed. The
  fixture identity now follows the voice seal's era:
  `e10` for a pre-single-take seal, `e17` after it.


## 2026-12-11 — Era deletion family 3: pre-E15 era gates deleted

- Deleted, collapsing each check to bind every open entry
  (closed packets hash-only, E19 verdicts unchanged):
  cold-review cutoff (E6), stills-review cutoff,
  text-lock evidence era (E7), the V1 machine-rule
  binding table (E7), the single-take era and the legacy
  five-request ceiling (E11; `MAX_SYNTHESIS_REQUESTS`,
  `front_audio.synthesis_ceiling` is now always 1 and
  the legacy two-part TTS split in `front_text.tts_parts`
  is gone), the alignment-binding adoption date (E11),
  and the D12 measurement era (E14; samples are measured
  for every open scene_sample entry).
- Era-pinned tests retired/rewritten case by case: legacy
  multi-main voice shapes now block, cutoff tests assert
  the gate binds at every date, and scene_sample fixtures
  bind a real D12 samples kit (encoded once per process).
- active wording replaced: episode_state header
  (cold/stills/evidence paragraphs), STAGE_RULES D12
  applicability + rule-applicability bullet.
- Completion (CI 48846526942 red on 3c79d0a8): the
  acceptance suite still pinned the legacy two-part TTS
  split (test_tts_two_only_at_beat_boundary_byte_exact now
  asserts the single-take refusal) and the EP2 handoff
  baseline hash (re-pinned after entry-by-entry verification:
  34 of 36 entries byte-identical to K25, size unchanged;
  only the manifest producer fingerprint moved with the
  deliberate front_text/front_audio edit).


## 2026-12-11 — Era deletion family 4: E15-era gates and date-boundary bindings deleted

- Deleted, collapsing each check to bind every open entry
  (closed packets hash-only, E19 topic verdict verified
  unchanged under the new code): the sample-path era
  (sample-stage web review removed at every date, recorder
  and verifier both refuse a bound cold/stills review at
  scene_sample; completion manifest mandatory), the
  rootfix binding era (zoom/EndCard layer verdicts,
  receipt-tool hashes and the catalogue hash mandatory),
  the factual-review topic-date era (D16 always), the
  determinism era (F9 in episode_state and the
  render_chunks spot-check blocking for every record),
  the production-catalogue marking era (topic recording
  always carries the catalogue pair, binds the canonical
  catalogue and a distinguishing topic token), the
  audio-seal era (audio-denylist PASS required at every
  full_render), the proof era (A4 always; the library
  release-date table is gone), the final-gates era
  (machine run record bound at every full_render), the
  repair-log binding date (hash-bound always, bare
  reference fails closed), and the coded relocation
  exception for absolute voice bindings (register row W5
  deleted with it; an absolute binding path is the
  ordinary escape error). `_era_reached` is deleted —
  no date/episode era helper remains for these families.
- Era-pinned tests retired/rewritten case by case;
  fixtures now carry the current writer's shape
  (catalogue marking, receipt/face/rootfix/audio
  preflight, factual pass, signed final-gates run
  record) instead of pinning seals into a dead era.
- active wording replaced: episode_state header,
  STAGE_RULES T5/D16/F9 applicability, CLI help,
  lean_contract F9/A4 notes, endcard_check header.

## 2026-12-11 — audit-proven escapes fixed (owner forwards)

External audits executed against 9a792696 proved escapes;
every successful attack is now a standing test.

- Stale topic order deleted from the growth plan (the
  2026-12-10 ordering directive and the order/angle verdict
  naming dropped topics); the guard test now judges
  directive paragraphs, not two exact fragments, and the
  audited text is its fixture.
- Hand-closed bypass closed: scheduled closure proof
  requires video_id + publish_at read-back in the
  catalogue (publish_date alone proves nothing; E16/E17/E18
  catalogue entries now carry both). From episode 19
  closure requires every stage sealed and final_package's
  production-line checklist ticked with preserved evidence.
- E18 record note, plainly: its cold_review triage_ref
  (build/cold-review-triage.json) and gate4-factual-pass.md
  do not resolve to files in the main packet copy; the
  closure hash covers stage artifacts, not those triage
  references. E18 is closed and hash-only; the gap is
  recorded here, not repaired by rewriting a closed packet.
- Dead era references repaired (_is_governed callers),
  _artifact_path refuses a missing artifact name instead
  of crashing, and the positive one-renewal-row register
  test is restored.
- Fabricated-source escape closed: every X8 source binds a
  fetch-provenance record from scripts/source_fetch.py
  (url, http_status, response_sha256, snapshot_sha256,
  fetched_at); hand-placed snapshots refuse. Demand
  artifacts carry producer provenance (tool, inputs,
  inputs_sha256, produced_at); hand-written gate1 JSON
  refuses. Standing tests carry the audited fixtures
  (invented loc.gov item, made-up archive domain,
  hand-written demand item).
- active wording replaced: growth-plan ordering directive
  and verdict deleted; STAGE_RULES T6/X8 provenance wording;
  closed-packet proof wording in episode_state header;
  EndCard raw-title character rule (& and ' legitimate);
  comparison recognizer gains bare scaled-figure "more".


## 2026-12-11 — Era deletion family 5: flip/audit era deleted (record restored)

- This section was deleted by the audit-fixes landing
  (b9ae7582, based on family 4) and is restored here
  verbatim in substance; the family 5 commit is a813748b.
- Deleted, collapsing each check to the E18 flip/audit
  form for every open entry (closed packets hash-only;
  E19 line semantics unchanged): V1 take count, D15
  asset-mix, F8 stills review and F9 determinism are
  advisory at the seal for every open entry (producer
  checks still measure/report; F9 still blocks at the
  render join; D14 scene_sample stills refusal stands).
  No named cold/stills review route is mandatory — any
  independent route counts. Audit seals bind every open
  entry: comparison typed transcript+comments evidence
  (any-artifact form at family 5; the per-competitor
  floor is family 6), final_package F7 cold-review
  evidence, structured JSON triage and triage_sha256
  always; free-text triage issues no verdict.
- YouTube publication: the legacy sealed route and the
  Gate-5 ruling route are deleted; package QC/rights/
  repair-note fields are inert at the upload boundary.
  The release recompute, catalogue step, bound captions
  with read-back and the publish-at slot are mandatory
  for every packet. The gating producer's M1 vacuity
  below the audit era is deleted.
- Preserved exactly: journal/count agreement and repair
  adjudication still bind at the voice seal. The V1
  block's repair-log presence check went with the count
  block; a hash-bound log's structure still binds when
  present, and the production-line single_take item is
  the deciding form.
- CI 48854552050 on a813748b was red in acceptance only:
  one test (test_long_narration_refused_single_take)
  whose comparison fixture carried no M1 evidence. The
  completion landed as audit fixes 4 (3bcd1aa6,
  synthetic M1 evidence) and family 6 carries the
  fixture to the per-competitor floor + line form;
  no pin was chased on red main.
- active wording replaced: STAGE_RULES
  M1/V1/D15/F7/F8/F9, lean_contract D15/F8/V1/F9/M1/
  catalogue notes, episode_state and youtube_upload
  headers/help.

## 2026-12-11 — Era deletion family 6: E19 line era deleted

- Deleted, collapsing each check to bind every open
  entry (closed packets hash-only; E19 semantics
  preserved exactly): the production-line checklist,
  T6 demand evidence, X8 claim verification and the M1
  per-competitor floor bind every open entry; the
  episode/date era keys and `_episode_era_binds` are
  gone. The gating producers' below-19
  NOT_APPLICABLE forms are deleted, and the registry
  `na_allowed` grandfather entries for X8 and
  production_line are removed — NOT_APPLICABLE there
  now refuses release.
- YouTube publication: the line-enforced publish path
  binds every packet (every stage checked under current
  rules; pre-final caption binding through full_render);
  the hash-only-only publish branch and the line-era
  keys are deleted. Catalogue disagreement blocks every
  packet before any visibility change.
- Release check: typed owner approval (verbatim owner
  message + parseable date, cold pass independent of
  the approver) binds every packet; the below-19
  who-string identity form is deleted.
- Recorder completion: `record_stage` and the CLI now
  accept `comparison_evidence` / `claim_verification`
  (core kwargs, `--comparison-evidence` /
  `--claim-verification` JSON files) — the seal demanded
  entry fields no writer could set.
- Closure proof is not an open-entry era gate: packets
  closed before the line existed stay hash-only, while
  a packet closing from episode 19 must prove every
  stage sealed and final_package's line checklist
  ticked (hand-closed bypass, audit 2026-12-11).
- Remaining era-shaped branches, named honestly and
  NOT deleted by this family: validate_shotlist
  designated/coverage/banned (15), licence completeness
  (14) and licence locator (18); spec-parity (15);
  lean_contract structured-shape episode>=18;
  episode_state face/receipt content-shape regimes.
  They are producer/content-shape regimes, not stage
  seal eras; deleting them is a separate family.
- active wording replaced: STAGE_RULES production
  line/T6/M1/X8 and attestation applicability,
  PRODUCTION-LINE header, lean_contract T6/X8/line/
  M1-floor/catalogue notes, youtube_upload and
  episode_state headers/help, CLI help.

## 2026-12-11 — Red-team round: five executed hole classes closed

Owner-commissioned red-team against main 2d8a1a6 (five
reports, executed evidence; second report added excerpt
binding, closure stage rules, guard 11/11, extra
comparisons). Every attack is a standing test in
scripts/test_redteam_20261211.py (CI unit suites) or
scripts/test_analytics_checkpoint.py (guard).

- X8 provenance: final_url must land on the same
  registrable domain as url (explicit allowlist
  _SOURCE_REDIRECT_ALLOWLIST, empty today);
  fetched_at must be in [2020-01-01, verification date + 1d];
  provenance records excerpt + excerpt_offset —
  non-excerpt snapshot must equal the response hash,
  excerpt must carry the offset source_fetch.py verified
  at fetch time (excerpt bytes occur verbatim in the
  response, else the tool refuses and writes nothing;
  derived OCR/PDF text binds as transcription over a
  full-response snapshot, never as excerpt). One fetch
  replayed under a different url, or one provenance
  artifact bound to two sources, refuses. One document
  cited for several claims (same url + response,
  distinct excerpt rows) stays legitimate — E19's
  statute-PDF rows are that shape.
- Closure (episode 19+): full stage_rule_errors on
  EVERY stage (dummy stages refuse), no waived
  final_package item ever closes, catalogue video_id
  must be 11-char format and unique across published
  AND scheduled, scheduled publish_at must parse,
  agree with publish_date (±1d) and not be past, and
  the catalogue id must match the packet's own
  publish_scheduled evidence id. Catalogue consistency
  judges the same format/uniqueness/publish_at rules.
- Stale-order guard: aliases (1873 panic, Long
  Depression, 1st Bank, Bank of the United States,
  1819 credit contraction, free silver, bare S&L,
  savings and loan, Cross-of-Gold), triggers (lineup,
  up next, production schedule, closing card/slate,
  final screen, slate, sequence), context across
  blocks (trigger heading governs the following
  list/table; bare short-line ranked lists and
  rank/slot tables are orders), exemption only from a
  dropped/superseded marker in the same sentence
  before the topic ("historical" exempts nothing).
  Scan widened from 3 docs to every top-level live
  doc; history/log files exempt by name. The growth
  plan's replaced 2026-12-10 ranking paragraph was
  deleted, not exempted.
- Demand producer: producer block carries
  payload_sha256 over the whole artifact minus the
  producer block (yt_revival.seal_producer); copied
  producer over invented items refuses. Autocomplete
  suggestions must contain the exact target query —
  stem replay for another query refuses.
- Comparisons: half again as much, a third/quarter
  more, rose by X, X million dollars more, more than
  X, quadrupled, N times larger, one-third larger,
  fifty percent higher, another/an extra X, N-fold,
  X on top of that — all recognized, all fail X3
  unaccounted.
- Residuals, stated plainly (no pretending signature):
  provenance and producer hashes are UNKEYED. A forger
  who fabricates a whole internally-consistent record
  (invented URL, snapshot, provenance with matching
  hashes, excerpt_offset, payload rehash) still passes
  the offline validator. What changed: partial
  forgeries, swaps, replays, cross-domain redirects,
  impossible dates and copied-producer payload swaps
  refuse; a full forgery must now be consistent across
  every bound field, and a re-fetch comparing
  response_sha256 + excerpt_offset (source_fetch.py)
  audits any record against the live source — that
  re-fetch is the authenticity check, run where
  feasible, not the offline seal. Likewise a
  format-valid 11-char id of a Short or another
  channel's video is indistinguishable offline;
  catalogue uniqueness + format + publish-evidence
  binding close the executed shapes, and identity
  against YouTube is the publication read-back's job
  (channel_read_back), not the closure validator's.
- E19 migration (branch not touched here): demand
  artifacts need payload_sha256 (re-run the three
  gate1 scripts), provenance records need excerpt +
  excerpt_offset (re-fetch; PDF-derived text snapshots
  become full-response snapshot + transcription), and
  narration re-checked 2026-12-11 against the widened
  recognizer: three phrases recognized, all three
  already declared in its claim verification.
- active wording replaced: STAGE_RULES T6 producer
  record and X8 provenance record; growth plan
  replaced-ranking paragraph deleted; ci.yml unit
  suites add scripts.test_redteam_20261211.

## 2026-12-11 — Red-team round 2 fixes (against e9405fd1)

Owner commissioned («ادامه بده» after the fetch-output
security notice stopped two agents; that notice was
external content, not an instruction). Every executed
round-2 attack is a standing test in
scripts/test_redteam2_20261211.py (CI unit suites):

- Empty stages: seven empty-dict stages closed E19
  (`if not entry: return []`). A present empty stage
  entry now refuses in stage_rule_errors and at
  closure; absent remains the caller's existence check.
- Cross-stage identity: titles/query rewritten to
  another topic passed while topic said Greenbacks.
  Closure now judges one identity across topic query,
  comparison titles file (stated query + title subject)
  and final_package studio read-back title.
- Timestamps: fetched_at/publish_at judged by UTC
  instant with explicit timezone required; naive
  refuses; same-day past publish_at refuses (closure
  and catalogue, `now` injectable).
- Domains: shared-hosting suffixes (github.io,
  amazonaws.com, ...) and generic ccTLD second-level
  suffixes (gov.au, com.cn, ...) no longer collapse
  tenants; non-ASCII hosts refuse (Cyrillic lookalike
  in both fields passed before).
- Foreign channel: studio_order producer requires
  channel_id UC60bHFNe0g4hlUEC1dyTdog and
  duration_seconds > 180; studio_readback now records
  contentDetails duration. A Short or another
  channel's video refuses offline.
- Stale-order guard: scan widened to root docs, docs
  recursively (archive/ledger history exempt by
  location) and non-test script comments; aliases add
  1873 crash, Hamilton's bank, 1819 crash, Bryan's
  1896 speech, thrift crisis, Jay Cooke; trigger
  context survives a short prose buffer before a
  list/table; exemption only when negation governs
  the topic clause and no live marker reinstates it.
- Comparisons delta frame: nearly/almost/close to
  double-twice, up by half, fell short by, shy of,
  two-thirds of, for every dollar, less than/over/
  above X, cut in half, surged/swelled/ballooned by,
  X higher/greater/beyond/added (incl. had been
  added), rose by roughly/some X, unhyphenated
  ninety nine, 1.5x — recognized; plain-prose
  controls unflagged. E19 narration re-checked:
  same three phrases, all already declared.
- Residual, honest: unkeyed hashes still cannot prove
  authenticity offline — a fully consistent
  fabrication of provenance or demand payload passes
  the offline validator. The authenticity check is
  now a runnable tool step:
  `scripts/source_fetch.py --verify PROVENANCE
  --snapshot SNAPSHOT` re-fetches and compares
  response_sha256, final_url, and excerpt at its
  recorded offset (exit 1 on mismatch). A changed
  live page proves change, not original fabrication;
  demand payloads likewise need a live gate1 re-run
  to audit. Run --verify on claim sources before
  text lock / at closure where feasible.
- E19 migration (branch untouched): studio read-back
  must be re-taken with duration_seconds + channel_id
  (new studio_readback producer); provenance
  fetched_at must be timezone-aware (source_fetch
  already writes UTC ISO); titles file stated query
  must equal topic query (it does); narration
  unchanged.
- active wording replaced: none beyond code/docstrings
  above (stage_rule_errors empty-entry refusal,
  cross-stage identity at closure, UTC-instant
  timestamp judging, domain suffix/non-ASCII rules,
  studio_order channel/duration, guard scan/aliases/
  exemption, delta-frame comparisons, source_fetch
  --verify); ci.yml unit suites add
  scripts.test_redteam2_20261211.

## 2026-12-11 — Simplification program (owner-commissioned audit)

- Dead weight deleted with scratch/CI proof: FILE_ACCESS_INVENTORY,
  orphan v211/non-CI test scripts, redteam_fixtures, docs/audit +
  docs/evidence, repo skills/ (custom skills live in workspace),
  stale legacy docs. Ledger closed packets NOT wholesale-deleted
  (hash-bound); orphan transcripts proved referenced, kept.
- T6: one strong signal blocks (outlier + exact query);
  autocomplete/Trends advisory. Proven-audience floor in code:
  any comparable >=45,000 views, or small-channel outlier
  >=20,000 views at >=3 views/subscriber (queue gap: kept min
  47,412, dropped max 41,639).
- Thumbnails 3->1 (owner «اوکی یدونه کن»): one title + one
  thumbnail default, Flow 1 prompt x4, typeset exactly
  1280x720, validator >=1280x720 decodable everywhere; three
  concepts + Test & Compare only at >=3,000 expected
  impressions. E19 ships its best of three, no rework.
- Competitor cap 5 relevant + 2 outliers; comment
  permitted_fallback accepted at seal; preflight once at
  episode start + on friction; distribution station advisory
  (Shorts + seeding + 48h metrics), never a release blocker.
- Freeze: no new checks/audit rounds until day-30 checkpoint
  2027-01-09 except demonstrated correctness/security.
  Effort ~70% topic/packaging/distribution.
- Counts: current honest counts are 88 block release / 95
  block something (RULES C03, registry-pinned); older 89/96
  entries above are historical, superseded.
- active wording replaced: RULES C01/K24/K25/S41,
  PRODUCTION-LINE demand/competitor/title/thumbnail +
  distribution station, STAGE_RULES T6/M1/P4,
  thumbnail-policy rewritten single, RUNBOOK publish/hash-only,
  story_craft owner-approval, DISTRIBUTION font/execution,
  yield-ledger E18 pending; code titles_3/thumbnails_3 ->
  title/thumbnail, T6 floor, competitor cap, comment fallback.

## 2026-12-11 — Closed packets pruned to summaries (owner-approved)

Owner approved («بله») after asking what use closed-packet checks are: none for re-judging; only evidence matters. Full closed packets (E1, E3–E8, E11–E18), the rest of `docs/ledger/task/`, and `docs/archive/` moved out of the main tree; bytes preserved at tag `archive/closed-packets-2026-12-11` (commit 0153ff27). Main keeps one compact evidence summary per closed episode in `docs/ledger/closed/e<N>.json` (licence entries, claim sources, film hash where recorded, video_id, publish date, per-file SHA-256 manifest) and `docs/ledger/closed-packets.json` v2 binds each summary by hash. Proof for a pruned entry = summary hash + catalogue publication record + manifest naming the record, and the packet must be absent from the tree; a plain-string entry remains an in-tree closed packet proving seal chain + publication (the E19+ closure path before its own prune). Closed packets are never re-judged against gate code. Test fixtures that used real packets now use `scripts/fixtures/closed-packets/` (E17 packet copy, E8 shotlist/pool, E1 final-package record).
- active wording replaced: RULES C03 / RUNBOOK hash-only sentences; rules-docs classification and archive assertions.

## 2026-12-11 — Simplification round 2, late-audit fixes

(1) Yield-ledger sunset is code: `--closed-through N` at Episode 20 close marks every zero-confirmed-catch check DELETE-BY-SUNSET (claim/licence exempt), exposures/minutes notwithstanding — retirement is possible; before the sunset the completed-row rule stands. Ledger regenerated closed-through 18 (E18 no longer pending). (2) Duplicate rule homes → pointers: cadence only in RULES C16, Test & Compare threshold only in RULES K24, reading order only in AGENTS.md. (3) Vague terms operationalized: independent cold reviewer = different model/account than the producer (code refuses producer-as-reviewer); expected impressions = (28-day channel impressions / 28) x 14 from Analytics. (4) Shorts producer built: `scripts/make_short.py` cuts a 1080x1920, 25–40s Short from the film (verified on synthetic film); upload lane already existed. (5) `TOOLCHAIN/START.md` is a pointer; DISTRIBUTION.json already corrected. (6) Toolchain freeze stated honestly advisory in RULES C03 (122 commits landed inside the E18 window; no code enforces it). (7) `content_gap` + `angle_hook` block at the comparison station (21 enforced line items) with structured `content-gap.md` / `angle-hook.md` evidence; seeding/distribution stay advisory. E19 migration: add those two files before comparison seals.
- active wording replaced: RULES C03 sunset/freeze, K24 threshold formula, A15 independence; PRODUCTION-LINE advisory list.

## 2026-12-13 — Two Shorts daily; decorative images banned; commercial motion always (owner orders)

Owner orders 2026-12-13: two different Shorts every day (16:20 + 20:20 America/New_York), new moments even from covered episodes, superseding one/day; decorative/atmosphere images banned entirely (image only for the named person/place/document/object in that line, abstract lines get diagrams); commercial scene-as-event motion graphics always (animated SVG/icons, data visualization, 2.5D, camera, transitions), visuals equal story, never below owner-approved samples. Wired: youtube_upload Shorts lane accepts both slots (distinct slots coexist, duplicate/off-slot/third refuse), RULES C16/S23/S24 + CHANNEL/CAPABILITIES/RUNBOOK/PRODUCTION-LINE wording replaced in the same sweep.
- active wording replaced: RULES C16/S23/S24, CHANNEL visuals, CAPABILITIES/RUNBOOK/PRODUCTION-LINE Shorts cadence.

## 2026-12-14 — Episode closed = approved + scheduled; sunset executed; last 7 suites wired (owner correction)

Owner correction 2026-12-14: «اون ۷ مورد رو معطل نکن. ۲۶۹۷ بار گفتم ویدیویی رو که تایید کردم رفته در یوتیوب اسکجول شده یعنی پروندش دیگه بسته شده.» Episode 20 was owner-approved and scheduled 2026-12-12, therefore closed; publication day (2026-12-22) does not keep it open. The prior report wrongly treated E20 close as future and stalled the sunset and the 7 unwired suites on it.

(1) Closed definition one-home in RULES C03; catalogue maintenance, closed-packets comment and RUNBOOK episode-close wording replaced in the same sweep. (2) Sunset executed at E20 close: yield ledger regenerated from E19+E20 run records (24 records, closed-through 20). The literal 2026-12-11 predicate marked 105/132 checks DELETE-BY-SUNSET including 69 release blockers — deleting them leaves categories with zero deciding members reading vacuous PASS, so the predicate now deletes only non-blocking shadow/advisory/operational rows with zero confirmed catches and zero unconfirmed FAILs (claim/licence, deciding, precondition, carve-out, bookkeeping exempt by construction); 25 rows carry a registry `sunset_keep` executed reason (live producer/enforcement a row deletion would not remove) and read KEEP in the ledger. Deleted: `final_gates.flash` entire leg (owner closed the topic 2026-11-30; spec group, flash_check.py and registry row gone, legacy flash= pairs accepted-and-dropped by release_check), duplicate rows `stage.m1_comparison_floor` (counted at m1_comparison_evidence) and `upload.release_record` (enforced at F7/release_check). Registry 132→129; release-blocking 90 and blocking-something 97 unchanged. (3) Zero unwired suites: check_render_outcome, text_fit (node), text_completeness (F1 fixture calibrated to the text's own ink, not the bbox), text_scan (tesseract) wired into the catcher loop; render_pipeline own step (legacy determinism expectation repaired to the era-deletion gate); edge_grid_negative in the edge-grid job; docpage_motion own job with the bootstrap Remotion tree. E22 remains halted by owner order until corrections complete; E21 film/branch untouched.
- active wording replaced: RULES C03 (closed definition, sunset, flash), PROJECT advisory count, RUNBOOK episode close, catalogue maintenance, closed-packets comment, ci.yml unwired note.

## 2026-12-14 — doc_drift_check + shortcut_debt restored from git history (owner order)

Owner asked whether the files deleted in cleanup could be copied back from the GitHub archive; yes — git history is the backup. `scripts/doc_drift_check.py` restored byte-exact from `666d206f^` (deleted in Simplify3) and `scripts/shortcut_debt.py` byte-exact from `99723116^` (deleted in Audit cleanup 2). Root cause of the break: both were classified dead by in-repo reference scan, but their consumer lives outside the repo — cron `weekly-doc-drift-shortcut-debt` runs them weekly against origin/main (recorded 2026-12-10, missed by the deletion scan). Deletion scans must check external cron consumers, not only in-repo references. Restored run on main: doc_drift 17 docs, 3 current / 7 stale / 7 can't tell; shortcut_debt 0 markers, 0 no-trigger. Neither script is broken or obsolete; no code change was needed.
- active wording replaced: none (scripts restored byte-exact; consumer cron weekly-doc-drift-shortcut-debt recorded).

## 2026-12-14 — P0 permanent restoration wiring (owner «ادامه بده»)

Root-system wiring, not E21-only; correctly-retired items stay retired (per-section narration direction, SFX, horn, directing_inputs — legacy handoff only). (1) Hybrid Shorts producer ported into the repo (`scripts/make_short.py`: whole film frame uncropped on the 1080x1920 canvas, hook from t=0, large narration text from episode cues, 25-40s, produced file probed; the centre-crop/no-text form deleted) and `docs/shorts-registry.json` gets ONE writer (`shorts_registry.add_entry`, wired into `youtube_upload shorts --registry`; duplicate id/date+slot refuses before upload). (2) Planted-defect suite `scripts/test_planted_defects.py` wired in CI (plus the previously unwired `test_publication_step`); frozen-format catcher suites were already all wired. (3) Image enforcement from E22 (E21 open packet not re-judged, closed never): identity read + audit PASS, narration line, named subject (decorative refuses), depicted period vs line year (silent anachronism refuses), licence provenance required from the original source page (Arkivism provenance refuses) — scene seal + design-time validator. (4) Analytics already pulled views/watch/subs automatically with impressions/CTR Studio-only; added the distribution-row producer (`scripts/distribution_record.py`, built from the day-2 pull, never hand-typed, no proxy) and strict `--studio-json` key validation before the 2026-12-17 day-7 checkpoint. (5) Producers: publication package (round-trips through the upload parser), listening record (measured + join listen-through, bound at the voice seal from E22), music bed build (rotation tracks covering the whole film, silent tail refuses), thumbnail proof (image+prompt+title bound, tick binds it from E22).
- active wording replaced: RUNBOOK Daily Shorts + Tool wiring, PRODUCTION-LINE images_licences/thumbnail/listening/previous_distribution.

## 2026-12-19 — Six gates decide release; registry ratchet deleted (owner approved «تایید»)

Owner approved the شورا outcome: only six gates block release — claim/source correctness, per-image permission, design-time framing, word-sync, film integrity, final viewing. Only each gate's core evidence checks decide that gate (17 checks); every other check (subordinate, precondition, carve-out, bookkeeping, advisory, shadow, operational) runs and is reported, never blocks release. Deleted, not added: the `blocks_today` registry field, `blocking_today_ids()`/`flip_blockers()`, the published blocking counts, the demotion procedure, and the yield-ledger sunset role/disposition exemption. A gate with no core evidence reads INCOMPLETE, never vacuous PASS. Face occlusion, eye framing and clipped single-line text are core framing/integrity evidence (owner/شورا-named viewer-breaking). Supersedes the 92-blocking-checks wording in RULES C03 and the tiering count as the release rule; active wording replaced in RULES C03, STAGE_RULES, PROJECT.md in the same sweep.
- active wording replaced: RULES C03, STAGE_RULES release authority + F5, PROJECT.md six-gates line. Superseded phrases removed: "92 checks block release", "plus preconditions and carve-outs".

## 2026-12-19 — Six-gate core set reconciled from four external writings

Hark, Gemini Neon (Task), AWS Quick and Opus (ML.ai) wrote the patch first (owner rule, 2026-12-19); implemented here. Core evidence is now the frozen 42-check CORE_IDS set in lean_contract.py: claim coverage/banned/value-text/mechanism/rendered-string/display-precision/X3/X5/X8/D16, licence asset existence/binding/credit, framing zoom/face-in-frame/eye-top/S6/chart-margin/geometry/credit-legibility, word-sync ASR/text-fidelity/narration binding+coverage/first-reveal/sync-offset promoted from subordinate/shadow; loudness demoted to advisory with style/bookkeeping. Core NA/missing/wrong-origin/synthesized Actions PASS refuses; owner message must be affirmative with matching identity (authorship residual: no signed channel, cannot be cryptographically proven); proxy review needs recorded lineage. Non-core FAILs report only at release, render, seal, upload and evidence consumers. Supersedes the 17-check core count in the entry above.
- active wording replaced: docs/RULES.md C03 (core wording superseding the earlier count). Superseded phrases removed: "17-check core".

## 2026-12-19 — Six-gate fix round 2, cluster C: captions + Studio read-back keep blocking

Under the six-gate rule the release-evidence gate demotes the samples binary, text-overlap report, catalogue/endcard hash and thumbnail hash to advisory warnings. Captions hash/cue-count and the Studio read-back KEEP blocking explicitly: captions are viewer-facing text and the read-back is publication truth, both under the film-integrity gate. The Actions-evidence bypass in release_check is deleted (final_gates always re-runs locally on the immutable snapshot with --require-film-checks; check_render verdicts only from its origin-bound producer record); the proxy-review allowance stays with lineage plus the proxy file present hashing to the lineage. Cadence slot refusal in youtube_upload publish_at validation is NOT demoted by this round — it conflicts with a pure six-gate reading and is reported for an owner ruling, unchanged.
- active wording replaced: docs/DELIVERABLE-SPEC.md black-event threshold + TOOLCHAIN/FROZEN_FORMAT_V1/src/deliverable-spec.json black values (0.15 s fail / 0.05 s detect); docs/RUNBOOK.md Actions-evidence route. Superseded phrases removed: "local whole-frame decode never blocks scheduling", "actions_final_gates_evidence document among".

## 2026-12-20 — Six-gate fix round 3: external attack + CodeRabbit closures

Four external writings (Neon Task, Hark, Opus, AWS Quick) plus CodeRabbit CHANGES_REQUESTED on fd1d5dda attacked the CI-green head 49775760; confirmed leaks/over-blocks closed here. Core set is now 50: stage.production_line (licence), preflight.window_gates (readability), check_render I map-route and K mech proofs promoted core; section D highlight stays subordinate (false-positive history, band-off map advisory). D16 legacy is episode era (<22) only; check_render outcomes bind artifact_sha256 + overall/exit shape; triage OPEN/DEFERRED/unknown and critical/high/blocking severities refuse; bound-preflight core check_verdicts refuse at sign/seal; owner negatives include contractions and Persian forms; conversion judged hash binds packet bytes and core FAIL exits nonzero; gating evidence typed as inputs hash no longer skips packet binding; proxy duration is probed, never typed; counter_film FAIL refuses release and counter inputs hash-bind from the release record; samples-kind record at full_render refuses core. Over-blocks demoted: absent advisory evidence files, thumbnail hash mismatch, advisory-only verdict conflicts, band-off map absence. Captions + Studio read-back keep blocking (round 2 decision stands); cadence slot, eye face_none and D16 helper remain known-open. Residuals: clipped audio has no existing check; seal-key choice and offline forgery remain possible — a live check is the real proof.
- active wording replaced: docs/RULES.md C03 core count. Superseded phrases removed: "42-check CORE_IDS".

## 2026-12-20 — Six-gate fix round 4: attack on 12738a9f closures

External attack on the round-3 head (CI run 50620224607 green) confirmed: L1 owner "fix then publish" messages (EN+FA) accepted as final-viewing approval — negative lexicon extended (fix/repair/broken/unwatchable/خراب/خرابه + fix it/them/this, only after, درست کن/درستش کن/اصلاح کن), real approvals («درسته، منتشر کن», «تاییده», «منتشر کن», "fixed, approved") still pass. L2 render join dropped core window_gates layer — added to join core layers, matching seal. L3 check_render section J skipped statement/timed and multi-line text — now judged at the completion probe frame / on the final line's band, wrapped-without-breaks UNJUDGEABLE fail-closed, letterSpacing in expected ink; red cases executed with ffmpeg fixtures before the fix. B2 D6 text_hold message embedded violation free text (endcard detail demoted core to advisory) — shot ids only; receipt-layer loop no longer breaks on first missing layer. B3 stale catalogue-blocking docstrings in youtube_upload corrected to advisory wording. B1 counter_film blocked release/seal with no registry row (invisible 51st blocking check, absence refused as "duplicate pairs") — registered final_gates.counter_film core claim_binding, core set 50→51, duplicates-channel overload removed, absence INCOMPLETE named, consumer matrix covers it. Owner approved B1 registration «تایید، ثبتش کن» 2026-12-20.
- active wording replaced: docs/RULES.md C03 core count. Superseded phrases removed: "50-check CORE_IDS".

## 2026-12-20 — Six-gate final bounded round 5 (شورا plan)

Finite positive spec: CORE_IDS (51) is the sole blocking authority; anything unmapped is advisory by construction; no new core ids, no new governance, attack rounds stop. Fixed reproducible items only: OB-4 check_render film-hash-in-segment-hashes over-block deleted; triage FIXED requires reverified_film_sha256 (no film_sha256 fallback, both consumers), severity allowlist for ACCEPTED/OPEN deferral (major/unknown refuse, advisory OPEN passes); gating_producers exit derives core from CORE_IDS ∩ emitted verdicts; catalogue upload errors advisory (step skipped, never blocks visibility); window sublegs plate_lead/first_reveal/band_draw advisory, text_hold/count_window core, missing/malformed section named fail-closed; K mech_region/progression advisory, magnitude/label core; render-head ancestry advisory in release-evidence gate; owner message curly-apostrophe/question/but/ولی negatives; eye/counter manifest path given without preflight manifest_sha256 refuses. Already-closed verified: samples-kind at full_render core (round 3), proxy lineage+file hash+probed duration, unexpected_text_scan operational/advisory, topic demand advisory. Owner ruling «تایید» 2026-12-20: cadence slot, clipped audio and face_none are advisory/report-only, never release blockers — cadence slot/weekday/occupied demoted to advisory prints in validate_publish_slot (malformed publishAt still refuses), no-detection/face_none advisory in eye_framing (detected clipped face stays core), clipped audio gets no new check. OUT: audio dropout/white flash no new checks, stale tools, seal-key/offline forgery residual.
- active wording replaced: docs/RULES.md C16 cadence advisory wording.
## 2026-12-20 — Approved + scheduled = packet deleted from GitHub, file closed (owner restated)

Owner restated 2026-12-20: «قبلا هم گفته بودم که وقتی ویدیو آماده میشه و تایید دادم در یوتیوب اسکجول میشه دیگه میتونی از گیت‌هاب حذفش کنی و پروندش رو ببندی». Applied same day: E21 (scheduled 2026-12-24) and E22 (scheduled 2026-12-26) packets pruned from branch tips; hash-only closed summaries in docs/ledger/closed/e21.json + e22.json; full bytes at archive tags archive/e21-sealed / archive/e22-sealed. No waiting for publication day.
- active wording replaced: none (packet prune applied; closed summaries added).

## 2026-12-21 — Six-gate CodeRabbit 6434664890 closures

CodeRabbit CHANGES_REQUESTED on 8ce57639 (10 threads + 3 architecture findings), fixes written from the review/external audit findings, implemented red-first: current-film text-overlap FAIL and unresolved/absent text triage block in release_evidence_gate (stale wrong-film evidence advisory); S6 clears only on source-bound measurer record; window_gates advisory sublegs recorded not blocking (core text_hold/count_window); unreadable final still is missing-probe INCOMPLETE, never relabelled start; factual triage receipt itself binds film_sha256; owner_viewing_approval + studio_order core at final_package, unknown episode identity core; benign "no changes needed" approval passes, "not approved" refuses; conversion inputs >32 MiB stream-verify; catalogue read-back failure returns advisory verdict; RUNBOOK Actions-evidence route removed. No new core ids (51 stands).
- active wording replaced: docs/RUNBOOK.md Actions-evidence route (see round 2 entry). Superseded phrases removed: "local whole-frame decode never blocks scheduling", "actions_final_gates_evidence document among".

## 2026-12-24 — Quieter music bed: REL −21.0 dB (owner order)

The bed at REL −13.83 dB fought the narration. Owner order: `music.approved_gap_rel_db` in `TOOLCHAIN/FROZEN_FORMAT_V1/src/deliverable-spec.json` moves to −21.0 dB (tolerance stays 1.0 dB); `build_samples.py` full-mix bed floor follows to −55 dBFS. Landed as a gate-file commit with the five-move summary. Earlier −13.83 dB measurements in comments and history are kept as what was approved then.
- active wording replaced: HANDOFF.md sound line, docs/DELIVERABLE-SPEC.md music row, music README and tool docstrings now name −21.0 dB.

## 2026-12-24 — Blueprint Error: every quality check enforces from E1 (no era skips)

Owner order: in `TOOLCHAIN/SYSTEM/scripts/python/episode_state.py` remove every episode-era skip so every quality check enforces from E1 on the Blueprint Error channel. Removed: `TOPIC_DISTRIBUTION_FROM_EPISODE` (21), `MOTION_CHECKLIST_FROM_EPISODE` (21), `IMAGE_ENFORCEMENT_FROM_EPISODE` (21), the E22 thumbnail-proof and listening-record thresholds, the E20 two-part narration threshold (part floors + coverage included; the `[1]` legacy whole take now refuses at every episode), and the D16 legacy era (`_d16_legacy` was E21-and-earlier advisory; now core for every episode). Only an unknown episode number (slug-less fixtures) keeps the legacy item sets. Stricter only; landed as a gate-file commit with the five-move summary. Known follow-ups outside this order: era constants remain in the Frozen Format tools (validate_shotlist `MOTION_MIX_FROM_EPISODE`, face_overlap/lean_contract `FACE_OCCLUSION_BLOCKING_FROM_EPISODE`, narration_alignment `ELEMENT_BINDING_FROM_EPISODE`, spec_parity_check `PARITY_FROM_EPISODE`, validate_shotlist claim/licence/banned-records eras), and `previous_distribution` has no satisfiable previous episode for E1 (register waiver is the existing route).
- active wording replaced: docs/STAGE_RULES.md production-line, V1, V6, D16 lines and docs/PRODUCTION-LINE.md carry the dated from-E1 note.

## 2026-12-25 — Era skips removed in the Frozen Format tools; doc cleanup; five retention upgrades (owner order)

Owner order 2026-12-25 (one PR): (1) remove the remaining episode-era skips in the Frozen Format tools so every quality check runs from E2 onward — `validate_shotlist.py` (MOTION_MIX 21, CLAIM_DESIGNATED 15, CLAIM_COVERAGE 15, BANNED_RECORDS 15, LICENSE_COMPLETENESS 14, the exact-licence E18 and provenance-required E22 literals, the BarChart E13 literal), `narration_alignment.py` (ELEMENT_BINDING 21), `spec_parity_check.py` (PARITY 15), `face_overlap.py` / `lean_contract.py` (FACE_OCCLUSION_BLOCKING 21; structured-record E18 literal), `still_preflight.py` (claims-binding E15 literal), and the front/voice scripts (`front_cli.py` and `front_research.py` E21, `voice_dispatch.py` E20) all bind from E2; E1 is closed and never re-judged. (2) Remove Time And Ledger leftovers and dead legacy text: RULES K23/S22/S26 rewritten for Blueprint Error; STAGE_RULES T1/P2/D2 rewritten; RUNBOOK Time And Ledger channel/OAuth history, Sir Papion, the `TimeAndLedgerStudio/1.0` User-Agent, the stale v3 bed-ratio reference and the paused nanoMuse section removed; RULES K10–K14, K16–K18 and the Studio-repo rules S01/S02/S04/S07/S12/S14/S21/S43 deleted (no script or test references them; K15 kept — CI and manager.py cite it); cold-review Route 3 (`scripts/gemini_qc.py`, deleted 2026-12-10) removed; `docs/skills/external_agent_prompts/skill.yaml` deleted (unreferenced; `verification-before-completion/` kept — HANDOFF.md and the rules-docs suite reference it). (3) HANDOFF.md vs RULES.md resolved for the owner rules: Private upload first and explicit owner approval before Public/schedule (C16 single home; C38/A05 no longer self-authorize scheduling), the four-account review stated once (A15 home; HANDOFF points to it), Topic Proof Card only when the queue is empty, repository intentionally public (K09). (4) Five retention upgrades added to docs/STORY_FORMAT.md, docs/story_craft.md, docs/SCENE-AS-EVENT.md and the scene-director skill. Untouched by order: `deliverable-spec.json` music −21.0 dB, the navy + amber theme, docs/agent-playbook.md, docs/ledger/predecessor/, the four-account review rule, the Private-first rule, the SFX ban.
- active wording replaced: docs/RULES.md A05/A15/C16/C38/K06/K09/K23/S22/S24/S26 (era clauses, "scheduled publication within the C16 cadence is authorized", quota-bound repo visibility); docs/STAGE_RULES.md T1/P2/D2/V1/V6/D16/P5 and release-authority era clauses; docs/RUNBOOK.md OAuth/Time And Ledger/nanoMuse/era clauses; docs/PRODUCTION-LINE.md grandfathered-era clauses; HANDOFF.md Topic Proof Card and reviewer bullets; docs/ADVISOR_HANDOFF.md publication line; README.md visibility line; channel-taste gold bar and thumbnail count; cold-review "history documentary".

## 2026-12-25 — Upload channel binding moves to Blueprint Error (owner order)

Owner order 2026-12-25: the verified Blueprint Error channel ID is `UCnws7pyKBB_3JG5Dzx0PxBA` (`@BlueprintError`, confirmed by the owner from the published E1 video `lr4J8vqgxd4` and the channel page). The upload and conversion code pinned Time And Ledger's `UC60bHFNe0g4hlUEC1dyTdog`; every live binding now names Blueprint Error: `youtube_upload.EXPECTED_CHANNEL_ID` (token refusal, auth-url picker text, verified-channel lines), `conversion_checks.EXPECTED_CHANNEL_ID` (P2 verdict), the `episode_state` studio read-back channel judgment, and the Shorts channel tag in `scripts/make_short.py` (`@BlueprintError`). Tests moved with them (`test_episode_state` read-back fixture, `test_redteam2_20261211` now also asserts the old ID is gone, `test_youtube_upload` refusal message). Historical entries in this file and `docs/ledger/predecessor/` keep the predecessor ID as record.
- active wording replaced: docs/STAGE_RULES.md P2 names the channel ID.

## 2026-12-26 — Phase 2A: join speed, render reliability, template diversity from E03, render cap (owner order)

Owner order 2026-12-26 (PR 2A of 2; Phase 2B carries packaging, Shorts, TTS and music_bed). (1) `render.yml` takes render inputs only from this repo's GitHub prerelease: the branch-only `INPUTS_TAG=parts` side channel (reverted from main on 2026-12-25) is barred by a rules-docs test, every download polls the release for its asset for up to 3 min first, and cleanup always deletes the prerelease. (2) The join speed and memory patterns of kit-builder PR #20 (5047cf2f) are ported: segment-weighted-average encode floor (a segment whose joined average clears the floor is held, never re-encoded; each decision is logged), `bytes.find` parameter-set scan, single-pass rawvideo determinism decode with a pixel-hash parity test against the select path, the gates no longer wait on the determinism spot-check, final_gates legs run concurrently (eye_framing scoped to photo-backed or face-boxed shots, YuNet grabs on a pool, explicit TIMEOUT labels, 4 MB streamed film hash), the OCR scan memoises byte-identical stills, the join proof merges probes and parallelises seams, the band-off one-CPU outer pin is removed (each reference render pins its own worker), and the check_render outcomes cache rides Actions cache across fix rounds. The verdict logic is unchanged and frame verification stays bit-identical. (3) Gate and subprocess failures print their whole output plus per-gate `out/logs/<gate>.log` and `::error::` summaries; the seal-key warning prints once per process; the final verdict step runs `if: always()` and tolerates a missing run record; numpy, pillow and opencv-python-headless are version-pinned and tesseract is pinned to its 5.3 line by assertion; cached ffmpeg .debs install with `dpkg -i` (restore-keys fallback, pinned apt path otherwise, 20-minute step timeout); the plan job runs `npm ci`, checks `@remotion/layout-utils` resolves and bundles the project once. (4) `validate_shotlist.check_template_diversity` is a hard gate from Episode 3 (E01 and E02 sealed, never re-judged): PhotoCard/PhotoFull at most 70% of non-EndCard shots, KineticStatement and TimelineChart2 at most 8 uses each, no back-to-back KineticStatement, and at least 4 distinct animated templates. (5) The render cap is a hard operational rule in docs/STAGE_RULES.md and docs/PRODUCTION-LINE.md: maximum 2 renders per episode, stop after the first GREEN render or after render #2 until the owner approves, never dispatch without a new commit. Untouched by order: music REL −21.0 dB ±1.0, the four-account review (pre- and post-render), packaging, Shorts, TTS and music_bed.
- active wording replaced: none.

## 2026-12-26 — Phase 2B: story-first packaging, Shorts and registry reset, audio/TTS hygiene, silent EndCard from E03 (owner order)

Owner order 2026-12-26 (PR 2B, the second and last Phase 2 PR; patterns ported from kit-builder PR #20, 5047cf2f, with Blueprint Error's own brand and audio target). (1) Packaging: RULES K24 carries the one title rule — story-first, a recognizable anchor/name in the first ~40 characters plus a twist, at most 60 characters, never "Explained" or "What Was"; `thumbnail_contract.py proof` refuses an over-cap or banned-frame title and thumbnail text over 3 words (or sharing 50% or more of the title's words), and writes real 320×180 and 160×90 previews beside the proof that the topic station verifies; `youtube_upload.py` reports an over-cap title as an advisory (C03); the channel-taste Flow template is phone-composed, 1 prompt × x4; the previous episode's 48h CTR verdict feeds the next packaging.md (`CTR verdict:` line). (2) Shorts: `make_short.py` drops the handle overlay, keeps captions clear of the action rail (MarginR 170), fades the hook out by 4 s, uses the brand fonts (Playfair Display hook, EB Garamond captions; RULES S26) and the Blueprint Error amber #F59E0B (ASS `&H000B9EF5`), and fixes the straddling-cue caption timing; the Short's description puts `Full episode: <url>` on line 1. `docs/shorts-registry.json` is reset to Blueprint Error Shorts only: the 22 claimed ids and 14 entries copied from the predecessor channel are removed and no metric is invented. `docs/series-catalogue.json` already records E1 published and E2 scheduled and is untouched. (3) Audio: the music bed fades in over 14 frames, crossfades 0.75 s between rotation tracks and fades out over 2.75 s; the fade windows are excluded from the bed level and from small_speaker_check's balance, and the balance target stays REL −21.0 dB ±1.0 (owner 2026-12-24). TTS receives the spoken form of the locked text (audioflow/spoken.py + AUDIO_ALIASES.json, now with Blueprint Error agency and unit aliases such as NTSB, NASA, FAA, CSB, NIST, BOP, SRB, psi, O-ring); seven-plus-digit figures, season-year phrases and decimal tails block dispatch until rewritten, declared or aliased; front_text keeps pause tags; `voice_hygiene.py` trims a leading prompt leak and a trailing DC/clip burst, refuses an internal narration-stem dropout (`silence --narration-stem`, silencedetect), and reports Part 1/Part 2 WPM parity as an advisory. (4) `validate_shotlist.check_silent_endcard` is a hard gate from Episode 3 (E01 and E02 sealed, never re-judged): the last shot is an EndCard, no EndCard carries cue_ids, and it starts at least 0.8 s after the last spoken word. Untouched by order: the four-account review (pre- and post-render, A15), the six release gates, music −21.0 dB.
- active wording replaced: docs/STAGE_RULES.md P4 and docs/PRODUCTION-LINE.md station 1 "query-first title" (banned-string fixture `query-first title` in TOOLCHAIN/tests/test_rules_docs.py); docs/RULES.md K24 gains the title cap; docs/shorts-registry.json predecessor entries removed.

## 2026-12-26 — E03 visual-defect gates in validate_shotlist (owner order)

Owner order 2026-12-26, after the E3 render (7KAd6PmNUpY) showed defects the local preflight let through: `validate_shotlist.check_visual_defects` refuses, from Episode 3 (E01–E02 sealed, never re-judged), (1) asset clones — two or more shots whose files share one base stem after a trailing -a/-b/-c/-d (or _a.._d) is stripped, plus "— DETAIL"/"— CLOSE-UP" captions on those repeats; (2) 1-bit/xerox scans — with --assets-dir, an asset whose grey pixels sit over 85% at the extremes (<20 or >235, both ends present) or whose frame is over 75% blank white, never a generated in-house card; (3) dummy MapShot paths — identical path.points on two or more MapShots, or points within 0.025 of the straight chord; (4) "fact-check" in an on-screen source/credit, a "RECAP" prefix on an on-screen title/label, and a duplicate AreaCompare (before.value, after.value) pair. Each finding rides a core check id (asset_binding_audit, template_contracts, credit_checks), so preflight exits 1. Untouched: render.yml, the join, music REL −21.0 dB, the four-account review.
- active wording replaced: none (new gate added to docs/STAGE_RULES.md "Shot-list hard gates from Episode 3").

## 2026-12-26 — Repetition cap 8 -> 3 and SCENE-AS-EVENT visual plan (from Episode 3)

Owner order, verbatim (2026-12-26): «Lower the per-episode cap on `KineticStatement` and `TimelineChart2` from `8` to **`3` each** (and update the existing diversity unit tests).» and «Require every new episode's visual plan to actively draw from `docs/SCENE-AS-EVENT.md` and the full active template library instead of defaulting to flat zooms + hard cuts + 3-box chains» (underused animated charts, 2.5D `props.parallax` via `tools/prep_parallax.py`, `props.diagram` loop/web with `fray`, `shot.transition_in` + multi-keyframe `props.camera_path`, `DocPage` `props.passage`).
Scope: `validate_shotlist.py` `check_template_diversity` (template_motion_tests updated); docs/STAGE_RULES.md visual-plan bullet; docs/PRODUCTION-LINE.md scenes_built pointer. Effective from Episode 3; E01-E02 are sealed and never re-judged. render.yml, the music target (REL -21.0 dB) and the mandatory 4-account review (pre-render and post-render) are untouched.
- active wording replaced: "at most 8 uses" for KineticStatement/TimelineChart2 (STAGE_RULES template diversity).

## 2026-12-28 — F4 identical re-render guard; F6 render-inputs kept on failure

Owner order (2026-12-28): F4 — before packaging/dispatching a re-render after a failed run on the same episode, compare the failing `shot_id` records (shotlist.json + manifest.json) and the TOOLCHAIN/ tree hash against the last failed run; refuse when both are unchanged, listing the unchanged failing shot_ids, with an explicit `--allow-unchanged` for transient CI retries. F6 — owner ruling overriding the K09 any-outcome deletion: `render.yml` cleanup runs `if: success()`, so a failed run keeps its render-inputs prerelease for `gh run rerun --failed`; the successful cleanup prunes any render-inputs prerelease older than 72 hours.
Scope: new `tools/rerender_guard.py` (`record` / `check`; failed-run record `<ep>/render-failed-run.json`, schema rerender-guard-v1: per failing shot the sha256 of its canonical shotlist.json and manifest.json record, plus the sha256 of the git-tracked TOOLCHAIN/ files) wired into `package_render_inputs.py` (`--last-failed-run`, `--allow-unchanged`); `tools/rerender_guard_tests.py` (in the CI gate-suite loop); render.yml cleanup `if: success()` + 72 h prune of prereleases holding a `render-inputs*.zip` asset (never the current INPUTS_TAG); rules-docs test pins both. Refusal fires only when the toolchain AND every failing shot are unchanged; a change to any failing shot or to TOOLCHAIN/ allows the re-render. Untouched: music target, closed episodes, the four-account review, active `episode/*` branches.
- active wording replaced: "the render cleanup job deletes the inputs prerelease when the join ends (any outcome)" (docs/RULES.md K09; docs/RUNBOOK.md render privacy).

## 2026-12-29 — Pre-render cinematic floor (from Episode 8; mirror of kit-builder PR #26)

Owner priority override (2026-12-29): the kit-builder episodes E30–E33 read as slides (~60–68% flat PhotoCard/PhotoFull, 0 transitions, 0 parallax, 0 camera_path, 0 asset-less black-and-gold QuoteCards, mostly band_none DocPages) because the SCENE-AS-EVENT visual plan was advisory; the same floor is mirrored here. From Episode 8 (E01–E06 closed, E07 in flight on its episode branch — never re-judged) `validate_shotlist.py` enforces, under the core check validator.template_contracts: `PHOTO_SHARE_CAP_PCT` 70.0 -> 55.0 (`PHOTO_SHARE_CAP_PCT_LEGACY` 70.0 for E03–E07), at least 4 `transition_in` dissolve/push/wipe, at least 2 `props.parallax` / multi-key `props.camera_path` shots, and at least one banded DocPage when any DocPage exists. docs/STAGE_RULES.md encourages at least one asset-less QUOTE_BACKDROPS QuoteCard per episode (not gated). check_render.py, render.yml and the Actions join are untouched.
- active wording replaced: "PhotoCard/PhotoFull at most 70% of non-EndCard shots" for new episodes (check_template_diversity; the 70% cap stays for E03–E07).

## 2026-12-29 — Single cold reviewer: Gemini web Neon (4-account panel retired)

Owner ruling (2026-12-29): the 4-account review panel (Qwen, ChatGPT, extra Google accounts) is retired; the single reviewer, pre-render and post-render, is Gemini web (`Neon`, `Thinking level: High`), every finding frame/audio-verified on the file. Closed-episode DECISIONS/LESSONS entries stay as history; `council_roster.json` (checker-FAIL adjudication, not cold review) is unchanged.
- active wording replaced: "four-account external review ... three Google, one Qwen" (docs/RULES.md A15); "Four external reviewers, twice" (HANDOFF.md); "mandatory four-account review" (docs/STAGE_RULES.md, docs/SCENE-AS-EVENT.md); "no named external web route is mandatory" (STAGE_RULES F7/F8); reviewer routes ChatGPT/Qwen (docs/RUNBOOK.md, docs/CAPABILITIES.md, docs/PRODUCTION-LINE.md station 6, cold-review skill).

## 2026-12-29 — 540p draft mode for Render #1 (max-r2 fast path)

Owner-approved toolchain exception (2026-12-29): `render.yml` takes an optional `resolution` input (`1080p` default, `540p`). At 540p every render of the run carries Remotion `--scale=0.5` (960x540, same 16:9 layout, full-quality audio; `RENDER_RESOLUTION` env read by render_chunks.py), every dims check judges the scaled geometry, check_render's core lines and final_gates' pixel/OCR legs (`eye_framing`, `counter_film`, the `unexpected_text_scan` blocking class) are advisory, while frame_count, av_parity, silence, black, media (geometry scaled), sync_offset, join proofs and determinism still block. The draft film is `final-540p-draft.mp4` + `.draft.json`; `youtube_upload.py` refuses any draft (name, sidecar, height under 1080, or unprobeable height). Standard path: Render #1 540p → Neon High review (no 480p proxy) → fix sweep → Render #2 1080p (final review + Private upload). The 1080p path, `check_render.py` and `still_preflight` are untouched.
- active wording replaced: none (docs/STAGE_RULES.md and docs/PRODUCTION-LINE.md gain the fast path; the RENDER CAP stop after the first GREEN render does not apply to a 540p draft).

## 2026-12-30 — Positive visual allowlist gate (from Episode 10)

Owner order (2026-12-30): only high-clarity, continuous-tone visuals pass into rendering. From Episode 10 `validate_shotlist.py` `check_visual_allowlist` (core checks validator.template_contracts and validator.asset_binding_audit) refuses an untyped template; any raster photo (PhotoCard / PhotoFull / PhotoSplit asset, or a raster photo background on another template) under 1000x540 px or not continuous-tone (fewer than 32 distinct luminance levels, or under 15% of pixels at luminance 30–225); and an opening 0:00–1:30 averaging over 7.0 s per shot or with no non-photo (diagram / data / quote / document) shot. Exempt from the continuous-tone check only as explicit non-photo components: DocPage, MapShot, EndCard, asset-less structured graphics, `.svg` assets, and on non-photo templates a pool `visual_type` of diagram / chart / vector / document / map. Photos are measured from `--assets-dir`; absence is INCOMPLETE. Tests in template_motion_tests. E09 and earlier episodes (closed or in flight) are never re-judged; check_render.py, render.yml and the music target are untouched.
- active wording replaced: none (docs/STAGE_RULES.md shot-list hard gates gain the visual allowlist).

## 2026-12-30 — HeroObject template (Hero Object PR #2)

Owner order (2026-12-30): «build the reusable Hero Object template — 2.5D structural cross-section (load/crack/stress/failure progression) for blueprint-error, and Living Ledger / Money-Flow for kit-builder — with unit tests». Landed additively as one chart-family template `HeroObject` in both repositories (identical library code): new builder `src/hero-object.mjs` (`chart.kind` cross_section | ledger, strict grammar, beat progression `heroStateAt`, flow pulse `flowPoint`), layout dispatch + registration, `templates.tsx` painter, contracts/limits entries, validator mirror (`validate_shotlist.py`), chart-family lists (check_render, stills pack, still_preflight, build_shotlist, episode_state), golden props + 8 edge-grid cases, `tools/hero_object_tests.py` in the CI suite loop, and the SCENE-AS-EVENT selection row. This channel's primary kind is `cross_section`. No existing template's output changed; the visual allowlist stays from Episode 10 (owner 2026-12-30: not retroactive on E37). Rendered golden PNGs are not registered yet: the first render of the two golden shots registers them (render_goldens), as with the AnimatedLineChart admission.
- active wording replaced: none (new template; SCENE-AS-EVENT inventory 29 -> 30 templates).


## 2026-12-30 — HeroObject cross-section recurs across the episode (Hero Object PR #2)

Owner order (2026-12-30): blueprint-error gets a reusable 2.5D structural cross-section Hero Object that recurs across the episode, animating load, crack, stress and failure progression. #27 already shipped the template (`HeroObject`, `chart.kind: cross_section`) with per-shot canonical order, so — as kit-builder #33 did for its ledger — this extends it instead of duplicating it: `chart.section_id` + `chart.stage`, `stage.carried: true` (no `at`, a zero-ramp beat that `beatProgress` paints complete from the first frame), at least one new stage per appearance; new `check_hero_section_stages` (stage numbers 1, 2, 3 per section_id, earlier stages carried unchanged, no replayed phase, failure terminal, member/crack_at fixed); the pacing gate skips carried stages. `tools/hero_section_stages_tests.py` in the CI suite loop. An unstaged cross_section renders exactly as before.
- active wording replaced: none (additive grammar on an existing template).

## 2026-12-30 — Visual gate dedupe: #26's unified rules are the single source of truth (from Episode 10)

Owner decision (2026-12-30): PR #25 (visual allowlist) and PR #26 (positive visual spec) judged the same defects twice, so one bad photo or one slow opening produced two or three findings. #26's stricter unified rules now judge each defect once. `check_visual_allowlist` keeps only the typed-template allowlist (photo templates must bind a raster); its photo-clarity floor (1000x540, 32 distinct levels, 15% at 30–225) and its opening 0:00–1:30 pacing (average <= 7.0 s per shot, >= 1 non-photo shot) are removed — pacing is `check_visual_pacing` (6.0 s max gap, 5.0 s animated opening). `check_hero_photo_quality` is the one photo-quality check: it judges every photo-role raster `visual_photo_role` names (PhotoCard / PhotoFull / PhotoSplit assets and raster photo backgrounds, QuoteCard source chips exempt), folds in #25's 540 px height floor, reports once per file, and is INCOMPLETE without `--assets-dir` or for a missing file. From Episode 10 the E03 1-bit/xerox scan check skips a photo the hero floor already refuses. DocPage is removed from the allowlist's non-photo list (document format refuses it from Episode 10; one finding). No episode >= 10 is sealed (E09 West Gate is the latest closed episode; E10 is in flight on a branch), so nothing is re-judged. No new gate or tool; render.yml, cadence and the colour grade are untouched.
- active wording replaced: docs/STAGE_RULES.md visual allowlist bullet (photo floor "at least 1000x540 px", "the opening 0:00–1:30 averages at most 7.0 s per shot") and hero photo quality (5) ("stricter than, and in addition to, the visual allowlist's photo floor"; "the allowlist types DocPage as non-photo").


## 2026-12-31 — Broadcast standard upgrade: audio continuity, structured copy and polarity, accurate charts and diagrams, Tier-1 review (from Episode 10; owner order)

Owner order 2026-12-31 (explicitly overriding the earlier no-new-gates freeze; cutoff N = E10 by owner update the same day: E10 FIU Bridge is not locked and is re-rendered under these rules; E09 West Gate and earlier are sealed and never re-judged). Written as positive specifications; every rule reuses an existing tool or check id. (1) Audio: the whole VO is one locked voice session — `voice_dispatch.voice_lock_refusal` refuses a plan whose parts differ in voice id, model or settings (style and any provider setting) or a journal DISPATCH row that breaks the lock; `voice_hygiene.py voice-lock` re-checks the journal; `voice_hygiene.py chain` runs ONE high-pass / fixed EQ / room-tone / −16 LUFS chain over the whole joined VO and `check_vo_chain` refuses per-segment chains or per-part loudness matching. `audioflow.spoken.normalize_narration` runs before TTS (delivery version `tts-delivery@2`): a slash pair such as 11/12 is spoken "eleven-twelve"; ambiguous technical abbreviations expand from the new maintained `abbreviations` table in AUDIO_ALIASES.json. The chapter-cut slap/shutter class is removed: no toolchain code or asset ever placed one (verified by search), the two-part "music bridge over the chapter card" wording is gone from HANDOFF.md, RULES S27 now allows only subtle, motivated UI/scene cues declared on the mix record (`music_bed.check_sfx_cues`: motivation ui | scene, a reason, ≥ 12 dB under the narration, ≥ 0.5 s from a chapter cut; slap/shutter/whoosh/impact/horn kinds refused). `music_bed.build_bed(acts=...)` scores the bed in 3–4 acts (hook → build → tension → breath; `check_acts`), with a deliberate low (≤ −12 dB) or silent breath on every declared casualty window and the closing; non-breath acts stay within ±1 dB so REL −21.0 dB ±1.0 holds, and breaths and act ramps join the windows the level/balance measurement excludes. (2) Structured copy and polarity (`validate_shotlist.py`, `BROADCAST_STANDARD_FROM_EPISODE = 10`): `check_authored_copy` refuses a QuoteCard callout without `quote.origin` (`authored` = typeset shotlist copy, now set upright in layout.mjs; `document` = verbatim line with `source_ref`/`source_chip` and `quote.sync`), and authored copy that slices the narration mid-phrase; `check_copy_polarity` refuses screen copy that drops a spoken negation and a status mark whose polarity disagrees with its words; diagram nodes take `status {polarity, mark}` (positive + check inked GOLD; negative + cross | stamp inked the new semantic `STATUS_NEGATIVE`; the image grade and palette are unchanged); `geometry_check.mjs` proves every source credit sits in the one lower-left safe-frame corner, off the EndCard, clear of branding and of chart/diagram geometry. (3) Charts and diagrams: `check_chart_quantities` (titled scale, labelled exact values, +N% drawn as two magnitudes in ratio 1 ± N/100 — never N of 100 — and stated counts equal to the bars drawn), `check_spatial_orientation` (shotlist `orientation {left, right}` declared once; HeroObject `chart.orientation` and diagram order must match), `check_hero_anchors` (2–3 cross-section section_ids with `member.source`, a licensed archival photo, a synced document quote) and `check_generic_metaphors` (the maintained `GENERIC_METAPHOR_RULES` table: snapping box-beam, waves under land, unlabelled scales, empty conference circles, envelope for voicemail). HeroObject admits `member.source` and `chart.orientation` as declarations (painting unchanged). (4) docs/skills/cold-review/SKILL.md adds the Tier-1 broadcast audit (PBS NOVA / BBC Horizon / HBO) for every 540p and 1080p render: six pillars, fixed audit prompt, P0/P1/P2 timestamped defects. Tests: `tools/broadcast_standard_tests.py` (in the CI suite loop). Untouched by order: publishing cadence, the WARM UNIFIED grade/palette, S23 (typeset QuoteCard + source chip), S06, K24, the render cap, the single reviewer.
- active wording replaced: docs/RULES.md S27 "no sound effects of any kind" (banned fixture added); HANDOFF.md narration line "two-part split masked with a short (~2.5 s) music bridge over the chapter card plus loudness/EQ matching" and "No SFX"; docs/skills/cold-review and channel-taste "no sound effect ... SFX are removed"; docs/STAGE_RULES.md D1 "no sound effects".


## 2026-12-31 — E10 delta fixes: broadcast tick format, slope = time, distinct bars, centred waffle, copy checks, archival reuse cap, readable source excerpt (from Episode 10; owner order)

Owner order 2026-12-31 (second PR after the broadcast standard; same cutoff — E10 FIU Bridge is re-rendered under these rules, E09 West Gate and earlier are sealed and never re-judged; `DELTA_FIXES_FROM_EPISODE = 10` in validate_shotlist.py, every rule on an existing core check id). (1) Y-axis ticks: `src/format.mjs formatAxisTick` is the one shared broadcast-style formatter ($2B, $1.5B, 200%, 150%, -$2B; a unit parses into currency prefix, K/M/B/T scale and %/x/word suffix); AnimatedLineChart's tickText, which pasted the unit ahead of the number ("$M4,000"), now calls it; `check_axis_unit_order` refuses chart copy that puts the unit first ($B2, %200). (2) `check_slope_time`: a SlopeChart/SlopeChart2 needs time endpoint labels (year, month, quarter, FY, day/week), distinct endpoints, and at least one moving line. (3) `check_duplicate_bars`: no identical or synonymous items in one chart, folded by the maintained `BAR_SYNONYM_GROUPS` table. (4) `layout.mjs unitGridOriginX`: UnitGrid/UnitGrid2 with `chart.align 'center'` centre grid + readout as one group on the frame axis (clamped to the plot); `check_single_chart_centered` requires it from Episode 10; absent, the legacy left-pinned origin is unchanged (goldens and sealed episodes untouched). BarChart already spans the plot. (5) `check_copy_quality` over all screen copy except the quote: double qualifiers ("OVER >$8B", "OVER $8B+"), dangling/concatenated short labels ending on a particle ("TAKEN OVER"), keyword-chunk boxes carrying a narration connective ("INVESTORS MEANWHILE"), spelled-out numeral subtitles ("ONE HUNDRED EIGHTEEN %") — a numeral with concise context instead. (6) `check_archival_reuse`: a non-generated pool photo appears at most `ARCHIVAL_REUSE_MAX = 2` times; each use of a reused photo declares `asset.line`, spoken in that shot's narration, with distinct lines. (7) QuoteCard `props.source_excerpt {lines (1–3), highlight, citation}` replaces the corner `source_chip` thumbnail (12% of frame width): layout typesets the passage on its own centred plate beneath the quote (quote seated at 0.34 H), the highlighted line in garamond700 at 44 px (floor `excerpt_highlight_min_px_at_1080 = 36`, above the owner's 30 px), context lines at the 36 px essential floor in MUTED, an amber rule marking the highlight, the citation kept; a chip and an excerpt never ride together. This amends RULES S23's source_chip: `check_source_excerpt` refuses `source_chip` from Episode 10. Tests: `tools/e10_delta_fixes_tests.py` (in the CI suite loop; includes a sweep proving E01–E09 shotlists draw no new finding). Untouched: the WARM UNIFIED grade and palette values, cadence. Not regenerated: the pixel goldens — G-AnimatedLineChart-B's tick labels now read "$4,000M" style instead of "$M4,000", a designed change to regenerate in the pilot host.
- active wording replaced: docs/RULES.md S23 source chip (amended from Episode 10); validate_shotlist.py document-format and hero-photo messages now point to `props.source_excerpt`.


## 2026-12-31 — Cold review: `youtube-documentary-qa` on both renders, defect triage, one fix commit, hard max-r2 ceiling (owner order; all current and future episodes, E10 included)

Owner order 2026-12-31, permanent, binding every current and future episode including E10 FIU Bridge. The Neon High review step (docs/skills/cold-review/SKILL.md, the one home) now: (1) ALWAYS invokes the installed Gemini skill `youtube-documentary-qa` on both renders — Pass 1 on the 540p render (Render #1) and Pass 2 on the 1080p render (Render #2) — keeping the six pillars and the P0/P1/P2 timestamped lines as the defect format and the fixed audit prompt verbatim; (2) triages every confirmed defect as [FIXABLE IN CUT] (fixable in this episode's shotlist, copy, mix or assets) or [SYSTEMIC] (needs a toolchain or rule change: logged for the owner as a between-episodes backlog item, docs/RULES.md C03, never fixed in the episode); (3) after Pass 1 fixes ALL fixable P0 defects plus the top 3 fixable P1 defects (by viewer impact) in ONE single commit — the sweep-the-class rule applies inside that commit to the selected defects' classes; (4) enforces the hard max-r2 ceiling: 540p Pass 1 → the fix commit → 1080p Pass 2, never an automatic Render #3; any fixable P0 still present after Pass 2 is escalated to the owner with its timestamps and the proposed fix, and no re-render happens (the RENDER CAP's explicit written owner order remains the only way to another render). No new validator gate, tool or check; render.yml and the single reviewer are unchanged. Pinned in `TOOLCHAIN/tests/test_rules_docs.py` (`test_render_cap_rule_documented`).
- active wording replaced: docs/STAGE_RULES.md render fast path "**fix sweep** on every verified finding" and "the fix sweep and Render #2" (banned fixture added: "on every verified finding"); docs/PRODUCTION-LINE.md station 6 "fix sweep → Render #2" and "confirmed P0/P1 go into the fix sweep" (banned fixture added); HANDOFF.md render-cap bullet (3rd render on owner permission → no automatic Render #3, escalation with timestamps and proposed fix) and sweep-the-class scope; docs/skills/cold-review/SKILL.md Tier-1 audit invocation, severity P1 "fix before the 1080p final or before upload" and "A P0 or P1 the coordinator confirms on the file goes into the fix sweep"; docs/RUNBOOK.md video-review pointer added.


## 2027-01-01 — Storytelling registry + Render #3 mirror: text-locked highlights, chart fatigue guard, voice session (from Episode 11; owner order)

Owner order 2027-01-01. Template archaeology (`docs/TEMPLATE_ARCHAEOLOGY.md`, read-only audit of every branch and tag) found one template worth reviving: the Premium Dark 3D kit's `HighlightSweep`. That kit existed in docs only and its code was never committed. It is revived as `TextLockedHighlight` in the new `src/templates/storytelling/` registry, which also holds `contract.ts` (theme tokens from theme.ts, 1920x1080 at 30 fps, the existing 64 px title-safe constant), `motion.ts` (spring and easing presets on camera.mjs), a one-line-per-component `index.ts` and a README. The rest are DISCARD, each with its reason. The component rides the already-registered QuoteCard, so no template name is added, the palette is unchanged, and cadence is unchanged. `tools/sync_library.py` now vendors `src/` recursively so the folder ships.

The Time And Ledger E38 Render #3 fixes are mirrored from `RENDER3_FIXES_FROM_EPISODE = 11`. E10 FIU Bridge already rendered (render run 53113295675 built all 19 chunks at 710fbe02), so E11 is the next unrendered episode, and E10 and earlier are never newly failed.

- (a) Highlights are text-locked. `source_excerpt.highlight` is the exact quoted substring: layout derives its character spans and only those characters are marked. A document quote must highlight itself, verbatim. A banded DocPage carries `props.text_lock` and its `band_derived` is the OCR word-box derivation of that substring (`tools/text_lock.py` and its JS twin). A DocPage with no OCR words is refused, and raw highlight pixel coordinates with no text lock are refused.
- (b) Chart fatigue guard. Quantitative charts (Bar, Line, Slope, AreaCompare, Donut, Waffle) are at most 25 % of shots and never more than 2 in a row. A 1-vs-1 AreaCompare is refused. A waffle must be a percentage. Flat slope lines are refused per line, not only when every line is flat. This extends `check_slope_time`, `check_duplicate_bars` and `check_single_chart_centered`.
- (c) Voice session. Root cause: the voice lock compared only labels (voice, model, style). Each part was an independent unseeded request: the plan's seed and temperature were validated, then dropped by `voice_dispatch.dispatch` and `providers.gemini_tts`. The parts were different random samples of the voice, and the one vo-chain cannot undo a timbre shift. Now the plan carries one integer seed, every request carries seed and temperature, DISPATCH rows journal `session_sha256`, the lock compares all of them, and voice-lock refuses a master that joins different takes.
- active wording replaced: docs/RULES.md S23 gains the text-lock sentence (from Episode 11); no other active wording changed.

## 2027-01-01 — Storytelling shot templates DossierCastGrid + PrimaryArtifactCard (owner order)

Owner order 2027-01-01: integrate the two standalone Remotion templates (cast / dossier grid; primary-evidence card tweet | email | headline | court_filing) into both repositories as registered shot templates, themed on the WARM UNIFIED tokens, with a deterministic portrait fallback and deterministic tests. Landed additively, identical library code in both repositories except the one palette file: components `src/templates/storytelling/DossierCastGrid.tsx` and `PrimaryArtifactCard.tsx` (react + remotion + zod only; no npm change); `story-palette.ts` maps their theme to `../../theme` tokens (GOLD, INK, MUTED, CHARCOAL, GRADE_FILTER, FONT_CSS Playfair Display / EB Garamond; the crimson is this channel's `STATUS_NEGATIVE` #C2412D) with derived tints as alphas of those tokens — no theme value, grade or typography constant changed; `story-geometry.mjs` is the ONE geometry both layout and the components use (every box and wrapped line measured with the format's font metrics and painted as measured), so the phone floors (36/30 px), the 64 px safe margin, registration and the fail-closed fit apply to them as to every template (the owner files' 14–21 px labels and Inter/Source Serif families were raised/replaced to meet them). Portrait fallback: `photoSrc` optional; omitted or failing to load (Remotion `<Img maxRetries={0} onError>` flips state, which unmounts the `<Img>` and releases its delayRender handle — no hang, no cancelRender) the card paints a monogram (initials; background shade from a stable FNV-1a hash of the name; no randomness, no clock); portraits pass `GRADE_FILTER` only (no second grade). Highlight: `findPhraseRange` exact substring with case-insensitive fallback and `highlightOccurrence`, swept word by word across measured line wraps; a phrase not in the text refuses at layout and in the validator (never guessed). Registration: `templates.tsx` TEMPLATES + painters, `layout.mjs` dispatch (`layoutStoryShot`, element kind `story` with internal registration, painted-text law, transitions refuse a text-at-frame-0 story shot), `contracts.json`/`limits.json` (+ regenerated `.mjs`), validator `check_story_template` (strict grammar, caps, frame cues at 30 fps inside the shot, spotlight order, no shot asset / free-text credit, bare pool file names), visual allowlist typed non-photo, counted in `ANIMATED_TEMPLATES` (not in the director's `MOTION_TEMPLATES`; the artifact card, a document card, is not an opening template), the stills-pack cold-review probes, `build_shotlist` no-credit list, golden props, 11 edge-grid cases (`run_edge_grid.py` learns asset-less cases), SCENE-AS-EVENT inventory 30 -> 32 (template_motion_tests pins), selection rows in STAGE_RULES / SCENE-AS-EVENT / scene-director / PRODUCTION-LINE, a cold-review checklist line. Tests: `tools/storytelling_templates_tests.py` (CI suite loop) and `tools/storytelling_templates_smoke.mjs` (CI job `storytelling-smoke`: unit helpers, markup renders at fixed frames, real headless-Chrome stills incl. a 404 portrait, determinism). Non-retroactive: only shots that name the new templates are judged; no era constant or threshold changed (visual allowlist stays from Episode 10). Rendered golden PNGs are not registered yet (first render_goldens run registers them, as with HeroObject).
- active wording replaced: none (additive: new template rows and list entries in docs/STAGE_RULES.md, docs/SCENE-AS-EVENT.md, docs/skills/scene-director/SKILL.md, docs/skills/cold-review/SKILL.md, docs/PRODUCTION-LINE.md; SCENE-AS-EVENT kept count 21 -> 23, total 30 -> 32).
