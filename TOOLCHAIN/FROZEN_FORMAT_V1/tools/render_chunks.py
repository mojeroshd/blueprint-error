#!/usr/bin/env python3
"""FROZEN FORMAT — chunked render driver (render-speed build, 2026-11-22).

One render entry for a vendored host project (a Remotion project
whose src/data.json carries the segments, prepped by the episode's
prep script). It replaces the per-chunk `remotion render` shell
loop the E6 renders were driven by, whose costs the audits named:
the webpack bundle (the staging) was recomputed on EVERY chunk
invocation, and the chunks ran one after another at a hard-coded
--concurrency=2 regardless of the machine.

What this driver does instead:

  * bundles the project ONCE (`remotion bundle`) and renders every
    chunk against that one bundle;
  * splits each segment composition into frame-range chunks and
    renders them through a pool of parallel render processes;
  * derives the parallelism from the machine: total frame workers
    ~= visible cores, split as JOBS processes x CONCURRENCY tabs
    (defaults: jobs = max(1, cores//2), concurrency = the rest of
    the budget; both overridable — the E6-proven setting on a
    4-core box, 2x2, is exactly what the defaults produce).
    Since the 2026-12-07 parity round the encode determinism
    pin (ENCODE_DETERMINISM at the pinned encode below) sits
    on top of this: every render worker pins itself to one
    CPU and renders run --concurrency=1, because the pinned
    VBV encode is bit-repeatable only at one encoder thread
    and Remotion offers no encoder-thread option — the
    affinity mask is the lever, proven end-to-end; under the
    pin the jobs default is one worker per CPU in the mask
    (2026-12-25), since each worker is a single-CPU tab;
  * joins each segment's chunks by ffmpeg stream-copy and proves
    the copy (v2.11, W1 — Batch 11): every chunk job verifies
    ITSELF (freshness, decoded frame count, dimensions, media
    contract) and writes a bound chunk-evidence record beside
    the chunk file; the join consumes that evidence — refusing
    to join on missing or mismatched evidence — and replaces
    its old whole-segment decoded-frame probe with global
    proofs only: packet identity against the chunks' packet
    hashes (keyframe packets exempted under the muxer's
    uniform parameter-set re-homing signature), seam frames
    decoded at the boundaries, gapless packet timeline,
    container/count/duration agreement. No post-join step
    re-decodes the film to re-derive what a chunk job proved;
  * with --audio-master, assembles the final film (segments in
    order + the audio master) by stream copy only — the join
    never encodes the audio master — and proves the master's
    identity in the final file by audio packet streamhash;
  * carries verified chunks forward by INPUT HASH (v2.11,
    W2 — Batch 12): every chunk's evidence record names the
    hash of its enumerated build-graph inputs (the segment's
    data slice, templates, fonts, limits, assets, encoder
    set); a chunk whose bound evidence verifies AND whose
    recorded input hash equals the current one is not
    re-rendered — its evidence is accepted by hash. Any
    mismatch (inputs changed, evidence missing or stale,
    chunk bytes altered) falls through to a fresh render;
  * with --clean-compare, runs the trimmed pre-publish
    comparison (W2): when due on its schedule (the first 3
    publishes after the round / after a cache-code change),
    one clean full build is compared against the incremental
    output frame for frame — a mismatch blocks and is
    recorded as a cache bug;
  * times EVERY phase of the invocation and records an
    attribution block in the run record: wall, attributed sum,
    and the unattributed remainder (the E10 join spent ~46% of
    its wall inside calls no phase timed; that shape is now
    impossible to leave silent);
  * never certifies a stale file (audit round 2, item 9): a chunk's
    destination is unlinked before its render starts, and the file
    probed afterwards must be the one that render produced (present,
    written no earlier than the render start); every frame-count
    probe failure — in a chunk or in the join — is a controlled
    FAIL with a message, never a raw traceback;
  * emits a check_render segments file for the joined segments;
  * runs the determinism spot-check (determinism_check.py) as
    part of the join whenever a preflight record is bound —
    the checker resolves the stills relocatably itself —
    recording its verdict in the run record; the verdict
    is advisory and never blocks the join (six-gate rule,
    2026-12-19: determinism is not core gate evidence);
  * runs the gate suite (check_render, final_gates) against the
    joined output, consuming check_render's machine-readable
    outcomes (--outcomes-out) when the checker writes them and
    its exit code as the fallback for older invocations. The
    join is DECOUPLED from any single gate line (shora
    synthesis decision 2): the joined segments and segments.json
    are written before the gates run, every non-PASS outcome is
    named in the run record's gate_outcomes (check id, section,
    outcome, in the six-state vocabulary PASS / FAIL /
    ADJUDICATED / NOT_APPLICABLE / BLOCKED / ERROR), and the
    driver's exit reflects only BLOCKED / ERROR or
    unadjudicated FAIL outcomes — one adjudicated ADVISORY
    line no longer withholds every segment (the E8 join
    failure mode); a core-section ADJUDICATED line blocks
    like FAIL (six-gate fix round 2);
  * writes a run record (JSON) with the wall clock of every phase —
    bundle, each chunk render, each join, the gates — merged with
    the bake phase bake_grade.py --record writes into the same
    file. Group F of the audit fixes timed the QC gates only; this
    is the render pipeline's own timing record.

Modes (the GitHub Actions workflow drives the same tool):
  (default)            bundle + all chunks + join + gates
  --plan               print the chunk plan JSON, render nothing
  --chunk SEG:A-B      bundle + render exactly that frame range of
                       SEG to --chunk-out FILE (one matrix job)
  (no join-only mode: every invocation renders or
   carries on verified evidence, then joins, then gates)
  --clean-compare      the W2 pre-publish comparison: if due on
                       its trimmed schedule, build clean into
                       --out/.clean-build and compare its frames
                       against the incremental --out segments

Usage:
  python3 tools/render_chunks.py --project DIR --out DIR \
      [--segments SegA,SegB] [--chunk-frames 900] [--jobs N] \
      [--concurrency N] [--record run-record.json] \
      [--shotlist F --manifest F] [--plan-frames N]
      [--preflight-record F] [--stills-dir D] [--check-render F]
      [--audio-master F]
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

TOOLS = Path(__file__).resolve().parent

sys.path.insert(0, str(TOOLS))
import deliverable_spec  # noqa: E402
import lean_contract  # noqa: E402  (lean release contract)
import seal_key  # noqa: E402

DEFAULT_SPEC_PATH = TOOLS.parent / "src" / "deliverable-spec.json"


def _evidence_spec(spec):
    """Resolve the deliverable spec governing the chunk
    media contract (v2.11 Batch 15 §H-2, H12): `spec` is a
    path, or None for the shipped sibling spec. Returns
    (media group, spec_sha256). Any load failure raises
    SystemExit — a contract that cannot be read cannot be
    asserted (the shared loader validates schema, version
    and finiteness), failing closed."""
    path = Path(spec).expanduser() if spec \
        else DEFAULT_SPEC_PATH
    try:
        # Batch 16 (Class R adjacency): the spec bytes
        # are read ONCE — the validated document and
        # the bound hash are the same bytes. Batch 17
        # (INV-2): the read lives in the ONE resolver,
        # deliverable_spec.resolve_spec.
        doc, _raw, spec_sha256 = \
            deliverable_spec.resolve_spec(path)
    except (OSError, ValueError) as exc:
        raise SystemExit(
            f"deliverable spec {path} cannot be loaded: "
            f"{exc} — the chunk media contract has no "
            f"readable home; failing closed")
    media = doc.get("media")
    if not isinstance(media, dict):
        raise SystemExit(
            f"deliverable spec {path} carries no media "
            f"group — the chunk media contract has no "
            f"home; failing closed")
    return media, spec_sha256


def _current_spec_sha256(spec):
    """The SHA-256 of the spec file currently in force
    (for the evidence binding check), or None when the
    file cannot be read."""
    path = Path(spec).expanduser() if spec \
        else DEFAULT_SPEC_PATH
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return None


def _write_run_record(record_path, record):
    """Write the shared run record: HMAC-signed, then the
    canonical bytes (v2.11 Batch 17, B17-1e; شورا Q1).

    Every write of this record goes through here (and
    bake_grade's append_phase, which signs the same way),
    so a record on disk always carries the signature of
    its last writer. seal_key.sign_record never raises on
    a keyless box — it writes unsigned with a loud warning,
    and the seal refuses unsigned records."""
    seal_key.sign_record(record)
    # K2a (W-11): the run record is hash-bound downstream —
    # write its canonical bytes, never a text stream.
    record_path.write_bytes(
        (json.dumps(record, indent=1) + "\n").encode("utf-8"))


def now_phase(record_path, phase):
    """Append/replace one phase in the shared run record (the same
    format bake_grade.py --record writes)."""
    if record_path is None:
        return
    record = {"phases": []}
    if record_path.exists():
        record = json.loads(record_path.read_text())
    record["phases"] = [p for p in record.get("phases", [])
                         if p.get("name") != phase["name"]]
    record["phases"].append(phase)
    _write_run_record(record_path, record)


def run(cmd, cwd=None, env=None):
    return subprocess.run(cmd, cwd=cwd, capture_output=True,
                          text=True, env=env)


def _proc_group_cpu_seconds(pgid):
    """CPU seconds (utime + stime) summed over every process
    in process group `pgid`, from /proc — None when /proc is
    unavailable or unreadable (the watchdog then judges on
    file growth alone)."""
    try:
        ticks = os.sysconf("SC_CLK_TCK")
        total = 0.0
        for name in os.listdir("/proc"):
            if not name.isdigit():
                continue
            try:
                raw = Path("/proc", name, "stat").read_bytes()
                rest = raw[raw.rindex(b")") + 2:].split()
                # rest[0]=state(3) rest[2]=pgrp(5)
                # rest[11]=utime(14) rest[12]=stime(15)
                if int(rest[2]) != pgid:
                    continue
                total += (int(rest[11]) + int(rest[12])) / ticks
            except (OSError, ValueError, IndexError):
                continue
        return total
    except (OSError, ValueError):
        return None


def run_render(cmd, dest, cwd=None, env=None):
    """run() for a chunk render, with the hung-chunk watchdog
    mechanised (programme item a; the standing rule from the
    E11 Gate 5 loss — an unbounded subprocess.run sat ~9 h on
    a dead worker): a render whose output file has not grown
    AND whose process group has burned < 2% of one core over
    the whole window TAL_RENDER_HANG_SECONDS (default 600)
    is HUNG, not slow — the group is killed and the driver
    fails loudly. The CPU test is a RATE over the whole
    no-growth window, so a busy worker on a loaded box
    (throttled to a fraction of a core) is never mistaken
    for a hung one (a hung worker's rate is ~0 by
    construction — it is blocked, not computing). A worker
    that is computing (CPU moving) or producing (file
    growing) is never killed, however long it takes.
    TAL_RENDER_HANG_SECONDS <= 0 disables the watchdog
    (plain run()); TAL_RENDER_WATCHDOG_POLL_SECONDS sets the
    poll interval (default 5)."""
    # Encode determinism (2026-12-07): the render this
    # spawns must inherit a one-CPU mask — see
    # ENCODE_DETERMINISM at the pinned encode.
    pin_render_thread()
    try:
        hang_s = float(os.environ.get(
            "TAL_RENDER_HANG_SECONDS", "600"))
    except ValueError:
        hang_s = 600.0
    if hang_s <= 0:
        return run(cmd, cwd=cwd, env=env)
    try:
        poll_s = float(os.environ.get(
            "TAL_RENDER_WATCHDOG_POLL_SECONDS", "5"))
    except ValueError:
        poll_s = 5.0
    poll_s = max(0.05, poll_s)
    dest = Path(dest)
    proc = subprocess.Popen(
        cmd, cwd=cwd, env=env, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, text=True,
        start_new_session=True)

    def _size():
        try:
            return dest.stat().st_size
        except OSError:
            return -1

    last_size = _size()
    last_change = time.monotonic()
    cpu_at_change = _proc_group_cpu_seconds(proc.pid)
    while proc.poll() is None:
        time.sleep(poll_s)
        size = _size()
        if size != last_size:
            last_size = size
            last_change = time.monotonic()
            cpu_at_change = _proc_group_cpu_seconds(proc.pid)
            continue
        if time.monotonic() - last_change >= hang_s:
            cpu_now = _proc_group_cpu_seconds(proc.pid)
            window = time.monotonic() - last_change
            cpu_delta = (cpu_now - cpu_at_change
                         if cpu_now is not None
                         and cpu_at_change is not None
                         else None)
            busy = cpu_delta is not None \
                and cpu_delta >= 0.02 * window
            if not busy:
                try:
                    os.killpg(proc.pid, 9)
                except OSError:
                    pass
                proc.wait()
                raise SystemExit(
                    f"render watchdog: {dest.name} produced "
                    f"no output growth and its process group "
                    f"burned "
                    f"{cpu_delta if cpu_delta is not None else 0:.2f}s "
                    f"CPU in {window:.0f}s (< 2% of one core) "
                    f"— the chunk worker is HUNG, not slow; "
                    f"killed the process group and failing "
                    f"loudly (programme item a; the E11 "
                    f"Gate 5 rule)")
    out, err = proc.communicate()
    return subprocess.CompletedProcess(cmd, proc.returncode,
                                       out, err)


# v2.11 Batch 17 (B17-7, شورا Q4): the renderer
# subprocess environment is CONSTRUCTED from an
# explicit allowlist — never inherited wholesale. The
# same constructed dict is (a) passed to the remotion
# bundle/render subprocesses and (b) fingerprinted into
# the input hash, so the environment the evidence binds
# is the environment the render actually ran under:
# an ambient NODE_OPTIONS / TZ / LANG / FONTCONFIG
# change steers the render, so it must steer the hash.
_RENDERER_ENV_KEYS = ("PATH", "HOME", "TMPDIR", "LANG",
                      "LC_ALL", "LC_CTYPE", "TZ",
                      "NODE_OPTIONS", "FONTCONFIG_PATH",
                      "FONTCONFIG_FILE")
_RENDERER_ENV_PREFIXES = ("REMOTION_", "TAL_RENDER_")


def renderer_env(source=None):
    """The constructed renderer environment: the
    allowlisted keys and the REMOTION_*/TAL_RENDER_*
    families, taken from `source` (default os.environ).
    Absent keys stay absent — the fingerprint records
    exactly what the renderer will see."""
    src = os.environ if source is None else source
    out = {}
    for k in _RENDERER_ENV_KEYS:
        if k in src:
            out[k] = str(src[k])
    for k, v in src.items():
        if k.startswith(_RENDERER_ENV_PREFIXES):
            out[k] = str(v)
    return dict(sorted(out.items()))


def _fingerprint_path_value(value, env):
    """Normalize a PATH value for the input fingerprint
    (v2.12 item 3 hardening, red-team A3): literal HOME
    and TMPDIR prefixes are machine-specific BY
    CONSTRUCTION — two honest runs by different users, or
    with different temp dirs, produced different input
    hashes for identical inputs and tools. Those prefixes
    become placeholders; the ORDER and identity of the
    remaining entries stay bound (the Actions setup-order
    guarantee is not weakened: python-before-node still
    hashes differently from node-before-python, because
    the toolcache entries keep their tool + version
    segments). What remains environment-bound, by design:
    the non-placeholder path entries themselves, the
    allowlisted locale/TZ/node-option values, and the
    tool versions bound separately below."""
    home = str(env.get("HOME") or "")
    tmpdir = str(env.get("TMPDIR") or "")
    out = []
    for entry in str(value).split(os.pathsep):
        e = entry
        if tmpdir and (e == tmpdir or e.startswith(tmpdir + "/")):
            e = "<TMPDIR>" + e[len(tmpdir):]
        elif home and (e == home or e.startswith(home + "/")):
            e = "<HOME>" + e[len(home):]
        elif e.startswith("/opt/hostedtoolcache/"):
            # <TOOLCACHE>/<Tool>/<version>/... — drop the
            # arch segment's machine spelling, keep tool
            # and version (they are real inputs).
            parts = e.split("/")
            if len(parts) >= 6:
                e = "<TOOLCACHE>/" + "/".join(
                    [parts[3], parts[4]] + parts[6:])
            else:
                e = "<TOOLCACHE>" + e[len("/opt/hostedtoolcache"):]
        out.append(e)
    return os.pathsep.join(out)


def _tool_versions(env):
    """The versions of the tools that actually steer a
    render (v2.12 item 3 hardening, red-team A1-2/A2):
    the PATH string alone never bound the BINARIES.
    Resolved through the constructed env's PATH and run
    for their first version line; a tool that cannot be
    found or run records "absent" — a later run that
    finds it hashes differently, failing closed."""
    versions = {"python": ".".join(str(v) for v in
                                   sys.version_info[:3])}
    search_path = str(env.get("PATH") or "")
    for tool, argv in (("node", ["--version"]),
                       ("ffmpeg", ["-version"])):
        exe = shutil.which(tool, path=search_path) \
            if search_path else shutil.which(tool)
        if exe is None:
            versions[tool] = "absent"
            continue
        try:
            r = subprocess.run([exe, *argv], capture_output=True,
                               text=True, timeout=10)
            line = (r.stdout or "").splitlines()
            versions[tool] = line[0].strip() if line else "absent"
        except (OSError, subprocess.SubprocessError):
            versions[tool] = "absent"
    return versions


def renderer_env_fingerprint(source=None):
    """The fingerprint form of the constructed renderer
    environment — what enumerate_inputs hashes. This is
    NOT the env any subprocess receives (that is
    renderer_env(), literal values intact); it is the
    env's identity for input-invalidation: HOME/TMPDIR
    literal values normalized away (machine-specific by
    construction), PATH normalized as above, plus the
    resolved tool versions (v2.12 item 3 hardening)."""
    env = renderer_env(source)
    fp = {}
    for k, v in env.items():
        if k == "HOME":
            fp[k] = "<HOME>"
        elif k == "TMPDIR":
            fp[k] = "<TMPDIR>"
        elif k == "PATH":
            fp[k] = _fingerprint_path_value(v, env)
        else:
            fp[k] = v
    fp["<tool_versions>"] = _tool_versions(env)
    # The runner image (ImageOS / ImageVersion) is NOT
    # bound here (post-mortem, smoke run 47101701608):
    # it is recorded in the join evidence (the timings
    # sidecar), never fingerprinted — GitHub's runner
    # pool is heterogeneous during image rollouts, so
    # two jobs in one run can sit on different image
    # builds; binding the image made 3 of 7 chunks
    # uncarryable by the join for a value that is not a
    # render input. The image stays VISIBLE, not bound.
    return dict(sorted(fp.items()))


# --- gate outcomes (post-E8 fix build; shora synthesis decision 2)
# The six-state outcome vocabulary. The join's exit reflects only
# BLOCKING outcomes; PASS / NOT_APPLICABLE are recorded and
# printed, never hidden, but never block the segments.
# Six-gate rule (2026-12-19, fix round 2): a check_render
# ADJUDICATED outcome in a CORE section blocks the join exactly
# like FAIL — an adjudication never discharges viewer-breaking
# (blank/black/empty-frame, legibility) evidence. Advisory-section
# outcomes of any kind stay recorded, never blocking.
OUTCOME_VOCABULARY = ("PASS", "FAIL", "ADJUDICATED",
                      "NOT_APPLICABLE", "BLOCKED", "ERROR",
                      "INCOMPLETE",
                      # Batch 16 (Class A, D2): a gate
                      # that deliberately did not run
                      # (subset join) records NOT_RUN —
                      # never a PASS, never blocking the
                      # mechanics invocation, and never
                      # sealable (the seal requires PASS).
                      "NOT_RUN",
                      # v2.12 item 6 (remainder): the
                      # named-FAIL adjudication outcome,
                      # spelled as the synthesis names it.
                      # Only adjudicate_run_record.py may
                      # write it (normalize_outcome
                      # uppercases checker strings, so a
                      # checker can never mint it); the
                      # seal validates the bound release
                      # field by field.
                      "released_by_ruling")
BLOCKING_OUTCOMES = {"FAIL", "BLOCKED", "ERROR", "INCOMPLETE"}
# check_render core sections (six gates, fix round 2):
# B pixel probe, C black screen, F credit legibility,
# G DocPage content floor, H centre-content backstop,
# I mapshot route registration, J single-line text,
# K mech proofs (I/K promoted round 3; D stays
# subordinate). Keep in step with check_render
# CORE_SECTIONS and lean_contract CORE_IDS.
CHECK_RENDER_CORE_SECTIONS = ("B", "C", "F", "G", "H", "I", "J", "K")


# K mech_region/progression are advisory in every
# blocking path (owner 2026-12-20); magnitude/label
# stay core. Mirrors check_render.ADVISORY_CHECK_SUFFIXES
# and episode_state's sibling filter.
CHECK_RENDER_ADVISORY_SUFFIXES = (":mech_region",
                                  ":mech_progression")


def check_render_blocking_entries(entries):
    """The check_render outcome entries that block the
    join: a BLOCKING outcome in a core section (unknown
    section fails closed), plus a core-section
    ADJUDICATED outcome, which blocks like FAIL.
    Advisory-section entries and the advisory K legs
    (mech_region/progression) never block."""
    def _advisory(e):
        cid = e.get("check_id")
        return isinstance(cid, str) and cid.endswith(
            CHECK_RENDER_ADVISORY_SUFFIXES)
    return [e for e in entries
            if not _advisory(e)
            and ((e["outcome"] in BLOCKING_OUTCOMES
                  and (e.get("section")
                       in CHECK_RENDER_CORE_SECTIONS
                       or not e.get("section")))
                 or (e["outcome"] == "ADJUDICATED"
                     and e.get("section")
                     in CHECK_RENDER_CORE_SECTIONS))]
def blocking_join_entries(entries):
    """Join-proof / assembly entries that block the
    invocation (round 3 #13/#14): packet-identity and
    frame-identity join failures and assembly failures
    are render-integrity core evidence — a FAIL (or any
    blocking outcome) increments fails, never advisory
    only."""
    return [e for e in entries
            if e.get("outcome") in BLOCKING_OUTCOMES]


_OUTCOME_ALIASES = {"OK": "PASS", "PASSED": "PASS", "FAILED": "FAIL",
                    "NA": "NOT_APPLICABLE", "N/A": "NOT_APPLICABLE",
                    "NOT APPLICABLE": "NOT_APPLICABLE"}


def normalize_outcome(raw):
    """One outcome string -> the six-state vocabulary. An
    unrecognised or empty outcome is a checker-side reporting
    malfunction, so it normalizes to ERROR, never to a content
    FAIL and never to PASS."""
    o = str(raw or "").strip().upper()
    o = _OUTCOME_ALIASES.get(o, o)
    return o if o in OUTCOME_VOCABULARY else "ERROR"


def record_gate_outcomes(record_path, entries):
    """Merge gate outcome entries into the run record's top-level
    gate_outcomes list, keyed by (gate, check_id) so a re-run
    replaces its own lines instead of duplicating them. The
    phases list (bake_grade.py / now_phase) is left untouched."""
    if record_path is None or not entries:
        return
    record = {"phases": []}
    if record_path.exists():
        record = json.loads(record_path.read_text())
    keys = {(e.get("gate"), e.get("check_id")) for e in entries}
    kept = [e for e in record.get("gate_outcomes", [])
            if (e.get("gate"), e.get("check_id")) not in keys]
    record["gate_outcomes"] = kept + entries
    _write_run_record(record_path, record)


def report_outcomes(entries):
    """Name every non-PASS outcome loudly, in plain sight."""
    for e in entries:
        if e["outcome"] != "PASS":
            print(f"GATE OUTCOME {e['gate']} "
                  f"[{e.get('section') or '-'}] {e['check_id']}: "
                  f"{e['outcome']}"
                  + (f" — {e['detail']}" if e.get("detail") else ""))


_GATE_FAIL_LINE = re.compile(
    r"\b(FAIL|FAILED|ERROR|BLOCKED|INCOMPLETE|TIMEOUT|"
    r"ADJUDICATED)\b")


def emit_gate_output(out, gate, r):
    """A gate subprocess's output, never truncated (Phase 2
    item 7, 2026-12-26 — the join used to print only the
    last 1,500 characters, which cut the very lines that
    named a failure). The full stdout + stderr is written
    to out/logs/<gate>.log and printed whole; when the
    gate exited non-zero or printed failing check lines,
    those lines are printed again in full under one
    ::error:: summary naming the log. Reporting only: no
    verdict is read from here."""
    stdout = r.stdout or ""
    stderr = r.stderr or ""
    log_path = Path(out) / "logs" / f"{gate}.log"
    try:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        log_path.write_text(
            f"# {gate}: exit {r.returncode}\n" + stdout
            + ("\n# --- stderr ---\n" + stderr if stderr else ""),
            encoding="utf-8")
    except OSError as exc:
        print(f"{gate}: could not write {log_path}: {exc}")
    if stdout:
        print(stdout, end="" if stdout.endswith("\n") else "\n")
    if stderr:
        print(stderr, end="" if stderr.endswith("\n") else "\n")
    failing = [ln for ln in (stdout + "\n" + stderr).splitlines()
               if _GATE_FAIL_LINE.search(ln)]
    if r.returncode != 0 or failing:
        print(f"::error::{gate}: exit {r.returncode}, "
              f"{len(failing)} failing line(s); full log at "
              f"{log_path}")
        for ln in failing:
            print(f"{gate} failing line: {ln.rstrip()}")


def print_full_output(label, r, stdout=True):
    """A failed subprocess's output printed WHOLE under a
    ::error:: line (Phase 2A, 2026-12-26 — the driver used
    to print only the last 1,500-2,000 characters, which
    cut the lines that named the failure: run 51809638887
    lost webpack's "Module not found" header this way).
    Reporting only: no verdict is read from here."""
    out_s = (r.stdout or "") if stdout else ""
    err_s = r.stderr or ""
    print(f"::error::{label}: exit {r.returncode} — full output follows")
    if out_s:
        print(out_s, end="" if out_s.endswith("\n") else "\n")
    if err_s:
        print(err_s, end="" if err_s.endswith("\n") else "\n")


def parse_outcomes(data):
    """Tolerant reader for check_render's --outcomes-out JSON:
    a bare list of outcome objects, or an object carrying the
    list under outcomes / checks / lines / results. Each entry
    names its check (check_id / check / id), its section and its
    outcome (outcome / status / result).

    The producer's own shape (check_render post-E8 fix build) is
    a summary object: {overall, exit_code, sections{A..I:
    {outcome, fail, adjudicated}}, adjudicated[{check_id, line,
    register_id, reason}], failures[{check_id, line}], notes[]}.
    It expands to one entry per failure (FAIL), per
    adjudicated line (ADJUDICATED) and per incomplete line
    (INCOMPLETE — the v2.12 UNDETERMINED channel), plus one entry per section
    whose outcome is BLOCKED or ERROR without a failure line
    (a missing segment video, a checker malfunction) so the
    join's blocking logic sees exactly what the checker
    decided — no more, no less."""
    if isinstance(data, dict) and isinstance(data.get("sections"), dict) \
            and (isinstance(data.get("failures"), list)
                 or isinstance(data.get("adjudicated"), list)):
        entries = []
        for item in data.get("failures") or []:
            if isinstance(item, dict):
                entries.append(_outcome_entry(item, "FAIL", len(entries)))
        for item in data.get("adjudicated") or []:
            if isinstance(item, dict):
                entries.append(_outcome_entry(
                    item, "ADJUDICATED", len(entries)))
        # v2.12 item 6 (remainder): the UNDETERMINED
        # channel — checks that ran but could not be
        # measured (the highlight oracle without a
        # band-off reference) expand to INCOMPLETE
        # entries: blocking at the seal, never a FAIL
        # (no defect was found) and never silence.
        for item in data.get("incomplete") or []:
            if isinstance(item, dict):
                entries.append(_outcome_entry(
                    item, "INCOMPLETE", len(entries)))
        for section, sec in data["sections"].items():
            if not isinstance(sec, dict):
                continue
            outcome = normalize_outcome(sec.get("outcome"))
            if outcome in ("BLOCKED", "ERROR") and not any(
                    e["section"] == str(section)
                    and e["outcome"] == outcome for e in entries):
                entries.append({
                    "gate": "check_render",
                    "check_id": f"{section}:run",
                    "section": str(section), "outcome": outcome,
                    "detail": "section outcome reported by "
                              "check_render (see its output)"})
        if normalize_outcome(data.get("overall")) == "ERROR" \
                and not any(e["outcome"] == "ERROR" for e in entries):
            entries.append({
                "gate": "check_render", "check_id": "run",
                "section": "", "outcome": "ERROR",
                "detail": str(data.get("error")
                              or "check_render reported ERROR")})
        return entries
    if isinstance(data, dict):
        for key in ("outcomes", "checks", "lines", "results"):
            if isinstance(data.get(key), list):
                data = data[key]
                break
        else:
            data = [data] if data else []
    entries = []
    if not isinstance(data, list):
        return entries
    for i, item in enumerate(data):
        if not isinstance(item, dict):
            continue
        entries.append(_outcome_entry(item, None, i))
    return entries


def _outcome_entry(item, default_outcome, i):
    check_id = str(item.get("check_id") or item.get("check")
                   or item.get("id") or f"line-{i + 1}")
    section = str(item.get("section") or "")
    if not section and ":" in check_id:
        # The producer's check_id is <section>:<shot>:<metric>.
        section = check_id.split(":", 1)[0]
    detail = str(item.get("detail") or item.get("message")
                 or item.get("line") or "")
    if item.get("register_id"):
        detail = (detail + f" (register: {item['register_id']})").strip()
    return {
        "gate": "check_render",
        "check_id": check_id,
        "section": section,
        "outcome": normalize_outcome(item.get("outcome")
                                     or item.get("status")
                                     or item.get("result")
                                     or default_outcome),
        "detail": detail,
    }


class OutcomesUnreadable(Exception):
    """The outcomes file EXISTS but cannot be read or parsed
    (v2.11, Class M1, F-46) — distinct from absent, which is
    the older-checker shape and keeps the exit-code fallback."""


def load_outcomes_file(path):
    """Parsed outcome entries from a checker's outcomes file,
    or None when the file is absent (the caller then falls
    back to the checker's exit code). A file that is present
    but unreadable raises OutcomesUnreadable: at v2.10 the
    two were conflated, so a corrupted outcomes file silently
    downgraded the gate's evidence to an exit code."""
    if not Path(path).exists():
        return None
    try:
        return parse_outcomes(json.loads(path.read_text()))
    except (OSError, ValueError) as exc:
        raise OutcomesUnreadable(
            f"{path}: {exc}") from exc


def record_self_hash(record):
    """SHA-256 of a preflight record minus its record_sha256
    field, in the codebase's _seal pattern (canonical encoding:
    JSON, sorted keys, indent 2, trailing newline) — the same
    computation package_render_inputs.py verifies with."""
    import hashlib
    body = {k: v for k, v in record.items() if k != "record_sha256"}
    enc = (json.dumps(body, sort_keys=True, ensure_ascii=False,
                      indent=2, allow_nan=False) + "\n").encode()
    return hashlib.sha256(enc).hexdigest()


# Era deletion family 4: the determinism spot-check is
# BLOCKING for every preflight record (closed packets are
# hash-only and never re-judged).


def preflight_verdict_problems(record):
    """The FAIL verdicts a preflight record declares about
    itself: a layer reporting FAIL, a window-gate section
    reporting pass=false, or a receipt whose exit_status is
    not 'complete'. The identity bindings (shotlist /
    manifest / data hashes, self-hash) never read these —
    a record carrying any of them must not feed a render
    (v2.11 Batch 17, B17-1; Hark seed r3v). Lean release
    contract (2026-12-06): a FAIL on validator,
    face_overlap or zoom_framing standing under a
    validated advisory marking (lean_contract.
    excused_layers — contract id, non-empty findings,
    the focal stamp on validator findings, findings
    covering the record's own sections) is an advisory
    finding, not a problem: the seal reads it the same
    way, so the render path and the seal can no longer
    disagree about the same record. A BLOCKING-layer
    FAIL, an unmarked FAIL, or a marking whose findings
    do not cover the record still refuses the render;
    window gates and the receipt keep their full force."""
    problems = []
    # WS4: the join accepts the WS3 producer shape
    # (check_verdicts) and validates it — count equality,
    # no conflicts — instead of ignoring or refusing the
    # new field (verdict 5 A5).
    problems.extend(
        lean_contract.producer_verdict_problems(record))
    excused = lean_contract.excused_layers(record)
    # Six-gate rule: only core layers block here;
    # advisory layer/window FAILs are recorded in the
    # record and reported, never a render refusal.
    _core_layers = {"word_sync", "geometry",
                    "chart_plate_margin", "face_overlap",
                    "zoom_framing", "window_gates"}
    layers = record.get("layers")
    if isinstance(layers, dict):
        for name, verdict in layers.items():
            if name in _core_layers and verdict in (
                    "FAIL", "INCOMPLETE") \
                    and name not in excused:
                problems.append(
                    f"core layer {name} reports {verdict}")
    receipt = record.get("receipt")
    if isinstance(receipt, dict):
        status = receipt.get("exit_status")
        if status is not None and status != "complete":
            problems.append(
                f"receipt exit_status is {status!r}, "
                "not 'complete'")
    return problems


def clear_stale(dest):
    """Unlink a pre-existing destination file, so the probe after a
    render can only ever see the file that render produced. Returns
    True when a stale file was removed."""
    if dest.is_symlink() or dest.exists():
        dest.unlink()
        return True
    return False


def probe_frames(dest):
    """Decoded frame count of dest, or None when ffprobe fails or
    its output is unusable — callers turn None into a controlled
    FAIL instead of crashing on int('') ."""
    try:
        probe = run(["ffprobe", "-v", "error", "-count_frames",
                     "-select_streams", "v:0", "-show_entries",
                     "stream=nb_read_frames", "-of", "csv=p=0",
                     str(dest)])
    except OSError:
        return None
    out = probe.stdout.strip()
    return int(out) if out.isdigit() else None


def probe_dims(dest):
    """(width, height) of dest's video stream, or None when ffprobe
    fails or its output is unusable (root-fix build, 2026-11-23)."""
    try:
        probe = run(["ffprobe", "-v", "error", "-select_streams", "v:0",
                     "-show_entries", "stream=width,height",
                     "-of", "csv=p=0", str(dest)])
    except OSError:
        return None
    parts = probe.stdout.strip().split(",")
    if len(parts) == 2 and all(p.isdigit() for p in parts):
        return int(parts[0]), int(parts[1])
    return None


def probe_stream(dest):
    """The video-stream record of dest (codec, profile, pix_fmt,
    colour tags, rates, time base) as a dict, or None when
    ffprobe fails or its output is unusable. avg_frame_rate is
    normalised to the reduced fraction (ffprobe reports a CFR
    30 fps stream as 675/23 in some muxes; the media contract
    is about the rate, not its spelling)."""
    from fractions import Fraction
    try:
        probe = run(["ffprobe", "-v", "error", "-select_streams",
                     "v:0", "-show_entries",
                     "stream=codec_name,profile,level,width,height,"
                     "sample_aspect_ratio,pix_fmt,"
                     "color_primaries,color_transfer,color_space,"
                     "avg_frame_rate,time_base",
                     "-of", "json", str(dest)])
        streams = json.loads(probe.stdout).get("streams") or []
    except (OSError, ValueError):
        return None
    if not streams:
        return None
    stream = dict(streams[0])
    try:
        rate = Fraction(stream.get("avg_frame_rate") or "")
        stream["avg_frame_rate"] = \
            f"{rate.numerator}/{rate.denominator}"
    except (ValueError, ZeroDivisionError):
        pass
    return stream


def _framemd5_lines(dest, bsf=None):
    """Raw framemd5 lines of dest's video stream copy, in
    PACKET STORAGE (dts) order — the order ffmpeg emits
    them — or None when ffmpeg fails."""
    cmd = ["ffmpeg", "-v", "error", "-i", str(dest),
           "-map", "0:v", "-c", "copy"]
    if bsf:
        cmd += ["-bsf:v", bsf]
    cmd += ["-f", "framemd5", "-"]
    try:
        r = run(cmd)
    except OSError:
        return None
    if r.returncode != 0:
        return None
    return [line for line in r.stdout.splitlines()
            if line and not line.startswith("#")]


_UNPROBED = object()


def packet_table(dest):
    """Every video packet of dest as {pts, size, flags,
    duration} (ffprobe's strings) in STORAGE order, from ONE
    ffprobe call, or None when ffprobe fails. Phase 2
    (2026-12-26): the join proof used to probe each file
    three times (packet=pts for the hash ordering,
    pts,size,flags for the layout, pts,duration for the
    timeline); each derived view below reads this one table
    and applies exactly its old validity rule."""
    try:
        probe = run(["ffprobe", "-v", "error", "-select_streams",
                     "v:0", "-show_entries",
                     "packet=pts,size,flags,duration",
                     "-of", "json", str(dest)])
        packets = json.loads(probe.stdout).get("packets")
    except (OSError, ValueError, TypeError):
        return None
    if not isinstance(packets, list):
        return [] if packets is None else None
    return packets


def _pts_order(dest, table=_UNPROBED):
    """Packet pts values in storage order, or None."""
    try:
        packets = packet_table(dest) if table is _UNPROBED \
            else table
        if not packets or any("pts" not in p for p in packets):
            return None
        return [int(p["pts"]) for p in packets]
    except (ValueError, TypeError):
        return None


def packet_hashes(dest, table=_UNPROBED):
    """The per-packet MD5 list of dest's video stream
    (framemd5 over a stream copy — packet bytes only, no
    decode), in PRESENTATION order (sorted by pts), or
    None when ffmpeg/ffprobe fails.

    v2.11 Batch 15 (§H, F3): framemd5 emits packets in
    storage (dts) order while packet_layout sorts by
    pts — zipping the two used to pair a hash with
    another packet's size/flags wherever B-frame
    reorder separated them. The hashes are reordered
    into pts order here so every consumer (chunk
    evidence, the join proof) indexes ONE packet per
    position."""
    lines = _framemd5_lines(dest)
    pts = _pts_order(dest, table)
    if lines is None or pts is None or len(lines) != len(pts):
        return None
    hashes = [line.rsplit(",", 1)[-1].strip() for line in lines]
    return [h for _pt, h in sorted(zip(pts, hashes))]


def packet_hashes_normalised(dest, table=_UNPROBED):
    """packet_hashes over a stream copy whose SPS/PPS
    NAL units (types 7, 8) are stripped by the
    filter_units bitstream filter — the parameter sets
    are exactly what the mp4 muxer re-homes into
    keyframe packets at a join (PM-B11-1), so the
    honest join's keyframes hash EQUAL under this
    normalisation while any payload byte elsewhere in
    the packet still changes the hash (v2.11 Batch 15,
    §H F3). None when ffmpeg fails (the caller fails
    closed — the size-delta exemption is retired)."""
    lines = _framemd5_lines(
        dest, bsf="filter_units=remove_types=7|8")
    pts = _pts_order(dest, table)
    if lines is None or pts is None or len(lines) != len(pts):
        return None
    hashes = [line.rsplit(",", 1)[-1].strip() for line in lines]
    return [h for _pt, h in sorted(zip(pts, hashes))]


def parameter_sets(dest):
    """The set of SPS/PPS NAL payload digests a file's
    video stream carries (Annex-B dump, NAL types 7
    and 8), or None on failure. Batch 16 (Class A,
    verify-c): the join's keyframe proof hashes
    packets with the parameter sets STRIPPED
    (packet_hashes_normalised), so the sets themselves
    were the one thing no proof bound — swapping the
    SPS (different dimensions/profile in the sets,
    payload untouched) passed every leg. The sets are
    bound here as order-free SETS per file: the muxer
    may re-home and repeat them, it may not change
    their content."""
    try:
        r = subprocess.run(
            ["ffmpeg", "-v", "error", "-i", str(dest),
             "-map", "0:v", "-c", "copy", "-bsf:v",
             "h264_mp4toannexb", "-f", "h264", "-"],
            capture_output=True)
        if r.returncode != 0 or not r.stdout:
            return None
        data = r.stdout
    except OSError:
        return None
    return _parameter_set_digests(data)


def _next_start_code(data, pos):
    """(position, header length) of the first Annex-B start
    code at or after `pos` — 00 00 00 01 (4) or 00 00 01
    (3) — or None. The byte-scan this replaces (Phase 2)
    tested a 4-byte code before a 3-byte one at every
    position, so the first match is the first 00 00 01 at
    q, widened to the 4-byte code at q-1 when that byte
    is a zero still at or after `pos` (any earlier match
    would contain an earlier 00 00 01). bytes.find runs in
    C; the result is identical."""
    q = data.find(b"\x00\x00\x01", pos)
    if q < 0:
        return None
    if q - 1 >= pos and data[q - 1] == 0:
        return q - 1, 4
    return q, 3


def _parameter_set_digests(data):
    """The SPS/PPS (NAL types 7, 8) payload digest set of
    an Annex-B byte stream. Phase 2 (2026-12-26): the
    per-byte Python loop is replaced by bytes.find over
    the same start-code grammar — every NAL boundary, and
    so every digest, is exactly the old loop's (pinned by
    the parity test in gate5_speed_tests.py, which keeps
    the old loop as its reference)."""
    out = set()
    n = len(data)
    sc = _next_start_code(data, 0)
    while sc is not None:
        start = sc[0] + sc[1]
        nxt = _next_start_code(data, start)
        j = nxt[0] if nxt is not None else n
        nal = data[start:j]
        if nal and (nal[0] & 0x1F) in (7, 8):
            out.add(hashlib.sha256(nal).hexdigest())
        sc = nxt
    return out


def packet_layout(dest, table=_UNPROBED):
    """(size, is_keyframe) for every video packet of dest, in
    presentation order (sorted by pts), or None when ffprobe
    fails. Metadata only — no decode."""
    try:
        packets = packet_table(dest) if table is _UNPROBED \
            else table
        if not packets or any("pts" not in p for p in packets):
            return None
        packets = sorted(packets, key=lambda p: int(p["pts"]))
        layout = [(int(p["size"]), "K" in (p.get("flags") or ""))
                  for p in packets]
    except (ValueError, TypeError):
        return None
    return layout or None


def packet_timeline(dest, table=_UNPROBED):
    """(pts, duration) for every video packet of dest, in
    presentation order (sorted by pts), or None when ffprobe
    fails or a packet carries no pts."""
    try:
        packets = packet_table(dest) if table is _UNPROBED \
            else table
        if not packets or any("pts" not in p for p in packets):
            return None
        timeline = sorted((int(p["pts"]), int(p.get("duration") or 0))
                          for p in packets)
    except (ValueError, TypeError):
        return None
    return timeline or None


def _framemd5_decoded(dest, input_args=(), output_args=()):
    """Decoded framemd5 hashes of dest, or None on failure.
    Seeks (-ss / -sseof) are INPUT options (before -i, fast
    keyframe seek); the frame limit is an OUTPUT option —
    placed before -i it is silently ignored by this ffmpeg
    (PM-B11-2)."""
    try:
        r = run(["ffmpeg", "-v", "error", *input_args, "-i",
                 str(dest), "-map", "0:v", *output_args,
                 "-f", "framemd5", "-"])
    except OSError:
        return None
    if r.returncode != 0:
        return None
    return [line.rsplit(",", 1)[-1].strip()
            for line in r.stdout.splitlines()
            if line and not line.startswith("#")]


def head_frame_hashes(dest, count):
    """Decoded hashes of dest's first `count` frames."""
    hashes = _framemd5_decoded(
        dest, output_args=["-frames:v", str(count)])
    return hashes if hashes is not None and len(hashes) >= count \
        else None


def tail_frame_hashes(dest, count):
    """Decoded hashes of dest's last `count` frames (seek from
    the end; the decode runs to EOF, so the tail is exact
    regardless of seek granularity)."""
    hashes = _framemd5_decoded(dest, input_args=["-sseof", "-2"])
    return hashes[-count:] if hashes is not None \
        and len(hashes) >= count else None


def window_frame_hashes(dest, start_frame, count, fps):
    """Decoded hashes of frames [start_frame, start_frame+count)
    of dest, by an accurate input seek to just before the
    window (input -ss with decode is frame-accurate on these
    files; probe-verified, Batch 11 §1.5)."""
    ss = max(0.0, (start_frame - 1) / fps)
    hashes = _framemd5_decoded(
        dest, input_args=["-ss", f"{ss:.6f}"],
        output_args=["-frames:v", str(count + 1)])
    if hashes is None or len(hashes) < count + 1:
        return None
    return hashes[1:]


def audio_streamhash(dest):
    """Packet streamhash (MD5) of dest's audio stream under a
    stream copy, or None on failure — the master-identity
    proof's one value: a re-encode changes it, a copy does
    not."""
    try:
        r = run(["ffmpeg", "-v", "error", "-i", str(dest),
                 "-map", "0:a", "-c", "copy", "-f", "streamhash",
                 "-hash", "md5", "-"])
    except OSError:
        return None
    if r.returncode != 0 or "MD5=" not in r.stdout:
        return None
    return r.stdout.strip().split("MD5=")[-1].strip()


_SHA256_MEMO = {}
_SHA256_MEMO_LOCK = threading.Lock()


def sha256_file(path):
    """sha256 of a file's bytes, memoized per file state
    (perf 2026-12-25: a chunk was re-hashed at evidence
    write, evidence check, the join and the record). The
    key is the file's identity AND every stat field a
    write moves — device, inode, size, mtime_ns and
    ctime_ns (ctime cannot be set back by utime, so a
    rewrite that restores mtime still misses) — so any
    change to the file re-hashes. A file changed within
    the last 2 s is never memoized: filesystem timestamps
    are coarse (a same-size in-place rewrite inside one
    clock tick keeps every stat field), so only settled
    files are cached."""
    try:
        st = os.stat(path)
        settled = max(st.st_mtime_ns, st.st_ctime_ns) \
            < time.time_ns() - 2_000_000_000
        key = (os.path.realpath(path), st.st_dev, st.st_ino,
               st.st_size, st.st_mtime_ns, st.st_ctime_ns) \
            if settled else None
    except OSError:
        key = None
    if key is not None:
        with _SHA256_MEMO_LOCK:
            hit = _SHA256_MEMO.get(key)
        if hit is not None:
            return hit
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    digest = h.hexdigest()
    if key is not None:
        with _SHA256_MEMO_LOCK:
            _SHA256_MEMO[key] = digest
    return digest


# --- encode floor (v2.12 item 6 remainder) -------------------
# The deliverable spec's whole-file average-bitrate floor
# (media.video_bitrate_floor_kbps, 8,000) is judged by
# final_gates on the JOINED film. An ABR target cannot
# guarantee it: on low-complexity content (a dark, near-
# static passage) x264 has nothing to spend bits on and
# lands far under target — measured on a black 1080p
# fixture: 19 kbps against a 9M target — and a few such
# chunks dragged E12's joined average to 7,901 kbps, a
# genuine final_gates FAIL that no ruling could release.
# The guarantee therefore lives here, in the driver (the
# synthesis is explicit: never in the hash-gated spec or
# limits): after the render-or-carry pass and before the
# join, every chunk is MEASURED with final_gates' own
# method (video packet bytes over stream duration); a
# segment with any chunk under the floor is re-encoded
# WHOLE — every chunk of the segment, so the segment's
# chunks keep ONE parameter-set tuple and the join's
# chunk-contract proof still holds — with a minimum-rate
# encode (x264 HRD filler: nal-hrd=cbr + filler at a
# constant rate), re-measured after each attempt with an
# escalating rate, and the driver fails closed if the
# floor still does not hold. A segment already at/above
# the floor is never touched (its bytes stay the
# renderer's own).

FLOOR_REENCODE_TARGETS_KBPS = (10000, 12000, 14000)


def measure_video_bytes_seconds(dest):
    """(sum of video packet bytes, video stream duration in
    seconds) of a file — the two terms final_gates divides
    for the deliverable's average bitrate — or None when
    the file cannot be probed (callers fail closed)."""
    dest = Path(dest)
    pk = run(["ffprobe", "-v", "error", "-select_streams",
              "v:0", "-show_entries", "packet=size",
              "-of", "csv=p=0", str(dest)])
    st = run(["ffprobe", "-v", "error", "-select_streams",
              "v:0", "-show_entries", "stream=duration",
              "-of", "csv=p=0", str(dest)])
    if pk.returncode != 0 or st.returncode != 0:
        return None
    try:
        total = sum(int(x) for x in pk.stdout.split()
                    if x.strip().isdigit())
        vdur = float(st.stdout.strip().splitlines()[0])
    except (ValueError, IndexError):
        return None
    if vdur <= 0:
        return None
    return total, vdur


def measure_avg_video_bitrate_kbps(dest):
    """A file's average video bitrate in kbps, measured
    exactly as final_gates measures the deliverable
    (sum of video packet sizes over the video stream's
    duration). None when the file cannot be probed —
    callers fail closed on None."""
    m = measure_video_bytes_seconds(dest)
    if m is None:
        return None
    total, vdur = m
    return total * 8 / vdur / 1000.0


def segment_weighted_kbps(measures, frames, fps):
    """The segment-level average a joined segment carries:
    the chunks' summed video bytes over their summed
    duration — the same packet-bytes-over-duration
    quantity final_gates judges on the film, at segment
    scope. Phase 2 (2026-12-26). The duration term is the
    LARGER of the chunks' summed stream durations and the
    segment's plan duration (frames / fps), so the
    estimate can only err LOW (towards a re-encode),
    never high. Because the film is the duration-weighted
    mean of its segments, every segment at or above the
    floor puts the film at or above it."""
    total_bytes = sum(b for b, _d in measures)
    total_s = max(sum(d for _b, d in measures),
                  frames / float(fps))
    if total_s <= 0:
        return None
    return total_bytes * 8 / total_s / 1000.0


def filler_reencode_command(src, dest, target_kbps, fps,
                            bufsize_kbps):
    """The minimum-rate re-encode: libx264 at a constant
    rate with HRD filler NAL units, so even a black frame
    consumes the rate (the broadcast stuffing mechanism —
    the decoder skips filler; the pictures are the source
    chunk's own, re-encoded at a rate far above their
    complexity). The pinned contract trio (yuv420p,
    bt709, preset medium) matches the render pin, so a
    floored chunk's measured contract fields stay the
    segment's own.

    The VBV buffer is part of the mechanism, not a detail:
    x264's filler can only stuff bits as the HRD buffer
    drains, so over a chunk shorter than the buffer's own
    duration the measured average plateaus far under the
    target (measured: a 10-frame chunk at a 10M target
    with a 2 s buffer reaches only ~4.0M; with the buffer
    at the chunk's own duration it reaches ~9.0M; at two
    frames' worth, ~9.8M). The caller therefore sizes the
    buffer from the shortest sub-floor chunk of the
    segment (see enforce_encode_floor) — one uniform
    profile per segment, because the join's contract
    requires identical parameter sets across a segment's
    chunks and the buffer size is written into the SPS."""
    rate = f"{int(target_kbps)}k"
    return ["ffmpeg", "-y", "-v", "error", "-i", str(src),
            "-map", "0:v:0", "-c:v", "libx264",
            # One thread, pinned: a multithreaded x264
            # encode is NOT bit-deterministic across runs
            # on a shared-quota host (measured: the same
            # chunk re-encoded twice hashed differently,
            # which fails the W2 clean comparison's
            # frame-for-frame equality between the
            # incremental and clean builds). The floor
            # pass runs only on sub-floor segments —
            # by construction the simplest content in
            # the film — so the single thread costs
            # little and buys exact reproducibility.
            "-threads", "1",
            "-preset", ENCODE_X264_PRESET,
            "-pix_fmt", ENCODE_PIXEL_FORMAT,
            "-b:v", rate, "-minrate", rate, "-maxrate", rate,
            "-bufsize", f"{int(bufsize_kbps)}k",
            # The colour trio rides as x264 params as well
            # as the ffmpeg flags: on ffmpeg 8.x the flags
            # alone do not reach the SPS VUI (measured —
            # the re-encoded chunk probed "unknown" and
            # the chunk evidence refused it), while the
            # params land in the VUI the contract probes.
            "-x264-params", "nal-hrd=cbr:filler=1:"
                            "colorprim=bt709:transfer=bt709:"
                            "colormatrix=bt709",
            "-color_primaries", "bt709", "-color_trc", "bt709",
            "-colorspace", "bt709",
            # The track timescale is pinned to the native
            # chunk timescale (1/90000 — the render's own
            # mp4 timescale, probed on un-floored chunks):
            # an unpinned encode lands at 1/15360, a
            # floored segment then joins at 1/15360 beside
            # 1/90000 segments, and the assembly's
            # stream-copy concat collapses the later
            # segments' timestamps onto the first
            # segment's duration (E15 Gate 5, measured:
            # the assembled film probed 200.26 s of video
            # against 593.39 s of audio; the same concat
            # over timescale-uniform segments measures
            # 593.37 s). Uniformity is the invariant every
            # downstream concat assumes.
            "-video_track_timescale", "90000",
            "-r", str(fps), str(dest)]


def _floor_workers(n):
    """Worker count for the floor pass's independent per-
    chunk legs (bitrate probes, -threads 1 re-encodes):
    one per available CPU, never more than the legs."""
    cpus = len(_RENDER_CPUS) if _RENDER_CPUS \
        else (os.cpu_count() or 1)
    return max(1, min(n, cpus))


def _pmap(fn, seq):
    """Map fn over seq on a thread pool, results in input
    order; the first failing item (in input order) raises
    exactly as the serial loop would have."""
    seq = list(seq)
    if len(seq) <= 1:
        return [fn(x) for x in seq]
    with ThreadPoolExecutor(
            max_workers=_floor_workers(len(seq))) as ex:
        futs = [ex.submit(fn, x) for x in seq]
        return [f.result() for f in futs]


def enforce_encode_floor(plan, dest_for, *, floor_kbps, fps,
                         seg_dims, spec=None):
    """The floor guarantee, applied per segment over the
    plan's chunk files at `dest_for(item)`. Returns one
    phase dict PER SEGMENT, in segment order — the floor
    decision is recorded even when it is a no-op
    (decision "held": the segment's bytes are untouched)
    as well as when the segment was re-encoded (decision
    "reencoded"). Raises SystemExit (failing the run
    closed) when a chunk cannot be measured, a re-encode
    fails, a re-encoded chunk's frames/dimensions move, or
    the floor still does not hold at the top target.

    Phase 2 (2026-12-26): the floor is judged on the
    SEGMENT-LEVEL weighted average (segment_weighted_kbps
    — summed packet bytes over summed duration, the
    quantity final_gates measures on the joined film),
    not on every chunk's own average. A dark chunk inside
    a segment whose joined average clears the floor no
    longer triggers a whole-segment re-encode (the 685 s
    encode floor of run 51785354102); a segment whose
    joined average is under the floor is re-encoded
    exactly as before (whole segment, one uniform filler
    profile, -threads 1, bit-deterministic), and the
    result is re-judged at segment level. The decision is
    a pure function of the chunk bytes, so it is the same
    on every run over the same chunks."""
    phases = []
    by_segment = {}
    for item in plan:
        by_segment.setdefault(item["segment"], []).append(item)
    order = sorted(by_segment)
    # Every chunk of every segment is measured on one pool
    # (independent probes); verdicts are consumed in plan
    # order below, and the first unmeasurable chunk in that
    # order refuses, exactly as the serial loop did.
    _flat = [it for seg_id in order for it in by_segment[seg_id]]
    _t_measure = time.perf_counter()
    _all = _pmap(lambda it: measure_video_bytes_seconds(
        Path(dest_for(it))), _flat)
    _measure_s = round(time.perf_counter() - _t_measure, 3)
    _meas_of = {}
    for item, m in zip(_flat, _all):
        dest = Path(dest_for(item))
        if m is None:
            raise SystemExit(
                f"encode floor: chunk {dest.name} cannot "
                f"be measured — the floor cannot be "
                f"guaranteed, failing closed")
        _meas_of[(item["segment"], item["start"])] = m
    for seg_id in order:
        items = by_segment[seg_id]
        seg_frames = sum(it["frames"] for it in items)
        measures = [_meas_of[(seg_id, it["start"])]
                    for it in items]
        measured = {it["start"]: m[0] * 8 / m[1] / 1000.0
                    for it, m in zip(items, measures)}
        seg_avg = segment_weighted_kbps(measures, seg_frames, fps)
        if seg_avg is None:
            raise SystemExit(
                f"encode floor: segment {seg_id} has no "
                f"measurable duration — the floor cannot be "
                f"guaranteed, failing closed")
        before_min = min(measured.values())
        if seg_avg >= floor_kbps:
            phases.append({
                "name": f"encode-floor:{seg_id}",
                "segment": seg_id,
                "decision": "held",
                "basis": "segment-weighted-average",
                "seconds": 0.0,
                "floor_kbps": floor_kbps,
                "segment_avg_kbps": round(seg_avg, 1),
                "min_chunk_kbps": round(before_min, 1),
                "chunks": len(items)})
            print(f"encode floor: segment {seg_id}: weighted "
                  f"average {seg_avg:.0f} kbps holds the "
                  f"{floor_kbps:.0f} kbps floor (minimum chunk "
                  f"{before_min:.0f} kbps) — no re-encode")
            continue
        _floor_t0 = time.perf_counter()
        # The buffer is sized from the shortest sub-floor
        # chunk (the chunk with the least time to catch up
        # is the binding one), clamped to [2 frames, 2 s]
        # of rate: long segments keep the quality-safe 2 s
        # buffer; a sub-second black tail cannot hold the
        # whole segment's profile hostage beyond what its
        # own stuffing needs. (A sub-floor segment always
        # has at least one sub-floor chunk: its weighted
        # average is a mean of the chunks' averages.)
        _sub = [item["frames"] / fps for item in items
                if measured[item["start"]] < floor_kbps]
        shortest_sub_s = min(_sub) if _sub else min(
            item["frames"] / fps for item in items)
        # Re-encode the WHOLE segment at an escalating
        # constant rate until the segment holds the floor.
        landed = None
        for target in FLOOR_REENCODE_TARGETS_KBPS:
            bufsize = int(target * max(2.0 / fps,
                                       min(2.0,
                                           shortest_sub_s)))
            def _reencode(item, target=target,
                          bufsize=bufsize):
                dest = Path(dest_for(item))
                tmp = dest.with_name(dest.name + ".floor.mp4")
                r = run(filler_reencode_command(
                    dest, tmp, target, fps, bufsize))
                got = dims = None
                if r.returncode == 0 and tmp.is_file():
                    got = probe_frames(tmp)
                    dims = probe_dims(tmp)
                return dest, tmp, r, got, dims
            _done = _pmap(_reencode, items)
            for item, (dest, tmp, r, got, dims) in zip(
                    items, _done):
                if r.returncode != 0 or not tmp.is_file():
                    raise SystemExit(
                        f"encode floor: filler re-encode of "
                        f"{dest.name} at {target} kbps failed "
                        f"— failing closed: {r.stderr[-400:]}")
                if got != item["frames"] or dims != tuple(
                        seg_dims[seg_id]):
                    tmp.unlink(missing_ok=True)
                    raise SystemExit(
                        f"encode floor: re-encoded chunk "
                        f"{dest.name} measures {got} frames "
                        f"at {dims}, the plan binds "
                        f"{item['frames']} frames at "
                        f"{seg_dims[seg_id]} — failing closed")
                tmp.replace(dest)
            _after = _pmap(lambda it: measure_video_bytes_seconds(
                Path(dest_for(it))), items)
            if all(m is not None for m in _after):
                after_avg = segment_weighted_kbps(
                    _after, seg_frames, fps)
                if after_avg is not None \
                        and after_avg >= floor_kbps:
                    landed = (target, bufsize, min(
                        m[0] * 8 / m[1] / 1000.0
                        for m in _after), after_avg)
                    break
        if landed is None:
            raise SystemExit(
                f"encode floor: segment {seg_id} still "
                f"measures below the {floor_kbps:.0f} kbps "
                f"floor at the top filler target "
                f"({FLOOR_REENCODE_TARGETS_KBPS[-1]} kbps) "
                f"— failing closed rather than joining a "
                f"film the deliverable gate must fail")
        # The chunk files changed: their bound evidence is
        # re-issued over the floored bytes, with the same
        # input bindings the render carried.
        for item in items:
            dest = Path(dest_for(item))
            write_chunk_evidence(
                dest, item, tuple(seg_dims[seg_id]), fps,
                item["frames"],
                inputs_sha256=item.get("inputs_sha256"),
                input_hash=item.get("input_hash"), spec=spec)
        phases.append({
            "name": f"encode-floor:{seg_id}",
            "segment": seg_id,
            "decision": "reencoded",
            "basis": "segment-weighted-average",
            # Parity round (2026-12-07): the phase carries
            # its seconds — these re-encodes are real
            # join-side work and the record shows what
            # they cost.
            "seconds": round(time.perf_counter()
                             - _floor_t0, 3),
            "floor_kbps": floor_kbps,
            "segment_avg_kbps": round(seg_avg, 1),
            "min_before_kbps": round(before_min, 1),
            "target_kbps": landed[0],
            "bufsize_kbps": landed[1],
            "min_after_kbps": round(landed[2], 1),
            "segment_avg_after_kbps": round(landed[3], 1),
            "chunks": len(items)})
        print(f"encode floor: segment {seg_id}: weighted "
              f"average {seg_avg:.0f} kbps was below the "
              f"{floor_kbps:.0f} kbps floor — segment "
              f"re-encoded with HRD filler at {landed[0]} "
              f"kbps; weighted average now "
              f"{landed[3]:.0f} kbps")
    if phases:
        # the shared measurement pass, attributed once
        phases[0]["measure_seconds"] = _measure_s
    return phases


# --- chunk evidence (v2.11, W1 — Batch 11) -------------------
# The chunk job verifies the chunk it rendered (freshness,
# decoded frame count, dimensions — render_one) and records
# the rest of the chunk's verification HERE, as a bound
# evidence record beside the chunk file:
#   <chunk>.evidence.json  the record (self-hashed, _seal
#                          pattern via record_self_hash)
#   <chunk>.pkthashes      one packet MD5 per line, file order
# The join consumes these records instead of re-deriving the
# chunk's properties from the joined file. Batch 12's W2
# consumes this format for its hash-bound jobs.

CHUNK_EVIDENCE_FORMAT = "chunk-evidence/1"
# v2.11 Batch 15 (Hark H1): evidence written from this
# batch carries the /2 format. The difference is a JOIN
# obligation, not a shape change: a /2 record's bound
# input hash is COMPARED at join time against the hash
# recomputed from the files then present (the pre-fix
# join skipped the enumeration entirely, so a chunk
# rendered from edited inputs joined silently). /1
# records (everything written before this batch) stay
# join-valid without the input compare — the Batch 12
# pre-W2 pattern extended one generation — and are
# never cache-valid, exactly as before.
CHUNK_EVIDENCE_FORMAT_V2 = "chunk-evidence/2"
CHUNK_EVIDENCE_FORMATS = (CHUNK_EVIDENCE_FORMAT,
                          CHUNK_EVIDENCE_FORMAT_V2)

# The pinned encode (v2.11 Batch 13, item (b); OQ11-RULING
# item 1's library half): the render path no longer
# inherits the renderer's defaults. Encoder libx264 via
# Remotion's h264 codec; rate control VBR — target
# 9,000 kbps (v2.12 item 6 remainder: raised from 8M — an
# 8M ABR target let low-complexity chunks land far under
# the spec's 8,000 kbps floor and dragged E12's joined
# average to 7,901, a final_gates FAIL), maxrate 25M
# inside H.264 High@L4.0's 25,000 kbps MaxBR, VBV buffer
# 31250k — the spec's video_bufsize_max_kbit pin (Batch
# 16, Q6: the buffer is 1.25x the maxrate, the HRD pair
# the SPS leg binds when an encode signals it); pixel
# format yuv420p; colour space bt709 (the pinned trio
# the chunk contract asserts); the x264 preset is
# Remotion's own default, NAMED so the behaviour is
# written in the library, not inherited silently. The
# target alone is NOT the floor guarantee: the floor is
# enforced by enforce_encode_floor below (a measured
# per-segment minimum-rate pass), never by this pin and
# never by editing the hash-gated spec.
ENCODE_CODEC = "h264"
ENCODE_VIDEO_BITRATE = "9M"
ENCODE_MAX_RATE = "25M"
ENCODE_BUFFER_SIZE = "31250k"
ENCODE_PIXEL_FORMAT = "yuv420p"
ENCODE_COLOR_SPACE = "bt709"
ENCODE_X264_PRESET = "medium"

# Encode determinism (parity round, 2026-12-07; external
# audit 3, executed): the pinned encode above is NOT
# repeatable under a multithreaded x264 — VBR + VBV
# through the threaded lookahead races, so two encodes of
# the same pixels on the same machine differ (measured on
# real E12 SegA chunk frames, on BOTH the system ffmpeg
# and Remotion's bundled FFmpeg n7.1: the threads-3 pair
# hashes differ; audit 3 reproduced the Dec smoke's
# 33.46 dB divergence by changing only the thread count).
# At ONE encoder thread the same encodes are BIT-IDENTICAL
# on both builds, with the bitrate envelope unchanged
# (threads-1 output sat between the two threads-3 outputs;
# PSNR against them 48.1 dB). Remotion 4.0.534 exposes NO
# encoder-thread option (its only threads flag governs
# OffthreadVideo decoding — verified in the installed
# renderer), but the compositor's threading follows the
# process's CPU affinity, and Remotion's own concurrency
# validation counts affinity CPUs (both proven end-to-end
# on the real CLI: taskset -c 0 + --concurrency=1 renders
# are bit-identical across runs). So the pin is enforced
# by construction: every render thread pins itself to ONE
# assigned CPU before spawning (pin_render_thread, called
# from run_render and the band-off wrapper), and the
# driver forces --concurrency=1 for renders. Dropping the
# VBV pair instead was measured equally deterministic but
# rejected: it would break the spec/producer agreement
# the Batch 16 Q6 test binds (maxrate 25000 / bufsize
# 31250) to fix a threading problem by amputation.
ENCODE_DETERMINISM = "threads-1"

# The CPUs renders may pin to, captured before any
# pinning (the process's own affinity mask at import).
_RENDER_CPUS = sorted(os.sched_getaffinity(0)) \
    if hasattr(os, "sched_getaffinity") else []
_RENDER_CPU_LOCK = threading.Lock()
_RENDER_CPU_SLOTS = {}
_RENDER_CPU_NEXT = [0]


def pin_render_thread():
    """Pin the calling thread to its assigned single
    render CPU (the ENCODE_DETERMINISM pin above): each
    render thread takes the next CPU from the driver's
    original mask, so parallel workers pin to DIFFERENT
    single CPUs and every render subprocess inherits a
    one-CPU mask. Returns the CPU, or None where affinity
    is unavailable (the encode then follows the host's
    default threading — the pre-pin behaviour, and the
    reason this pin is Linux-only in practice)."""
    if not _RENDER_CPUS:
        return None
    ident = threading.get_ident()
    with _RENDER_CPU_LOCK:
        cpu = _RENDER_CPU_SLOTS.get(ident)
        if cpu is None:
            cpu = _RENDER_CPUS[
                _RENDER_CPU_NEXT[0] % len(_RENDER_CPUS)]
            _RENDER_CPU_SLOTS[ident] = cpu
            _RENDER_CPU_NEXT[0] += 1
    try:
        os.sched_setaffinity(0, {cpu})
    except OSError:
        return None
    return cpu


# 540p draft mode (owner-approved toolchain exception,
# 2026-12-29): render.yml's `resolution` input reaches every
# render_chunks invocation of the run as RENDER_RESOLUTION.
# 1080p (default) renders exactly as before; 540p adds
# Remotion --scale=0.5 to EVERY render (chunks, band-off
# references, clean-compare/hostile probes), so the whole
# run shares one 960x540 geometry with the identical 16:9
# layout and the unchanged audio. Every dims check judges
# against the scaled dims; check_render's 1080p pixel
# verdicts and final_gates' sharpness/OCR legs are advisory
# on a draft. A draft film is never uploadable.
RENDER_RESOLUTIONS = {"1080p": 1.0, "540p": 0.5}
DEFAULT_RENDER_RESOLUTION = "1080p"


def render_resolution():
    """The run's render resolution (RENDER_RESOLUTION env,
    default 1080p). Anything else fails closed."""
    res = (os.environ.get("RENDER_RESOLUTION")
           or DEFAULT_RENDER_RESOLUTION).strip()
    if res not in RENDER_RESOLUTIONS:
        raise SystemExit(
            f"RENDER_RESOLUTION={res!r} is not one of "
            f"{sorted(RENDER_RESOLUTIONS)} — failing closed")
    return res


def render_scale():
    return RENDER_RESOLUTIONS[render_resolution()]


def is_draft_render():
    return render_resolution() != DEFAULT_RENDER_RESOLUTION


def render_dims(w, h):
    """The dims a render at this run's scale produces from
    a segment declaring w x h (Remotion --scale)."""
    s = render_scale()
    return (int(round(w * s)), int(round(h * s)))


def render_command(remotion, serve_url, item, dest,
                   concurrency):
    """The full render argv for one chunk, with the
    pinned encode applied. Extracted (Batch 13) so the
    pin is assertable without a browser render. A 540p
    draft run appends --scale=0.5 (nothing else changes)."""
    scale = render_scale()
    extra = [] if scale == 1.0 else [f"--scale={scale}"]
    return [str(remotion), "render", serve_url,
            item["segment"], str(dest),
            f"--frames={item['start']}-{item['end']}",
            f"--concurrency={concurrency}",
            "--codec", ENCODE_CODEC,
            "--video-bitrate", ENCODE_VIDEO_BITRATE,
            "--max-rate", ENCODE_MAX_RATE,
            "--buffer-size", ENCODE_BUFFER_SIZE,
            "--pixel-format", ENCODE_PIXEL_FORMAT,
            "--color-space", ENCODE_COLOR_SPACE,
            "--x264-preset", ENCODE_X264_PRESET] + extra
# The structural media contract (OQ11-RULING item 1) has
# ONE home: the deliverable spec's media group, read
# through the shared loader at evidence time. The
# CONTRACT_* literals that duplicated it here are
# retired (v2.11 Batch 15 §H-2, H12 — the chunk gate no
# longer keeps a second hard-coded verdict contract
# beside final_gates'). Batch 13's CE-B13-2 assertion of
# the colour trio is preserved, now against the spec's
# values: a pre-pin chunk (srgb transfer, unknown
# matrix) cannot verify, and therefore cannot CARRY
# under W2.


def write_chunk_evidence(dest, item, dims, fps, decoded_frames,
                         inputs_sha256=None, input_hash=None,
                         spec=None, plan_hash=None):
    """Measure chunk file `dest` and write its evidence record
    + packet-hash list beside it. Raises SystemExit (the chunk
    job fails, no evidence) when the chunk violates the
    structural media contract or cannot be measured.

    W2 (Batch 12): when the caller supplies the chunk's input
    enumeration, the record also carries `inputs_sha256` (the
    named category hashes) and `input_hash` (their single
    digest) under the record's self-hash — the binding the
    carry-forward check (§ chunk_inputs) verifies against.
    Records written without them (pre-W2 records, module-level
    re-issues) stay join-valid; they are never cache-valid.

    §H-2 (Batch 15): the media contract is read from the
    deliverable spec (`spec` path, default the shipped
    sibling spec) and the record carries `spec_sha256` —
    the binding load_chunk_evidence verifies against the
    spec in force at join time."""
    dest = Path(dest)
    media, spec_sha256 = _evidence_spec(spec)
    stream = probe_stream(dest)
    if stream is None:
        raise SystemExit(
            f"chunk {dest.name}: stream probe failed — no "
            f"evidence written, failing closed")
    # v2.11 Batch 17 (B17-7b): the chunk contract gains
    # the fields the join used to leave unbound — the
    # codec LEVEL (a chunk at L3.1 joined a segment
    # whose other chunks were L4.0 and nothing compared
    # them), the sample aspect ratio, and the chunk's
    # own parameter-set digest (DuckA-F9: the join's
    # union comparison let a re-used PPS pass).
    _psets = parameter_sets(dest)
    if _psets is None:
        raise SystemExit(
            f"chunk {dest.name}: parameter-set extraction "
            f"failed — no evidence written, failing closed")
    probe = {
        "decoded_frames": decoded_frames,
        "width": stream.get("width"), "height": stream.get("height"),
        "codec_name": stream.get("codec_name"),
        "profile": stream.get("profile"),
        "level": stream.get("level"),
        "sample_aspect_ratio": stream.get(
            "sample_aspect_ratio"),
        "parameter_sets_sha256": _canonical_sha(
            sorted(_psets)),
        "pix_fmt": stream.get("pix_fmt"),
        "color_primaries": stream.get("color_primaries"),
        "color_transfer": stream.get("color_transfer"),
        "color_space": stream.get("color_space"),
        "avg_frame_rate": stream.get("avg_frame_rate"),
        "time_base": stream.get("time_base"),
    }
    problems = []
    if probe["codec_name"] != media["codec"]:
        problems.append(f"codec {probe['codec_name']} != "
                        f"{media['codec']}")
    if probe["profile"] != media["profile"]:
        problems.append(f"profile {probe['profile']} != "
                        f"{media['profile']}")
    # Level and SAR are RECORDED here, not asserted
    # against the spec: their binding is the join's
    # contract-tuple equality (every chunk and the
    # joined file share one level/SAR) plus
    # final_gates' media leg, which asserts the spec's
    # level and square pixels on the deliverable —
    # the same split the dims already use (asserted
    # against the segment here, against the spec at
    # the gate).
    if probe["pix_fmt"] != media["pix_fmt"]:
        problems.append(f"pix_fmt {probe['pix_fmt']} != "
                        f"{media['pix_fmt']}")
    if probe["color_primaries"] != media["color_primaries"]:
        problems.append(
            f"color_primaries {probe['color_primaries']} "
            f"!= {media['color_primaries']}")
    if probe["color_transfer"] != media["color_transfer"]:
        problems.append(
            f"color_transfer {probe['color_transfer']} "
            f"!= {media['color_transfer']}")
    if probe["color_space"] != media["color_space"]:
        problems.append(
            f"color_space {probe['color_space']} != "
            f"{media['color_space']}")
    if (probe["width"], probe["height"]) != tuple(dims):
        problems.append(f"probe dims {probe['width']}x"
                        f"{probe['height']} != segment "
                        f"{dims[0]}x{dims[1]}")
    # The average frame rate is RECORDED, not asserted here:
    # a timeline glitch inside the chunk changes the average
    # (45 frames over 46 frame-times reads 675/23), and that
    # class belongs to the join's gapless-timeline proof,
    # which derives the step from the segment's declared fps.
    # Refusing evidence here would make the defect
    # unrepresentable — and unprovable downstream (PM-B11-3).
    if problems:
        raise SystemExit(
            f"chunk {dest.name}: media contract violated "
            f"({'; '.join(problems)}) — no evidence written, "
            f"failing closed")
    hashes = packet_hashes(dest)
    if hashes is None or len(hashes) != decoded_frames:
        raise SystemExit(
            f"chunk {dest.name}: packet hash extraction failed "
            f"or packet count {None if hashes is None else len(hashes)}"
            f" != decoded frames {decoded_frames} — no evidence "
            f"written, failing closed")
    hashes_bytes = ("\n".join(hashes) + "\n").encode("utf-8")
    hashes_path = Path(str(dest) + ".pkthashes")
    hashes_path.write_bytes(hashes_bytes)
    record = {
        "kind": "chunk_evidence",
        "format": CHUNK_EVIDENCE_FORMAT_V2,
        "segment": item["segment"], "start": item["start"],
        "end": item["end"], "frames": item["frames"],
        "file": {"name": dest.name, "sha256": sha256_file(dest),
                 "bytes": dest.stat().st_size},
        "probe": probe,
        "packet_hashes_sha256": hashlib.sha256(hashes_bytes).hexdigest(),
        "packet_count": len(hashes),
        "spec_sha256": spec_sha256,
    }
    if inputs_sha256 is not None:
        record["inputs_sha256"] = inputs_sha256
        record["input_hash"] = input_hash
    # v2.12 item 3 hardening: the evidence binds the PLAN
    # it was rendered under (plan_hash — see
    # compute_plan_hash). An explicit argument wins; the
    # plan item's own field is the driver's normal path.
    _plan_hash = plan_hash if plan_hash is not None \
        else item.get("plan_hash")
    if _plan_hash is not None:
        record["plan_hash"] = _plan_hash
    record["record_sha256"] = record_self_hash(record)
    Path(str(dest) + ".evidence.json").write_bytes(
        (json.dumps(record, indent=1) + "\n").encode("utf-8"))
    return record


def load_chunk_evidence(chunk_path, item, spec=None):
    """The verified evidence record for chunk file `chunk_path`
    planned as `item`, or a refusal string naming why the join
    cannot proceed. Verification: the record exists and parses,
    its self-hash verifies, it names this segment/range, the
    chunk file's SHA-256 equals the record's, and the packet
    list beside it hashes to the record's bound value.

    §H-2 (Batch 15): a record carrying `spec_sha256` must
    have been written under the spec in force NOW (`spec`
    path, default the shipped sibling spec) — evidence
    written under a different spec is refused, in either
    direction. Records without the field (pre-Batch-15)
    stay join-valid by the standing generation rule."""
    chunk_path = Path(chunk_path)
    ev_path = Path(str(chunk_path) + ".evidence.json")
    if not ev_path.exists():
        return None, (f"chunk evidence missing for "
                      f"{chunk_path.name} ({ev_path.name}) — the "
                      f"join refuses to proceed on unverified "
                      f"chunks (v2.11, W1)")
    try:
        record = json.loads(ev_path.read_text())
    except (OSError, ValueError) as exc:
        return None, (f"chunk evidence for {chunk_path.name} is "
                      f"unreadable: {exc} — the join refuses")
    if record.get("kind") != "chunk_evidence" \
            or record.get("format") not in CHUNK_EVIDENCE_FORMATS:
        return None, (f"chunk evidence for {chunk_path.name} is "
                      f"not a chunk-evidence record — "
                      f"the join refuses")
    if record.get("format") == CHUNK_EVIDENCE_FORMAT:
        # Batch 16 (Class A, verify-a A4 / Hark H1): a
        # chunk-evidence/1 record is READABLE for audit
        # and nothing else. It binds no input hash and
        # (by the old generation rule) skipped the input
        # comparison entirely, so a /2 record relabelled
        # /1 joined unverified. The join accepts /2
        # only; the downgrade has no path.
        return None, (f"chunk evidence for {chunk_path.name} "
                      f"is a chunk-evidence/1 record — that "
                      f"generation binds no inputs and is "
                      f"refused at join (readable for audit "
                      f"only) (v2.11 Batch 16, Class A, A4)")
    if record.get("record_sha256") != record_self_hash(record):
        return None, (f"chunk evidence for {chunk_path.name} "
                      f"fails its record_sha256 self-hash — the "
                      f"record was altered after the chunk job "
                      f"wrote it; the join refuses")
    if record.get("format") == CHUNK_EVIDENCE_FORMAT_V2 \
            and record.get("spec_sha256") is None:
        # Batch 16 (Class A, H1 sibling): a /2 record
        # whose spec_sha256 was STRIPPED used to skip
        # the comparison below (the check ran only when
        # the field was present). A /2 writer always
        # emits the field; its absence is a downgrade,
        # refused like the /1 relabel.
        return None, (f"chunk evidence for {chunk_path.name} "
                      f"is a /2 record carrying no "
                      f"spec_sha256 — the spec binding was "
                      f"stripped; the join refuses (v2.11 "
                      f"Batch 16, Class A)")
    if record.get("format") == CHUNK_EVIDENCE_FORMAT_V2:
        # v2.11 Batch 17 (B17-7b): the /2 writer now
        # always emits the full chunk contract (level,
        # sample_aspect_ratio, parameter_sets_sha256 in
        # the probe). A /2 record missing any of them
        # predates the contract or had it stripped —
        # either way the join cannot assert the contract
        # from it, and absence is never a pass (INV-1):
        # refused like the spec strip above. The chunk
        # re-renders under current evidence.
        _probe = record.get("probe") or {}
        _missing = [k for k in ("level",
                                "sample_aspect_ratio",
                                "parameter_sets_sha256")
                    if _probe.get(k) is None]
        if _missing:
            return None, (f"chunk evidence for "
                          f"{chunk_path.name} is a /2 "
                          f"record whose probe lacks the "
                          f"chunk-contract field(s) "
                          f"{', '.join(_missing)} — the "
                          f"contract cannot be asserted "
                          f"from it; the join refuses "
                          f"(v2.11 Batch 17, B17-7)")
    if record.get("spec_sha256") is not None:
        current_spec = _current_spec_sha256(spec)
        if current_spec is None \
                or record["spec_sha256"] != current_spec:
            return None, (f"chunk evidence for "
                          f"{chunk_path.name} was written "
                          f"under a different deliverable "
                          f"spec (record spec_sha256 "
                          f"{record['spec_sha256'][:12]}…, in "
                          f"force "
                          f"{(current_spec or 'unreadable')[:12]}"
                          f"…) — the chunk's media contract "
                          f"was asserted against values the "
                          f"join does not hold; the join "
                          f"refuses")
    # (Batch 16, Class A, E5: the mixed-resolution
    # join is refused in verify_joined_segment — the
    # chunk evidence dims must agree with EACH OTHER
    # and with the segment's declared dims, and the
    # joined file's decoded dims must agree with both.
    # Uniform-but-off-spec dims remain final_gates'
    # jurisdiction: its media leg asserts the spec's
    # width/height on the deliverable itself.)
    if (record.get("segment"), record.get("start"),
            record.get("end"), record.get("frames")) != \
            (item["segment"], item["start"], item["end"],
             item["frames"]):
        return None, (f"chunk evidence for {chunk_path.name} "
                      f"names {record.get('segment')}:"
                      f"{record.get('start')}-{record.get('end')},"
                      f" the plan says {item['segment']}:"
                      f"{item['start']}-{item['end']} — the join "
                      f"refuses")
    if record.get("file", {}).get("sha256") != sha256_file(chunk_path):
        return None, (f"chunk {chunk_path.name}: the file's "
                      f"SHA-256 does not match its evidence "
                      f"record — the chunk changed after its job "
                      f"verified it; the join refuses")
    hashes_path = Path(str(chunk_path) + ".pkthashes")
    if not hashes_path.exists():
        return None, (f"chunk packet-hash list missing for "
                      f"{chunk_path.name} ({hashes_path.name}) — "
                      f"the join refuses")
    hashes_bytes = hashes_path.read_bytes()
    if hashlib.sha256(hashes_bytes).hexdigest() != \
            record.get("packet_hashes_sha256"):
        return None, (f"chunk packet-hash list for "
                      f"{chunk_path.name} does not hash to its "
                      f"evidence record's bound value — the join "
                      f"refuses")
    hashes = hashes_bytes.decode("utf-8").splitlines()
    if len(hashes) != record.get("packet_count"):
        return None, (f"chunk packet-hash list for "
                      f"{chunk_path.name} carries {len(hashes)} "
                      f"hashes, its evidence record says "
                      f"{record.get('packet_count')} — the join "
                      f"refuses")
    if record.get("format") == CHUNK_EVIDENCE_FORMAT_V2:
        # v2.11 Batch 15 (Hark H1): a /2 record's input
        # hash must equal the hash recomputed from the
        # files NOW (the caller enumerated them into the
        # plan item). A chunk rendered from inputs that
        # have since changed does not join — the
        # chart.mjs repro. /1 records skip this compare
        # by the recorded generation rule (see the
        # CHUNK_EVIDENCE_FORMAT_V2 note).
        current = item.get("input_hash")
        if current is None:
            return None, (f"chunk evidence for "
                          f"{chunk_path.name} is a /2 record "
                          f"but the join did not enumerate "
                          f"the current inputs — the join "
                          f"refuses (an unmeasured input set "
                          f"cannot be compared)")
        if record.get("input_hash") != current:
            return None, (f"chunk {chunk_path.name}: its "
                          f"evidence binds input hash "
                          f"{str(record.get('input_hash'))[:12]}… "
                          f"but the inputs present now hash to "
                          f"{current[:12]}… — the chunk was "
                          f"rendered from different inputs "
                          f"(v2.11 Batch 15, Hark H1); the "
                          f"join refuses")
        # v2.12 item 3 hardening (red-team A1): the plan
        # binding. When the join's plan item carries a
        # plan_hash (every driver invocation computes
        # one), the evidence must bind the SAME plan —
        # a chunk rendered under a different plan (a
        # different segment set, fps or chunk size) does
        # not carry into this join, however unchanged
        # its inputs are. A /2 record with no plan_hash
        # under a plan-bound join is a stripped binding:
        # refused, like the spec strip above.
        plan_hash = item.get("plan_hash")
        if plan_hash is not None:
            if record.get("plan_hash") is None:
                return None, (f"chunk evidence for "
                              f"{chunk_path.name} is a /2 "
                              f"record carrying no plan_hash "
                              f"— the plan binding was "
                              f"stripped or predates it; the "
                              f"join refuses (v2.12 item 3 "
                              f"hardening)")
            if record.get("plan_hash") != plan_hash:
                return None, (f"chunk {chunk_path.name}: "
                              f"its evidence binds plan hash "
                              f"{str(record.get('plan_hash'))[:12]}… "
                              f"but this join's plan hashes to "
                              f"{plan_hash[:12]}… — the chunk "
                              f"was rendered under a different "
                              f"plan (v2.12 item 3 hardening); "
                              f"the join refuses")
    return (record, hashes), None


# --- chunk input enumeration + carry-forward (v2.11, W2 —
# Batch 12) ---------------------------------------------------
# Dependency-aware invalidation. A chunk render's inputs are
# enumerated from the build graph (Batch 12 ledger §3.1):
# the segment's data slice, the template tree, the font
# files + pin manifest, the limits, the public asset tree
# and the encoder (dependency) set. The enumeration is
# recorded in the run record's `build_graph` block — every
# file, with its SHA-256 — so it is auditable data, not a
# code comment. A chunk's evidence (§ above) carries the
# category hashes (`inputs_sha256`, the W4 schema's named
# input-hash object) and their single digest (`input_hash`).
# A later invocation carries the chunk forward — no render —
# when the evidence verifies under load_chunk_evidence AND
# its recorded input hash equals the hash recomputed from
# the files NOW. The current hash is never read from the
# record, so stale evidence (inputs changed, hash not
# updated) is caught by construction.

INPUT_CATEGORIES = ("data", "templates", "fonts", "limits",
                    "assets", "encoder")
FONT_EXTS = {".woff2", ".woff", ".ttf", ".otf"}
# The clean-vs-incremental comparison's trimmed schedule
# (brief row 20): it runs on the first N publishes after
# the round and after any cache-code change — not on
# every publish. Its cost is one extra clean full build
# per covered publish.
CLEAN_COMPARE_PUBLISHES = 3


def _canonical_sha(obj):
    enc = (json.dumps(obj, sort_keys=True, ensure_ascii=False,
                      indent=2, allow_nan=False) + "\n").encode()
    return hashlib.sha256(enc).hexdigest()


def _hash_file_set(project, paths):
    """{project-relative POSIX path: sha256} for `paths`,
    sorted by path — one category's enumeration map."""
    out = {}
    for p in sorted(paths):
        out[p.relative_to(project).as_posix()] = sha256_file(p)
    return out


def _category(files_map):
    return {"files": files_map,
            "sha256": _canonical_sha(files_map)}


def _remotion_version(project):
    """The installed Remotion CLI's version, read from the
    package manifest the project's node_modules/.bin/remotion
    resolves to (falling back to the @remotion/cli and
    remotion package manifests). "absent" when no manifest
    resolves — recorded, never an error: a project without
    the CLI fails at the driver's own remotion check, and it
    is the string's CHANGE that the encoder category binds
    (programme item a)."""
    candidates = []
    bin_link = project / "node_modules" / ".bin" / "remotion"
    try:
        if bin_link.is_symlink():
            target = (bin_link.parent
                      / os.readlink(bin_link)).resolve()
            candidates += list(target.parents)[:4]
    except OSError:
        pass
    candidates += [project / "node_modules" / "@remotion" / "cli",
                   project / "node_modules" / "remotion"]
    for d in candidates:
        try:
            pkg = d / "package.json"
            if pkg.is_file():
                version = json.loads(
                    pkg.read_text()).get("version")
                if isinstance(version, str) and version:
                    return version
        except (OSError, ValueError):
            continue
    return "absent"


def _sync_content_sha(sync_path):
    """The templates-category hash of a synced library's
    SYNC.json, bound by CONTENT, not by sync bookkeeping
    (programme item a): the record's kit_commit names the
    commit the sync ran at, which changes on every re-sync
    even when every copied file's bytes are identical — the
    churn that used to invalidate every chunk on a no-op
    re-sync. The canonical form drops kit_commit and keeps
    {library, files, assets} (the per-file content hashes —
    a real content change still moves them, and each copied
    file is ALSO hashed individually by the templates walk).
    None when the record cannot be parsed (the caller then
    keeps the raw file hash — fail-safe toward MORE
    invalidation, never less)."""
    try:
        doc = json.loads(sync_path.read_text())
        if not isinstance(doc, dict):
            return None
        return _canonical_sha(
            {k: v for k, v in doc.items() if k != "kit_commit"})
    except (OSError, ValueError):
        return None


def enumerate_inputs(project):
    """The global input categories of a chunk render,
    enumerated from the host project (Batch 12 ledger
    §3.1). Missing trees hash as EMPTY maps — recorded,
    never absent. An existing file that cannot be read
    fails the invocation closed: an input that cannot be
    hashed cannot be invalidated against, so it cannot be
    rendered under a hash either."""
    project = Path(project)
    src = project / "src"
    frozen = src / "frozen"

    def walk(base, pred):
        """(files, links): every file PATH under base
        matching pred, plus link entries for pruned
        symlinked directories.

        v2.11 Batch 15 (Hark H2): the walk DESCENDS
        into symlinked directories — the pnpm /
        @fontsource layout links package dirs inside
        the tree, and rglob does not follow them, so a
        change inside a linked font/asset dir used to
        hash as no change at all. Directory inodes are
        visited once (a link cycle cannot loop the
        enumeration).

        v2.11 Batch 17 (B17-7, A-4): FILES are no
        longer deduplicated by inode — a hardlink twin
        made the input hash depend on walk order (the
        twin's name was bound or not depending on which
        path the walk reached first). Every path is
        hashed by content under its own name. A pruned
        directory reached through a SYMLINK records a
        link entry (path -> target-string hash): the
        first path's contents are hashed, and repointing
        the second link — invisible to content hashing,
        whose target was never descended — moves the
        link entry instead of passing silently."""
        if not base.is_dir():
            return [], {}
        found = []
        links = {}
        seen_dirs = set()
        for root, dirs, files in os.walk(
                base, followlinks=True):
            root_p = Path(root)
            try:
                st = root_p.stat()
            except OSError:
                dirs[:] = []
                continue
            key = (st.st_dev, st.st_ino)
            if key in seen_dirs:
                if root_p.is_symlink():
                    try:
                        rel = root_p.relative_to(
                            project).as_posix()
                    except ValueError:
                        rel = str(root_p)
                    links["<link>:" + rel] = \
                        _canonical_sha(
                            os.readlink(root_p))
                dirs[:] = []
                continue
            seen_dirs.add(key)
            for name in sorted(files):
                p = root_p / name
                if p.is_file() and pred(p):
                    found.append(p)
        return found, links

    try:
        carved = {"limits.json", "limits.mjs", "fonts.json"}
        # Batch 16 (Class A, B4 remainder): the templates
        # walk covers ALL of src/ — including NESTED
        # data.json files, which a template may read and
        # which the per-segment data category does not
        # bind (it binds only the top-level data.json's
        # envelope). Only the top-level src/data.json
        # itself stays carved out of this category: the
        # data category binds it.
        top_data = src / "data.json"
        template_files, template_links = walk(
            src, lambda p: p != top_data
            and not (p.parent == frozen and p.name in carved))
        font_files, font_links = walk(
            project / "node_modules" / "@fontsource",
            lambda p: p.suffix.lower() in FONT_EXTS)
        _pub_fonts, _pub_font_links = walk(
            project / "public",
            lambda p: p.suffix.lower() in FONT_EXTS)
        font_files += _pub_fonts
        font_links.update(_pub_font_links)
        fonts_map = _hash_file_set(project, font_files)
        fonts_map.update(font_links)
        manifest = frozen / "fonts.json"
        if manifest.is_file():
            fonts_map["src/frozen/fonts.json"] = \
                sha256_file(manifest)
            fonts_map = dict(sorted(fonts_map.items()))
        limit_files = [p for p in (frozen / "limits.json",
                                   frozen / "limits.mjs")
                       if p.is_file()]
        asset_files, asset_links = walk(
            project / "public",
            lambda p: p.suffix.lower() not in FONT_EXTS)
        # v2.11 Batch 15 (Hark H2): the encoder/config
        # category also carries the files the render
        # actually reads beside the dependency manifests
        # — the Remotion config, the TypeScript config
        # and the pnpm lockfile.
        # v2.11 Batch 17 (B17-7, DuckA-F10): the
        # Remotion config is named by GLOB — a project
        # whose config is remotion.config.js/.mjs was
        # invisible to the encoder category when only
        # the .ts spelling was named.
        encoder_files = [p for p in (project / "package.json",
                                     project / "package-lock.json",
                                     project / "tsconfig.json",
                                     project / "pnpm-lock.yaml")
                         if p.is_file()]
        encoder_files += sorted(
            p for p in project.glob("remotion.config.*")
            if p.is_file())
        # Programme item a (whole-system synthesis §2a,
        # superseding Batch 16's whole-tree content hash):
        # the node_modules WALK IS REMOVED — it hashed
        # ~15,200 installed files on every invocation and
        # bloated the run record's build graph, while the
        # governed install routes (the box bundle, the
        # Actions join) build node_modules FROM the
        # lockfile (npm ci), so the lockfile's hash plus
        # the Remotion binary's own version bind what
        # executes. Batch 16's objection — a lockfile
        # proves what was REQUESTED, not what is installed
        # — is answered by those routes' construction, and
        # the version entry below catches the executor
        # itself changing under an unchanged lock. The
        # .env* files at the project root stay: the render
        # reads them.
        encoder_files += [p for p in
                          sorted(project.glob(".env*"))
                          if p.is_file()]
        encoder_map = _hash_file_set(project, encoder_files)
        encoder_map["<remotion:version>"] = _canonical_sha(
            _remotion_version(project))
        # v2.11 Batch 17 (B17-7, شورا Q4): the renderer
        # environment is CONSTRUCTED (renderer_env) and
        # the fingerprint binds the constructed dict —
        # the same dict the bundle/render subprocesses
        # receive — not the ambient REMOTION_* subset.
        # NODE_OPTIONS / TZ / LANG / FONTCONFIG / HOME /
        # PATH steer the render, so they steer the hash.
        encoder_map["<env:renderer>"] = _canonical_sha(
            renderer_env_fingerprint())
        encoder_map = dict(sorted(encoder_map.items()))
        _template_map = _hash_file_set(
            project, template_files)
        _template_map.update(template_links)
        # Programme item a: SYNC.json is bound by content,
        # not by its kit_commit bookkeeping (see
        # _sync_content_sha) — a re-sync that copies
        # byte-identical files no longer invalidates every
        # chunk. An unparseable record keeps its raw hash.
        _sync_rel = "src/frozen/SYNC.json"
        if _sync_rel in _template_map:
            _sync_sha = _sync_content_sha(
                project / "src" / "frozen" / "SYNC.json")
            if _sync_sha is not None:
                _template_map[_sync_rel] = _sync_sha
        _asset_map = _hash_file_set(project, asset_files)
        _asset_map.update(asset_links)
        return {
            "templates": _category(_template_map),
            "fonts": _category(fonts_map),
            "limits": _category(
                _hash_file_set(project, limit_files)),
            "assets": _category(_asset_map),
            "encoder": _category(encoder_map),
        }
    except OSError as exc:
        raise SystemExit(
            f"chunk input enumeration failed: {exc} — an "
            f"input that cannot be hashed cannot be "
            f"invalidated against; failing closed")


# Programme item a: modules that execute ONLY for shots of
# one template — the templates category scopes them to the
# chunks whose shot slice uses that template, instead of
# binding them into every chunk. animated-line-chart.mjs is
# the library's one such module today: templates.tsx calls
# frontAt only inside its AnimatedLineChart case and
# layout.mjs invokes buildAnimatedLineChart only for
# AnimatedLineChart shots (a standing test in
# gate5_speed_tests.py greps both call sites, so a future
# edit that widens the module's reach fails the suite
# instead of silently under-binding chunks). A module NOT
# registered here stays in every chunk's set — the failure
# mode of a missing registration is the old global
# invalidation, never an unsound carry.
TEMPLATE_MODULES = {"AnimatedLineChart":
                    ("animated-line-chart.mjs",)}
_DEDICATED_MODULES = frozenset(
    m for mods in TEMPLATE_MODULES.values() for m in mods)

# The QuoteCard backdrop bank (layout.mjs QUOTE_BACKDROPS):
# an asset-less QuoteCard renders one of these three banked
# files, picked deterministically per shot. A chunk whose
# slice holds such a shot binds ALL THREE — robust to the
# pick rule, and the bank is three small files. A standing
# test keeps this tuple equal to layout.mjs's own.
QUOTE_BACKDROP_FILES = ("quote-bg-04-low-thinline.jpg",
                        "quote-bg-05-low-softglow.jpg",
                        "quote-bg-06-low-dust.jpg")


def chunk_inputs(categories, data, segment_id, start=None,
                 end=None):
    """One chunk's input set (programme item a): the global
    fonts/limits/encoder categories, plus PER-CHUNK scopes
    of the three categories that used to bind globally —

      data:      the segment record with its shot list cut
                 to the shots overlapping [start, end] plus
                 the one-shot transition neighbours that
                 touch the chunk's own boundaries (the
                 preceding shot when the first overlapping
                 shot starts AT the chunk's first frame, the
                 following shot when the last overlapping
                 shot ends AT its last frame — the only
                 neighbours whose transition zones can
                 paint into this chunk's frames), the fps,
                 and every top-level (episode-level) key a
                 template may read (the Batch 15 top binding
                 is NOT narrowed);
      templates: the shared template sources, plus the
                 dedicated module of each template the
                 slice uses (TEMPLATE_MODULES);
      assets:    only the public/img files the slice's
                 shots reference — a shot's asset file, and
                 the QuoteCard backdrop bank for an
                 asset-less QuoteCard.

    A change outside the slice no longer invalidates the
    chunk; a change inside it still does, and the chunk
    file's own bytes are verified by the evidence loader
    as before — reuse requires scoped inputs AND output
    bytes to match. start/end default to the whole segment
    (the pre-item-(a) call shape: the slice is then every
    shot, and only the templates/assets scopes differ).
    Returns (inputs_sha256, input_hash)."""
    seg = next((s for s in data["segments"]
                if s["id"] == segment_id), None)
    if seg is None:
        raise SystemExit(
            f"segment {segment_id} not in data.json — its "
            f"inputs cannot be enumerated")
    shots = seg.get("shots") or []
    if start is None:
        start = 0
    if end is None:
        end = int(seg.get("frames", 0)) - 1

    def _span(sh):
        frm = int(sh.get("from", 0))
        return frm, frm + int(sh.get("durFrames", 0)) - 1

    hit = [i for i, sh in enumerate(shots)
           if _span(sh)[0] <= end and _span(sh)[1] >= start]
    if hit:
        lo, hi = hit[0], hit[-1]
        # One-shot transition neighbours, boundary-exact:
        # the preceding shot joins the slice only when the
        # first overlapping shot starts AT the chunk's first
        # frame (its entrance transition straddles the
        # boundary into this chunk), and the following shot
        # only when the last overlapping shot ends AT the
        # chunk's last frame. A neighbour further away
        # cannot paint into this chunk's frames — on E13's
        # fix round this is the difference between the
        # recorded 6 affected chunks and a 7th invalidated
        # through a shot two positions away (SegB chunk 0
        # vs E13_23, whose predecessor merely starts inside
        # it).
        if lo > 0 and _span(shots[lo])[0] == start:
            lo -= 1
        if hi < len(shots) - 1 \
                and _span(shots[hi])[1] == end:
            hi += 1
        slice_shots = shots[lo:hi + 1]
    else:
        # No shot overlaps the range (a shot-less gap): bind
        # the whole segment — fail-safe toward MORE
        # invalidation, never less.
        slice_shots = shots
    inputs = {name: categories[name]["sha256"]
              for name in ("fonts", "limits", "encoder")}
    seg_rec = {k: v for k, v in seg.items() if k != "shots"}
    seg_rec["shots"] = slice_shots
    inputs["data"] = _canonical_sha(
        {"segment": seg_rec, "fps": data.get("fps", 30),
         "top": {k: v for k, v in data.items()
                 if k != "segments"}})
    tpl_files = categories["templates"]["files"]
    wanted = set()
    for sh in slice_shots:
        wanted.update(TEMPLATE_MODULES.get(
            (sh.get("shot") or {}).get("template"), ()))
    # SYNC.json is EXCLUDED from the chunk scope: its content
    # is a pure function of the other bound files (its files
    # map repeats the walk's own per-file hashes; its assets
    # map repeats the banked files the assets scope binds
    # for the chunks that use them) plus the kit_commit the
    # enumeration already drops — binding it here would
    # re-globalise every single-file change the scoping
    # exists to localise. The category-level templates hash
    # (clean-compare, the build graph) still binds it.
    inputs["templates"] = _canonical_sha(
        {p: h for p, h in tpl_files.items()
         if not p.endswith("/frozen/SYNC.json")
         and (Path(p).name not in _DEDICATED_MODULES
              or Path(p).name in wanted)})
    asset_files = categories["assets"]["files"]
    scoped_assets = {}
    for sh in slice_shots:
        # The asset record lives on the inner shot object in
        # the packaged data.json (the segment entry carries
        # only {shot, from, durFrames}); the entry-level
        # spelling is accepted too (fixture shapes).
        name = (sh.get("asset") or {}).get("file") \
            or ((sh.get("shot") or {}).get("asset")
                or {}).get("file")
        chip = ((sh.get("shot") or {}).get("props")
                or {}).get("source_chip")
        if isinstance(chip, dict) and chip.get("file"):
            key = f"public/img/{chip['file']}"
            scoped_assets[key] = asset_files.get(key)
        if name:
            key = f"public/img/{name}"
            scoped_assets[key] = asset_files.get(key)
        elif (sh.get("shot") or {}).get("template") \
                == "QuoteCard":
            for bank in QUOTE_BACKDROP_FILES:
                key = f"public/img/{bank}"
                scoped_assets[key] = asset_files.get(key)
    inputs["assets"] = _canonical_sha(scoped_assets)
    inputs = {k: inputs[k] for k in INPUT_CATEGORIES}
    return inputs, _canonical_sha(inputs)


def record_build_graph(record_path, categories):
    """Merge the invocation's build-graph enumeration into
    the run record's top-level `build_graph` block (the
    phases list and gate outcomes are left untouched).
    The renderer-env fingerprint's COMPONENTS ride along
    (audit data, not an input): when two jobs' input
    hashes disagree, the record shows WHICH component
    differed instead of leaving a bare hash to guess at
    (post-mortem, smoke run 47101701608)."""
    if record_path is None:
        return
    record = {"phases": []}
    if record_path.exists():
        record = json.loads(record_path.read_text())
    record["build_graph"] = {
        "categories": categories,
        "renderer_env_fingerprint": renderer_env_fingerprint()}
    _write_run_record(record_path, record)


def clean_compare(project, out, segments, chunk_frames,
                  segments_arg, record_path, state_path, force,
                  spec=None):
    """The W2 clean-vs-incremental comparison (Batch 12
    ledger §3.3). When DUE on the trimmed schedule, one
    clean full build (a subprocess full-mode run into
    <out>/.clean-build — empty at start, so no chunk can
    carry) is compared against the incremental segments in
    `out`, DECODED frame for frame. A mismatch blocks
    (exit 1) and is recorded as a cache bug; the scratch
    build is kept for triage. A match advances the
    schedule and the scratch build is removed. A mismatch
    does NOT advance the schedule: the comparison stays
    due until a clean comparison passes under the current
    cache code. Returns the invocation's exit code."""
    entries = []

    def entry(check, outcome, detail, **extra):
        e = {"gate": "clean_compare", "check_id": check,
             "section": "", "outcome": outcome,
             "detail": detail}
        e.update(extra)
        entries.append(e)

    driver = Path(__file__).resolve()
    cache_code = sha256_file(driver)
    state = {"cache_code_sha256": None,
             "comparisons_since_change": 0, "history": []}
    if state_path.exists():
        try:
            state = json.loads(state_path.read_text())
        except (OSError, ValueError) as exc:
            entry("schedule", "ERROR",
                  f"compare state unreadable: {exc}")
            record_gate_outcomes(record_path, entries)
            return 1
    # Batch 16 (Class A, verify-c C7): the schedule's
    # quota counts FULL-SET comparisons only. A subset
    # run (--segments) keeps its own per-subset state
    # and never advances the full schedule — three
    # subset comparisons used to discharge the quota
    # while the full set was never compared once.
    try:
        _all_ids = sorted(
            s["id"] for s in json.loads(
                (Path(project) / "src" / "data.json")
                .read_text())["segments"])
    except (OSError, ValueError, KeyError):
        _all_ids = sorted(s["id"] for s in segments)
    _run_ids = sorted(s["id"] for s in segments)
    is_full_set = _run_ids == _all_ids
    subset_key = None
    sub = None
    if not is_full_set:
        subset_key = ",".join(_run_ids)
        sub = state.setdefault("subsets", {}).setdefault(
            subset_key,
            {"cache_code_sha256": None,
             "comparisons_since_change": 0,
             "inputs_sha256": None})
    count = int((sub if sub is not None else state)
                .get("comparisons_since_change") or 0)
    code_changed = (sub if sub is not None else state) \
        .get("cache_code_sha256") != cache_code
    # v2.11 Batch 15 (Hark H3): the schedule re-arms on
    # ANY input-category change, not only on driver
    # bytes — the comparison exists to catch a cache
    # that serves stale chunks, and the cache keys on
    # the input categories, so a templates/data/fonts/
    # limits/assets/encoder change is exactly the event
    # the schedule must not sleep through. The state
    # records the category set it last compared under;
    # a state written before this batch carries none and
    # simply arms on its first recorded comparison.
    categories_now = enumerate_inputs(project)
    inputs_now = {name: cat["sha256"]
                  for name, cat in categories_now.items()}
    _data_p = Path(project) / "src" / "data.json"
    inputs_now["data"] = sha256_file(_data_p) \
        if _data_p.is_file() else None
    recorded_inputs = (sub if sub is not None else state) \
        .get("inputs_sha256")
    inputs_changed = recorded_inputs is not None \
        and recorded_inputs != inputs_now
    due = bool(force) or code_changed or inputs_changed \
        or count < CLEAN_COMPARE_PUBLISHES
    if not due:
        entry("schedule", "NOT_APPLICABLE",
              f"clean comparison not due: {count} comparison(s) "
              f"recorded under the current cache code and "
              f"input set (trimmed schedule: the first "
              f"{CLEAN_COMPARE_PUBLISHES} publishes after the "
              f"round / after a cache-code or input-category "
              f"change)")
        record_gate_outcomes(record_path, entries)
        print("clean comparison: not due on the trimmed "
              "schedule — no build run")
        return 0
    why = ("forced by --force" if force else
           "the cache code changed since the last recorded "
           "comparison" if code_changed else
           "an input category changed since the last "
           "recorded comparison (Batch 15 re-arm)"
           if inputs_changed else
           f"comparison {count + 1} of the first "
           f"{CLEAN_COMPARE_PUBLISHES} on the trimmed schedule")
    entry("schedule", "PASS",
          f"clean comparison due ({why}); its cost is one "
          f"extra clean full build")
    scratch = out / ".clean-build"
    if scratch.exists():
        shutil.rmtree(scratch)
    scratch.mkdir(parents=True)
    cmd = [sys.executable, str(driver),
           "--project", str(project), "--out", str(scratch),
           "--chunk-frames", str(chunk_frames),
           "--record", str(scratch / "run-record.json")]
    if segments_arg:
        cmd += ["--segments", segments_arg]
    # v2.11 Batch 17 (B17-7, A-5 limb 2): the caller's
    # spec reaches the clean build too — the comparison
    # used to drop --spec here, so the clean build
    # judged its chunks against the default spec while
    # the incremental build bound another.
    if spec:
        cmd += ["--spec", spec]
    r = run(cmd)
    if r.returncode != 0:
        print_full_output("clean-build", r)
        entry("clean-build", "FAIL",
              "the clean full build failed — the comparison "
              "did not run (a build failure, not a cache "
              "verdict); the schedule is not advanced")
        record_gate_outcomes(record_path, entries)
        return 1
    mismatch = False
    digests = {}
    for seg in segments:
        sid = seg["id"]
        inc_path = out / f"{sid}.mp4"
        clean_path = scratch / f"{sid}.mp4"
        inc = _framemd5_decoded(inc_path) \
            if inc_path.exists() else None
        clean = _framemd5_decoded(clean_path) \
            if clean_path.exists() else None
        if inc is None or clean is None:
            entry(f"frames:{sid}", "FAIL",
                  "the segment is missing or undecodable in "
                  "one of the builds — the comparison cannot "
                  "run for it")
            mismatch = True
            continue
        digests[sid] = {"incremental": _canonical_sha(inc),
                        "clean": _canonical_sha(clean)}
        if inc == clean:
            entry(f"frames:{sid}", "PASS",
                  f"{len(inc)} decoded frames bit-identical "
                  f"between the incremental and clean builds")
        else:
            first = next(
                (i for i, (a, b) in enumerate(zip(inc, clean))
                 if a != b), min(len(inc), len(clean)))
            entry(f"frames:{sid}", "FAIL",
                  f"frame {first} differs between the "
                  f"incremental and clean builds ({len(inc)} "
                  f"vs {len(clean)} frames) — the incremental "
                  f"output is not what a clean build produces",
                  first_diff_frame=first)
            mismatch = True
    record_gate_outcomes(record_path, entries)
    stamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    state.setdefault("history", [])
    if mismatch:
        state["history"].append({
            "at": stamp, "result": "MISMATCH — CACHE BUG",
            "detail": "the incremental build disagrees with "
                      "a clean build; publish is blocked, "
                      "the schedule is NOT advanced, and the "
                      "clean build is kept for triage at "
                      + str(scratch),
            "frame_digests": digests})
        state_path.parent.mkdir(parents=True, exist_ok=True)
        state_path.write_bytes(
            (json.dumps(state, indent=1) + "\n").encode("utf-8"))
        print("clean comparison: MISMATCH — cache bug; "
              "publish blocked")
        return 1
    # The counters advance on the state this run
    # belongs to: the full schedule for a full-set
    # comparison, the subset's own record otherwise
    # (Batch 16, C7). A subset MATCH never discharges
    # the full quota.
    target = sub if sub is not None else state
    target["cache_code_sha256"] = cache_code
    # a comparison under a CHANGED code or input set is
    # comparison 1 of the new set's schedule, not a
    # continuation of the old count (Batch 15, H3).
    target["comparisons_since_change"] = \
        1 if (code_changed or inputs_changed) else count + 1
    target["inputs_sha256"] = inputs_now
    state["history"].append({
        "at": stamp, "result": "MATCH",
        "detail": f"comparison "
                  f"{target['comparisons_since_change']} "
                  f"({'full set' if is_full_set else 'subset ' + str(subset_key)}) "
                  f"under cache code {cache_code[:12]}…",
        "frame_digests": digests})
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_bytes(
        (json.dumps(state, indent=1) + "\n").encode("utf-8"))
    shutil.rmtree(scratch)
    print("clean comparison: the incremental build equals "
          "the clean build, frame for frame")
    return 0


def stream_copy_concat(files, dest, listfile):
    """Concatenate `files` into `dest` by ffmpeg stream copy
    through a concat listfile (written as exact bytes — ffmpeg
    reads them as-is, K2a W-14). Returns the ffmpeg result."""
    listfile.write_bytes(
        "".join(f"file '{f}'\n" for f in files).encode("utf-8"))
    r = run(["ffmpeg", "-y", "-f", "concat", "-safe", "0",
             "-i", str(listfile), "-c", "copy", str(dest)])
    listfile.unlink()
    return r


def verify_joined_segment(seg, parts, files, evidence, dest, fps):
    """The post-join proof set for one joined segment (v2.11,
    W1): GLOBAL checks only — nothing here re-derives a
    property a chunk job already proved about its chunk.

    `evidence` is the plan-ordered list of (record, hashes)
    pairs from load_chunk_evidence. Returns gate_outcomes
    entries (gate join_proof): packet-identity (the joined
    packet stream IS the chunks' packet streams, with one
    named parameter-set exception per seam), seams (the
    decoded frames at each boundary are the chunks' frames,
    and the packet timeline is gapless), container (probe,
    counts and duration agree with the evidence)."""
    seg_id = seg["id"]
    entries = []

    def entry(check, outcome, detail, **extra):
        e = {"gate": "join_proof", "check_id": f"{seg_id}:{check}",
             "section": "", "outcome": outcome, "detail": detail}
        e.update(extra)
        entries.append(e)

    expected_hashes = [h for _rec, hs in evidence for h in hs]
    n_seams = len(evidence) - 1
    # Phase 2 (2026-12-26): every extraction this proof
    # set reads is independent of the others (one file,
    # one ffmpeg/ffprobe call each), so they are fetched
    # up front on a pool — wave 1 the packet tables (ONE
    # ffprobe per file, replacing the three per-file
    # probes), the parameter sets, the boundary-frame
    # hashes and the stream probe; wave 2 the packet-hash
    # lists that are ordered by those tables. The checks
    # below consume the results in their original order
    # with their original rules, so every entry, detail
    # and refusal is the serial proof's.
    bounds = []
    acc_frames = 0
    for part in parts[:-1]:
        acc_frames += part["frames"]
        bounds.append(acc_frames)
    _w1 = {("table", None): (packet_table, dest),
           ("ps", None): (parameter_sets, dest),
           ("head1", None): (lambda d: head_frame_hashes(d, 1),
                             dest),
           ("head1", 0): (lambda d: head_frame_hashes(d, 1),
                          files[0]),
           ("stream", None): (probe_stream, dest)}
    for k, f in enumerate(files):
        _w1[("table", k)] = (packet_table, f)
        _w1[("ps", k)] = (parameter_sets, f)
    for k, s_frame in enumerate(bounds):
        _w1[("tail2", k)] = (lambda d: tail_frame_hashes(d, 2),
                             files[k])
        _w1[("head2", k + 1)] = (lambda d: head_frame_hashes(d, 2),
                                 files[k + 1])
        if s_frame >= 2:
            _w1[("win", k)] = (
                lambda d, s_frame=s_frame: window_frame_hashes(
                    d, s_frame - 2, 4, fps), dest)
    _k1 = list(_w1)
    _got = dict(zip(_k1, _pmap(lambda key: _w1[key][0](_w1[key][1]),
                               _k1)))
    _w2 = {("hash", None): (packet_hashes, dest,
                            _got[("table", None)]),
           ("norm", None): (packet_hashes_normalised, dest,
                            _got[("table", None)])}
    for k, f in enumerate(files):
        _w2[("norm", k)] = (packet_hashes_normalised, f,
                            _got[("table", k)])
    _k2 = list(_w2)
    _got.update(zip(_k2, _pmap(
        lambda key: _w2[key][0](_w2[key][1], _w2[key][2]), _k2)))
    actual_hashes = _got[("hash", None)]
    # §H (F3): keyframe PAYLOADS bind through the
    # normalised hashes — the joined file's computed
    # live, each chunk's computed live from its file.
    actual_norm = _got[("norm", None)]
    expected_norm = []
    norm_ok = actual_norm is not None
    if norm_ok:
        for k, f in enumerate(files):
            nh = _got[("norm", k)]
            if nh is None:
                norm_ok = False
                break
            expected_norm.extend(nh)

    # --- packet identity ------------------------------------
    # Model (probe §1.5, as corrected by PM-B11-1 and the
    # E10 replay): when the mp4 muxer writes a stream copy,
    # it re-homes the parameter sets in EVERY keyframe
    # packet — a fixed byte insertion, the SAME size delta
    # for every keyframe in the segment (measured: +41 B on
    # the fixture encodes, +43 B on the E10 replay encodes;
    # packet count unchanged, decoded frames bit-exact).
    # Every non-keyframe packet is bit-identical, in order.
    #
    # v2.11 Batch 15 (§H, F3) — the size-delta exemption
    # is RETIRED: it proved a keyframe packet's SIZE, not
    # its content (the opencode repro flipped 200 bytes
    # inside a mid-chunk keyframe packet, size unchanged,
    # and every proof passed while 14 decoded frames
    # differed). Keyframe packets now bind by NORMALISED
    # hash (SPS/PPS stripped — packet_hashes_normalised):
    # the re-homed parameter sets are exactly those
    # units, so the honest join still verifies, and any
    # other payload byte flips the hash. Non-keyframe
    # packets keep the exact evidence-hash comparison.
    # All three lists (hashes, normalised hashes, layout)
    # are in pts order — one packet per index.
    joined_layout = packet_layout(dest, _got[("table", None)])
    chunk_layout = []
    layout_ok = joined_layout is not None
    if layout_ok:
        for k, f in enumerate(files):
            lay = packet_layout(f, _got[("table", k)])
            if lay is None:
                layout_ok = False
                break
            chunk_layout.extend(lay)
    if actual_hashes is None or not layout_ok or not norm_ok:
        entry("packet-identity", "FAIL",
              "packet hash, normalised hash or layout "
              "extraction failed on the joined file or a "
              "chunk — the proof fails closed (the retired "
              "size-delta exemption is not a fallback)")
    elif len(actual_hashes) != len(expected_hashes) \
            or len(joined_layout) != len(chunk_layout) \
            or len(actual_norm) != len(expected_norm):
        entry("packet-identity", "FAIL",
              f"joined packet count {len(actual_hashes)} != "
              f"the chunks' {len(expected_hashes)}",
              seam_exceptions=n_seams)
    else:
        bad = []
        key_bad = []
        flag_bad = []
        n_key = 0
        for i, (a, b) in enumerate(
                zip(actual_hashes, expected_hashes)):
            j_size, j_key = joined_layout[i]
            c_size, c_key = chunk_layout[i]
            if j_key != c_key:
                flag_bad.append(i)
            if j_key:
                n_key += 1
                if actual_norm[i] != expected_norm[i]:
                    key_bad.append(i)
            elif a != b:
                bad.append(i)
        if bad or flag_bad or key_bad:
            why = []
            if bad:
                why.append(f"{len(bad)} non-keyframe packet(s) "
                           f"differ from the chunk evidence "
                           f"(first at packet {bad[0]})")
            if key_bad:
                why.append(f"{len(key_bad)} keyframe packet(s) "
                           f"differ from the chunks under the "
                           f"parameter-set-stripped hash (first "
                           f"at packet {key_bad[0]}) — a payload "
                           f"edit, not re-homing")
            if flag_bad:
                why.append(f"keyframe flags disagree at "
                           f"{len(flag_bad)} position(s) (first "
                           f"at packet {flag_bad[0]})")
            entry("packet-identity", "FAIL",
                  "; ".join(why) + " — the join did not "
                  "stream-copy the chunks",
                  seam_exceptions=n_seams,
                  keyframe_exceptions=n_key)
        else:
            entry("packet-identity", "PASS",
                  "joined packet stream identical to the "
                  f"chunks' (non-keyframe packets bit-exact; "
                  f"{n_key} keyframe packet(s) identical "
                  f"under the parameter-set-stripped hash — "
                  f"the re-homing is the only difference the "
                  f"normalisation absorbs; {n_seams} seam(s))",
                  seam_exceptions=n_seams,
                  keyframe_exceptions=n_key)

    # --- seams: boundary frames + gapless timeline ----------
    seam_problems = []
    # The first chunk's head packet is exempted from packet
    # identity (above), so its frame is proven here, decoded:
    first_joined = _got[("head1", None)]
    first_chunk = _got[("head1", 0)]
    if first_joined is None or first_chunk is None:
        seam_problems.append("first frame unmeasurable")
    elif first_joined != first_chunk:
        seam_problems.append(
            "the joined file's first frame is not the first "
            "chunk's first frame")
    timeline = packet_timeline(dest, _got[("table", None)])
    for k, s_frame in enumerate(bounds):
        tail = _got[("tail2", k)]
        head = _got[("head2", k + 1)]
        win = _got.get(("win", k)) if s_frame >= 2 else None
        if tail is None or head is None or win is None:
            seam_problems.append(
                f"seam at frame {s_frame}: boundary frames "
                f"unmeasurable")
        elif win != [tail[0], tail[1], head[0], head[1]]:
            seam_problems.append(
                f"seam at frame {s_frame}: the joined frames "
                f"at the boundary are not the chunks' frames")
    if timeline is None:
        seam_problems.append("packet timeline unmeasurable")
    else:
        tb = evidence[0][0]["probe"].get("time_base") or ""
        try:
            num, den = (int(x) for x in tb.split("/"))
            step = den // (num * fps) if num and fps else None
            if step is None or den % (num * fps):
                raise ValueError(tb)
        except (ValueError, ZeroDivisionError):
            step = None
        if step is None:
            seam_problems.append(
                f"frame step underivable from time_base {tb!r}")
        else:
            bad_steps = [i for i in range(len(timeline) - 1)
                         if timeline[i + 1][0] - timeline[i][0]
                         != step]
            if bad_steps:
                i = bad_steps[0]
                seam_problems.append(
                    f"timeline step at packet {i} is "
                    f"{timeline[i + 1][0] - timeline[i][0]}, "
                    f"expected {step} (one frame)"
                    + (" — at a chunk seam"
                       if i + 1 in set(bounds) else ""))
    if seam_problems:
        entry("seams", "FAIL", "; ".join(seam_problems))
    else:
        entry("seams", "PASS",
              f"{len(bounds)} seam(s) frame-exact; packet "
              f"timeline gapless over {seg['frames']} frames")

    # --- chunk contract (Batch 17, B17-7b) ------------
    # The FULL contract tuple — codec, profile, LEVEL,
    # pixel format, colour tags, dimensions, sample
    # aspect ratio, rate, time base and the parameter-
    # set digest, all from the chunks' verified
    # evidence probes — must be IDENTICAL across every
    # chunk of the segment (ordered equality, one
    # tuple), and the joined file's own measured tuple
    # must equal it. Batch 16 compared only a subset
    # against the first chunk, so a chunk at a
    # different level or with a re-used PPS joined
    # silently (DuckA-F9).
    _CONTRACT_KEYS = ("codec_name", "profile", "level",
                      "pix_fmt", "color_primaries",
                      "color_transfer", "color_space",
                      "width", "height",
                      "sample_aspect_ratio",
                      "avg_frame_rate", "time_base",
                      "parameter_sets_sha256")
    _tuples = [tuple((ev.get("probe") or {}).get(k)
                     for k in _CONTRACT_KEYS)
               for ev, _ in evidence]
    _contract_ok = bool(_tuples) and all(
        t == _tuples[0] for t in _tuples)
    if not _contract_ok:
        entry("chunk-contract", "FAIL",
              "the chunks' contract tuples (codec, "
              "profile, level, pix_fmt, colour, dims, "
              "sample aspect ratio, rate, time base, "
              "parameter sets) are not identical across "
              "the segment — a substituted or "
              "re-parameterised chunk cannot join "
              "(v2.11 Batch 17, B17-7)")
    else:
        entry("chunk-contract", "PASS",
              "one contract tuple across "
              f"{len(_tuples)} chunk(s): level "
              f"{_tuples[0][2]}, SAR {_tuples[0][9]}, "
              "parameter sets bound per chunk")

    # --- parameter sets (Batch 16, Class A; Batch 17
    # equality) ---------------------------------------
    # The stripped-hash keyframe proof absorbs the
    # parameter sets' re-homing; the sets' CONTENT is
    # bound here. Batch 16 compared the joined file
    # against the UNION of the chunks' sets — a chunk
    # re-using another chunk's PPS (its own lost)
    # still satisfied the union. Batch 17: every
    # chunk's measured set must EQUAL the first
    # chunk's, and the joined file must equal it too.
    joined_ps = _got[("ps", None)]
    chunk_ps = None
    ps_ok = joined_ps is not None
    if ps_ok:
        for k, f in enumerate(files):
            one = _got[("ps", k)]
            if one is None:
                ps_ok = False
                break
            if chunk_ps is None:
                chunk_ps = one
            elif one != chunk_ps:
                ps_ok = False
                break
    if not ps_ok:
        entry("parameter-sets", "FAIL",
              "parameter-set extraction failed, or the "
              "chunks' SPS/PPS sets are not all equal — "
              "the proof fails closed (v2.11 Batch 17, "
              "B17-7)")
    elif joined_ps != chunk_ps:
        entry("parameter-sets", "FAIL",
              "the joined file's SPS/PPS set differs "
              "from the chunks' common set — the "
              "parameter sets were substituted, not "
              "re-homed (v2.11 Batch 16, Class A)")
    else:
        entry("parameter-sets", "PASS",
              f"{len(joined_ps)} parameter set(s) "
              "identical between the chunks and the "
              "joined file")

    # --- container ------------------------------------------
    stream = _got[("stream", None)]
    rec0 = evidence[0][0]["probe"]
    if stream is None:
        entry("container", "FAIL", "joined stream probe failed")
    else:
        mism = [k for k in ("codec_name", "profile", "level",
                            "pix_fmt",
                            "color_primaries", "color_transfer",
                            "color_space", "avg_frame_rate",
                            "sample_aspect_ratio")
                if stream.get(k) != rec0.get(k)]
        count_ok = actual_hashes is not None and \
            len(actual_hashes) == seg["frames"]
        _want = render_dims(seg["w"], seg["h"])
        dims_ok = (stream.get("width"), stream.get("height")) == \
            _want
        # Batch 16 (Class A, verify-e E5): EVERY chunk's
        # evidence dims must agree with the segment's
        # declared dims — the mixed-resolution join
        # (each chunk valid under its own evidence, the
        # segment silently the first chunk's size)
        # passed because only the joined stream was
        # ever compared.
        ev_dims_bad = [i for i, (rec, _hs) in enumerate(
            evidence)
            if (rec["probe"].get("width"),
                rec["probe"].get("height")) !=
            _want]
        if mism or not count_ok or not dims_ok or ev_dims_bad:
            entry("container", "FAIL",
                  f"joined container disagrees with the chunk "
                  f"evidence (fields {mism}; packet count "
                  f"{None if actual_hashes is None else len(actual_hashes)}"
                  f" vs {seg['frames']} frames; dims "
                  f"{stream.get('width')}x{stream.get('height')} "
                  f"vs {_want[0]}x{_want[1]}; chunk evidence "
                  f"dims disagreeing at {ev_dims_bad})")
        else:
            entry("container", "PASS",
                  "container, counts and duration agree with "
                  "the chunk evidence")
    return entries


def mux_command(video_in, audio_in, dest):
    """ffmpeg argv muxing the baked audio into the assembled
    film — stream copy for BOTH streams, and the OQ-11
    ruling's container: +faststart (moov before mdat) and
    -use_editlist 0 (no edit list is written — the inputs
    arrive elst-free: the video's edit list is stripped
    by the assembly's rewrap and the audio's head
    trim is baked into its samples by the ADTS bake;
    v2.11 Batch 15, item A / R-B13-1). -copyts is load-
    bearing (PM-B15-6): without it the CLI's start-time
    correction shifts the timestamp-less ADTS audio to
    align with the video's 66.7 ms head offset and the
    muxer folds that shift into the first audio packet's
    duration (4224 samples instead of 1024), inflating
    the audio stream's duration past the parity bound.
    The signature is unchanged (Batch 11's seam)."""
    return ["ffmpeg", "-y", "-v", "error", "-copyts",
            "-i", str(video_in),
            "-i", str(audio_in), "-map", "0:v", "-map", "1:a",
            "-c", "copy", "-use_editlist", "0",
            "-movflags", "+faststart", str(dest)]


def _retime_video_start_zero(path):
    """Re-time the delivered file's video presentation
    start to zero, in place (v2.11 Batch 16, re-check
    B1). A sample's presentation time is its DTS
    (cumulative stts) plus its ctts composition
    offset; the stream's start_time is the MINIMUM
    of that sum over samples (measured on this
    assembly's own output: 1024 at timescale 15360
    = the 66.7 ms B1 offset — the concat+strip
    normalised the segments' negative DTS to zero
    and the encoder delay landed in the offsets).
    Subtracting that minimum from every composition
    offset moves the presentation start to exactly
    zero. Decode times, packet bytes, box sizes and
    the presentation span are untouched. Offsets
    that go negative are why ctts has a version 1:
    the box is rewritten as version 1 (signed
    offsets — the standard form for this), with the
    run-length structure unchanged (subtracting a
    constant preserves which offsets are equal, so
    the box size cannot change). Returns
    (ok, detail); a ctts/stts whose entries do not
    cover the same sample count, or an unknown box
    version, fails closed."""
    import struct as _struct
    # Phase 2 (2026-12-26): only the moov box is read. The
    # whole film used to be read into memory (read_bytes —
    # a multi-GB spike on a full episode) although every
    # box this rewrite touches lives inside moov; the top
    # level is walked by header reads, and the patch
    # offset is rebased onto the file.
    try:
        _fsize = os.path.getsize(path)
        with open(path, "rb") as _fh:
            _pos = 0
            _moov = None
            while _pos + 8 <= _fsize:
                _fh.seek(_pos)
                _h = _fh.read(16)
                if len(_h) < 8:
                    break
                _size, _typ = _struct.unpack(">I4s", _h[:8])
                _hdr = 8
                if _size == 1:
                    if len(_h) < 16:
                        break
                    _size = _struct.unpack(">Q", _h[8:16])[0]
                    _hdr = 16
                elif _size == 0:
                    _size = _fsize - _pos
                if _size < _hdr:
                    break
                if _typ == b"moov":
                    _moov = (_pos, _size, _hdr)
                    break
                _pos += _size
            if _moov is None:
                return False, "no moov box"
            _fh.seek(_moov[0])
            data = _fh.read(_moov[1])
    except OSError as exc:
        return False, f"cannot read the film: {exc}"
    if len(data) != _moov[1]:
        return False, "the moov box is truncated"
    base = _moov[0]

    def boxes(start, end):
        pos = start
        while pos + 8 <= end:
            size, typ = _struct.unpack(
                ">I4s", data[pos:pos + 8])
            hdr = 8
            if size == 1:
                size = _struct.unpack(
                    ">Q", data[pos + 8:pos + 16])[0]
                hdr = 16
            elif size == 0:
                size = end - pos
            yield typ, pos, size, hdr
            pos += size

    def find(start, end, want_path):
        for typ, pos, size, hdr in boxes(start, end):
            if typ == want_path[0]:
                if len(want_path) == 1:
                    return pos, size, hdr
                inner = pos + hdr + (
                    4 if typ == b"meta" else 0)
                got = find(inner, pos + size,
                           want_path[1:])
                if got is not None:
                    return got
        return None

    moov = (0, len(data), _moov[2])
    video_trak = None
    for typ, pos, size, hdr in boxes(moov[0] + moov[2],
                                     moov[0] + moov[1]):
        if typ != b"trak":
            continue
        hdlr = find(pos + hdr, pos + size,
                    [b"mdia", b"hdlr"])
        if hdlr is None:
            continue
        hbody = hdlr[0] + hdlr[2]
        if data[hbody + 8:hbody + 12] == b"vide":
            video_trak = (pos, size, hdr)
            break
    if video_trak is None:
        return False, "no video track"
    tpos, tsize, thdr = video_trak
    stts = find(tpos + thdr, tpos + tsize,
                [b"mdia", b"minf", b"stbl", b"stts"])
    ctts = find(tpos + thdr, tpos + tsize,
                [b"mdia", b"minf", b"stbl", b"ctts"])
    if stts is None:
        return False, "the video track carries no stts"
    if ctts is None:
        return True, ("the video track carries no "
                      "ctts — its presentation already "
                      "starts at its decode start")

    def entries_of(box, signed):
        pos, size, hdr = box
        body = pos + hdr
        version = data[body]
        count = _struct.unpack(
            ">I", data[body + 4:body + 8])[0]
        out = []
        off = body + 8
        for _ in range(count):
            c, v = _struct.unpack(
                ">Ii" if signed else ">II",
                data[off:off + 8])
            out.append((c, v))
            off += 8
        if off != pos + size:
            raise ValueError("entries do not fill "
                             "the box")
        return version, out

    try:
        _, stts_entries = entries_of(stts, False)
        ctts_version, ctts_entries = entries_of(
            ctts, ctts_signed := (data[ctts[0]
                                       + ctts[2]] == 1))
    except (ValueError, _struct.error) as exc:
        return False, f"timing box parse failed: {exc}"
    if ctts_version not in (0, 1):
        return False, (f"ctts version {ctts_version} "
                       "— refusing to rewrite a box "
                       "version this writer does not "
                       "know")
    dts = []
    acc = 0
    for c, delta in stts_entries:
        for _ in range(c):
            dts.append(acc)
            acc += delta
    offsets = []
    for c, o in ctts_entries:
        offsets.extend([o] * c)
    if len(offsets) != len(dts):
        return False, (f"ctts covers {len(offsets)} "
                       f"samples, stts {len(dts)} — "
                       "refusing a partial rewrite")
    shift = min(d + o for d, o in zip(dts, offsets))
    if shift == 0:
        return True, ("the video presentation "
                      "already starts at zero")
    if shift < 0:
        return False, (f"the video presentation "
                       f"starts at {shift} (before "
                       "the decode start) — refusing")
    pos, size, hdr = ctts
    patched = bytearray(data[pos:pos + size])
    patched[hdr] = 1  # ctts version 1: signed offsets
    off = hdr + 8
    for c, o in ctts_entries:
        _struct.pack_into(">I", patched, off, c)
        _struct.pack_into(">i", patched, off + 4,
                          o - shift)
        off += 8
    with open(path, "r+b") as fh:
        fh.seek(base + pos)
        fh.write(bytes(patched))
    return True, (f"video presentation start re-timed "
                  f"to zero (shift {shift} in media "
                  f"timescale units subtracted from "
                  f"every ctts offset over "
                  f"{len(dts)} samples; ctts now "
                  "version 1)")


def _decode_audio_pcm(src, dest_wav, presented=False):
    """Decode src's audio to 48 kHz mono s16 WAV. Returns
    the sample count, or None on failure.

    presented=True decodes the CONTAINER timeline
    (Batch 17, B17-9 / Hark T-3): container timing —
    a stts gap, an empty edit's dwell — becomes real
    silence at its presented position instead of
    being stripped or dropped by the plain decode,
    so content keeps the position the file's own
    clock declares and the caller's length check
    judges the presented length. The compensation
    threshold is pinned at 1 ms, as in
    final_gates' presentation decode: the 0.1 s
    default would squeeze a 50–100 ms gap out of
    existence. WAV sources carry no container
    timing and decode identically either way."""
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(src),
           "-map", "0:a", "-ac", "1", "-ar", "48000"]
    if presented:
        # -copyts: without it the CLI normalises
        # the output by the stream start_time and
        # a head dwell (empty edit) never becomes
        # samples — see final_gates._decode_pcm.
        cmd += ["-copyts", "-af",
                "aresample=async=1:"
                "min_hard_comp=0.001:first_pts=0"]
    cmd += ["-c:a", "pcm_s16le", str(dest_wav)]
    r = run(cmd)
    if r.returncode != 0 or not Path(dest_wav).exists():
        return None
    import wave
    try:
        with wave.open(str(dest_wav), "rb") as w:
            if w.getframerate() != 48000 or w.getnchannels() != 1:
                return None
            return w.getnframes()
    except (OSError, EOFError):
        return None


def _adts_drop_first_frame(adts_path, out_path):
    """Drop frame 0 (the encoder's priming frame) from a
    raw ADTS stream by walking its 7-byte headers.
    Returns the number of frames written, or None."""
    data = Path(adts_path).read_bytes()
    pos = 0
    frames = []
    while pos + 7 <= len(data):
        if data[pos] != 0xFF or (data[pos + 1] & 0xF0) != 0xF0:
            return None
        flen = ((data[pos + 3] & 0x3) << 11) \
            | (data[pos + 4] << 3) | (data[pos + 5] >> 5)
        if flen < 7 or pos + flen > len(data):
            return None
        frames.append(data[pos:pos + flen])
        pos += flen
    if pos != len(data) or len(frames) < 2:
        return None
    Path(out_path).write_bytes(b"".join(frames[1:]))
    return len(frames) - 1


# The bake's cut/pad tolerance: 0.15 s at 48 kHz. An
# honest master's edit-list decode lands within a
# couple of AAC frames of the plan; 0.328 s of
# missing audio (re-check D4's measurement) is not
# residue, it is a short master. Mechanism constant
# of the bake, like the priming-frame drop below.
BAKE_TOLERANCE_SAMPLES = 7200


# The cut guard's silence line mirrors the deliverable
# spec's silence.noise_db (-50 dBFS, the level final_gates'
# silencedetect calls silence); a test pins the two equal.
BAKE_CUT_SILENCE_DBFS = -50.0
BAKE_CUT_WINDOW_SAMPLES = 480  # 10 ms at 48 kHz


def _cut_tail_loudness(tail_bytes):
    """None when the s16le mono PCM about to be cut is
    silent — every 10 ms window's RMS at or under
    BAKE_CUT_SILENCE_DBFS — else (offset_s, dBFS) of the
    first window above the line."""
    import array as _array
    import math as _math
    pcm = _array.array("h")
    pcm.frombytes(tail_bytes[:len(tail_bytes) // 2 * 2])
    if sys.byteorder == "big":
        pcm.byteswap()
    line = 32768.0 * (10 ** (BAKE_CUT_SILENCE_DBFS / 20.0))
    win = BAKE_CUT_WINDOW_SAMPLES
    for start in range(0, len(pcm), win):
        chunk = pcm[start:start + win]
        rms = _math.sqrt(sum(v * v for v in chunk) / len(chunk))
        if rms > line:
            return (start / 48000.0,
                    20 * _math.log10(rms / 32768.0))
    return None


def bake_master_audio(audio_master, want_samples, work):
    """The R-B13-1 bake: decode the master honouring its
    edit list (the presented timeline — the head trim
    becomes REAL samples, not an elst instruction), cut
    or pad the PCM to the plan's exact sample count,
    encode ONE AAC-LC 256k generation to raw ADTS and
    drop the priming frame. What remains presents
    exactly the timeline when muxed with -use_editlist 0.
    Returns (adts_path, detail) or (None, detail)."""
    work = Path(work)
    pcm = work / ".bake-master.wav"
    n = _decode_audio_pcm(audio_master, pcm,
                          presented=True)
    if n is None:
        return None, "the audio master does not decode"
    # Batch 17 (B17-9 / T-3): the length check below
    # cannot see a mid-file timestamp gap — measured
    # on this ffmpeg, a 1.0 s stts gap leaves the
    # PRESENTED total within a few hundred samples
    # of honest (the plain decode drops about the
    # gap's worth of samples instead), while every
    # sound after the gap sits a full gap late on
    # the presented timeline. The master's two
    # timelines must AGREE: decode plainly as well
    # and refuse a master whose container clock and
    # whose samples tell different stories, exactly
    # as the sync leg refuses it. An honest master's
    # residue (AAC priming) is a frame or two, far
    # inside the same tolerance the length check
    # uses.
    plain_wav = work / ".bake-master-plain.wav"
    n_plain = _decode_audio_pcm(audio_master,
                                plain_wav)
    if n_plain is None:
        return None, "the audio master does not decode"
    if abs(n_plain - n) > BAKE_TOLERANCE_SAMPLES:
        return None, (
            f"the audio master's two timelines "
            f"disagree: {n_plain} samples plain vs "
            f"{n} presented — its container clock "
            f"declares timing its samples do not "
            f"carry (a timestamp gap or edit), "
            f"beyond the bake tolerance "
            f"({BAKE_TOLERANCE_SAMPLES / 48000.0:.2f}s"
            "), refusing to bake a master whose "
            "sounds would sit at positions the plan "
            "never declared")
    import wave
    with wave.open(str(pcm), "rb") as w:
        frames = w.readframes(w.getnframes())
    if n != want_samples:
        # Batch 16 (re-check D4): the cut/pad is a
        # TOLERANCE mechanism, not a repair — it exists
        # for the sub-frame residue of an honest
        # master's edit-list decode (an AAC master's
        # priming/GAPLESS residue is <= ~2 frames).
        # A master presenting materially MORE or LESS
        # audio than the plan (measured: 0.328 s short
        # on a 12 s plan) is a broken input: padding it
        # with silence — or cutting real narration —
        # and reporting PASS ships a film whose sound
        # does not cover its pictures. Refuse.
        delta = n - want_samples
        if abs(delta) > BAKE_TOLERANCE_SAMPLES:
            return None, (
                f"the audio master presents {n} samples "
                f"against the plan's {want_samples} — "
                f"{abs(delta) / 48000.0:.3f}s "
                f"{'short' if delta < 0 else 'over'}; "
                "beyond the bake tolerance "
                f"({BAKE_TOLERANCE_SAMPLES / 48000.0:.2f}s"
                "), refusing to cut or pad real audio "
                "into place")
        if n > want_samples:
            # Phase 2 (2026-12-26): a cut inside the
            # tolerance is only for the silent residue of
            # an honest master (AAC priming / gapless
            # padding). Cutting real sound — narration
            # running past the plan's end — is refused,
            # never trimmed into place: the samples about
            # to be dropped must be silent by the
            # deliverable's own silence definition.
            loud = _cut_tail_loudness(frames[want_samples * 2:])
            if loud is not None:
                at_s, level = loud
                return None, (
                    f"the audio master presents {n} samples "
                    f"against the plan's {want_samples}; the "
                    f"{(n - want_samples) / 48000.0:.3f}s it "
                    f"would cut is not silent (a "
                    f"{BAKE_CUT_WINDOW_SAMPLES}-sample window "
                    f"at +{at_s:.3f}s past the plan's end "
                    f"measures {level:.1f} dBFS RMS, above "
                    f"the {BAKE_CUT_SILENCE_DBFS:.0f} dBFS "
                    f"silence line) — refusing to truncate "
                    f"real sound within the bake tolerance")
            frames = frames[:want_samples * 2]
        else:
            frames = frames + b"\x00" * ((want_samples - n) * 2)
    cut = work / ".bake-cut.wav"
    with wave.open(str(cut), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(48000)
        w.writeframes(frames)
    adts = work / ".bake-full.adt"
    r = run(["ffmpeg", "-y", "-v", "error", "-i", str(cut),
             "-map", "0:a", "-c:a", "aac", "-profile:a",
             "aac_low", "-b:a", "256k", "-ar", "48000",
             "-ac", "1", "-f", "adts", str(adts)])
    if r.returncode != 0 or not adts.exists():
        return None, "the bake encode failed"
    baked = work / ".bake-audio.adt"
    nframes = _adts_drop_first_frame(adts, baked)
    if nframes is None:
        return None, "the ADTS priming-frame drop failed"
    return baked, (f"master decoded honouring its edit "
                   f"list ({n} samples), cut/padded to the "
                   f"plan's {want_samples}, one AAC-LC 256k "
                   f"generation, priming frame dropped "
                   f"({nframes} frames remain)")


def assemble_final(out, segments, joined, audio_master,
                   record_path, fps=30, spec_dims=None,
                   gate_trio_bound=False):
    """Assemble the final film from the joined segments (in
    data order) plus the audio master, and produce the
    OQ-11 ruling's container (v2.11 Batch 15, item A /
    R-B13-1): the joined video's edit list is stripped
    by a stream-copy rewrap (the load-bearing half of
    the §6.0 recipe — its -output_ts_offset half was
    measured a no-op and dropped, PM-B15-6), the
    master's head trim is BAKED into its samples (one
    AAC generation off the edit-list-honoured decode,
    priming frame dropped), and the mux writes
    +faststart with no edit list.
    Batch 11's streamhash-identity proof is retired with
    the stream copy it proved (CE-B15-A1): placement is
    now proven by final_gates' sync_offset leg on the
    assembled file, and this assembly records the bake
    (assembly:bake) and the container facts
    (assembly:container: packet count, faststart order,
    no elst box anywhere). Returns gate_outcomes entries
    (gate join_proof, check ids assembly:*); the caller
    counts FAIL as blocking."""
    entries = []

    def entry(check, outcome, detail):
        entries.append({"gate": "join_proof",
                        "check_id": f"assembly:{check}",
                        "section": "", "outcome": outcome,
                        "detail": detail})

    # Round 3 #14: clear any stale deliverable BEFORE
    # assembly is attempted — a refused/failed assembly
    # must never leave yesterday's final.mp4 in place
    # for check_render/final_gates to judge as new.
    clear_stale(out / "final.mp4")
    # v2.11 Batch 17 (B17-7a): the CHOKE POINT. Assembly
    # is reachable only through a main() that bound the
    # §H gate trio (shotlist + manifest + preflight
    # record) for THIS invocation — the flag is set by
    # the binding block, never by a CLI switch (the
    # --join-only exemption that let a bare directory of
    # chunks assemble into a final is deleted). Any
    # other caller gets FAIL entries and no final.
    if not gate_trio_bound:
        entry("gate-trio", "FAIL",
              "assembly refused: the §H gate trio "
              "(shotlist + manifest + preflight record) "
              "was not bound for this invocation — "
              "assembly has no unbound path (v2.11 "
              "Batch 17, B17-7)")
        return entries
    # v2.11 Batch 17 (B17-7a, A-2): ONE dims tuple
    # across all joined segments, equal to the
    # resolved spec's media dims when the caller
    # supplies them. Batch 16's E5 refusal lived in
    # verify_joined_segment (per segment); a
    # mixed-resolution SET of segments still assembled
    # into a final here, because nothing compared the
    # segments to each other or to the spec.
    _dims = []
    for _s in segments:
        _st = probe_stream(joined[_s["id"]])
        if _st is None:
            entry("segment-dims", "FAIL",
                  f"joined segment {_s['id']} cannot be "
                  f"probed — assembly refuses")
            return entries
        _dims.append((_st.get("width"),
                      _st.get("height")))
    if len(set(_dims)) != 1:
        entry("segment-dims", "FAIL",
              "the joined segments do not share one "
              f"dimensions tuple: {_dims} — a "
              "mixed-resolution assembly cannot become "
              "the final (v2.11 Batch 17, B17-7)")
        return entries
    if spec_dims is not None \
            and tuple(spec_dims) != _dims[0]:
        entry("segment-dims", "FAIL",
              f"the joined segments are {_dims[0][0]}x"
              f"{_dims[0][1]} but the resolved spec's "
              f"media dims are {spec_dims[0]}x"
              f"{spec_dims[1]} — assembly refuses "
              "(v2.11 Batch 17, B17-7)")
        return entries

    t0 = time.perf_counter()
    seg_files = [joined[s["id"]] for s in segments]
    silent = out / ".assembly-silent.mp4"
    clear_stale(silent)
    if len(seg_files) == 1:
        shutil.copyfile(seg_files[0], silent)  # streamed (Phase 2A)
        concat_rc = 0
    else:
        concat_rc = stream_copy_concat(
            seg_files, silent, out / ".concat-assembly.txt").returncode
    if concat_rc != 0:
        entry("mux", "FAIL", "segment concatenation failed")
        now_phase(record_path, {"name": "assembly",
                                "seconds": round(
                                    time.perf_counter() - t0, 3),
                                "outcome": "FAIL"})
        return entries
    total_frames = sum(s["frames"] for s in segments)
    # --- strip the joined video's edit list: a plain
    # stream-copy rewrap producing an elst-free video
    # file for the mux. The strip is load-bearing
    # (PM-B15-6): an elst-CARRYING video input steers
    # the final mux's timestamp alignment and stretches
    # the baked audio's first packet, even under
    # -copyts. (An earlier build dressed this rewrap as
    # an "-output_ts_offset re-time"; the offset read
    # the elst-honoured start_time — 0.0 — and never
    # shifted anything. The rewrap is the mechanism;
    # the offset was garnish and is gone.)
    video_only = out / ".assembly-video.mp4"
    clear_stale(video_only)
    r = run(["ffmpeg", "-y", "-v", "error", "-i", str(silent),
             "-map", "0:v", "-c", "copy",
             "-use_editlist", "0", str(video_only)])
    silent.unlink()
    if r.returncode != 0 or not video_only.exists():
        print_full_output("mux (edit-list strip)", r, stdout=False)
        entry("mux", "FAIL", "video edit-list strip "
                             "(stream-copy rewrap) failed")
        now_phase(record_path, {"name": "assembly",
                                "seconds": round(
                                    time.perf_counter() - t0, 3),
                                "outcome": "FAIL"})
        return entries
    # --- Batch 16 (re-check B1): the delivered file's
    # video presentation start is re-timed to zero by
    # BOX SURGERY after the mux (see
    # _retime_video_start_zero, called on the muxed
    # file below): the offset lives entirely in the
    # video track's ctts composition offsets (the
    # concat+strip normalised the segments' negative
    # DTS to zero and pushed the encoder delay into
    # them — measured: min ctts offset 1024 at
    # timescale 15360 = the 66.7 ms B1 start).
    # Every ffmpeg-level re-time was measured and
    # rejected at build time (batch-16 ledger §6):
    # -output_ts_offset / -itsoffset are nullified
    # by -use_editlist 0 and, without it, make the
    # muxer write a real presentation edit list
    # (media_time 1024) that then steers the final
    # mux and inflates the baked audio's first
    # packet; setts zeroes the start but corrupts
    # the track duration field; shifting the audio
    # by -itsoffset folds the offset into the first
    # audio packet's duration (the PM-B15-6 failure
    # in a new costume). The surgery changes no
    # sizes, no packet bytes, no decode timing —
    # only composition offsets — and the container
    # assertions below verify its result on the
    # file itself.
    head_src = head_frame_hashes(seg_files[0], 1)
    head_new = head_frame_hashes(video_only, 1)
    if head_new is None or head_src is None \
            or head_new != head_src:
        entry("mux", "FAIL", "the stripped video's head "
                             "frame differs from the joined "
                             "segment's — the rewrap altered "
                             "content")
        now_phase(record_path, {"name": "assembly",
                                "seconds": round(
                                    time.perf_counter() - t0, 3),
                                "outcome": "FAIL"})
        return entries
    # --- bake the master's trim into its samples.
    want_samples = round(total_frames * 48000 / fps)
    baked, bake_detail = bake_master_audio(
        audio_master, want_samples, out)
    if baked is None:
        entry("bake", "FAIL", bake_detail)
        now_phase(record_path, {"name": "assembly",
                                "seconds": round(
                                    time.perf_counter() - t0, 3),
                                "outcome": "FAIL"})
        return entries
    dest = out / "final.mp4"
    clear_stale(dest)
    r = run(mux_command(video_only, baked, dest))
    video_only.unlink()
    baked.unlink()
    (out / ".bake-master.wav").unlink(missing_ok=True)
    (out / ".bake-cut.wav").unlink(missing_ok=True)
    (out / ".bake-full.adt").unlink(missing_ok=True)
    if r.returncode != 0 or not dest.exists():
        print_full_output("mux (audio bake)", r, stdout=False)
        entry("mux", "FAIL", "audio bake mux failed")
        now_phase(record_path, {"name": "assembly",
                                "seconds": round(
                                    time.perf_counter() - t0, 3),
                                "outcome": "FAIL"})
        return entries
    # Batch 16 (B1): re-time the delivered video's
    # presentation start to zero (ctts surgery — see
    # _retime_video_start_zero). The container
    # assertions below verify the result on the file.
    rt_ok, rt_detail = _retime_video_start_zero(dest)
    if not rt_ok:
        entry("mux", "FAIL",
              f"video start re-time failed: {rt_detail}")
        now_phase(record_path, {"name": "assembly",
                                "seconds": round(
                                    time.perf_counter()
                                    - t0, 3),
                                "outcome": "FAIL"})
        return entries
    final_pcm = out / ".assembly-final.wav"
    got_samples = _decode_audio_pcm(dest, final_pcm)
    final_pcm.unlink(missing_ok=True)
    if got_samples is None or abs(got_samples - want_samples) > 1023:
        entry("bake", "FAIL",
              f"the final file's audio decodes to "
              f"{got_samples} samples, the plan's timeline "
              f"is {want_samples} (one AAC frame of tail "
              f"pad is the bound)")
    else:
        entry("bake", "PASS",
              bake_detail + f"; the final file's audio "
              f"decodes to {got_samples} samples")
    vhashes = packet_hashes(dest)
    container_problems = []
    if vhashes is None or len(vhashes) != total_frames:
        container_problems.append(
            f"final video packet count "
            f"{None if vhashes is None else len(vhashes)} != "
            f"{total_frames} planned frames")
    try:
        import final_gates as _fg
        order, moov = _fg.box_walk(dest)
        if moov is None or order.index("moov") > order.index("mdat"):
            container_problems.append(
                "moov does not precede mdat (not faststart)")
        if moov is not None and _fg._find_box(
                moov, 0, len(moov), "elst"):
            container_problems.append(
                "an elst box survives in the delivered file")
    except (OSError, ValueError) as exc:
        container_problems.append(f"box walk failed: {exc}")
    # Batch 16 (B1): the delivered file's streams must
    # START together — the re-time above is asserted
    # here, on the file itself, not trusted.
    try:
        sp = run(["ffprobe", "-v", "error", "-show_entries",
                  "stream=codec_type,start_time", "-of",
                  "json", str(dest)])
        sdata = json.loads(sp.stdout or "{}")
        starts = {s.get("codec_type"):
                  float(s.get("start_time"))
                  for s in sdata.get("streams", [])
                  if s.get("start_time") is not None}
        if "video" not in starts or "audio" not in starts:
            container_problems.append(
                "a stream start_time is unreported on "
                "the delivered file")
        elif abs(starts["video"]) > 0.001 \
                or abs(starts["audio"]) > 0.001:
            container_problems.append(
                f"stream start times on the delivered "
                f"file are video {starts['video']:.4f}s / "
                f"audio {starts['audio']:.4f}s — the "
                "assembly must emit a zero start offset")
    except (ValueError, TypeError) as exc:
        container_problems.append(
            f"start-time probe failed: {exc}")
    if container_problems:
        entry("container", "FAIL", "; ".join(container_problems))
    else:
        entry("container", "PASS",
              f"final container carries {total_frames} video "
              f"packets over {len(segments)} segments, moov "
              f"before mdat, no edit list in any track; "
              f"{rt_detail}")
    now_phase(record_path, {"name": "assembly", "outer": True,
                            "seconds": round(
                                time.perf_counter() - t0, 3),
                            "outcome": "FAIL" if any(
                                e["outcome"] == "FAIL"
                                for e in entries) else "PASS"})
    print(f"assembly: final film -> {dest}")
    return entries


def plan_chunks(segments, chunk_frames):
    plan = []
    for seg in segments:
        frames = seg["frames"]
        for start in range(0, frames, chunk_frames):
            plan.append({"segment": seg["id"], "start": start,
                         "end": min(frames, start + chunk_frames) - 1,
                         "frames": min(frames, start + chunk_frames) - start})
    return plan


def compute_plan_hash(data, chunk_frames):
    """The plan's identity (v2.12 item 3 hardening,
    red-team A1): a chunk used to bind only its own
    coordinates + inputs, so a chunk rendered under one
    plan (segment set S) carried into a DIFFERENT plan's
    join (S,T) when the inputs were unchanged. The plan
    hash is derived from data.json's FULL segment list
    (never the --segments subset — a subset join and the
    chunk jobs that fed it must agree), the fps and the
    chunk size, and every chunk's evidence binds it; the
    join recomputes it and refuses a mismatch."""
    full = plan_chunks(data["segments"], chunk_frames)
    return _canonical_sha({
        "fps": data.get("fps", 30),
        "chunk_frames": chunk_frames,
        "segments": [{"id": s["id"], "frames": s["frames"],
                      "w": s.get("w"), "h": s.get("h")}
                     for s in data["segments"]],
        "chunks": full})


def chunk_name(seg_id, start, end):
    return f"{seg_id}-{start:06d}-{end:06d}.mp4"


# --- band-off references (v2.12 item 6 remainder) -------------
# check_render's highlight oracle measures a painted band
# against a band-free frame of the SAME shot at the SAME
# camera state. No such frame exists inside a normal
# render (the band lives for the whole shot), and the
# pre-v2.12 oracle borrowed the next shot's first frame —
# the cross-shot fallback that false-failed 14 honest
# E12 bands. The reference is therefore RENDERED: a
# variant project, copied from the render project, in
# which the ONE band-paint expression in the copied
# templates.tsx is set to opacity 0. The layout —
# camera included — is computed by the unmodified
# layout.mjs from the unmodified data.json, so the
# variant's frames are the render's own frames with the
# band unpainted. The frozen library itself is never
# touched: the patch lands only in the copy, and the
# copy is rebuilt from the project on every invocation.
# If the anchor text is not found exactly once, the
# variant is refused (SystemExit) and the caller runs
# the checker without references — every banded shot
# then reports UNDETERMINED, which escalates, instead
# of a verdict borrowed from a neighbouring shot.

BAND_OFF_ANCHOR = "opacity: elOpacity(frame, band, 8, 5),"
BAND_OFF_REPLACEMENT = "opacity: 0,"


def patch_band_off_templates(text):
    """The band-off variant's one change: the band
    element's paint opacity forced to 0. Raises ValueError
    unless the anchor occurs exactly once — a library
    whose band paint moved is a library this variant
    cannot honestly derive from."""
    n = text.count(BAND_OFF_ANCHOR)
    if n != 1:
        raise ValueError(
            f"band paint anchor found {n} times, expected "
            f"exactly 1 — the band-off variant cannot be "
            f"derived from this templates.tsx")
    return text.replace(BAND_OFF_ANCHOR,
                        BAND_OFF_REPLACEMENT)


def band_off_plan(manifest, data):
    """The band-off renders a manifest + data.json need:
    one per banded shot — {shot_id, segment, start_frame
    (the shot's start in its segment), frame (the segment
    frame of the band's last full-opacity frame,
    band_to - 5)}. A shot whose band window is shorter
    than the fade has no full-opacity frame and is
    skipped here; the checker reports it UNDETERMINED
    itself, explicitly."""
    man = {s["shot_id"]: s for s in manifest.get("shots", [])}
    plan = []
    for seg in data.get("segments", []):
        for sh in seg.get("shots", []):
            shot = sh.get("shot") or {}
            sid = shot.get("shot_id")
            mshot = man.get(sid)
            if not mshot:
                continue
            bands = [e for e in mshot.get("elements", [])
                     if e.get("kind") == "band"]
            if not bands:
                continue
            band = bands[0]
            frames = band.get("frames") or {}
            band_from = frames.get("from")
            band_to = frames.get("to")
            if not isinstance(band_from, int) \
                    or not isinstance(band_to, int):
                continue
            if band_to - 5 < band_from:
                continue
            plan.append({"shot_id": sid,
                         "segment": seg["id"],
                         "start_frame": int(sh["from"]),
                         "frame": int(sh["from"]) + band_to - 5})
    return plan


def produce_band_off_references(project, out, manifest_path,
                                data, remotion):
    """The band-off production. Phase 2 (2026-12-26): the
    outer one-CPU pin this wrapper used to put on the
    calling thread for the whole call is REMOVED — it
    pinned the variant's `remotion bundle` (JS bundling,
    no encode; the main bundle has never been pinned) and
    every thread spawned under it to one CPU. The encode
    determinism pin (ENCODE_DETERMINISM) lives where the
    encodes are: each reference render runs on a pool
    worker that pins ITSELF to its own single CPU
    (pin_render_thread) before its render subprocess
    starts — including the one-reference case, which now
    also runs on a worker so the join's main thread never
    takes a one-CPU mask."""
    return _produce_band_off_references_inner(
        project, out, manifest_path, data, remotion)


def _produce_band_off_references_inner(project, out,
                                       manifest_path, data,
                                       remotion):
    """Build the band-off variant of `project`, render
    the planned reference frames, and write
    out/band-off-segments.json (the file check_render
    --band-off-segments consumes). Returns the file's
    path, or None when the manifest carries no banded
    shot (no reference is needed). Raises SystemExit on
    any failure — the variant is evidence machinery and
    fails closed; the caller decides whether to proceed
    without references (the checker then escalates every
    banded shot as UNDETERMINED)."""
    manifest = json.loads(Path(manifest_path).read_text())
    plan = band_off_plan(manifest, data)
    if not plan:
        return None
    project = Path(project)
    out = Path(out)
    variant = out / "band-off-project"
    if variant.exists():
        shutil.rmtree(variant)
    variant.mkdir(parents=True)
    shutil.copytree(project / "src", variant / "src")
    if (project / "public").is_dir():
        # Perf (2026-12-25): the variant patches only
        # src/templates.tsx, so public/ (the episode's
        # image bank, hundreds of MB) is linked, not copied.
        (variant / "public").symlink_to(
            (project / "public").resolve(),
            target_is_directory=True)
    for name in ("package.json", "package-lock.json"):
        src = project / name
        if src.is_file():
            shutil.copy2(src, variant / name)
    nm = project / "node_modules"
    if nm.exists():
        (variant / "node_modules").symlink_to(
            nm.resolve(), target_is_directory=True)
    templates = sorted((variant / "src").rglob("templates.tsx"))
    if len(templates) != 1:
        raise SystemExit(
            f"band-off variant: expected exactly one "
            f"templates.tsx under the project src, found "
            f"{len(templates)} — failing closed")
    tpl = templates[0]
    try:
        tpl.write_text(patch_band_off_templates(
            tpl.read_text()))
    except ValueError as exc:
        raise SystemExit(f"band-off variant: {exc}")
    entry = next((c for c in ("src/index.ts", "src/index.tsx")
                  if (variant / c).exists()), None)
    if entry is None:
        raise SystemExit("band-off variant: no src/index.ts(x) "
                         "entry point in the variant project")
    bundle_dir = out / "band-off-bundle"
    r = run([str(remotion), "bundle", entry,
             "--out-dir", str(bundle_dir)], cwd=variant,
            env=renderer_env())
    if r.returncode != 0:
        raise SystemExit("band-off variant: remotion bundle "
                         f"failed: {r.stderr[-400:]}")
    fps = data.get("fps", 30)
    bo_dir = out / "band-off"
    bo_dir.mkdir(parents=True, exist_ok=True)
    segments = []

    # Perf (2026-12-25): the single-frame reference renders
    # are independent; they run on a pool, each worker
    # pinned to its OWN single CPU (pin_render_thread — the
    # same one-CPU, --concurrency=1 encode pin every chunk
    # render carries), results consumed in plan order.
    def _render_ref(item):
        pin_render_thread()
        dest = bo_dir / f"{item['shot_id']}.mp4"
        r = run(render_command(
            remotion, str(bundle_dir),
            {"segment": item["segment"],
             "start": item["frame"], "end": item["frame"]},
            dest, 1), cwd=variant, env=renderer_env())
        return dest, r

    _workers = max(1, min(len(plan), len(_RENDER_CPUS) or 1))
    with ThreadPoolExecutor(max_workers=_workers) as ex:
        _refs = list(ex.map(_render_ref, plan))
    for item, (dest, r) in zip(plan, _refs):
        if r.returncode != 0 or not dest.is_file():
            raise SystemExit(
                f"band-off variant: reference render for "
                f"{item['shot_id']} failed — failing closed")
        segments.append({
            "video": str(dest), "fps": fps,
            "first_frame": item["frame"],
            "shots": [{"shot_id": item["shot_id"],
                       "start_frame": item["start_frame"]}]})
    segfile = out / "band-off-segments.json"
    segfile.write_text(json.dumps({"segments": segments},
                                  indent=1) + "\n")
    print(f"band-off references: {len(segments)} shot(s) -> "
          f"{segfile}")
    return segfile


def resolve_serve_url(path):
    """F2 (2026-12-28): validate a pre-built bundle directory
    for --serve-url and return its absolute path (remotion
    runs with cwd=project, so a relative path would resolve
    inside the project). A missing or non-bundle directory
    refuses before any render."""
    p = Path(path).expanduser().resolve()
    if not (p / "index.html").is_file():
        raise SystemExit(
            f"--serve-url {p}: not a remotion bundle directory "
            "(no index.html) — refusing")
    return str(p)


def main() -> int:
    wall_start = time.perf_counter()
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True, help="host Remotion project dir")
    ap.add_argument("--out", required=True, help="output dir (chunks/, joined segments)")
    ap.add_argument("--segments", help="comma-separated segment ids (default: all in data.json)")
    ap.add_argument("--chunk-frames", type=int, default=900)
    ap.add_argument("--jobs", type=int, help="parallel render processes (default: one per pinned CPU; cores//2 without affinity)")
    ap.add_argument("--concurrency", type=int, help="Remotion concurrency per process")
    ap.add_argument("--record", help="run-record JSON (shared with bake_grade.py --record)")
    ap.add_argument("--shotlist", help="for check_render (with --manifest)")
    ap.add_argument("--manifest", help="for check_render (with --shotlist)")
    ap.add_argument("--samples-record", help="samples-package "
                    "record (package_render_inputs --samples); "
                    "when supplied without --preflight-record, "
                    "the join re-derives the samples kind from "
                    "the project + shotlist before recording "
                    "the determinism spot-check NOT_APPLICABLE "
                    "(v2.11, Class A1, item 12)")
    ap.add_argument("--preflight-record", help="still-preflight "
                    "record (tools/still_preflight.py); REQUIRED "
                    "in full mode when --shotlist is given "
                    "(stability build, 2026-11-24); at the join "
                    "it also feeds the determinism spot-check")
    ap.add_argument("--stills-dir", help="preflight stills dir for "
                    "the join's determinism spot-check (default: "
                    "the checker resolves it — the recorded "
                    "stills_dir when it exists here, else the "
                    "stills beside the preflight record)")
    ap.add_argument("--check-render", help="check_render.py to "
                    "invoke at the gates (default: the vendored "
                    "one beside this tool)")
    ap.add_argument("--audio-master", help="audio master file: "
                    "after the segment join, assemble the final "
                    "film (the joined segments in data order + "
                    "this master) by stream copy into "
                    "out/final.mp4 and prove the master's "
                    "identity in it (v2.11, W1)")
    ap.add_argument("--narration-stem", help="narration stem "
                    "forwarded to final_gates' "
                    "small_speaker_check (with --bed-stem); "
                    "absent stems make the advisory NOT_RUN, "
                    "which BLOCKS the full join (round 2)")
    ap.add_argument("--bed-stem", help="music bed stem "
                    "forwarded to final_gates' advisory "
                    "small_speaker_check")
    ap.add_argument("--pool", help="pool JSON forwarded to "
                    "final_gates' advisory "
                    "unexpected_text_scan (with --shotlist/"
                    "--manifest/--stills-dir); advisory only")
    ap.add_argument("--spec", help="deliverable spec for the "
                    "chunk media contract (default: the shipped "
                    "src/deliverable-spec.json); chunk evidence "
                    "is written and verified under it (§H-2)")
    ap.add_argument("--plan-frames", type=int, help="for final_gates on a single joined file")
    ap.add_argument("--plan", action="store_true", help="print the chunk plan JSON and exit")
    ap.add_argument("--band-off", action="store_true",
                    help="produce ONLY the band-off reference renders "
                         "(check_render's highlight-oracle references) "
                         "into --out and exit; requires --manifest")
    ap.add_argument("--chunk", help="SEG:START-END — render only this frame range")
    ap.add_argument("--chunk-out", help="output file for --chunk")
    ap.add_argument("--serve-url", help="F2 (2026-12-28): a "
                    "pre-built `remotion bundle` directory (see "
                    "--bundle-only). Passed straight to every "
                    "render; this invocation never bundles. Lets "
                    "concurrent workers in one job share ONE "
                    "bundle instead of racing on the shared "
                    "webpack cache (EISDIR, KB e28/e32)")
    ap.add_argument("--bundle-only", metavar="DIR",
                    help="F2 (2026-12-28): bundle the project "
                    "once into DIR (same renderer env as a "
                    "render's own bundle) and exit; feed DIR to "
                    "workers via --serve-url")
    ap.add_argument("--carry-only", action="store_true",
                    help="join mode: render NOTHING — every planned "
                    "chunk must already exist and carry on evidence "
                    "verified against the current inputs; any chunk "
                    "that cannot be carried refuses the invocation "
                    "(v2.12 item 3; the Actions join's contract)")
    ap.add_argument("--clean-compare", action="store_true",
                    help="W2 pre-publish comparison: when due "
                    "on its trimmed schedule, run one clean "
                    "full build into --out/.clean-build and "
                    "compare its frames against the "
                    "incremental segments in --out")
    ap.add_argument("--compare-state", help="clean-compare "
                    "schedule state file (default: "
                    "<out>/clean-compare-state.json; pass a "
                    "persistent path across publishes)")
    ap.add_argument("--force", action="store_true",
                    help="with --clean-compare: run the "
                    "comparison even when the schedule says "
                    "not due (operator override, recorded)")
    args = ap.parse_args()
    if args.serve_url and args.bundle_only:
        ap.error("--serve-url cannot be combined with "
                 "--bundle-only: one builds the bundle, the "
                 "other consumes it")
    if args.serve_url:
        args.serve_url = resolve_serve_url(args.serve_url)
    if args.carry_only and args.chunk:
        ap.error("--carry-only cannot be combined with --chunk: "
                 "a chunk job renders; --carry-only renders nothing")
    if args.carry_only and args.plan:
        # v2.12 item 3 hardening (Codex C1): --plan used to
        # return success BEFORE any carry check — a vacuous
        # green that proved nothing about carryability. A
        # plan print renders nothing and carries nothing;
        # combined with --carry-only it can only mislead,
        # so the combination is refused outright.
        ap.error("--carry-only cannot be combined with --plan: "
                 "a plan print carries nothing — refusing a "
                 "vacuous carry success (v2.12 item 3 hardening)")
    if args.carry_only and args.clean_compare:
        ap.error("--carry-only cannot be combined with "
                 "--clean-compare: the comparison spawns its "
                 "own full-mode driver and renders (v2.12 "
                 "item 3 hardening)")

    project = Path(args.project).expanduser().resolve()
    out = Path(args.out).expanduser().resolve()
    record_path = Path(args.record).expanduser().resolve() if args.record else None
    data = json.loads((project / "src" / "data.json").read_text())
    segments = data["segments"]
    if args.segments:
        want = {s.strip() for s in args.segments.split(",")}
        segments = [s for s in segments if s["id"] in want]
        missing = want - {s["id"] for s in segments}
        if missing:
            raise SystemExit(f"segments not in data.json: {sorted(missing)}")
    # Fail closed on undeclared dimensions (root-fix build,
    # 2026-11-23): the host composition used to default a segment
    # with no w/h to 960x540 silently, so a prep step that dropped
    # the size produced a quarter-resolution render that passed
    # every frame-count check. The size is data; missing data fails.
    for seg in segments:
        if not (isinstance(seg.get("w"), int) and isinstance(seg.get("h"), int)
                and seg["w"] > 0 and seg["h"] > 0):
            raise SystemExit(
                f"segment {seg.get('id')}: data.json declares no w/h — every "
                f"segment must carry its render dimensions (root-fix build)")
    seg_dims = {s["id"]: render_dims(s["w"], s["h"])
                for s in segments}
    if is_draft_render():
        # stderr: --plan's stdout must stay pure JSON for
        # render.yml's jq chunk matrix (hotfix 2026-12-30).
        print(f"render resolution {render_resolution()} (DRAFT, "
              f"--scale={render_scale()}): never uploadable",
              file=sys.stderr)
    # Phase 2 item 7 (2026-12-26): --plan-frames is checked
    # against data.json at driver START — fail in seconds,
    # not after the join and assembly (run 51768518197
    # spent 40 min before final_gates refused --plan-frames
    # 5790 against the data.json total of 17229). The
    # derived plan is the sum of data.json's FULL segment
    # list, the quantity the final_gates block below
    # confirms against (which stays, as the in-record
    # refusal). Mechanics modes that never gate a film
    # (--plan, --chunk, --band-off, --clean-compare) are
    # left to their own rules; a --segments subset is
    # judged against the FULL list, exactly as the late
    # check judges it.
    if args.plan_frames is not None and args.audio_master \
            and not (args.plan or args.chunk or args.band_off
                     or args.clean_compare):
        _total = sum(s["frames"] for s in data["segments"])
        if args.plan_frames != _total:
            print(f"::error::--plan-frames {args.plan_frames} does "
                  f"not equal data.json's segment total {_total}")
            raise SystemExit(
                f"--plan-frames {args.plan_frames} does not "
                f"confirm the plan derived from data.json's full "
                f"segment list ({_total} frames = sum of "
                f"segment.frames) — refusing at driver start "
                f"instead of after the join (the deliverable "
                f"gate would refuse the same plan)")
    if args.band_off:
        # Mechanics mode (like --plan/--chunk): produce the
        # highlight oracle's band-off references and exit.
        if not args.manifest:
            raise SystemExit("--band-off requires --manifest")
        _remotion = project / "node_modules" / ".bin" / "remotion"
        if not _remotion.exists():
            raise SystemExit(f"remotion CLI not found at {_remotion}")
        out.mkdir(parents=True, exist_ok=True)
        produce_band_off_references(project, out, args.manifest,
                                    data, _remotion)
        return 0
    # §H (F15): an ASSEMBLY invocation produces the
    # deliverable — it must carry the full gate inputs.
    # A segments-only run (no --audio-master) is a
    # mechanics vehicle and keeps its semantics; the
    # recorded mechanics modes are exempt as before.
    # v2.11 Batch 17 (B17-7a): the --join-only exemption
    # is DELETED with the flag itself — an assembly
    # invocation carries the trio unconditionally,
    # because a join that assembles a deliverable IS an
    # assembly invocation whatever it calls itself.
    if args.audio_master and not (args.chunk
                                   or args.plan
                                   or args.clean_compare):
        missing = [flag for flag, val in (
            ("--shotlist", args.shotlist),
            ("--manifest", args.manifest),
            ("--preflight-record", args.preflight_record))
            if not val]
        if missing:
            raise SystemExit(
                "an assembly invocation (--audio-master) "
                "requires " + ", ".join(missing) + " — the "
                "deliverable is never assembled ungated "
                "(v2.11 Batch 15, §H F15; the join-only "
                "exemption is deleted, v2.11 Batch 17, "
                "B17-7)")
    # Still-preflight gate (stability build, 2026-11-24; shora
    # #4 item 3): a FULL render (not a single chunk, not a
    # plan) that carries a shotlist may only run on data a
    # still-preflight bound. The mechanics modes stay usable
    # for repairs and for the library's own fake-remotion
    # tests.
    # Batch 16 (Class A, verify-c C9): a record-carrying
    # invocation runs the §H checks below (shotlist /
    # manifest / data.json binding + the record self-hash)
    # — exactly the checks a join must not skip, since the
    # join is where bound evidence becomes a deliverable.
    # Batch 17 (B17-7a): --join-only is DELETED; there is
    # no join mode to exempt. Every non-mechanics
    # invocation with a shotlist runs this block. --chunk
    # and --plan stay exempt (a single chunk render and a
    # plan print are mechanics, and the chunk path binds
    # its own inputs).
    if args.shotlist and not (args.chunk or args.plan):
        import hashlib
        if not args.preflight_record:
            raise SystemExit(
                "full render with --shotlist requires "
                "--preflight-record (tools/still_preflight.py): "
                "the still-preflight must validate, lay out, "
                "geometry-check and pack this data BEFORE the "
                "full render — refusing to render "
                "unpreflighted data")
        try:
            record = json.loads(
                Path(args.preflight_record).expanduser()
                .read_text())
        except (OSError, ValueError) as exc:
            raise SystemExit(f"preflight record unreadable: {exc}")
        # An invocation whose record carries NO binding
        # keys and no receipt is carrying the determinism
        # spot-check's record (a probes body, sealed by
        # still_preflight for that purpose); its integrity
        # is judged by the spot-check path itself, not by
        # the render bindings. Any binding key present, a
        # receipt present, or any deliverable-producing
        # shape (an audio master) binds in full (Batch 16,
        # Class A, C9 as scoped by the render-pipeline
        # determinism cases; Batch 17, B17-7: the mode
        # keying is deleted with --join-only — the record
        # SHAPE and the assembly shape decide).
        _bind = bool(args.audio_master) \
            or "shotlist_sha256" in record \
            or "data_sha256" in record \
            or "manifest_sha256" in record \
            or isinstance(record.get("receipt"), dict)
        if _bind:
            # v2.11 Batch 17 (B17-7a, A-3): a record
            # presented as a preflight BINDING must carry
            # data_sha256 AND record_sha256, both
            # verifying. Deleting data_sha256 used to
            # disable the data binding while the receipt
            # and a recomputed self-hash still verified —
            # the binding went silent, not loud. Absence
            # refuses (INV-1).
            if not record.get("data_sha256"):
                raise SystemExit(
                    "preflight record binds no data_sha256 "
                    "— a record presented as a preflight "
                    "binding must bind the data.json it "
                    "laid out; re-run tools/"
                    "still_preflight.py with the data file "
                    "and render again (v2.11 Batch 17, "
                    "B17-7)")
            if "record_sha256" not in record:
                raise SystemExit(
                    "preflight record carries no "
                    "record_sha256 — a record presented as "
                    "a preflight binding must carry its "
                    "self-hash; re-run tools/"
                    "still_preflight.py and render again "
                    "(v2.11 Batch 17, B17-7)")
            shot_bytes = Path(args.shotlist).expanduser().read_bytes()
            if record.get("shotlist_sha256") != \
                    hashlib.sha256(shot_bytes).hexdigest():
                raise SystemExit(
                    "preflight record does not match this shotlist "
                    "(shotlist_sha256 differs) — the preflight ran "
                    "on different data; re-run tools/"
                    "still_preflight.py and render again")
            # §H (F1): the manifest ARGUMENT is compared to
            # the record, and data.json — the file the render
            # actually consumes — is bound to the preflight
            # that laid it out. A record carrying the binding
            # that does not match refuses; a legacy record
            # without the field keeps its recorded behaviour
            # (the Batch-12 generation pattern).
            if args.manifest and record.get("manifest_sha256"):
                man_bytes = Path(args.manifest).expanduser() \
                    .read_bytes()
                if record["manifest_sha256"] != \
                        hashlib.sha256(man_bytes).hexdigest():
                    raise SystemExit(
                        "preflight record does not match this "
                        "manifest (manifest_sha256 differs) — "
                        "the preflight ran on a different "
                        "manifest; re-run tools/"
                        "still_preflight.py and render again")
            if record.get("data_sha256"):
                data_bytes = (project / "src" / "data.json") \
                    .read_bytes()
                if record["data_sha256"] != \
                        hashlib.sha256(data_bytes).hexdigest():
                    raise SystemExit(
                        "preflight record does not match this "
                        "project's data.json (data_sha256 "
                        "differs) — data.json changed after "
                        "the still-preflight bound it (a "
                        "repointed asset or an edited crop "
                        "renders unpreflighted data); re-run "
                        "tools/still_preflight.py and render "
                        "again")
            elif isinstance(record.get("receipt"), dict):
                # Batch 16 (Class A, verify-a A5): a GOVERNED
                # (receipt-carrying) record whose data_sha256
                # is absent or null binds NOTHING about the
                # data the render consumes — the check above
                # silently skipped. The receipt-era writer
                # always emits the field (possibly null when
                # no data file was passed to the preflight —
                # and a render that consumes a data.json the
                # preflight never saw is exactly the unbound
                # case). Legacy records without a receipt
                # keep the tolerant path.
                raise SystemExit(
                    "preflight record is a governed "
                    "(receipt-carrying) record but binds no "
                    "data_sha256 — the data.json this render "
                    "consumes is unbound; re-run tools/"
                    "still_preflight.py with the data file "
                    "and render again (v2.11 Batch 16, "
                    "Class A, A5)")
            # Self-hash (R6-F12): verified when the record carries
            # one. Batch 17 (B17-7, A-3): in the binding
            # path presence is REQUIRED (refused above
            # when absent) — the tolerance survives only
            # outside this block, for pre-build records
            # the spot-check path judges.
            if "record_sha256" in record and \
                    record["record_sha256"] != record_self_hash(record):
                raise SystemExit(
                    "preflight record fails its own record_sha256 "
                    "self-hash — the record was altered after the "
                    "preflight wrote it; re-run tools/"
                    "still_preflight.py and render again")
            # v2.11 Batch 17 (B17-1; Hark seed r3v): the
            # bindings above prove this is the record that
            # ran on this data — they never read its
            # VERDICT. A preflight whose own layers, window
            # gates or receipt exit status report failure
            # is refused here, at the render that would
            # consume it, instead of flowing into a PASS
            # final_gates entry downstream. Lean release
            # contract (2026-12-06): the three advisory
            # layers (validator focal findings,
            # face_overlap, zoom_framing) do NOT refuse
            # when they stand under a validated marking —
            # preflight_verdict_problems excuses exactly
            # those, the same predicate the seal applies,
            # so a render and its seal cannot disagree
            # about the same record.
            _pf_problems = preflight_verdict_problems(record)
            if _pf_problems:
                raise SystemExit(
                    "preflight record reports failure and "
                    "cannot feed a render: "
                    + "; ".join(_pf_problems)
                    + "; fix the preflight findings and "
                    "re-run tools/still_preflight.py "
                    "(v2.11 Batch 17, B17-1; Hark seed r3v)")
    if args.audio_master and (args.chunk or args.plan):
        raise SystemExit(
            "--audio-master assembles the final film after the "
            "segment join; it does not apply to --chunk or "
            "--plan modes")
    if args.clean_compare and (args.chunk or args.plan):
        raise SystemExit(
            "--clean-compare is a standalone pre-publish "
            "mode; it does not combine with --chunk or "
            "--plan")
    fps = data.get("fps", 30)
    plan = plan_chunks(segments, args.chunk_frames)
    # v2.12 item 3 hardening: every plan item binds the
    # FULL plan's hash (compute_plan_hash — derived from
    # data's unfiltered segment list, so a subset join
    # and its chunk jobs agree on it).
    plan_hash = compute_plan_hash(data, args.chunk_frames)
    for _item in plan:
        _item["plan_hash"] = plan_hash
    # v2.11, W2 (Batch 12): enumerate the build graph once
    # per invocation and bind every plan item to its input
    # hash. v2.11 Batch 15 (Hark H1): the join COMPARES
    # each /2 chunk evidence record's bound input hash
    # against the recomputation, so a join is a
    # verification, not a concatenation. Batch 17
    # (B17-7): with --join-only deleted, EVERY invocation
    # enumerates and the render-or-carry decision below
    # is the only path to the join. --clean-compare's
    # clean build enumerates for itself in its subprocess.
    categories = None
    if not args.clean_compare:
        categories = enumerate_inputs(project)
        # Programme item a: the binding is PER CHUNK — each
        # plan item's inputs are scoped to its own shot
        # slice (chunk_inputs), so the carry decision below
        # re-renders exactly the chunks whose inputs moved.
        for item in plan:
            item["inputs_sha256"], item["input_hash"] = \
                chunk_inputs(categories, data, item["segment"],
                             item["start"], item["end"])
    if args.plan:
        # input_hash is NOT printed (v2.12 item 3
        # hardening): the plan job does not install the
        # project's dependencies, so an input hash
        # enumerated there matches nothing the render or
        # join jobs compute — printing it misled readers
        # of the plan log. plan_hash IS printed: it is
        # derived from data.json alone and is identical
        # in every job.
        printed = [{k: v for k, v in item.items()
                    if k not in ("inputs_sha256", "input_hash")}
                   for item in plan]
        print(json.dumps({"fps": fps,
                          "chunk_frames": args.chunk_frames,
                          "plan_hash": plan_hash,
                          "chunks": printed}, indent=1))
        return 0
    if args.clean_compare:
        state_path = Path(args.compare_state).expanduser() \
            .resolve() if args.compare_state else \
            out / "clean-compare-state.json"
        return clean_compare(project, out, segments,
                             args.chunk_frames, args.segments,
                             record_path, state_path, args.force,
                             spec=args.spec)

    cores = os.cpu_count() or 2
    jobs = args.jobs or max(1, cores // 2)
    concurrency = args.concurrency or max(1, cores // jobs)
    if _RENDER_CPUS:
        # Encode determinism (2026-12-07): renders run
        # under a one-CPU mask per worker (pin_render_
        # thread), and Remotion's concurrency validation
        # counts affinity CPUs — a render under the mask
        # must run --concurrency=1 or it refuses. The pin
        # therefore forces concurrency 1 (an explicit
        # --concurrency above 1 is overridden, loudly).
        # The jobs default is unchanged (the proven
        # worker count); each worker pins to its own CPU,
        # and --jobs remains the operator's lever to trade
        # memory for more parallel single-tab workers.
        if args.concurrency and args.concurrency != 1:
            print(f"encode determinism pin "
                  f"({ENCODE_DETERMINISM}): --concurrency="
                  f"{args.concurrency} is overridden to 1 — "
                  "a render under a one-CPU mask validates "
                  "against one CPU")
        concurrency = 1
        # Perf (2026-12-25): with every worker pinned to ONE
        # CPU at --concurrency=1, the cores//2 default left
        # half the mask idle. The default is now one worker
        # per CPU in the mask; an explicit --jobs still wins.
        if not args.jobs:
            jobs = max(1, len(_RENDER_CPUS))
    remotion = project / "node_modules" / ".bin" / "remotion"
    if not remotion.exists():
        raise SystemExit(f"remotion CLI not found at {remotion} "
                         "(run npm install in the host project first)")
    out.mkdir(parents=True, exist_ok=True)
    chunks_dir = out / "chunks"
    chunks_dir.mkdir(exist_ok=True)
    print(f"render plan: {len(plan)} chunks over {len(segments)} segments; "
          f"cores={cores} jobs={jobs} concurrency={concurrency}")

    entry = next((c for c in ("src/index.ts", "src/index.tsx")
                  if (project / c).exists()), None)
    if entry is None:
        raise SystemExit(f"no src/index.ts(x) entry point in {project}")

    def bundle(bundle_dir=None):
        if args.serve_url and bundle_dir is None:
            # F2: the job bundled once (--bundle-only); every
            # worker renders from that one bundle and never
            # runs `remotion bundle` itself.
            print(f"bundle: pre-built (--serve-url) -> "
                  f"{args.serve_url}")
            return args.serve_url
        t0 = time.perf_counter()
        bundle_dir = Path(bundle_dir) if bundle_dir \
            else out / "bundle"
        r = run([str(remotion), "bundle", entry,
                 "--out-dir", str(bundle_dir)], cwd=project,
                env=renderer_env())
        secs = round(time.perf_counter() - t0, 3)
        if r.returncode != 0:
            print_full_output("remotion bundle", r)
            raise SystemExit("remotion bundle failed")
        now_phase(record_path, {"name": "bundle", "seconds": secs,
                                "outer": True})
        print(f"bundle: {secs}s -> {bundle_dir}")
        return str(bundle_dir)

    if args.bundle_only:
        bundle(Path(args.bundle_only).expanduser().resolve())
        return 0

    def chunk_dest(item):
        # Absolute: remotion runs with cwd=project, so a relative
        # --chunk-out would land inside the project tree.
        return (Path(args.chunk_out).resolve() if args.chunk_out
                else chunks_dir / chunk_name(
                    item["segment"], item["start"], item["end"]))

    def carry_ok(item, dest):
        """The verified evidence record when the chunk at
        `dest` may be carried forward under W2, else None:
        the chunk file exists, its bound evidence verifies
        under the join's own loader (self-hash, plan item,
        chunk-file SHA-256, packet list) AND the record's
        input hash equals the chunk's CURRENT input hash —
        recomputed from the files, never read from the
        record, so stale evidence is caught by
        construction."""
        if item.get("input_hash") is None \
                or not Path(dest).is_file():
            return None
        loaded, refusal = load_chunk_evidence(dest, item,
                                              spec=args.spec)
        if refusal is not None:
            return None
        if loaded[0].get("input_hash") != item["input_hash"]:
            return None
        return loaded[0]

    def carry_refusal(item, dest):
        """Why the chunk at `dest` cannot be carried, or None
        when it can — carry_ok's exact checks, with the
        evidence loader's refusal text preserved so a refusal
        names its reason instead of failing silently."""
        if item.get("input_hash") is None:
            return "no current input hash was computed for this chunk"
        if not Path(dest).is_file():
            return f"chunk file is missing: {dest}"
        loaded, refusal = load_chunk_evidence(dest, item,
                                              spec=args.spec)
        if refusal is not None:
            return refusal
        if loaded[0].get("input_hash") != item["input_hash"]:
            return ("the chunk evidence binds input hash "
                    f"{loaded[0].get('input_hash')}, the current "
                    f"inputs hash to {item['input_hash']} — the "
                    "inputs changed after the chunk was rendered")
        return None

    def render_one(item, serve_url):
        name = chunk_name(item["segment"], item["start"], item["end"])
        dest = chunk_dest(item)
        # v2.11, W2 (Batch 12): a chunk whose inputs are
        # unchanged is NOT re-rendered — its evidence is
        # accepted by hash. The freshness rule's property
        # is preserved: the file is certified by its bound
        # evidence + the current input hash, never by
        # presence or mtime. Anything else falls through
        # to the unlink + fresh render below.
        if carry_ok(item, dest) is not None:
            print(f"chunk {name}: inputs unchanged "
                  f"(input hash {item['input_hash'][:12]}…) — "
                  f"carried forward on its chunk evidence, "
                  f"not re-rendered (v2.11, W2)")
            return {"name": f"render:{name}", "seconds": 0.0,
                    "segment": item["segment"],
                    "start": item["start"], "end": item["end"],
                    "frames": item["frames"], "carried": True}
        if args.carry_only:
            # v2.12 item 3: --carry-only renders nothing. The
            # pre-flight in the join path already refused this
            # invocation when any chunk could not be carried;
            # this guard is defence in depth — if the world
            # changed between the pre-flight and here, fail
            # closed rather than fall through to a render.
            raise SystemExit(
                f"--carry-only: chunk {name} cannot be carried "
                f"({carry_refusal(item, dest)}) — refusing to render")
        # Freshness (audit round 2, item 9): a reused out dir must
        # never let a previous run's file pass this run's probe.
        stale = clear_stale(dest)
        if stale:
            print(f"chunk {name}: removed a stale pre-existing file "
                  f"at {dest}")
        start_ns = time.time_ns()
        t0 = time.perf_counter()
        r = run_render(render_command(remotion, serve_url, item,
                                      dest, concurrency),
                       dest, cwd=project, env=renderer_env())
        secs = round(time.perf_counter() - t0, 3)
        if r.returncode != 0:
            print_full_output(f"render {name}", r)
            raise SystemExit(f"render failed: {name}")
        if not dest.is_file() or dest.stat().st_mtime_ns < start_ns:
            raise SystemExit(
                f"chunk {name}: {dest} is not the file this render "
                "produced (missing, or older than the render start) "
                "— failing closed rather than certifying a stale "
                "or absent chunk")
        # Fail closed on the chunk itself: a render flag the CLI
        # silently ignores (this driver's first run passed
        # --frame-range, which 4.0.534 does not know, and every
        # "chunk" came back as the full segment) must never reach
        # the join. The decoded count is the only trustworthy proof.
        got = probe_frames(dest)
        if got is None:
            raise SystemExit(f"chunk {name}: frame-count probe failed on "
                             f"{dest} — failing closed")
        if got != item["frames"]:
            raise SystemExit(f"chunk {name}: decoded {got} frames, "
                             f"requested {item['frames']} — failing closed")
        # Dimensions are verified with the same discipline
        # (root-fix build): a chunk rendered at the wrong size is
        # as wrong as a chunk with the wrong frame count.
        want_dims = seg_dims[item["segment"]]
        got_dims = probe_dims(dest)
        if got_dims != want_dims:
            raise SystemExit(f"chunk {name}: dimensions {got_dims}, segment "
                             f"declares {want_dims[0]}x{want_dims[1]} "
                             f"— failing closed")
        # v2.11, W1: the verified chunk emits its bound
        # evidence record; the join consumes it instead of
        # re-deriving this chunk's properties from the joined
        # file. W2: the record also binds the chunk's input
        # enumeration, so a later invocation can carry the
        # chunk forward by hash.
        write_chunk_evidence(dest, item, got_dims, fps, got,
                             inputs_sha256=item.get(
                                 "inputs_sha256"),
                             input_hash=item.get("input_hash"),
                             spec=args.spec)
        print(f"chunk {name}: {got} frames verified in {secs}s")
        return {"name": f"render:{name}", "seconds": secs,
                "segment": item["segment"], "start": item["start"],
                "end": item["end"], "frames": item["frames"],
                "stale_cleared": stale, "carried": False}

    if args.chunk:
        seg_id, rng = args.chunk.split(":", 1)
        start, end = (int(x) for x in rng.split("-", 1))
        if not args.chunk_out:
            raise SystemExit("--chunk requires --chunk-out")
        item = {"segment": seg_id, "start": start, "end": end,
                "frames": end - start + 1,
                "plan_hash": plan_hash}
        item["inputs_sha256"], item["input_hash"] = \
            chunk_inputs(categories, data, seg_id, start, end)
        record_build_graph(record_path, categories)
        # The bundle is lazy under W2: a carried chunk needs
        # no bundle at all.
        serve = bundle() if carry_ok(item, chunk_dest(item)) \
            is None else None
        phase = render_one(item, serve)
        now_phase(record_path, phase)
        return 0

    # v2.11 Batch 17 (B17-7a): the render-or-carry block
    # is unconditional — with --join-only deleted there
    # is no second path to the join. A chunk PRESENT at
    # the invocation is carried only on verified current
    # evidence (carry_ok: self-hash, plan binding, file
    # hash, packet list, CURRENT input hash); anything
    # else renders. The run record carries the
    # enumeration the evidence was verified against
    # (Batch 15, H1).
    record_build_graph(record_path, categories)
    if args.carry_only:
        # v2.12 item 3: --carry-only is the Actions join's
        # contract — assemble ONLY from chunks the matrix jobs
        # already rendered, each carried on evidence verified
        # against the CURRENT inputs (carry_ok's full
        # discipline). A chunk that cannot be carried refuses
        # the whole invocation here, BEFORE the bundle or any
        # render: a join must never silently re-render a chunk
        # on the join runner — that fall-through is what made
        # the removed --join-only's breakage invisible (the
        # flag is gone, but a default-mode join still renders
        # any chunk whose carry fails, defeating the matrix
        # and the per-job time cap). This flag is the deleted
        # exemption's opposite: it removes the render
        # fallback, never a gate — the §H trio binding above
        # and every gate below run unchanged.
        refusals = []
        for it in plan:
            why = carry_refusal(it, chunk_dest(it))
            if why is not None:
                nm = chunk_name(it["segment"], it["start"], it["end"])
                refusals.append(f"{nm}: {why}")
        if not plan:
            refusals.append("the plan contains no chunks")
        if refusals:
            raise SystemExit(
                "--carry-only: refusing to render; "
                f"{len(refusals)} chunk(s) cannot be carried on "
                "verified evidence:\n  " + "\n  ".join(refusals))
        print(f"--carry-only: all {len(plan)} planned chunks "
              "carry on verified evidence — rendering nothing")
    # Lazy bundle (W2): the bundle runs only when at
    # least one chunk actually renders; a fully carried
    # invocation bundles nothing.
    needs_render = [it for it in plan
                    if carry_ok(it, chunk_dest(it)) is None]
    serve = bundle() if needs_render else None
    if not needs_render:
        print("all chunks carried forward on their "
              "evidence (inputs unchanged) — no bundle, "
              "no renders (v2.11, W2)")
    t0 = time.perf_counter()
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        phases = list(pool.map(lambda it: render_one(it, serve), plan))
    wall = round(time.perf_counter() - t0, 3)
    for phase in phases:
        now_phase(record_path, phase)
    now_phase(record_path, {"name": "render-wall", "seconds": wall,
                            "outer": True, "chunks": len(phases)})
    print(f"all chunks rendered: wall {wall}s")

    # v2.12 item 6 (remainder): the encode floor. The
    # spec's floor is read through the same loader the
    # chunk evidence binds (no literal fallback — a spec
    # without the floor cannot guarantee one); the pass
    # measures every chunk and re-encodes any segment
    # whose minimum would drag the joined average under
    # the floor, BEFORE the join consumes the evidence.
    _floor_media, _floor_spec_sha = _evidence_spec(args.spec)
    _floor_kbps = _floor_media.get("video_bitrate_floor_kbps")
    if not isinstance(_floor_kbps, (int, float)) \
            or isinstance(_floor_kbps, bool):
        raise SystemExit(
            "encode floor: the deliverable spec carries no "
            "numeric media.video_bitrate_floor_kbps — the "
            "floor has no home, failing closed")
    _floor_phases = enforce_encode_floor(
        plan, chunk_dest, floor_kbps=float(_floor_kbps),
        fps=fps, seg_dims=seg_dims, spec=args.spec)
    for _fp in _floor_phases:
        now_phase(record_path, _fp)
    _reenc = [p["segment"] for p in _floor_phases
              if p.get("decision") == "reencoded"]
    record_gate_outcomes(record_path, [{
        "gate": "encode_floor", "check_id": "encode_floor",
        "section": "", "outcome": "PASS",
        "detail": f"every segment's weighted average video "
                  f"bitrate measures at or above the "
                  f"{float(_floor_kbps):.0f} kbps floor "
                  f"(spec {str(_floor_spec_sha)[:12]}…; "
                  f"basis: segment-weighted average, the "
                  f"final_gates measurement); "
                  f"{len(_reenc)} segment(s) needed the "
                  f"filler re-encode"
                  + (f" ({', '.join(_reenc)})" if _reenc
                     else ""),
        "decisions": {p["segment"]: p.get("decision")
                      for p in _floor_phases}}])

    # Join each segment's chunks by stream copy. v2.11, W1:
    # the join first consumes every chunk's bound evidence
    # record — a missing or mismatched record refuses the join
    # before any segment is written — then proves the copy
    # with the global proof set (verify_joined_segment). The
    # old whole-segment decoded-frame probe is DELETED
    # (CE-B11-1): what a chunk job proved about its chunk is
    # never re-derived by decoding the joined file.
    joined = {}
    proof_entries = []

    # Perf (2026-12-25): the segments join independently
    # (evidence consumption, stream-copy concat, global
    # proof set), so they run on a pool — one worker per
    # segment, typically 3. The record phases, prints and
    # refusals are then applied in segment order, exactly
    # as the serial loop did; the first failing segment in
    # that order refuses the join.
    def _join_one(seg):
        seg_wall_t0 = time.perf_counter()
        parts = [c for c in plan if c["segment"] == seg["id"]]
        files = [chunks_dir / chunk_name(c["segment"], c["start"], c["end"])
                 for c in parts]
        missing = [str(f) for f in files if not f.exists()]
        if missing:
            raise SystemExit(f"missing chunk files for {seg['id']}: {missing}")
        evidence = []
        for item, f in zip(parts, files):
            loaded, refusal = load_chunk_evidence(
                f, item, spec=args.spec)
            if refusal is not None:
                raise SystemExit(refusal)
            evidence.append(loaded)
        dest = out / f"{seg['id']}.mp4"
        clear_stale(dest)
        t0 = time.perf_counter()
        if len(files) == 1:
            # streamed copy (Phase 2A): never the whole
            # segment in RAM
            shutil.copyfile(files[0], dest)
        else:
            r = stream_copy_concat(files, dest,
                                   out / f".concat-{seg['id']}.txt")
            if r.returncode != 0:
                print_full_output(f"concat {seg['id']}", r, stdout=False)
                raise SystemExit(f"ffmpeg concat failed for {seg['id']}")
        proof_t0 = time.perf_counter()
        entries = verify_joined_segment(seg, parts, files, evidence,
                                        dest, fps)
        t_end = time.perf_counter()
        return {"dest": dest, "entries": entries,
                "secs": round(t_end - t0, 3),
                "proof_secs": round(t_end - proof_t0, 3),
                "span": round(t_end - seg_wall_t0, 3)}

    _join_wall_t0 = time.perf_counter()
    if len(segments) > 1:
        with ThreadPoolExecutor(
                max_workers=min(len(segments), 4)) as _jpool:
            _jfuts = [_jpool.submit(_join_one, seg)
                      for seg in segments]
            _jres = [f.result() for f in _jfuts]
    else:
        _jres = [_join_one(seg) for seg in segments]
    for seg, res in zip(segments, _jres):
        dest, entries, secs = res["dest"], res["entries"], res["secs"]
        proof_entries.extend(entries)
        for e in entries:
            if e["outcome"] == "FAIL":
                print(f"join proof FAIL {e['check_id']}: {e['detail']}")
        now_phase(record_path, {"name": f"join:{seg['id']}",
                                "seconds": secs,
                                "frames": seg["frames"]})
        now_phase(record_path, {
            "name": f"join-proof:{seg['id']}",
            "seconds": res["proof_secs"],
            "checks": len(entries)})
        joined[seg["id"]] = dest
        print(f"join {seg['id']}: {seg['frames']} frames, proofs "
              f"recorded, {secs}s -> {dest}")
        # The attribution sum counts phase SECONDS; the join
        # phases above nest (join:X contains join-proof:X), so
        # the record also carries this segment's span. Under
        # the parallel join the per-segment spans overlap in
        # wall time, so the OUTER span (PM-B11-4) is the one
        # join-segments wall below; a single-segment join
        # keeps its own span as the outer one, as before.
        now_phase(record_path, {"name": f"join-span:{seg['id']}",
                                "seconds": res["span"],
                                "outer": len(segments) == 1})
    if len(segments) > 1:
        now_phase(record_path, {
            "name": "join-segments",
            "seconds": round(time.perf_counter()
                             - _join_wall_t0, 3),
            "outer": True, "parallel": len(segments)})

    segfile = out / "segments.json"
    seg_entries = []
    for seg in segments:
        shots = [{"shot_id": s["shot"]["shot_id"], "start_frame": s["from"]}
                 for s in seg["shots"]]
        seg_entries.append({"video": str(joined[seg["id"]]), "fps": fps,
                            "shots": shots})
    # K2a (W-14): segments.json is consumed by hash-bound
    # gates downstream — canonical bytes only.
    segfile.write_bytes(
        (json.dumps(seg_entries, indent=1) + "\n").encode("utf-8"))
    print(f"segments file -> {segfile}")

    # Perf (2026-12-25): the determinism spot-check reads
    # only segments.json + the joined segments + the
    # preflight record, so it starts NOW in the background
    # and overlaps the join proofs and the audio assembly.
    # Its verdict is consumed below, at the same point and
    # with the same rules as the old foreground run; when
    # the record turns out not to qualify, the speculative
    # result is discarded unread.
    _det_bg = None
    if args.preflight_record:
        _det_cmd_bg = [sys.executable,
                       str(TOOLS / "determinism_check.py"),
                       "--segments", str(segfile),
                       "--preflight-record",
                       str(Path(args.preflight_record)
                           .expanduser())]
        if args.stills_dir:
            _det_cmd_bg += ["--stills-dir",
                            str(Path(args.stills_dir)
                                .expanduser())]
        _det_pool = ThreadPoolExecutor(max_workers=1)
        _det_bg = (_det_cmd_bg, _det_pool.submit(run, _det_cmd_bg))
        _det_pool.shutdown(wait=False)

    # The joined segments and segments.json are already written
    # at this point, on purpose: the gates below REPORT on them,
    # they do not gate their existence (join decoupling, shora
    # synthesis decision 2).
    fails = 0

    # --- join proofs (v2.11, W1) ------------------------------
    # The evidence consumption and the global proof set ran
    # inside the join loop above; their outcomes join the
    # record here, beside the other gate sections, and a FAIL
    # blocks the invocation exactly like a blocking gate.
    record_gate_outcomes(record_path, proof_entries)
    # Round 3 #13: join proofs are core render
    # integrity (packet/frame identity) — FAILs block.
    _join_bad = blocking_join_entries(proof_entries)
    fails += len(_join_bad)
    if _join_bad:
        print(f"join_proof: {len(_join_bad)} core "
              "FAIL(s) recorded — invocation fails")

    # --- final assembly from the audio master (v2.11, W1) ---
    _assembly_failed = False
    if args.audio_master:
        master = Path(args.audio_master).expanduser()
        if not master.exists():
            raise SystemExit(f"--audio-master {master} does not "
                             f"exist")
        # v2.11 Batch 17 (B17-7a): reaching assembly at
        # all means the §H trio was presented and the
        # binding block verified it (both refuse above);
        # the choke point in assemble_final takes the
        # fact from here, never from a CLI mode. The
        # spec dims come from the resolved spec (INV-2:
        # the same load the evidence binds).
        _spec_media, _ = _evidence_spec(args.spec)
        asm_entries = assemble_final(
            out, segments, joined, master, record_path, fps,
            spec_dims=render_dims(_spec_media["width"],
                                  _spec_media["height"]),
            gate_trio_bound=True)
        record_gate_outcomes(record_path, asm_entries)
        # Round 3 #14: assembly FAILs are core and
        # block; final_gates below requires THIS
        # assembly's success before gating any film.
        _asm_bad = blocking_join_entries(asm_entries)
        _assembly_failed = bool(_asm_bad)
        fails += len(_asm_bad)
        if _asm_bad:
            print(f"assembly: {len(_asm_bad)} core "
                  "FAIL(s) recorded — invocation fails; "
                  "no film is gated as new")


    # Phase 2 item 4 (2026-12-26): the gates no longer wait
    # on the determinism spot-check. final_gates (thread)
    # and check_render (band-off + checker, this thread)
    # start right after assembly while determinism_check
    # keeps running in the background; determinism is
    # awaited LAST. Every record write still lands in the
    # original order — determinism entries, then
    # check_render's phases and entries (held back in
    # _cr_deferred until determinism is recorded), then
    # final_gates — so gate_outcomes and phases read
    # exactly as the serial join wrote them. The
    # determinism command is pinned to the stills dir the
    # background run was launched with (the final_gates
    # block below may default args.stills_dir).
    _det_stills_dir = args.stills_dir
    _cr_deferred = []
    _fg_refusal = None

    # --- final_gates, launched beside check_render (item a) --
    # The deliverable gate and the appearance checker judge
    # different artefacts (final.mp4 vs the joined segments)
    # and share no data — run serially they cost their SUM on
    # every Gate 5 invocation (the synthesis measured the
    # terminal checkers at 3–6.5 h/episode). The gate command
    # is built ONCE here; when the final_gates block below
    # will run its subprocess (audio master bound, plan
    # confirmed against data.json, full join, final.mp4
    # present), the gate is launched NOW in a thread and the
    # block awaits it instead of starting it. Every record
    # write stays in the main thread; only the subprocess
    # runs beside check_render.
    _fg_cmd = None
    _fg_launch = None
    # The gate's machine receipt (final_gates --receipt-out):
    # written beside final.mp4, cleared before the gate runs
    # so a stale receipt from an earlier run can never be
    # bound to this run's verdict, and hash-bound into the
    # final_gates entry below (with the checker hashes the
    # receipt itself names) for the seal to re-verify.
    _fg_receipt_path = out / "final-gates-receipt.json"
    if args.audio_master:
        _fg_full_total = sum(s["frames"]
                             for s in data["segments"])
        _fg_subset = [s["id"] for s in segments] != \
            [s["id"] for s in data["segments"]]
        clear_stale(_fg_receipt_path)
        _fg_cmd = [sys.executable,
                   str(TOOLS / "final_gates.py"),
                   str(out / "final.mp4"),
                   "--plan-frames", str(_fg_full_total),
                   "--audio-master",
                   str(Path(args.audio_master).expanduser()),
                   "--spec", args.spec
                   or str(DEFAULT_SPEC_PATH),
                   "--receipt-out", str(_fg_receipt_path)]
        if is_draft_render():
            # 540p draft: final_gates judges the scaled
            # geometry and demotes its pixel/OCR legs to
            # advisory (named in its receipt argv).
            _fg_cmd += ["--resolution", render_resolution()]
        # Advisory shadow inputs (2026-12-10 verifier item):
        # forwarded when supplied; final_gates records
        # NOT_RUN with the reason when they are absent, and
        # an advisory FAIL never blocks the join.
        if args.narration_stem and args.bed_stem:
            _fg_cmd += ["--narration-stem",
                        str(Path(args.narration_stem)
                            .expanduser()),
                        "--bed-stem",
                        str(Path(args.bed_stem).expanduser())]
        if not (args.pool and args.shotlist):
            # Raised at its original position (after the
            # determinism record), before any gate starts.
            _fg_refusal = ('full join requires --pool and '
                           '--shotlist for blocking '
                           'eye-framing')
        if args.pool and args.shotlist:
            # BLOCKING eye-framing on final-film frames
            # (E20_90): always forwarded on a full join.
            _fg_cmd += ["--eye-shotlist",
                        str(Path(args.shotlist).expanduser()),
                        "--eye-pool",
                        str(Path(args.pool).expanduser())]
            if args.manifest:
                # Final-film face occlusion (audit
                # 2026-12-15): manifest occluders judged
                # against eye/mouth landmarks on sampled
                # final frames inside final_gates.
                _fg_cmd += ["--eye-manifest",
                            str(Path(args.manifest)
                                .expanduser())]
        # Correction round 2: the full join is the real
        # render path — advisory NOT_RUN/INCOMPLETE blocks
        # and the counter film check runs blocking on the
        # joined film. Stills default to the packaged
        # gates/stills beside the shotlist when the caller
        # did not name a stills dir.
        _fg_cmd += ["--require-film-checks",
                    "--counter-shotlist",
                    str(Path(args.shotlist).expanduser())]
        if args.manifest:
            _fg_cmd += ["--counter-manifest",
                        str(Path(args.manifest).expanduser())]
        if not args.stills_dir:
            _cand = Path(args.shotlist).expanduser() \
                .resolve().parent / "stills"
            if _cand.is_dir():
                args.stills_dir = str(_cand)
        # Unexpected-text triage (audit 2026-12-15): the
        # record beside the shotlist, bound to the film
        # hash inside final_gates; absent record + flags =
        # untriaged = blocking under --require-film-checks.
        _triage = Path(args.shotlist).expanduser() \
            .resolve().parent / "text-triage.json"
        if _triage.is_file():
            _fg_cmd += ["--text-scan-triage", str(_triage)]
        if args.pool and args.shotlist and args.manifest \
                and args.stills_dir:
            _fg_cmd += ["--text-scan-manifest",
                        str(Path(args.manifest).expanduser()),
                        "--text-scan-shotlist",
                        str(Path(args.shotlist).expanduser()),
                        "--text-scan-pool",
                        str(Path(args.pool).expanduser()),
                        "--text-scan-stills-dir",
                        str(Path(args.stills_dir)
                            .expanduser())]
        if _fg_refusal is None \
                and (args.plan_frames is None
                     or args.plan_frames == _fg_full_total) \
                and not _fg_subset \
                and not _assembly_failed \
                and (out / "final.mp4").exists():
            _fg_box = {}

            def _fg_worker():
                _t = time.perf_counter()
                try:
                    _fg_box["r"] = run(_fg_cmd)
                except OSError as exc:
                    _fg_box["error"] = exc
                _fg_box["secs"] = round(
                    time.perf_counter() - _t, 3)

            _fg_thread = threading.Thread(
                target=_fg_worker, daemon=True)
            _fg_thread.start()
            _fg_launch = (_fg_thread, _fg_box)

    # --- check_render, decoupled (synthesis decision 2) --------
    if args.shotlist and args.manifest and _fg_refusal is None:
        checker = Path(args.check_render).expanduser() \
            if args.check_render else TOOLS / "check_render.py"
        # HARDENING fix 9 (red-team construction 2b): the
        # checker is the canonical check_render.py or the
        # invocation refuses — a stub or alternate checker
        # pointed to by --check-render could mint PASS
        # entries the seal had no way to distinguish. The
        # one exception is the test harnesses' explicit
        # stub env (TAL_CHECK_RENDER_TEST_STUB=1, set only
        # by the negative-test suites): even then the
        # identity entry below binds the ACTUAL checker's
        # hash, so a stub-produced record can never seal
        # (the seal demands the canonical hash).
        if checker.resolve() != (TOOLS / "check_render.py").resolve() \
                and os.environ.get(
                    "TAL_CHECK_RENDER_TEST_STUB") != "1":
            # Raised at its original position (after the
            # determinism record); nothing below runs.
            _fg_refusal = (
                "--check-render must name the canonical "
                "checker (" + str(TOOLS / "check_render.py")
                + "); an alternate or stub checker is "
                "refused (v2.12 item 6 hardening, fix 9)")
    if args.shotlist and args.manifest and _fg_refusal is None:
        outcomes_path = out / "check_render-outcomes.json"
        clear_stale(outcomes_path)
        t0 = time.perf_counter()
        cr_cmd = [sys.executable, str(checker),
                  "--shotlist", args.shotlist,
                  "--manifest", args.manifest,
                  "--segments", str(segfile),
                  "--outcomes-out", str(outcomes_path)]
        # v2.12 item 6 (remainder): the highlight oracle's
        # band-off references are produced from the same
        # project before the checker runs. A production
        # failure is loud but not fatal to the invocation:
        # the checker then runs WITHOUT references and
        # every banded shot escalates as UNDETERMINED
        # (INCOMPLETE blocks the seal) — the failure can
        # never silently become a borrowed-frame verdict.
        # Parity round (2026-12-07): the band-off
        # production is timed and recorded as its own
        # phase. These are real renders the join performs
        # (a variant bundle + one reference render per
        # banded shot); until now their cost hid inside
        # the gates:check_render phase and the run record
        # showed no trace of them.
        _bo_t0 = time.perf_counter()
        _bo_status = "NOT_APPLICABLE"
        _bo_count = 0
        try:
            _bo = produce_band_off_references(
                project, out, args.manifest, data, remotion)
            if _bo is not None:
                _bo_status = "PASS"
                try:
                    _bo_count = len(json.loads(
                        Path(_bo).read_text())["segments"])
                except (OSError, ValueError, KeyError):
                    _bo_count = 0
        except SystemExit as exc:
            _bo = None
            _bo_status = "FAILED"
            print(f"band-off references NOT produced ({exc}) "
                  f"— check_render runs without them; banded "
                  f"shots will report UNDETERMINED")
        _cr_deferred.append((now_phase, record_path, {
            "name": "gates:band-off-references",
            "seconds": round(time.perf_counter() - _bo_t0, 3),
            "exit": 0 if _bo_status != "FAILED" else 1,
            "outer": True, "outcome": _bo_status,
            "references": _bo_count}))
        if _bo is not None:
            cr_cmd += ["--band-off-segments", str(_bo)]
        # Batch 16 (Class A, C2): --spec reaches the
        # checker too — it used to stop at this driver,
        # so check_render judged against its default
        # spec while the chunks and the deliverable
        # gate bound another. Batch 17 (B17-7, A-5
        # limb 1): the resolved spec is forwarded
        # UNCONDITIONALLY (the shipped default when
        # --spec is absent — the same file the checker
        # would default to, now named and cross-checked
        # below on every run, not only on --spec runs).
        cr_cmd += ["--spec", args.spec
                   or str(DEFAULT_SPEC_PATH)]
        # Programme item a: the per-shot outcome cache. The
        # driver computes each shot's render digest from the
        # chunk files that fed THIS join (a carried chunk
        # keeps its bytes, so its shots' digests are stable
        # across a fix round; a re-rendered chunk's shots get
        # new digests) and hands the checker the digests plus
        # the previous run's cache file: shots whose digest
        # is unchanged are replayed from the cache instead of
        # re-measured, everything else is measured fresh.
        # Full joins only — a subset join's segments are not
        # the deliverable's evidence set.
        if [s["id"] for s in segments] == \
                [s["id"] for s in data["segments"]]:
            _digests = {}
            for _seg in segments:
                _parts = [c for c in plan
                          if c["segment"] == _seg["id"]]
                for _sh in _seg["shots"]:
                    _f0 = int(_sh.get("from", 0))
                    _f1 = _f0 + int(
                        _sh.get("durFrames", 0)) - 1
                    _ov = [[chunk_name(c["segment"],
                                       c["start"], c["end"]),
                            sha256_file(chunk_dest(c))]
                           for c in _parts
                           if c["start"] <= _f1
                           and c["end"] >= _f0]
                    _digests[_sh["shot"]["shot_id"]] = \
                        _canonical_sha(_ov)
            _dig_path = out / "shot-digests.json"
            _dig_path.write_bytes(
                (json.dumps(_digests, indent=1)
                 + "\n").encode("utf-8"))
            cr_cmd += ["--shot-digests", str(_dig_path)]
            _cache_path = out / \
                "check_render-outcomes-cache.json"
            if _cache_path.is_file():
                cr_cmd += ["--outcomes-cache-in",
                           str(_cache_path)]
            cr_cmd += ["--outcomes-cache-out",
                       str(_cache_path)]
        r = run(cr_cmd)
        outcomes_unreadable = None
        try:
            entries = load_outcomes_file(outcomes_path)
        except OutcomesUnreadable as exc:
            entries = None
            outcomes_unreadable = str(exc)
        if entries is None and outcomes_unreadable is None \
                and r.returncode == 2:
            # An older checker rejects --outcomes-out outright
            # (argparse usage error): re-run without it and fall
            # back to its exit code, the pre-outcomes contract.
            fb_cmd = [sys.executable, str(checker),
                      "--shotlist", args.shotlist,
                      "--manifest", args.manifest,
                      "--segments", str(segfile)]
            fb_cmd += ["--spec", args.spec
                       or str(DEFAULT_SPEC_PATH)]
            r = run(fb_cmd)
            try:
                entries = load_outcomes_file(outcomes_path)
            except OutcomesUnreadable as exc:
                entries = None
                outcomes_unreadable = str(exc)
        secs = round(time.perf_counter() - t0, 3)
        _cr_deferred.append((now_phase, record_path, {
            "name": "gates:check_render", "seconds": secs,
            "outer": True, "exit": r.returncode}))
        emit_gate_output(out, "check_render", r)
        # Batch 16 (Class A, C2): the checker must
        # have judged against the spec this
        # invocation bound — its printed spec hash
        # is compared, and a mismatch (or silence)
        # is an ERROR entry of its own. Batch 17
        # (B17-7, A-5 limb 1): UNCONDITIONAL — the
        # cross-check used to run only when --spec
        # was passed, so a default-spec run's
        # checker could judge against anything (or
        # print nothing) unobserved.
        _cr_out = r.stdout or ""
        _sp = _cr_out.find("spec_sha256=")
        _cr_spec = (_cr_out[_sp + 12:_sp + 76]
                    if _sp >= 0 else None)
        _bound = sha256_file(
            Path(args.spec).expanduser()
            if args.spec else DEFAULT_SPEC_PATH)
        if _cr_spec != _bound:
            entries = list(entries or []) + [{
                "gate": "check_render",
                "check_id": "check_render:spec",
                "section": "", "outcome": "ERROR",
                "detail": f"check_render judged "
                          f"against spec "
                          f"{(_cr_spec or 'none')[:12]}… "
                          f"but this invocation bound "
                          f"{_bound[:12]}… (--spec was "
                          f"not honoured) (v2.11 "
                          f"Batch 16, Class A, C2)"}]
            fails += 1
        if outcomes_unreadable is not None:
            # v2.11 (Class M1, F-46): the outcomes file exists
            # but could not be read — the gate's evidence is
            # downgraded, and the record says so as an
            # INCOMPLETE outcome instead of silently falling
            # back to the exit code.
            entries = [{"gate": "check_render",
                        "check_id": "check_render:overall",
                        "section": "", "outcome": "INCOMPLETE",
                        "detail": "checker outcomes file "
                                  "unreadable ("
                                  + outcomes_unreadable
                                  + ") — the outcomes evidence "
                                  "could not be read, so the "
                                  "gate did not complete "
                                  "(v2.11, Class M1, F-46)"}]
            fails += 1
        elif entries is None:
            # No outcomes file: the exit code is the whole
            # verdict (older invocations). A code outside 0/1 is
            # a checker malfunction — ERROR, not a content FAIL.
            outcome = {0: "PASS", 1: "FAIL"}.get(r.returncode,
                                                 "ERROR")
            entries = [{"gate": "check_render",
                        "check_id": "check_render:overall",
                        "section": "", "outcome": outcome,
                        "detail": f"no outcomes file; exit code "
                                  f"{r.returncode} is the verdict"}]
            if r.returncode != 0:
                fails += 1
        else:
            if not entries and r.returncode not in (0, 1):
                entries = [{"gate": "check_render",
                            "check_id": "check_render:overall",
                            "section": "", "outcome": "ERROR",
                            "detail": f"checker wrote no outcomes "
                                      f"and exited {r.returncode}"}]
            # Only core sections B/C/F/G/H/I/J/K block (core
            # ADJUDICATED like FAIL); unknown section
            # fails closed. Advisory section outcomes
            # stay in the record.
            blocking = check_render_blocking_entries(
                entries)
            if is_draft_render():
                # 540p draft: check_render's verdicts are
                # 1080p pixel measurements — recorded in
                # the run record, never blocking a draft.
                print(f"check_render: {len(blocking)} core "
                      f"line(s) ADVISORY on the "
                      f"{render_resolution()} draft")
            else:
                fails += len(blocking)
            _core_secs = {e.get("section") for e in entries
                          if e.get("section")
                          in CHECK_RENDER_CORE_SECTIONS}
            # Section outcomes are in the outcomes doc;
            # entries only carry failures. A checker
            # exit 1 with no core entry is unexplained
            # and fails closed.
            if r.returncode not in (0, 1):
                fails += 1
            print(f"check_render outcomes: "
                  f"{len(entries)} lines, "
                  f"{len(blocking)} blocking "
                  f"(exit {r.returncode} superseded by the "
                  f"outcomes file where they disagree)")
        # HARDENING fix 9: the run record binds the
        # checker's identity — the canonical checker
        # file's hash and the film hash it judged beside —
        # as its own gate entry, so the seal can require
        # that check_render ran, with THIS checker, on
        # THIS film (construction 2: a record with no
        # check_render entry, or stub-shaped PASS entries,
        # sealed clean).
        entries = list(entries or []) + [{
            "gate": "check_render",
            "check_id": "check_render:checker",
            "section": "", "outcome": "PASS",
            "checker_sha256": sha256_file(checker),
            # HARDENING fix 12: the band-off reference map
            # the checker consumed is hash-bound here too
            # — "same shot/frame" was asserted by a trusted
            # JSON before; now the seal can verify the map
            # in the packet is the map the checker used.
            "band_off_sha256": sha256_file(_bo)
            if _bo is not None and Path(_bo).is_file()
            else None,
            "film_sha256": sha256_file(out / "final.mp4")
            if (out / "final.mp4").is_file() else None,
            "detail": "checker identity bound by the "
                      "driver: the canonical check_render.py "
                      "and the film it judged (v2.12 item 6 "
                      "hardening, fix 9)"}]
        _cr_deferred.append((report_outcomes, entries))
        _cr_deferred.append((record_gate_outcomes, record_path,
                             entries))
        print(f"check_render: {secs}s, segments preserved at "
              f"{segfile} regardless of gate lines")

    # --- awaited last (Phase 2 item 4), recorded in order --
    # --- determinism spot-check, as part of the join (R4-C) ----
    det_entries = []
    if args.preflight_record:
        rec_path = Path(args.preflight_record).expanduser()
        try:
            det_record = json.loads(rec_path.read_text())
            det_load_error = None
        except (OSError, ValueError) as exc:
            det_record, det_load_error = None, str(exc)
        if det_load_error is not None:
            det_entries.append({
                "gate": "determinism_check", "check_id": "record",
                "section": "", "outcome": "ERROR",
                "detail": f"preflight record unreadable: "
                          f"{det_load_error}"})
        elif "record_sha256" in det_record and \
                det_record["record_sha256"] != \
                record_self_hash(det_record):
            det_entries.append({
                "gate": "determinism_check", "check_id": "record",
                "section": "", "outcome": "BLOCKED",
                "detail": "preflight record fails its own "
                          "record_sha256 self-hash — refusing "
                          "to spot-check against an altered record"})
        elif not det_record.get("probes"):
            # Not a preflight record at all (a stub body bound
            # for the other gates): the spot-check has no
            # reference set to run against.
            det_entries.append({
                "gate": "determinism_check",
                "check_id": "spot-check", "section": "",
                "outcome": "NOT_APPLICABLE",
                "detail": "the bound record carries no "
                          "preflight probes; the spot-check "
                          "did not run"})
        else:
            # Era deletion family 4: the spot-check is a
            # GATE for every record. The tool resolves the
            # stills itself (its relocatable chain:
            # --stills-dir, the recorded stills_dir when it
            # exists here, beside the record) and verifies
            # each still against the hash the record binds,
            # so a join on any machine runs it.
            governed = True
            t0 = time.perf_counter()
            det_cmd = [sys.executable,
                       str(TOOLS / "determinism_check.py"),
                       "--segments", str(segfile),
                       "--preflight-record", str(rec_path)]
            if _det_stills_dir:
                det_cmd += ["--stills-dir",
                            str(Path(_det_stills_dir)
                                .expanduser())]
            try:
                if _det_bg is not None and _det_bg[0] == det_cmd:
                    r = _det_bg[1].result()
                else:
                    r = run(det_cmd)
                det_rc = r.returncode
                emit_gate_output(out, "determinism_check", r)
            except OSError as exc:
                det_rc, r = None, None
                print(f"determinism_check could not run: {exc}")
            secs = round(time.perf_counter() - t0, 3)
            # The tool's contract: exit 0 = every probe
            # matches, exit 1 = it ran and found drift (a
            # content FAIL), exit 2 = it could not run (no
            # resolvable stills / a probe without a still).
            # Anything else — a crash, a traceback — is a
            # tool malfunction: ERROR, distinct from FAIL.
            compared = None
            if r is not None:
                m = re.search(
                    r"determinism summary: compared=(\d+)",
                    r.stdout)
                if m:
                    compared = int(m.group(1))
            if det_rc == 0:
                det_outcome = "PASS"
            elif det_rc == 1:
                det_outcome = "FAIL"
            elif det_rc == 2:
                det_outcome = "BLOCKED" if governed \
                    else "NOT_APPLICABLE"
            else:
                det_outcome = "ERROR"
            now_phase(record_path, {
                "name": "gates:determinism_check",
                "seconds": secs, "exit": det_rc, "outer": True,
                "outcome": det_outcome})
            if det_outcome == "PASS":
                det_detail = (
                    f"joined frames compared against the "
                    f"preflight key stills: {compared} probes "
                    f"compared, all matched (normalised "
                    f"determinism match)")
            elif det_outcome == "NOT_APPLICABLE":
                det_detail = ("preflight stills are not "
                              "available to this join; the "
                              "spot-check did not run")
            elif det_outcome == "BLOCKED":
                det_detail = ("the determinism spot-check "
                              "could not run against this "
                              "governed preflight record (no "
                              "resolvable stills — pass "
                              "--stills-dir or place the "
                              "stills beside the record); a "
                              "governed join may not proceed "
                              "without it")
            else:
                det_detail = (f"determinism_check exit "
                              f"{det_rc} (see output above)")
            det_entry = {
                "gate": "determinism_check",
                "check_id": "spot-check", "section": "",
                "outcome": det_outcome, "detail": det_detail}
            if compared is not None:
                det_entry["probes_compared"] = compared
            if governed:
                det_entry["governed"] = True
            det_entries.append(det_entry)
            print(f"determinism_check: {det_outcome}, {secs}s")
    elif args.samples_record:
        # v2.11 (Class A1, item 12): a samples join records
        # the determinism spot-check NOT_APPLICABLE — but only
        # after the samples kind RE-DERIVES from the packaged
        # project against the bound shotlist. The record's
        # declared kind is not trusted: a full packet labelled
        # samples is an ERROR here, not an N/A.
        sr_detail, sr_outcome = None, "NOT_APPLICABLE"
        try:
            import hashlib
            sr = json.loads(Path(args.samples_record)
                            .expanduser().read_text())
            sl_bytes = Path(args.shotlist).expanduser() \
                .read_bytes() if args.shotlist else b""
            if not args.shotlist or sr.get("shotlist_sha256") \
                    != hashlib.sha256(sl_bytes).hexdigest():
                sr_outcome = "ERROR"
                sr_detail = ("the samples record does not "
                             "bind the join's shotlist by "
                             "hash — the samples derivation "
                             "cannot run")
            else:
                import importlib.util as _ilu
                _spec = _ilu.spec_from_file_location(
                    "package_render_inputs",
                    TOOLS / "package_render_inputs.py")
                _pri = _ilu.module_from_spec(_spec)
                _spec.loader.exec_module(_pri)
                _data = json.loads(
                    (Path(args.project) / "src" / "data.json")
                    .read_text())
                _pkg_ids, _pkg_res = _pri._data_envelope(_data)
                # v2.11 Batch 15 (H12) + Batch 16
                # (Class A): the plan envelope is
                # DERIVED from the shotlist this record
                # binds by hash (verified just above) —
                # the record's plan_shot_ids are a
                # cross-check, never the source: a
                # padded list used to shrink the
                # envelope until a full package derived
                # SAMPLES. A record whose list disagrees
                # with its own bound shotlist is an
                # ERROR, not a plan.
                _sl_ids = [s["shot_id"] for s in
                           json.loads(sl_bytes)["shots"]]
                if sr.get("plan_shot_ids") is not None \
                        and sr["plan_shot_ids"] != _sl_ids:
                    raise ValueError(
                        "the samples record's plan ids "
                        "disagree with the shotlist it "
                        "binds by hash")
                _plan_ids = _sl_ids
                _kind = _pri.derive_package_kind(
                    _pkg_ids, _pkg_res, _plan_ids)
                if _kind != "SAMPLES":
                    sr_outcome = "ERROR"
                    sr_detail = ("the package claims samples "
                                 "but derives " + _kind
                                 + " against the plan envelope "
                                 "— refusing the NOT_APPLICABLE "
                                 "determinism record")
                else:
                    sr_detail = ("samples kind re-derived "
                                 "against the plan envelope "
                                 "(package_render_inputs "
                                 "derivation); no preflight "
                                 "record exists for a samples "
                                 "join, so the spot-check did "
                                 "not run")
        except (OSError, ValueError, KeyError, TypeError) as exc:
            sr_outcome = "ERROR"
            sr_detail = ("the samples derivation could not "
                         "run: " + str(exc)[:160])
        det_entries.append({
            "gate": "determinism_check", "check_id": "spot-check",
            "section": "", "outcome": sr_outcome,
            "detail": sr_detail})
    elif args.shotlist:
        det_entries.append({
            "gate": "determinism_check", "check_id": "spot-check",
            "section": "", "outcome": "NOT_APPLICABLE",
            "detail": "no --preflight-record supplied to this "
                      "join; the spot-check did not run"})
    if det_entries:
        report_outcomes(det_entries)
        record_gate_outcomes(record_path, det_entries)
        # Six-gate rule (2026-12-19): determinism is not
        # core gate evidence — every non-PASS outcome is
        # recorded loudly in gate_outcomes for triage and
        # never blocks the join, governed or not.
        for e in det_entries:
            if e["outcome"] == "FAIL":
                print("determinism_check FAIL — recorded in "
                      "gate_outcomes for triage; advisory, "
                      "does not block the join (six-gate)")
        _adv = sum(1 for e in det_entries
                   if e["outcome"] != "PASS")
        if _adv:
            print(f"determinism: {_adv} advisory "
                  "non-PASS recorded, not blocking")
    if _fg_refusal is not None:
        raise SystemExit(_fg_refusal)
    # check_render's phases and entries, recorded after the
    # determinism entries exactly where the serial join
    # wrote them.
    for _call in _cr_deferred:
        _call[0](*_call[1:])
    if args.audio_master:
        # v2.11 Batch 15 (item A; Hark C1 + R-B13-1): the
        # deliverable gate runs on out/final.mp4 after
        # assembly — ALWAYS, not only for a lone segment —
        # with the audio master bound in, so the
        # sync_offset leg proves the bake's placement on
        # the joined file itself. The verdict is recorded
        # bound to final.mp4's SHA-256; a FAIL fails the
        # invocation.
        #
        # Batch 16 (Class A, verify-d D2 + verify-c C2):
        # the plan is DERIVED from data.json's FULL
        # segment list — never from the joined subset
        # and never from the caller. --plan-frames may
        # only CONFIRM the derived total; a mismatch is
        # an ERROR entry, not a shorter plan the gate
        # then blesses. A --segments SUBSET join's
        # final.mp4 is not the episode deliverable: the
        # gate does not run on it and the entry records
        # NOT_RUN with the reason, so no seal can ever
        # read a subset run as a deliverable verdict.
        # --spec is forwarded to the gate (it used to
        # stop at this driver, so the gate judged
        # against its default spec while the chunks
        # bound another), and the gate's printed spec /
        # file hashes are cross-checked against the
        # bound spec and the file on disk.
        final_path = out / "final.mp4"
        full_total = sum(s["frames"]
                         for s in data["segments"])
        all_ids = [s["id"] for s in data["segments"]]
        subset = [s["id"] for s in segments] != all_ids
        fg_entry = {"gate": "final_gates",
                    "check_id": "final_gates:final",
                    "section": ""}
        # v2.11 Batch 17 (B17-1; Hark seed r3v): the
        # verdict entry names the preflight record this
        # render consumed, by hash, so the seal can judge
        # that record's own verdicts instead of trusting
        # that the scene_sample stage saw the same one.
        if args.preflight_record:
            try:
                fg_entry["preflight_sha256"] = hashlib.sha256(
                    Path(args.preflight_record).expanduser()
                    .read_bytes()).hexdigest()
            except OSError:
                pass
        if args.plan_frames is not None \
                and args.plan_frames != full_total:
            fg_entry.update(
                outcome="ERROR",
                detail=f"--plan-frames {args.plan_frames} "
                       f"does not confirm the plan derived "
                       f"from data.json's full segment list "
                       f"({full_total} frames) — the "
                       f"caller-supplied plan is refused; "
                       f"the gate did not run (v2.11 "
                       f"Batch 16, Class A, D2)")
            fails += 1
            report_outcomes([fg_entry])
            record_gate_outcomes(record_path, [fg_entry])
        elif subset:
            fg_entry.update(
                outcome="NOT_RUN",
                detail="subset join (--segments "
                       + ",".join(s["id"] for s in segments)
                       + ") — its final.mp4 is not the "
                       "episode deliverable, so the "
                       "deliverable gate did not run on "
                       "it and no verdict is recorded "
                       "(v2.11 Batch 16, Class A, D2)")
            report_outcomes([fg_entry])
            record_gate_outcomes(record_path, [fg_entry])
        elif _assembly_failed:
            # Round 3 #14: this assembly failed — any
            # final.mp4 present is partial/stale and is
            # never gated as the new deliverable.
            fg_entry.update(
                outcome="ERROR",
                detail="assembly failed in this "
                       "invocation (see the assembly "
                       "entries above) — the deliverable "
                       "gate did not run on a partial or "
                       "stale final.mp4")
            fails += 1
            report_outcomes([fg_entry])
            record_gate_outcomes(record_path, [fg_entry])
        elif not final_path.exists():
            # Assembly was attempted (an audio master was
            # bound) but produced no deliverable — the
            # bake refusal above is the usual cause. The
            # gate entry still records, as an ERROR, so
            # the run record never goes silent about the
            # deliverable gate (Batch 16 run18 finding:
            # guarding this block on final.mp4's
            # existence erased the entry entirely).
            fg_entry.update(
                outcome="ERROR",
                detail="assembly produced no final.mp4 "
                       "(see the assembly entries above) "
                       "— the deliverable gate did not "
                       "run (v2.11 Batch 16, Class A, D2)")
            fails += 1
            report_outcomes([fg_entry])
            record_gate_outcomes(record_path, [fg_entry])
        else:
            # Programme item a: the gate command was built
            # once, before the check_render block — and when
            # its run conditions already held there, the gate
            # itself was launched in a thread beside
            # check_render and is awaited here (the verdict
            # path below is unchanged either way).
            if _fg_launch is not None:
                _fg_thread, _fg_box = _fg_launch
                _fg_thread.join()
                if "error" in _fg_box:
                    raise _fg_box["error"]
                r = _fg_box["r"]
                secs = _fg_box["secs"]
            else:
                t0 = time.perf_counter()
                r = run(_fg_cmd)
                secs = round(time.perf_counter() - t0, 3)
            now_phase(record_path, {
                "name": "gates:final_gates",
                "seconds": secs, "outer": True,
                "exit": r.returncode})
            emit_gate_output(out, "final_gates", r)
            if r.returncode != 0:
                fails += 1
            fg_outcome = {0: "PASS", 1: "FAIL"}.get(
                r.returncode, "ERROR")
            if fg_outcome == "ERROR":
                fails += 1
            _fg_out = r.stdout or ""

            def _printed(key):
                pos = _fg_out.find(key + "=")
                if pos < 0:
                    return None
                return _fg_out[pos + len(key) + 1:
                               pos + len(key) + 65].strip()

            fg_spec = _printed("spec_sha256")
            fg_file = _printed("file_sha256")
            own_hash = sha256_file(final_path)
            problems = []
            if fg_file is None:
                problems.append("the gate did not print "
                                "the file hash it judged")
            elif fg_file != own_hash:
                problems.append(
                    f"the gate judged file {fg_file[:12]}… "
                    f"but final.mp4 on disk hashes "
                    f"{own_hash[:12]}…")
            bound_spec = sha256_file(
                Path(args.spec).expanduser()
                if args.spec else DEFAULT_SPEC_PATH)
            if fg_spec != bound_spec:
                problems.append(
                    f"the gate judged against spec "
                    f"{(fg_spec or 'none')[:12]}… but "
                    f"this invocation bound "
                    f"{bound_spec[:12]}… (--spec was "
                    f"not honoured)")
            # The gate's machine receipt: the entry below
            # binds its hash and the checker hashes it
            # names, so the seal can re-verify the exact
            # receipt file in the packet instead of
            # trusting this entry's outcome word. The
            # receipt is cross-checked here against the
            # film/spec/exit code of THIS run and the
            # canonical checker files; any mismatch (or a
            # missing/unreadable receipt) is a problem,
            # and a PASS with problems becomes ERROR.
            receipt_sha = None
            receipt_checker = None
            try:
                _receipt_raw = _fg_receipt_path.read_bytes()
                receipt_sha = hashlib.sha256(
                    _receipt_raw).hexdigest()
                _receipt = json.loads(_receipt_raw)
            except (OSError, ValueError) as _rexc:
                _receipt = None
                problems.append(
                    "the gate wrote no readable receipt "
                    f"at {_fg_receipt_path} ({_rexc}) — "
                    "the verdict has no machine receipt "
                    "to bind")
            if _receipt is not None:
                if not isinstance(_receipt, dict):
                    problems.append(
                        "the gate receipt is not a JSON "
                        "object — the verdict has no "
                        "machine receipt to bind")
                else:
                    receipt_checker = _receipt.get(
                        "checker_sha256")
                    if _receipt.get("exit_code") \
                            != r.returncode:
                        problems.append(
                            "the gate receipt names exit "
                            f"code {_receipt.get('exit_code')!r}"
                            f" but the gate exited "
                            f"{r.returncode}")
                    if _receipt.get("film_sha256") \
                            != own_hash:
                        problems.append(
                            "the gate receipt binds film "
                            f"{str(_receipt.get('film_sha256'))[:12]}…"
                            f" but final.mp4 on disk hashes "
                            f"{own_hash[:12]}…")
                    if _receipt.get("spec_sha256") \
                            != bound_spec:
                        problems.append(
                            "the gate receipt binds spec "
                            f"{str(_receipt.get('spec_sha256'))[:12]}…"
                            f" but this invocation bound "
                            f"{bound_spec[:12]}…")
                    _rv = _receipt.get("verdicts")
                    if not isinstance(_rv, dict) or not _rv:
                        problems.append(
                            "the gate receipt carries no "
                            "per-check verdicts")
                    else:
                        _core_fg = [
                            rid.split(".", 1)[1]
                            for rid in
                            lean_contract.CORE_IDS
                            if rid.startswith(
                                "final_gates.")]
                        _missing = [
                            c for c in _core_fg
                            if _rv.get(c) != "PASS"]
                        if _missing and r.returncode == 0:
                            problems.append(
                                "the gate receipt does "
                                "not prove core PASS for "
                                + ", ".join(_missing))
                    _want_checkers = {
                        "final_gates": "final_gates.py",
                        "counter_film_check":
                            "counter_film_check.py",
                        "unexpected_text_scan":
                            "unexpected_text_scan.py"}
                    if not isinstance(receipt_checker, dict) \
                            or set(receipt_checker) \
                            != set(_want_checkers):
                        problems.append(
                            "the gate receipt does not bind "
                            "exactly the final_gates / "
                            "counter_film_check / "
                            "unexpected_text_scan checker "
                            "hashes")
                    else:
                        for _cname, _cfile in \
                                _want_checkers.items():
                            try:
                                _canon = sha256_file(
                                    TOOLS / _cfile)
                            except OSError:
                                _canon = None
                            if receipt_checker.get(_cname) \
                                    != _canon:
                                problems.append(
                                    "the gate receipt binds "
                                    f"{_cname} checker "
                                    f"{str(receipt_checker.get(_cname))[:12]}…"
                                    " but the canonical "
                                    f"{_cfile} hashes "
                                    f"{str(_canon)[:12]}…")
            if problems and fg_outcome == "PASS":
                fg_outcome = "ERROR"
                fails += 1
            fg_detail = (f"final.mp4 sha256={own_hash}; "
                         f"exit code {r.returncode}")
            if fg_spec:
                fg_detail += f"; spec_sha256={fg_spec}"
            else:
                fg_detail += ("; spec_sha256 NOT REPORTED "
                              "by the gate run")
            if problems:
                fg_detail += "; " + "; ".join(problems)
            # Advisory shadow verdicts ride the recorded
            # detail (never the outcome): the run record
            # shows small_speaker_check /
            # unexpected_text_scan ran or honestly did not.
            _adv = [ln.strip() for ln in _fg_out.splitlines()
                    if ln.startswith("advisory:")]
            fg_detail += ("; " + _adv[-1]) if _adv else \
                "; advisory: NOT REPORTED by the gate run"
            fg_detail += (f"; receipt_sha256={receipt_sha}"
                          if receipt_sha else
                          "; receipt_sha256 NOT WRITTEN "
                          "by the gate run")
            fg_entry.update(
                outcome=fg_outcome, detail=fg_detail,
                file_sha256=own_hash,
                spec_sha256=fg_spec,
                receipt_sha256=receipt_sha,
                checker_sha256=receipt_checker)
            report_outcomes([fg_entry])
            record_gate_outcomes(record_path, [fg_entry])
            print(f"final_gates: exit {r.returncode}, "
                  f"{secs}s")
    # --- invocation attribution (v2.11, W1) -------------------
    # The record states the invocation's wall and how much of
    # it the phases cover. The E10 join spent ~46% of its wall
    # inside calls no phase timed (the joined-segment probes
    # ran outside their phase's seconds); the remainder is a
    # named field now, never a silent gap. The sum counts
    # only OUTER spans (phases marked "outer", plus flat
    # phases): nested phases (join:X contains join-proof:X;
    # render-wall contains the render:* phases) are detail,
    # never summed — summing them double-counts (PM-B11-4,
    # caught by the E10 replay's first attribution: -71%).
    if record_path is not None:
        wall = round(time.perf_counter() - wall_start, 3)
        now_phase(record_path, {"name": "join-wall",
                                "seconds": wall, "outer": True})
        record = json.loads(record_path.read_text())
        attributed = round(sum(
            p.get("seconds", 0) for p in record.get("phases", [])
            if p.get("name") != "join-wall" and p.get("outer")),
            3)
        record["attribution"] = {
            "wall_seconds": wall,
            "attributed_seconds": attributed,
            "unattributed_seconds": round(wall - attributed, 3),
            "unattributed_fraction": round(
                (wall - attributed) / wall, 4) if wall else 0.0,
        }
        _write_run_record(record_path, record)
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
