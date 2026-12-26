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

        # Phase 2: identical still bytes are OCR'd once —
        # the memoised result is the scan's own, and a
        # distinct still is still scanned in full.
        import importlib.util as _ilu
        _sp = _ilu.spec_from_file_location(
            "uts_memo", Path(__file__).resolve().parent
            / "unexpected_text_scan.py")
        uts = _ilu.module_from_spec(_sp)
        _sp.loader.exec_module(uts)
        calls = []
        _real = uts.scan_still
        uts.scan_still = lambda p: calls.append(p) or _real(p)
        twin = td / "twin.png"
        twin.write_bytes(doc.read_bytes())
        first = uts._scan_still_once(doc)
        again = uts._scan_still_once(twin)
        other = td / "other.png"
        make_still(other, ["TICKETS"])
        third = uts._scan_still_once(other)
        expect("scan memo: byte-identical stills are OCR'd once, "
               "with the scan's own result",
               len(calls) == 2 and first == again
               and first == _real(doc) and third != first,
               f"calls={len(calls)}")
    print("TEXT SCAN NEGATIVE TESTS: " + ("FAIL" if failures else "PASS"))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
