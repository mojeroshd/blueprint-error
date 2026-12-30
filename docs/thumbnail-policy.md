# Thumbnail contract — one agent-made thumbnail (Google Flow)

Owner decision 2026-12-11 («اوکی یدونه کن»): **one title + one
thumbnail by default.** The agent makes the thumbnail itself in
Google Flow (flow.google.com, Nano Banana 2.1, 16:9, outputs x4;
the prompt contains "YouTube Thumbnail"; 1 prompt = 4 images,
best image picked — re-roll or revise if none fit, generation is
free — text typeset by the agent crisp at exactly 1280×720).
Three concepts and Test & Compare only at ≥3,000 expected
impressions. E19 already built three: ship the best one, no
rework.

Validator (one contract everywhere):
`TOOLCHAIN/SYSTEM/scripts/python/thumbnail_contract.py` and the
production-line `thumbnail` item both require exactly one
genuine decodable JPG/PNG, 16:9 within 1%, at least 1280×720,
at most 2,000,000 bytes. Typesetting at exactly 1280×720 stays
production practice. A technical pass never proves provenance,
title complementarity or CTR.

Packaging (docs/STAGE_RULES.md P4, Phase 2 order 2026-12-25):
the title is story-first (RULES K24) and at most 55 characters
(K24 amendment 2026-12-30, was 60), never "Explained" / "What
Was"; it carries a recognizable disaster/entity anchor (passed
as `--anchor`, which must appear in the title) plus a specific
number or contrast (checked as a digit, a spelled number or a
contrast marker such as but / vs / until / never; whether it is
honest and specific stays editorial); the thumbnail carries at
most 3 words of text, sharing under 50% of the title's words;
the focal subject covers at least 40% of the frame (`--focal-bbox
x0,y0,x1,y1`, normalized 0..1, area >= 0.40). The proof producer
(`thumbnail_contract.py proof --image IMG --prompt "YouTube
Thumbnail, ..." --title T --thumbnail-text W --anchor A
--focal-bbox x0,y0,x1,y1 --out F`) refuses a title, text or
focal box outside those limits, records anchor and focal box in
the proof (re-checked at seal), and
writes real downscaled 320×180 and 160×90 PNG previews beside
the proof, bound by SHA-256; the seal re-verifies them. The
Flow prompt follows the mobile-composition template in
`docs/skills/channel-taste/SKILL.md`.

Editorial: the thumbnail and title are one honest, compelling
complementary promise, legible at mobile size (inspect the
actual 320×180/160×90 preview files for legibility, clipping,
overlap, hierarchy). No unsupported clickbait, no guaranteed
CTR claims.
If tools fail or provenance is unclear, report the specific
limitation, not a fake PASS.
