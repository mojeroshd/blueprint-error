# E21 defects list — final film 40e573ab (2026-12-14)

Film: final.mp4 sha256 40e573abfc8e1bf9bec1ddcaa0dc953cff3ce8e0a9c6b3bdfee45c6fe95cee39, 603.968s, 18119 frames, render run 49194715280.
Final gates PASS (black_events=0, silence=0, LUFS -14.68, TP -1.29; flash ADVISORY-FAIL report-only at 594.4s EndCard).
Preflight PASS with one advisory: face_overlap FAIL 1 finding — E21_72 unregistered-face is a false detector hit on the Treasury building; visually no face. Zoom framing PASS.

Known defects / judgement items for owner viewing:
1. Recap section (about 07:24-08:09) replays earlier charts/counters; cold reviewer called it padding-like. Count-up intermediate values can read as glitches to a first viewer.
2. Top statement bar throughout; eye travels between bar and diagrams. Narration is synthetic-flat in the longest sentences.
3. E21_27 Jeddah backing is Nixon's 14 June 1974 Jeddah Airport motorcade; narration is Simon flying to Jeddah in July 1974 — place right, event/person not Simon.
4. E21_72 Treasury building is modern; section is present-day, so period is acceptable, but it is not a 1974 image.
5. December 1974 cable is bound via secondary account plus the September 1974 cable snapshot; arms claim C14 bound to 1974STATE199140.
6. check_render in the render join reported 28 blocking lines, all compare-panel treatment (element budget, plate-hug, plate-lead, centre-content on E21_06/E21_19/E21_28/E21_63). Root fix landed in check_render.py after the render: compare panel treated as a data panel like chart/diagram panels. The film bytes are unchanged by that fix; final gates PASS on the exact bytes.
7. Flash advisory at EndCard (594.4s) is report-only under owner ruling 2026-11-30.
8. Distribution evidence (E19 48h stats) still pending for topic-station closure; does not block private upload.
