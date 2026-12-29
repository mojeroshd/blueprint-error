#!/usr/bin/env python3
"""fix3_packager_negative_tests.py — v2.10 item D11.

Lab F-PIPE-1: the Actions join refused any package without
gates/preflight-record.json, including SAMPLES packages —
but a samples package is built from a proxy shotlist
before any stills exist, so no preflight record can exist
for it (E8/E9 silently used local joins instead).

The fix gives samples packages their own record kind:
package_render_inputs.py --samples writes
gates/samples-record.json ({kind: "samples-package", +
hashes}) and the render workflow accepts either record,
passing --preflight-record only when it is present.

The packager's gate runs BEFORE any project access, so
these CLI cases use a dummy shotlist + a nonexistent
project: the gate's answer is distinguishable from the
later project failure.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PACKAGER = HERE / "package_render_inputs.py"

FAILURES = []


def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name
          + (f" — {detail}" if detail and not cond else ""))
    if not cond:
        FAILURES.append(name)


def run(args, cwd):
    return subprocess.run(
        [sys.executable, str(PACKAGER), *args],
        capture_output=True, text=True, cwd=cwd)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        shotlist = Path(tmp) / "shotlist.json"
        shotlist.write_text('{"shots": []}\n')
        manifest = Path(tmp) / "manifest.json"
        manifest.write_text('{"shots": []}\n')
        sm = ["--shotlist", str(shotlist), "--manifest", str(manifest)]
        base = ["--project", str(Path(tmp) / "no-such-project"),
                "--out", str(Path(tmp) / "out.zip")]

        r = run([*base, *sm], tmp)
        check("shotlist without record and without --samples "
              "still refuses (full-render gate intact)",
              r.returncode != 0
              and "requires --preflight-record"
              in (r.stdout + r.stderr),
              (r.stdout + r.stderr)[:200])

        r = run([*base, "--samples"], tmp)
        check("--samples without --shotlist refuses",
              r.returncode != 0
              and "--samples requires --shotlist"
              in (r.stdout + r.stderr),
              (r.stdout + r.stderr)[:200])

        r = run([*base, *sm, "--samples"], tmp)
        out = r.stdout + r.stderr
        check("--samples + shotlist passes the gate (fails "
              "later, on the missing project — not at the "
              "gate)",
              r.returncode != 0
              and "requires --preflight-record" not in out
              and "data.json" in out,
              out[:240])

        # End to end: a minimal render-ready project packages
        # as samples, and the zip carries the samples record
        # (never a preflight record).
        import hashlib
        import json as _json
        import zipfile
        proj = Path(tmp) / "proj"
        (proj / "src").mkdir(parents=True)
        (proj / "public" / "img").mkdir(parents=True)
        (proj / "src" / "data.json").write_text(_json.dumps({
            "fps": 30, "segments": [{
                "id": "S1", "frames": 30, "w": 960, "h": 540,
                "shots": []}]}))
        (proj / "public" / "img" / "grain.png").write_bytes(
            b"\x89PNG")
        (proj / "package.json").write_text(_json.dumps({
            "dependencies": {"@remotion/cli": "4.0.0"}}))
        (proj / "package-lock.json").write_text(_json.dumps({
            "packages": {"node_modules/@remotion/cli": {
                "bin": {"remotion": "remotion-cli.js"}}}}))
        out_zip = Path(tmp) / "samples.zip"
        r = run(["--project", str(proj), "--out", str(out_zip),
                 *sm, "--samples"], tmp)
        check("samples package builds end to end",
              r.returncode == 0 and out_zip.is_file(),
              (r.stdout + r.stderr)[:240])
        if out_zip.is_file():
            with zipfile.ZipFile(out_zip) as z:
                names = z.namelist()
                rec = _json.loads(
                    z.read("gates/samples-record.json"))
            check("zip carries gates/samples-record.json and "
                  "no preflight record",
                  "gates/samples-record.json" in names
                  and "gates/preflight-record.json" not in names)
            check("samples record kind + shotlist hash",
                  rec.get("kind") == "samples-package"
                  and rec.get("shotlist_sha256") == hashlib
                  .sha256(shotlist.read_bytes()).hexdigest(),
                  str(rec)[:200])

        # F1 (2026-12-28) regression: a shotlist package
        # without its manifest refuses at packaging (the
        # render workflow passes --manifest whenever
        # gates/shotlist.json exists; KB e28/e31 joins
        # crashed on the missing file after the render).
        r = run([*base, "--shotlist", str(shotlist), "--samples"],
                tmp)
        check("F1: --shotlist without --manifest refuses at "
              "packaging",
              r.returncode != 0
              and "requires --manifest" in (r.stdout + r.stderr),
              (r.stdout + r.stderr)[:200])

        import importlib.util as _ilu
        _spec = _ilu.spec_from_file_location("pri_f1", PACKAGER)
        pri = _ilu.module_from_spec(_spec)
        _spec.loader.exec_module(pri)
        if out_zip.is_file():
            tree = Path(tmp) / "tree"
            with zipfile.ZipFile(out_zip) as z:
                z.extractall(tree)
            check("F1: the honest samples package verifies",
                  pri.verify_inputs(tree) == 0)
            (tree / "gates" / "manifest.json").unlink()
            check("F1: verify_inputs refuses gates/shotlist.json "
                  "without gates/manifest.json",
                  pri.verify_inputs(tree) == 1)

        # F1: the packager self-verifies the zip it wrote and
        # removes it when the workflow's --verify-inputs would
        # refuse it (KB e29-e32 plan refusals).
        bad_zip = Path(tmp) / "bad.zip"
        pri.verify_inputs = lambda inputs: 1
        _argv = sys.argv
        sys.argv = ["package_render_inputs.py", "--project",
                    str(proj), "--out", str(bad_zip), *sm,
                    "--samples"]
        try:
            pri.main()
            refused = ""
        except SystemExit as exc:
            refused = str(exc)
        finally:
            sys.argv = _argv
        check("F1: a package failing self-verification is "
              "refused and its zip removed",
              "self-verification failed" in refused
              and not bad_zip.exists(), refused[:200])

    # The workflow side: the single render.yml (the
    # duplicate TOOLCHAIN copy was deleted simplify
    # round 3) must accept the samples record.
    repo = HERE.parents[2]
    wf_a = (repo / ".github" / "workflows" / "render.yml") \
        .read_text()
    check("render.yml accepts gates/samples-record.json",
          "gates/samples-record.json" in wf_a)
    check("render.yml passes --preflight-record only when "
          "present",
          'ARGS+=(--preflight-record '
          'inputs/gates/preflight-record.json)' in wf_a)

    # v2.12 item 3: the two proven Actions defects as standing
    # checks. (1) The join called the removed --join-only; it
    # now runs --carry-only, and the workflow proves the
    # zero-chunk refusal on every run before joining.
    # (2) The plan and render jobs set up no Python, so they
    # ran the runner's default 3.12 while the toolchain
    # requires 3.13 in EVERY job. And the timings merge used
    # to rewrite the HMAC-signed run record with a plain
    # json.dump — timings now ride a sidecar referencing the
    # record's SHA-256; the record is never rewritten here.
    check("render.yml carries no --join-only anywhere",
          "--join-only" not in wf_a)
    check("render.yml join runs --carry-only",
          "--carry-only" in wf_a)
    check("render.yml pins Python 3.13 in all three jobs",
          wf_a.count('python-version: "3.13.9"') == 3,
          f"count={wf_a.count('python-version: ')}")
    check("render.yml proves the zero-chunk refusal before "
          "the join (negative probe step)",
          "Negative probe" in wf_a
          and "cannot be carried" in wf_a)
    check("render.yml verifies the join rendered nothing",
          "Verify the join rendered nothing" in wf_a)
    check("render.yml timings write the sidecar referencing "
          "the record hash, never the record itself",
          "run-record.timings.json" in wf_a
          and "run_record_sha256" in wf_a
          and 'open(rec_path, "w")' not in wf_a)
    # Defect 3 (proven by run 47047372275): the driver's
    # input fingerprint binds the constructed renderer env,
    # PATH included (Q4) — and each setup action prepends
    # its toolcache dir, so a different setup ORDER in the
    # join job than in the render jobs makes a different
    # PATH string, a different input hash, and the join
    # refuses every chunk the matrix rendered. The standing
    # invariant: in the render and join jobs, setup-python
    # precedes setup-node (the uniform order every job
    # shares), so both construct the identical PATH.
    def _setup_order(job_name):
        seg = wf_a.split(f"\n  {job_name}:", 1)[1]
        seg = seg.split("\n  join:", 1)[0] \
            if job_name == "render" else seg
        py = seg.find("actions/setup-python")
        nd = seg.find("actions/setup-node")
        return py != -1 and nd != -1 and py < nd
    check("render.yml setup order is uniform (setup-python "
          "before setup-node in render and join — the PATH "
          "fingerprint invariant)",
          _setup_order("render") and _setup_order("join"))

    # v2.12 item 3 HARDENING (red-team 2026-12-03) ----------
    # Exact pins + pinned runner image: floating versions
    # made jobs in one run disagree (fail-closed, cadence
    # cost) and ubuntu-latest let different images' chunks
    # join silently.
    check("render.yml pins Node exactly in all three jobs",
          wf_a.count('node-version: "24.11.1"') == 3,
          f"count={wf_a.count('node-version: ')}")
    check("render.yml runs on the pinned ubuntu-24.04 image "
          "in all four jobs (plan/render/join/cleanup), "
          "never -latest",
          wf_a.count("runs-on: ubuntu-24.04") == 4
          and "ubuntu-latest" not in wf_a)
    check("render.yml records the runner image in the join "
          "evidence (timings sidecar)",
          "runner_image" in wf_a and "ImageVersion" in wf_a)
    # Argument injection (A2, critical): plan data must
    # never become driver flags. No unquoted expansion of
    # plan/segment/gate argument strings survives; the
    # validated plan_frames travels as ONE quoted argument
    # through a bash array, in the probe and the join alike.
    check("render.yml has no unquoted argument expansion "
          "(no $GATEARGS / $SEGARG / --plan-frames $...)",
          "$GATEARGS" not in wf_a and "$SEGARG" not in wf_a
          and "--plan-frames $" not in wf_a
          and '"${ARGS[@]}"' in wf_a)
    check("render.yml passes plan_frames as one quoted "
          "array argument",
          'ARGS+=(--plan-frames "$PLAN_FRAMES")' in wf_a)
    check("render.yml validates plan.json in all three jobs",
          wf_a.count("- name: Validate plan.json") == 3
          and wf_a.count("PLAN-VALIDATOR-BEGIN") == 3)
    check("render.yml hostile-plan probe exercises the "
          "join's argument path and demands refusal",
          "Hostile plan probe" in wf_a
          and "30 --clean-compare --force" in wf_a
          and "invalid int" in wf_a)
    check("render.yml zero-chunk probe uses the same "
          "plan-frames argument path as the join",
          wf_a.count('ARGS+=(--plan-frames "$PLAN_FRAMES")')
          >= 2)
    # The known wart, closed: the zero-render verification
    # must run even after a red join.
    _verify_seg = wf_a.split(
        "Verify the join rendered nothing", 1)[1][:300]
    check("render.yml 'verify join rendered nothing' runs "
          "if: always()",
          "if: always()" in _verify_seg)
    # The plan validator itself, EXECUTED: extracted from
    # the workflow and run against a good plan and the
    # hostile plan — the hostile string plan_frames must
    # be refused by the schema, before any shell sees it.
    import os as _os
    import textwrap as _tw
    _val = _tw.dedent(wf_a.split("# PLAN-VALIDATOR-BEGIN", 1)[1]
                      .split("# PLAN-VALIDATOR-END", 1)[0])
    with tempfile.TemporaryDirectory() as _vtmp:
        _vp = Path(_vtmp)
        _val_file = _vp / "plan_validator.py"
        _val_file.write_text(_val)
        _good_plan = _vp / "plan-good.json"
        _good_plan.write_text(_json.dumps({
            "fps": 30, "segments": [{"id": "SegA",
                                     "frames": 5904,
                                     "w": 1920, "h": 1080}],
            "final_gates": {"segment": "SegA",
                            "plan_frames": 5904}}))
        _hostile_plan = _vp / "plan-hostile.json"
        _hostile_plan.write_text(_json.dumps({
            "fps": 30, "segments": [{"id": "SegA",
                                     "frames": 5904,
                                     "w": 1920, "h": 1080}],
            "final_gates": {"segment": "SegA", "plan_frames":
                            "30 --clean-compare --force"}}))
        def _validate(plan_path):
            env = {**_os.environ, "PLAN_JSON": str(plan_path),
                   "GITHUB_ENV": str(_vp / "gh-env.txt")}
            return subprocess.run(
                [sys.executable, str(_val_file)],
                capture_output=True, text=True, env=env)
        _r = _validate(_good_plan)
        check("plan validator accepts a well-formed plan.json",
              _r.returncode == 0, (_r.stdout + _r.stderr)[:200])
        _r = _validate(_hostile_plan)
        check("plan validator REFUSES a hostile plan_frames "
              "string (the A2 injection, at schema time)",
              _r.returncode != 0
              and "plan_frames" in (_r.stdout + _r.stderr),
              (_r.stdout + _r.stderr)[:200])

    print()
    if FAILURES:
        print(f"{len(FAILURES)} FAILING: {FAILURES}")
        return 1
    print("ALL PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
