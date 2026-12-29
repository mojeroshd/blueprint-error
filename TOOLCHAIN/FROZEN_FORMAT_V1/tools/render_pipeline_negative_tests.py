#!/usr/bin/env python3
"""FROZEN FORMAT — negative tests for the render pipeline's trust
boundary (audit round 2, items 9 + the E1 readiness failure).

package_render_inputs.py builds the zip every render worker
trusts; render_chunks.py certifies chunk files by probing them.
These tests pin the fail-closed behaviour of both:

  packager, good project                 -> exit 0, zip + sha256 line
  packager, QuoteCard backdrop bank in
    public/img                           -> shipped in the zip
    (stability build hardening (b): the bank is loaded by name,
    never named by data.json; E7's QuoteCard chunk 404'd)
  packager, symlink planted in src/      -> exit 1, names the symlink
  packager, traversal asset in data.json -> exit 1, non-basename
  packager, no @remotion/cli declared    -> exit 1, not render-ready
  packager, lock without the CLI bin     -> exit 1, not render-ready
  packager, no lock at all               -> exit 1, not render-ready
  driver, stale chunk + real render      -> exit 0, fresh bytes win
  driver, stale chunk + no-op render     -> exit 1, controlled FAIL
    (the pre-fix driver probed the stale file and certified it)
  driver, garbage render output          -> exit 1, controlled FAIL
  driver, corrupt chunk in --join-only   -> exit 1, controlled FAIL
    (the pre-fix join crashed with a ValueError traceback on int('');
    v2.11, W1: the refusal now surfaces at chunk-evidence
    verification — the join consumes the chunk jobs' bound
    evidence records and refuses chunks that carry none)
  packager, segment without w/h          -> exit 1, declares no w/h
  packager, index.tsx silent ?? 960      -> exit 1, silent default
  driver, segment without w/h            -> exit 1, declares no w/h
  driver, wrong-size render (160x120
    for a 320x240 segment)               -> exit 1, dimensions FAIL
    (root-fix build, 2026-11-23: dimensions are verified like
    frame counts; a missing size used to fall through to the
    host's silent 960x540 default)
  packager, preflight full hash set
    all matching (incl. record_sha256)   -> exit 0, zip written
    (post-E8 fix build, R4-B / R5-#26: the packager used to
    compare only the shotlist hash)
  packager, one hash of the set altered
    (manifest, then pool)                -> exit 1, names the field
  packager, record altered after its
    record_sha256 was written            -> exit 1, self-hash FAIL
  packager, record with NO record_sha256 -> exit 0 (pre-build
    records tolerated)
  driver join, check outcomes carry one
    ADJUDICATED line, checker exit 1     -> exit 0, segments
    preserved, run record names the line (the E8 join shape;
    shora synthesis decision 2 — fixtures drive the driver's
    outcome consumption through a stub checker at
    --check-render, the fake-remotion convention applied to
    the gate: the real checker's outcomes file is a sibling
    workstream's interface, so the stub writes the outcomes
    JSON in its place)
  driver join, check outcomes carry one
    advisory-section FAIL line           -> exit 0, segments
    preserved, run record names the line (six-gate:
    only core sections B/C/F/G/H/J block the join)
  driver join, determinism spot-check
    PASS (real still, real checker)      -> exit 0, PASS recorded
  driver join, determinism spot-check
    FAIL / BLOCKED (wrong still, altered
    record, unresolvable stills)         -> exit 0 (six-gate:
    determinism is advisory, recorded in gate_outcomes,
    never blocking), segments preserved
  driver, --carry-only with a verified
    chunk (logging fake remotion)        -> exit 0, segment
    assembled, zero bundle/render lines in the renderer log
    (v2.12 item 3: the Actions join's contract — the join
    assembles only what the matrix jobs rendered)
  driver, --carry-only over zero chunks  -> exit 1, the refusal
    names the chunk, no segment, no render (the join must
    fail loudly on zero chunks, never silently render)
  driver, default mode over the same
    empty out dir (control)              -> exit 0, renders the
    chunk itself — the fall-through --carry-only removes
  driver, --carry-only with a tampered
    chunk (bytes changed after its
    evidence was written)                -> exit 1, no segment
  driver, --carry-only + --chunk         -> exit != 0, cannot
    be combined

Fixtures are generated in a temp dir (a fake `remotion` shell
script stands in for the CLI; ffmpeg makes the tiny real mp4s).
Nothing here touches an episode.

Usage: python3 tools/render_pipeline_negative_tests.py
Exit 0 when every expectation holds.
"""
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

# v2.12 hardening fix 9: this suite drives the driver
# with stub checkers — the driver's test-stub env is
# the only route past the canonical-checker refusal,
# and stub-produced records still cannot seal.
os.environ["TAL_CHECK_RENDER_TEST_STUB"] = "1"

HERE = Path(__file__).resolve().parent
PACKAGER = HERE / "package_render_inputs.py"
DRIVER = HERE / "render_chunks.py"

FAKE_REMOTION = """#!/bin/sh
if [ "$1" = "bundle" ]; then
  prev=""; out=""
  for a in "$@"; do [ "$prev" = "--out-dir" ] && out="$a"; prev="$a"; done
  mkdir -p "$out"
  exit 0
fi
if [ "$1" = "render" ]; then
  dest="$4"
  case "$TAL_RENDER_FAKE_MODE" in
    fresh) cp "$TAL_RENDER_FAKE_FRESH_MP4" "$dest" ;;
    garbage) printf 'not a video' > "$dest"; sleep 1.1; touch "$dest" ;;
    noop) : ;;
  esac
  exit 0
fi
exit 0
"""

LOCK_WITH_CLI = {
    "name": "fixture", "version": "1.0.0", "lockfileVersion": 3,
    "packages": {
        "": {"name": "fixture", "version": "1.0.0",
             "dependencies": {"@remotion/cli": "4.0.546"}},
        "node_modules/@remotion/cli": {
            "version": "4.0.546",
            "bin": {"remotion": "remotion-cli.js"}},
        "node_modules/remotion": {"version": "4.0.546"}}}

STUB_CHECKER = """#!/usr/bin/env python3
import hashlib, json, os, sys
from pathlib import Path
args = sys.argv[1:]
if "--outcomes-out" in args:
    outcomes = json.loads(
        Path(os.environ["RPN_STUB_OUTCOMES"]).read_text())
    Path(args[args.index("--outcomes-out") + 1]).write_text(
        json.dumps(outcomes))
# v2.11 Batch 17 (B17-7): the stub emulates the real
# checker's current interface — it prints the hash of
# the spec it was handed, because render_chunks now
# forwards the resolved spec and cross-checks the
# printed hash on EVERY run (A-5).
if "--spec" in args:
    print("spec_sha256=" + hashlib.sha256(
        Path(args[args.index("--spec") + 1])
        .read_bytes()).hexdigest())
print("stub check_render ran")
sys.exit(int(os.environ.get("RPN_STUB_EXIT", "1")))
"""


def seal_pattern(record):
    """The _seal pattern a self-hashed preflight record carries:
    SHA-256 over the canonical encoding of the record minus its
    record_sha256 field (JSON, sorted keys, indent 2, trailing
    newline) — the encoding episode_state.py seals with."""
    import hashlib
    body = {k: v for k, v in record.items() if k != "record_sha256"}
    enc = (json.dumps(body, sort_keys=True, ensure_ascii=False,
                      indent=2, allow_nan=False) + "\n").encode()
    return hashlib.sha256(enc).hexdigest()


LOCK_WITHOUT_CLI = {
    "name": "fixture", "version": "1.0.0", "lockfileVersion": 3,
    "packages": {
        "": {"name": "fixture", "version": "1.0.0",
             "dependencies": {"react": "19.2.4"}},
        "node_modules/react": {"version": "19.2.4"}}}


def make_mp4(path, size):
    # v2.11 Batch 13 (CE-B13-2): fixture chunks tag the
    # pinned bt709 trio — the chunk-evidence contract
    # asserts it now, so contract-shaped fixtures must
    # carry it (the asserted property is preserved and
    # strengthened, not weakened).
    # PM-B13-3 addendum: the trio is set with setparams —
    # the -color_* output options lose to the lavfi
    # input's unknown metadata for primaries/transfer
    # (they probe None); the earlier version of this
    # comment claimed the tagging the options did not
    # perform.
    r = subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
         f"testsrc=size={size}:rate=30", "-frames:v", "10",
         "-vf", "setparams=color_primaries=bt709:"
                "color_trc=bt709:colorspace=bt709",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", str(path)],
        capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("ffmpeg fixture failed: " + r.stderr)


def make_project(td, *, cli_dep=True, lock="with", asset="a1.jpg",
                 frames=20, dims=(320, 240)):
    project = td / "project"
    (project / "src").mkdir(parents=True)
    (project / "public" / "img").mkdir(parents=True)
    seg = {"id": "SegA", "frames": frames,
           "shots": [{"from": 0, "shot": {"shot_id": "S1",
                                          "asset": {"file": asset}}}]}
    if dims is not None:
        seg["w"], seg["h"] = dims
    data = {"fps": 30, "segments": [seg]}
    (project / "src" / "data.json").write_text(json.dumps(data))
    (project / "src" / "index.tsx").write_text("export {};\n")
    (project / "public" / "img" / "a1.jpg").write_bytes(b"\xff\xd8\xff\xd9")
    (project / "public" / "img" / "grain.png").write_bytes(b"\x89PNG")
    deps = {"@remotion/cli": "4.0.546", "remotion": "4.0.546"} \
        if cli_dep else {"react": "19.2.4"}
    (project / "package.json").write_text(json.dumps(
        {"name": "fixture", "private": True, "dependencies": deps}))
    if lock == "with":
        (project / "package-lock.json").write_text(
            json.dumps(LOCK_WITH_CLI))
    elif lock == "without":
        (project / "package-lock.json").write_text(
            json.dumps(LOCK_WITHOUT_CLI))
    bin_dir = project / "node_modules" / ".bin"
    bin_dir.mkdir(parents=True)
    stub = bin_dir / "remotion"
    stub.write_text(FAKE_REMOTION)
    stub.chmod(0o755)
    return project


def run(args, env=None):
    return subprocess.run([sys.executable, *args], capture_output=True,
                          text=True, env=env)


def main() -> int:
    fails = []

    def expect(name, cond, detail=""):
        print(f"{'PASS' if cond else 'FAIL'}: {name}"
              + (f" — {detail}" if detail and not cond else ""))
        if not cond:
            fails.append(f"{name}: {detail}")

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)

        # ---- packager -------------------------------------------------
        good = make_project(td / "good")
        out = td / "good.zip"
        r = run([str(PACKAGER), "--project", str(good), "--out", str(out)])
        expect("packager accepts a ready project",
               r.returncode == 0 and out.exists()
               and "sha256: " in r.stdout,
               r.stdout + r.stderr)

        # Phase 2 item 7: --plan-frames is validated against
        # data.json's segment total at packaging (the fixture
        # has one 20-frame segment); SEG=auto derives it.
        import zipfile as _zf
        r = run([str(PACKAGER), "--project", str(good), "--out",
                 str(td / "pf-bad.zip"), "--plan-frames", "SegA=5790"])
        expect("packager refuses --plan-frames that is not "
               "data.json's segment total",
               r.returncode != 0 and "does not equal" in
               (r.stdout + r.stderr)
               and not (td / "pf-bad.zip").exists(),
               r.stdout + r.stderr)
        _pf = {}
        for _v in ("20", "auto"):
            _z = td / f"pf-{_v}.zip"
            r = run([str(PACKAGER), "--project", str(good), "--out",
                     str(_z), "--plan-frames", f"SegA={_v}"])
            _pf[_v] = (json.loads(_zf.ZipFile(_z).read("plan.json"))
                       .get("final_gates") if r.returncode == 0
                       and _z.exists() else r.stdout + r.stderr)
        expect("packager accepts the true total and derives it "
               "from SEG=auto",
               _pf["20"] == _pf["auto"]
               == {"segment": "SegA", "plan_frames": 20},
               str(_pf))

        banked = make_project(td / "banked")
        (banked / "public" / "img" / "quote-bg-04-low-thinline.jpg") \
            .write_bytes(b"\xff\xd8\xff\xd9")
        out = td / "banked.zip"
        r = run([str(PACKAGER), "--project", str(banked), "--out", str(out)])
        import zipfile as _zf
        names = _zf.ZipFile(out).namelist() if out.exists() else []
        expect("packager ships the synced QuoteCard backdrop bank",
               r.returncode == 0
               and "project/public/img/quote-bg-04-low-thinline.jpg"
               in names,
               r.stdout + r.stderr + f" entries={names}")

        planted = make_project(td / "planted")
        secret = td / "secret.txt"
        secret.write_text("out of scope")
        (planted / "src" / "evil.txt").symlink_to(secret)
        r = run([str(PACKAGER), "--project", str(planted),
                 "--out", str(td / "planted.zip")])
        expect("packager rejects a symlink planted in src/",
               r.returncode != 0 and "symlink" in (r.stdout + r.stderr),
               r.stdout + r.stderr)

        trav = make_project(td / "trav", asset="../../secret.txt")
        (td / "secret.txt").write_text("out of scope")
        r = run([str(PACKAGER), "--project", str(trav),
                 "--out", str(td / "trav.zip")])
        expect("packager rejects a traversal asset name",
               r.returncode != 0 and "non-basename" in (r.stdout + r.stderr),
               r.stdout + r.stderr)

        nocli = make_project(td / "nocli", cli_dep=False, lock="without")
        r = run([str(PACKAGER), "--project", str(nocli),
                 "--out", str(td / "nocli.zip")])
        expect("packager rejects a project with no @remotion/cli",
               r.returncode != 0 and "not render-ready" in (r.stdout + r.stderr),
               r.stdout + r.stderr)

        badlock = make_project(td / "badlock", lock="without")
        r = run([str(PACKAGER), "--project", str(badlock),
                 "--out", str(td / "badlock.zip")])
        expect("packager rejects a lock that installs no remotion bin",
               r.returncode != 0 and "not render-ready" in (r.stdout + r.stderr),
               r.stdout + r.stderr)

        nolock = make_project(td / "nolock", lock="none")
        r = run([str(PACKAGER), "--project", str(nolock),
                 "--out", str(td / "nolock.zip")])
        expect("packager rejects a project with no lock to package",
               r.returncode != 0 and "not render-ready" in (r.stdout + r.stderr),
               r.stdout + r.stderr)

        nodims = make_project(td / "nodims", dims=None)
        r = run([str(PACKAGER), "--project", str(nodims),
                 "--out", str(td / "nodims.zip")])
        expect("packager rejects a segment without w/h",
               r.returncode != 0 and "no w/h" in (r.stdout + r.stderr),
               r.stdout + r.stderr)

        silent = make_project(td / "silent")
        (silent / "src" / "index.tsx").write_text(
            "const w = seg.w ?? 960;\nconst h = seg.h ?? 540;\n")
        r = run([str(PACKAGER), "--project", str(silent),
                 "--out", str(td / "silent.zip")])
        expect("packager rejects the silent ?? 960 / ?? 540 default",
               r.returncode != 0 and "silent" in (r.stdout + r.stderr),
               r.stdout + r.stderr)

        # ---- driver: chunk freshness ----------------------------------
        fresh = td / "fresh.mp4"
        stale = td / "stale.mp4"
        make_mp4(fresh, "320x240")
        make_mp4(stale, "160x120")
        if fresh.read_bytes() == stale.read_bytes():
            raise RuntimeError("fixture mp4s must differ in bytes")

        def chunk_run(mode):
            project = make_project(td / f"drv-{mode}")
            outdir = td / f"out-{mode}"
            outdir.mkdir()
            dest = outdir / "chunk.mp4"
            dest.write_bytes(stale.read_bytes())
            env = {**os.environ, "TAL_RENDER_FAKE_MODE": mode,
                   "TAL_RENDER_FAKE_FRESH_MP4": str(fresh)}
            r = run([str(DRIVER), "--project", str(project),
                     "--out", str(outdir), "--chunk", "SegA:0-9",
                     "--chunk-out", str(dest)], env=env)
            return r, dest

        r, dest = chunk_run("fresh")
        expect("driver replaces a stale chunk with the fresh render",
               r.returncode == 0
               and dest.read_bytes() == fresh.read_bytes(),
               r.stdout + r.stderr)

        r, dest = chunk_run("noop")
        expect("driver refuses to certify a stale chunk (no-op render)",
               r.returncode != 0 and "Traceback" not in (r.stdout + r.stderr)
               and "failing closed" in (r.stdout + r.stderr),
               r.stdout + r.stderr)

        r, dest = chunk_run("garbage")
        # Deterministic mtime (2026-12-14): the fake garbage
        # render sleeps past coarse-fs granularity and touches
        # dest, so freshness always passes and the PROBE
        # branch is the one that must fire — no branch lottery.
        expect("driver turns garbage render output into a controlled FAIL",
               r.returncode != 0 and "Traceback" not in (r.stdout + r.stderr)
               and "failing closed" in (r.stdout + r.stderr)
               and "probe failed" in (r.stdout + r.stderr),
               r.stdout + r.stderr)

        # ---- driver: dimension integrity (root-fix build) --------------
        nodims_project = make_project(td / "drv-nodims", dims=None)
        r = run([str(DRIVER), "--project", str(nodims_project),
                 "--out", str(td / "out-nodims"), "--chunk", "SegA:0-9",
                 "--chunk-out", str(td / "out-nodims.mp4")],
                env={**os.environ, "TAL_RENDER_FAKE_MODE": "fresh",
                     "TAL_RENDER_FAKE_FRESH_MP4": str(fresh)})
        expect("driver rejects a segment without w/h",
               r.returncode != 0 and "no w/h" in (r.stdout + r.stderr),
               r.stdout + r.stderr)

        small = td / "small.mp4"
        make_mp4(small, "160x120")
        wrong_project = make_project(td / "drv-wrongsize")
        wrong_out = td / "out-wrongsize"
        wrong_out.mkdir()
        r = run([str(DRIVER), "--project", str(wrong_project),
                 "--out", str(wrong_out), "--chunk", "SegA:0-9",
                 "--chunk-out", str(wrong_out / "chunk.mp4")],
                env={**os.environ, "TAL_RENDER_FAKE_MODE": "fresh",
                     "TAL_RENDER_FAKE_FRESH_MP4": str(small)})
        expect("driver rejects a wrong-size render (160x120 for 320x240)",
               r.returncode != 0 and "dimensions" in (r.stdout + r.stderr)
               and "failing closed" in (r.stdout + r.stderr),
               r.stdout + r.stderr)

        # ---- driver: corrupt chunk at the join -------------------------
        project = make_project(td / "join", frames=10)
        outdir = td / "out-join"
        (outdir / "chunks").mkdir(parents=True)
        (outdir / "chunks" / "SegA-000000-000009.mp4").write_bytes(
            b"not a video at all")
        r = run([str(DRIVER), "--project", str(project), "--out",
                 str(outdir)])
        expect("driver turns a corrupt chunk at the join into a "
               "controlled FAIL (v2.11, W1 / CE-B11-3; Batch 17 "
               "migration: --join-only is deleted, so the bare "
               "bytes are first offered to the render path — "
               "the fake renderer here writes nothing, the "
               "driver refuses to certify the absent render, "
               "and no joined segment is produced. The "
               "controlled-failure property is unchanged: a "
               "chunk with no bound evidence never joins)",
               r.returncode != 0 and "Traceback" not in (r.stdout + r.stderr)
               and "failing closed" in (r.stdout + r.stderr)
               and not (outdir / "SegA.mp4").exists(),
               r.stdout + r.stderr)

        # ---- driver: --carry-only (v2.12 item 3) ----------------------
        # The Actions join's contract: assemble only from
        # chunks that carry on verified evidence, and render
        # NOTHING. The logging fake remotion records every
        # invocation, so "zero renders" is proven by the log,
        # not by trusting the driver's word. Chunk and join
        # runs share one env: under Q4 the renderer env is an
        # input, and a join under a different env cannot
        # carry the chunk the fixture produced.
        LOGGING_REMOTION = """#!/bin/sh
echo "$1" >> "$TAL_RENDER_FAKE_LOG"
if [ "$1" = "bundle" ]; then
  prev=""; out=""
  for a in "$@"; do [ "$prev" = "--out-dir" ] && out="$a"; prev="$a"; done
  mkdir -p "$out"
  exit 0
fi
if [ "$1" = "render" ]; then
  cp "$TAL_RENDER_FAKE_FRESH_MP4" "$4"
  exit 0
fi
exit 0
"""

        def carry_project(name):
            project = make_project(td / name, frames=10)
            stub = project / "node_modules" / ".bin" / "remotion"
            stub.write_text(LOGGING_REMOTION)
            stub.chmod(0o755)
            return project

        def carry_env(log):
            return {**os.environ,
                    "TAL_RENDER_FAKE_FRESH_MP4": str(fresh),
                    "TAL_RENDER_FAKE_LOG": str(log)}

        def renders_in(log):
            if not log.exists():
                return []
            return [ln for ln in log.read_text().splitlines()
                    if ln in ("bundle", "render")]

        # positive: a verified chunk carries; the join
        # assembles the segment and renders nothing.
        co_log = td / "carry.log"
        co_project = carry_project("carry")
        co_out = td / "out-carry"
        (co_out / "chunks").mkdir(parents=True)
        co_chunk = co_out / "chunks" / "SegA-000000-000009.mp4"
        r = run([str(DRIVER), "--project", str(co_project),
                 "--out", str(co_out), "--chunk", "SegA:0-9",
                 "--chunk-out", str(co_chunk)], env=carry_env(co_log))
        expect("carry-only fixture: the chunk job renders once",
               r.returncode == 0 and co_chunk.exists()
               and renders_in(co_log) == ["bundle", "render"],
               r.stdout + r.stderr
               + f" log={renders_in(co_log)}")
        co_log.write_text("")
        co_record = co_out / "run-record.json"
        r = run([str(DRIVER), "--project", str(co_project),
                 "--out", str(co_out), "--carry-only",
                 "--record", str(co_record)], env=carry_env(co_log))
        co_phases = []
        if co_record.exists():
            co_phases = json.loads(
                co_record.read_text()).get("phases", [])
        co_renders = [p for p in co_phases
                      if str(p.get("name", "")).startswith("render:")]
        expect("carry-only join assembles from the carried chunk "
               "and renders nothing",
               r.returncode == 0 and (co_out / "SegA.mp4").exists()
               and renders_in(co_log) == []
               and co_renders
               and all(p.get("carried") and p.get("seconds") == 0.0
                       for p in co_renders),
               r.stdout + r.stderr
               + f" log={renders_in(co_log)} phases={co_renders}")

        # negative: zero chunks — the join must refuse loudly,
        # name the chunk and produce no segment, even though
        # a working renderer is right there.
        zc_log = td / "zero.log"
        zc_project = carry_project("zero")
        zc_out = td / "out-zero"
        (zc_out / "chunks").mkdir(parents=True)
        r = run([str(DRIVER), "--project", str(zc_project),
                 "--out", str(zc_out), "--carry-only"],
                env=carry_env(zc_log))
        expect("carry-only join over zero chunks refuses loudly "
               "and produces no segment",
               r.returncode != 0
               and "cannot be carried" in (r.stdout + r.stderr)
               and "SegA-000000-000009" in (r.stdout + r.stderr)
               and not (zc_out / "SegA.mp4").exists()
               and renders_in(zc_log) == [],
               r.stdout + r.stderr)

        # control: the SAME empty out dir in default mode
        # renders the chunk itself — the flag is the
        # difference. (This fall-through is the behaviour
        # --carry-only exists to remove from the join.)
        r = run([str(DRIVER), "--project", str(zc_project),
                 "--out", str(zc_out)], env=carry_env(zc_log))
        expect("control: default mode renders the missing chunk "
               "itself (the fall-through carry-only removes)",
               r.returncode == 0 and (zc_out / "SegA.mp4").exists()
               and "render" in renders_in(zc_log),
               r.stdout + r.stderr)

        # negative: a chunk whose bytes changed after its
        # evidence was written cannot be carried.
        tc_log = td / "tamper.log"
        tc_project = carry_project("tamper")
        tc_out = td / "out-tamper"
        (tc_out / "chunks").mkdir(parents=True)
        tc_chunk = tc_out / "chunks" / "SegA-000000-000009.mp4"
        r = run([str(DRIVER), "--project", str(tc_project),
                 "--out", str(tc_out), "--chunk", "SegA:0-9",
                 "--chunk-out", str(tc_chunk)], env=carry_env(tc_log))
        if r.returncode != 0:
            raise RuntimeError("tamper fixture chunk failed: "
                               + r.stdout + r.stderr)
        with open(tc_chunk, "ab") as fh:
            fh.write(b"tampered")
        tc_log.write_text("")
        r = run([str(DRIVER), "--project", str(tc_project),
                 "--out", str(tc_out), "--carry-only"],
                env=carry_env(tc_log))
        expect("carry-only refuses a chunk whose bytes no longer "
               "match its evidence",
               r.returncode != 0
               and "cannot be carried" in (r.stdout + r.stderr)
               and not (tc_out / "SegA.mp4").exists()
               and renders_in(tc_log) == [],
               r.stdout + r.stderr)

        # the combination is refused at argument time: a chunk
        # job renders; --carry-only renders nothing.
        r = run([str(DRIVER), "--project", str(zc_project),
                 "--out", str(zc_out), "--chunk", "SegA:0-9",
                 "--chunk-out", str(zc_out / "x.mp4"),
                 "--carry-only"], env=carry_env(zc_log))
        expect("--carry-only refuses combination with --chunk",
               r.returncode != 0
               and "cannot be combined" in (r.stdout + r.stderr),
               r.stdout + r.stderr)

        # v2.12 item 3 hardening (Codex C1): --carry-only
        # --plan used to return success BEFORE any carry
        # check — a vacuous green. The combination is now
        # refused outright at argument time.
        r = run([str(DRIVER), "--project", str(zc_project),
                 "--out", str(zc_out), "--carry-only", "--plan"],
                env=carry_env(zc_log))
        expect("--carry-only refuses combination with --plan "
               "(no vacuous carry success)",
               r.returncode != 0
               and "cannot be combined" in (r.stdout + r.stderr)
               and "vacuous" in (r.stdout + r.stderr),
               r.stdout + r.stderr)

        # v2.12 item 3 hardening (red-team A2): a
        # plan_frames value carrying driver flags, passed
        # as ONE argument (the workflow's quoted path),
        # dies in argument parsing — clean_compare is
        # never dispatched and nothing is built.
        r = run([str(DRIVER), "--project", str(zc_project),
                 "--out", str(zc_out), "--carry-only",
                 "--plan-frames", "30 --clean-compare --force"],
                env=carry_env(zc_log))
        expect("a flag-carrying --plan-frames value is refused "
               "at argument parsing (no clean-compare dispatch)",
               r.returncode != 0
               and "invalid int" in (r.stdout + r.stderr)
               and not (zc_out / ".clean-build").exists(),
               r.stdout + r.stderr)

        # Phase 2 item 7: an assembly invocation whose
        # --plan-frames is not data.json's segment total
        # refuses at driver START (seconds), before any
        # carry, join or assembly — the 40-minute burn of
        # run 51768518197 — and renders nothing.
        _pf_out = td / "out-planframes"
        _t0 = time.monotonic()
        r = run([str(DRIVER), "--project", str(zc_project),
                 "--out", str(_pf_out), "--carry-only",
                 "--audio-master", str(td / "no-master.m4a"),
                 "--plan-frames", "5790"],
                env=carry_env(zc_log))
        expect("a --plan-frames that is not data.json's total "
               "refuses at driver start, nothing produced",
               r.returncode != 0
               and "refusing at driver start" in (r.stdout + r.stderr)
               and "::error::" in r.stdout
               and not _pf_out.exists()
               and time.monotonic() - _t0 < 60,
               r.stdout + r.stderr)

        # v2.12 item 3 hardening (red-team A1): plan
        # binding. A chunk rendered under plan P1 (SegA
        # alone) must NOT carry into plan P2's join (SegA
        # + SegB) even though SegA's own inputs are
        # unchanged — its evidence binds P1's plan hash.
        xp_log = td / "xplan.log"
        xp_a = carry_project("xplan-a")
        xp_out_a = td / "out-xplan-a"
        (xp_out_a / "chunks").mkdir(parents=True)
        xp_chunk_a = xp_out_a / "chunks" / "SegA-000000-000009.mp4"
        r = run([str(DRIVER), "--project", str(xp_a),
                 "--out", str(xp_out_a), "--chunk", "SegA:0-9",
                 "--chunk-out", str(xp_chunk_a)],
                env=carry_env(xp_log))
        if r.returncode != 0:
            raise RuntimeError("xplan fixture chunk failed: "
                               + r.stdout + r.stderr)
        # P2: the same SegA plus a SegB segment.
        xp_b = make_project(td / "xplan-b", frames=10)
        _b_data = json.loads(
            (xp_b / "src" / "data.json").read_text())
        _b_data["segments"].append(
            {"id": "SegB", "frames": 10, "w": 320, "h": 240,
             "shots": [{"from": 0, "shot": {"shot_id": "S1",
                                            "asset": {"file": "a1.jpg"}}}]})
        (xp_b / "src" / "data.json").write_text(
            json.dumps(_b_data))
        _stub_b = xp_b / "node_modules" / ".bin" / "remotion"
        _stub_b.write_text(LOGGING_REMOTION)
        _stub_b.chmod(0o755)
        xp_out_b = td / "out-xplan-b"
        (xp_out_b / "chunks").mkdir(parents=True)
        # SegB's chunk is rendered under P2 itself, so the
        # ONLY wrong-plan chunk in this join is SegA's.
        xp_chunk_b = xp_out_b / "chunks" / "SegB-000000-000009.mp4"
        r = run([str(DRIVER), "--project", str(xp_b),
                 "--out", str(xp_out_b), "--chunk", "SegB:0-9",
                 "--chunk-out", str(xp_chunk_b)],
                env=carry_env(xp_log))
        if r.returncode != 0:
            raise RuntimeError("xplan SegB chunk failed: "
                               + r.stdout + r.stderr)
        for _suffix in ("", ".evidence.json", ".pkthashes"):
            (xp_out_b / "chunks"
             / ("SegA-000000-000009.mp4" + _suffix)).write_bytes(
                Path(str(xp_chunk_a) + _suffix).read_bytes())
        xp_log.write_text("")
        r = run([str(DRIVER), "--project", str(xp_b),
                 "--out", str(xp_out_b), "--carry-only"],
                env=carry_env(xp_log))
        expect("carry-only refuses a chunk rendered under a "
               "different plan (plan-hash binding)",
               r.returncode != 0
               and "different plan" in (r.stdout + r.stderr)
               and "SegA-000000-000009" in (r.stdout + r.stderr)
               and not (xp_out_b / "SegA.mp4").exists()
               and renders_in(xp_log) == [],
               r.stdout + r.stderr)

        # v2.12 item 3 hardening (red-team A3): the input
        # fingerprint normalizes HOME/TMPDIR literals —
        # two honest environments differing only in those
        # values fingerprint the renderer env identically,
        # while the tool versions stay bound.
        import importlib.util as _ilu2
        _spec2 = _ilu2.spec_from_file_location(
            "render_chunks_fp", DRIVER)
        _rc = _ilu2.module_from_spec(_spec2)
        _spec2.loader.exec_module(_rc)
        _env1 = {"PATH": "/home/alice/bin:/usr/bin",
                 "HOME": "/home/alice", "TMPDIR": "/tmp/a",
                 "LANG": "C.UTF-8"}
        _env2 = {"PATH": "/home/bob/bin:/usr/bin",
                 "HOME": "/home/bob", "TMPDIR": "/tmp/b",
                 "LANG": "C.UTF-8"}
        _fp1 = _rc.renderer_env_fingerprint(_env1)
        _fp2 = _rc.renderer_env_fingerprint(_env2)
        expect("renderer env fingerprint ignores literal "
               "HOME/TMPDIR/PATH-prefix differences but "
               "binds tool versions",
               _fp1 == _fp2
               and "<tool_versions>" in _fp1
               and _fp1["<tool_versions>"].get("ffmpeg")
               not in (None, "absent"),
               f"fp1={_fp1} fp2={_fp2}")
        # Post-mortem (smoke run 47101701608): the runner
        # image was briefly fingerprinted — GitHub's pool
        # is heterogeneous during image rollouts, so 3 of
        # 7 chunks in one run hashed differently from the
        # join and could not carry. The image is recorded
        # in the join evidence, never bound: a fingerprint
        # that changes with ImageOS/ImageVersion alone is
        # the defect returning.
        _env3 = {**_env1, "ImageOS": "ubuntu24",
                 "ImageVersion": "20261122.23.1"}
        _env4 = {**_env1, "ImageOS": "ubuntu24",
                 "ImageVersion": "20261201.10.0"}
        expect("renderer env fingerprint does NOT bind "
               "the runner image (recorded, not bound)",
               _rc.renderer_env_fingerprint(_env3)
               == _rc.renderer_env_fingerprint(_env4)
               == _fp1,
               f"fp3={_rc.renderer_env_fingerprint(_env3)} "
               f"fp1={_fp1}")

        # ---- packager: preflight full hash set (R4-B / R5-#26) --------
        import hashlib as _hl
        # F1 (2026-12-28): the packager self-verifies with the
        # workflow's --verify-inputs, so the full-path fixture
        # must derive FULL: the plan's one shot (S1) at full
        # resolution.
        hs_proj = make_project(td / "hashset", dims=(1920, 1080))
        hs_files = {}
        for name, payload in (("shotlist", {"shots": [{"shot_id": "S1"}]}),
                              ("manifest", {"shots": [{"shot_id": "S1"}]}),
                              ("pool", {"assets": {}}),
                              ("cues", {"spans": []}),
                              ("pack", {"inputs": {}})):
            p = td / f"hs-{name}.json"
            p.write_text(json.dumps(payload))
            hs_files[name] = p
        hs_record = {f"{name}_sha256":
                     _hl.sha256(p.read_bytes()).hexdigest()
                     for name, p in hs_files.items()}
        hs_record["record_sha256"] = seal_pattern(hs_record)
        hs_rec = td / "hs-preflight-record.json"
        hs_rec.write_text(json.dumps(hs_record))

        def package_hs(rec_path=hs_rec, manifest=hs_files["manifest"],
                       pool=hs_files["pool"]):
            return run([str(PACKAGER), "--project", str(hs_proj),
                        "--out", str(td / "hs.zip"),
                        "--shotlist", str(hs_files["shotlist"]),
                        "--manifest", str(manifest),
                        "--pool", str(pool),
                        "--cues", str(hs_files["cues"]),
                        "--pack", str(hs_files["pack"]),
                        "--preflight-record", str(rec_path)])

        r = package_hs()
        expect("packager accepts a full preflight hash set that "
               "matches (incl. record_sha256)",
               r.returncode == 0 and (td / "hs.zip").exists(),
               r.stdout + r.stderr)

        bad_manifest = td / "hs-manifest-altered.json"
        bad_manifest.write_text(json.dumps({"shots": [{"x": 1}]}))
        r = package_hs(manifest=bad_manifest)
        expect("packager refuses when the manifest hash of the "
               "set is altered",
               r.returncode != 0
               and "manifest_sha256" in (r.stdout + r.stderr),
               r.stdout + r.stderr)

        bad_pool = td / "hs-pool-altered.json"
        bad_pool.write_text(json.dumps({"assets": {"A-1": {}}}))
        r = package_hs(pool=bad_pool)
        expect("packager refuses when the pool hash of the set "
               "is altered",
               r.returncode != 0
               and "pool_sha256" in (r.stdout + r.stderr),
               r.stdout + r.stderr)

        tampered = dict(hs_record)
        tampered["created"] = "altered after the preflight ran"
        tampered_rec = td / "hs-preflight-record-tampered.json"
        tampered_rec.write_text(json.dumps(tampered))
        r = package_hs(rec_path=tampered_rec)
        expect("packager refuses a record altered after its "
               "record_sha256 was written",
               r.returncode != 0
               and "record_sha256" in (r.stdout + r.stderr),
               r.stdout + r.stderr)

        unsealed = {k: v for k, v in hs_record.items()
                    if k != "record_sha256"}
        unsealed_rec = td / "hs-preflight-record-unsealed.json"
        unsealed_rec.write_text(json.dumps(unsealed))
        (td / "hs.zip").unlink(missing_ok=True)
        r = package_hs(rec_path=unsealed_rec)
        # F1 (2026-12-28): the hash-set check still tolerates a
        # pre-build record, but the workflow's plan job
        # (--verify-inputs) refuses a record without its
        # record_sha256 self-hash, so the packager's
        # self-verification now refuses it at packaging time
        # instead of after upload and dispatch.
        out = r.stdout + r.stderr
        expect("packager's hash-set check tolerates a pre-build "
               "record, then self-verification refuses it as "
               "the plan job would (no zip)",
               r.returncode != 0
               and "self-hash not verified" in out
               and "self-verification failed" in out
               and not (td / "hs.zip").exists(),
               out)

        # ---- driver join: decoupled gate outcomes ---------------------
        stub = td / "stub_check_render.py"
        stub.write_text(STUB_CHECKER)

        def join_run(name, outcomes, stub_exit,
                     drop_stub_env=False):
            project = make_project(td / f"join-{name}", frames=10)
            outdir = td / f"out-join-{name}"
            (outdir / "chunks").mkdir(parents=True)
            # v2.11, W1 (CE-B11-3): the join consumes bound
            # chunk evidence, so the fixture chunk is produced
            # by the driver's own --chunk mode (rendered via the
            # fake remotion; the chunk job writes the evidence
            # record beside the chunk), not planted as bare
            # bytes — bare bytes are what the join now refuses.
            chunk_file = outdir / "chunks" / "SegA-000000-000009.mp4"
            r_chunk = run([str(DRIVER), "--project", str(project),
                           "--out", str(outdir), "--chunk",
                           "SegA:0-9", "--chunk-out",
                           str(chunk_file)],
                          env={**os.environ,
                               "TAL_RENDER_FAKE_MODE": "fresh",
                               "TAL_RENDER_FAKE_FRESH_MP4": str(fresh)})
            if r_chunk.returncode != 0:
                raise RuntimeError(
                    "fixture chunk production failed: "
                    + r_chunk.stdout + r_chunk.stderr)
            shotlist = td / f"join-{name}-shotlist.json"
            shotlist.write_text(json.dumps({"shots": []}))
            manifest = td / f"join-{name}-manifest.json"
            manifest.write_text(json.dumps({"shots": []}))
            outcomes_f = td / f"join-{name}-outcomes.json"
            outcomes_f.write_text(json.dumps(outcomes))
            record = outdir / "run-record.json"
            # v2.11 Batch 17 (B17-7 migration completed):
            # --join-only is deleted, and a shotlist
            # invocation requires a preflight record.
            # The record is the determinism probes body
            # (no binding keys, no receipt — the §H
            # binding block does not engage, and with
            # no --stills-dir the spot-check records
            # NOT_APPLICABLE), sealed with the canonical
            # self-hash. The join env also carries the
            # chunk jobs' fake-render vars: under Q4
            # the renderer env is an input, and a join
            # under a different env cannot carry the
            # chunk the fixture just produced.
            prec_body = {"probes": []}
            prec_body["record_sha256"] = seal_pattern(
                prec_body)
            prec = td / f"join-{name}-preflight.json"
            prec.write_text(json.dumps(prec_body))
            env = {**os.environ,
                   "RPN_STUB_OUTCOMES": str(outcomes_f),
                   "RPN_STUB_EXIT": str(stub_exit),
                   "TAL_RENDER_FAKE_MODE": "fresh",
                   "TAL_RENDER_FAKE_FRESH_MP4": str(fresh)}
            if drop_stub_env:
                env.pop("TAL_CHECK_RENDER_TEST_STUB", None)
            r = run([str(DRIVER), "--project", str(project),
                     "--out", str(outdir),
                     "--shotlist", str(shotlist),
                     "--manifest", str(manifest),
                     "--check-render", str(stub),
                     "--preflight-record", str(prec),
                     "--record", str(record)], env=env)
            rec = json.loads(record.read_text()) \
                if record.exists() else {}
            return r, outdir, rec.get("gate_outcomes", [])

        # HARDENING fix 9: without the test-stub env, an
        # alternate --check-render refuses outright — a
        # stub checker cannot mint gate entries in a
        # production-shaped invocation.
        r, outdir, outcomes = join_run("stubrefused", [
            {"check_id": "I.map-visibility.E8_52", "section": "I",
             "outcome": "PASS", "detail": "stub pass"}], 0,
            drop_stub_env=True)
        expect("hardening: --check-render naming a stub "
               "refuses without the test-stub env (fix 9)",
               r.returncode != 0
               and "canonical" in (r.stdout + r.stderr),
               r.stdout + r.stderr)

        r, outdir, outcomes = join_run("adjudicated", [
            {"check_id": "I.map-visibility.E8_52", "section": "I",
             "outcome": "ADJUDICATED",
             "detail": "register row for this episode"}], 1)
        named = [e for e in outcomes
                 if e.get("check_id") == "I.map-visibility.E8_52"
                 and e.get("outcome") == "ADJUDICATED"]
        expect("join with one core-I ADJUDICATED line: exit nonzero, segments "
               "preserved, run record names the line",
               r.returncode != 0
               and (outdir / "SegA.mp4").exists()
               and (outdir / "segments.json").exists()
               and len(named) == 1
               and "ADJUDICATED" in r.stdout,
               r.stdout + r.stderr + f" outcomes={outcomes}")

        r, outdir, outcomes = join_run("fail", [
            {"check_id": "A.plate-lead.E9_01", "section": "A",
             "outcome": "FAIL",
             "detail": "plate precedes its content"}], 1)
        named = [e for e in outcomes
                 if e.get("check_id") == "A.plate-lead.E9_01"
                 and e.get("outcome") == "FAIL"]
        expect("join with one advisory-section FAIL line: exit 0, "
               "segments preserved, run record names it",
               r.returncode == 0
               and (outdir / "SegA.mp4").exists()
               and (outdir / "segments.json").exists()
               and len(named) == 1
               and "FAIL" in r.stdout,
               r.stdout + r.stderr + f" outcomes={outcomes}")

        # ---- driver join: the producer's REAL outcomes shape ----
        # check_render (post-E8 fix build) writes a summary object
        # ({sections, adjudicated[], failures[]}), not a bare list.
        # The driver must expand it faithfully: an adjudicated-only
        # run completes and names the line; an advisory-section
        # failure line is recorded and does not block (six-gate);
        # a core section-level BLOCKED with no failure lines blocks.
        def b2_shape(failures=(), adjudicated=(), sections=None):
            secs = {s: {"outcome": "PASS", "fail": 0,
                        "adjudicated": 0} for s in "ABCDEFGHI"}
            if sections:
                secs.update(sections)
            return {"tool": "check_render", "episode": "e8",
                    "overall": "FAIL" if failures else "PASS",
                    "exit_code": 1 if failures else 0,
                    "sections": secs,
                    "adjudicated": list(adjudicated),
                    "failures": list(failures), "notes": []}

        r, outdir, outcomes = join_run("b2adj", b2_shape(
            adjudicated=[{
                "check_id": "I:E8_52:map_visibility",
                "line": "map visibility E8_52: route reads on "
                        "only 0.29 of sampled points",
                "register_id": "I:E8_52:map_visibility@2026-11-24",
                "reason": "register row"}],
            sections={"I": {"outcome": "ADJUDICATED", "fail": 0,
                            "adjudicated": 1}}), 0)
        named = [e for e in outcomes
                 if e.get("check_id") == "I:E8_52:map_visibility"
                 and e.get("outcome") == "ADJUDICATED"]
        expect("join, producer-shaped outcomes, core-I adjudicated only: "
               "exit nonzero, line named ADJUDICATED in the run record",
               r.returncode != 0 and len(named) == 1
               and (outdir / "SegA.mp4").exists(),
               r.stdout + r.stderr + f" outcomes={outcomes}")

        r, outdir, outcomes = join_run("b2fail", b2_shape(
            failures=[{"check_id": "A:E8_09:plate_lead",
                       "line": "plate leads this element by 3.60s"}],
            sections={"A": {"outcome": "FAIL", "fail": 1,
                            "adjudicated": 0}}), 1)
        named = [e for e in outcomes
                 if e.get("check_id") == "A:E8_09:plate_lead"
                 and e.get("outcome") == "FAIL"]
        expect("join, producer-shaped outcomes, one advisory "
               "FAIL line: exit 0, segments preserved, line named",
               r.returncode == 0 and len(named) == 1
               and (outdir / "SegA.mp4").exists(),
               r.stdout + r.stderr + f" outcomes={outcomes}")

        r, outdir, outcomes = join_run("b2blocked", b2_shape(
            sections={"B": {"outcome": "BLOCKED", "fail": 0,
                            "adjudicated": 0}}), 1)
        named = [e for e in outcomes
                 if e.get("outcome") == "BLOCKED"]
        expect("join, producer-shaped outcomes, section BLOCKED "
               "with no failure lines: exit 1",
               r.returncode == 1 and len(named) == 1,
               r.stdout + r.stderr + f" outcomes={outcomes}")

        # ---- driver join: determinism spot-check accounting --------
        # Six-gate (2026-12-19): determinism is not core gate
        # evidence — FAIL and BLOCKED are recorded in
        # gate_outcomes for triage and never block the join,
        # governed or legacy-dated. These cases run the REAL
        # determinism_check against a real still.
        import importlib.util as _ilu
        sys.path.insert(0, str(HERE))
        _spec = _ilu.spec_from_file_location(
            "still_preflight", HERE / "still_preflight.py")
        _spf = _ilu.module_from_spec(_spec)
        _spec.loader.exec_module(_spf)

        det_stills = td / "det-stills"
        det_stills.mkdir()
        r = subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", str(fresh),
             "-vf", "select='eq(n\\,5)'", "-vsync", "0",
             str(det_stills / "S1__final.png")],
            capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        bad_stills = td / "det-stills-bad"
        bad_stills.mkdir()
        r = subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
             "color=c=magenta:size=320x240", "-frames:v", "1",
             str(bad_stills / "S1__final.png")],
            capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        # The legacy-dated record: era deletion family 4 made
        # the spot-check a gate for EVERY record, so its FAIL
        # blocks exactly like the governed twin's.
        det_body = {"created": "2026-11-24T00:00:00+00:00",
                    "probes": [{"shot_id": "S1",
                                "key_still": "S1__final.png",
                                "frame_in_shot": 5, "fps": 30}]}
        det_rec = td / "det-preflight-record.json"
        det_rec.write_text(json.dumps(_spf.seal_record(det_body)))
        # The governed twin: same probes, created on/after
        # DETERMINISM_BLOCKING_FROM — its FAIL must block.
        det_body_gov = {"created": "2026-12-07T00:00:00+00:00",
                        "probes": [{"shot_id": "S1",
                                    "key_still": "S1__final.png",
                                    "frame_in_shot": 5,
                                    "fps": 30}]}
        det_rec_gov = td / "det-preflight-record-governed.json"
        det_rec_gov.write_text(
            json.dumps(_spf.seal_record(det_body_gov)))
        det_rec_bad = td / "det-preflight-record-tampered.json"
        tampered = json.loads(det_rec.read_text())
        tampered["created"] = "altered after the preflight ran"
        det_rec_bad.write_text(json.dumps(tampered))

        def det_join(name, stills_dir, record):
            project = make_project(td / f"det-{name}", frames=10)
            outdir = td / f"out-det-{name}"
            (outdir / "chunks").mkdir(parents=True)
            # v2.11, W1 (CE-B11-3): chunk produced by the
            # driver's own --chunk mode, as in join_run above.
            chunk_file = outdir / "chunks" / "SegA-000000-000009.mp4"
            r_chunk = run([str(DRIVER), "--project", str(project),
                           "--out", str(outdir), "--chunk",
                           "SegA:0-9", "--chunk-out",
                           str(chunk_file)],
                          env={**os.environ,
                               "TAL_RENDER_FAKE_MODE": "fresh",
                               "TAL_RENDER_FAKE_FRESH_MP4": str(fresh)})
            if r_chunk.returncode != 0:
                raise RuntimeError(
                    "fixture chunk production failed: "
                    + r_chunk.stdout + r_chunk.stderr)
            shotlist = td / f"det-{name}-shotlist.json"
            shotlist.write_text(json.dumps({"shots": []}))
            manifest = td / f"det-{name}-manifest.json"
            manifest.write_text(json.dumps({"shots": []}))
            outcomes_f = td / f"det-{name}-outcomes.json"
            outcomes_f.write_text(json.dumps([]))
            record_p = outdir / "run-record.json"
            # Q4 (B17-7): the join env carries the
            # chunk jobs' fake-render vars, as in
            # join_run above — the env is an input.
            env = {**os.environ,
                   "RPN_STUB_OUTCOMES": str(outcomes_f),
                   "RPN_STUB_EXIT": "0",
                   "TAL_RENDER_FAKE_MODE": "fresh",
                   "TAL_RENDER_FAKE_FRESH_MP4": str(fresh)}
            r = run([str(DRIVER), "--project", str(project),
                     "--out", str(outdir),
                     "--shotlist", str(shotlist),
                     "--manifest", str(manifest),
                     "--check-render", str(stub),
                     "--preflight-record", str(record),
                     "--stills-dir", str(stills_dir),
                     "--record", str(record_p)], env=env)
            rec = json.loads(record_p.read_text()) \
                if record_p.exists() else {}
            return r, outdir, rec.get("gate_outcomes", [])

        def det_outcome(outcomes, outcome):
            return [e for e in outcomes
                    if e.get("gate") == "determinism_check"
                    and e.get("check_id") == "spot-check"
                    and e.get("outcome") == outcome]

        r, outdir, outcomes = det_join("pass", det_stills, det_rec)
        expect("join determinism PASS: exit 0, PASS recorded",
               r.returncode == 0
               and len(det_outcome(outcomes, "PASS")) == 1,
               r.stdout + r.stderr + f" outcomes={outcomes}")

        r, outdir, outcomes = det_join("fail", bad_stills, det_rec)
        expect("join determinism FAIL (legacy-dated record): exit 0 "
               "(six-gate advisory), FAIL in gate_outcomes, "
               "segments kept",
               r.returncode == 0
               and len(det_outcome(outcomes, "FAIL")) == 1
               and (outdir / "SegA.mp4").exists()
               and "does not block the join" in r.stdout,
               r.stdout + r.stderr + f" outcomes={outcomes}")

        r, outdir, outcomes = det_join("blocked", det_stills,
                                       det_rec_bad)
        blocked = [e for e in outcomes
                   if e.get("gate") == "determinism_check"
                   and e.get("outcome") == "BLOCKED"]
        expect("join determinism BLOCKED (altered preflight "
               "record): exit 0 advisory, segments preserved",
               r.returncode == 0
               and len(blocked) == 1
               and (outdir / "SegA.mp4").exists(),
               r.stdout + r.stderr + f" outcomes={outcomes}")

        # ---- governed determinism (programme item (g)) -----
        r, outdir, outcomes = det_join("govpass", det_stills,
                                       det_rec_gov)
        gov_pass = det_outcome(outcomes, "PASS")
        expect("join determinism governed PASS: exit 0, PASS "
               "recorded with probes_compared=1",
               r.returncode == 0
               and len(gov_pass) == 1
               and gov_pass[0].get("probes_compared") == 1,
               r.stdout + r.stderr + f" outcomes={outcomes}")

        # Phase 2 item 4: check_render no longer waits on
        # determinism, but the record still reads in the
        # serial order — determinism's entries and phase
        # before check_render's — and item 7: every gate's
        # full output lands in out/logs/<gate>.log.
        _gates = [e.get("gate") for e in outcomes]
        _phases = [p.get("name") for p in json.loads(
            (outdir / "run-record.json").read_text()).get(
                "phases", [])]
        expect("join order: determinism recorded before "
               "check_render (gate_outcomes and phases), full "
               "gate logs written",
               "determinism_check" in _gates
               and "check_render" in _gates
               and max(i for i, g in enumerate(_gates)
                       if g == "determinism_check")
               < min(i for i, g in enumerate(_gates)
                     if g == "check_render")
               and _phases.index("gates:determinism_check")
               < _phases.index("gates:check_render")
               and (outdir / "logs" / "determinism_check.log")
               .is_file()
               and (outdir / "logs" / "check_render.log").is_file()
               and "determinism summary" in (
                   outdir / "logs" / "determinism_check.log")
               .read_text(),
               f"gates={_gates} phases={_phases}")

        r, outdir, outcomes = det_join("govfail", bad_stills,
                                       det_rec_gov)
        expect("join determinism governed FAIL: exit 0 "
               "(six-gate advisory), FAIL in gate_outcomes",
               r.returncode == 0
               and len(det_outcome(outcomes, "FAIL")) == 1
               and "does not block the join" in r.stdout,
               r.stdout + r.stderr + f" outcomes={outcomes}")

        r, outdir, outcomes = det_join(
            "govnostills", td / "no-such-stills-dir", det_rec_gov)
        expect("join determinism governed, stills "
               "unresolvable: exit 0 advisory, BLOCKED recorded",
               r.returncode == 0
               and len(det_outcome(outcomes, "BLOCKED")) == 1,
               r.stdout + r.stderr + f" outcomes={outcomes}")

    print()
    if fails:
        print(f"RENDER PIPELINE NEGATIVE TESTS: FAIL ({len(fails)})")
        for f in fails:
            print(" -", f)
        return 1
    print("RENDER PIPELINE NEGATIVE TESTS: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
