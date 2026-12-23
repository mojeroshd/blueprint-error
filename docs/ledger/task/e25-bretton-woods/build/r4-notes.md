# E25 r4 surgical notes (owner-approved 2026-12-22)

Owner rules recorded:
1. Never insert a replacement image without actually viewing the
   image itself and confirming it exactly matches narration text
   + historical year. Correctness > count.
2. Before asking owner for an extra render, obtain BOTH external
   reviewers first so all defects fix in ONE surgical render.
   (Done for r4: Neon + Qwen both fix-first on r3.)

Replacements (each viewed directly as an image before assignment):
- S13 keyneswhite-01: split portrait — Keynes (from Savannah
  8 Mar 1946 pair photo, IMF public domain) + Harry Dexter White
  1939 Treasury portrait (public domain, white-01). Both viewed.
  Was: two Chinese delegates under KEYNES VS WHITE. Static camera
  (zoom-framing gate).
- S26 morgenthau-04: Morgenthau addresses Bretton Woods delegates
  with flags, July 1944, public domain. Was: stereoscope bridge.
- S35 hotel-04: Bretton Woods conference room, centre crop.
  Was: G10 map, legend cut. (articles-01 rejected: identical file
  already at S79; delegates-12 document too washed/glared here.)
- S42 treasury-01: U.S. Treasury Building. Was: ski slope.
  On-screen text already read WHITE'S (apostrophe present in spec).
- S45 boe-01: Bank of England, Threadneedle Street (1913 photo,
  period building). Was: fish.
- S46 boe-02: Bank of England Threadneedle Street frontage, 1983.
  Was: Golden Gate Bridge.
- S47 sterling-05: Bank of England vault safe-deposit opening,
  1931. Was: CAD container ship.
- S48 churchill-03: Houses of Parliament, 1944. Was: Nazi-swastika
  Eastern Front map.
- S49 pound-01: Bank of England five-pound note, 1931. Was: euros.
- S65 gold-15: gold ingots, public domain. Was: raw contact strip.
- S67 delegates-12: framed Bretton Woods July 1944 conference
  document, Gold Room (CC BY-SA 3.0). Was: raw strip, sideways.
  (Cropped WHPO-6614 Oval Office frame viewed and tried first;
  face-overlap gate false-positive at frame 5 persisted through
  zone/focal/camera changes, so document backing used.)
- S83 worldbank-06: World Bank Group headquarters, 2019.
  Was: WTO ceremony.
S66 nixon-04 (r3 fix) unchanged. 84 scenes / 84 unique, min
pairwise dHash Hamming 12.

Narration voice switch claim (01:01, Neon): measured on
narration-master.wav — median pitch 35-58s 107.1 Hz vs 63-86s
106.2 Hz (E24 Charon reference 103-106 Hz); MFCC-mean distance
across the 01:01 boundary 3.33, within normal within-film segment
variation (3.0-5.1). No acoustic discontinuity: same Charon voice
throughout, so narration was NOT regenerated (regeneration would
retime the whole film for a defect measurement does not support).
Flagged to parent/owner in r4 report.
