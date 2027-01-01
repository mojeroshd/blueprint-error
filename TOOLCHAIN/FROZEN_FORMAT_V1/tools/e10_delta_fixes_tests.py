#!/usr/bin/env python3
"""FROZEN FORMAT — focused tests for the e10 delta fixes (owner order
2026-12-31, second PR after the broadcast standard; every rule from
Episode 10, E09 and earlier sealed and never newly failed).

  1. ticks     one shared broadcast-style axis formatter (format.mjs
               formatAxisTick: $2B, $1.5B, 200%, 150%) used by the
               AnimatedLineChart ticks; the validator refuses $B2 / %200.
  2. slope     slope charts only for real change over time.
  3. bars      duplicate / synonymous bars refused (BAR_SYNONYM_GROUPS).
  4. centre    a single waffle is one group centred in the 16:9 frame.
  5. copy      double qualifiers, dangling labels, keyword-chunk boxes,
               spelled-out numeral subtitles refused.
  6. archival  archival photo reuse capped at 2, each use linked to its
               spoken narration line.
  7. excerpt   QuoteCard readable highlighted excerpt (>= 30 px at 1080p
               for the highlighted line) replaces the corner source_chip.

Usage: python3 tools/e10_delta_fixes_tests.py
"""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
FF = HERE.parent
REPO = FF.parents[1]
sys.path.insert(0, str(HERE))

import validate_shotlist as vs  # noqa: E402

GOLDEN = json.loads((FF / "goldens" / "golden-props.json").read_text())


def findings(fn, *args, **kw):
    v = vs.Violations()
    fn(v, *args, **kw)
    return v.items


def shot(sid, template, narration, props, **extra):
    s = {"shot_id": sid, "template": template, "start": 0.0, "end": 4.0,
         "duration_s": 4.0, "narration": {"text": narration,
                                          "cue_ids": ["C1"]},
         "props": props}
    s.update(extra)
    return s


def node(script, *args):
    with tempfile.TemporaryDirectory() as td:
        js = Path(td) / "t.mjs"
        js.write_text(script)
        r = subprocess.run(["node", str(js), *map(str, args)],
                           capture_output=True, text=True)
        if r.returncode != 0:
            raise AssertionError(r.stderr[-2000:])
        return json.loads(r.stdout.strip().splitlines()[-1])


# ------------------------------------------------------------ 1 ticks
FORMAT_JS = r"""
const f = await import(process.argv[2]);
const cases = JSON.parse(process.argv[3]);
console.log(JSON.stringify(cases.map(([v, u]) => f.formatAxisTick(v, u))));
"""

TICK_JS = r"""
const { layoutShot } = await import(process.argv[2]);
import fs from 'fs';
const shot = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const out = layoutShot(shot, { width: 1920, height: 1080, fps: 30 });
const texts = [];
const walk = (x) => { if (Array.isArray(x)) x.forEach(walk);
  else if (x && typeof x === 'object') { if (typeof x.text === 'string') texts.push(x.text);
    Object.values(x).forEach(walk); } };
walk(out.elements);
console.log(JSON.stringify(texts));
"""


class TickFormatTests(unittest.TestCase):
    def fmt(self, cases):
        return node(FORMAT_JS, FF / "src" / "format.mjs", json.dumps(cases))

    def test_broadcast_style(self):
        self.assertEqual(
            self.fmt([[2, "$B"], [1.5, "$B"], [200, "%"], [150, "%"],
                      [4284, "$M"], [-2, "$B"], [20, "$"], [5, ""],
                      [3, "x"], [10, "FT"], [750, "K"]]),
            ["$2B", "$1.5B", "200%", "150%", "$4,284M", "-$2B", "$20",
             "5", "3x", "10 FT", "750K"])

    def test_never_unit_first(self):
        for t in self.fmt([[2, "$B"], [200, "%"], [1.5, "$M"]]):
            self.assertNotRegex(t, r"^-?(%|\$[KMBT])")

    def test_animated_line_chart_ticks_use_it(self):
        g = next(s for s in GOLDEN["shots"]
                 if s["template"] == "AnimatedLineChart"
                 and s["props"]["chart"].get("unit") == "$M")
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "s.json"
            p.write_text(json.dumps(g))
            texts = node(TICK_JS, FF / "src" / "layout.mjs", p)
        ticks = [t for t in texts if t.startswith("$") and t.endswith("M")]
        self.assertTrue(ticks, texts)
        self.assertFalse([t for t in texts if t.startswith("$M")], texts)

    def test_src_has_one_formatter(self):
        src = (FF / "src" / "animated-line-chart.mjs").read_text()
        self.assertIn("formatAxisTick", src)
        self.assertNotIn("`${unit}${t}`", src)

    def test_validator_refuses_unit_first(self):
        s = shot("E10_001", "BarChart", "x", {"title": {"text": "COST"},
                 "chart": {"bars": [{"label": "A", "value": 2,
                                     "valueText": "$B2"},
                                    {"label": "B", "value": 200,
                                     "valueText": "%200"}]}})
        out = findings(vs.check_axis_unit_order, [s], 10)
        self.assertEqual(len(out), 2, out)
        ok = copy.deepcopy(s)
        ok["props"]["chart"]["bars"][0]["valueText"] = "$2B"
        ok["props"]["chart"]["bars"][1]["valueText"] = "200%"
        self.assertEqual(findings(vs.check_axis_unit_order, [ok], 10), [])
        self.assertEqual(findings(vs.check_axis_unit_order, [s], 9), [])


# ------------------------------------------------------------ 2 slope
def slope(before_label="1837", after_label="1839", lines=None):
    lines = lines or [{"label": "MICHIGAN", "before": 40, "after": 9,
                       "beforeText": "40", "afterText": "9"},
                      {"label": "OHIO", "before": 96, "after": 88,
                       "beforeText": "96", "afterText": "88"}]
    return shot("E10_010", "SlopeChart", "Banks open.",
                {"title": {"text": "BANKS OPEN"},
                 "chart": {"beforeLabel": before_label,
                           "afterLabel": after_label, "lines": lines}})


class SlopeTests(unittest.TestCase):
    def test_time_change_passes(self):
        self.assertEqual(findings(vs.check_slope_time, [slope()], 10), [])
        self.assertEqual(findings(vs.check_slope_time,
                                  [slope("OPEN · JAN 1974", "Q3 1975")], 10), [])

    def test_non_time_labels_refused(self):
        out = findings(vs.check_slope_time, [slope("DESIGN", "ACTUAL")], 10)
        self.assertEqual(len(out), 2, out)
        self.assertIn("names no time", out[0])

    def test_identical_endpoints_refused(self):
        out = findings(vs.check_slope_time, [slope("1837", "1837")], 10)
        self.assertTrue(any("identical endpoints" in x for x in out), out)

    def test_flat_lines_refused(self):
        flat = [{"label": "A", "before": 5, "after": 5, "beforeText": "5",
                 "afterText": "5"},
                {"label": "B", "before": 7, "after": 7, "beforeText": "7",
                 "afterText": "7"}]
        out = findings(vs.check_slope_time, [slope(lines=flat)], 10)
        self.assertTrue(any("flat" in x for x in out), out)

    def test_sealed_not_judged(self):
        self.assertEqual(findings(vs.check_slope_time,
                                  [slope("DESIGN", "DESIGN")], 9), [])


# ------------------------------------------------------------- 3 bars
def bars(*labels):
    return shot("E10_020", "BarChart", "x", {"title": {"text": "DEATHS"},
                "chart": {"bars": [{"label": l, "value": i + 1,
                                    "valueText": str(i + 1)}
                                   for i, l in enumerate(labels)]}})


class DuplicateBarTests(unittest.TestCase):
    def test_distinct_passes(self):
        self.assertEqual(findings(vs.check_duplicate_bars,
                                  [bars("1834", "1835", "1836")], 10), [])

    def test_identical_refused(self):
        out = findings(vs.check_duplicate_bars, [bars("DEATHS", "deaths")], 10)
        self.assertTrue(out and "the same bar twice" in out[0], out)

    def test_synonyms_refused(self):
        for a, b in (("DEATHS", "FATALITIES"), ("COST", "PRICE"),
                     ("ESTIMATED COST", "PROJECTED SPENDING"),
                     ("WORKERS", "EMPLOYEES")):
            out = findings(vs.check_duplicate_bars, [bars(a, b)], 10)
            self.assertTrue(out and "synonyms" in out[0], (a, b, out))

    def test_area_compare_synonyms_refused(self):
        s = shot("E10_021", "AreaCompare", "x", {"title": {"text": "LOAD"},
                 "chart": {"before": {"label": "ACTUAL", "value": 1},
                           "after": {"label": "MEASURED", "value": 2}}})
        self.assertTrue(findings(vs.check_duplicate_bars, [s], 10))

    def test_table_is_maintained(self):
        self.assertTrue(len(vs.BAR_SYNONYM_GROUPS) >= 10)

    def test_sealed_not_judged(self):
        self.assertEqual(findings(vs.check_duplicate_bars,
                                  [bars("DEATHS", "DEATHS")], 9), [])


# ----------------------------------------------------------- 4 centre
CENTRE_JS = r"""
const { layoutShot } = await import(process.argv[2]);
import fs from 'fs';
const shots = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const res = shots.map((shot) => {
  const out = layoutShot(shot, { width: 1920, height: 1080, fps: 30 });
  const g = out.elements.find((e) => e.kind === 'chart').geometry;
  const x0 = Math.min(...g.cells.map((c) => c.x));
  const x1 = Math.max(...g.labels.map((l) => l.x + l.w));
  return { x0, x1 };
});
console.log(JSON.stringify(res));
"""


class CentreTests(unittest.TestCase):
    def layouts(self, shots):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "s.json"
            p.write_text(json.dumps(shots))
            return node(CENTRE_JS, FF / "src" / "layout.mjs", p)

    def test_unit_grid_centred_as_one_group(self):
        ug = next(s for s in GOLDEN["shots"] if s["template"] == "UnitGrid")
        legacy = copy.deepcopy(ug)
        centred = copy.deepcopy(ug)
        centred["props"]["chart"]["align"] = "center"
        ug2 = copy.deepcopy(centred)
        ug2["template"] = "UnitGrid2"
        ug2["props"].pop("caption", None)
        a, b, c = self.layouts([legacy, centred, ug2])
        self.assertLess((a["x0"] + a["x1"]) / 2, 800)   # left-pinned
        for r in (b, c):
            self.assertAlmostEqual((r["x0"] + r["x1"]) / 2, 960, delta=8)

    def test_validator_requires_centre_from_e10(self):
        s = shot("E10_030", "UnitGrid2", "x", {"chart": {"total": 100}})
        self.assertTrue(findings(vs.check_single_chart_centered, [s], 10))
        self.assertEqual(findings(vs.check_single_chart_centered, [s], 9), [])
        s["props"]["chart"]["align"] = "center"
        self.assertEqual(findings(vs.check_single_chart_centered, [s], 10), [])


# ------------------------------------------------------------- 5 copy
def card(text):
    return shot("E10_040", "PhotoCard", "x",
                {"card": {"title": text}})


class CopyTests(unittest.TestCase):
    def bad(self, text, what):
        out = findings(vs.check_copy_quality, [card(text)], 10)
        self.assertTrue(any(what in x for x in out), (text, out))

    def test_double_qualifier(self):
        self.bad("OVER >$8B", "double qualifier")
        self.bad("MORE THAN ~40%", "double qualifier")
        self.bad("OVER $8B+", "double qualifier")

    def test_dangling_label(self):
        self.bad("TAKEN OVER", "dangling label")
        self.bad("CUT TO", "dangling label")

    def test_keyword_chunk(self):
        self.bad("INVESTORS MEANWHILE", "keyword-chunk")
        self.bad("HOWEVER BANKS", "keyword-chunk")

    def test_spelled_numeral_subtitle(self):
        self.bad("ONE HUNDRED EIGHTEEN %", "spelled-out numeral")
        self.bad("TWENTY FIVE PERCENT", "spelled-out numeral")

    def test_numeral_with_context_passes(self):
        for t in ("118% OVER DESIGN", "OVER $8B", "$8B+", "BANKS STILL OPEN",
                  "ROAD STAYED OPEN", "SEVENTEEN WERE COIN",
                  "6 YEARS LATER", "CAPACITY OVERSTATED"):
            self.assertEqual(findings(vs.check_copy_quality, [card(t)], 10),
                             [], t)

    def test_quote_text_not_judged(self):
        s = shot("E10_041", "QuoteCard", "x", {"quote": {
            "text": "one hundred eighteen percent, meanwhile", "origin": "document"}})
        self.assertEqual(findings(vs.check_copy_quality, [s], 10), [])

    def test_sealed_not_judged(self):
        self.assertEqual(findings(vs.check_copy_quality,
                                  [card("TAKEN OVER")], 9), [])


# --------------------------------------------------------- 6 archival
POOL = {"p1": {"file": "bridge.jpg", "license": "public domain (NTSB)"},
        "g1": {"file": "coded.jpg", "license": "generated in-house"}}


def photo(sid, narration, line=None, file="bridge.jpg"):
    a = {"file": file}
    if line is not None:
        a["line"] = line
    return shot(sid, "PhotoCard", narration, {"card": {"title": "SPAN"}},
                asset=a)


class ArchivalTests(unittest.TestCase):
    def run_(self, shots, ep=10):
        return findings(vs.check_archival_reuse, shots, ep, pool_assets=POOL)

    def test_single_use_free(self):
        self.assertEqual(self.run_([photo("E10_1", "The span.")]), [])

    def test_two_linked_uses_pass(self):
        self.assertEqual(self.run_([
            photo("E10_1", "The span rose over the canal.", "span rose over the canal"),
            photo("E10_2", "Days later the span fell.", "the span fell")]), [])

    def test_third_use_refused(self):
        out = self.run_([photo(f"E10_{i}", f"Line {i} here.", f"Line {i}")
                         for i in range(3)])
        self.assertTrue(any("used 3 times" in x for x in out), out)

    def test_reuse_needs_its_own_spoken_line(self):
        out = self.run_([photo("E10_1", "The span rose."),
                         photo("E10_2", "The span fell.", "span rose")])
        self.assertTrue(any("needs asset.line" in x for x in out), out)
        self.assertTrue(any("not spoken" in x for x in out), out)
        out = self.run_([photo("E10_1", "The span rose.", "span rose"),
                         photo("E10_2", "The span rose.", "span rose")])
        self.assertTrue(any("same line" in x for x in out), out)

    def test_generated_backings_not_counted(self):
        self.assertEqual(self.run_([photo(f"E10_{i}", "x", file="coded.jpg")
                                    for i in range(4)]), [])

    def test_sealed_not_judged(self):
        self.assertEqual(self.run_([photo(f"E09_{i}", "x") for i in range(5)],
                                   ep=9), [])


# ---------------------------------------------------------- 7 excerpt
EXCERPT_JS = r"""
const { layoutShot } = await import(process.argv[2]);
import fs from 'fs';
const shots = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
console.log(JSON.stringify(shots.map((shot) => {
  try {
    const out = layoutShot(shot, { width: 1920, height: 1080, fps: 30 });
    return { ok: true, els: out.elements.map((e) => ({ id: e.id, kind: e.kind, role: e.role,
      highlight: e.highlight, fontSize: e.fontSize, text: e.text, bbox: e.bbox })) };
  } catch (e) { return { ok: false, error: String(e.message) }; }
})));
"""

EXCERPT = {"lines": ["the commission examined the charters issued",
                     "Lending coin to start banks became an ordinary traffic.",
                     "and the practice spread to other states"],
           "highlight": 1,
           "citation": "Michigan Bank Commissioners, Report 1839, p.12"}


class ExcerptTests(unittest.TestCase):
    def layouts(self, shots):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "s.json"
            p.write_text(json.dumps(shots))
            return node(EXCERPT_JS, FF / "src" / "layout.mjs", p)

    def qc(self, **props):
        g = copy.deepcopy(next(s for s in GOLDEN["shots"]
                               if s["template"] == "QuoteCard"))
        g["props"].update(props)
        return g

    def test_readable_highlighted_excerpt(self):
        (r,) = self.layouts([self.qc(source_excerpt=EXCERPT)])
        self.assertTrue(r["ok"], r.get("error"))
        lines = [e for e in r["els"] if e.get("role") == "excerpt"]
        self.assertEqual(len(lines), 3)
        hi = [e for e in lines if e["highlight"]]
        self.assertEqual([e["text"] for e in hi], [EXCERPT["lines"][1]])
        self.assertGreaterEqual(hi[0]["fontSize"], 30)
        for e in lines:
            self.assertGreaterEqual(e["fontSize"], 30)
        cite = [e for e in r["els"] if e.get("role") == "excerpt-citation"]
        self.assertEqual([e["text"] for e in cite], [EXCERPT["citation"]])
        self.assertFalse([e for e in r["els"] if e["kind"] == "chip"])
        plate = next(e for e in r["els"] if e.get("role") == "excerpt-plate")
        self.assertAlmostEqual(plate["bbox"]["x"] + plate["bbox"]["w"] / 2,
                               960, delta=1)
        self.assertLessEqual(plate["bbox"]["y"] + plate["bbox"]["h"],
                             1080 - 64)

    def test_min_size_is_30_or_more(self):
        lim = json.loads((FF / "src" / "limits.json").read_text())["templates"]["QuoteCard"]
        self.assertGreaterEqual(lim["excerpt_highlight_min_px_at_1080"], 30)
        self.assertGreaterEqual(vs.EXCERPT_HIGHLIGHT_MIN_PX_AT_1080, 30)

    def test_layout_refusals(self):
        bad_hi = dict(EXCERPT, highlight=5)
        no_cite = dict(EXCERPT, citation=" ")
        too_long = dict(EXCERPT, lines=["word " * 60])
        both = self.qc(source_excerpt=EXCERPT,
                       source_chip={"file": "x.jpg", "citation": "c"})
        rs = self.layouts([self.qc(source_excerpt=bad_hi),
                           self.qc(source_excerpt=no_cite),
                           self.qc(source_excerpt=too_long), both])
        self.assertTrue(all(not r["ok"] for r in rs), rs)
        self.assertIn("highlight", rs[0]["error"])
        self.assertIn("citation", rs[1]["error"])
        self.assertIn("replaces the chip", rs[3]["error"])

    def test_legacy_quote_card_unchanged(self):
        (a,) = self.layouts([self.qc()])
        self.assertTrue(a["ok"])
        self.assertFalse([e for e in a["els"] if e.get("role") == "excerpt"])

    def test_validator_chip_refused_excerpt_checked_from_e10(self):
        chip = shot("E10_050", "QuoteCard", "x", {
            "quote": {"text": "t", "origin": "document"},
            "source_chip": {"file": "rc.jpg", "citation": "RC p.21"}})
        out = findings(vs.check_source_excerpt, [chip], 10)
        self.assertTrue(out and "source_chip" in out[0], out)
        self.assertEqual(findings(vs.check_source_excerpt, [chip], 9), [])
        ok = shot("E10_051", "QuoteCard", "x", {
            "quote": {"text": "t", "origin": "document"},
            "source_excerpt": EXCERPT})
        self.assertEqual(findings(vs.check_source_excerpt, [ok], 10), [])
        bad = copy.deepcopy(ok)
        bad["props"]["source_excerpt"] = {"lines": [], "citation": ""}
        self.assertTrue(findings(vs.check_source_excerpt, [bad], 10))

    def test_renderer_draws_excerpt(self):
        src = (FF / "src" / "templates.tsx").read_text()
        self.assertIn("'excerpt-citation'", src)
        self.assertIn("ExcerptLine", src)


# ------------------------------------------------------------- wiring
class WiringTests(unittest.TestCase):
    def test_main_runs_every_fix(self):
        import inspect
        src = inspect.getsource(vs._main_inner)
        for fn in ("check_copy_quality", "check_axis_unit_order",
                   "check_slope_time", "check_duplicate_bars",
                   "check_single_chart_centered", "check_source_excerpt",
                   "check_archival_reuse"):
            self.assertIn(fn + "(v, shots, _ep_num", src, fn)

    def test_ci_runs_this_suite(self):
        ci = (REPO / ".github" / "workflows" / "ci.yml").read_text()
        self.assertIn("e10_delta_fixes_tests \\\n", ci)

    def test_sealed_episodes_do_not_newly_fail(self):
        for d in sorted((REPO / "docs" / "episodes").iterdir()):
            sl = d / "shotlist.json"
            if not sl.exists():
                continue
            data = json.loads(sl.read_text())
            num = vs.episode_number(data) if hasattr(vs, "episode_number") \
                else None
            if num is None:
                import re
                m = re.match(r"e(\d+)", d.name)
                num = int(m.group(1)) if m else None
            if num is None or num >= vs.DELTA_FIXES_FROM_EPISODE:
                continue
            pool = d / "pool.json"
            assets = json.loads(pool.read_text()).get("assets", {}) \
                if pool.exists() else {}
            self.assertEqual(findings(vs.check_delta_fixes, data["shots"],
                                      num, pool_assets=assets), [], d.name)


if __name__ == "__main__":
    unittest.main(verbosity=1)
