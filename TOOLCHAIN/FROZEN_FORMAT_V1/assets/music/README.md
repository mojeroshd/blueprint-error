# Music bank — the channel's six-track bed bank

Migrated from the Studio asset bank (2026-12-05); the full
bank completed and the per-episode rotation wired on
2026-12-07 (owner order 2026-12-06, in force from
Episode 16).

This folder holds the channel music bank's registry only:
six YouTube Audio Library tracks the owner placed in the
bank so episodes would not all carry the same bed. The
track bytes live in this repo's `music-bank-v1` release,
outside the main code tree (owner 2026-12-12); the pick
(`tools/music_bed.py`) fetches the chosen track from that
release and hash-verifies it against `SHA256SUMS` here
before any mix uses it. Fetched tracks land in this
folder as untracked cache (.gitignore covers them).
Do not delete the `music-bank-v1` release: renders depend
on it. Until 2026-12-05 the bank's only
durable copy lived in the retired Studio repository's
release `studio-channel-asset-bank-v1`; episode builds read
the bed from an unversioned runtime copy. Their provenance record stays here, in kit-builder.

- Source: GitHub release `studio-channel-asset-bank-v1` of
  `mojeroshd/Studio` (bank target commit
  `620022183f832dfceea97ec5d70abe046f820b7a`).
- The 2026-12-05 migration brought only
  `EBB-Density-and-Time.mp3` ("Density & Time" by EBB;
  sha256
  `107b34b0728532172f1ea42dcb57aaff12f7e99322183dd6db7c41e001cf9135`,
  verified identical to the release's own `SHA256SUMS`
  entry and to the `asset-bank-manifest.json` record), so
  episodes 1-15 all used that one track. On 2026-12-07 the
  remaining eight tracks were fetched from the same
  release and every one verified against the bank's
  `SHA256SUMS` before landing. Since 2026-12-12 the tracks
  live in this repo's `music-bank-v1` release, outside the
  main tree; this folder keeps only the registry, manifest,
  terms and this README, and a fetched track must hash to
  its `SHA256SUMS` entry before use.
- Provenance (from the manifest, unchanged): "Owner
  supplied; owner-transcribed YouTube Audio Library
  licence; owner-only private workspace." The bank's scope
  line stands: owner-only private workspace, no public
  distribution of raw audio.
- `asset-bank-manifest.json`, `SHA256SUMS` and
  `youtube-audio-library-terms.txt` are byte-identical
  copies of the release assets, kept beside the tracks so
  the licence and provenance travel with the bytes.

Banned track (owner order 2026-12-19): "Maestro Tlakaelel
- Jesse Gallagher" was removed from this bank forever and
must never be used again («برای همیشه از دارایی‌هامون حذف
کن دیگه نمیخوام هیچوقت ازش استفاده کنیم»). It is out of
the registry and manifest, its local copies are deleted,
and `tools/music_bed.py` refuses it by filename and hash
even if a stale registry names it again. Historical
records of episodes that already shipped with it stand.

Banned tracks (owner order 2026-12-20): "Rapid
Unscheduled Disassembly - The Grey Room _ Density &
Time" and "TORSION - Density & Time" — the E22 bed —
were removed from this bank forever and must never be
used in later projects («موزیکی که برای این ویدیو
استفاده شده هم برای همیشه حذف کن تا در پروژه‌های
بعدی دیگه استفاده نشه چون خوشم نیومد ازش»). Same
enforcement as above: out of registry and manifest,
local copies deleted, `tools/music_bed.py` refuses both
by filename and hash. Six tracks remain. E22 itself
ships with them as approved; its records stand.

Rotation (from Episode 16): the episode mix step takes its
bed from `tools/music_bed.py` — a per-episode pick over
the bank registry, seeded by the episode id; the chosen
track (and, for whole-film cover, the next rotation track)
is fetched from the release and hash-verified
(the same episode always picks the same track, so a
rebuilt mix keeps its music). The mix build records the
pick in its `mix-record.json` (`music_pick`, beside the
`bed` line). Levels are unchanged: the bed still runs at
the approved REL -13.83 dB recipe. Episode builds read the
bed from this path (or from a runtime copy made from it),
never from the Studio repo.
