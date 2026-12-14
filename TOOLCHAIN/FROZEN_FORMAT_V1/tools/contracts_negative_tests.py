#!/usr/bin/env python3
"""FROZEN FORMAT — negative tests for the template contracts
(stability build, 2026-11-24; shora #4).

src/contracts.json declares each template's tested input
envelope; tools/validate_shotlist.py enforces it. These tests
pin the enforcement:

  GOOD complete episode-style data          -> exit 0
  BAD  PhotoCard without props.card         -> contract names it
  BAD  PhotoFull without props.focal        -> contract names it
       (the E7_29 headless-portrait class: a cover crop with no
       recorded focal point)
  BAD  aspect outside the envelope, read
       from the pool record's width/height  -> contract names it
  BAD  aspect outside the envelope, read
       from the asset file itself           -> contract names it
  BAD  DocPage docAspect outside envelope   -> contract names it
  BAD  shot missing a required field        -> contract names it

Fixtures are generated in a temp dir (real PIL images, so the
aspect reads are real). Nothing here touches an episode.

Usage: python3 tools/contracts_negative_tests.py
Exit 0 when every expectation holds.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
VALIDATOR = HERE / "validate_shotlist.py"


def main() -> int:
    fails = []

    def expect(name, cond, detail=""):
        print(f"{'PASS' if cond else 'FAIL'}: {name}"
              + (f" — {detail}" if detail and not cond else ""))
        if not cond:
            fails.append(f"{name}: {detail}")

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        assets = td / "assets"
        assets.mkdir()
        Image.new("RGB", (1600, 1000), (100, 90, 80)).save(
            assets / "wide.jpg")
        Image.new("RGB", (100, 2000), (100, 90, 80)).save(
            assets / "tall.jpg")
        cues = {"spans": [
            {"id": "C1", "span_start": 0.0, "span_end": 6.0,
             "text": "the bankers met at noon"},
            {"id": "C2", "span_start": 6.0, "span_end": 12.0,
             "text": "depositors lost their savings"}]}
        (td / "cues.json").write_text(json.dumps(cues))

        def pool_with(entry_extra=None, file="wide.jpg"):
            entry = {"file": file, "verdict": "PASS",
                     "license": "Public domain",
                     "narration_line": "the bankers met at noon",
                     "credit": "Public domain"}
            if entry_extra:
                entry.update(entry_extra)
            # Lab shape (synthetic pool, no episode):
            # episode-scoped checks read NOT_APPLICABLE.
            return {"synthetic": True, "assets": {"A1": entry}}

        def shot(tpl, props, cue="C1", start=0.0, asset=True,
                 asset_id="A1", file="wide.jpg"):
            s = {"shot_id": f"T-{tpl}", "template": tpl,
                 "start": start, "end": start + 6.0,
                 "duration_s": 6.0,
                 "narration": {"cue_id": cue},
                 "props": props}
            if asset:
                s["asset_id"] = asset_id
                s["asset"] = {"file": file}
                s["credit"] = "Public domain"
            return s

        def run(shots, pool):
            ps = td / "shotlist.json"
            pp = td / "pool.json"
            ps.write_text(json.dumps({"shots": shots}))
            pp.write_text(json.dumps(pool))
            # v2.11 (CE-2): narration derived from the case's
            # own cue texts, so the F-31 narration binding
            # runs without becoming the variable under test.
            spans = json.loads(
                (td / "cues.json").read_text()).get("spans", [])
            narr = td / "narr.txt"
            narr.write_text("\n".join(
                s.get("text", "") for s in spans if s.get("text"))
                + "\n")
            r = subprocess.run(
                [sys.executable, str(VALIDATOR), "--shotlist", str(ps),
                 "--pool", str(pp), "--cues", str(td / "cues.json"),
                 "--narration", str(narr),
                 "--assets-dir", str(assets)],
                capture_output=True, text=True)
            return r.returncode, r.stdout + r.stderr

        focal = {"x": 0.5, "y": 0.5}
        good_pool = pool_with()
        good_pool["assets"]["A2"] = {
            "file": "wide.jpg", "verdict": "PASS",
            "license": "Public domain",
            "narration_line": "depositors lost their savings",
            "credit": "Public domain"}
        good = [
            shot("PhotoFull", {"focal": focal,
                               "caption": {"text": "A CAPTION",
                                           "reveal": [0.4, 1.0],
                                           "out": 5.8}}),
            shot("NumberCard",
                 {"focal": focal,
                  "value": {"text": "153", "count": True,
                            "reveal": [0.4, 2.0], "out": 5.8},
                  "label": {"text": "PEOPLE LIVED",
                            "reveal": [0.4, 1.0], "out": 5.8}},
                 cue="C2", start=6.0, asset_id="A2"),
        ]
        rc, out = run(good, good_pool)
        expect("GOOD complete episode-style data passes", rc == 0,
               out)

        rc, out = run([shot("PhotoCard", {"focal": focal})],
                      pool_with())
        expect("BAD PhotoCard without props.card is rejected by "
               "the contract",
               rc == 1 and "contract requires props.card" in out,
               out)

        rc, out = run([shot("PhotoFull", {})], pool_with())
        expect("BAD PhotoFull without props.focal is rejected by "
               "the contract (E7_29 class)",
               rc == 1 and "contract requires a recorded "
               "props.focal" in out, out)

        rc, out = run([shot("PhotoFull", {"focal": focal})],
                      pool_with({"width": 100, "height": 2000}))
        expect("BAD aspect outside the envelope (pool record) is "
               "rejected by the contract",
               rc == 1 and "outside the contract envelope" in out,
               out)

        tall_shot = shot("PhotoFull", {"focal": focal})
        tall_shot["asset"] = {"file": "tall.jpg"}
        rc, out = run([tall_shot], pool_with(file="tall.jpg"))
        expect("BAD aspect outside the envelope (asset file) is "
               "rejected by the contract",
               rc == 1 and "outside the contract envelope" in out
               and "the asset file" in out, out)

        doc = shot("DocPage",
                   {"docAspect": 4.0,
                    "band": {"x0": 0.15, "y0": 0.3, "x1": 0.85,
                             "y1": 0.7},
                    "bandWindow": {"reveal": [0.4, 1.6], "out": 5.8}})
        rc, out = run([doc], pool_with())
        expect("BAD DocPage docAspect outside the envelope is "
               "rejected by the contract",
               rc == 1 and "outside the contract envelope" in out,
               out)

        nofield = shot("PhotoFull", {"focal": focal})
        del nofield["narration"]
        rc, out = run([nofield], pool_with())
        expect("BAD shot missing a required field is rejected "
               "by the contract",
               rc == 1 and "contract requires shot field" in out,
               out)

    print()
    if fails:
        print(f"CONTRACTS NEGATIVE TESTS: FAIL ({len(fails)})")
        for f in fails:
            print(" -", f)
        return 1
    print("CONTRACTS NEGATIVE TESTS: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
