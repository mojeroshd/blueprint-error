# E25 image pool report (2026-12-22)

Owner order: E24 images too repetitive; gather a much larger diverse pool
BEFORE scene layout, no repeats, no near-duplicates (different crops of
the same photo count as duplicates).

Harvest: Wikimedia Commons API (category members + search), licence
filtered to Public domain / CC0 / CC BY / CC BY-SA (no NC/ND), width
>=900px, downloaded at 1280px width to runtime/e25/pool/ (244 files).
Arkivism was not needed as a discovery front-end in this pass; every
licence is bound to the Commons file page recorded as
license_provenance/source_page_url in pool.json (the original source
page for that file), never to a discovery label.

Curation: 91 dropped (off-topic category junk e.g. post-office
cornerstones, radon/climate maps, Tibetan notes; subject caps to force
diversity; near-duplicates). Final pool: 153 assets.

Uniqueness proof (executed on downloaded files):
- Exact duplicates: 0 (all 153 sha256 distinct; 0 exact-dupe groups in
  the full 244).
- Perceptual: dHash (64-bit) pairwise across final 153; near-dupe
  threshold Hamming <=8 removed 6 pairs found in the 244 (e.g. Normandy
  LST vs its "clean" version, Mt Pleasant stereoview jpg/png, Marshall
  Act page crops). Minimum pairwise distance in final pool: 9.
- Same-series distinct frames remain (different Marshall Act pages,
  Gold Room angles, BRICS group photos, NARA NYC series): distinct
  images, but scene-outline.md never places them adjacently and only
  75 of 153 are assigned, leaving 78 spares.

Subject counts: hotel 16, ww2 18, delegates 13, gold 14, marshall 14,
modern 11, churchill 10, trade 10, imf 8, map 8, keynes 6, sterling 5,
nixon 5, worldbank 5, dollar 4, white 3, morgenthau 3. Total 153.
Licences: mostly Public domain, rest CC BY/CC BY-SA/CC0 (per-asset in
pool.json with credit). Gaps for scene stage: only 3 White and 3
Morgenthau portraits; no period dollar-bill close-up survived licence
filter (euro notes cover the modern-currency beat; add a PD silver
certificate at scene stage if needed); modern hotel/IMF/BRICS photos
must be labelled present-day, never passed as 1944. Identity/face/text
checks are scene-stage work, not claimed here.
