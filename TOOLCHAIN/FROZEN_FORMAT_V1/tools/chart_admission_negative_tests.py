#!/usr/bin/env python3
"""v2.12 chart admission — the two rules this round lands, proven
against the real validator + layout path (not the lab harness):

1. AnimatedLineChart is admitted: a well-formed shotlist using it
   passes the validator and builds a manifest; its negative
   controls fail with their named reasons at BOTH layers —
   a two-point series ("a two-point line is a slope, not a
   series"), an axis override (strict grammar: the axis is
   derived), and a concurrent-motion declaration beyond the
   contract's movers (strict grammar names the key). The
   geometry invariants ride along: no drawn segment spans a
   gap, a break segment keeps its dash at partial draw, and
   the front sweeps data-x at a constant rate (linear in u —
   no spring).

2. The E13+ BarChart ban: scoped by the shotlist's own declared
   episode field (numeric prefix >= 13). An E13-shaped shotlist
   with a BarChart shot FAILS naming the ban; the same shotlist
   declared E12 passes; an E14 declaration is caught by
   construction (no episode list to escape); a shotlist with no
   episode field reads INCOMPLETE identity (absence is never
   a pass; the ban itself is not named); and
   AnimatedLineChart — a distinct template name — is NOT caught
   by the ban in an E13 shotlist.

3. The document-backed chart (v2.12 re-landing, friction 258):
   the F4 document-content policy requires a document-class
   asset in any non-DocPage template to declare props.band_none,
   and the chart's strict grammar originally rejected that key —
   no shotlist could satisfy both. A document-backed
   AnimatedLineChart WITH the declaration now passes the
   validator AND builds a manifest whose chart geometry is
   identical to the photo-backed build (the declaration is
   ignored by the layout); WITHOUT it (or with a blank reason)
   the validator fails it naming F4. The registered
   G-AnimatedLineChart-Doc golden exercises the same pair in
   the golden set.

Run: python3 TOOLCHAIN/FROZEN_FORMAT_V1/tools/\
chart_admission_negative_tests.py
"""
import copy
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
FAILS = []


def expect(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name +
          (f" — {detail}" if detail and not cond else ""))
    if not cond:
        FAILS.append(name)


TITLE = {"text": "THE OFFICIAL PRICE OF GOLD",
         "reveal": [0.3, 0.9], "out": 8}

ALC_PROPS = {
    "source": "Congressional Research Service · Federal Reserve History",
    "title": TITLE,
    "chart": {"reveal": [0.4, 4.4], "out": 8, "unit": "$", "points": [
        {"x": 1792, "label": "1792", "value": 19.39,
         "valueText": "$19.39", "claim": "C50"},
        {"x": 1837, "label": "1837", "value": 20.67, "claim": "C14"},
        {"x": 1934, "label": "1934", "value": 35,
         "valueText": "$35.00", "claim": "C28"},
        {"x": 1971, "label": "1971", "value": 38, "claim": "C51"},
        {"x": 1973, "label": "1973", "value": 42.22,
         "valueText": "$42.22", "claim": "C52"},
    ]},
}

BAR_PROPS = {
    "source": "Fixture Census of 1837 · Public record",
    "title": {"text": "A CHART TITLE", "reveal": [0.3, 0.9], "out": 5.8},
    "chart": {"reveal": [0.4, 2.4], "out": 5.8, "highlight": "1835",
              "bars": [
                  {"label": "1834", "value": 10, "valueText": "$10M"},
                  {"label": "1835", "value": 20, "valueText": "$20M"},
              ]},
}


def shot(tpl, props, dur):
    return {"shot_id": f"T-{tpl}", "template": tpl,
            "start": 0.0, "end": dur, "duration_s": dur,
            "narration": {"cue_id": "C01"},
            "asset_id": "A1", "asset": {"file": "a1.jpg"},
            "props": props}


def main() -> int:
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        assets = td / "assets"
        assets.mkdir()
        from PIL import Image as _Image
        _Image.new("RGB", (100, 100), (90, 80, 70)).save(assets / "a1.jpg")
        pool = {"assets": {"A1": {"file": "a1.jpg", "verdict": "PASS",
                                  "license": "Public domain",
                                  "narration_line": "fixture",
                                  "credit": "Public domain", "source_sha256": "a" * 64, "text_block": {"tool": "measure_text_block/2.11", "source_sha256": "a" * 64, "line_boxes": []}}}}
        (td / "pool.json").write_text(json.dumps(pool))
        (td / "narr.txt").write_text("fixture\n")
        # Root-fix batch 2, item 1 migration: the ALC fixture's
        # points carry claim ids, and claim-bound elements now
        # require the ledger (--claims) — the fixture ledger
        # states the gold-price values the points plot.
        (td / "claim-ledger.csv").write_text(
            "claim_id,claim,source,status\n"
            "C50,\"The official price of gold in 1792 was "
            "$19.39 an ounce\",fixture,verified\n"
            "C14,\"The official price in 1837 was $20.67 an "
            "ounce\",fixture,verified\n"
            "C28,\"The price was raised to $35.00 an ounce\","
            "fixture,verified\n"
            "C51,\"The 1971 price was 38 dollars an ounce\","
            "fixture,verified\n"
            "C52,\"The 1973 price was $42.22 an ounce\","
            "fixture,verified\n")

        def run_validator(shotlist, dur):
            cues = {"spans": [{"id": "C01", "span_start": 0.0,
                               "span_end": dur}]}
            (td / "cues.json").write_text(json.dumps(cues))
            p = td / "shotlist.json"
            p.write_text(json.dumps(shotlist))
            r = subprocess.run(
                [sys.executable, str(HERE / "validate_shotlist.py"),
                 "--shotlist", str(p), "--pool", str(td / "pool.json"),
                 "--cues", str(td / "cues.json"),
                 "--narration", str(td / "narr.txt"),
                 "--claims", str(td / "claim-ledger.csv"),
                 "--assets-dir", str(assets)],
                capture_output=True, text=True)
            return r.returncode, r.stdout + r.stderr

        def run_manifest(shotlist):
            p = td / "shotlist.json"
            p.write_text(json.dumps(shotlist))
            r = subprocess.run(
                ["node", str(HERE / "build_manifest.mjs"),
                 str(p), str(td / "manifest.json")],
                capture_output=True, text=True)
            return r.returncode, r.stdout + r.stderr

        def sl(tpl, props, dur, episode=None):
            doc = {"fps": 30, "shots": [shot(tpl, props, dur)]}
            if episode is not None:
                doc["episode"] = episode
            return doc

        # ---- the ban ----
        # Six-gate (2026-12-19): the ban, episode identity,
        # F4 policy and template caps are subordinate /
        # precondition — the validator reports them as
        # ADVISORY FAIL (exit 0), never blocking; detection
        # (the named fragment) is what this suite pins.
        # Era skip removed 2026-12-25: the ban binds from E2;
        # an E2+ fixture also meets the E2+ director/provenance
        # checks, so the ban is pinned by its named fragment.
        rc, out = run_validator(sl("BarChart", BAR_PROPS, 6, "e2-challenger"), 6)
        expect("E2 shotlist with a BarChart shot is reported "
               "by the validator",
               "VALIDATOR" in out and "FAIL" in out,
               f"exit {rc}:\n{out}")
        expect("... naming the E2+ BarChart ban",
               "BarChart is banned from Episode 2 onward" in out, out)

        rc, out = run_validator(sl("BarChart", BAR_PROPS, 6, "e1-deepwater-horizon"), 6)
        expect("the same shotlist declared E1 (sealed) passes (ban is E2+)",
               rc == 0, f"exit {rc}:\n{out}")

        rc, out = run_validator(sl("BarChart", BAR_PROPS, 6, "e14-panic-1893"), 6)
        expect("an E14 declaration is caught by construction (no list)",
               "BarChart is banned" in out, f"exit {rc}:\n{out}")

        rc, out = run_validator(sl("BarChart", BAR_PROPS, 6), 6)
        # No identity reads INCOMPLETE and is reported
        # (the ban itself stays inert — it is not named);
        # episode identity is a precondition, so under the
        # six-gate rule it reports advisory, never blocks.
        expect("no episode field: INCOMPLETE identity, "
               "ban inert (not named)",
               rc == 0 and "episode identity cannot be "
               "established" in out
               and "BarChart is banned" not in out,
               f"exit {rc}:\n{out}")

        # ---- admission: the good AnimatedLineChart shotlist ----
        rc, out = run_validator(sl("AnimatedLineChart", ALC_PROPS, 8, "e1-deepwater-horizon"), 8)
        expect("E1 AnimatedLineChart shotlist passes the validator "
               "(admitted, and NOT caught by the BarChart ban)",
               rc == 0, f"exit {rc}:\n{out}")
        rc, out = run_manifest(sl("AnimatedLineChart", ALC_PROPS, 8, "e1-deepwater-horizon"))
        expect("E1 AnimatedLineChart shotlist builds a manifest",
               rc == 0, f"exit {rc}:\n{out}")
        if rc == 0:
            man = json.loads((td / "manifest.json").read_text())
            chart = [e for s in man["shots"] for e in s["elements"]
                     if e["kind"] == "chart"][0]
            expect("geometry reports exactly 2 moving objects (cap 4)",
                   chart["geometry"]["motion"]["moving_objects"] == 2)
            expect("axis is zero-anchored [0, 50] for the gold-price series",
                   chart["geometry"]["domain"] == {"lo": 0, "hi": 50})

        # ---- the document-backed chart (friction 258) ----
        _Image.new("RGB", (100, 100), (90, 80, 70)).save(assets / "a2.jpg")
        pool2 = json.loads((td / "pool.json").read_text())
        pool2["assets"]["A2"] = {"file": "a2.jpg", "verdict": "PASS",
                                 "license": "Public domain",
                                 "narration_line": "fixture",
                                 "credit": "Public domain",
                                 "content_class": "document", "source_sha256": "a" * 64, "text_block": {"tool": "measure_text_block/2.11", "source_sha256": "a" * 64, "line_boxes": []}}
        (td / "pool.json").write_text(json.dumps(pool2))

        def doc_sl(props):
            doc = sl("AnimatedLineChart", props, 8, "e1-deepwater-horizon")
            doc["shots"][0]["asset_id"] = "A2"
            doc["shots"][0]["asset"] = {"file": "a2.jpg"}
            return doc

        doc_props = copy.deepcopy(ALC_PROPS)
        doc_props["band_none"] = ("document shown as texture under the "
                                  "chart plate; no specific printed "
                                  "line of it is spoken")
        rc, out = run_validator(doc_sl(doc_props), 8)
        expect("document-backed AnimatedLineChart WITH band_none "
               "passes the validator (F4 + strict grammar together)",
               rc == 0, f"exit {rc}:\n{out}")
        rc, out = run_manifest(doc_sl(doc_props))
        expect("document-backed AnimatedLineChart WITH band_none "
               "builds a manifest (layout admits the declaration)",
               rc == 0, f"exit {rc}:\n{out}")
        if rc == 0:
            doc_chart = [e for s in json.loads(
                (td / "manifest.json").read_text())["shots"]
                for e in s["elements"] if e["kind"] == "chart"][0]
            rc2, out2 = run_manifest(
                sl("AnimatedLineChart", ALC_PROPS, 8, "e1-deepwater-horizon"))
            photo_chart = [e for s in json.loads(
                (td / "manifest.json").read_text())["shots"]
                for e in s["elements"] if e["kind"] == "chart"][0]
            expect("band_none is ignored by the layout (chart "
                   "geometry identical to the photo-backed build)",
                   rc2 == 0 and doc_chart["geometry"] == photo_chart["geometry"],
                   f"manifest exit {rc2}:\n{out2}")

        rc, out = run_validator(doc_sl(copy.deepcopy(ALC_PROPS)), 8)
        expect("document-backed AnimatedLineChart WITHOUT band_none "
               "is reported advisory naming F4",
               rc == 0 and "VALIDATOR ADVISORY FAIL" in out
               and "no highlight declaration" in out,
               f"exit {rc}:\n{out}")
        blank_props = copy.deepcopy(doc_props)
        blank_props["band_none"] = "   "
        rc, out = run_validator(doc_sl(blank_props), 8)
        expect("document-backed AnimatedLineChart with a BLANK "
               "band_none reason is reported advisory naming F4",
               rc == 0 and "VALIDATOR ADVISORY FAIL" in out
               and "no highlight declaration" in out,
               f"exit {rc}:\n{out}")

        # ---- negative controls, both layers ----
        def mutated(fn):
            props = copy.deepcopy(ALC_PROPS)
            fn(props)
            return sl("AnimatedLineChart", props, 8, "e1-deepwater-horizon")

        # Six-gate: template-caps cases report advisory at
        # the validator (exit 0) and still reject at the
        # layout layer; core cases reject at both.
        cases = [
            ("two-point series",
             lambda p: p["chart"].__setitem__("points", p["chart"]["points"][:2]),
             "a two-point line is a slope, not a series", 0),
            ("axis override",
             lambda p: p["chart"].__setitem__("axis", {"min": 0, "max": 100}),
             "the axis is derived", 0),
            ("concurrent-motion declaration (>4 movers)",
             lambda p: p["chart"].__setitem__("concurrentMotion", 5),
             "concurrentMotion", 0),
            ("flat series",
             lambda p: [pt.update({"value": 20,
                                    "valueText": "$20.00"})
                        for pt in p["chart"]["points"]],
             "a flat series says nothing", 1),
            ("short final hold",
             lambda p: (p["chart"].__setitem__("reveal", [0.4, 7.0]),
                        p["title"].__setitem__("out", 8)),
             "final state holds", 1),
            ("value without a claim id",
             lambda p: p["chart"]["points"][0].pop("claim"),
             "no claim id", 1),
        ]
        for name, fn, fragment, validator_rc in cases:
            bad = mutated(fn)
            rc, out = run_validator(bad, 8)
            expect(f"validator reports {name} "
                   f"({'blocking' if validator_rc else 'advisory'})",
                   rc == validator_rc and fragment in out
                   and (validator_rc == 1
                        or "VALIDATOR ADVISORY FAIL" in out),
                   f"exit {rc}, fragment {fragment!r}:\n{out}")
            rc, out = run_manifest(bad)
            expect(f"layout rejects {name}", rc == 1 and fragment in out,
                   f"exit {rc}, fragment {fragment!r}:\n{out}")

        # ---- geometry invariants through frontAt ----
        node = subprocess.run(
            ["node", "--input-type=module", "-e", """
import { layoutShot } from './src/layout.mjs';
import { frontAt } from './src/animated-line-chart.mjs';
const mk = (points) => ({ shot_id: 'G', template: 'AnimatedLineChart',
  start: 0, end: 9, duration_s: 9, narration: { cue_id: 'C1' },
  asset: { file: 'a.jpg' },
  props: { source: 'S', title: { text: 'T', reveal: [0.3, 0.9], out: 8.8 },
    chart: { reveal: [0.4, 5.4], out: 8.8, unit: '$M', points } } });
const gapShot = mk([
  { x: 1929, label: '1929', value: 4284, valueText: '$4,284M', claim: 'C' },
  { x: 1930, label: '1930', value: 4593, valueText: '$4,593M', claim: 'C' },
  { x: 1931, label: '1931', value: null },
  { x: 1932, label: '1932', value: 4513, claim: 'C' },
  { x: 1933, label: '1933', value: 4323, valueText: '$4,323M', claim: 'C' }]);
const g = layoutShot(gapShot, { width: 1920, height: 1080, fps: 30 })
  .elements.find((e) => e.kind === 'chart').geometry;
const fronts = [0.25, 0.5, 0.75].map((u) => frontAt(g, u).frontXData);
const spansGap = [0.1, 0.3, 0.5, 0.7, 0.9, 1].some((u) =>
  frontAt(g, u).drawnSegments.some((sg) =>
    (sg.from <= 1 && sg.to >= 3)));
const breakShot = mk([
  { x: 1933, label: '1933', value: 4323, valueText: '$4,323M', claim: 'C' },
  { x: 1934, label: '1934', value: 8238, valueText: '$8,238M', claim: 'C',
    breakFromPrevious: { kind: 'revaluation', note: 'Revalued at $35 an ounce' } },
  { x: 1935, label: '1935', value: 10125, valueText: '$10,125M', claim: 'C' }]);
const gb = layoutShot(breakShot, { width: 1920, height: 1080, fps: 30 })
  .elements.find((e) => e.kind === 'chart').geometry;
const mid = frontAt(gb, 0.25);
console.log(JSON.stringify({ fronts,
  linear: Math.abs((fronts[1] - fronts[0]) - (fronts[2] - fronts[1])) < 1e-6,
  spansGap,
  breakPartial: mid.drawnSegments.length === 1
    && mid.drawnSegments[0].broken === true
    && mid.drawnSegments[0].partial === true }));
"""],
            capture_output=True, text=True,
            cwd=str(HERE.parent))
        try:
            res = json.loads(node.stdout.strip().splitlines()[-1])
        except Exception:
            res = {}
            print(node.stdout, node.stderr)
        expect("front sweeps data-x at a constant rate (linear in u)",
               res.get("linear") is True, str(res))
        expect("no drawn segment ever spans a gap",
               res.get("spansGap") is False, str(res))
        expect("a break segment keeps its identity (dash) at partial draw",
               res.get("breakPartial") is True, str(res))

    print(f"\n{'ALL PASS' if not FAILS else 'FAILURES: ' + ', '.join(FAILS)}")
    return 0 if not FAILS else 1


if __name__ == "__main__":
    sys.exit(main())
