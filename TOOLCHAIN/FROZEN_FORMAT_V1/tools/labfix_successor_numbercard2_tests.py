#!/usr/bin/env python3
"""Lab template-fix (R8-F4 root fix, DECISIONS 2026-12-04) —
NumberCard2 successor tests.

The successor's contract:
  * a counting card (value.count or value.anchors) is fitted
    to the count's WIDEST ENUMERATED string — the same
    enumeration the R8-F4 gate runs — so every string the
    count can ever draw fits the value element's box, and
    with it the plate, BY CONSTRUCTION;
  * the four E14 figures whose counts the frozen NumberCard
    refused (design amendment 15: $62,315,400 / $41,340,181 /
    $155,931,002 / $107,571,230) animate under NumberCard2,
    as free counts and as anchored counts;
  * counters paint no fake intermediates (owner 2026-12-14):
    a free count reveals its final value only and an anchored
    count steps through its real anchors, so the E14 cards
    now fit the original NumberCard too; a count stepping
    through a wider REAL anchor is still refused by the
    original's R8-F4 gate and fitted by NumberCard2;
  * a count whose widest enumerated string cannot fit the
    max width even at the minimum font fails closed at
    design time — no manifest, no static fallback;
  * a static (non-counting) NumberCard2 card lays out
    identically to the same card under NumberCard.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

FF = Path(__file__).resolve().parent.parent

fails = []


def expect(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name +
          (f" — {detail}" if detail and not cond else ""))
    if not cond:
        fails.append(name)


def manifest(doc):
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "s.json"
        p.write_text(json.dumps(doc))
        out = Path(td) / "m.json"
        r = subprocess.run(
            ["node", "tools/build_manifest.mjs", str(p), str(out),
             "1920", "1080", "30"],
            cwd=FF, capture_output=True, text=True)
        if r.returncode == 0:
            return True, json.loads(out.read_text())
        return False, (r.stderr + r.stdout).strip()


def card(template, value, label_text="IN NOTES THE PUBLIC "
         "COULD NOT CASH", duration=9.0):
    return {"shots": [{
        "shot_id": "T-Card", "template": template,
        "start": 0.0, "end": duration, "duration_s": duration,
        "asset": {"file": "ps-b10c15-counted-coin.jpg"},
        "credit": "Wikimedia Commons · Public domain",
        "props": {
            "focal": {"x": 0.5, "y": 0.4},
            "value": value,
            "label": {"text": label_text,
                      "reveal": [2.3, 2.7], "out": duration - 0.2},
        }}]}


# Node probe: for a built manifest, enumerate every counting
# shot's frame strings through the shared formatter and check
# each one against the manifest's value-element box width.
PROBE = r"""
import { readFileSync } from 'node:fs';
import { measureText } from 'FFSRC/layout.mjs';
import { formatDeclaredCount, parseDeclaredText, anchoredCountValue } from 'FFSRC/format.mjs';
const [shotlistPath, manifestPath] = process.argv.slice(2);
const shotlist = JSON.parse(readFileSync(shotlistPath, 'utf8'));
const manifest = JSON.parse(readFileSync(manifestPath, 'utf8'));
let bad = 0;
for (const laid of manifest.shots) {
  const shot = shotlist.shots.find((s) => s.shot_id === laid.shot_id);
  const v = shot.props.value;
  if (!(v.anchors || v.count)) continue;
  const el = laid.elements.find((e) => e.kind === 'text' && e.role === 'value');
  const parsed = parseDeclaredText(v.text);
  const strs = [];
  if (v.anchors) {
    const f0 = Math.floor(v.anchors[0].at * 30);
    const f1 = Math.ceil(v.anchors[v.anchors.length - 1].at * 30);
    for (let f = f0; f <= f1; f++) strs.push(formatDeclaredCount(parsed.prefix, anchoredCountValue(v.anchors, f / 30), parsed.suffix, parsed.numericText));
  } else {
    // No fake intermediates: a free count paints only its
    // final declared string.
    strs.push(v.text);
  }
  for (const str of strs) {
    const w = measureText(str, 'playfair900', el.fontSize);
    // The manifest rounds bbox widths to 2dp (round2), which
    // can shave up to 0.005px off the exact fit width the
    // layout gate compares unrounded; 0.01 is that rounding
    // bound, not slack in the construction.
    if (w > el.bbox.w + 0.01) { console.log(`OVERFLOW ${shot.shot_id} ${JSON.stringify(str)} ${w.toFixed(2)} > box ${el.bbox.w}`); bad++; }
  }
}
process.exit(bad ? 1 : 0);
"""


def frames_fit(doc, man):
    with tempfile.TemporaryDirectory() as td:
        sp = Path(td) / "s.json"
        sp.write_text(json.dumps(doc))
        mp = Path(td) / "m.json"
        mp.write_text(json.dumps(man))
        pp = Path(td) / "probe.mjs"
        pp.write_text(PROBE.replace("FFSRC", str(FF / "src")))
        r = subprocess.run(["node", str(pp), str(sp), str(mp)],
                           cwd=FF, capture_output=True, text=True)
        return r.returncode == 0, (r.stdout + r.stderr).strip()


E14_FIGURES = ["$62,315,400", "$41,340,181",
               "$155,931,002", "$107,571,230"]


def free_count(text, duration=9.0):
    return {"text": text, "count": True,
            "reveal": [0.5, 1.7], "out": duration}


def anchored_count(text, final, duration=9.0):
    return {"text": text, "count": True,
            "anchors": [{"at": 0.0, "value": 0},
                        {"at": 3.75, "value": final}],
            "reveal": [0.5, 1.7], "out": duration}


FINALS = {"$62,315,400": 62315400, "$41,340,181": 41340181,
          "$155,931,002": 155931002, "$107,571,230": 107571230}

for text in E14_FIGURES:
    for kind, value in (("free", free_count(text)),
                        ("anchored", anchored_count(text,
                                                    FINALS[text]))):
        doc = card("NumberCard2", value)
        ok, man = manifest(doc)
        expect(f"E14 {text} {kind} count lays out under "
               f"NumberCard2", ok, str(man)[:200])
        if ok:
            fit_ok, detail = frames_fit(doc, man)
            expect(f"E14 {text} {kind} count: every enumerated "
                   f"frame string fits the value box", fit_ok,
                   detail[:200])
            vel = next(e for e in man["shots"][0]["elements"]
                       if e.get("role") == "value")
            plate = next(e for e in man["shots"][0]["elements"]
                         if e.get("id", "").endswith(":value-plate"))
            expect(f"E14 {text} {kind} count: plate = value box "
                   f"+ its padding",
                   abs(plate["bbox"]["w"] - vel["bbox"]["w"] - 48)
                   < 0.02,
                   f"plate {plate['bbox']['w']} vs box "
                   f"{vel['bbox']['w']}")
        doc1 = card("NumberCard", value)
        ok1, man1 = manifest(doc1)
        expect(f"E14 {text} {kind} count admitted under the "
               f"original NumberCard (plate fits widest "
               f"intermediate)", ok1, str(man1)[:200])

# Deliberate violation: stepping through a wider REAL anchor
# ($999,999,999) before settling on $1,000,000 — the original
# NumberCard's R8-F4 gate refuses; NumberCard2 fits the widest
# painted string by construction.
wide = {"text": "$1,000,000", "count": True,
        "anchors": [{"at": 0.5, "value": 999999999},
                    {"at": 3.5, "value": 1000000}],
        "reveal": [0.5, 3.5], "out": 9.0}
okw, manw = manifest(card("NumberCard", wide))
expect("wider real anchor fitted under original NumberCard "
       "(plate sized to widest intermediate, owner "
       "2026-12-15 animated counters)", okw,
       str(manw)[:200])
okw2, manw2 = manifest(card("NumberCard2", wide))
expect("wider real anchor fitted under NumberCard2", okw2,
       str(manw2)[:200])
if okw2:
    fit_ok, detail = frames_fit(card("NumberCard2", wide), manw2)
    expect("wider real anchor: every painted string fits",
           fit_ok, detail[:200])

# Fail-closed boundary: an anchored sweep through 1e24 —
# pre-round-3 this shape reached the fit gate and failed
# there ("cannot fit the value plate": the sweep's widest
# enumerated string, the 1e24 form, fits no plate at the
# minimum font). Since round-3 P12 the same shape is
# refused EARLIER, by the anchor-range rule — the sweep
# anchor is outside the count's endpoint range by
# construction. Either way the property under test is
# the boundary itself: no manifest, no static fallback.
# (The fit gate remains the construction's verification
# for in-range counts — every frames_fit case below —
# and the range rule has subsumed the sweep-overflow
# class that used to reach it.)
doc = card("NumberCard2",
           {"text": "$1,000,000", "count": True,
            "anchors": [{"at": 0.4, "value": 0},
                        {"at": 1.4, "value": 1e24},
                        {"at": 2.4, "value": 1000000}],
            "reveal": [0.4, 2.4], "out": 5.8}, duration=6.0)
ok, man = manifest(doc)
expect("unfittable widest string fails closed at design time "
       "(no manifest, no static fallback)",
       not ok and "outside the count's endpoint range"
       in str(man), str(man)[:240])

# ROUND-3 P12 — anchor range: the attack's exact anchor.
# A middle anchor of 999,999,999,999 was accepted
# pre-fix and the rolling display flashed $500B-class
# figures the card never declared (the R8-F4 audit PoC's
# shape: a $1,000,000 card re-anchored through
# 999,999,999,999).
doc = card("NumberCard2",
           {"text": "$1,000,000", "count": True,
            "anchors": [{"at": 0.4, "value": 0},
                        {"at": 1.4, "value": 999999999999},
                        {"at": 2.4, "value": 1000000}],
            "reveal": [0.4, 2.4], "out": 8.8}, duration=9.0)
ok, man = manifest(doc)
expect("P12: a middle anchor outside the endpoint range "
       "is refused at design time",
       not ok and "outside the count's endpoint range"
       in str(man), str(man)[:240])

# ROUND-3 P12 — hyphen-range enumeration: an anchored count
# crossing zero (endpoints +100 -> -50, final text "-$50")
# and a descending count build, and every enumerated frame
# string fits the value box. Pre-fix the crossing-zero card
# was undeclarable: the count formatter printed the sign
# twice ("-$-50"), so the layout's last-anchor check could
# never reproduce the declared text.
doc = card("NumberCard2",
           {"text": "-$50", "count": True,
            "anchors": [{"at": 0.4, "value": 100},
                        {"at": 1.4, "value": 25},
                        {"at": 2.4, "value": -50}],
            "reveal": [0.4, 2.4], "out": 8.8}, duration=9.0)
ok, man = manifest(doc)
expect("P12: an anchored count crossing zero builds "
       "(hyphen-range final '-$50')", ok, str(man)[:240])
if ok:
    fit_ok, detail = frames_fit(doc, man)
    expect("P12: crossing-zero count — every enumerated "
           "frame string fits the value box", fit_ok,
           detail[:240])

doc = card("NumberCard2",
           {"text": "$100", "count": True,
            "anchors": [{"at": 0.4, "value": 500},
                        {"at": 2.4, "value": 100}],
            "reveal": [0.4, 2.4], "out": 8.8}, duration=9.0)
ok, man = manifest(doc)
expect("P12: a descending anchored count builds", ok,
       str(man)[:240])
if ok:
    fit_ok, detail = frames_fit(doc, man)
    expect("P12: descending count — every enumerated "
           "frame string fits the value box", fit_ok,
           detail[:240])

# Registration proof (ROUND-3 P8 — EXECUTING, replacing the
# source-order check): the first NumberCard2 placement sat
# after the TEMPLATES map and threw "Cannot access
# 'NumberCard2' before initialization" at render time (E14
# adoption stills, 2026-12-04). The batch-2 proof compared
# string offsets in templates.tsx — a module that declares
# NumberCard2 before the map in a way Node still cannot
# evaluate would pass it. This proof EXECUTES the module
# graph: esbuild bundles src/templates.tsx against a real
# render stack (react + remotion + esbuild), the bundle is
# imported, and TEMPLATES.NumberCard2 must be a function.
# MUTATION CONTROL: a copy of src/ with the NumberCard2
# declaration moved AFTER the map must throw the TDZ
# ReferenceError on import — proving the harness actually
# evaluates the registration order. When no render stack
# is findable the proof SKIPS LOUDLY (named line, never a
# silent pass).
_src = (FF / "src/templates.tsx").read_text()
_map_at = _src.index("export const TEMPLATES")
_body = _src[_src.index("= {", _map_at) + 3:_src.index("};", _map_at)]
_names = {tok.strip() for tok in _body.split(",") if tok.strip()}
expect("TEMPLATES map carries NumberCard2",
       "NumberCard2" in _names)

import os  # noqa: E402
import shutil  # noqa: E402

_STACK_BASE = FF.parents[2]
_STACK_CANDIDATES = [
    _STACK_BASE / "Studio" / "node_modules",
    _STACK_BASE / "runtime" / "remocn-golden-host"
    / "node_modules",
]
if os.environ.get("REMOTION_STACK"):
    _STACK_CANDIDATES = [Path(p) for p in
                         os.environ["REMOTION_STACK"]
                         .split(os.pathsep)] + _STACK_CANDIDATES
_STACKS = [p for p in _STACK_CANDIDATES
           if (p / "esbuild").is_dir()
           and (p / "react").is_dir()
           and (p / "remotion").is_dir()]

_PROOF_JS = r"""
import { createRequire } from 'node:module';
import { pathToFileURL } from 'node:url';
const stacks = JSON.parse(process.argv[2]);
const srcDir = process.argv[3];
const out = process.argv[4];
const require = createRequire(stacks[0] + '/');
const esbuild = require('esbuild');
await esbuild.build({
  entryPoints: [srcDir + '/templates.tsx'],
  bundle: true, platform: 'node', format: 'esm',
  outfile: out, logLevel: 'silent', nodePaths: stacks,
});
const mod = await import(pathToFileURL(out).href);
console.log('NumberCard2=' + typeof mod.TEMPLATES?.NumberCard2);
console.log('keys=' + Object.keys(mod.TEMPLATES ?? {}).length);
"""


def run_proof(src_dir, td):
    proof = Path(td) / "proof.mjs"
    proof.write_text(_PROOF_JS)
    out = Path(td) / "bundle.mjs"
    stacks = [str(p) for p in _STACKS] + [str(FF / "vendor")]
    r = subprocess.run(
        ["node", str(proof), json.dumps(stacks),
         str(src_dir), str(out)],
        capture_output=True, text=True)
    return r.returncode, (r.stdout + r.stderr).strip()


if not _STACKS:
    print("SKIP P8 registration proof: no render stack "
          "(esbuild+react+remotion) findable under "
          + ", ".join(str(p) for p in _STACK_CANDIDATES)
          + " — the executing proof did NOT run")
else:
    with tempfile.TemporaryDirectory() as td:
        rc, out = run_proof(FF / "src", td)
        expect("P8: templates.tsx module graph EXECUTES "
               "and TEMPLATES.NumberCard2 is a function",
               rc == 0 and "NumberCard2=function" in out,
               out[:300])
    with tempfile.TemporaryDirectory() as td:
        mut_src = Path(td) / "src"
        shutil.copytree(FF / "src", mut_src)
        tsx = mut_src / "templates.tsx"
        text = tsx.read_text()
        decl = ("export const NumberCard2: React.FC<"
                "{ shot: ShotData }> = NumberCard;\n")
        assert decl in text, "declaration line not found"
        text = text.replace(decl, "", 1)
        map_at = text.index("export const TEMPLATES")
        map_end = text.index("\n};", map_at) + len("\n};")
        text = (text[:map_end] + "\n" + decl
                + text[map_end:])
        tsx.write_text(text)
        rc, out = run_proof(mut_src, td)
        # The defect's signature depends on the bundler's
        # module representation: webpack (the render path)
        # throws the TDZ ReferenceError; esbuild's wrapped
        # modules hoist the name uninitialised, so the map
        # captures undefined. Either signal proves the
        # harness sees the registration defect — what it
        # must never report is a function.
        expect("P8 mutation control: NumberCard2 declared "
               "AFTER the map is caught on import (TDZ "
               "throw or an undefined registration — "
               "never a function)",
               "NumberCard2=function" not in out
               and ("Cannot access 'NumberCard2' before "
                    "initialization" in out
                    or "NumberCard2=undefined" in out),
               out[:300])

# Static parity: a non-counting card is identical under both
# names, element for element.
static_value = {"text": "$62,315,400",
                "reveal": [0.5, 1.7], "out": 8.8}
ok2, man2 = manifest(card("NumberCard2", static_value))
ok1, man1 = manifest(card("NumberCard", static_value))
expect("static NumberCard2 lays out", ok2, str(man2)[:200])
expect("static NumberCard lays out", ok1, str(man1)[:200])
if ok1 and ok2:
    expect("static card: NumberCard2 manifest identical to "
           "NumberCard",
           man1["shots"][0]["elements"]
           == man2["shots"][0]["elements"])

print()
if fails:
    print(f"NUMBERCARD2 SUCCESSOR TESTS: {len(fails)} FAILURES")
    sys.exit(1)
print("NUMBERCARD2 SUCCESSOR TESTS: ALL PASS")
