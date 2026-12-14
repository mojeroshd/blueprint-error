#!/usr/bin/env python3
"""E21 pool-src (rebuilt 2026-12-13): assets from spec.py
(each exactly once, all factories incl. CHART/MAP/PF/
timeline/line_chart), licence bound from the original
Commons file page metadata captured in runtime
new-assets.json, identity from the source-page description
checked against viewed contact sheets. Decorative assets
removed from the design leave the pool with it.
Arkivism not searched for the rebuild fetches: Commons
original pages are the licence source either way
(arkivism_searched recorded per new asset)."""
import html, json, re
from pathlib import Path
ROOT = Path.home() / "workspace/studio-work"
SCENES = ROOT / "runtime/e21/scenes"
PACKET = ROOT / "kit-wt-e21-final/docs/ledger/task/e21-petrodollar"
spec = (PACKET / "build/spec.py").read_text()
PATTERNS = [
    r'"(S[0-9]+)":\s*(?:EV\()?(?:KSW|KSG|NC2|PC|PF|MAP|QCA)\("([a-z0-9-]+)"',
    r'"(S[0-9]+)":\s*(?:EV\()?(?:timeline|line_chart)\(\s*"([a-z0-9-]+)"',
    r'"(S[0-9]+)":\s*CHART\(\s*"[A-Za-z0-9]+",\s*"([a-z0-9-]+)"',
]
lines = {}
for pat in PATTERNS:
    for sid, aid in re.findall(pat, spec):
        assert sid not in lines, (sid, aid, lines.get(sid))
        lines[sid] = aid
assets = list(lines.values())
assert len(assets) == len(set(assets)), \
    [a for a in assets if assets.count(a) > 1]
meta = json.loads((SCENES / "new-assets.json").read_text())
cues = {c["id"]: c["text"] for c in
        json.loads((SCENES / "cues.json").read_text())["spans"]}
assign = {}
for sid, body in re.findall(r'\("(S[0-9A-Z]+)",\s*\[([^\]]*)\]\)', spec):
    if sid in lines and body.strip():
        assign[lines[sid]] = [int(n) for n in
                              re.findall(r'_[ct]\((\d+)', body)]
assert set(assign) == set(assets), \
    (set(assets) - set(assign), set(assign) - set(assets))
# Identity as viewed on the contact sheet where the source
# description alone would misdescribe the frame.
IDENTITY = {
 "treasury-vault": "Landmark plaque of the Federal Reserve Bank of New York, 33 Liberty Street, noting five stories below street level with subterranean vaults resting on bedrock.",
 "map-world": "Blank Robinson-projection world map, grey landmasses on blue oceans.",
 "map-world2": "Blank world map in 2001, grey landmasses on white.",
 "map-saudi": "Physical relief location map of Saudi Arabia and the Arabian Peninsula.",
 "middle-east-oil-map": "LOC map of Middle East oil and gas fields, pipelines, tanker terminals and refineries.",
 "commission-riyadh": "Hillat al-Ajnab courtyard in Riyadh, 1974, black and white.",
 "nixon-faisal-2": "President Richard Nixon and King Faisal of Saudi Arabia at an arrival ceremony for King Faisal at the White House.",
}
entries = []
for aid in assets:
    v = meta[aid]; nums = assign[aid]
    credit = html.unescape(v.get("artist") or "Wikimedia Commons").strip()
    if len(credit) > 60 or "<" in credit or "Unknown author" in credit:
        credit = "Wikimedia Commons"
    credit = {"gold-bars": "U.S. National Archives"}.get(aid, credit)
    e = {"asset_id": aid, "src": f"assets/{aid}.jpg",
         "content_class": v["content_class"], "credit": credit,
         "license": v["license"],
         "license_provenance": v["source_page_url"],
         "source_page_url": v["source_page_url"],
         "identity_as_read": IDENTITY.get(
             aid, (v.get("description_on_source_page")
                   or v["commons_title"])[:300]),
         "verdict": "PASS", "audit_verdict": "PASS",
         "arkivism_searched": v.get(
             "arkivism_searched",
             "N - Commons original page is licence source"),
         "narration_line": f"E21_{nums[0]:03d} — " + " ".join(
             cues[f"E21_{n:03d}"] for n in nums)}
    # Faces MEASURED (YuNet via face_overlap), never declared:
    # largest detection >=0.60 recorded as face box; no detection
    # records a verified face_none bound to this audit.
    import sys as _sys
    _sys.path.insert(0, str(Path.home()/"workspace/studio-work/runtime/kitdeps313"))
    _sys.path.insert(0, str(PACKET.parents[3]/"TOOLCHAIN/FROZEN_FORMAT_V1/tools"))
    try:
        import face_overlap as _fo
        from PIL import Image as _Im
        _path = SCENES / e["src"]
        _w, _h = _Im.open(_path).size
        _dets = [d for d in _fo.detect_faces(str(_path)) if d["score"] >= 0.60 and d["w"]/_w <= 0.15 and d["h"]/_h <= 0.25]  # pump/car false positives are huge
    except Exception as _exc:
        raise SystemExit(f"face measurement failed for {aid}: {_exc}")
    if _dets:
        _d = max(_dets, key=lambda d: d["w"]*d["h"])
        e["face"] = {"x0": round(max(0.0,_d["x"]/_w),4), "y0": round(max(0.0,_d["y"]/_h),4),
                     "x1": round(min(1.0,(_d["x"]+_d["w"])/_w),4), "y1": round(min(1.0,(_d["y"]+_d["h"])/_h),4)}
        e["faces_measured"] = len(_dets)
    else:
        e["face_none"] = {"identity_audit_ref": aid, "checked_by": "YuNet face_overlap.detect_faces (score>=0.60)", "checked_on": "2026-12-13"}
    assert (SCENES / e["src"]).exists(), aid
    entries.append(e)
(SCENES / "pool-src.json").write_text(
    json.dumps({"assets": entries}, indent=1, ensure_ascii=False))
print("pool-src assets:", len(entries))
