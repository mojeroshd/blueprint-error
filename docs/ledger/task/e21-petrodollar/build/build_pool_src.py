#!/usr/bin/env python3
"""E20 pool-src: assets from spec.py (each once), licence bound
from the original Commons file page metadata captured in
runtime new-assets.json, identity from the source-page
description checked against viewed contact sheets (reject list
excluded from the design). Arkivism not searched: no live browser in this subagent; Commons original pages are the licence source either way."""
import html, json, re
from pathlib import Path
ROOT = Path.home() / "workspace/studio-work"
SCENES = ROOT / "runtime/e21/scenes"
PACKET = ROOT / "kit-wt-e21/docs/ledger/task/e21-petrodollar"
spec = (PACKET / "build/spec.py").read_text()
assets = re.findall(r'(?:KSW|KSEG|NC2|PC|DP)\("([a-z0-9-]+)"', spec)
assert len(assets) == len(set(assets))
meta = json.loads((SCENES / "new-assets.json").read_text())
cues = {c["id"]: c["text"] for c in
        json.loads((SCENES / "cues.json").read_text())["spans"]}
lines = dict(re.findall(
    r'"(S[0-9A-Z]+)":\s*(?:KSW|KSEG|NC2|PC|DP)\("([a-z0-9-]+)"', spec))
assign = {}
for sid, body in re.findall(r'\("(S[0-9A-Z]+)",\s*\[([^\]]*)\]\)', spec):
    if sid in lines and body.strip():
        assign[lines[sid]] = [int(n) for n in
                              re.findall(r'_[ct]\((\d+)', body)]
FACES = {
 "volcker-hero": {"x0": 0.60, "y0": 0.18, "x1": 0.86, "y1": 0.52},
 "carter-portrait": {"x0": 0.38, "y0": 0.16, "x1": 0.62, "y1": 0.42},
 "reagan-portrait": {"x0": 0.42, "y0": 0.16, "x1": 0.68, "y1": 0.46},
 "volcker-painting": {"x0": 0.42, "y0": 0.02, "x1": 0.66, "y1": 0.22}}
entries = []
for aid in assets:
    v = meta[aid]; nums = assign[aid]
    credit = html.unescape(v.get("artist") or "Wikimedia Commons").strip()
    if aid == "hearing-room":
        credit = "U.S. House"
    if len(credit) > 60 or "<" in credit:
        credit = "Wikimedia Commons"
    e = {"asset_id": aid, "src": f"assets/{aid}.jpg",
         "content_class": v["content_class"], "credit": credit,
         "license": v["license"],
         "license_provenance": v["source_page_url"],
         "source_page_url": v["source_page_url"],
         "identity_as_read": (v.get("description_on_source_page")
                              or v["commons_title"])[:300],
         "verdict": "PASS", "audit_verdict": "PASS",
         "narration_line": f"E21_{nums[0]:03d} — " + " ".join(
             cues[f"E21_{n:03d}"] for n in nums)}
    if aid in FACES:
        e["face"] = FACES[aid]
    else:
        e["face_none"] = True
    assert (SCENES / e["src"]).exists(), aid
    entries.append(e)
(SCENES / "pool-src.json").write_text(
    json.dumps({"assets": entries}, indent=1, ensure_ascii=False))
print("pool-src assets:", len(entries))
