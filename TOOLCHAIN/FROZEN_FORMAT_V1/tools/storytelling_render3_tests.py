#!/usr/bin/env python3
"""FROZEN FORMAT — storytelling registry + Render #3 mirror (owner order
2027-01-01; Time And Ledger E38 Render #3 fixes mirrored, binding from
Episode 11 — E10 already rendered; E10 and earlier never newly fail).

  registry  src/templates/storytelling/: contract (theme tokens from
            theme.ts, 1920x1080@30, the 64 px title-safe constant),
            shared spring/easing presets, one-line-per-component index,
            README; the REVIVE port TextLockedHighlight is wired into the
            already-registered QuoteCard; sync_library vendors the folder.
  a         text-locked highlighting: excerpt spans of the exact quoted
            substring (JS/Python twins in parity), OCR word-box bands,
            refusals (no OCR, no match, ambiguous, raw pixels, line index).
  b         chart fatigue: <= 25 % quantitative charts, <= 2 in a row,
            no 1-vs-1 AreaCompare, waffle = percentage, slope flat lines
            refused PER LINE.
  c         voice session: seed/temperature reach the provider, DISPATCH
            rows carry the session, the lock compares them, a master may
            not join different takes.

Usage: python3 tools/storytelling_render3_tests.py
"""
import copy
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
FF = HERE.parent
REPO = FF.parents[1]
ST = FF / "src" / "templates" / "storytelling"
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO / "TOOLCHAIN" / "SYSTEM" / "scripts" / "python"))

import text_lock as tl  # noqa: E402
import validate_shotlist as vs  # noqa: E402
import voice_dispatch  # noqa: E402
import voice_hygiene  # noqa: E402
from audioflow import providers  # noqa: E402

GOLDEN = json.loads((FF / "goldens" / "golden-props.json").read_text())


def findings(fn, *args, **kw):
    v = vs.Violations()
    fn(v, *args, **kw)
    return v.items


def shot(sid, template, props, narration="x"):
    return {"shot_id": sid, "template": template, "start": 0.0, "end": 4.0,
            "duration_s": 4.0,
            "narration": {"text": narration, "cue_ids": ["C1"]},
            "props": props}


def node(script, *args):
    with tempfile.TemporaryDirectory() as td:
        js = Path(td) / "t.mjs"
        js.write_text(script)
        r = subprocess.run(["node", str(js), *map(str, args)],
                           capture_output=True, text=True)
        if r.returncode != 0:
            raise AssertionError(r.stderr[-2000:])
        return json.loads(r.stdout.strip().splitlines()[-1])


# ------------------------------------------------------------ registry
class RegistryTests(unittest.TestCase):
    def test_files_present(self):
        for name in ("contract.ts", "motion.ts", "index.ts", "README.md",
                     "text-lock.mjs", "TextLockedHighlight.tsx"):
            self.assertTrue((ST / name).is_file(), name)

    def test_contract_uses_theme_and_fixed_frame(self):
        src = (ST / "contract.ts").read_text()
        self.assertIn("from '../../theme'", src)
        self.assertIn("width: 1920, height: 1080, fps: 30", src)
        self.assertIn("safe_margin_px_at_1080", src)
        # no colour is defined here except the one alpha of BP_AMBER
        hexes = re.findall(r"#[0-9A-Fa-f]{6}\b", src)
        self.assertEqual(hexes, [])
        self.assertEqual(re.findall(r"rgba\([^)]*\)", src),
                         ["rgba(245,158,11,0.34)"])
        theme = (FF / "src" / "theme.ts").read_text()
        self.assertIn("BP_AMBER = '#F59E0B'", theme)  # 245,158,11

    def test_palette_unchanged(self):
        theme = (FF / "src" / "theme.ts").read_text()
        for line in ("export const GOLD = '#c9aa73';",
                     "export const GRADE_FILTER = 'contrast(1.02) brightness(0.97)';",
                     "export const BP_NAVY = '#0B192C';"):
            self.assertIn(line, theme)

    def test_motion_presets_on_the_format_spring(self):
        src = (ST / "motion.ts").read_text()
        self.assertIn("from '../../camera.mjs'", src)
        for name in ("linear", "spring", "drift", "smooth"):
            self.assertIn(f"  {name}:", src)

    def test_index_one_line_per_component(self):
        lines = [ln for ln in (ST / "index.ts").read_text().splitlines()
                 if ln.startswith("export")]
        self.assertEqual(len(lines), len(set(lines)))
        self.assertTrue(all(ln.count(" from ") == 1 for ln in lines))
        self.assertIn("TextLockedHighlight", "\n".join(lines))

    def test_no_new_template_names(self):
        # REVIVE ports ride registered templates; TEMPLATES is unchanged
        tpl = (FF / "src" / "templates.tsx").read_text()
        m = re.search(r"export const TEMPLATES[^{]*\{(.*?)\n\};", tpl, re.S)
        names = set(re.findall(r"^\s*([A-Za-z0-9_]+)\s*[,:]", m.group(1), re.M))
        contracts = set(json.loads((FF / "src" / "contracts.json").read_text())["templates"])
        self.assertLessEqual(names, contracts | {"shot"})
        self.assertNotIn("TextLockedHighlight", names)

    def test_quote_card_renders_text_locked_spans(self):
        src = (FF / "src" / "templates.tsx").read_text()
        self.assertIn("from './templates/storytelling'", src)
        self.assertIn("<TextLockedHighlight", src)

    def test_sync_library_vendors_nested_registry(self):
        with tempfile.TemporaryDirectory() as td:
            r = subprocess.run([sys.executable, str(HERE / "sync_library.py"),
                                td, str(REPO)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            dest = Path(td) / "src" / "frozen"
            self.assertTrue((dest / "templates" / "storytelling" /
                             "text-lock.mjs").is_file())
            self.assertTrue((dest / "layout.mjs").is_file())
            sync = json.loads((dest / "SYNC.json").read_text())
            self.assertIn("templates/storytelling/index.ts", sync["files"])
            self.assertIn("templates.tsx", sync["files"])

    def test_readme_names_the_registration_route(self):
        readme = (ST / "README.md").read_text()
        for word in ("contracts.json", "TEMPLATES", "validate_shotlist",
                     "TEMPLATE_ARCHAEOLOGY"):
            self.assertIn(word, readme)


# ---------------------------------------------------------- a text lock
PARITY_JS = r"""
const m = await import(process.argv[2]);
import fs from 'fs';
const cases = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const out = cases.map(([kind, a, b, c]) => {
  try { return kind === 'spans' ? m.textLockSpans(a, b) : m.textLockBand(a, b, c); }
  catch (e) { return { error: e instanceof m.TextLockError }; }
});
console.log(JSON.stringify(out));
"""

WORDS = [
    {"text": "The", "bbox": [0.10, 0.20, 0.14, 0.23], "line": 0},
    {"text": "cracks", "bbox": [0.15, 0.20, 0.24, 0.23], "line": 0},
    {"text": "are", "bbox": [0.25, 0.20, 0.29, 0.23], "line": 0},
    {"text": "not", "bbox": [0.30, 0.20, 0.35, 0.23], "line": 0},
    {"text": "a", "bbox": [0.10, 0.25, 0.12, 0.28], "line": 1},
    {"text": "safety", "bbox": [0.13, 0.25, 0.22, 0.28], "line": 1},
    {"text": "issue.", "bbox": [0.23, 0.25, 0.31, 0.28], "line": 1},
]


def _case_file(cases):
    td = tempfile.mkdtemp()
    p = Path(td) / "c.json"
    p.write_text(json.dumps(cases))
    return p


class TextLockTests(unittest.TestCase):
    LINES = ["FIGG to MCM, Mar 13, 5:18 p.m.:", "not a safety issue"]

    def test_excerpt_spans_exact(self):
        self.assertEqual(tl.excerpt_spans(self.LINES, "not a safety issue"),
                         [{"line": 1, "start": 0, "end": 18}])
        self.assertEqual(tl.excerpt_spans(self.LINES, "safety"),
                         [{"line": 1, "start": 6, "end": 12}])

    def test_excerpt_span_across_line_break(self):
        sp = tl.excerpt_spans(self.LINES, "p.m.: not a")
        self.assertEqual(sp, [{"line": 0, "start": 26, "end": 31},
                              {"line": 1, "start": 0, "end": 5}])

    def test_excerpt_refusals(self):
        for q in ("not a safety problem", "", "  "):
            with self.assertRaises(tl.TextLockError):
                tl.excerpt_spans(self.LINES, q)
        with self.assertRaises(tl.TextLockError):  # ambiguous
            tl.excerpt_spans(["a cat", "a cat"], "a cat")

    def test_band_from_ocr_words(self):
        rec = tl.derive_band(WORDS, "not a safety issue.")
        self.assertEqual(rec["method"], "ocr-text-lock")
        self.assertEqual(rec["words"], [3, 6])
        self.assertEqual(rec["lines"], [[0.30, 0.20, 0.35, 0.23],
                                        [0.10, 0.25, 0.31, 0.28]])
        self.assertEqual(rec["rect"], [0.10, 0.20, 0.35, 0.28])

    def test_band_refusals(self):
        with self.assertRaises(tl.TextLockError):
            tl.derive_band([], "not a safety issue.")       # no OCR
        with self.assertRaises(tl.TextLockError):
            tl.derive_band(WORDS, "not a safety issue")      # not exact
        dup = WORDS + [dict(w, line=w["line"] + 2) for w in WORDS]
        with self.assertRaises(tl.TextLockError):
            tl.derive_band(dup, "safety")                    # ambiguous
        self.assertEqual(tl.derive_band(dup, "safety", 1)["words"], [12, 12])

    def test_js_python_parity(self):
        cases = [
            ["spans", self.LINES, "not a safety issue", None],
            ["spans", self.LINES, "p.m.: not a", None],
            ["spans", self.LINES, "nope", None],
            ["spans", ["a cat", "a cat"], "a cat", None],
            ["band", WORDS, "not a safety issue.", None],
            ["band", WORDS, "The cracks", None],
            ["band", [], "x", None],
        ]
        got = node(PARITY_JS, ST / "text-lock.mjs", _case_file(cases))
        want = []
        for kind, a, b, c in cases:
            try:
                want.append(tl.excerpt_spans(a, b) if kind == "spans"
                            else tl.derive_band(a, b, c))
            except tl.TextLockError:
                want.append({"error": True})
        self.assertEqual(got, want)


EXCERPT_JS = r"""
const { layoutShot } = await import(process.argv[2]);
import fs from 'fs';
const shots = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
console.log(JSON.stringify(shots.map((shot) => {
  try {
    const out = layoutShot(shot, { width: 1920, height: 1080, fps: 30 });
    return { ok: true, els: out.elements.filter((e) => e.role === 'excerpt')
      .map((e) => ({ text: e.text, highlight: e.highlight, spans: e.spans || null,
                     span_boxes: e.span_boxes || null, bbox: e.bbox })) };
  } catch (e) { return { ok: false, error: String(e.message) }; }
})));
"""

EXCERPT = {"lines": ["the commission examined the charters issued",
                     "Lending coin to start banks became an ordinary traffic.",
                     "and the practice spread to other states"],
           "citation": "Michigan Bank Commissioners, Report 1839, p.12"}


class ExcerptLayoutTests(unittest.TestCase):
    def layouts(self, shots):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "s.json"
            p.write_text(json.dumps(shots))
            return node(EXCERPT_JS, FF / "src" / "layout.mjs", p)

    def qc(self, highlight):
        g = copy.deepcopy(next(s for s in GOLDEN["shots"]
                               if s["template"] == "QuoteCard"))
        g["props"]["source_excerpt"] = dict(EXCERPT, highlight=highlight)
        return g

    def test_string_highlight_marks_exact_spans(self):
        (r,) = self.layouts([self.qc("start banks became an ordinary traffic")])
        self.assertTrue(r["ok"], r.get("error"))
        hi = [e for e in r["els"] if e["highlight"]]
        self.assertEqual([e["text"] for e in hi], [EXCERPT["lines"][1]])
        self.assertEqual(hi[0]["spans"], [{"start": 16, "end": 54}])
        box = hi[0]["span_boxes"][0]
        self.assertGreater(box["x"], hi[0]["bbox"]["x"])
        self.assertLess(box["w"], hi[0]["bbox"]["w"])
        self.assertTrue(all(e["spans"] is None for e in r["els"]
                            if not e["highlight"]))

    def test_layout_refuses_unprinted_quote(self):
        (r,) = self.layouts([self.qc("banks became a common traffic")])
        self.assertFalse(r["ok"])
        self.assertIn("does not appear verbatim", r["error"])

    def test_legacy_integer_highlight_unchanged(self):
        (r,) = self.layouts([self.qc(1)])
        self.assertTrue(r["ok"], r.get("error"))
        self.assertTrue(all(e["spans"] is None for e in r["els"]))
        self.assertEqual([e["text"] for e in r["els"] if e["highlight"]],
                         [EXCERPT["lines"][1]])


class TextLockValidatorTests(unittest.TestCase):
    def qc(self, highlight, quote="not a safety issue", origin="document"):
        return shot("E11_010", "QuoteCard", {
            "quote": {"text": quote, "origin": origin},
            "source_excerpt": {"lines": ["FIGG to MCM, Mar 13, 5:18 p.m.:",
                                         "not a safety issue"],
                               "highlight": highlight,
                               "citation": "NTSB Table 2, p.36"}})

    def test_exact_quote_passes(self):
        self.assertEqual(findings(vs.check_text_locked_highlights,
                                  [self.qc("not a safety issue")], 11), [])

    def test_line_index_refused_from_e11_only(self):
        out = findings(vs.check_text_locked_highlights, [self.qc(1)], 11)
        self.assertTrue(out and "whole line" in out[0], out)
        self.assertEqual(findings(vs.check_text_locked_highlights,
                                  [self.qc(1)], 10), [])
        self.assertEqual(findings(vs.check_source_excerpt,
                                  [self.qc("not a safety issue")], 10), [])

    def test_document_quote_must_be_the_highlight(self):
        out = findings(vs.check_text_locked_highlights,
                       [self.qc("safety issue")], 11)
        self.assertTrue(any("not the quoted words" in x for x in out), out)
        out = findings(vs.check_text_locked_highlights,
                       [self.qc("not really a safety issue",
                                quote="not really a safety issue")], 11)
        self.assertTrue(any("does not appear verbatim" in x for x in out), out)

    def test_raw_pixel_highlight_refused(self):
        s = shot("E11_011", "PhotoCard", {"highlight_box": [10, 20, 300, 60]})
        out = findings(vs.check_text_locked_highlights, [s], 11)
        self.assertTrue(out and "raw highlight coordinate" in out[0], out)
        self.assertEqual(findings(vs.check_text_locked_highlights, [s], 10), [])

    def docpage(self, **props):
        base = {"passage": {"text_lock": True},
                "text_lock": {"quote": "not a safety issue.", "words": WORDS},
                "band_derived": tl.derive_band(WORDS, "not a safety issue.")}
        base.update(props)
        return shot("E11_020", "DocPage", base)

    def test_docpage_text_locked_band(self):
        self.assertEqual(findings(vs.check_text_locked_highlights,
                                  [self.docpage()], 11), [])

    def test_docpage_refusals(self):
        no_lock = self.docpage()
        del no_lock["props"]["text_lock"]
        no_ocr = self.docpage(text_lock={"quote": "not a safety issue."})
        shifted = self.docpage()
        shifted["props"]["band_derived"]["rect"][0] = 0.05
        ink = self.docpage(band_derived={"rect": [0.1, 0.2, 0.4, 0.3],
                                         "lines": [[0.1, 0.2, 0.4, 0.3]]})
        for s, needle in ((no_lock, "no props.text_lock"),
                          (no_ocr, "no OCR word boxes"),
                          (shifted, "not the text-lock derivation"),
                          (ink, "not the text-lock derivation")):
            out = findings(vs.check_text_locked_highlights, [s], 11)
            self.assertTrue(any(needle in x for x in out), (needle, out))
        self.assertTrue(any("raw highlight" in x for x in findings(
            vs.check_text_locked_highlights, [no_lock], 11)))

    def test_ocr_file_resolved_beside_shotlist(self):
        with tempfile.TemporaryDirectory() as td:
            (Path(td) / "ocr.json").write_text(json.dumps({"words": WORDS}))
            s = self.docpage(text_lock={"quote": "not a safety issue.",
                                        "ocr": "ocr.json"})
            self.assertEqual(findings(vs.check_text_locked_highlights, [s],
                                      11, base_dir=td), [])


# -------------------------------------------------------- b chart fatigue
def chart(sid, tpl="ShareDonut2"):
    return shot(sid, tpl, {"chart": {"segments": [{"label": "A", "value": 1},
                                                  {"label": "B", "value": 3}]}})


def filler(sid):
    return shot(sid, "PhotoCard", {})


class ChartFatigueTests(unittest.TestCase):
    def test_share_cap(self):
        ok = [chart("S1"), filler("S2"), filler("S3"), filler("S4")]
        self.assertEqual(findings(vs.check_chart_fatigue, ok, 11), [])
        bad = ok + [chart("S5")]  # 2 of 5 = 40 %
        out = findings(vs.check_chart_fatigue, bad, 11)
        self.assertTrue(any("at most 25%" in x for x in out), out)
        self.assertEqual(findings(vs.check_chart_fatigue, bad, 10), [])

    def test_endcard_not_counted(self):
        seq = [chart("S1"), filler("S2"), filler("S3"), filler("S4"),
               shot("END", "EndCard", {})]
        self.assertEqual(findings(vs.check_chart_fatigue, seq, 11), [])

    def test_consecutive_cap(self):
        seq = [chart("C1"), chart("C2", "UnitGrid2"), chart("C3", "SlopeChart2")]
        seq += [filler(f"F{i}") for i in range(20)]
        out = findings(vs.check_chart_fatigue, seq, 11)
        self.assertTrue(any("3 quantitative charts in a row" in x for x in out), out)
        two = seq[:2] + seq[3:]
        self.assertFalse(any("in a row" in x for x in
                             findings(vs.check_chart_fatigue, two, 11)))

    def test_quant_set_names_this_repo(self):
        for name in ("BarChart", "AnimatedLineChart", "SlopeChart2",
                     "AreaCompare", "ShareDonut2", "UnitGrid2"):
            self.assertIn(name, vs.QUANT_CHART_TEMPLATES)
        self.assertNotIn("WaterfallChart2", vs.QUANT_CHART_TEMPLATES)
        self.assertNotIn("HeroObject", vs.QUANT_CHART_TEMPLATES)

    def test_one_vs_one_area_compare(self):
        s = shot("A1", "AreaCompare", {"chart": {
            "before": {"label": "DESIGN USED", "value": 1000},
            "after": {"label": "FEDERAL FOUND", "value": 1835}}})
        out = findings(vs.check_duplicate_bars, [s], 11)
        self.assertTrue(out and "1-vs-1 AreaCompare" in out[0], out)
        self.assertEqual(findings(vs.check_duplicate_bars, [s], 10), [])

    def waffle(self, **ch):
        base = {"highlighted": 41, "total": 100, "countText": "41%",
                "align": "center"}
        base.update(ch)
        return shot("W1", "UnitGrid2", {"chart": base})

    def test_waffle_is_a_percentage(self):
        self.assertEqual(findings(vs.check_single_chart_centered,
                                  [self.waffle()], 11), [])
        self.assertEqual(findings(vs.check_single_chart_centered,
                                  [self.waffle(countText="41", unit="%")], 11), [])
        for bad, needle in ((self.waffle(total=16, countText="6 OF 16"), "total 16"),
                            (self.waffle(countText="41 MONTHS"), "MONTHS"),
                            (self.waffle(countText="41 OF 100"), "no '%'")):
            out = findings(vs.check_single_chart_centered, [bad], 11)
            self.assertTrue(any(needle in x for x in out), (needle, out))
            self.assertEqual(findings(vs.check_single_chart_centered, [bad], 10), [])

    def slope(self, lines):
        return shot("L1", "SlopeChart2", {"chart": {
            "beforeLabel": "1967", "afterLabel": "1971", "lines": lines}})

    def test_slope_flat_line_refused_per_line(self):
        mixed = self.slope([{"label": "A", "before": 1, "after": 3},
                            {"label": "B", "before": 2, "after": 2}])
        out = findings(vs.check_slope_time, [mixed], 11)
        self.assertEqual(len(out), 1, out)
        self.assertIn("line 'B' is flat", out[0])
        # E10 keeps the all-flat chart rule (one flat line passes)
        self.assertEqual(findings(vs.check_slope_time, [mixed], 10), [])
        moving = self.slope([{"label": "A", "before": 1, "after": 3}])
        self.assertEqual(findings(vs.check_slope_time, [moving], 11), [])


# ---------------------------------------------------------- c voice
class VoiceSessionTests(unittest.TestCase):
    def spec(self, ep=11, seed=1101, **extra):
        parts = [{"part": i, "delivery": ("the span cracked first. " * 50) + str(i),
                  "chars": 1200 + i, "words": 200, "style": "Investigative, conversational"}
                 for i in (1, 2)]
        s = {"episode": ep, "model": "gemini-3.8-flash-tts", "voice": "Charon",
             "max_characters_per_request": 16000, "parts": parts, **extra}
        if seed is not None:
            s["seed"] = seed
        return s

    def test_seed_required_from_e11(self):
        why = voice_dispatch.refusal(self.spec(seed=None), [], "main", 1)
        self.assertIn("no integer seed", why or "")
        self.assertIsNone(voice_dispatch.refusal(self.spec(), [], "main", 1))
        self.assertIsNone(voice_dispatch.refusal(self.spec(ep=10, seed=None), [], "main", 1))

    def test_request_carries_session_and_journal_binds_it(self):
        sent = []

        def fake(text, cfg, key):
            sent.append(cfg)
            import io
            import wave
            buf = io.BytesIO()
            with wave.open(buf, "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(24000)
                w.writeframes(b"\x00\x00" * 2400)
            return buf.getvalue()

        sp = self.spec(temperature=0.7)
        with tempfile.TemporaryDirectory() as td:
            voice_dispatch.dispatch(td, sp, 1, "main", send=fake)
            voice_dispatch.dispatch(td, sp, 2, "main", send=fake)
            rows = voice_dispatch.journal_rows(td)
        self.assertEqual([c["seed"] for c in sent], [1101, 1101])
        self.assertEqual([c["temperature"] for c in sent], [0.7, 0.7])
        disp = [r for r in rows if r["status"] == "DISPATCH"]
        self.assertEqual(len({r["session_sha256"] for r in disp}), 1)
        self.assertTrue(all(r["seed"] == 1101 for r in disp))
        self.assertEqual(voice_hygiene.journal_voice_lock(rows)["verdict"], "PASS")
        # a different seed cannot join this journal
        why = voice_dispatch.refusal(self.spec(seed=7, temperature=0.7), rows, "r1", 1)
        self.assertIn("session", why or "")

    def test_provider_payload_carries_seed(self):
        captured = {}

        def send(url, headers, body):
            captured["payload"] = json.loads(body)
            raise providers.Blocked("stop after capture")

        cfg = {"provider": "gemini_interactions_tts", "model": "m", "voice": "Charon",
               "api_key_env": "GEMINI_API_KEY", "max_characters_per_request": 100,
               "style": "Investigative", "seed": 1101, "temperature": 0.7}
        with self.assertRaises(Exception):
            providers.gemini_tts("hello", cfg, "k", send=send)
        gen = captured["payload"]["generation_config"]
        self.assertEqual((gen["seed"], gen["temperature"]), (1101, 0.7))
        bad = dict(cfg, seed="1101")
        with self.assertRaises(providers.Blocked):
            providers.gemini_tts("hello", bad, "k", send=send)

    def test_master_may_not_join_two_takes(self):
        s = "a" * 64
        rows = [
            {"part": 1, "take": "main", "status": "DISPATCH", "voice": "Charon", "seed": 1, "session_sha256": s},
            {"part": 1, "take": "main", "status": "OK"},
            {"part": 2, "take": "main", "status": "DISPATCH", "voice": "Charon", "seed": 1, "session_sha256": s},
            {"part": 2, "take": "main", "status": "OK"},
            {"part": 1, "take": "r1", "status": "DISPATCH", "voice": "Charon", "seed": 1, "session_sha256": s},
            {"part": 1, "take": "r1", "status": "OK"},
        ]
        rec = voice_hygiene.journal_voice_lock(rows)
        self.assertEqual(rec["verdict"], "FAIL")
        self.assertIn("different takes", rec["problems"][0])
        rows += [{"part": 2, "take": "r1", "status": "DISPATCH", "voice": "Charon", "seed": 1, "session_sha256": s},
                 {"part": 2, "take": "r1", "status": "OK"}]
        self.assertEqual(voice_hygiene.journal_voice_lock(rows)["verdict"], "PASS")

    def test_legacy_journal_not_newly_failed(self):
        # E10's real journal (no session rows) keeps its verdict
        rows = [{"part": 1, "take": "main", "status": "DISPATCH", "voice": "Charon",
                 "model": "m", "style": "s"},
                {"part": 1, "take": "main", "status": "OK"},
                {"part": 1, "take": "r1", "status": "DISPATCH", "voice": "Charon",
                 "model": "m", "style": "s"},
                {"part": 1, "take": "r1", "status": "OK"},
                {"part": 2, "take": "main", "status": "DISPATCH", "voice": "Charon",
                 "model": "m", "style": "s"},
                {"part": 2, "take": "main", "status": "OK"}]
        self.assertEqual(voice_hygiene.journal_voice_lock(rows)["verdict"], "PASS")


# ------------------------------------------------------------- wiring
class WiringTests(unittest.TestCase):
    def test_main_runs_the_new_checks(self):
        import inspect
        src = inspect.getsource(vs._main_inner)
        self.assertIn("check_chart_fatigue(v, shots, _ep_num)", src)
        self.assertIn("check_text_locked_highlights(v, shots, _ep_num", src)

    def test_era_is_the_next_unrendered_episode(self):
        self.assertEqual(vs.RENDER3_FIXES_FROM_EPISODE, 11)
        self.assertEqual(voice_dispatch.VOICE_SESSION_FROM_EPISODE, 11)

    def test_ci_runs_this_suite(self):
        ci = (REPO / ".github" / "workflows" / "ci.yml").read_text()
        self.assertIn("storytelling_render3_tests \\\n", ci)
        self.assertIn("tools/storytelling_smoke.mjs", ci)

    def test_closed_episodes_do_not_newly_fail(self):
        for d in sorted((REPO / "docs" / "episodes").iterdir()):
            sl = d / "shotlist.json"
            if not sl.exists():
                continue
            m = re.match(r"e(\d+)", d.name)
            num = int(m.group(1)) if m else None
            data = json.loads(sl.read_text())
            self.assertLess(num, vs.RENDER3_FIXES_FROM_EPISODE, d.name)
            for fn in (vs.check_chart_fatigue, vs.check_text_locked_highlights):
                self.assertEqual(findings(fn, data["shots"], num), [], d.name)
            before = findings(vs.check_slope_time, data["shots"], num)
            self.assertFalse(any("render #3" in x for x in before), d.name)


if __name__ == "__main__":
    unittest.main(verbosity=1)
