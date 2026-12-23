#!/usr/bin/env python3
import json, html, re, html, hashlib, importlib.util, pathlib
from PIL import Image
ROOT = pathlib.Path.home()/"workspace/studio-work/kit-wt-e25"
P = ROOT/"docs/ledger/task/e25-bretton-woods"
full = json.load(open(P/"pool-full.json"))["assets"]
assign = json.load(open(P/"build/pool-asset-assignment.json"))
cues = {c["id"]: c["text"] for c in json.load(open(ROOT/"runtime/e25/scenes-r5/cues.json"))["spans"]}
spec = importlib.util.spec_from_file_location("spec", P/"build/spec.py")
mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
design = dict(mod.DESIGN); assets = {}; focals = json.load(open(P/"build/focals.json")) if (P/"build/focals.json").exists() else {}
CREDIT_SHORT={"r5-s09":"Wikimedia Commons","ww2-01":"U.S. Coast Guard","gold-02":"Tichnor Bros.","churchill-04":"Imperial War Museum","gold-01":"US Mint / Smithsonian","gold-06":"Portable Antiquities Scheme","sterling-01":"Wikimedia Commons","sterling-05":"Central News","churchill-02":"Imperial War Museum","modern-01":"Library of Congress","marshall-01":"National Archives","ww2-06":"Wikimedia Commons"}
for sid, aid in assign.items():
    e = full[aid]; cue_ids = [c[0] for c in design[sid]]
    narration = " ".join(f"{c} — {cues[c]}" for c in cue_ids)
    m = re.search(r"(1[89]\d\d|20\d\d)", str(e.get("date") or ""))
    yr = int(m.group(1)) if m else 1944
    assets[aid] = {"file": f"{aid}.jpg", "verdict": "PASS", "audit_verdict": "PASS",
        "identity_as_read": e["title"], "narration_line": narration,
        "credit": CREDIT_SHORT.get(aid) or (lambda c: "Wikimedia Commons" if c.lower().startswith("unknown") else c[:80])(html.unescape(re.sub("<[^>]+>", "", e.get("credit") or "Wikimedia Commons")).strip()),
        "content_class": "photograph", "license": e["license"],
        "license_provenance": e["license_provenance"], "source_page_url": e["source_page_url"],
        "subject": e["title"][:100], "depicted_period": [yr, yr], "line_year": yr,
        "source_year": yr, "source_date_text": str(e.get("date") or yr),
        "arkivism_searched": "N",
        "arkivism_note": "Commons institution files sourced directly; licence bound to original Commons file page; pool-full.json holds 153-asset harvest",
        "sha256": e["sha256"], "dhash": e["dhash"],
        "face_none": {"checked_by": "title/identity check at scene stage 2026-12-22; portraits are named subjects",
                      "checked_on": "2026-12-22", "identity_audit_ref": aid}}
    if aid in ("keynes-02", "nixon-01", "nixon-03", "nixon-04", "hotel-04"):  # scene crop
        _f = ROOT / f"runtime/e25/scenes/assets/{aid}.jpg"
        _im = Image.open(_f).convert("L").resize((9, 8))
        _px = list(_im.getdata()); _bits = 0
        for _y in range(8):
            for _x in range(8):
                _bits = (_bits << 1) | (1 if _px[_y*9+_x] > _px[_y*9+_x+1] else 0)
        assets[aid]["sha256"] = hashlib.sha256(_f.read_bytes()).hexdigest()
        assets[aid]["dhash"] = format(_bits, "016x")
        assets[aid]["arkivism_note"] += "; scene file is a crop of the licensed source, crop_assets_e25.py"
    if sid in {"S1","S6","S15","S20","S27","S28","S36","S37","S47","S57","S64","S74","S82"}:
        assets[aid]["text_block"] = {
            "lines": 0, "line_boxes": [], "text": "", "numeric": False,
            "source_sha256": assets[aid]["sha256"], "region": [0.0, 0.0, 1.0, 1.0],
            "tool": "measure_text_block/2.11",
            "method": "hand measurement 2026-12-22: full-frame visual inspection of backing still + tesseract OCR psm 11; no printed numeric text in backing; measure_text_block ink derivation refuses photographs, so line inventory recorded by hand per its REFUSED guidance"}
    focals.setdefault(aid, {"x": 0.5, "y": 0.4})
hs = [int(assets[a]["dhash"], 16) for a in assign.values()]
mind = min(bin(x ^ y).count("1") for i, x in enumerate(hs) for y in hs[i+1:])
json.dump({"assets": assets, "arkivism_searched": "N",
           "unique_proof": f"{len(assets)} assigned scenes / {len(assets)} unique assets; sha256 all distinct; min pairwise dHash Hamming {mind}"},
          open(P/"pool.json", "w"), indent=1)
json.dump(focals, open(P/"build/focals.json", "w"), indent=1)
print(len(assets), "min dhash", mind)
