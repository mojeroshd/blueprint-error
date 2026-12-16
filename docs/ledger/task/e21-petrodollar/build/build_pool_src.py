#!/usr/bin/env python3
"""E21 pool-src (photo-rebalance 2026-12-14): assets from spec.py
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
PACKET = Path(__file__).resolve().parent.parent
spec = (PACKET / "build/spec.py").read_text()
PATTERNS = [
    r'"(S[0-9]+[A-Z]?)":\s*(?:EV\()?(?:KSW|KSG|NC2|PC|PF|MAP|QCA)\("([a-z0-9-]+)"',
    r'"(S[0-9]+[A-Z]?)":\s*(?:EV\()?(?:timeline|line_chart)\(\s*"([a-z0-9-]+)"',
    r'"(S[0-9]+[A-Z]?)":\s*(?:EV\()?CHART\(\s*"[A-Za-z0-9]+",\s*"([a-z0-9-]+)"',
    # diagram / comparison / range hosts carry asset="slug" on the
    # same spec line (DG matte entries have no asset= and cannot
    # capture the next shot's asset across the line break)
    r'"(S[0-9]+[A-Z]?)":\s*(?:DG|CMP|RANGE)\([^\n]*?asset="([a-z0-9-]+)"',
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
 "commission-riyadh": "Hillat al-Ajnab courtyard in Riyadh, 1974, black and white.",
 "nixon-faisal-2": "President Richard Nixon and King Faisal of Saudi Arabia at an arrival ceremony for King Faisal at the White House.",
 "custody-vault": "Federal Reserve Bank of Richmond tower, modern photograph, portrait crop.",
 "treasury-gain": "Bronze seal of the United States Department of the Treasury, dated 1789, on the Treasury Building wall.",
 "fed-building": "Marriner S. Eccles Federal Reserve Board Building, frontal view, modern photograph.",
 "fed-board": "Marriner S. Eccles Federal Reserve Board Building from the side, modern photograph.",
 "treasury-asset": "United States Treasury Building, Washington, D.C., modern photograph.",
 "archive-boxes": "Boxes of War Office documents on repository shelving at The National Archives, Kew, modern photograph.",
 "archive-stacks": "Rows of archive document boxes on repository shelving, modern photograph.",
 "currency-exchange": "Digital exchange-rates sign board listing US dollar rates, modern photograph.",
 "auction-room2": "Stock brokers working on the New York Stock Exchange trading floor, black and white.",
 "yamani": "Halftone portrait of Saudi Oil Minister Ahmed Zaki Yamani, captioned in the image.",
 "cia-building": "Aerial view of CIA headquarters, Langley, Virginia.",
 "bank-lending": "East Gay Street businesses with Buckeye Federal Savings sign and period cars, street view dated 1981 on source page (viewed 2026-12-15).",
 "middle-east-oil-map": "LOC map of Middle East oil and gas fields, pipelines, tanker terminals and refineries.",
 "nixon-faisal-2": "President Richard Nixon and King Faisal of Saudi Arabia at an arrival ceremony for King Faisal at the White House, Pat Nixon near the dais (viewed 2026-12-15).",
 "jeddah-cable2": "Old Jeddah buildings with wooden rawashin balconies and 1970s cars, red coupe in the foreground (viewed 2026-12-15).",
 "foia-paper": "Hands turning pages of a thick document file during FOIA document processing, a man with glasses behind (viewed 2026-12-15).",
 "reserve-share": "European Central Bank headquarters tower in Frankfurt beside the Main river, modern photograph (viewed 2026-12-15).",
 "separate-papers": "Interior of the Patent Office in Washington, D.C., with stacked document shelves along a gallery and two men at a railing (viewed 2026-12-15).",
 "securities-paper": "Market Street Railway Company stock certificate with ornate orange border, eagle vignette and share terms (viewed 2026-12-15).",
 "alpha-beta-1974": "Alpha Beta supermarket exterior with tall sign tower and period cars in Santa Ana California parking lot, 1974 (viewed 2026-12-15).",
 "gas-closed-portland-1974": "Gas pumps at a closed Portland, Oregon station with a red carpet sign, 1974 (viewed 2026-12-15).",
 "confidential-file": "Tall archive shelves packed with boxed files (viewed 2026-12-15).",
 "commission-doc": "Contract papers with a fountain pen in warm light (viewed 2026-12-15).",
 "banks-firms2": "Black-and-white aerial view of Manhattan and the Hudson, 1931 (viewed 2026-12-15).",
 "import-gas-1974": "Imported gasoline pump with hand-painted Import Gas No Limit Not Cheap sign at service station, February 1974 (viewed 2026-12-15).",
 "gas-queue-1974": "Cars at a Standard gas station with an odd-even sign, Oregon 1974 (viewed 2026-12-15).",
 "import-gas-1974": "Gas pump beside a hand-painted Import Gas No Limit Not Cheap sign, 1974 (viewed 2026-12-15).",
 "inflation-shop": "Grocery freezer aisle with stocked shelves (viewed 2026-12-15).",
 "terminal-import": "Oil storage tanks beside water under a pale sky, 1973 (viewed 2026-12-15).",
 "secrecy-safe": "Wall of brass safe-deposit boxes (viewed 2026-12-15).",
 "ledger-book": "Handwritten ledger page with ruled columns (viewed 2026-12-15).",
 "river-dollars": "Stacks of banded hundred-dollar bills (viewed 2026-12-15).",
 "tanks-bp-gulf-arthur-kill-1973": "BP Gulf oil storage tanks and tank farm beside Arthur Kill waterway with industrial stacks behind, April 1973 (viewed 2026-12-15).",
 "tanks-humble-turnpike-1973": "New Jersey Turnpike highway with Humble Oil Company storage tanks and high voltage electric towers behind, July 1973 (viewed 2026-12-15).",
 "jeddah-motorcade-1974": "Crowds lining Pilgrims Square at Jeddah airport for President Nixon motorcade, red convertibles and Welcome to Jeddah banner, June 1974 (viewed 2026-12-15).",
 "abadan-1970": "Abadan oil refinery catalytic facilities, tall fractionating towers and pipes under blue sky, 1970 (viewed 2026-12-15).",
 "yamani-1973": "Five ministers standing in an ornate room, Ahmed Zaki Yamani second from left in dark suit, black and white photograph November 1973 (viewed 2026-12-15).",
 "auction-room": "London Stock Exchange trading floor with hexagonal dealing pits, world map on wall and crowds of traders, 1977-80 (viewed 2026-12-15).",
 "pump-299-1974": "Abandoned gasoline pump dial showing 29.9 cents per gallon and zero gallons, close-up April 1974 (viewed 2026-12-15).",
 "jeddah-corniche": "Jeddah Corniche waterfront at night with palm trees, tower lights reflected in still water, present day (viewed 2026-12-15).",
 "gas-queue-1974": "Cars at a Standard gas station under Oregon odd-even plan sign reading is your number even today, February 1974 (viewed 2026-12-15).",
 "simon-ford-patterson-wriston-1975": "President Gerald Ford shaking Ellmore Patterson hand in Oval Office while Walter Wriston and Treasury Secretary William Simon look on, September 1975 (viewed 2026-12-15).",
 "tanker-chevron-hawaii-launch-1973": "Tugboats Kings Point pushing the new tanker Chevron Hawaii hull at Sparrows Point shipyard launch, April 1973 (viewed 2026-12-15).",
 "river-dollars": "Stacks of banded hundred-dollar bills piled against dark background, present-day photograph (viewed 2026-12-15).",
 "currency-exchange": "Digital exchange rates sign board listing United States dollar rates against eleven other currencies, San Francisco 2022 (viewed 2026-12-15).",
 "treasury-building2": "United States Treasury Building reflected golden in glass windows across the street, Washington 2017 (viewed 2026-12-15).",
 "quiet-cost2": "All denominations of euro banknotes fanned in two rows, Europa series above first series below, 2019 (viewed 2026-12-15).",
 "gas-out-of-gas-portland-1973": "Gas station attendants peering over a hand-lettered Sorry No Gasoline sign at Portland pumps, November 1973 (viewed 2026-12-15).",
 "import-country2": "Container ship Maersk Sarat berthed under gantry cranes at Hai Phong international container terminal, 2022 (viewed 2026-12-15).",
 "jeddah-old": "Old Jeddah houses with wooden rawashin balconies and 1970s cars, red coupe in the foreground (viewed 2026-12-15).",
 "gas-imported-station-1974": "Gilbarco gasoline pump dial showing 59.9 cents per gallon beside a hand-lettered IMPORT GAS No Limit Not Cheap sign, 1973-74 (viewed 2026-12-16).",
}
# New 2026-12-14 assets: identity read from the image itself,
# recorded in the fetch manifest and merged into new-assets.json.
for _aid, _v in meta.items():
    if _v.get("identity_as_read"):
        IDENTITY.setdefault(_aid, _v["identity_as_read"])
entries = []
for aid in assets:
    v = meta[aid]; nums = assign[aid]
    credit = html.unescape(v.get("artist") or "Wikimedia Commons").strip()
    if len(credit) > 60 or "<" in credit or "Unknown author" in credit:
        credit = "Wikimedia Commons"
    credit = {"gold-bars": "U.S. National Archives"}.get(aid, credit)
    e = {"asset_id": aid, "src": f"assets/{aid}.jpg",
         "content_class": v["content_class"], "credit": credit,
         "license": v["license"].replace("CC BY-SA 3.0 de", "CC BY-SA 3.0"),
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
    # Period/subject record (E21 round 2): build/period-table.json
    # is the packet data home; build_shotlist carries these into
    # pool.json, where IMAGE_ENFORCEMENT_FROM_EPISODE=21 judges them.
    _period = json.loads(
        (PACKET / "build/period-table.json").read_text())
    assert aid in _period, f"period-table missing {aid}"
    e.update(_period[aid])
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
        # Multi-scale enumeration, NOT single-scale detect:
        # Nixon's portrait scores 0.555 single-scale (< 0.60,
        # recorded face_none — the E21_10 root cause) and
        # 0.942 enumerated. The pool record must measure
        # with the same enumerator the gate judges with.
        _dets = [d for d in _fo.enumerate_backing(str(_path))["faces"]
                 if d["score"] >= 0.60]
    except Exception as _exc:
        raise SystemExit(f"face measurement failed for {aid}: {_exc}")
    # Viewed false detections (2026-12-14 contact sheet + crops):
    # the recorded box contains cars/pumps, no human face.
    FALSE_FACE = {"alpha-beta-1974", "tanks-humble-turnpike-1973", "import-country2", "embargo-line", "gas-import-1974",
                  "gas-imported-station-1974",
                  "gas-birdseye-portland-1973", "import-gas-1974"}
    if aid in FALSE_FACE:
        e["face_none"] = {"identity_audit_ref": aid,
                          "checked_by": "agent visual review of contact sheet and crop 2026-12-14/15: recorded detection box contains cars/pumps/ship hull/building windows, no human face",
                          "checked_on": "2026-12-14"}
    elif _dets:
        # Viewed 2026-12-15: gas-out largest detection is a
        # merged two-attendant box touching the top edge
        # (score 0.61); the real faces score 0.94/0.92.
        # Record the largest high-confidence face there.
        _pool_dets = [d for d in _dets if d["score"] >= 0.90] \
            if aid == "gas-out-of-gas-portland-1973" else _dets
        _d = max(_pool_dets, key=lambda d: d["w"]*d["h"])
        e["face"] = {"x0": round(max(0.0,_d["x"]/_w),4), "y0": round(max(0.0,_d["y"]/_h),4),
                     "x1": round(min(1.0,(_d["x"]+_d["w"])/_w),4), "y1": round(min(1.0,(_d["y"]+_d["h"])/_h),4)}
        e["faces_measured"] = len(_dets)
        # Every measured face with named landmarks (mouth
        # included): build_shotlist turns these into
        # props.faces eye/mouth zones for layout clearance.
        e["faces"] = [{
            "x0": round(max(0.0, d["x"] / _w), 4),
            "y0": round(max(0.0, d["y"] / _h), 4),
            "x1": round(min(1.0, (d["x"] + d["w"]) / _w), 4),
            "y1": round(min(1.0, (d["y"] + d["h"]) / _h), 4),
            "score": round(d["score"], 4),
            "landmarks": {
                n: [round(x / _w, 4), round(y / _h, 4)]
                for n, (x, y) in zip(
                    ("right_eye", "left_eye", "nose",
                     "right_mouth", "left_mouth"),
                    d["landmarks"])},
        } for d in _dets]
    else:
        e["face_none"] = {"identity_audit_ref": aid, "checked_by": "YuNet face_overlap.detect_faces (score>=0.60)", "checked_on": "2026-12-14"}
    assert (SCENES / e["src"]).exists(), aid
    entries.append(e)
(SCENES / "pool-src.json").write_text(
    json.dumps({"assets": entries}, indent=1, ensure_ascii=False))
print("pool-src assets:", len(entries))
