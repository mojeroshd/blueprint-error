#!/usr/bin/env python3
"""FROZEN FORMAT v1 — negative tests for tools/unexpected_text_scan.py.

The scan is a triage instrument, so its failure modes are scoped
wrong, not gates wrongly red:

  * a still carrying an undeclared word (the E7 running-head
    shape, drawn as plain text) -> exit 0, the word flagged, the
    declared words not flagged
  * a still carrying only declared words -> exit 0, no flags
  * no stills mapped at all -> exit 1, SCAN EMPTY (an empty scan
    must never look like a clean one)
  * only a document shot mapped -> exit 1, SCAN EMPTY (document
    shots are out of scope by design)
  * period-signage triage with no source photograph -> exit 4
    (classification alone never clears, CR PR #8)
  * period-signage triage whose word OCRs from the source
    photograph under assets/ beside the pool -> exit 0

Usage: python3 tools/text_scan_negative_tests.py (exit 0 = pass)
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent


def run(args):
    return subprocess.run([sys.executable, *args], capture_output=True,
                          text=True)


def make_still(path, lines):
    img = Image.new("RGB", (1280, 720), (196, 188, 170))
    d = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 64)
    except OSError:
        font = ImageFont.load_default(size=64)
    y = 80
    for line in lines:
        d.text((90, y), line, fill=(30, 28, 24), font=font)
        y += 120
    img.save(path)


def make_still_at(path, text, xy, size=64):
    img = Image.new("RGB", (1280, 720), (196, 188, 170))
    d = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            size)
    except OSError:
        font = ImageFont.load_default(size=size)
    d.text(xy, text, fill=(30, 28, 24), font=font)
    img.save(path)


def main() -> int:
    failures = []

    def expect(name, cond, detail=""):
        print(("PASS " if cond else "FAIL ") + name
              + (f" — {detail}" if detail and not cond else ""))
        if not cond:
            failures.append(name)

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        manifest = {"env": {"width": 960, "height": 540, "fps": 30},
                    "shots": [
                        {"shot_id": "S1", "template": "NumberCard",
                         "elements": [
                             {"id": "S1:value", "kind": "text",
                              "text": "REGISTERED TREASURE"},
                             {"id": "S1:credit", "kind": "credit",
                              "text": "Harper's Weekly — Oct. 3, 1857"}]},
                        {"shot_id": "S2", "template": "DocPage",
                         "elements": [
                             {"id": "S2:doc", "kind": "doc",
                              "text": ""}]}]}
        shotlist = {"shots": [
            {"shot_id": "S1", "template": "NumberCard",
             "asset_id": "a1"},
            {"shot_id": "S2", "template": "DocPage",
             "asset_id": "a2"}]}
        pool = {"assets": {
            "a1": {"content_class": "photograph",
                   "file": "a1-source.png",
                   "identity_as_read": "A crowd of miners dancing",
                   "credit": "Harper's Weekly — Oct. 3, 1857",
                   "narration_line": "The registered treasure"},
            "a2": {"content_class": "document",
                   "identity_as_read": "A newspaper page",
                   "credit": "Harper's Weekly",
                   "narration_line": "The lists of the drowned"}}}
        pm = td / "manifest.json"; pm.write_text(json.dumps(manifest))
        ps = td / "shotlist.json"; ps.write_text(json.dumps(shotlist))
        pp = td / "pool.json"; pp.write_text(json.dumps(pool))
        base = [str(HERE / "unexpected_text_scan.py"),
                "--manifest", str(pm), "--shotlist", str(ps),
                "--pool", str(pp)]

        stray = td / "stray.png"
        make_still(stray, ["HOUSEKEEPING.", "REGISTERED TREASURE"])
        smap = td / "map.json"
        smap.write_text(json.dumps({"S1": [str(stray)]}))
        r = run(base + ["--stills-map", str(smap)])
        expect("scan flags the undeclared word, not the declared ones",
               r.returncode == 0 and "HOUSEKEEPING" in r.stdout
               and "FLAG S1: REGISTERED" not in r.stdout
               and "FLAG S1: TREASURE" not in r.stdout,
               r.stdout[-300:] + r.stderr[-200:])

        clean = td / "clean.png"
        make_still(clean, ["REGISTERED TREASURE"])
        smap.write_text(json.dumps({"S1": [str(clean)]}))
        r = run(base + ["--stills-map", str(smap)])
        expect("scan passes a still with only declared words",
               r.returncode == 0 and "FLAG" not in r.stdout,
               r.stdout[-300:] + r.stderr[-200:])

        smap.write_text(json.dumps({}))
        r = run(base + ["--stills-map", str(smap)])
        expect("scan with no stills fails closed (SCAN EMPTY)",
               r.returncode == 1 and "SCAN EMPTY" in r.stdout,
               r.stdout[-300:] + r.stderr[-200:])

        doc = td / "doc.png"
        make_still(doc, ["HOUSEKEEPING."])
        smap.write_text(json.dumps({"S2": [str(doc)]}))
        r = run(base + ["--stills-map", str(smap)])
        expect("scan of only a document shot fails closed (SCAN EMPTY)",
               r.returncode == 1 and "SCAN EMPTY" in r.stdout,
               r.stdout[-300:] + r.stderr[-200:])

        # Period-signage triage (CR PR #8): the classification
        # alone must not clear the HOUSEKEEPING flag; the word
        # must OCR from the source photograph.
        import hashlib
        sha = hashlib.sha256(b"film").hexdigest()
        triage = td / "text-triage.json"
        triage.write_text(json.dumps({
            "film_sha256": sha,
            "entries": [{"shot_id": "S1",
                         "word": "HOUSEKEEPING",
                         "classification": "period-signage",
                         "reason": "running head on the "
                                   "source engraving"}]}))
        smap.write_text(json.dumps({"S1": [str(stray)]}))
        r = run(base + ["--stills-map", str(smap),
                        "--require-triage",
                        "--triage", str(triage),
                        "--film-sha256", sha])
        expect("period-signage without source photo blocks",
               r.returncode == 4 and "TRIAGE blocked" in r.stdout,
               r.stdout[-400:] + r.stderr[-200:])

        (td / "assets").mkdir()
        make_still(td / "assets" / "a1-source.png",
                   ["HOUSEKEEPING."])
        r = run(base + ["--stills-map", str(smap),
                        "--require-triage",
                        "--triage", str(triage),
                        "--film-sha256", sha])
        expect("period-signage readable on source photo clears",
               r.returncode == 0 and "TRIAGE triaged" in r.stdout,
               r.stdout[-400:] + r.stderr[-200:])

        # CLI filter (CR PR #8): metadata substring/fuzzy
        # matches must not suppress a separate recovered
        # word. HOUSE is a substring of metadata
        # HOUSEKEEPING, TREASURF one edit from metadata
        # TREASURE; neither is declared on screen, so
        # both stay flagged for triage. Exact declared
        # handling above is unchanged.
        manifest2 = json.loads(json.dumps(manifest))
        manifest2["shots"][0]["elements"][0]["text"] = \
            "REGISTERED VAULT"
        pool2 = json.loads(json.dumps(pool))
        pool2["assets"]["a1"]["identity_as_read"] = \
            "HOUSEKEEPING TREASURE weekly"
        pool2["assets"]["a1"]["narration_line"] = ""
        pm2 = td / "manifest2.json"
        pm2.write_text(json.dumps(manifest2))
        pp2 = td / "pool2.json"
        pp2.write_text(json.dumps(pool2))
        meta = td / "meta.png"
        make_still(meta, ["HOUSE", "TREASURF"])
        smap.write_text(json.dumps({"S1": [str(meta)]}))
        r = run([str(HERE / "unexpected_text_scan.py"),
                 "--manifest", str(pm2), "--shotlist", str(ps),
                 "--pool", str(pp2),
                 "--stills-map", str(smap)])
        expect("metadata substring/fuzzy cannot suppress "
               "recovered words",
               r.returncode == 0
               and "FLAG S1: HOUSE" in r.stdout
               and "FLAG S1: TREASURF" in r.stdout,
               r.stdout[-400:] + r.stderr[-200:])

        # Declared substring tolerance preserved: HOUSE
        # read from a still whose declared on-screen
        # word is HOUSEKEEPING is an OCR split, no flag.
        manifest3 = json.loads(json.dumps(manifest))
        manifest3["shots"][0]["elements"][0]["text"] = \
            "HOUSEKEEPING"
        pm3 = td / "manifest3.json"
        pm3.write_text(json.dumps(manifest3))
        house = td / "house.png"
        make_still(house, ["HOUSE"])
        smap.write_text(json.dumps({"S1": [str(house)]}))
        r = run([str(HERE / "unexpected_text_scan.py"),
                 "--manifest", str(pm3), "--shotlist", str(ps),
                 "--pool", str(pp),
                 "--stills-map", str(smap)])
        expect("declared-word substring tolerance preserved",
               r.returncode == 0 and "FLAG" not in r.stdout,
               r.stdout[-400:] + r.stderr[-200:])

        # Rendered edge word through real OCR + CLI
        # triage (CR PR #8 additional minor; the mock
        # edge-veto cases below are supplemental only):
        # HOUSEKEEPING rendered at the top frame edge,
        # straddling a tile boundary, undeclared — real
        # OCR coordinate conversion and edge collection
        # must surface it, and CLI triage must block on
        # the untriaged flag.
        edge = td / "edge.png"
        make_still_at(edge, "HOUSEKEEPING.", (300, 8))
        smap.write_text(json.dumps({"S1": [str(edge)]}))
        empty_triage = td / "empty-triage.json"
        empty_triage.write_text(json.dumps(
            {"film_sha256": sha, "entries": []}))
        r = run(base + ["--stills-map", str(smap),
                        "--require-triage",
                        "--triage", str(empty_triage),
                        "--film-sha256", sha])
        expect("rendered edge word flagged through real "
               "OCR and blocks CLI triage",
               r.returncode == 4
               and "FLAG S1: HOUSEKEEPING" in r.stdout
               and "TRIAGE blocked" in r.stdout,
               r.stdout[-400:] + r.stderr[-200:])

    # Edge-word veto (CR PR #8): HOUSE edge-dropped by two
    # tile passes (conf 80) is re-admitted unless a longer
    # recovered word meeting --min-conf overlaps its box.
    # ocr_words is monkeypatched at the scan_still
    # boundary: whole-frame pass recovers the longer word,
    # two tile passes edge-drop HOUSE.
    sys.path.insert(0, str(HERE))
    import unexpected_text_scan as uts  # noqa: E402
    _real_ocr = uts.ocr_words
    _edge_box = (90.0, 80.0, 100.0, 30.0)

    def _scan_with(longer, conf, box):
        calls = [0]

        def fake_ocr(img, region=None, scale=1.0, frame=None,
                     psm=11, edge_words=None,
                     word_boxes=None):
            calls[0] += 1
            if calls[0] == 1:  # whole-frame pass
                if word_boxes is not None and box is not None:
                    word_boxes.setdefault(longer, []).append(
                        (box, conf))
                return {longer: conf}
            if calls[0] in (2, 3) and edge_words is not None:
                prev = edge_words.get("HOUSE")
                regions = prev[1] if prev else set()
                regions.add(region)
                edge_words["HOUSE"] = (80.0, regions,
                                       _edge_box)
            return {}

        uts.ocr_words = fake_ocr
        try:
            with tempfile.TemporaryDirectory() as td2:
                still = Path(td2) / "still.png"
                Image.new("RGB", (1280, 720)).save(still)
                return uts.scan_still(still, min_conf=40.0)
        finally:
            uts.ocr_words = _real_ocr

    _overlap_box = (90.0, 80.0, 220.0, 30.0)
    _far_box = (900.0, 600.0, 220.0, 30.0)
    found = _scan_with("HOUSEKEEPING", 20.0, _overlap_box)
    expect("weak longer read cannot veto edge word",
           found.get("HOUSE") == 80.0, str(found))
    found = _scan_with("HOUSEKEEPING", 80.0, _overlap_box)
    expect("strong overlapping longer read vetoes edge word",
           "HOUSE" not in found
           and found.get("HOUSEKEEPING") == 80.0, str(found))
    found = _scan_with("HOUSEKEEPING", 80.0, _far_box)
    expect("strong longer read elsewhere cannot veto edge word",
           found.get("HOUSE") == 80.0, str(found))
    found = _scan_with("OTHER", 20.0, _overlap_box)
    expect("weak overlapping box cannot veto edge word",
           found.get("HOUSE") == 80.0, str(found))

    print("TEXT SCAN NEGATIVE TESTS: " + ("FAIL" if failures else "PASS"))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
