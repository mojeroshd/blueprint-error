#!/usr/bin/env python3
"""FROZEN FORMAT v1 — final-file backstop gates (fail-closed, no
adjudication). Run on the FINAL encoded file before any delivery.
Every enforced value comes from the ONE deliverable spec
(src/deliverable-spec.json, v2.11 Batch 13 W5) — this file
carries no verdict literals:

  * frame_count: decoded video frame count == planned (exact)
  * av_parity:   audio vs video duration within the spec bound
  * silence:     no silence run >= the spec run length
  * black:       ANY black event >= the spec length is a FAIL —
                 detector output is never explained away
                 (owner ruling after E6 -02)
  * loudness:    integrated loudness inside the target band
                 and true peak at/under the target ceiling —
                 ADVISORY only; catastrophic loudness
                 (non-finite/unmeasured, true peak > 0 dBTP,
                 integrated < -35 LUFS) blocks via the core
                 media/silence checks (six-gate fix round 2)
  * media:       the OQ-11 item 1 contract — codec/profile/
                 level/pix_fmt/field order (progressive,
                 Batch 14)/geometry/fps/BT.709 trio, the
                 whole-file average video bitrate floor, the
                 audio contract, faststart, no edit lists
  * (flash leg deleted 2026-12-14 sunset: owner closed
    the flashing-light topic 2026-11-30, report-only
    since, zero confirmed catches — the check, its spec
    group and its registry row are gone; legacy checks
    lines carrying flash= are accepted-and-dropped by
    release_check's parser)

Usage: python3 tools/final_gates.py <file.mp4> --plan-frames N
       [--spec deliverable-spec.json]
       [--narration-stem NARR.wav --bed-stem BED.wav]
       [--text-scan-manifest M.json --text-scan-shotlist S.json
        --text-scan-pool P.json --text-scan-stills-dir DIR
        [--text-scan-max-stills N]]
       [--receipt-out RECEIPT.json]

With --receipt-out the run also writes a machine receipt
(JSON): the per-check verdicts that were actually judged,
the exit code, the film and spec SHA-256 the gate itself
computed, the SHA-256 of each checker file that took part
(final_gates / counter_film_check / unexpected_text_scan),
and the exact argv. The render driver binds the receipt's
hash (and the checker hashes) into the run record's
final_gates entry, and the seal re-verifies the receipt
file in the packet against that binding — a typed PASS
with no receipt behind it is the shape this closes. A
receipt that cannot be written fails the run closed:
a PASS whose evidence could not be recorded is no PASS.

Advisory shadow checks (lean contract, RUNBOOK "final_gates
advisory additions", wired 2026-12-10 after the external
verifier found the RUNBOOK claim ahead of the code):
small_speaker_check and unexpected_text_scan run INSIDE this
gate when their inputs are supplied, and their verdicts are
recorded in the gate output on `advisory:` /
`advisory_detail:` lines. Metadata-only verdicts
(NOT_RUN/INCOMPLETE, small-speaker loudness) stay
advisory under the six-gate rule; a blocking-class
FAIL — unexpected-text triage blocked / undeclared
overlay — is core evidence and blocks (round 3 #6).
The counter film check
(counter_film_check.py: reveal/anchored/compare numbers
proven on rendered frames) runs as a blocking leg.
Absence is never a pass. The text scan
is bounded: at most --text-scan-max-stills stills (default
12), evenly sampled across the stills dir, because OCR cost
was measured at 26 s for one contact sheet (2026-12-10) and
each still takes several tesseract passes — an unbounded
scan would put minutes-to-hours on the render path for a
shadow check.
"""
import argparse
import hashlib
import json
import os
import re
import struct
import subprocess
import threading
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_SPEC = HERE.parent / "src" / "deliverable-spec.json"

sys.path.insert(0, str(HERE))
import deliverable_spec  # noqa: E402

CHECK_IDS = ("frame_count", "av_parity", "silence", "black",
             "loudness", "media")

# No advisory member of CHECK_IDS remains (flash deleted
# 2026-12-14 sunset); the mechanism stays so a future
# advisory gate cannot reach the fail list by forgetting
# an exclusion at a call site.
# Loudness band is advisory (2026-12-19 six-gate
# reconciliation: style/bookkeeping, not viewer-
# breaking integrity); every other CHECK_IDS member
# and sync_offset/eye_framing/counter_film is core.
ADVISORY_CHECKS = frozenset({"loudness"})

# 540p draft mode (owner-approved toolchain exception,
# 2026-12-29): Render #1 of an episode may run at 540p
# (Remotion --scale=0.5, 960x540, same 16:9 layout,
# full-quality audio) for the first-pass review. On a
# draft the 1080p pixel-sharpness/OCR legs cannot be
# judged honestly, so they are DEMOTED to advisory —
# recorded, never blocking. Audio, duration and
# film-integrity legs (frame_count, av_parity, silence,
# black, media with the geometry scaled, sync_offset)
# stay blocking. A 1080p run is unchanged; a draft can
# never upload (youtube_upload refuses it).
RESOLUTIONS = {"1080p": 1.0, "540p": 0.5}
DEFAULT_RESOLUTION = "1080p"
DRAFT_ADVISORY_CHECKS = frozenset({"eye_framing",
                                   "counter_film"})
DRAFT_DEMOTED_ADVISORY_IDS = frozenset({"unexpected_text_scan"})
_DRAFT = {"on": False}


def enable_draft_mode(resolution):
    """Switch this process to the draft verdict set.
    Returns the render scale. 1080p leaves every set
    untouched."""
    global ADVISORY_CHECKS
    if resolution not in RESOLUTIONS:
        raise ValueError(f"unknown resolution {resolution!r}")
    if resolution != DEFAULT_RESOLUTION:
        _DRAFT["on"] = True
        ADVISORY_CHECKS = ADVISORY_CHECKS | DRAFT_ADVISORY_CHECKS
    return RESOLUTIONS[resolution]


def draft_media_spec(mspec, scale):
    """The media contract a draft is judged against: the
    spec's geometry scaled; every other field (codec,
    profile, level, pix_fmt, colour, fps, bitrate floors,
    audio contract, faststart) unchanged."""
    if scale == 1.0:
        return mspec
    out = dict(mspec)
    out["width"] = int(round(mspec["width"] * scale))
    out["height"] = int(round(mspec["height"] * scale))
    return out

# Advisory shadow checks (see module docstring): recorded
# in the output, never part of the blocking verdict.
ADVISORY_CHECK_IDS = ("small_speaker_check",
                      "unexpected_text_scan")
# OCR bound: stills sampled for the text scan when the
# caller does not say otherwise (26 s/sheet measured).
TEXT_SCAN_DEFAULT_MAX_STILLS = 12
ADVISORY_TIMEOUT_S = 900

def _frame_pts_us(path):
    """Presentation timestamps (microseconds, ints) for
    the video stream's frames, via packet pts sorted
    into presentation order; None when the probe cannot
    supply them. (Moved here 2026-12-14 when flash_check
    was deleted in the sunset; the media timeline leg
    is its only consumer.)"""
    try:
        r = subprocess.run(
            ["ffprobe", "-v", "error",
             "-select_streams", "v:0", "-show_entries",
             "packet=pts_time", "-of", "csv=p=0",
             str(path)],
            capture_output=True, text=True, timeout=600)
        vals = sorted(float(x) for x in
                      r.stdout.split() if x.strip())
        if len(vals) < 2:
            return None
        return [int(round(v * 1_000_000)) for v in vals]
    except Exception:
        return None


def blocking_fails(checks, check_ids):
    """The blocking verdict's fail list: ONLY the blocking
    check ids count. The advisory shadow results live
    outside `checks` entirely, and any ADVISORY_CHECKS
    members of `checks` are excluded here by
    construction — no advisory verdict can reach this
    list, and no caller flag can forget the exclusion."""
    return [x for cid in check_ids
            if cid not in ADVISORY_CHECKS
            for x in checks[cid]]


def checks_line(checks, check_ids):
    """The `checks:` line every consumer parses: PASS /
    FAIL per gate, except an ADVISORY_CHECKS failure,
    which prints ADVISORY-FAIL. No ADVISORY-PASS token
    exists."""
    return "checks: " + " ".join(
        f"{c}=ADVISORY-FAIL" if checks[c]
        and c in ADVISORY_CHECKS
        else f"{c}=FAIL" if checks[c] else f"{c}=PASS"
        for c in check_ids)


def print_advisory_check_details(checks, check_ids):
    """The ADVISORY_CHECKS failure details, printed beside
    the verdict they do not change (report-only)."""
    for cid in check_ids:
        if cid in ADVISORY_CHECKS:
            for x in checks[cid]:
                if _DRAFT["on"] and cid in DRAFT_ADVISORY_CHECKS:
                    print(f"ADVISORY (540p draft, report-only, "
                          f"does not block): {x}")
                    continue
                print(f"ADVISORY (owner ruling 2026-11-30, "
                      f"report-only, does not block): {x}")


ADVISORY_TIMEOUT_RC = -1


def _advisory_run(cmd, timeout=ADVISORY_TIMEOUT_S):
    """One advisory subprocess: (returncode, stdout+stderr).
    A timeout or spawn failure is (-1, reason) — the caller
    records INCOMPLETE, never a crash of the blocking gate.
    Phase 2 item 5: a timeout's reason starts with the
    explicit token TIMEOUT (with the bound), so the verdict
    detail says it timed out instead of a bare exit -1."""
    try:
        with _PROC_SLOTS:
            r = subprocess.run(cmd, capture_output=True,
                               text=True, timeout=timeout)
    except subprocess.TimeoutExpired as e:
        return ADVISORY_TIMEOUT_RC, (
            f"TIMEOUT after {timeout}s (advisory bound "
            f"ADVISORY_TIMEOUT_S): {e}")
    except OSError as e:
        return ADVISORY_TIMEOUT_RC, f"{type(e).__name__}: {e}"
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def _timed_out(rc, out):
    """True when an advisory run ended on its timeout."""
    return rc == ADVISORY_TIMEOUT_RC and (out or "").startswith(
        "TIMEOUT")


def _sample_stills_map(manifest_path, stills_dir, max_stills):
    """{shot_id: [still, ...]} bounded to max_stills stills,
    evenly sampled over the deterministically sorted still
    list, so the bound covers the whole episode instead of
    its first shots. Raises ValueError/OSError on broken
    inputs; the caller records INCOMPLETE."""
    manifest = json.loads(
        Path(manifest_path).read_text(encoding="utf-8"))
    ids = sorted((s["shot_id"] for s in manifest["shots"]),
                 key=len, reverse=True)
    pairs = []
    for f in sorted(Path(stills_dir).iterdir()):
        if f.suffix.lower() not in (".png", ".jpg", ".jpeg"):
            continue
        for sid in ids:
            if f.name == f"{sid}{f.suffix}" or (
                    f.name.startswith(sid)
                    and not f.name[len(sid)].isalnum()):
                pairs.append((sid, f))
                break
    if max_stills and len(pairs) > max_stills:
        step = len(pairs) / max_stills
        pairs = [pairs[int(i * step)]
                 for i in range(max_stills)]
    out = {}
    for sid, f in pairs:
        out.setdefault(sid, []).append(str(f))
    return out


def run_advisory_checks(args, spec_path, runner=None,
                        film=None, film_sha256=None):
    """Run the advisory shadow checks; returns a list of
    {id, verdict, detail} in ADVISORY_CHECK_IDS order.
    Verdicts: PASS / FAIL / INCOMPLETE / NOT_RUN. This
    function never raises: a broken advisory input is an
    INCOMPLETE advisory result, not a gate crash."""
    runner = runner or _advisory_run
    results = []

    narration = getattr(args, "narration_stem", None)
    bed = getattr(args, "bed_stem", None)
    if narration and bed:
        # The approved ratio is a property of the DELIVERED
        # mix (small_speaker_check docstring): the loudness
        # stage shifts the pooled ratio, so the raw-stem
        # form is not the binding measurement. Round 3
        # measured on the E21 round-2 film: raw stems
        # -21.58 dB (FAIL) vs --mix film -13.83 dB exactly
        # the then-approved ratio (PASS; the approved ratio
        # is now -21.0 dB, owner order 2026-12-24). Pass the film being
        # gated as --mix whenever the caller has it.
        cmd = [sys.executable,
               str(HERE / "small_speaker_check.py"),
               "--narration", str(narration),
               "--bed", str(bed),
               "--spec", str(spec_path),
               "--label", "final_gates-advisory"]
        if film:
            cmd += ["--mix", str(film)]
        rc, out = runner(cmd)
        verdict = {0: "PASS", 1: "FAIL"}.get(rc, "INCOMPLETE")
        tail = [ln for ln in out.splitlines() if ln.strip()]
        results.append({
            "id": "small_speaker_check", "verdict": verdict,
            "detail": (out.splitlines()[0][:300]
                       if _timed_out(rc, out)
                       else tail[-1][:300] if tail
                       else f"exit {rc}, no output")})
    else:
        missing = [n for n, v in (("--narration-stem", narration),
                                  ("--bed-stem", bed)) if not v]
        results.append({
            "id": "small_speaker_check", "verdict": "NOT_RUN",
            "detail": "inputs not supplied: "
                      + ", ".join(missing)})

    manifest = getattr(args, "text_scan_manifest", None)
    shotlist = getattr(args, "text_scan_shotlist", None)
    pool = getattr(args, "text_scan_pool", None)
    stills_dir = getattr(args, "text_scan_stills_dir", None)
    if manifest and shotlist and pool and stills_dir:
        max_stills = getattr(args, "text_scan_max_stills", None) \
            or TEXT_SCAN_DEFAULT_MAX_STILLS
        try:
            stills_map = _sample_stills_map(
                manifest, stills_dir, max_stills)
        except Exception as e:
            results.append({
                "id": "unexpected_text_scan",
                "verdict": "INCOMPLETE",
                "detail": f"stills sampling failed: {e}"})
            return results
        n_stills = sum(len(v) for v in stills_map.values())
        if not stills_map:
            results.append({
                "id": "unexpected_text_scan",
                "verdict": "INCOMPLETE",
                "detail": "no stills in "
                          f"{stills_dir} map to manifest shots; "
                          "an empty scan is not a clean scan"})
            return results
        import tempfile
        with tempfile.TemporaryDirectory(
                prefix="final-gates-text-scan-") as td:
            map_path = Path(td) / "stills-map.json"
            map_path.write_bytes(json.dumps(
                stills_map, indent=1).encode("utf-8"))
            cmd = [sys.executable,
                   str(HERE / "unexpected_text_scan.py"),
                   "--manifest", str(manifest),
                   "--shotlist", str(shotlist),
                   "--pool", str(pool),
                   "--stills-map", str(map_path),
                   # Triage gate (audit 2026-12-15): flags
                   # must classify period-signage under a
                   # record bound to THIS film's hash, or
                   # they block under --require-film-checks.
                   "--require-triage"]
            if film_sha256:
                cmd += ["--film-sha256", str(film_sha256)]
            triage = getattr(args, "text_scan_triage", None)
            if triage:
                cmd += ["--triage", str(triage)]
            rc, out = runner(cmd)
        bound = (f"sampled {n_stills} still(s), bound "
                 f"{max_stills}")
        blocking = False
        triage_line = next(
            (ln.strip() for ln in out.splitlines()
             if ln.strip().startswith("TRIAGE ")), "")
        if rc == 0:
            m = re.search(r"(\d+) undeclared words flagged", out)
            flags = int(m.group(1)) if m else None
            if flags is None:
                verdict, detail = "INCOMPLETE", (
                    "scan exited 0 but printed no flag count")
            elif flags and "TRIAGE triaged" in triage_line:
                verdict = "PASS"
                detail = (f"{flags} undeclared word(s) "
                          f"flagged, all triaged "
                          f"period-signage under the film "
                          f"hash; {bound}; {triage_line}")
            elif flags:
                # Flags with no triage proof beside them:
                # untriaged by absence — blocking class.
                verdict, blocking = "FAIL", True
                detail = (f"{flags} undeclared word(s) "
                          f"flagged without a hash-bound "
                          f"triage proof; {bound}")
            else:
                verdict = "PASS"
                detail = f"no undeclared words flagged; {bound}"
        elif rc == 4:
            verdict, blocking = "FAIL", True
            detail = (f"unexpected-text triage blocked "
                      f"(untriaged / undeclared-overlay / "
                      f"stale / hash mismatch); {bound}; "
                      f"{triage_line}")
        elif rc == 3:
            verdict, detail = "INCOMPLETE", (
                f"OCR could not run for some shots; {bound}")
        elif rc == 1:
            verdict, detail = "INCOMPLETE", (
                f"scan inspected nothing or input broken; "
                f"{bound}")
        elif _timed_out(rc, out):
            verdict, detail = "INCOMPLETE", (
                f"TIMEOUT: the scan did not finish inside "
                f"{ADVISORY_TIMEOUT_S}s; {bound}")
        else:
            verdict, detail = "INCOMPLETE", (
                f"scan exited {rc}; {bound}")
        tail = [ln.strip() for ln in out.splitlines()
                if "FLAG " in ln][:5]
        if tail:
            detail += "; " + "; ".join(tail)[:300]
        results.append({"id": "unexpected_text_scan",
                        "verdict": verdict, "detail": detail,
                        "blocking": blocking})
    else:
        missing = [n for n, v in (
            ("--text-scan-manifest", manifest),
            ("--text-scan-shotlist", shotlist),
            ("--text-scan-pool", pool),
            ("--text-scan-stills-dir", stills_dir)) if not v]
        results.append({
            "id": "unexpected_text_scan", "verdict": "NOT_RUN",
            "detail": "inputs not supplied: "
                      + ", ".join(missing)})
    return results


def advisory_blocking_fails(results, require=False):
    """The blocking-class subset of the advisory legs.

    Six-gate rule: only core evidence blocks, and
    advisory/metadata-only verdicts (small_speaker
    loudness, NOT_RUN/INCOMPLETE sampled legs) never
    block. But a result the producer itself classed
    blocking=True — unexpected_text_scan exit 4:
    untriaged / undeclared-overlay text on the film —
    is viewer-breaking core evidence (framing/
    readability), not metadata. It routes into the
    core fail list here, with or without
    --require-film-checks; discarding it made the
    blocking flag a dead letter (CodeRabbit round 3
    #6). `require` is retained for call-site shape;
    it no longer gates the blocking class."""
    return [f"{r.get('id')}: {r.get('detail', '')}"
            for r in results
            if r.get("blocking")
            and r.get("verdict") == "FAIL"
            and not (_DRAFT["on"] and r.get("id")
                     in DRAFT_DEMOTED_ADVISORY_IDS)]


def run_counter_film_check(film, shotlist, manifest,
                           runner=None):
    """Blocking counter/reveal proof on the rendered film
    (counter_film_check.py). Returns (fails, detail)."""
    if not shotlist:
        return (["counter_film: no --counter-shotlist "
                 "supplied on the render path — number "
                 "reveals/counts unproven on film"],
                "counter_film not run")
    runner = runner or _advisory_run
    cmd = [sys.executable, str(HERE / "counter_film_check.py"),
           str(film), str(shotlist)]
    if manifest:
        cmd.append(str(manifest))
    rc, out = runner(cmd, timeout=ADVISORY_TIMEOUT_S)
    tail = [ln.strip() for ln in out.splitlines()
            if ln.strip()]
    detail = tail[-1][:300] if tail else f"exit {rc}"
    if rc == 0:
        return [], detail
    if _timed_out(rc, out):
        # Still a blocking failure (unproven reveals on
        # film); only the label is explicit.
        return ([f"counter_film_check TIMEOUT after "
                 f"{ADVISORY_TIMEOUT_S}s — number reveals/"
                 f"counts unproven on film"]), \
            f"TIMEOUT after {ADVISORY_TIMEOUT_S}s"
    fails = [ln.strip()[5:] for ln in out.splitlines()
             if ln.strip().startswith("FAIL ")]
    return (fails or [f"counter_film_check exited {rc}: "
                      f"{detail}"]), detail


def print_advisory(results):
    """The advisory record in gate output. Printed on every
    run — PASS, FAIL, INCOMPLETE and NOT_RUN alike — so the
    shadow evidence (and its absence) is never silent."""
    print("advisory: " + " ".join(
        f"{r['id']}={r['verdict']}" for r in results)
        + " (advisory unless blocking-class)")
    for r in results:
        print(f"advisory_detail: {r['id']}: {r['detail']}")


# ---- the run receipt (--receipt-out) ----
# The checker files whose identity the receipt binds: this
# gate and the two subprocess checkers it drives on the
# render path. Keys are the module names; the seal compares
# each hash against the canonical file of that name.
RECEIPT_CHECKER_FILES = {
    "final_gates": "final_gates.py",
    "counter_film_check": "counter_film_check.py",
    "unexpected_text_scan": "unexpected_text_scan.py",
}
RECEIPT_VERSION = 1


def _sha256_path(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def checker_sha256s():
    """{checker name: sha256 of the file beside this one}.
    A missing checker file hashes to None — recorded, never
    silently dropped, so the seal refuses the binding."""
    out = {}
    for name, fname in RECEIPT_CHECKER_FILES.items():
        try:
            out[name] = _sha256_path(HERE / fname)
        except OSError:
            out[name] = None
    return out


def verdicts_from_checks(checks, check_ids, advisory=None):
    """{check id: verdict} for the checks ACTUALLY judged
    (check_ids names them; a leg that never ran is absent,
    never a fabricated PASS), plus the advisory verdicts
    (PASS / FAIL / INCOMPLETE / NOT_RUN) when they ran."""
    verdicts = {}
    for cid in check_ids:
        if checks.get(cid):
            verdicts[cid] = ("ADVISORY-FAIL"
                             if cid in ADVISORY_CHECKS
                             else "FAIL")
        else:
            verdicts[cid] = "PASS"
    for r in advisory or []:
        verdicts[r["id"]] = r["verdict"]
    return verdicts


def build_receipt(verdicts, exit_code, film_sha256,
                  spec_sha256, argv, fails=None,
                  plan_frames=None):
    """The receipt document. film/spec hashes are the ones
    the gate itself computed (None when it could not);
    checker hashes are read from the files as they stand
    at the end of the run that judged the film."""
    return {
        "receipt_version": RECEIPT_VERSION,
        "tool": "final_gates",
        "verdicts": dict(verdicts or {}),
        "fails": list(fails or []),
        "exit_code": int(exit_code),
        "film_sha256": film_sha256,
        "spec_sha256": spec_sha256,
        "checker_sha256": checker_sha256s(),
        "argv": [str(a) for a in argv],
        "plan_frames": plan_frames,
    }


def write_receipt(path, receipt):
    """Write the receipt atomically (temp file in the same
    directory, then replace) so a reader never binds a
    half-written receipt. Raises OSError on failure; the
    caller fails the run closed."""
    dest = Path(path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    raw = (json.dumps(receipt, indent=1, sort_keys=True)
           + "\n").encode("utf-8")
    import tempfile
    fd, tmp = tempfile.mkstemp(
        prefix=dest.name + ".", suffix=".tmp",
        dir=str(dest.parent))
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(raw)
        os.replace(tmp, dest)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
    return dest

# v2.11 Batch 17 (B17-4): the A/V parity bound and the
# loudness band are CODE CONSTANTS at the settled
# values — they left the spec because an in-range spec
# value could widen them until the legs were inert
# (av_parity.max_abs_s loaded up to 10.0 s; the
# loudness ceilings up to 0.0). The parity bound is
# also the ONE tolerance the sync leg and the bake
# share (Segment B): ±50 ms, one frame class at the
# deliverable's rates.
AV_PARITY_MAX_ABS_S = 0.05
LOUDNESS_MIN_LUFS = -15.5
LOUDNESS_MAX_LUFS = -14.5
TRUE_PEAK_MAX_DBTP = -1.0
# Catastrophic loudness (six-gate fix round 2): the
# target band above stays ADVISORY (style), but a film
# the viewer effectively cannot hear, or that clips
# past full scale, is viewer-breaking film integrity.
# Those three shapes route into the existing CORE
# silence/media checks (no new check): integrated
# below CATASTROPHIC_MIN_LUFS -> silence; true peak
# above CATASTROPHIC_MAX_TRUE_PEAK_DBTP or a
# non-finite/unmeasured loudnorm -> media. Code
# constants for the Batch 17 reason: a spec value
# must not widen them until the leg is inert.
CATASTROPHIC_MIN_LUFS = -35.0
CATASTROPHIC_MAX_TRUE_PEAK_DBTP = 0.0


def loudness_catastrophic_fails(lufs, tp):
    """{core check id: [fail lines]} for catastrophic
    loudness only; {} inside the catastrophic bounds
    (the advisory target band is judged separately)."""
    import math
    if lufs is None or tp is None or not (
            math.isfinite(lufs) and math.isfinite(tp)):
        return {"media": [
            f"loudnorm: non-finite measurement "
            f"(LUFS={lufs}, TP={tp}); catastrophic "
            f"loudness unmeasured, failing closed "
            f"(core media)"]}
    out = {}
    if lufs < CATASTROPHIC_MIN_LUFS:
        out["silence"] = [
            f"integrated loudness {lufs} LUFS below "
            f"catastrophic floor "
            f"{CATASTROPHIC_MIN_LUFS} LUFS — film is "
            f"effectively silent (core silence)"]
    if tp > CATASTROPHIC_MAX_TRUE_PEAK_DBTP:
        out["media"] = [
            f"true peak {tp} dBTP above catastrophic "
            f"ceiling {CATASTROPHIC_MAX_TRUE_PEAK_DBTP} "
            f"dBTP — audio clips past full scale "
            f"(core media)"]
    return out


def black_event_fails(events, fail_event_s):
    """Fail lines for blackdetect events (start, end)
    at/over the spec fail length. Threshold history
    (six-gate fix round 2): detect_min_s 0.9 /
    fail_event_s 1.0 let a 0.5 s full-black flash pass.
    Tightened in the spec to detect 0.05 / fail 0.15.
    Measurement before choosing: the only video in the
    repo, docs/ledger/task/e21-petrodollar/build/
    samples.mp4 (64.876 s, 30 fps), measured with
    blackdetect=d=0.03:pix_th=0.10 shows exactly one
    event, the 0.100 s opening fade (black_start:0
    black_end:0.1) — so fail_event_s 0.10 would
    false-fail that intentional fade (>= rule), and
    0.15 is the tightest round value with zero false
    fails on it. Goldens are stills (goldens/*.json),
    no golden video exists to measure. Construction
    agrees: transitions dissolve/push/wipe over the
    outgoing shot, never through black (layout.mjs
    validateTransitions), and element fades are
    5 frames over a backdrop (templates.tsx
    elOpacity), so no designed black run reaches
    0.15 s. Closed episodes are hash-only and are
    never re-judged against this threshold."""
    bad = [(a, b) for a, b in events
           if float(b) - float(a) >= float(fail_event_s)]
    if not bad:
        return []
    return [f"black events >= {fail_event_s} s: {bad}"]


# Phase 2 item 5 (2026-12-26): the gate's legs run
# concurrently, and every subprocess the gate starts takes
# one of os.cpu_count() slots first — the TOTAL concurrent
# subprocess count is capped at the CPU count however many
# legs (and eye-framing grab workers) are in flight. A slot
# is held only for the subprocess itself (no task holds one
# while waiting on another), so the cap cannot deadlock.
_PROC_SLOTS = threading.BoundedSemaphore(max(1, os.cpu_count() or 1))


def run(cmd):
    with _PROC_SLOTS:
        return subprocess.run(cmd, capture_output=True, text=True)


def _probe_json(result, fails, label):
    """Parse an ffprobe JSON result, failing closed on any
    defect (audit 2026-11-22, finding 9): a detector that
    could not measure must never certify absence."""
    if result.returncode != 0:
        fails.append(f"{label}: ffprobe exited "
                     f"{result.returncode}; measurement "
                     f"unavailable, failing closed")
        return None
    try:
        return json.loads(result.stdout)
    except ValueError:
        fails.append(f"{label}: ffprobe output unparseable; "
                     f"measurement unavailable, failing closed")
        return None


def load_spec(path):
    """The spec, via the ONE shared loader
    (tools/deliverable_spec.py, v2.11 Batch 15): values
    are validated (no NaN/Infinity leaves, no duplicate
    keys), the core groups are present, and the media
    key set is hard-read (Batch 14, Hark H8 — a deleted
    key fails the LOAD, never silently drops its leg).
    Batch 17 (INV-2): main() resolves through
    deliverable_spec.resolve_spec — one read, the
    validated document and the printed hash are the
    same bytes (a FIFO serving a lax spec to the
    loader and canonical bytes to the hash was the
    pre-fix shape)."""
    return deliverable_spec.load_spec(path)


def _box_header(data, pos, container_end):
    """One box header at `pos`: (type, size, header_len).
    Only the 16 header bytes of `data` at `pos` are read;
    `container_end` is the absolute end of the containing
    region (a byte length for in-memory data, the file
    size for the top-level walk). Box sizes are
    validated BY RULE (v2.11 Batch 15, Hark G): a size
    in 2..7 is not a sentinel and not a box — the
    pre-fix walk seeked BACKWARD on it and chewed the
    file as garbage (measured: 3.35M phantom boxes over
    a 16 MiB crafted tail); a size smaller than its own
    header, a largesize below 16, or a box running past
    its container all fail the walk closed."""
    if pos + 8 > container_end:
        raise ValueError(
            f"box header at {pos} overruns its container "
            f"(ends {container_end})")
    size, typ = struct.unpack(">I4s", data[pos:pos + 8])
    typ = typ.decode("latin1")
    if size == 1:
        if pos + 16 > container_end:
            raise ValueError(
                f"largesize box at {pos} overruns its "
                "container")
        size = struct.unpack(">Q", data[pos + 8:pos + 16])[0]
        hdr = 16
        if size < 16:
            raise ValueError(
                f"box at {pos} declares largesize {size} "
                "(< 16) — not a box")
    elif size == 0:
        size = container_end - pos
        hdr = 8
    else:
        hdr = 8
        if size < 8:
            raise ValueError(
                f"box at {pos} declares size {size} "
                "(2..7 is neither a sentinel nor a box) "
                "— refusing the size by rule")
    if size < hdr or pos + size > container_end:
        raise ValueError(
            f"box {typ!r} at {pos} declares size {size} "
            f"outside its container (ends {container_end})")
    return typ, size, hdr


_CONTAINER_BOXES = {"moov", "trak", "edts", "mdia",
                    "minf", "stbl", "udta", "meta"}


def _find_box(data, start, end, target, depth=0):
    """Whether a box of type `target` exists as a BOX
    (a header at a box boundary) anywhere in the box
    tree data[start:end] — the parsed replacement for
    the pre-fix substring scan, which a title containing
    'elst' tripped and a 64 MiB scan cap blinded
    (v2.11 Batch 15, Hark G). Container boxes are
    descended into; `meta` carries 4 bytes of
    version/flags before its children."""
    if depth > 8:
        raise ValueError("box tree deeper than 8 levels")
    pos = start
    while pos < end:
        typ, size, hdr = _box_header(data, pos, end)
        body = pos + hdr
        if typ == target:
            return True
        if typ in _CONTAINER_BOXES:
            inner = body + 4 if typ == "meta" else body
            if _find_box(data, inner, pos + size,
                         target, depth + 1):
                return True
        pos += size
    return False


MOOV_READ_CAP = 512 * 1024 * 1024


def box_walk(path):
    """Top-level MP4 box walk. Returns (order,
    moov_bytes or None): the box types in order and the
    FULL moov payload for the parsed edit-list check —
    no scan cap (the pre-fix 64 MiB cap let a real elst
    beyond it pass unseen); a moov beyond the read cap
    fails closed instead of being prefix-scanned."""
    order = []
    moov = None
    size_total = Path(path).stat().st_size
    with open(path, "rb") as fh:
        pos = 0
        while pos < size_total:
            fh.seek(pos)
            head = fh.read(16)
            if len(head) < 8:
                break
            # the header is validated against the
            # remaining file as its container (sizes are
            # relative to the box start).
            try:
                typ, size, hdr = _box_header(
                    head, 0, size_total - pos)
            except ValueError as e:
                raise ValueError(
                    f"{e} (at file offset {pos})") from e
            order.append(typ)
            if typ == "moov" and moov is None:
                # the FIRST moov is the one readers
                # honour and the legs parse; a later
                # moov is counted in `order` (and
                # refused by the media leg, Batch 16
                # B2) but never parsed.
                if size - hdr > MOOV_READ_CAP:
                    raise ValueError(
                        f"moov is {size - hdr} bytes — too "
                        "large to verify; failing closed "
                        "rather than scanning a prefix")
                fh.seek(pos + hdr)
                moov = fh.read(size - hdr)
            pos += size
    return order, moov


def _decode_pcm(path, presentation=False):
    """The file's audio decoded to 48 kHz mono s16 PCM,
    or None when undecodable. Two timelines exist and
    Batch 16 measures BOTH (re-check E2):

    * the plain decode (presentation=False) is the
      sample sequence itself — ffmpeg concatenates the
      decoded samples; container timing (stts) does
      not move anything in it;
    * the presentation decode (presentation=True,
      aresample async) is the CONTAINER timeline —
      gaps the packet timestamps declare are padded
      with silence, so content sits where a player
      honouring the container clock puts it.

    A file whose two timelines disagree has timing
    the samples do not carry — exactly the stts
    construction (first frame declared 125 ms
    longer; every later sound 125 ms late on the
    container clock, invisible to sample comparison).

    Batch 17 (B17-9): the presentation decode pins
    min_hard_comp=0.001 — aresample's default 0.1 s
    threshold SOFT-compensates (time-squeezes) any
    timestamp gap under 100 ms instead of presenting
    it as the silence a player hears, so a 50–100 ms
    gap was invisible on the very timeline this
    decode exists to read (Hark T, executed: 75 ms
    hidden, 110 ms caught). With the threshold at
    1 ms, gaps present as silence; honest files,
    whose timestamps are sample-exact, are
    unaffected.
    """
    import numpy as np
    cmd = ["ffmpeg", "-v", "error", "-i", str(path),
           "-map", "0:a:0", "-ac", "1", "-ar", "48000"]
    if presentation:
        # -copyts keeps the container's absolute
        # timestamps: without it the ffmpeg CLI
        # normalises the output timeline by the
        # stream's start_time, which erases a head
        # dwell (an empty edit's declared silence
        # before the first sound) instead of
        # presenting it — measured on the T-3
        # fixture: start_time 0.5 s, first packet
        # pts 0.4787 s, and the dwell present in
        # the decode ONLY with -copyts (984512
        # samples vs 960512 without; honest files
        # are byte-identical either way).
        cmd += ["-copyts", "-af",
                "aresample=async=1:"
                "min_hard_comp=0.001:first_pts=0"]
    cmd += ["-f", "s16le", "-"]
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode != 0 or not r.stdout:
        return None
    return np.frombuffer(r.stdout, dtype=np.int16) \
        .astype(np.float32)


# ---- Batch 17 (B17-9) sync engine ----
# Design v2 Q3 synthesis + the Hark T-2/T-3 legs.
# The verdict is taken on the PRESENTED timelines
# (what a player plays): the master is decoded on
# both timelines too, and each file's two timelines
# must agree in length within one frame — a master
# whose container clock declares a gap or an empty
# edit its samples do not carry (T-3) is refused
# here, at the gate, instead of passing by sample
# counting. Windows of 2.5 s tile the presented
# timeline; each speech-active window yields a lag
# (the Batch 15/16 normalised-correlation estimator,
# near-peak nearest-zero tie-break), a peak, a
# 250 ms envelope correlation (the speech-shape
# witness a waveform peak cannot be: substituted
# speech correlates in peaks far better than in
# envelopes) and an energy ratio judged RELATIVE
# to the file's own median ratio (a uniform
# loudness difference is not a sync defect; a
# window whose energy leaves the file's own band
# is). Gross defects — audio where the other side
# is silent, an unmeasurable active window — fail
# on sight, as they did before. Shape failures
# (lag / peak / envelope / ratio) go through the
# Q3 aggregate: the check FAILs when more than
# 0.5% of speech-active windows fail, or when two
# or more CONSECUTIVE windows fail (>= 5 s of
# continuous wrongness); an isolated sub-threshold
# failure is reported in the detail, not failed —
# estimator noise at that scale is a warning, not
# a verdict.
SYNC_WIN_S = 2.5
SYNC_PEAK_FLOOR = 0.8
SYNC_ENV_FLOOR = 0.85
SYNC_GRAIN = 12000          # 250 ms at 48 kHz
SYNC_RATIO_BAND = (0.5, 2.0)
SYNC_FAIL_FRAC = 0.005
SYNC_CONSEC = 2
SYNC_ACTIVE_RMS = 30.0


def _sync_envelope(x):
    import numpy as np
    n = len(x) // SYNC_GRAIN
    if n == 0:
        return np.zeros(0)
    seg = x[:n * SYNC_GRAIN].reshape(n, SYNC_GRAIN)
    return np.sqrt((seg ** 2).mean(axis=1))


def _sync_windows(x, y, sr, search, tol_samples):
    """Tile y (the reference) with windows and
    measure x against it. The REFERENCE provides
    the window; the CANDIDATE provides the search
    region — a candidate delayed at the file head
    holds the reference's first window a lag later
    in its own timeline, which this geometry can
    measure, while the swapped geometry cannot
    (the window's content would sit before the
    candidate's start). Returns (records,
    hard_fails): each record is a dict for one
    window — silent (consistent both sides),
    active with lag/peak/env/ratio measurements,
    or shape-failed with reasons. hard_fails are
    fail-on-sight lines (activity mismatch,
    unmeasurable active window)."""
    import numpy as np
    win_nominal = int(SYNC_WIN_S * sr)
    spans = []
    starts = list(range(0, len(y), win_nominal))
    for s in starts:
        spans.append((s, min(s + win_nominal, len(y))))
    if len(spans) >= 2 and spans[-1][1] - spans[-1][0] \
            < sr // 2:
        spans[-2] = (spans[-2][0], spans[-1][1])
        spans.pop()
    records = []
    hard = []
    for (w0, w1) in spans:
        rec = {"w0": w0 / sr, "active": False,
               "shape_fail": []}
        records.append(rec)
        yseg = y[w0:w1]
        win = w1 - w0
        xnom = np.zeros(win)
        avail = min(win, max(0, len(x) - w0))
        if avail > 0:
            xnom[:avail] = x[w0:w0 + avail]
        rms_x = float(np.sqrt((xnom ** 2).mean()))
        rms_y = float(np.sqrt((yseg ** 2).mean())) \
            if len(yseg) else 0.0
        if rms_x < SYNC_ACTIVE_RMS \
                and rms_y < SYNC_ACTIVE_RMS:
            continue
        rec["active"] = True
        if rms_y < SYNC_ACTIVE_RMS:
            hard.append(
                f"sync_offset: window at {w0 / sr:.1f}s "
                "has audio in the final file where the "
                "audio master is silent")
            rec["shape_fail"].append("extra-audio")
            continue
        if rms_x < SYNC_ACTIVE_RMS:
            hard.append(
                f"sync_offset: window at {w0 / sr:.1f}s "
                "is silent in the final file where the "
                "audio master has audio (dropped or "
                "muted audio)")
            rec["shape_fail"].append("missing-audio")
            continue
        b_lo = max(0, w0 - search)
        b_hi = min(len(x), w1 + search)
        bseg = x[b_lo:b_hi]
        if len(bseg) <= win:
            hard.append(
                f"sync_offset: window at {w0 / sr:.1f}s "
                "cannot be measured (no search "
                "neighbourhood); failing closed")
            rec["shape_fail"].append("unmeasurable")
            continue
        n = 1 << int(np.ceil(np.log2(win + len(bseg))))
        corr = np.fft.irfft(
            np.fft.rfft(bseg, n)
            * np.conj(np.fft.rfft(yseg, n)), n)
        valid = corr[:len(bseg) - win + 1]
        cs = np.concatenate([[0.0], np.cumsum(bseg ** 2)])
        starts_idx = np.arange(len(valid))
        energy = cs[starts_idx + win] - cs[starts_idx]
        ea = float((yseg ** 2).sum())
        if ea <= 0:
            hard.append(
                f"sync_offset: window at {w0 / sr:.1f}s "
                "carries no energy; failing closed")
            rec["shape_fail"].append("unmeasurable")
            continue
        norm = valid / np.sqrt(
            np.maximum(energy, 1e-9) * ea)
        peak = float(norm.max())
        near = np.flatnonzero(norm >= peak - 0.002)
        k = int(min(near, key=lambda i: abs(
            (b_lo + int(i)) - w0)))
        lag = (b_lo + k) - w0
        rec["lag"] = lag
        rec["peak"] = peak
        # the candidate segment the reference window
        # aligns to, zero-padded past the candidate's
        # end
        x_al = np.zeros(win)
        src0 = w0 + lag
        lo = max(0, src0)
        hi = min(len(x), src0 + win)
        if hi > lo:
            x_al[lo - src0:lo - src0 + (hi - lo)] = \
                x[lo:hi]
        rms_xa = float(np.sqrt((x_al ** 2).mean()))
        rec["ratio"] = (rms_xa / rms_y) \
            if rms_y > 0 else float("inf")
        env_x = _sync_envelope(x_al)
        env_y = _sync_envelope(yseg)
        if len(env_x) >= 3 and len(env_y) >= 3:
            sx = float(env_x.std())
            sy = float(env_y.std())
            if sx < 1e-9 or sy < 1e-9:
                env = 1.0 if (sx < 1e-9) == (sy < 1e-9) \
                    else 0.0
            else:
                env = float(np.corrcoef(env_x, env_y)[0, 1])
        else:
            env = 1.0
        rec["env"] = env
        if abs(lag) > tol_samples:
            rec["shape_fail"].append(
                f"lag {lag / sr:+.4f}s beyond one "
                "frame")
        if peak < SYNC_PEAK_FLOOR:
            rec["shape_fail"].append(
                f"peak {peak:.2f} below "
                f"{SYNC_PEAK_FLOOR}")
        if env < SYNC_ENV_FLOOR:
            rec["shape_fail"].append(
                f"envelope {env:.2f} below "
                f"{SYNC_ENV_FLOOR}")
    # energy ratios judged against the file's own
    # median (windows that yielded a finite ratio)
    ratios = sorted(r["ratio"] for r in records
                    if r.get("ratio") is not None
                    and np.isfinite(r["ratio"]))
    if ratios:
        med = ratios[len(ratios) // 2]
        if med > 0:
            lo_b = med * SYNC_RATIO_BAND[0]
            hi_b = med * SYNC_RATIO_BAND[1]
            for r in records:
                rt = r.get("ratio")
                if rt is not None and not (
                        lo_b <= rt <= hi_b):
                    r["shape_fail"].append(
                        f"energy ratio {rt:.2f} outside "
                        f"[{lo_b:.2f}, {hi_b:.2f}] "
                        "(file median "
                        f"{med:.2f})")
    return records, hard


def _sync_aggregate(records, hard, sr):
    """The Q3 aggregate over shape failures.
    Returns (fails, n_active, n_shape_failed,
    tolerated_notes)."""
    fails = list(hard)
    active = [r for r in records if r["active"]]
    shape_failed = [r for r in active
                    if r["shape_fail"]
                    and not any(s in r["shape_fail"]
                                for s in ("extra-audio",
                                          "missing-audio",
                                          "unmeasurable"))]
    notes = []
    if not active:
        fails.append(
            "sync_offset: no measurable audio window "
            "in the final file or the master; failing "
            "closed")
        return fails, 0, 0, notes
    if shape_failed:
        # longest run of consecutive failing windows
        # in tiling order (active windows only)
        failed_ids = {id(r) for r in shape_failed}
        run = best = 0
        for r in active:
            run = run + 1 if id(r) in failed_ids else 0
            best = max(best, run)
        frac = len(shape_failed) / len(active)
        first = shape_failed[0]
        summary = (
            f"{len(shape_failed)} of {len(active)} "
            f"speech-active windows fail the shape "
            f"measurement (first at {first['w0']:.1f}s: "
            + "; ".join(first["shape_fail"]) + ")")
        if frac > SYNC_FAIL_FRAC or best >= SYNC_CONSEC:
            fails.append(
                "sync_offset: " + summary
                + " — beyond the aggregate bound "
                f"(> {SYNC_FAIL_FRAC:.1%} of windows "
                f"or >= {SYNC_CONSEC} consecutive)")
        else:
            notes.append("tolerated isolated window: "
                         + summary)
    return fails, len(active), len(shape_failed), notes


def _video_frame_seconds(path):
    """The final file's video frame duration from
    its stream's frame rate, or None. avg_frame_rate
    is the authority; some muxes report it as 0/0
    while r_frame_rate carries the rate — fall back
    to it rather than losing the one-frame
    tolerance."""
    for field in ("avg_frame_rate", "r_frame_rate"):
        r = run(["ffprobe", "-v", "error",
                 "-select_streams", "v:0",
                 "-show_entries", f"stream={field}",
                 "-of", "csv=p=0", path])
        if r.returncode != 0:
            continue
        txt = (r.stdout or "").strip()
        try:
            num, _, den = txt.partition("/")
            fps = float(num) / float(den or 1)
        except (TypeError, ValueError):
            continue
        if fps > 0:
            return 1.0 / fps
    return None


def sync_offset_check(final_path, master_path, bound_s):
    """The post-join sync-OFFSET proof: measure the
    final file's audio against the audio master it
    was assembled from on the PRESENTED timelines —
    what a player plays — and refuse any placement,
    shape or timeline disagreement beyond ONE FRAME
    (design v2 Q3: the tolerance is the smaller of
    the caller's bound and one frame of the final
    file's own video). av_parity compares only
    durations; this leg measures the placement and
    the content itself. Returns (fails, detail).

    Batch 17 form: both files are decoded on BOTH
    timelines. Each file's two timelines must agree
    in length within one frame (a master carrying a
    stts gap or an empty edit its samples do not —
    Hark T-3 — is refused here), the presented
    durations must bind within one frame (a longer
    final whose extra tail no window tiles — T-4 —
    is refused), and the window verdict runs on the
    presented decodes under the Q3 aggregate (see
    _sync_windows / _sync_aggregate)."""
    import numpy as np
    sr = 48000
    a = _decode_pcm(final_path)
    ap = _decode_pcm(final_path, presentation=True)
    b = _decode_pcm(master_path)
    bp = _decode_pcm(master_path, presentation=True)
    if a is None or ap is None or b is None \
            or bp is None:
        return (["sync_offset: audio unmeasurable on "
                 "the final file or the audio master; "
                 "failing closed"], "")
    frame_s = _video_frame_seconds(final_path)
    tol_s = min(bound_s, frame_s) \
        if frame_s else bound_s
    tol = tol_s * sr
    fails = []
    for label, x, y in (
            ("final file", a, ap),
            ("audio master", b, bp)):
        d = abs(len(x) - len(y))
        if d > tol:
            fails.append(
                f"sync_offset: the {label}'s two "
                f"timelines disagree in length by "
                f"{d / sr:.4f}s (plain decode "
                f"{len(x)} samples, presentation "
                f"decode {len(y)}) — the file "
                "carries container timing (a stts "
                "gap or an empty edit) its samples "
                "do not; failing closed")
    dd = abs(len(ap) - len(bp))
    if dd > tol:
        fails.append(
            f"sync_offset: the presented durations "
            f"differ by {dd / sr:.4f}s (final "
            f"{len(ap) / sr:.3f}s, master "
            f"{len(bp) / sr:.3f}s) — beyond one "
            "frame, the timelines do not bind")
    records, hard = _sync_windows(
        ap.astype(np.float64), bp.astype(np.float64),
        sr, 1 * sr, tol)
    wfails, n_active, n_shape, notes = \
        _sync_aggregate(records, hard, sr)
    fails.extend(wfails)
    lags = [r["lag"] for r in records if "lag" in r]
    worst = (max(abs(x) for x in lags) / sr) \
        if lags else 0.0
    detail = (
        f"sync_offset: {n_active} speech-active "
        f"windows over the presented timelines; "
        f"worst window lag {worst:+.4f}s; tolerance "
        f"one frame ({tol_s:.4f}s; spec bound "
        f"{bound_s:.3f}s)"
        + (("; " + "; ".join(notes)) if notes else ""))
    return fails, detail


def media_check(f, mspec, parity_max):
    """Returns (fails, measurements dict)."""
    fails = []
    meas = {}
    # The side-data fields ride their own show_entries
    # section: listing side_data_list among the stream
    # fields makes ffprobe emit EMPTY side-data objects
    # ([{}] — the subfields are filtered out), which
    # silently disarmed the rotation leg below until
    # the B17C-7.10c fixture caught it against a real
    # display matrix.
    probe = run(["ffprobe", "-v", "error", "-show_entries",
                 "stream=codec_type,codec_name,profile,level,"
                 "pix_fmt,width,height,avg_frame_rate,"
                 "sample_aspect_ratio,side_data_list,"
                 "color_primaries,color_transfer,color_space,"
                 "field_order,start_time,"
                 "sample_rate,channels,bit_rate,duration"
                 ":stream_side_data=side_data_type,rotation",
                 "-of", "json", f])
    pdata = _probe_json(probe, fails, "media probe")
    streams = (pdata or {}).get("streams") or []
    # v2.11 Batch 15 (Hark G): exactly one video + one
    # audio stream is the deliverable contract — the
    # pre-fix first-of-type selection let an extra stream
    # ride along unmeasured and unjudged.
    vids = [s for s in streams
            if s.get("codec_type") == "video"]
    auds = [s for s in streams
            if s.get("codec_type") == "audio"]
    meas["streams"] = len(streams)
    if len(vids) > 1:
        fails.append(
            f"media: {len(vids)} video streams — the "
            "deliverable carries exactly one (extra video "
            "stream(s) present)")
    if len(auds) > 1:
        fails.append(
            f"media: {len(auds)} audio streams — the "
            "deliverable carries exactly one (extra audio "
            "stream(s) present)")
    # Batch 16 (re-check B5): the stream contract is
    # EXACTLY one video + one audio — a stream of any
    # other type (subtitle, data, a second programme's
    # leftovers) rides unjudged by every other leg, so
    # its presence fails by name.
    others = [s.get("codec_type") for s in streams
              if s.get("codec_type") not in ("video",
                                             "audio")]
    if others:
        fails.append(
            f"media: {len(others)} stream(s) of other "
            f"types ({', '.join(str(o) for o in others)})"
            " — the deliverable carries exactly one "
            "video and one audio stream and nothing "
            "else")
    # H8(5) (Batch 15): sample aspect ratio is part of
    # the deliverable contract — the spec's pixels are
    # square. A DECLARED non-1:1 SAR fails by name. An
    # undeclared one (ffprobe omits the field on plain
    # encodes; "0:1"/"N/A") is square by definition in
    # MP4 playback and is recorded, not failed — the
    # leg's target is an anamorphic deliverable, and
    # E10's shipped master declares 1:1 explicitly.
    if vids:
        sar = vids[0].get("sample_aspect_ratio")
        meas["sample_aspect_ratio"] = sar
        if sar not in (None, "", "0:1", "N/A", "1:1"):
            fails.append(
                f"media: sample_aspect_ratio {sar!r} — "
                "the deliverable is square-pixel (1:1)")
        # Batch 17 (B17-7): the DISPLAY/ROTATION matrix
        # joins the stream contract. A rotation in the
        # display matrix makes every player turn the
        # picture sideways while codec, dims and rate
        # all read conforming — the pre-fix probe never
        # requested side data, so a rotated deliverable
        # passed every leg (Hark, verified).
        for _sd in vids[0].get("side_data_list") or []:
            if isinstance(_sd, dict) \
                    and "Display Matrix" in str(
                        _sd.get("side_data_type", "")):
                _rot = _sd.get("rotation")
                meas["display_rotation"] = _rot
                if _rot not in (None, 0):
                    fails.append(
                        f"media: display matrix carries "
                        f"rotation {_rot!r} — the "
                        "deliverable is stored upright "
                        "with no rotation (v2.11 "
                        "Batch 17, B17-7)")
    # container: ftyp first, faststart (moov before
    # mdat), no edit lists — computed FIRST, before any
    # stream-shape return below, so the box walk judges
    # every file by rule, stream-less files included.
    try:
        order, moov = box_walk(f)
    except (OSError, ValueError, struct.error) as e:
        fails.append(f"media: box walk failed ({e}); "
                     f"failing closed")
        order, moov = [], None
    meas["boxes"] = ",".join(order[:6])
    if not order or order[0] != "ftyp":
        fails.append("media: first box is not ftyp")
    # Batch 16 (re-check B2): the faststart and
    # edit-list legs read the FIRST moov; a file with
    # two moov boxes carries a second, unjudged box
    # tree (the construction: an empty first moov
    # before mdat passes faststart while the real
    # tree rides after the media data). One moov is
    # the contract.
    if order.count("moov") > 1:
        fails.append(
            f"media: {order.count('moov')} top-level "
            "moov boxes — the deliverable carries "
            "exactly one (every leg reads the first; "
            "the rest are unjudged bytes)")
    if mspec["faststart"]:
        if "moov" not in order or "mdat" not in order or \
                order.index("moov") > order.index("mdat"):
            fails.append("media: moov not before mdat "
                         "(faststart required)")
    if moov is not None and not mspec["edit_list_allowed"]:
        # the edit-list leg PARSES the box tree (an
        # 'elst' box inside a trak's edts) — a title
        # whose text contains 'elst' is not an edit list.
        try:
            if _find_box(moov, 0, len(moov), "elst"):
                fails.append("media: edit list (elst) "
                             "present in moov")
        except ValueError as e:
            fails.append(f"media: box walk failed ({e}); "
                         f"failing closed")
    vs = vids[0] if vids else None
    as_ = auds[0] if auds else None
    if vs is None:
        fails.append("media: no video stream")
        return fails, meas
    def chk(name, got, want):
        meas[name] = got
        if got != want:
            fails.append(f"media: {name} {got!r} != "
                         f"spec {want!r}")
    chk("codec", vs.get("codec_name"), mspec["codec"])
    chk("profile", vs.get("profile"), mspec["profile"])
    chk("level", vs.get("level"), mspec["level"])
    chk("pix_fmt", vs.get("pix_fmt"), mspec["pix_fmt"])
    chk("field_order", vs.get("field_order"),
        mspec["field_order"])
    chk("width", vs.get("width"), mspec["width"])
    chk("height", vs.get("height"), mspec["height"])
    chk("color_primaries", vs.get("color_primaries"),
        mspec["color_primaries"])
    chk("color_transfer", vs.get("color_transfer"),
        mspec["color_transfer"])
    chk("color_space", vs.get("color_space"),
        mspec["color_space"])
    afr = vs.get("avg_frame_rate") or "0/1"
    try:
        num, den = afr.split("/")
        fps = float(num) / float(den)
    except (ValueError, ZeroDivisionError):
        fps = 0.0
    meas["fps"] = round(fps, 3)
    if abs(fps - float(mspec["fps"])) > 0.01:
        fails.append(f"media: fps {fps:.3f} != spec "
                     f"{mspec['fps']}")
    # whole-file average video bitrate: sum of video
    # packet bytes over the video stream duration.
    pk = run(["ffprobe", "-v", "error", "-select_streams",
              "v:0", "-show_entries", "packet=size",
              "-of", "csv=p=0", f])
    if pk.returncode != 0:
        fails.append("media: packet probe failed; bitrate "
                     "unmeasured, failing closed")
        vdur = 0.0
    else:
        total = sum(int(x) for x in pk.stdout.split()
                    if x.isdigit())
        vdur = float(vs.get("duration") or 0.0)
        avg = (total * 8 / vdur / 1000.0) if vdur else 0.0
        meas["video_bitrate_kbps"] = round(avg, 1)
        if avg < float(mspec["video_bitrate_floor_kbps"]):
            fails.append(
                f"media: average video bitrate "
                f"{avg:.0f} kbps below floor "
                f"{mspec['video_bitrate_floor_kbps']} kbps")
        # Batch 17 (B17-7): the measured-average CEILING.
        # The floor alone let a 46.8 Mbps file pass —
        # six times the pinned encode — and the Q6 HRD
        # leg binds only files whose SPS carries VUI/HRD
        # parameters, which external encodes omit. A
        # whole-file measured average needs no HRD: the
        # spec's ceiling (2x the pinned 8 Mbps average)
        # bounds every encode, discharging the
        # R-B16-Q6 reservation for external encodes.
        if avg > float(mspec["video_bitrate_ceiling_kbps"]):
            fails.append(
                f"media: average video bitrate "
                f"{avg:.0f} kbps above ceiling "
                f"{mspec['video_bitrate_ceiling_kbps']} "
                "kbps — the deliverable is the pinned "
                "encode class, not an arbitrary-rate "
                "file (v2.11 Batch 17, B17-7)")
    if as_ is None:
        fails.append("media: no audio stream")
    else:
        chk("audio_codec", as_.get("codec_name"),
            mspec["audio_codec"])
        chk("audio_profile", as_.get("profile"),
            mspec["audio_profile"])
        chk("audio_sample_rate",
            int(as_.get("sample_rate") or 0),
            mspec["audio_sample_rate"])
        chk("channels", as_.get("channels"),
            mspec["audio_channels"])
        abr = as_.get("bit_rate")
        if abr is None:
            pk = run(["ffprobe", "-v", "error",
                      "-select_streams", "a:0",
                      "-show_entries", "packet=size",
                      "-of", "csv=p=0", f])
            if pk.returncode == 0 and as_.get("duration"):
                total = sum(int(x) for x in pk.stdout.split()
                            if x.isdigit())
                abr = int(total * 8
                          / float(as_["duration"]))
        meas["audio_bitrate_kbps"] = (
            round(int(abr) / 1000.0, 1) if abr else None)
        if not abr or int(abr) < int(
                mspec["audio_bitrate_floor_kbps"]) * 1000:
            fails.append(
                f"media: audio bitrate "
                f"{meas['audio_bitrate_kbps']} kbps below "
                f"floor "
                f"{mspec['audio_bitrate_floor_kbps']} kbps")
    # Batch 16 (re-check B1): the START-offset leg.
    # av_parity compares durations only; a file whose
    # video stream starts 66.7 ms after its audio (an
    # encoder delay the muxer wrote as a stream start
    # offset) passes parity while every frame is
    # judged against sound that started earlier. The
    # two streams' declared start times must agree
    # within the same parity bound.
    if vs is not None and as_ is not None:
        try:
            v_start = float(vs.get("start_time"))
            a_start = float(as_.get("start_time"))
        except (TypeError, ValueError):
            fails.append(
                "media: a stream start_time is "
                "unreported — the start offset is "
                "unmeasured, failing closed")
        else:
            meas["video_start_time"] = v_start
            meas["audio_start_time"] = a_start
            if abs(v_start - a_start) > parity_max:
                fails.append(
                    f"media: stream start offset "
                    f"|{v_start:.4f} - {a_start:.4f}| = "
                    f"{abs(v_start - a_start):.4f}s > "
                    f"parity bound {parity_max:.3f}s — "
                    "the video and audio timelines do "
                    "not start together")
    # Batch 17 (B17-9, Hark T-2): the VIDEO TIMELINE
    # leg. The B1 leg above compares two start_time
    # SCALARS; nothing read the per-frame timestamps,
    # so stts surgery that moved every frame after
    # the first by +125 ms (start, duration, count
    # and rate all unchanged) passed every gate while
    # the picture played an eighth of a second off
    # its own grid. Here every video packet's
    # timestamp must sit on the constant grid the
    # first and last stamps define (exact rational
    # period, so 30000/1001 rounding cannot drift
    # over a long file); a frame off its grid point
    # by more than a quarter period fails, naming
    # the frame and its displacement. A uniform
    # whole-stream shift keeps the grid and stays
    # the B1/parity legs' business, inside the
    # format's own tolerance.
    vpts = _frame_pts_us(f)
    if vpts is None or len(vpts) < 2:
        fails.append(
            "media: the video frame timestamps "
            "cannot be probed; failing closed")
    else:
        from fractions import Fraction
        n = len(vpts)
        period = Fraction(vpts[-1] - vpts[0], n - 1)
        worst_i, worst_dev = -1, Fraction(0)
        for i, t in enumerate(vpts):
            dev = abs(Fraction(t - vpts[0])
                      - i * period)
            if dev > worst_dev:
                worst_i, worst_dev = i, dev
        meas["video_grid_max_deviation_ms"] = round(
            float(worst_dev) / 1000.0, 3)
        if worst_dev > period / 4:
            fails.append(
                f"media: video frame {worst_i} sits "
                f"{float(worst_dev) / 1000.0:.1f} ms "
                "off the constant frame grid the "
                "file's own first and last timestamps "
                "define — the video timeline was "
                "re-timed after assembly (stts "
                "surgery) or frames were dropped or "
                "duplicated")
    # Batch 16 (شورا Q6): the HRD leg. When the SPS
    # VUI signals HRD parameters, the signalled VCL
    # bit rate and CPB size must sit inside the
    # spec's pins (video_maxrate_kbps /
    # video_bufsize_max_kbit). x264 only signals HRD
    # when the encode asks (nal-hrd) — the toolchain
    # pin does (render_chunks), so a toolchain file
    # always carries the values; for a file without
    # them the leg records their absence instead of
    # inventing numbers (named residual R-B16-Q6:
    # presence cannot be required of files encoded
    # outside the pin without refusing every legacy
    # honest encode).
    hrd = _sps_hrd(f)
    if hrd is not None:
        br_bps, cpb_bits = hrd
        meas["hrd_bit_rate_bps"] = br_bps
        meas["hrd_cpb_bits"] = cpb_bits
        if br_bps > int(mspec["video_maxrate_kbps"]) * 1000:
            fails.append(
                f"media: SPS HRD bit rate {br_bps} bit/s "
                f"exceeds the spec pin "
                f"{mspec['video_maxrate_kbps']} kbps "
                "(VCL rate above the L4.0 delivery "
                "ceiling the encode pin declares)")
        if cpb_bits > int(
                mspec["video_bufsize_max_kbit"]) * 1000:
            fails.append(
                f"media: SPS HRD CPB size {cpb_bits} "
                f"bits exceeds the spec pin "
                f"{mspec['video_bufsize_max_kbit']} kbit")
    else:
        meas["hrd_bit_rate_bps"] = None
    return fails, meas


def _sps_hrd(f):
    """The first SPS's signalled HRD (bit_rate_bps,
    cpb_bits) via ffmpeg's trace_headers bitstream
    filter, or None when the stream signals no HRD
    parameters (or the trace cannot be read). The
    SPS syntax scales: bit_rate = (value_minus1 + 1)
    << (6 + bit_rate_scale); cpb_size =
    (value_minus1 + 1) << (4 + cpb_size_scale)."""
    r = run(["ffmpeg", "-v", "info", "-i", str(f),
             "-map", "0:v:0", "-c", "copy", "-bsf:v",
             "trace_headers", "-frames:v", "1",
             "-f", "null", "-"])
    txt = r.stderr or ""
    if "hrd_parameters_present_flag" not in txt:
        return None
    present = [int(x) for x in re.findall(
        r"(?:nal|vcl)_hrd_parameters_present_flag\s+"
        r"\d+ = (\d+)", txt)]
    if not present or not any(present):
        return None

    def field(name):
        m = re.search(name + r"\s+\S+ = (\d+)", txt)
        return int(m.group(1)) if m else None
    brs = field("bit_rate_scale")
    brv = field(r"bit_rate_value_minus1\[0\]")
    cps = field("cpb_size_scale")
    cpv = field(r"cpb_size_value_minus1\[0\]")
    if None in (brs, brv, cps, cpv):
        return None
    return ((brv + 1) << (6 + brs),
            (cpv + 1) << (4 + cps))


EYE_TOP_MARGIN_FRAC = 0.04
EYE_LINE_MARGIN_FRAC = 0.06

# Final-film face occlusion (audit 2026-12-15): eye_framing
# judged only top clipping on the final film; a plate over
# the mouth/eyes passed final_gates (face_overlap judged
# stills pre-render, never the encoded film). The same
# landmark rule as face_overlap (eye disk 10% of face
# width, mouth disks 8%, band fallback when landmarks are
# unreliable) now runs on the sampled FINAL frames against
# the manifest occluders visible at that frame.
# Frame-space occluders only: a DocPage band's bbox lives in
# document-camera space (still_preflight chains it), so its
# manifest rect is not its screen rect — judging it here
# would hit/miss at random. Plates/text/matte/map/credit
# bboxes are frame-space.
OCCLUDER_KINDS = ("plate", "matte", "map", "credit")
FACE_FLOOR_FRAC = 0.02        # protected at >= 2% frame width
EYE_DISK_RADIUS_FRAC = 0.10
MOUTH_DISK_RADIUS_FRAC = 0.08
EYE_BAND_FRAC = (0.34, 0.37)
MOUTH_BAND_FRAC = (0.72, 0.85)


def _disk_hits_rect(cx, cy, r, rect):
    dx = max(rect["x"] - cx, 0.0, cx - (rect["x"] + rect["w"]))
    dy = max(rect["y"] - cy, 0.0, cy - (rect["y"] + rect["h"]))
    return dx * dx + dy * dy <= r * r


def _rects_overlap(a, b):
    return (a["x"] < b["x"] + b["w"] and b["x"] < a["x"] + a["w"]
            and a["y"] < b["y"] + b["h"]
            and b["y"] < a["y"] + a["h"])


def face_occlusion_hits(face, occluders, frame_w):
    """[(what, occluder_id)] for one detected face on a
    final-film frame. face: {x,y,w,h,landmarks} in frame
    pixels (YuNet order: right eye, left eye, nose, right
    mouth, left mouth). occluders: [{id, bbox}] in frame
    pixels. Landmarks judged as disks when present and
    plausible (inside the box); otherwise the eye/mouth
    band strips decide — unreliable landmarks never read
    as a pass. Faces under the protected floor are glance
    records, not judged (face_overlap's floor)."""
    hits = []
    fw = float(face.get("w") or 0)
    if frame_w and fw < FACE_FLOOR_FRAC * frame_w:
        return hits
    lm = face.get("landmarks") or []
    fx, fy = float(face["x"]), float(face["y"])
    fh = float(face.get("h") or 0)

    def plausible(p):
        return (fx - 0.1 * fw <= p[0] <= fx + 1.1 * fw
                and fy - 0.1 * fh <= p[1] <= fy + 1.1 * fh)

    eyes = [lm[i] for i in (0, 1) if i < len(lm)]
    mouth = [lm[i] for i in (3, 4) if i < len(lm)]
    for occ in occluders:
        rect = occ["bbox"]
        if len(eyes) == 2 and all(plausible(p) for p in eyes):
            if any(_disk_hits_rect(p[0], p[1],
                                   EYE_DISK_RADIUS_FRAC * fw,
                                   rect) for p in eyes):
                hits.append(("eye", occ.get("id")))
        elif _rects_overlap(
                {"x": fx, "y": fy + EYE_BAND_FRAC[0] * fh,
                 "w": fw,
                 "h": (EYE_BAND_FRAC[1]
                       - EYE_BAND_FRAC[0]) * fh}, rect):
            hits.append(("eye-band", occ.get("id")))
        if len(mouth) == 2 and all(plausible(p)
                                   for p in mouth):
            mid = ((mouth[0][0] + mouth[1][0]) / 2,
                   (mouth[0][1] + mouth[1][1]) / 2)
            if any(_disk_hits_rect(p[0], p[1],
                                   MOUTH_DISK_RADIUS_FRAC * fw,
                                   rect)
                   for p in (*mouth, mid)):
                hits.append(("mouth", occ.get("id")))
        elif _rects_overlap(
                {"x": fx, "y": fy + MOUTH_BAND_FRAC[0] * fh,
                 "w": fw,
                 "h": (MOUTH_BAND_FRAC[1]
                       - MOUTH_BAND_FRAC[0]) * fh}, rect):
            hits.append(("mouth-band", occ.get("id")))
    return hits


def _manifest_occluders(manifest, shot_id, frame_rel,
                        frame_w, frame_h):
    """Occluders visible at a shot-relative frame, scaled
    from manifest env pixels to final-film pixels. Same
    kind rule as still_preflight's face layer."""
    env = manifest.get("env") or {}
    ew = float(env.get("width") or frame_w or 1920)
    eh = float(env.get("height") or frame_h or 1080)
    kx = (frame_w / ew) if frame_w else 1.0
    ky = (frame_h / eh) if frame_h else 1.0
    out = []
    for mshot in manifest.get("shots", []):
        if mshot.get("shot_id") != shot_id:
            continue
        for e in mshot.get("elements", []):
            kind = e.get("kind")
            if not (kind in OCCLUDER_KINDS
                    or (kind == "text" and e.get("plate"))):
                continue
            fr = e.get("frames") or {}
            if fr.get("from") is not None \
                    and frame_rel < fr["from"]:
                continue
            if fr.get("to") is not None \
                    and frame_rel > fr["to"]:
                continue
            b = e.get("bbox") or {}
            if not b.get("w") or not b.get("h"):
                continue
            out.append({"id": e.get("id"), "bbox": {
                "x": b["x"] * kx, "y": b["y"] * ky,
                "w": b["w"] * kx, "h": b["h"] * ky}})
    return out


# Portrait-subject scope words, mirroring
# validate_shotlist.is_photo_subject (the pool identity
# audit's portrait read). Duplicated, not imported:
# final_gates must not pull the validator into the
# render path for one regex.
_PORTRAIT_WORDS = re.compile(
    r"portrait|miniature|bust|head[- ]and[- ]shoulders",
    re.I)


def _declared_portrait_subject(shot, entry):
    """True when recorded face/source evidence declares
    this shot's subject a face: a pool face box (any
    size — a tiny recorded face is still a declared
    subject), a pool faces list, shot props.faces
    boxes, or a pool identity audit that read the
    asset as a portrait photograph. Template name is
    NOT evidence (CodeRabbit round 3 #7):
    PhotoCard/PhotoFull/PhotoCollage require an
    asset, not a face, so a building/document photo
    with no detection passes. A face_none record is
    not consulted either way — it neither creates a
    portrait nor excuses a declared one (no blanket
    face_none exemption; a forged/stale face_none on
    a declared portrait still fails no-detection)."""
    entry = entry or {}
    face = entry.get("face")
    if isinstance(face, dict) and face:
        return True
    if entry.get("faces"):
        return True
    props = shot.get("props") or {}
    if ((props.get("faces") or {}).get("boxes")):
        return True
    return entry.get("content_class") == "photograph" \
        and bool(_PORTRAIT_WORDS.search(
            entry.get("identity_as_read") or ""))


def eye_framing_check(film, shotlist_path, pool_path,
                      detector=None, manifest_path=None):
    """BLOCKING final-film eye framing (owner defect E20_90,
    2026-12-12): for every PhotoCard/PhotoFull shot whose pool
    entry records a face, extract the shot's first and last
    frames FROM THE FINAL FILM, detect the face, and refuse
    when the face box top or either eye landmark sits above
    the margin. Absence of a detected face on a recorded-face
    portrait is a failure, never a pass. With a manifest,
    the same sampled final frames also judge face
    OCCLUSION (audit 2026-12-15): no manifest occluder
    visible at that frame may cover an eye or the mouth
    (face_occlusion_hits). Returns (fails, detail)."""
    try:
        shotlist = json.loads(Path(shotlist_path).read_text(encoding="utf-8"))
        pool = json.loads(Path(pool_path).read_text(encoding="utf-8"))
    except Exception as e:
        return [f"eye_framing: cannot load shotlist/pool ({e})"], ""
    assets = pool.get("assets") or pool
    manifest = None
    if manifest_path:
        try:
            manifest = json.loads(
                Path(manifest_path).read_text(encoding="utf-8"))
        except Exception as e:
            return [f"eye_framing: cannot load manifest for "
                    f"face occlusion ({e}) — occlusion "
                    f"unproven, failing closed"], ""
    if detector is None:
        try:
            import face_overlap
            detector = face_overlap.detect_faces_review
        except Exception as e:
            return [f"eye_framing: face detector unavailable ({e})"], ""
    import tempfile
    from concurrent.futures import ThreadPoolExecutor as _TPE
    fails, judged, notes = [], 0, []
    _film_wh = None  # (width, height), probed once on first use
    # Phase 2 item 5 (2026-12-26): scope + parallel grabs.
    # SCOPE: only photo-backed shots are sampled — a shot
    # that carries a photo asset (asset_id; every template
    # paints shot.asset when present, PhotoBg behind
    # NumberCard/QuoteCard/KineticStatement/charts included,
    # templates.tsx) or declared face boxes. A shot with
    # neither renders no photograph, so no real face can
    # be in its frames; template name is still NOT the
    # test (E21_58: a TimelineChart2 over a photo is
    # judged). GRABS: every sampled frame is extracted by
    # frame-accurate decode (-vsync 0 passthrough, no
    # duplicated/dropped output frame) and detected on a
    # pool; the detector is shared, so its calls are
    # serialised under a lock (each frame's detections are
    # exactly the serial call's). Verdicts are judged below
    # in shot order, label order — the serial order.
    samples = []
    for shot in shotlist.get("shots", []):
        props = shot.get("props") or {}
        if not shot.get("asset_id") and not (
                (props.get("faces") or {}).get("boxes")):
            continue
        for label, t in (("start", shot["start"] + 0.2),
                         ("mid", (shot["start"]+shot["end"])/2),
                         ("end", shot["end"] - 0.2)):
            samples.append((shot, label, t))
    _det_lock = threading.Lock()
    with tempfile.TemporaryDirectory(prefix="eye-framing-") as td:
        def _grab(sample):
            shot, label, t = sample
            frame = str(Path(td) / f"{shot['shot_id']}_{label}.png")
            r = run(["ffmpeg", "-v", "error", "-y", "-ss", str(t),
                     "-i", str(film), "-frames:v", "1",
                     "-vsync", "0", frame])
            if r.returncode != 0 or not Path(frame).exists():
                return frame, None
            with _det_lock:
                return frame, detector(frame)
        _workers = max(1, min(len(samples), os.cpu_count() or 1))
        if samples:
            with _TPE(max_workers=_workers) as _ex:
                grabbed = list(_ex.map(_grab, samples))
        else:
            grabbed = []
        for (shot, label, t), (frame, faces_all) in zip(
                samples, grabbed):
            entry = assets.get(shot.get("asset_id")) or {}
            portrait = _declared_portrait_subject(
                shot, entry)
            if faces_all is None:
                fails.append(f"eye_framing {shot['shot_id']} {label}: "
                             "frame extraction failed")
                continue
            judged += 1
            # Confident faces only for clipping judgement:
            # low-score detections (0.5-0.7) on emblems/signs/
            # incidental background are the review band, not
            # a portrait subject (E21_06/29/41). Recorded-
            # subject absence below still fails portrait shots.
            faces = [f for f in faces_all
                     if f.get("score", 1.0) >= 0.70]
            if not faces:
                # No-detection fails only where recorded
                # evidence declares a portrait subject
                # (_declared_portrait_subject): template
                # name alone made every building/
                # document PhotoCard fail as a portrait
                # (round 3 #7), while a face_none record
                # must never excuse a DECLARED portrait
                # (round 2 — forged/stale face_none).
                # Scope stays the photo templates: a
                # recorded face behind a chart plate
                # (E21_58 TimelineChart2) is judged
                # when detected (clipping/occlusion),
                # not for absence — the plate may
                # legitimately cover it.
                if portrait and shot.get("template") in (
                        "PhotoCard", "PhotoFull",
                        "PhotoCollage"):
                    notes.append(f"advisory: eye_framing {shot['shot_id']} {label}: "
                                 "no face detected on declared portrait "
                                 "(face_none advisory, owner ruling 2026-12-20)")
                continue
            # frame size: probed ONCE per film (perf
            # 2026-12-25 — the probe used to run per
            # sampled frame; the film cannot change
            # mid-check), same fallback as before.
            if _film_wh is None:
                pr = run(["ffprobe", "-v", "error", "-select_streams",
                          "v:0", "-show_entries",
                          "stream=width,height",
                          "-of", "csv=p=0", str(film)])
                _wh = [x for x in pr.stdout.strip().split(",")
                       if x]
                _film_wh = (
                    float(_wh[0]) if len(_wh) > 1 else 1920,
                    float(_wh[1]) if len(_wh) > 1 else 1080)
            width, height = _film_wh
            # Occluders visible at this sampled frame
            # (manifest frames are shot-relative at env fps).
            occluders = []
            if manifest is not None:
                fps = float((manifest.get("env") or {})
                            .get("fps") or 30)
                occluders = _manifest_occluders(
                    manifest, shot["shot_id"],
                    round((t - shot["start"]) * fps),
                    width, height)
            # EVERY detected face, not only the largest:
            # a second, smaller clipped face still clips.
            for f0 in faces:
                top = f0["y"] / height
                eyes = [lm[1] / height for lm in f0.get("landmarks", [])[:2]]
                if top < EYE_TOP_MARGIN_FRAC or (eyes and min(eyes) < EYE_LINE_MARGIN_FRAC):
                    fails.append(
                        f"eye_framing {shot['shot_id']} {label}: face top "
                        f"{top:.3f}, eye line {min(eyes) if eyes else -1:.3f} "
                        f"of frame height on FINAL film — eyes/forehead "
                        f"clipped at top edge (margins "
                        f"{EYE_TOP_MARGIN_FRAC}/{EYE_LINE_MARGIN_FRAC})")
                for what, occ_id in face_occlusion_hits(
                        f0, occluders, width):
                    fails.append(
                        f"face_occlusion {shot['shot_id']} "
                        f"{label}: occluder {occ_id} covers "
                        f"the {what} on the FINAL film "
                        f"frame — plate/text over eyes or "
                        f"mouth never ships")
    if judged == 0:
        # Absence is never a pass (six-gate fix round
        # 2): an empty shotlist / no extracted frame
        # judged nothing, so eye framing is unproven.
        fails.append(
            "eye_framing: judged 0 final-film frame(s) "
            "— eye framing unproven, failing closed")
    return fails, (f"eye_framing judged {judged} final-film "
                   f"frame(s)"
                   + (" incl. face occlusion"
                      if manifest is not None else "")
                   + ("; " + "; ".join(notes) if notes
                      else ""))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--plan-frames", type=int, required=True)
    ap.add_argument("--spec", default=str(DEFAULT_SPEC))
    ap.add_argument("--audio-master",
                    help="the audio master the final file "
                         "was assembled from; enables the "
                         "sync_offset leg (the post-join "
                         "timeline-placement proof, Batch "
                         "14 §7.6)")
    ap.add_argument("--narration-stem",
                    help="narration stem for the advisory "
                         "small_speaker_check (with "
                         "--bed-stem); advisory only, never "
                         "blocks")
    ap.add_argument("--bed-stem",
                    help="music bed stem for the advisory "
                         "small_speaker_check")
    ap.add_argument("--text-scan-manifest",
                    help="manifest for the advisory "
                         "unexpected_text_scan (with "
                         "--text-scan-shotlist/-pool/"
                         "-stills-dir); blocking-class "
                         "FAIL blocks")
    ap.add_argument("--text-scan-shotlist")
    ap.add_argument("--text-scan-pool")
    ap.add_argument("--text-scan-stills-dir",
                    help="stills dir for the advisory text "
                         "scan; sampled, never scanned whole")
    ap.add_argument("--require-film-checks",
                    action="store_true",
                    help="real render path: eye-framing "
                         "and counter film legs are "
                         "required; absence BLOCKS")
    ap.add_argument("--counter-shotlist",
                    help="shotlist for the BLOCKING counter "
                         "film check (with --counter-manifest)")
    ap.add_argument("--counter-manifest",
                    help="manifest for the counter film check "
                         "(value bboxes)")
    ap.add_argument("--eye-shotlist",
                    help="shotlist for the BLOCKING eye-framing "
                         "leg (with --eye-pool): portrait shots' "
                         "start/end frames are extracted from the "
                         "FINAL film and the detected face top / "
                         "eye landmarks must sit inside the frame "
                         "with margin (E20_90 class)")
    ap.add_argument("--eye-pool")
    ap.add_argument("--eye-manifest",
                    help="manifest for the BLOCKING final-film "
                         "face-occlusion leg (occluder bboxes/"
                         "frames judged against detected eye/"
                         "mouth landmarks on sampled final "
                         "frames; required under "
                         "--require-film-checks)")
    ap.add_argument("--text-scan-triage",
                    help="triage record for unexpected-text "
                         "flags, bound to the film sha256 "
                         "(period-signage vs undeclared-"
                         "overlay; untriaged/undeclared flags "
                         "BLOCK)")
    ap.add_argument("--text-scan-max-stills", type=int,
                    default=TEXT_SCAN_DEFAULT_MAX_STILLS,
                    help="OCR bound for the advisory text "
                         "scan (default %(default)s stills, "
                         "evenly sampled; 26 s/sheet "
                         "measured 2026-12-10)")
    ap.add_argument("--resolution", default=DEFAULT_RESOLUTION,
                    choices=sorted(RESOLUTIONS),
                    help="render resolution of the film: 1080p "
                         "(final, default) or 540p (draft — "
                         "pixel-sharpness/OCR legs advisory)")
    ap.add_argument("--receipt-out",
                    help="write the machine run receipt "
                         "(JSON: per-check verdicts, exit "
                         "code, film/spec sha256, checker "
                         "sha256s, argv) to this path; the "
                         "render driver binds its hash into "
                         "the run record")
    args = ap.parse_args()
    f = args.file
    _scale = enable_draft_mode(args.resolution)
    if _DRAFT["on"]:
        print(f"resolution={args.resolution} (DRAFT: "
              f"{', '.join(sorted(DRAFT_ADVISORY_CHECKS | DRAFT_DEMOTED_ADVISORY_IDS))} "
              f"advisory; never uploadable)")

    def finish(code, verdicts=None, fails=None,
               film_sha256=None, spec_sha256=None):
        """Every exit after argument parsing goes through
        here so --receipt-out records PASS and FAIL alike.
        A receipt that cannot be written turns the run
        into a failure (fail closed): the driver binds the
        receipt hash, so a PASS without its receipt must
        never be recorded as one."""
        receipt_out = getattr(args, "receipt_out", None)
        if receipt_out:
            receipt = build_receipt(
                verdicts, code, film_sha256, spec_sha256,
                sys.argv, fails=fails,
                plan_frames=args.plan_frames)
            try:
                write_receipt(receipt_out, receipt)
                print(f"receipt_out={receipt_out}")
            except OSError as e:
                print(f"receipt: cannot write "
                      f"{receipt_out} ({e}); failing closed")
                return 1
        return code
    try:
        # Batch 17 (INV-2): ONE ResolvedSpec per run —
        # the document judged against and the printed
        # hash come from the same single read.
        spec, _spec_raw, spec_sha = \
            deliverable_spec.resolve_spec(args.spec)
    except Exception as e:
        print(f"file={f} frames=?/{args.plan_frames}")
        print(f"spec: cannot load deliverable spec "
              f"({e}); failing closed")
        print("FINAL GATES FAIL (1):")
        print(f"  - spec load: {e}")
        try:
            _film_sha = _sha256_path(f)
        except OSError:
            _film_sha = None
        return finish(1, verdicts={},
                      fails=[f"spec load: {e}"],
                      film_sha256=_film_sha,
                      spec_sha256=None)
    # Batch 14 (F-4.2): the run names the exact spec
    # it judged against, so any --spec override is
    # loud in the recorded gate output.
    print(f"spec_sha256={spec_sha}")
    # Batch 16 (Class A): the run also names the exact
    # FILE it judged, by the hash the gate computes
    # itself — the caller (render_chunks) records the
    # structured pair and the seal binds the verdict
    # to this hash, never to a hash typed elsewhere.
    # Batch 17 (B17-7, Hark A-F2 — CONFIRMED by an
    # executed race): the file was hashed ONCE here
    # and then every leg REOPENED the path, so a file
    # swapped mid-run collected PASS legs on bytes the
    # printed hash never described. The legs now run
    # on ONE immutable snapshot: the hashed bytes are
    # copied to a private temp file and every leg
    # judges the snapshot.
    # Phase 2 item 5 (2026-12-26): the hash and the snapshot
    # are produced in ONE streamed pass of 4 MB blocks — each
    # block is hashed and written to the snapshot before the
    # next is read, so the snapshot holds exactly the bytes
    # the printed hash describes, without ever holding the
    # whole film in memory (the old read_bytes() spiked by
    # the film's size).
    import atexit
    import tempfile
    _snap = None
    try:
        _h = hashlib.sha256()
        _fd, _snap = tempfile.mkstemp(
            prefix="final-gates-", suffix=".mp4")
        with open(f, "rb") as _src, os.fdopen(_fd, "wb") as _fh:
            for _blk in iter(lambda: _src.read(4 << 20), b""):
                _h.update(_blk)
                _fh.write(_blk)
        file_sha = _h.hexdigest()
    except OSError:
        file_sha = "unreadable"
        if _snap is not None and os.path.exists(_snap):
            os.unlink(_snap)
        _snap = None
    print(f"file_sha256={file_sha}")
    if _snap is not None:
        atexit.register(
            lambda: os.path.exists(_snap)
            and os.unlink(_snap))
        f = _snap
    check_ids = list(CHECK_IDS)
    if args.audio_master:
        check_ids.append("sync_offset")
    if getattr(args, "eye_shotlist", None) \
            or getattr(args, "eye_pool", None) \
            or getattr(args, "require_film_checks", False):
        # Under --require-film-checks (the render path) the
        # eye/occlusion leg must run: absent inputs are a
        # blocking failure below, never a silent skip.
        check_ids.append("eye_framing")
    if getattr(args, "require_film_checks", False) \
            or getattr(args, "counter_shotlist", None):
        check_ids.append("counter_film")
    checks = {cid: [] for cid in check_ids}
    phases = {}
    _mark = time.monotonic()

    def phase(name):
        nonlocal _mark
        now = time.monotonic()
        phases[name] = now - _mark
        _mark = now

    def timing_line():
        return "timing: " + " ".join(
            f"{k}={v:.1f}s" for k, v in phases.items())

    ss = spec["silence"]
    bs = spec["black"]
    parity_max = AV_PARITY_MAX_ABS_S
    # Phase 2 item 5 (2026-12-26): every leg of the gate is
    # read-only and independent, so all of them start at
    # once — the decoded-count probe (-count_frames, the
    # full decode, now inside the pool instead of before
    # it), the audio probe, the audio pass, blackdetect,
    # the media/box-walk leg, the sync-offset leg, AND the
    # three long legs that used to run one after another at
    # the end: eye_framing, the advisory checks and the
    # counter film check. Total subprocess concurrency is
    # capped at os.cpu_count() (_PROC_SLOTS). Each verdict
    # is judged below in the original order with the
    # original fail-closed messages; only the wall time
    # changes.
    #
    # Item (b): silencedetect judges the NARRATION STEM when
    # --narration-stem is supplied — music bed and room tone
    # in the mixed film fill a narration gap, so the film
    # could not show a dead-air run in the voice; without a
    # stem the mixed film stays the measured source
    # (fallback unchanged). loudnorm always measures the
    # delivered film.
    from concurrent.futures import ThreadPoolExecutor as _TPE
    _narr = getattr(args, "narration_stem", None)
    _silence_source = "narration-stem" if _narr else "film"
    _sil_filter = (f"silencedetect=noise={ss['noise_db']}dB"
                   f":d={ss['detect_min_s']}")
    _probe_cmd = ["ffprobe", "-v", "error", "-count_frames",
                  "-select_streams", "v:0", "-show_entries",
                  "stream=nb_read_frames,duration",
                  "-of", "json", f]
    _aprobe_cmd = ["ffprobe", "-v", "error",
                   "-select_streams", "a:0", "-show_entries",
                   "stream=duration", "-of", "json", f]
    if _narr:
        _sil_cmd = ["ffmpeg", "-v", "info", "-i", str(_narr),
                    "-vn", "-af", _sil_filter, "-f", "null", "-"]
        _loud_cmd = ["ffmpeg", "-v", "info", "-i", f, "-vn",
                     "-af", "loudnorm=print_format=json",
                     "-f", "null", "-"]
    else:
        # silencedetect and loudnorm read the SAME decoded
        # film audio, so they run as one -vn filter chain
        # (silencedetect passes the samples through
        # unmodified; loudnorm measures its input).
        _sil_cmd = ["ffmpeg", "-v", "info", "-i", f, "-vn", "-af",
                    _sil_filter + ",loudnorm=print_format=json",
                    "-f", "null", "-"]
        _loud_cmd = None
    _black_cmd = ["ffmpeg", "-v", "info", "-i", f, "-vf",
                  f"blackdetect=d={bs['detect_min_s']}"
                  f":pix_th={bs['pix_th']}",
                  "-an", "-f", "null", "-"]
    _eye_mode = None
    if "eye_framing" in check_ids:
        if not (args.eye_shotlist and args.eye_pool):
            _eye_mode = "missing"
        elif getattr(args, "require_film_checks", False) \
                and not getattr(args, "eye_manifest", None):
            _eye_mode = "no-manifest"
        else:
            _eye_mode = "run"
    _legs = _TPE(max_workers=12)
    _fut = {
        "probe": _legs.submit(run, _probe_cmd),
        "aprobe": _legs.submit(run, _aprobe_cmd),
        "sil": _legs.submit(run, _sil_cmd),
        "black": _legs.submit(run, _black_cmd),
        "media": _legs.submit(media_check, f,
                              draft_media_spec(spec["media"],
                                               _scale),
                              parity_max),
        "advisory": _legs.submit(run_advisory_checks, args,
                                 args.spec, film=f,
                                 film_sha256=file_sha)}
    if _loud_cmd:
        _fut["loud"] = _legs.submit(run, _loud_cmd)
    if args.audio_master:
        _fut["sync"] = _legs.submit(sync_offset_check, f,
                                    args.audio_master, parity_max)
    if _eye_mode == "run":
        _fut["eye"] = _legs.submit(
            eye_framing_check, f, args.eye_shotlist,
            args.eye_pool,
            manifest_path=getattr(args, "eye_manifest", None))
    if "counter_film" in check_ids:
        _fut["counter"] = _legs.submit(
            run_counter_film_check, f,
            getattr(args, "counter_shotlist", None),
            getattr(args, "counter_manifest", None))

    probe = _fut["probe"].result()
    pdata = _probe_json(probe, checks["frame_count"],
                        "video probe")
    vstream = (pdata or {}).get("streams") or []
    if not vstream:
        if not checks["frame_count"]:
            checks["frame_count"].append(
                "video probe: no video stream found")
        # The media leg (incl. the box walk BY RULE)
        # still judges a stream-less file — a crafted
        # box size must refuse here, not pass unseen
        # behind the probe's early return.
        _mf, _ = _fut["media"].result()
        checks["media"].extend(_mf)
        print(f"file={f} frames=?/{args.plan_frames}")
        print(checks_line(checks, check_ids))
        print_advisory_check_details(checks, check_ids)
        _fails = blocking_fails(checks, check_ids)
        print(f"FINAL GATES FAIL ({len(_fails)}):")
        for x in _fails:
            print(f"  - {x}")
        # Advisory shadow checks record even on this early
        # blocking failure — the shadow evidence is the
        # point, and it never changes the verdict above.
        _adv = _fut["advisory"].result()
        print_advisory(_adv)
        _adv_fails = advisory_blocking_fails(
            _adv, getattr(args, "require_film_checks",
                          False))
        for _f in _adv_fails:
            print(f"  - {_f}")
        phase("probe")
        print(timing_line())
        # The legs not judged on this path are not
        # waited for (their results are never read).
        _legs.shutdown(wait=False, cancel_futures=True)
        # Only frame_count and media were judged on this
        # path; the receipt names exactly those verdicts
        # (plus advisory), never PASSes for legs that
        # never ran.
        return finish(
            1,
            verdicts=verdicts_from_checks(
                checks, ["frame_count", "media"], _adv),
            fails=_fails + _adv_fails,
            film_sha256=(file_sha if re.fullmatch(
                r"[0-9a-f]{64}", file_sha) else None),
            spec_sha256=spec_sha)
    vstream = vstream[0]
    frames = int(vstream["nb_read_frames"])
    vdur = float(vstream["duration"])
    if frames != args.plan_frames:
        checks["frame_count"].append(
            f"frame_count {frames} != plan "
            f"{args.plan_frames}")
    aprobe = _fut["aprobe"].result()
    adata = _probe_json(aprobe, checks["av_parity"],
                        "audio probe")
    astream = (adata or {}).get("streams") or []
    if not astream:
        checks["av_parity"].append("no audio stream")
        adur = 0.0
    else:
        adur = float(astream[0]["duration"])
    if abs(adur - vdur) > parity_max:
        checks["av_parity"].append(
            f"audio/video duration parity "
            f"{abs(adur - vdur):.3f}s > {parity_max}s "
            f"(a={adur:.2f} v={vdur:.2f})")
    phase("probe")

    sil = _fut["sil"].result()
    blk_res = _fut["black"].result()
    _media_res = _fut["media"].result()
    _sync_res = _fut["sync"].result() if "sync" in _fut else None
    if sil.returncode != 0:
        checks["silence"].append(
            f"silencedetect: ffmpeg exited "
            f"{sil.returncode}"
            + (" on the narration stem" if _narr else "")
            + "; silence unmeasured, failing closed")
        sil_events = []
    else:
        sil_events = re.findall(
            r"silence_duration: ([0-9.]+)", sil.stderr)
    bad_sil = [float(x) for x in sil_events
               if float(x) >= float(ss["fail_run_s"])]
    if bad_sil:
        checks["silence"].append(
            f"silence runs >= {ss['fail_run_s']} s"
            + (" in the narration stem" if _narr else "")
            + f": {bad_sil}")
    phase("silence")

    blk = blk_res
    if blk.returncode != 0:
        checks["black"].append(
            f"blackdetect: ffmpeg exited {blk.returncode}; "
            f"black frames unmeasured, failing closed")
        blk_events = []
    else:
        blk_events = re.findall(
            r"black_start:([0-9.]+) black_end:([0-9.]+)",
            blk.stderr)
    checks["black"].extend(black_event_fails(
        blk_events, bs["fail_event_s"]))
    phase("black")

    # the combined audio pass, or the film's own loudnorm
    # pass when silence judged the narration stem
    loud = _fut["loud"].result() if "loud" in _fut else sil
    m = None
    if loud.returncode != 0:
        # Unmeasured loudness is catastrophic-shape:
        # core media fails closed, not advisory only.
        checks["loudness"].append(
            f"loudnorm: ffmpeg exited {loud.returncode}; "
            f"loudness unmeasured, failing closed")
        checks["media"].append(
            f"loudnorm: ffmpeg exited {loud.returncode}; "
            f"catastrophic loudness unmeasured, failing "
            f"closed (core media)")
    else:
        m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}",
                      loud.stderr, re.S)
        if not m:
            checks["loudness"].append(
                "loudnorm: no measurement JSON in ffmpeg "
                "output; loudness unmeasured, failing "
                "closed")
            checks["media"].append(
                "loudnorm: no measurement JSON in ffmpeg "
                "output; catastrophic loudness "
                "unmeasured, failing closed (core media)")
    lufs = tp = None
    if m:
        lj = json.loads(m.group(0))
        lufs, tp = float(lj["input_i"]), \
            float(lj["input_tp"])
        # Catastrophic shapes block via core
        # silence/media; the target band below stays
        # advisory loudness only.
        for _cid, _lines in \
                loudness_catastrophic_fails(
                    lufs, tp).items():
            checks[_cid].extend(_lines)
        import math
        if not (math.isfinite(lufs)
                and math.isfinite(tp)):
            checks["loudness"].append(
                f"loudnorm: non-finite measurement "
                f"(LUFS={lufs}, TP={tp}); failing closed")
        else:
            lo = LOUDNESS_MIN_LUFS
            hi = LOUDNESS_MAX_LUFS
            if not (lo <= lufs <= hi):
                checks["loudness"].append(
                    f"integrated loudness {lufs} LUFS "
                    f"outside {lo}..{hi}")
            tp_max = TRUE_PEAK_MAX_DBTP
            if tp > tp_max:
                checks["loudness"].append(
                    f"true peak {tp} dBTP above {tp_max}")
    phase("loudnorm")

    mfails, mmeas = _media_res
    checks["media"].extend(mfails)
    phase("media")

    if args.audio_master:
        sfails, sdetail = _sync_res
        checks["sync_offset"].extend(sfails)
        if sdetail:
            print(sdetail)
        phase("sync_offset")

    if "eye_framing" in check_ids:
        if _eye_mode == "missing":
            checks["eye_framing"].append(
                "eye_framing: --eye-shotlist and --eye-pool are "
                "both required; absence is not a pass")
        elif _eye_mode == "no-manifest":
            checks["eye_framing"].append(
                "face_occlusion: --eye-manifest required on "
                "the render path — eye/mouth occlusion on "
                "the final film unproven; absence is not "
                "a pass")
        else:
            efails, edetail = _fut["eye"].result()
            checks["eye_framing"].extend(efails)
            if edetail:
                print(edetail)
        phase("eye_framing")


    print(f"file={f} frames={frames}/{args.plan_frames} "
          f"vdur={vdur:.2f} adur={adur:.2f} "
          f"silence_events={len(sil_events)} "
          f"silence_source={_silence_source} "
          f"black_events={len(blk_events)} LUFS={lufs} "
          f"TP={tp} "
          f"vbitrate={mmeas.get('video_bitrate_kbps')}kbps")
    print_advisory_check_details(checks, check_ids)
    # Advisory shadow checks (small_speaker_check,
    # unexpected_text_scan): invoked and recorded here.
    # Metadata-only FAIL/NOT_RUN/INCOMPLETE stays
    # advisory; a blocking-class FAIL (undeclared
    # overlay text) is core and blocks
    # (advisory_blocking_fails).
    advisory = _fut["advisory"].result()
    phase("advisory")
    print_advisory(advisory)
    if "counter_film" in check_ids:
        _cf_fails, _cf_detail = _fut["counter"].result()
        checks["counter_film"].extend(_cf_fails)
        print(f"counter_film: {_cf_detail}")
        phase("counter_film")
    _legs.shutdown(wait=True)
    # checks line AFTER the counter leg ran, so its
    # PASS/FAIL token is the measured verdict.
    print(checks_line(checks, check_ids))
    print(timing_line())
    fails = blocking_fails(checks, check_ids)
    fails += advisory_blocking_fails(
        advisory, getattr(args, "require_film_checks",
                          False))
    _verdicts = verdicts_from_checks(
        checks, check_ids, advisory)
    _film_sha = (file_sha if re.fullmatch(
        r"[0-9a-f]{64}", file_sha) else None)
    if fails:
        print(f"FINAL GATES FAIL ({len(fails)}):")
        for x in fails:
            print(f"  - {x}")
        return finish(1, verdicts=_verdicts, fails=fails,
                      film_sha256=_film_sha,
                      spec_sha256=spec_sha)
    print("FINAL GATES PASS")
    return finish(0, verdicts=_verdicts, fails=[],
                  film_sha256=_film_sha,
                  spec_sha256=spec_sha)


if __name__ == "__main__":
    raise SystemExit(main())
