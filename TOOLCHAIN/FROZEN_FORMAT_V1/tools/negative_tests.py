#!/usr/bin/env python3
"""FROZEN FORMAT v1.6 — negative tests for the chart templates
(+ iteration -05: DocPage zoom centre, NumberCard final-value hold;
+ iteration -06: DocPage land-and-hold, band draw-on;
+ format v2.0: chart data-source credits, credit/pool binding,
  document-content declarations, banded DocPage landing,
  plate-hug + MapShot glue manifest gates;
+ root-fix build 2026-11-23: KineticStatement groups window
  derivation + tail rule, rendered-string audit, asset-binding
  audit, focal range + face geometry, QuoteCard backdrop).

Proves the two enforcement layers catch an out-of-limits prop for
EVERY new template: the pre-render validator (rule named; exit 1
only for core evidence, ADVISORY FAIL exit 0 for subordinate
rules under the six-gate rule, 2026-12-19) and the layout engine
itself (build_manifest.mjs fails — the render would fail). A
matching GOOD shot list must pass the validator clean. Fixtures
are generated in a temp dir; nothing here touches an episode.

Usage: python3 tools/negative_tests.py
Exit 0 when every expectation holds.
"""
import copy
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _write_narration(cues_path, pool_path, out_path):
    """v2.11 (CE-2): the narration file for one case, built
    from the case's own data — the cue spans' texts in
    order; where this suite's older sections carry no cue
    texts at all, the pool's narration_line values (the
    lines the mini-episode speaks, per its own pool).
    F-31 earns the validator no PASS without --narration;
    the binding is not the variable these cases test."""
    spans = json.loads(Path(cues_path).read_text()).get(
        "spans", [])
    lines = [s.get("text", "") for s in spans if s.get("text")]
    if not lines:
        pool = json.loads(Path(pool_path).read_text())
        lines = [e.get("narration_line", "")
                 for e in (pool.get("assets") or {}).values()
                 if e.get("narration_line")]
    Path(out_path).write_text("\n".join(lines) + "\n")
    return out_path
LIB = HERE.parent

TITLE = {"text": "A CHART TITLE", "reveal": [0.3, 0.9], "out": 5.8}
WIN = {"reveal": [0.4, 2.2], "out": 5.8}

GOOD_PROPS = {
    "MoneyFlow": {
        "title": TITLE,
        "flow": {**WIN, "sources": [
            {"label": "LOCAL DEPOSITS", "value": 412, "valueText": "$412k"},
            {"label": "FARMERS' NOTES", "value": 268, "valueText": "$268k"},
            {"label": "BORROWED COIN", "value": 96, "valueText": "$96k"}],
            "target": {"label": "JACKSON COUNTY BANK", "value": 776, "valueText": "$776k"}},
    },
    "BarChart": {
        "title": TITLE,
        "chart": {**WIN, "bars": [
            {"label": "1834", "value": 9, "valueText": "9"},
            {"label": "1835", "value": 14, "valueText": "14"},
            {"label": "1836", "value": 23, "valueText": "23"},
            {"label": "1837", "value": 40, "valueText": "40"}], "highlight": "1837"},
    },
    "LineChart": {
        "title": TITLE,
        "chart": {**WIN, "points": [
            {"label": "1834", "value": 95, "valueText": "$95M"},
            {"label": "1835", "value": 121},
            {"label": "1836", "value": 140},
            {"label": "1837", "value": 149, "valueText": "$149M"},
            {"label": "1838", "value": 116},
            {"label": "1839", "value": 135, "valueText": "$135M"}]},
    },
    "WaterfallChart": {
        "title": TITLE,
        "chart": {**WIN,
                  "start": {"label": "SPECIE", "value": 100, "valueText": "$100k"},
                  "steps": [
                      {"label": "INSIDERS", "value": -38, "valueText": "-$38k"},
                      {"label": "REDEEMED", "value": -27, "valueText": "-$27k"},
                      {"label": "DEPOSITS", "value": 19, "valueText": "+$19k"},
                      {"label": "BORROW", "value": 12, "valueText": "+$12k"}],
                  "total": {"label": "LEFT", "value": 66, "valueText": "$66k"}},
    },
    "SlopeChart": {
        "title": TITLE,
        "chart": {**WIN, "beforeLabel": "OPEN · 1837", "afterLabel": "OPEN · 1839",
                  "highlight": "MICHIGAN", "lines": [
                      {"label": "MICHIGAN", "before": 40, "after": 9, "beforeText": "40", "afterText": "9"},
                      {"label": "OHIO", "before": 96, "after": 88, "beforeText": "96", "afterText": "88"},
                      {"label": "INDIANA", "before": 25, "after": 31, "beforeText": "25", "afterText": "31"},
                      {"label": "ILLINOIS", "before": 12, "after": 19, "beforeText": "12", "afterText": "19"}]},
    },
    "AreaCompare": {
        "title": TITLE,
        "caption": {"text": "WHAT THE LAW ALLOWED VS WHAT THE VAULTS HELD", "reveal": [1.2, 1.8], "out": 5.8},
        "chart": {**WIN,
                  "before": {"label": "AUTHORIZED CAPITAL", "value": 4000000, "valueText": "$4,000,000"},
                  "after": {"label": "SPECIE IN VAULT", "value": 350000, "valueText": "$350,000"}},
    },
    "ShareDonut": {
        "title": TITLE,
        "chart": {**WIN, "highlight": "LEAD AND NAILS", "segments": [
            {"label": "REAL COIN", "value": 8, "valueText": "8%"},
            {"label": "BANKS' NOTES", "value": 21, "valueText": "21%"},
            {"label": "LEAD AND NAILS", "value": 71, "valueText": "71%"}],
            "total": {"label": "THE NINE BOXES", "value": 100, "valueText": "100%"}},
    },
    "TimeBreakdown": {
        "title": TITLE,
        "chart": {**WIN, "beforeLabel": "1837", "afterLabel": "1839",
                  "beforeTotal": 100, "afterTotal": 100, "segments": [
                      {"label": "SPECIE", "before": 34, "after": 6, "beforeText": "34%", "afterText": "6%"},
                      {"label": "GOOD NOTES", "before": 41, "after": 22, "beforeText": "41%", "afterText": "22%"},
                      {"label": "LEAD & NAILS", "before": 25, "after": 72, "beforeText": "25%", "afterText": "72%"}]},
    },
    "UnitGrid": {
        "title": TITLE,
        "caption": {"text": "SEVENTEEN WERE COIN — THE REST WAS PAPER AND LEAD", "reveal": [1.4, 2.0], "out": 5.8},
        "chart": {**WIN, "total": 100, "highlighted": 17, "countText": "17 OF 100"},
    },
    "TimelineChart": {
        "title": TITLE,
        "chart": {**WIN, "axis": {"from": "1837-01", "to": "1839-12"}, "events": [
            {"label": "FREE BANKING ACT", "from": "1837-03", "to": "1837-09"},
            {"label": "FIRST EXAMINATIONS", "from": "1837-10", "to": "1838-04"},
            {"label": "SUSPENSIONS SPREAD", "from": "1838-05", "to": "1838-12"},
            {"label": "THE FAILURES", "from": "1839-01", "to": "1839-10"}],
            "milestones": [
                {"label": "ACT PASSES", "at": "1837-03"},
                {"label": "FIRST FAILURES", "at": "1839-01"}]},
    },
}

# template -> (mutation, expected fragment in the rejection output)
BAD = {
    "MoneyFlow": (lambda p: p["flow"]["target"].__setitem__("value", 700), "totals invariant"),
    "BarChart": (lambda p: p["chart"].__setitem__("bars", p["chart"]["bars"] * 3), "needs 2..8 bars"),
    "LineChart": (lambda p: [pt.__setitem__("value", 100) for pt in p["chart"]["points"]], "flat series"),
    "WaterfallChart": (lambda p: p["chart"]["total"].__setitem__("value", 60), "bridge does not close"),
    "SlopeChart": (lambda p: p["chart"].__setitem__("highlight", "TEXAS"), "not a line label"),
    "AreaCompare": (lambda p: p["chart"]["after"].__setitem__("value", 3000), "ratio"),
    "ShareDonut": (lambda p: p["chart"]["segments"][2].__setitem__("value", 60), "totals invariant"),
    "TimeBreakdown": (lambda p: p["chart"].__setitem__("afterTotal", 90), "totals invariant"),
    "UnitGrid": (lambda p: p["chart"].__setitem__("highlighted", 117), "highlighted"),
    "TimelineChart": (lambda p: p["chart"]["events"][0].__setitem__("to", "1841-06"), "outside the axis"),
}


# Format v2.0: every chart fixture declares its DATA SOURCE — the
# on-screen credit renders from props.source, and a chart shot
# carries no free-text credit at all.
for _p in GOOD_PROPS.values():
    _p["source"] = "Fixture Census of 1837 · Public record"


def build_shotlist(props_by_template):
    shots = []
    templates = list(GOOD_PROPS)
    for i, tpl in enumerate(templates):
        props = copy.deepcopy(props_by_template[tpl])
        # Stability build: the template contracts require a
        # recorded focal for cover-cropped photo backings —
        # fixture data is episode data, so it carries one.
        props.setdefault("focal", {"x": 0.5, "y": 0.5})
        shots.append({
            "shot_id": f"N-{tpl}",
            "template": tpl,
            "start": i * 6.0, "end": i * 6.0 + 6.0, "duration_s": 6.0,
            "narration": {"cue_id": f"C{i + 1:02d}"},
            "asset_id": f"A{i + 1}",
            "asset": {"file": f"a{i + 1}.jpg"},
            "props": props,
        })
    return {"shots": shots}


def main() -> int:
    fails = []
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        assets = td / "assets"
        assets.mkdir()
        pool = {"synthetic": True, "assets": {}}
        # v2.11 (CE-2/F-35): real JPEGs, not 4-byte stubs —
        # the contract-aspect check opens the asset file;
        # at v2.10 its open failure was swallowed silently
        # (the F-35 hole), so the stubs passed unmeasured.
        # A real 100x100 image sits inside every template's
        # aspect envelope (0.35..3.4).
        from PIL import Image as _Image
        for i in range(len(GOOD_PROPS)):
            _Image.new("RGB", (100, 100), (90, 80, 70)).save(
                assets / f"a{i + 1}.jpg")
            pool["assets"][f"A{i + 1}"] = {"file": f"a{i + 1}.jpg", "verdict": "PASS",
                                           "license": "Public domain", "narration_line": "fixture",
                                           "credit": "Public domain"}
        # v2.7 D4: the DocPage fixtures below ride asset A1 with
        # the band {0.15, 0.3, 0.85, 0.7}. v2.9 (item 7): the
        # recorded text block is a MEASUREMENT-shaped record —
        # close to the band but not a copy of it.
        # v2.10 (harvest-8 M1): the provenance/ink verification
        # no longer skips unreadable or hash-less blocks
        # silently — it reports INCOMPLETE and the run is not
        # a PASS — so A1's page is a REAL drawn JPEG and the
        # block records its true source hash (the L418
        # fixture-correction pattern: the fixture was encoding
        # the old silent skip; the validator is not weakened).
        # v2.11 Batch 8 (CE-B8-1): completed to Class I — the
        # block is the page's real measurement and every
        # banded fixture below names its passage via
        # _derived_for (the band rect survives only as the
        # span-recovery input, never in a shotlist).
        from PIL import Image, ImageDraw
        # v2.12 (edge-grid P0): the measured page takes
        # the document recipe (warm paper / dark ink) —
        # the old dark-on-dark colours deviate 0.078 in
        # linear light, under B17-6's 0.09 ink floor, so
        # the shared measurer read the page as inkless.
        img = Image.new("RGB", (632, 1000), (232, 224, 205))
        dr = ImageDraw.Draw(img)
        for row in range(6):
            y = 330 + row * 55
            # v2.11 Batch 8 (CE-B8-1): word-bar segments —
            # a solid 410 px stroke is furniture to the
            # shared measurer; the bars are the ink the
            # band derivation grounds on.
            x = 110
            while x < 520:
                seg = min(x + 70, 520)
                dr.rectangle([x, y, seg, y + 7],
                             fill=(40, 36, 30))
                x = seg + 10
        img.save(assets / "a1.jpg")
        # v2.11 Batch 8 (CE-B8-1): the pool block is the
        # page's real whole-page measurement — the
        # hand-shaped block cannot ground a derivation.
        import measure_text_block as _mtb
        _a1_block = _mtb.measure(assets / "a1.jpg")
        pool["assets"]["A1"]["text_block"] = _a1_block
        (td / "pool.json").write_text(json.dumps(pool))

        def _derived_for(band_rect, block=None, page=None):
            """Class I band props naming the passage the
            authored band_rect covered (rows >= 40% inside
            its y-range), with the derived record, against
            A1's page unless block/page say otherwise.
            Deep-copied per call — cases mutate their
            shotlists."""
            block = block if block is not None else _a1_block
            page = page if page is not None \
                else assets / "a1.jpg"
            lbs = block["line_boxes"]
            rows = [i for i, b in enumerate(lbs)
                    if min(b[3], band_rect["y1"])
                    - max(b[1], band_rect["y0"])
                    >= 0.4 * (b[3] - b[1])]
            rec = _mtb.derive_band(
                page, block, {"lines": [rows[0], rows[-1]]})
            return json.loads(json.dumps({
                "passage": {"lines": [rows[0], rows[-1]]},
                "band_derived": rec}))
        cues = {"spans": [{"id": f"C{i + 1:02d}", "span_start": i * 6.0, "span_end": i * 6.0 + 6.0}
                          for i in range(len(GOOD_PROPS))]}
        (td / "cues.json").write_text(json.dumps(cues))

        def run_validator(shotlist):
            p = td / "shotlist.json"
            p.write_text(json.dumps(shotlist))
            r = subprocess.run(
                [sys.executable, str(HERE / "validate_shotlist.py"),
                 "--shotlist", str(p), "--pool", str(td / "pool.json"),
                 "--cues", str(td / "cues.json"),
                 "--narration", str(_write_narration(
                     td / "cues.json", td / "pool.json",
                     td / "narr.json")),
                 "--assets-dir", str(assets)],
                capture_output=True, text=True)
            return r.returncode, r.stdout + r.stderr

        def run_manifest(shotlist):
            p = td / "shotlist.json"
            p.write_text(json.dumps(shotlist))
            r = subprocess.run(
                ["node", str(HERE / "build_manifest.mjs"), str(p), str(td / "manifest.json")],
                capture_output=True, text=True)
            return r.returncode, r.stdout + r.stderr

        good = build_shotlist(GOOD_PROPS)
        rc, out = run_validator(good)
        print(f"GOOD shot list (10 chart templates): validator exit {rc} (want 0)")
        if rc != 0:
            fails.append(f"GOOD list rejected:\n{out}")
        rc, out = run_manifest(good)
        print(f"GOOD shot list: layout/manifest exit {rc} (want 0)")
        if rc != 0:
            fails.append(f"GOOD list failed layout:\n{out}")

        # Six-gate: these template-cap/label rules are
        # subordinate — validator reports advisory (exit 0);
        # the layout layer still rejects. Core-value cases
        # reject at the validator too.
        advisory_tpls = {"BarChart", "SlopeChart",
                         "TimeBreakdown", "TimelineChart"}
        for tpl, (mutate, fragment) in BAD.items():
            props = copy.deepcopy(GOOD_PROPS)
            mutate(props[tpl])
            bad = build_shotlist(props)
            rc, out = run_validator(bad)
            want_rc = 0 if tpl in advisory_tpls else 1
            ok = rc == want_rc and fragment in out and (
                want_rc == 1
                or "VALIDATOR ADVISORY FAIL" in out)
            print(f"BAD {tpl}: validator exit {rc}, rule named: {fragment in out} (want exit {want_rc} + rule)")
            if not ok:
                fails.append(f"{tpl}: validator did not report as expected:\n{out}")
            rc, out = run_manifest(bad)
            ok = rc == 1
            print(f"BAD {tpl}: layout/manifest exit {rc} (want 1 — render fails closed)")
            if not ok:
                fails.append(f"{tpl}: layout engine did not throw:\n{out}")

        # ---- iteration -05 rules: DocPage zoom centre + counter hold ----
        cues2 = {"spans": [{"id": "X1", "span_start": 0.0, "span_end": 6.0},
                           {"id": "X2", "span_start": 6.0, "span_end": 12.0}]}
        (td / "cues2.json").write_text(json.dumps(cues2))

        def extra_shotlist(doc_focus, last_anchor_at):
            return {"shots": [
                {"shot_id": "N-DocPage", "template": "DocPage",
                 "start": 0.0, "end": 6.0, "duration_s": 6.0,
                 "narration": {"cue_id": "X1"}, "asset_id": "A1",
                 "asset": {"file": "a1.jpg"}, "credit": "Public domain",
                 "props": {"docAspect": 0.63, "focus": doc_focus,
                           **_derived_for({"x0": 0.15, "y0": 0.3,
                                           "x1": 0.85, "y1": 0.7})}},
                {"shot_id": "N-NumberCard", "template": "NumberCard",
                 "start": 6.0, "end": 12.0, "duration_s": 6.0,
                 "narration": {"cue_id": "X2"}, "asset_id": "A2",
                 "asset": {"file": "a2.jpg"}, "credit": "Public domain",
                 "props": {"focal": {"x": 0.5, "y": 0.5},
                           "value": {"text": "$5,000", "count": False, "reveal": [0.0, 0.3],
                                     "out": 5.8,
                                     "anchors": [{"at": 0.0, "value": 0},
                                                 {"at": last_anchor_at, "value": 5000}]},
                           "label": {"text": "PAID IN", "reveal": [0.0, 0.3], "out": 5.8}}},
            ]}

        def run_validator2(shotlist):
            p = td / "shotlist2.json"
            p.write_text(json.dumps(shotlist))
            r = subprocess.run(
                [sys.executable, str(HERE / "validate_shotlist.py"),
                 "--shotlist", str(p), "--pool", str(td / "pool.json"),
                 "--cues", str(td / "cues2.json"),
                 "--narration", str(_write_narration(
                     td / "cues2.json", td / "pool.json",
                     td / "narr2.json")),
                 "--assets-dir", str(assets)],
                capture_output=True, text=True)
            return r.returncode, r.stdout + r.stderr

        def run_manifest2(shotlist):
            p = td / "shotlist2.json"
            p.write_text(json.dumps(shotlist))
            r = subprocess.run(
                ["node", str(HERE / "build_manifest.mjs"), str(p), str(td / "manifest2.json")],
                capture_output=True, text=True)
            return r.returncode, r.stdout + r.stderr

        good2 = extra_shotlist({"x0": 0.1, "y0": 0.2, "x1": 0.9, "y1": 0.8}, 3.0)
        rc, out = run_validator2(good2)
        print(f"GOOD -05 fixtures (DocPage + NumberCard): validator exit {rc} (want 0)")
        if rc != 0:
            fails.append(f"GOOD -05 fixtures rejected:\n{out}")
        rc, out = run_manifest2(good2)
        print(f"GOOD -05 fixtures: layout/manifest exit {rc} (want 0)")
        if rc != 0:
            fails.append(f"GOOD -05 fixtures failed layout:\n{out}")
        else:
            man2 = json.loads((td / "manifest2.json").read_text())
            doc = next(s for s in man2["shots"] if s["shot_id"] == "N-DocPage")
            zoom = next(e for e in doc["elements"] if e["kind"] == "doc").get("zoom") or {}
            ok = 1.5 - 0.011 <= zoom.get("z", 0) <= 2.0 + 0.011
            print(f"GOOD -05 DocPage end zoom z={zoom.get('z')} (want within [1.5, 2.0])")
            if not ok:
                fails.append(f"GOOD -05 DocPage zoom out of band: {zoom}")

        # Format v2.0: the centre rule binds only BAND-LESS shots —
        # the off-centre fixture is now a focus-only DocPage (with
        # its band_none declaration, so the centre rule is the one
        # that fires). A banded off-centre shot is the F1 POSITIVE
        # case below: it must now PASS, landing on its band.
        offcentre = extra_shotlist({"x0": 0.0, "y0": 0.2, "x1": 0.6, "y1": 0.8}, 3.0)
        del offcentre["shots"][0]["props"]["passage"]
        del offcentre["shots"][0]["props"]["band_derived"]
        offcentre["shots"][0]["props"]["band_none"] = "fixture: focus-only excerpt, no band"
        for name, shotlist, fragment, want_rc in (
            ("DocPage off-centre zoom target (focus-only)",
             offcentre, "zoom target centre", 1),
            # Six-gate: final-value hold is subordinate at
            # the validator (advisory); layout still rejects.
            ("NumberCard final-value hold shortfall",
             extra_shotlist({"x0": 0.1, "y0": 0.2, "x1": 0.9, "y1": 0.8}, 5.5), "final-value hold", 0),
        ):
            rc, out = run_validator2(shotlist)
            ok = rc == want_rc and fragment in out and (
                want_rc == 1
                or "VALIDATOR ADVISORY FAIL" in out)
            print(f"BAD {name}: validator exit {rc}, rule named: {fragment in out} (want exit {want_rc} + rule)")
            if not ok:
                fails.append(f"{name}: validator did not report as expected:\n{out}")
            rc, out = run_manifest2(shotlist)
            ok = rc == 1 and fragment in out
            print(f"BAD {name}: layout/manifest exit {rc}, rule named: {fragment in out} (want 1 + rule)")
            if not ok:
                fails.append(f"{name}: layout engine did not throw as expected:\n{out}")

        # ---- iteration -06 rules: DocPage land-and-hold + band draw ----
        # GOOD -05 fixture manifest (built above): the zoom must now
        # carry a landing time whose remaining hold satisfies D6, and
        # the band must carry a legal draw window.
        man2 = json.loads((td / "manifest2.json").read_text())
        doc2 = next(s for s in man2["shots"] if s["shot_id"] == "N-DocPage")
        zoom2 = next(e for e in doc2["elements"] if e["kind"] == "doc").get("zoom") or {}
        band2 = next(e for e in doc2["elements"] if e["kind"] == "band")
        land = zoom2.get("land_s")
        ok = land is not None and 6.0 - land >= 1.2 - 1e-9
        print(f"GOOD -06 DocPage land_s={land} (want recorded, hold >= 1.2s)")
        if not ok:
            fails.append(f"GOOD -06 DocPage land_s missing or hold short: {zoom2}")
        draw2 = band2.get("draw") or {}
        ok = draw2.get("to", 0) - draw2.get("from", 0) >= 0.6 - 1e-9
        print(f"GOOD -06 DocPage band draw={draw2} (want span >= 0.6s)")
        if not ok:
            fails.append(f"GOOD -06 DocPage band draw missing/short: {band2}")

        cues3 = {"spans": [{"id": "Y1", "span_start": 0.0, "span_end": 2.0}]}
        (td / "cues3.json").write_text(json.dumps(cues3))

        def short_shotlist():
            return {"shots": [
                {"shot_id": "N-DocPageShort", "template": "DocPage",
                 "start": 0.0, "end": 2.0, "duration_s": 2.0,
                 "narration": {"cue_id": "Y1"}, "asset_id": "A1",
                 "asset": {"file": "a1.jpg"}, "credit": "Public domain",
                 "props": {"docAspect": 0.63,
                           "caption": {"text": "FOUR WORD CAPTION HERE",
                                       "reveal": [0.1, 0.3], "out": 2.0},
                           "focus": {"x0": 0.1, "y0": 0.2, "x1": 0.9, "y1": 0.8},
                           **_derived_for({"x0": 0.15, "y0": 0.3,
                                           "x1": 0.85, "y1": 0.7})}},
            ]}

        def run_both3(shotlist):
            p = td / "shotlist3.json"
            p.write_text(json.dumps(shotlist))
            rv = subprocess.run(
                [sys.executable, str(HERE / "validate_shotlist.py"),
                 "--shotlist", str(p), "--pool", str(td / "pool.json"),
                 "--cues", str(td / "cues3.json"),
                 "--narration", str(_write_narration(
                     td / "cues3.json", td / "pool.json",
                     td / "narr3.json")),
                 "--assets-dir", str(assets)],
                capture_output=True, text=True)
            rm = subprocess.run(
                ["node", str(HERE / "build_manifest.mjs"), str(p), str(td / "manifest3.json")],
                capture_output=True, text=True)
            return (rv.returncode, rv.stdout + rv.stderr), (rm.returncode, rm.stdout + rm.stderr)

        (rcv, outv), (rcm, outm) = run_both3(short_shotlist())
        frag = "too short for a visible push-in"
        ok = rcv == 1 and frag in outv
        print(f"BAD DocPage too short for push-in + hold: validator exit {rcv}, rule named: {frag in outv} (want exit 1 + rule)")
        if not ok:
            fails.append(f"DocPage too-short: validator did not reject as expected:\n{outv}")
        ok = rcm == 1 and frag in outm
        print(f"BAD DocPage too short for push-in + hold: layout/manifest exit {rcm}, rule named: {frag in outm} (want 1 + rule)")
        if not ok:
            fails.append(f"DocPage too-short: layout engine did not throw as expected:\n{outm}")

        # v2.11 Batch 8 (CE-B8-1/CE-B8-6): the authored
        # bandWindow is deleted — the draw window derives
        # from the camera landing, so a too-fast authored
        # window is now refused as a deleted key by both
        # layers (the property survives: an authored draw
        # window never reaches the render).
        fast = extra_shotlist({"x0": 0.1, "y0": 0.2, "x1": 0.9, "y1": 0.8}, 3.0)
        fast["shots"][0]["props"]["bandWindow"] = {"reveal": [0.4, 0.7], "out": 5.8}
        rc, out = run_validator2(fast)
        frag = "bandWindow is deleted"
        ok = rc == 1 and frag in out
        print(f"BAD DocPage authored bandWindow: validator exit {rc}, rule named: {frag in out} (want exit 1 + rule)")
        if not ok:
            fails.append(f"DocPage bandWindow: validator did not reject as expected:\n{out}")
        rc, out = run_manifest2(fast)
        ok = rc == 1 and frag in out
        print(f"BAD DocPage authored bandWindow: layout/manifest exit {rc}, rule named: {frag in out} (want 1 + rule)")
        if not ok:
            fails.append(f"DocPage bandWindow: layout engine did not throw as expected:\n{out}")

        # ---- format v2.0 rules ----
        # (a) chart data-source credits: missing source is rejected
        # by BOTH layers; a free-text credit on a chart is rejected
        # by the validator (the credit renders from the source).
        nosrc = build_shotlist(GOOD_PROPS)
        del nosrc["shots"][0]["props"]["source"]
        rc, out = run_validator(nosrc)
        ok = rc == 1 and "props.source" in out
        print(f"BAD chart without props.source: validator exit {rc}, rule named: {'props.source' in out} (want exit 1 + rule)")
        if not ok:
            fails.append(f"chart source: validator did not reject as expected:\n{out}")
        rc, out = run_manifest(nosrc)
        ok = rc == 1 and "props.source" in out
        print(f"BAD chart without props.source: layout/manifest exit {rc}, rule named: {'props.source' in out} (want 1 + rule)")
        if not ok:
            fails.append(f"chart source: layout engine did not throw as expected:\n{out}")
        freecredit = build_shotlist(GOOD_PROPS)
        freecredit["shots"][0]["credit"] = "Public domain"
        rc, out = run_validator(freecredit)
        ok = rc == 1 and "no free-text credit" in out
        print(f"BAD chart with free-text credit: validator exit {rc}, rule named: {'no free-text credit' in out} (want exit 1 + rule)")
        if not ok:
            fails.append(f"chart credit: validator did not reject as expected:\n{out}")

        # (b) credit binding: mismatch, missing pool credit, and the
        # credit-shaped defects that shipped on E6.
        def credit_case(mutate_shot=None, mutate_pool=None):
            slx = extra_shotlist({"x0": 0.1, "y0": 0.2, "x1": 0.9, "y1": 0.8}, 3.0)
            poolx = json.loads((td / "pool.json").read_text())
            if mutate_shot:
                mutate_shot(slx["shots"][1])
            if mutate_pool:
                mutate_pool(poolx["assets"]["A2"])
            (td / "poolx.json").write_text(json.dumps(poolx))
            p = td / "shotlistx.json"
            p.write_text(json.dumps(slx))
            r = subprocess.run(
                [sys.executable, str(HERE / "validate_shotlist.py"),
                 "--shotlist", str(p), "--pool", str(td / "poolx.json"),
                 "--cues", str(td / "cues2.json"),
                 "--narration", str(_write_narration(
                     td / "cues2.json", td / "poolx.json",
                     td / "narrx.json")),
                 "--assets-dir", str(assets)],
                capture_output=True, text=True)
            return r.returncode, r.stdout + r.stderr

        for name, kw, fragment in (
            ("credit drifts from the pool record",
             {"mutate_shot": lambda s: s.__setitem__("credit", "Somebody Else · Public domain")},
             "does not match the pool record"),
            ("pool entry records no credit",
             {"mutate_pool": lambda e: e.pop("credit", None)},
             "records no credit"),
            ("credit is a production note",
             {"mutate_shot": lambda s: s.__setitem__("credit", "generated in-house"),
              "mutate_pool": lambda e: e.__setitem__("credit", "generated in-house")},
             "production note"),
            ("credit is a raw category string",
             {"mutate_shot": lambda s: s.__setitem__("credit", "Category:Some Place · Public domain"),
              "mutate_pool": lambda e: e.__setitem__("credit", "Category:Some Place · Public domain")},
             "raw category string"),
            ("credit carries an HTML entity",
             {"mutate_shot": lambda s: s.__setitem__("credit", "Harris &amp; Ewing · Public domain"),
              "mutate_pool": lambda e: e.__setitem__("credit", "Harris &amp; Ewing · Public domain")},
             "HTML entity"),
        ):
            rc, out = credit_case(**kw)
            ok = rc == 1 and fragment in out
            print(f"BAD {name}: validator exit {rc}, rule named: {fragment in out} (want exit 1 + rule)")
            if not ok:
                fails.append(f"{name}: validator did not reject as expected:\n{out}")

        # (c) document-content policy: a document-class asset in a
        # PhotoCard must declare band_none; with the declaration it
        # passes.
        def doc_case(declare):
            slx = {"shots": [
                {"shot_id": "N-DocCard", "template": "PhotoCard",
                 "start": 0.0, "end": 6.0, "duration_s": 6.0,
                 "narration": {"cue_id": "X1"}, "asset_id": "A1",
                 "asset": {"file": "a1.jpg"}, "credit": "Public domain",
                 "props": {"focal": {"x": 0.5, "y": 0.5},
                           "card": {"title": "A BANKNOTE, SHOWN AS AN ARTIFACT",
                                    "reveal": [0.3, 0.9], "out": 5.8}}},
            ]}
            if declare:
                slx["shots"][0]["props"]["band_none"] = \
                    "document shown as an artifact; no line of its text is quoted"
            poolx = json.loads((td / "pool.json").read_text())
            poolx["assets"]["A1"]["content_class"] = "document"
            (td / "poolx.json").write_text(json.dumps(poolx))
            p = td / "shotlistx.json"
            p.write_text(json.dumps(slx))
            cuesx = {"spans": [{"id": "X1", "span_start": 0.0, "span_end": 6.0}]}
            (td / "cuesx.json").write_text(json.dumps(cuesx))
            r = subprocess.run(
                [sys.executable, str(HERE / "validate_shotlist.py"),
                 "--shotlist", str(p), "--pool", str(td / "poolx.json"),
                 "--cues", str(td / "cuesx.json"),
                 "--narration", str(_write_narration(
                     td / "cuesx.json", td / "poolx.json",
                     td / "narrx2.json")),
                 "--assets-dir", str(assets)],
                capture_output=True, text=True)
            return r.returncode, r.stdout + r.stderr

        rc, out = doc_case(False)
        # Six-gate: document-content policy is subordinate
        # — reported advisory, never blocking.
        ok = rc == 0 and "VALIDATOR ADVISORY FAIL" in out \
            and "document-class" in out
        print(f"BAD document-class PhotoCard without band_none: validator exit {rc}, rule named: {'document-class' in out} (want advisory + rule)")
        if not ok:
            fails.append(f"document policy: validator did not report as expected:\n{out}")
        rc, out = doc_case(True)
        print(f"GOOD document-class PhotoCard with band_none: validator exit {rc} (want 0)")
        if rc != 0:
            fails.append(f"document policy: declared shot rejected:\n{out}")

        # (d) F1 POSITIVE: a wide, off-centre band on a landscape
        # page — unrepresentable under the -05 centre rule — must
        # now lay out, land at the full 1.5 zoom, and keep the
        # whole band inside the safe frame in the manifest.
        wide = {"shots": [
            {"shot_id": "N-DocWide", "template": "DocPage",
             "start": 0.0, "end": 6.0, "duration_s": 6.0,
             "narration": {"cue_id": "X1"}, "asset_id": "A1",
             "asset": {"file": "a1.jpg"}, "credit": "Public domain",
             "props": {"docAspect": 1.9,
                       **_derived_for({"x0": 0.05, "y0": 0.40,
                                       "x1": 0.90, "y1": 0.52})}},
        ]}
        p = td / "shotlistw.json"
        p.write_text(json.dumps(wide))
        r = subprocess.run(["node", str(HERE / "build_manifest.mjs"), str(p), str(td / "manifestw.json")],
                           capture_output=True, text=True)
        ok = r.returncode == 0
        print(f"GOOD wide-band DocPage: layout/manifest exit {r.returncode} (want 0)")
        if not ok:
            fails.append(f"wide-band DocPage failed layout:\n{r.stdout + r.stderr}")
        else:
            manw = json.loads((td / "manifestw.json").read_text())
            docw = next(e for e in manw["shots"][0]["elements"] if e["kind"] == "doc")
            bandw = next(e for e in manw["shots"][0]["elements"] if e["kind"] == "band")
            zw = docw["zoom"]
            db = docw["bbox"]
            fx = db["x"] + db["w"] / 2
            fy = db["y"] + db["h"] / 2
            bb = bandw["bbox"]
            ex0 = zw["cx"] + zw["z"] * (bb["x"] - fx)
            ex1 = zw["cx"] + zw["z"] * (bb["x"] + bb["w"] - fx)
            ey0 = zw["cy"] + zw["z"] * (bb["y"] - fy)
            ey1 = zw["cy"] + zw["z"] * (bb["y"] + bb["h"] - fy)
            _glob = json.loads((LIB / "src" / "limits.json").read_text())["global"]
            _mx = _glob["safe_margin_x_frac"] * 1920
            _mt = _glob["safe_margin_top_frac"] * 1080
            _mb = _glob["safe_margin_bottom_frac"] * 1080
            ok = zw["z"] >= 1.5 - 0.011 and ex0 >= _mx - 2 and ex1 <= 1920 - _mx + 2 \
                and ey0 >= _mt - 2 and ey1 <= 1080 - _mb + 2
            print(f"GOOD wide-band DocPage: z={zw['z']} band end rect x {ex0:.0f}..{ex1:.0f} "
                  f"y {ey0:.0f}..{ey1:.0f} inside safe frame: {ok} (want z>=1.5, rect inside)")
            if not ok:
                fails.append(f"wide-band DocPage band not kept in frame: z={zw['z']} rect=({ex0:.0f},{ey0:.0f})-({ex1:.0f},{ey1:.0f})")

        # (e) check_render manifest gates: an inflated card plate
        # and a camera-less MapShot manifest must fail section A;
        # the same manifests, correct, must pass.
        def run_check(shotlist_obj, manifest_obj):
            ps = td / "ck-shotlist.json"
            pm = td / "ck-manifest.json"
            ps.write_text(json.dumps(shotlist_obj))
            pm.write_text(json.dumps(manifest_obj))
            r = subprocess.run(
                [sys.executable, str(HERE / "check_render.py"),
                 "--shotlist", str(ps), "--manifest", str(pm)],
                capture_output=True, text=True)
            return r.returncode, r.stdout + r.stderr

        env1080 = {"width": 1920, "height": 1080, "fps": 30}
        card_sl = {"shots": [{"shot_id": "K1", "template": "PhotoCard", "duration_s": 6.0,
                              "asset_id": "A1", "props": {}}]}

        def card_manifest(plate_w):
            return {"env": env1080, "shots": [{"shot_id": "K1", "elements": [
                {"id": "K1:photo", "kind": "photo", "bbox": {"x": 0, "y": 0, "w": 1920, "h": 1080},
                 "frames": {"from": 0, "to": 180}, "plate": False,
                 "camera": {"scaleFrom": 1.04, "scaleTo": 1.2, "txFrom": -1.2, "txTo": 1.2}},
                {"id": "K1:card-plate", "kind": "plate", "plate": True,
                 "bbox": {"x": 1400, "y": 886, "w": plate_w, "h": 68}, "frames": {"from": 5, "to": 175}},
                {"id": "K1:card-title", "kind": "text", "role": "card-title", "plate": True,
                 "text": "A TITLE", "fontSize": 40,
                 "bbox": {"x": 1414, "y": 900, "w": 200, "h": 40}, "frames": {"from": 9, "to": 175}},
            ]}]}

        rc, out = run_check(card_sl, card_manifest(228))
        print(f"GOOD hugging card plate manifest: check_render exit {rc} (want 0)")
        if rc != 0:
            fails.append(f"plate-hug GOOD manifest rejected:\n{out}")
        rc, out = run_check(card_sl, card_manifest(700))
        # Six-gate: plate-hug is a non-core check_render
        # section — CHECK ADVISORY FAIL, exit 0.
        ok = rc == 0 and "CHECK ADVISORY FAIL" in out \
            and "plate padding" in out
        print(f"BAD inflated card plate manifest: check_render exit {rc}, rule named: {'plate padding' in out} (want advisory + rule)")
        if not ok:
            fails.append(f"plate-hug BAD manifest not reported as expected:\n{out}")

        map_sl = {"shots": [{"shot_id": "K2", "template": "MapShot", "duration_s": 6.0,
                             "asset_id": "A1", "props": {}}]}

        def map_manifest(glued):
            path_el = {"id": "K2:path", "kind": "path", "plate": False,
                       "bbox": {"x": 0, "y": 0, "w": 1920, "h": 1080},
                       "frames": {"from": 12, "to": 175}}
            if glued:
                path_el["points"] = [[0.3, 0.6], [0.5, 0.5]]
                path_el["space"] = "map"
            map_el = {"id": "K2:map", "kind": "map", "plate": False,
                      "bbox": {"x": 0, "y": 0, "w": 1920, "h": 1080},
                      "frames": {"from": 0, "to": 180}}
            if glued:
                map_el["camera"] = {"scaleFrom": 1.04, "scaleTo": 1.2, "txFrom": -1.2, "txTo": 1.2}
            return {"env": env1080, "shots": [{"shot_id": "K2", "elements": [map_el, path_el]}]}

        rc, out = run_check(map_sl, map_manifest(True))
        print(f"GOOD glued MapShot manifest: check_render exit {rc} (want 0)")
        if rc != 0:
            fails.append(f"map-glue GOOD manifest rejected:\n{out}")
        rc, out = run_check(map_sl, map_manifest(False))
        ok = rc == 0 and "CHECK ADVISORY FAIL" in out \
            and "map-space" in out
        print(f"BAD screen-space MapShot manifest: check_render exit {rc}, rule named: {'map-space' in out} (want advisory + rule)")
        if not ok:
            fails.append(f"map-glue BAD manifest not reported as expected:\n{out}")

        # ---- root-fix build (2026-11-23): Stage A gates, groups
        # window derivation, string audit, binding audit, focal /
        # face geometry, QuoteCard backdrop ----
        (td / "cues_r.json").write_text(json.dumps(
            {"spans": [{"id": "C01", "span_start": 0.0, "span_end": 6.0}]}))

        def run_validator_r(shotlist):
            p = td / "shotlist_r.json"
            p.write_text(json.dumps(shotlist))
            r = subprocess.run(
                [sys.executable, str(HERE / "validate_shotlist.py"),
                 "--shotlist", str(p), "--pool", str(td / "pool.json"),
                 "--cues", str(td / "cues_r.json"),
                 "--narration", str(_write_narration(
                     td / "cues_r.json", td / "pool.json",
                     td / "narr_r.json")),
                 "--assets-dir", str(assets)],
                capture_output=True, text=True)
            return r.returncode, r.stdout + r.stderr

        def ks_shotlist(groups, extra=None):
            st = {"text": "A LEGEND NEEDS A DATE", "groups": groups, "out": 5.8}
            if extra:
                st.update(extra)
            return {"shots": [{"shot_id": "R-KS", "template": "KineticStatement",
                               "start": 0.0, "end": 6.0, "duration_s": 6.0,
                               "narration": {"cue_id": "C01"}, "asset_id": "A1",
                               "asset": {"file": "a1.jpg"}, "credit": "Public domain",
                               "props": {"focal": {"x": 0.5, "y": 0.5},
                                         "statement": st}}]}

        good_groups = [{"text": "A LEGEND", "at": 3.0},
                       {"text": "NEEDS A DATE", "at": 4.0}]
        rc, out = run_validator_r(ks_shotlist(good_groups))
        print(f"GOOD groups statement: validator exit {rc} (want 0)")
        if rc != 0:
            fails.append(f"GOOD groups statement rejected:\n{out}")
        rc, out = run_manifest(ks_shotlist(good_groups))
        ok = rc == 0
        if ok:
            man_r = json.loads((td / "manifest.json").read_text())
            ks = man_r["shots"][0]
            # Per-line plates (2026-11-23): every line plate enters
            # with its OWN line's first token (group time), and every
            # line element records its tokens' reveal times.
            plates = [e for e in ks["elements"] if ":statement-plate" in e["id"]]
            stmts = [e for e in ks["elements"] if e.get("role") == "statement"]
            ok = (bool(plates) and bool(stmts)
                  and min(p["frames"]["from"] for p in plates) == 86
                  and all(s.get("wordTimes") for s in stmts)
                  and all(p["frames"]["from"] == round((s["wordTimes"][0]["at"] - 0.15) * 30)
                          for p, s in zip(plates, stmts)))
            detail = (f"plates.from={[p['frames']['from'] for p in plates]} "
                      f"lines={len(stmts)} wordTimes={[bool(s.get('wordTimes')) for s in stmts]}")
        else:
            detail = out
        print(f"GOOD groups statement: layout derives each line plate's window from "
              f"its line's first group onset (first plate.from == 86, per-token "
              f"times recorded): {ok} ({detail})")
        if not ok:
            fails.append(f"groups window derivation wrong: {detail}")

        # The E1 defect shape: groups landing seconds in, with the
        # old hardcoded-era reveal [0.05, 0.9] still in the data.
        # The layout must derive the same window (the reveal is
        # inert in groups mode) — the class cannot recur.
        rc, out = run_manifest(ks_shotlist(good_groups, {"reveal": [0.05, 0.9]}))
        ok = rc == 0
        if ok:
            man_r = json.loads((td / "manifest.json").read_text())
            plates = [e for e in man_r["shots"][0]["elements"]
                      if ":statement-plate" in e["id"]]
            ok = bool(plates) and min(p["frames"]["from"] for p in plates) == 86
            detail = f"plates.from={[p['frames']['from'] for p in plates]}"
        else:
            detail = out
        print(f"E1-shape groups data (reveal [0.05, 0.9], groups at 3.0/4.0): derived "
              f"window still starts at the first onset: {ok} ({detail})")
        if not ok:
            fails.append(f"E1-shape groups data did not derive the onset window: {detail}")

        tail_groups = [{"text": "A LEGEND", "at": 3.0},
                       {"text": "NEEDS A DATE", "at": 5.5}]
        rc, out = run_validator_r(ks_shotlist(tail_groups))
        # Six-gate: groups tail is subordinate at the
        # validator (advisory); layout still rejects.
        ok = rc == 0 and "VALIDATOR ADVISORY FAIL" in out \
            and "static-first" in out
        print(f"BAD groups tail (completed statement rests 0.05s): validator exit {rc}, "
              f"rule named: {'static-first' in out} (want advisory + rule)")
        if not ok:
            fails.append(f"groups tail: validator did not report as expected:\n{out}")
        rc, out = run_manifest(ks_shotlist(tail_groups))
        ok = rc == 1 and "static-first" in out
        print(f"BAD groups tail: layout/manifest exit {rc}, rule named: {'static-first' in out} (want 1 + rule)")
        if not ok:
            fails.append(f"groups tail: layout engine did not throw as expected:\n{out}")

        # Rendered-string audit: the E1 '· locked text' leak shape
        # in a chart source, and a TODO in a caption.
        props = copy.deepcopy(GOOD_PROPS)
        props["MoneyFlow"]["source"] = "Internal draft — locked text"
        rc, out = run_validator(build_shotlist(props))
        ok = rc == 1 and "rendered-string audit" in out
        print(f"BAD chart source carrying a production note: validator exit {rc}, "
              f"rule named: {'rendered-string audit' in out} (want exit 1 + rule)")
        if not ok:
            fails.append(f"string audit (source): validator did not reject as expected:\n{out}")
        props = copy.deepcopy(GOOD_PROPS)
        props["AreaCompare"]["caption"]["text"] = "TODO: fix the wording"
        rc, out = run_validator(build_shotlist(props))
        ok = rc == 1 and "rendered-string audit" in out
        print(f"BAD caption carrying a TODO: validator exit {rc}, "
              f"rule named: {'rendered-string audit' in out} (want exit 1 + rule)")
        if not ok:
            fails.append(f"string audit (caption): validator did not reject as expected:\n{out}")

        # Asset-binding audit: pool audited the asset for one line;
        # the shotlist spends it on another.
        pool3 = {"synthetic": True, "assets": {
            "A1": {"file": "a1.jpg", "verdict": "PASS", "license": "Public domain",
                   "narration_line": "fixture", "credit": "Public domain"},
            "A9": {"file": "a9.jpg", "verdict": "PASS", "license": "Public domain",
                   "narration_line": "X9 — the bankers met at noon",
                   "credit": "Public domain"}}}
        # v2.11 (CE-2/F-35): a real JPEG, not the 4-byte
        # stub — the contract-aspect check opens the file.
        Image.new("RGB", (100, 100), (90, 80, 70)).save(
            assets / "a9.jpg")
        (td / "pool3.json").write_text(json.dumps(pool3))
        (td / "cues_x.json").write_text(json.dumps({"spans": [
            {"id": "X9", "span_start": 0.0, "span_end": 6.0,
             "text": "the bankers met at noon to plan the pool"}]}))
        (td / "cues_y.json").write_text(json.dumps({"spans": [
            {"id": "Y9", "span_start": 0.0, "span_end": 6.0,
             "text": "depositors lost their savings in the panic"}]}))

        def run_validator3(shotlist, cues_name="cues_x.json"):
            p = td / "shotlist3.json"
            p.write_text(json.dumps(shotlist))
            r = subprocess.run(
                [sys.executable, str(HERE / "validate_shotlist.py"),
                 "--shotlist", str(p), "--pool", str(td / "pool3.json"),
                 "--cues", str(td / cues_name),
                 "--narration", str(_write_narration(
                     td / cues_name, td / "pool3.json",
                     td / "narr_y.json")),
                 "--assets-dir", str(assets)],
                capture_output=True, text=True)
            return r.returncode, r.stdout + r.stderr

        def binding_shotlist(cue_id, override=None):
            props = {"focal": {"x": 0.5, "y": 0.5},
                     "card": {"title": "A CARD", "reveal": [0.4, 1.0], "out": 5.8}}
            if override:
                props["asset_override"] = override
            return {"shots": [{"shot_id": "R-BIND", "template": "PhotoCard",
                               "start": 0.0, "end": 6.0, "duration_s": 6.0,
                               "narration": {"cue_id": cue_id}, "asset_id": "A9",
                               "asset": {"file": "a9.jpg"}, "credit": "Public domain",
                               "props": props}]}

        rc, out = run_validator3(binding_shotlist("X9"))
        print(f"GOOD asset binding (asset on its audited line): validator exit {rc} (want 0)")
        if rc != 0:
            fails.append(f"GOOD binding rejected:\n{out}")
        rc, out = run_validator3(binding_shotlist("Y9"), "cues_y.json")
        ok = rc == 1 and "asset-binding audit" in out
        print(f"BAD asset binding (the E1 FDR shape): validator exit {rc}, "
              f"rule named: {'asset-binding audit' in out} (want exit 1 + rule)")
        if not ok:
            fails.append(f"binding audit: validator did not reject as expected:\n{out}")
        # WS3 (K6): props.asset_override is a shotlist
        # self-waiver and no longer waives the binding
        # verdict — the same defect with an override
        # recorded still blocks.
        rc, out = run_validator3(binding_shotlist("Y9", "fixture: deliberate atmospheric reuse"),
                                 "cues_y.json")
        ok = rc == 1 and "asset-binding audit" in out
        print(f"BAD asset binding with a recorded override (self-waiver removed): validator exit {rc}, "
              f"rule named: {'asset-binding audit' in out} (want exit 1 + rule)")
        if not ok:
            fails.append(f"binding override still waives:\n{out}")

        # Focal range + face geometry.
        focal_shot = binding_shotlist("X9")
        focal_shot["shots"][0]["props"]["focal"] = {"x": 1.4, "y": 0.5}
        rc, out = run_validator3(focal_shot)
        # Six-gate: focal range shape is subordinate at
        # the validator (advisory); layout still rejects.
        ok = rc == 0 and "VALIDATOR ADVISORY FAIL" in out \
            and "focal" in out
        print(f"BAD focal outside [0, 1]: validator exit {rc}, rule named: {'focal' in out} (want advisory + rule)")
        if not ok:
            fails.append(f"focal range: validator did not report as expected:\n{out}")
        rc, out = run_manifest(focal_shot)
        ok = rc == 1 and "focal" in out
        print(f"BAD focal outside [0, 1]: layout/manifest exit {rc}, rule named: {'focal' in out} (want 1 + rule)")
        if not ok:
            fails.append(f"focal range: layout engine did not throw as expected:\n{out}")

        from PIL import Image as _Image
        _Image.new("RGB", (1000, 1500), (90, 80, 70)).save(assets / "a8.jpg")
        pool3["assets"]["A8"] = {"file": "a8.jpg", "verdict": "PASS",
                                 "license": "Public domain",
                                 "narration_line": "X9 — the bankers met at noon",
                                 "credit": "Public domain",
                                 "face": {"x0": 0.3, "y0": 0.10, "x1": 0.7, "y1": 0.35}}
        (td / "pool3.json").write_text(json.dumps(pool3))

        def face_shotlist(focal=None):
            props = {}
            if focal:
                props["focal"] = focal
            return {"shots": [{"shot_id": "R-FACE", "template": "PhotoFull",
                               "start": 0.0, "end": 6.0, "duration_s": 6.0,
                               "narration": {"cue_id": "X9"}, "asset_id": "A8",
                               "asset": {"file": "a8.jpg"}, "credit": "Public domain",
                               "props": props}]}

        rc, out = run_validator3(face_shotlist())
        ok = rc == 1 and "face" in out
        print(f"BAD face geometry (top face, centre crop, portrait): validator exit {rc}, "
              f"rule named: {'face' in out} (want exit 1 + rule)")
        if not ok:
            fails.append(f"face geometry: validator did not reject as expected:\n{out}")
        rc, out = run_validator3(face_shotlist({"x": 0.5, "y": 0.10}))
        print(f"GOOD face geometry with focal on the face: validator exit {rc} (want 0)")
        if rc != 0:
            fails.append(f"face geometry with focal rejected:\n{out}")

        # QuoteCard backdrop: a bare quote renders over a banked
        # backdrop element, never a bare matte.
        quote_sl = {"shots": [{"shot_id": "R-QUOTE", "template": "QuoteCard",
                               "start": 0.0, "end": 6.0, "duration_s": 6.0,
                               "narration": {"cue_id": "C01"},
                               "props": {"quote": {"text": "A QUOTED LINE",
                                                   "reveal": [0.4, 1.0], "out": 5.8},
                                         "attribution": {"text": "A SPEAKER",
                                                         "reveal": [1.2, 1.6], "out": 5.8}}}]}
        rc, out = run_validator_r(quote_sl)
        print(f"GOOD bare QuoteCard: validator exit {rc} (want 0)")
        if rc != 0:
            fails.append(f"GOOD bare QuoteCard rejected:\n{out}")
        rc, out = run_manifest(quote_sl)
        ok = rc == 0
        if ok:
            man_r = json.loads((td / "manifest.json").read_text())
            bd = next((e for e in man_r["shots"][0]["elements"] if e["kind"] == "backdrop"), None)
            ok = bd is not None and (bd.get("file") or "").startswith("quote-bg-")
            detail = f"backdrop={bd and bd.get('file')}"
        else:
            detail = out
        print(f"GOOD bare QuoteCard: manifest carries a banked backdrop element: {ok} ({detail})")
        if not ok:
            fails.append(f"QuoteCard backdrop missing from manifest: {detail}")

        # ---- post-E8 fix build (2026-11-24), workstream A1:
        # rendered string = measured string (shora decision 4) +
        # per-element plates (plate trilogy part 1) ----
        # BAD (R8-F4 audit PoC): a real card re-anchored through an
        # absurd intermediate — the renderer would draw
        # "$999,999,999,999" mid-count in a box measured for
        # "$1,000,000". Every layer passed this before the fix;
        # layout must now fail it on the worst-case fit.
        poc = {"shots": [{"shot_id": "A1-POC", "template": "NumberCard",
                          "start": 0.0, "end": 12.0, "duration_s": 12.0,
                          "narration": {"cue_id": "C01"},
                          "asset": {"file": "a1.jpg"},
                          "props": {"value": {"text": "$1,000,000", "count": True,
                                              "anchors": [{"value": 0, "at": 0.5},
                                                          {"value": 999999999999, "at": 2.2},
                                                          {"value": 1000000, "at": 8.0}],
                                              "out": 11.5},
                                    "label": {"text": "CAPITAL OF THE BANK",
                                              "reveal": [0.5, 1.2], "out": 11.5}}}]}
        rc, out = run_manifest(poc)
        # The anchor-range rule (round-3 P12) now rejects
        # this earlier than the worst-case fit check;
        # either named rejection proves the PoC is closed.
        ok = rc == 1 and ("worst-case fit" in out
                          or "outside the count's endpoint "
                          "range" in out)
        print(f"BAD R8-F4 PoC anchors (999,999,999,999 intermediate): layout/manifest exit {rc}, "
              f"rule named: {ok} (want 1 + rule)")
        if not ok:
            fails.append(f"R8-F4 PoC not rejected by layout:\n{out}")

        # BAD (R5-#18): a chart valueText the shared formatter
        # cannot reproduce from its value — bar value 9 declared
        # as "$999".
        props_vt = copy.deepcopy(GOOD_PROPS)
        props_vt["BarChart"]["chart"]["bars"][0]["valueText"] = "$999"
        rc, out = run_manifest(build_shotlist(props_vt))
        ok = rc == 1 and "value↔valueText" in out
        print(f"BAD chart valueText $999 for value 9: layout/manifest exit {rc}, "
              f"rule named: {'value↔valueText' in out} (want 1 + rule)")
        if not ok:
            fails.append(f"value↔valueText mismatch not rejected by layout:\n{out}")

        # GOOD: E8's real anchored cards, verbatim from the sealed
        # E8 packet (docs/ledger/task/e8-panic-1792 / frozen
        # shotlist) — 2-anchor cards whose widest drawn string is
        # the final text. Layout must accept both.
        def e8_card(shot_id, dur, fname, credit, value, label, extra=None):
            props = {"value": value, "label": label}
            if extra:
                props.update(extra)
            return {"shot_id": shot_id, "template": "NumberCard",
                    "start": 0.0, "end": dur, "duration_s": dur,
                    "narration": {"cue_id": "C01"},
                    "asset": {"file": fname}, "credit": credit, "props": props}

        e8_cards = {"shots": [
            e8_card("E8_11", 9.367, "washington.jpg",
                    "George Washington, by Gilbert Stuart, 1796",
                    {"text": "$10,000,000", "count": True,
                     "anchors": [{"at": 2.857, "value": 0}, {"at": 5.937, "value": 10000000}],
                     "out": 9.367},
                    {"text": "CAPITAL OF THE BANK OF THE UNITED STATES",
                     "reveal": [2.857, 3.557], "out": 9.367},
                    {"focal": {"x": 0.49, "y": 0.39},
                     "camera": {"scaleFrom": 1.02, "scaleTo": 1.16, "txFrom": -1.2, "txTo": 1.2}}),
            e8_card("E8_16", 7.2, "gaz-0324-p1.jpg",
                    "Gazette of the United States — March 24, 1792",
                    {"text": "$280", "count": True,
                     "anchors": [{"at": 1.75, "value": 0}, {"at": 4.33, "value": 280}],
                     "out": 7.2},
                    {"text": "BID UP FROM $25", "reveal": [1.75, 2.45], "out": 7.2},
                    {"focal": {"x": 0.5, "y": 0.4}}),
        ]}
        rc, out = run_manifest(e8_cards)
        print(f"GOOD E8 real anchored NumberCards (E8_11, E8_16): layout/manifest exit {rc} (want 0)")
        if rc != 0:
            fails.append(f"E8 real anchored cards rejected by layout:\n{out}")

        # GOOD: a staggered NumberCard (the E8_09 shape — label at
        # 0.3 s, number minutes later in narration terms) must now
        # carry SEPARATE per-element plates with distinct onsets:
        # the label plate enters with the label, the value plate
        # with the value, and neither is the old union slab.
        staggered = {"shots": [
            e8_card("A1-STAG", 7.2, "gaz-0324-p1.jpg",
                    "Gazette of the United States — March 24, 1792",
                    {"text": "$280", "count": True,
                     "anchors": [{"at": 1.75, "value": 0}, {"at": 4.33, "value": 280}],
                     "out": 7.2},
                    {"text": "BID UP FROM $25", "reveal": [0.3, 1.0], "out": 7.2},
                    {"focal": {"x": 0.5, "y": 0.4}}),
        ]}
        rc, out = run_manifest(staggered)
        ok = rc == 0
        detail = out
        if ok:
            man_s = json.loads((td / "manifest.json").read_text())
            els = {e["id"]: e for e in man_s["shots"][0]["elements"]}
            vp = els.get("A1-STAG:value-plate")
            lp = els.get("A1-STAG:value-label-plate")
            ok = (vp is not None and lp is not None
                  and lp["frames"]["from"] < vp["frames"]["from"]
                  and 0 <= els["A1-STAG:value"]["frames"]["from"] - vp["frames"]["from"] <= 5
                  and 0 <= els["A1-STAG:value-label"]["frames"]["from"] - lp["frames"]["from"] <= 5)
            detail = (f"value-plate from={vp and vp['frames']['from']}, "
                      f"label-plate from={lp and lp['frames']['from']}")
        print(f"GOOD staggered NumberCard: per-element plates with distinct onsets: {ok} ({detail})")
        if not ok:
            fails.append(f"staggered NumberCard plates wrong: {detail}")
        # ---- post-E8 fix build: DocPage camera variety ----
        # props.camera_move (owner amendment 2026-11-24): one
        # synthetic DocPage per move type must lay out and carry
        # the expected cam record alongside the legacy zoom; a
        # pan-v on a band too short to travel and a pull-out whose
        # full view fails the end floors must throw in the layout
        # engine. (The validator's adjacency rule is a sibling
        # workstream; these cases bind the layout layer, which is
        # where representability is decided.)
        # v2.11 Batch 8 (CE-B8-1): the tall-band cam cases
        # (pan-v, pan-zoom) ride a TALL page — A1's ink
        # spans only y 0.33-0.61, so no A1 passage is tall
        # enough to pan across once the band is the ink
        # itself; the tall page's ink spans y 0.09-0.85.
        _tall_img = Image.new("RGB", (632, 1000),
                              (232, 224, 205))
        _tall_dr = ImageDraw.Draw(_tall_img)
        for _row in range(15):
            _y = 90 + _row * 54
            _x = 110
            while _x < 520:
                _seg = min(_x + 70, 520)
                _tall_dr.rectangle([_x, _y, _seg, _y + 7],
                                   fill=(40, 36, 30))
                _x = _seg + 10
        _tall_img.save(assets / "a1tall.jpg")
        _tall_block = _mtb.measure(assets / "a1tall.jpg")

        def cam_shotlist(move, aspect, band, focus=None,
                         tall=False):
            if tall:
                props = {"docAspect": aspect,
                         **_derived_for(
                             band, block=_tall_block,
                             page=assets / "a1tall.jpg")}
                asset_file = "a1tall.jpg"
            else:
                props = {"docAspect": aspect,
                         **_derived_for(band)}
                asset_file = "a1.jpg"
            if focus:
                props["focus"] = focus
            if move:
                props["camera_move"] = move
            return {"shots": [{"shot_id": "N-CamDoc", "template": "DocPage",
                               "start": 0.0, "end": 6.0, "duration_s": 6.0,
                               "narration": {"cue_id": "X1"}, "asset_id": "A1",
                               "asset": {"file": asset_file}, "credit": "Public domain",
                               "props": props}]}

        def run_cam(shotlist):
            p = td / "shotlist-cam.json"
            p.write_text(json.dumps(shotlist))
            r = subprocess.run(
                ["node", str(HERE / "build_manifest.mjs"), str(p),
                 str(td / "manifest-cam.json")],
                capture_output=True, text=True)
            return r.returncode, r.stdout + r.stderr

        cam_band_tall = {"x0": 0.2, "y0": 0.1, "x1": 0.8, "y1": 0.9}
        for name, move, aspect, band, focus in (
            ("push-in (absent = legacy)", None, 0.63,
             {"x0": 0.15, "y0": 0.3, "x1": 0.85, "y1": 0.7},
             {"x0": 0.1, "y0": 0.2, "x1": 0.9, "y1": 0.8}),
            ("push-in (explicit)", "push-in", 0.63,
             {"x0": 0.15, "y0": 0.3, "x1": 0.85, "y1": 0.7},
             {"x0": 0.1, "y0": 0.2, "x1": 0.9, "y1": 0.8}),
            ("pull-out", "pull-out", 0.75,
             {"x0": 0.3, "y0": 0.25, "x1": 0.7, "y1": 0.75}, None),
            ("pan-h", "pan-h", 1.9,
             {"x0": 0.05, "y0": 0.40, "x1": 0.90, "y1": 0.52}, None),
            ("pan-v", "pan-v", 0.63, cam_band_tall, None),
            ("pan-zoom", "pan-zoom", 0.63, cam_band_tall, None),
        ):
            rc, out = run_cam(cam_shotlist(
                move, aspect, band, focus,
                tall=(band == cam_band_tall)))
            ok = rc == 0
            detail = (out.strip().splitlines() or [""])[0][:200]
            if ok:
                man_cam = json.loads((td / "manifest-cam.json").read_text())
                doc_cam = next(e for e in man_cam["shots"][0]["elements"]
                               if e["kind"] == "doc")
                cam = doc_cam.get("cam") or {}
                frm, to = cam.get("from") or {}, cam.get("to") or {}
                want_move = move or "push-in"
                ok = (cam.get("move") == want_move and "zoom" in doc_cam
                      and cam.get("land_s") == doc_cam["zoom"].get("land_s")
                      and 0 < cam.get("land_s", 0) <= 2.5)
                if want_move == "push-in":
                    ok = ok and frm.get("z") == 1 \
                        and to.get("z") == doc_cam["zoom"]["z"] \
                        and to.get("cx") == doc_cam["zoom"]["cx"] \
                        and to.get("cy") == doc_cam["zoom"]["cy"]
                elif want_move == "pull-out":
                    ok = ok and to.get("z") == 1 \
                        and 1.5 - 0.011 <= frm.get("z", 0) <= 2.0 + 0.011
                elif want_move in ("pan-h", "pan-v"):
                    dim = 1920 if want_move == "pan-h" else 1080
                    key = "cx" if want_move == "pan-h" else "cy"
                    travel = abs(to.get(key, 0) - frm.get(key, 0)) / dim
                    ok = ok and frm.get("z") == to.get("z") and travel >= 0.12 - 1e-9
                elif want_move == "pan-zoom":
                    ok = ok and abs(to.get("z", 0) - frm.get("z", 0)) >= 0.25 - 1e-9
                detail = f"cam={cam}"
            print(f"GOOD camera_move {name}: layout/manifest exit {rc}, "
                  f"cam record sane: {ok} ({detail})")
            if not ok:
                fails.append(f"camera_move {name}: bad cam record or layout failed: {detail}")

        for name, shotlist, fragment in (
            ("pan-v on a band too short to travel",
             cam_shotlist("pan-v", 0.63,
                          {"x0": 0.2, "y0": 0.45, "x1": 0.8, "y1": 0.55}),
             "centre travel"),
            ("pull-out whose full view fails the end floors",
             cam_shotlist("pull-out", 1.6,
                          {"x0": 0.05, "y0": 0.3, "x1": 0.95, "y1": 0.7}),
             "pull-out end state too small"),
            ("unknown camera_move",
             cam_shotlist("orbit", 0.63,
                          {"x0": 0.15, "y0": 0.3, "x1": 0.85, "y1": 0.7}),
             "is not one of"),
        ):
            rc, out = run_cam(shotlist)
            ok = rc == 1 and fragment in out
            print(f"BAD {name}: layout/manifest exit {rc}, rule named: "
                  f"{fragment in out} (want exit 1 + rule)")
            if not ok:
                fails.append(f"camera_move {name}: layout did not reject as expected:\n{out}")

    if fails:
        print(f"\nNEGATIVE TESTS FAIL ({len(fails)}):")
        for f in fails:
            print(f"  - {f}")
        return 1
    print("\nNEGATIVE TESTS PASS: every new template is caught by both layers on its signature violation (core rejects, subordinate reports advisory)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
