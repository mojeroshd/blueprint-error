#!/usr/bin/env python3
"""packager_audio_master_negative_tests.py — parity build
(2026-12-07), fix 1 of the Actions parity audit.

THE DEFECT: the Actions render route could never produce a
film. The workflow's join passes --audio-master only when
inputs/gates/audio-master.m4a exists in the package, but
package_render_inputs.py wrote no audio under any name — so
every Actions run was segments-only, and the workflow's
verdict step exited 0 ("no final.mp4 in this run — nothing
to verdict") on a run that produced no deliverable at all.

THE FIX, exercised here through the real CLI:
  * the packager gains --audio-master: the master ships at
    gates/audio-master.m4a (an .m4a byte-identical; any
    other format transcoded once to AAC-LC 256k / 48 kHz
    M4A and probe-verified — an .m4a-named WAV refuses);
  * a full package built WITHOUT a master still builds
    (segments-only mechanics runs are legal) but prints the
    segments-only WARNING, never silently;
  * the workflow verdict step (both render.yml copies,
    extracted and EXECUTED below) fails when a master was
    packaged but no film exists, and keeps its exit-0 only
    for a master-less mechanics run.

Usage: python3 tools/packager_audio_master_negative_tests.py
Exit 0 when every expectation holds.
"""
import hashlib
import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PACKAGER = HERE / "package_render_inputs.py"

FAILURES = []


def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name
          + (f" — {detail}" if detail and not cond else ""))
    if not cond:
        FAILURES.append(name)


def run_packager(args, cwd):
    return subprocess.run(
        [sys.executable, str(PACKAGER), *args],
        capture_output=True, text=True, cwd=cwd)


# F1 (2026-12-28): the packager self-verifies, so a full
# (preflight-record) fixture must derive FULL: the plan's one
# shot at full resolution, with its manifest beside it.
PLAN = '{"shots": [{"shot_id": "S1"}]}\n'


def make_project(tmp):
    """The minimal render-ready stub project (the fix3
    shape): one segment, grain.png, a package.json declaring
    @remotion/cli and a lock whose closure resolves."""
    proj = Path(tmp) / "proj"
    (proj / "src").mkdir(parents=True)
    (proj / "public" / "img").mkdir(parents=True)
    (proj / "src" / "data.json").write_text(json.dumps({
        "fps": 30, "segments": [{
            "id": "S1", "frames": 30, "w": 1920, "h": 1080,
            "shots": [{"shot": {"shot_id": "S1"}}]}]}))
    (proj / "public" / "img" / "grain.png").write_bytes(b"\x89PNG")
    (proj / "package.json").write_text(json.dumps({
        "dependencies": {"@remotion/cli": "4.0.0"}}))
    (proj / "package-lock.json").write_text(json.dumps({
        "packages": {"node_modules/@remotion/cli": {
            "bin": {"remotion": "remotion-cli.js"}}}}))
    return proj


def make_record(tmp, shotlist, probes=None, stills_dir=None,
                name="preflight-record.json"):
    """A minimal preflight record binding the shotlist, with
    a valid record_sha256 self-hash (the _seal canon)."""
    rec = {"shotlist_sha256": hashlib.sha256(
        Path(shotlist).read_bytes()).hexdigest()}
    # F1 (2026-12-28): --shotlist now requires --manifest;
    # the record binds the manifest packaged beside it.
    man = Path(shotlist).with_name("manifest.json")
    if man.is_file():
        rec["manifest_sha256"] = hashlib.sha256(
            man.read_bytes()).hexdigest()
    if probes is not None:
        rec["probes"] = probes
    if stills_dir is not None:
        rec["stills_dir"] = str(stills_dir)
    body = (json.dumps(rec, sort_keys=True, ensure_ascii=False,
                       indent=2, allow_nan=False) + "\n").encode()
    rec["record_sha256"] = hashlib.sha256(body).hexdigest()
    p = Path(tmp) / name
    p.write_text(json.dumps(rec))
    return p


def make_wav(tmp, name="master.wav", seconds=1.0):
    p = Path(tmp) / name
    r = subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
         f"sine=frequency=440:duration={seconds}",
         "-ar", "48000", "-ac", "1", str(p)],
        capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return p


def make_m4a(tmp, name="master.m4a"):
    wav = make_wav(tmp, name="seed.wav")
    p = Path(tmp) / name
    r = subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", str(wav),
         "-c:a", "aac", "-profile:a", "aac_low", "-b:a",
         "256k", "-ar", "48000", str(p)],
        capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return p


def probe_fmt_codec(path):
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_format",
         "-show_streams", "-of", "json", str(path)],
        capture_output=True, text=True)
    doc = json.loads(r.stdout)
    audio = [s for s in doc["streams"]
             if s["codec_type"] == "audio"]
    return doc["format"]["format_name"], audio[0]["codec_name"]


def main():
    with tempfile.TemporaryDirectory() as tmp:
        proj = make_project(tmp)
        shotlist = Path(tmp) / "shotlist.json"
        shotlist.write_text(PLAN)
        shotlist.with_name("manifest.json").write_text(PLAN)
        record = make_record(tmp, shotlist)
        base = ["--project", str(proj),
                "--shotlist", str(shotlist), "--manifest", str(shotlist.with_name("manifest.json")),
                "--preflight-record", str(record)]

        # 1 — a WAV master packages on the full path: the zip
        # carries gates/audio-master.m4a, the packaged bytes
        # probe as AAC in an M4A-family container, and the
        # reported packaged hash is the entry's true hash.
        wav = make_wav(tmp)
        out_zip = Path(tmp) / "full.zip"
        r = run_packager([*base, "--out", str(out_zip),
                          "--audio-master", str(wav)], tmp)
        check("full package with a WAV master builds",
              r.returncode == 0 and out_zip.is_file(),
              (r.stdout + r.stderr)[:300])
        if out_zip.is_file():
            with zipfile.ZipFile(out_zip) as z:
                names = z.namelist()
                entry = z.read("gates/audio-master.m4a")
            check("zip carries gates/audio-master.m4a",
                  "gates/audio-master.m4a" in names)
            probe_file = Path(tmp) / "entry.m4a"
            probe_file.write_bytes(entry)
            fmt, codec = probe_fmt_codec(probe_file)
            check("packaged master probes as AAC in an "
                  "M4A-family container",
                  codec == "aac"
                  and any(t in fmt for t in ("m4a", "mp4",
                                             "mov")),
                  f"format={fmt} codec={codec}")
            check("packager reports the packaged master's "
                  "true sha256",
              hashlib.sha256(entry).hexdigest() in r.stdout,
              r.stdout[-300:])
            check("packager reports the source master's "
                  "sha256",
              hashlib.sha256(wav.read_bytes()).hexdigest()
              in r.stdout)
            check("no segments-only WARNING when a master "
                  "is packaged", "WARNING" not in r.stdout)

        # 2 — a true .m4a master ships byte-identical.
        m4a = make_m4a(tmp)
        out2 = Path(tmp) / "full2.zip"
        r = run_packager([*base, "--out", str(out2),
                          "--audio-master", str(m4a)], tmp)
        ok = r.returncode == 0 and out2.is_file()
        check("full package with an .m4a master builds", ok,
              (r.stdout + r.stderr)[:300])
        if ok:
            with zipfile.ZipFile(out2) as z:
                entry = z.read("gates/audio-master.m4a")
            check(".m4a master packaged byte-identical",
                  entry == m4a.read_bytes())

        # 3 — an .m4a-NAMED WAV refuses by probe, not by
        # suffix trust, and leaves no zip behind.
        liar = Path(tmp) / "liar.m4a"
        liar.write_bytes(make_wav(tmp, name="real.wav")
                         .read_bytes())
        out3 = Path(tmp) / "full3.zip"
        r = run_packager([*base, "--out", str(out3),
                          "--audio-master", str(liar)], tmp)
        check(".m4a-named WAV master refuses (probe, not "
              "suffix)", r.returncode != 0
              and "not an M4A-family" in (r.stdout + r.stderr)
              and not out3.exists(),
              (r.stdout + r.stderr)[:300])

        # 4 — a missing master refuses by name.
        r = run_packager([*base, "--out", str(Path(tmp) / "x.zip"),
                          "--audio-master",
                          str(Path(tmp) / "no-such.wav")], tmp)
        check("missing audio master refuses",
              r.returncode != 0
              and "audio master not found" in (r.stdout
                                               + r.stderr),
              (r.stdout + r.stderr)[:200])

        # 5 — a symlinked master refuses (the named-input
        # discipline every other packaged file obeys).
        link = Path(tmp) / "link.wav"
        link.symlink_to(wav)
        r = run_packager([*base, "--out", str(Path(tmp) / "y.zip"),
                          "--audio-master", str(link)], tmp)
        check("symlinked audio master refuses",
              r.returncode != 0
              and "is a symlink" in (r.stdout + r.stderr),
              (r.stdout + r.stderr)[:200])

        # 6 — a full package WITHOUT a master still builds
        # (segments-only mechanics runs are legal) but the
        # segments-only WARNING is printed, never silent.
        out6 = Path(tmp) / "segments-only.zip"
        r = run_packager([*base, "--out", str(out6)], tmp)
        check("full package without a master builds with "
              "the segments-only WARNING",
              r.returncode == 0 and out6.is_file()
              and "WITHOUT --audio-master" in r.stdout
              and "segments-only" in r.stdout,
              (r.stdout + r.stderr)[:300])
        if out6.is_file():
            with zipfile.ZipFile(out6) as z:
                check("segments-only zip carries no audio "
                      "master",
                      "gates/audio-master.m4a"
                      not in z.namelist())

    # 6b — determinism key stills (external audit 3): a
    # record that binds probes ships its stills beside the
    # packaged record at gates/stills/; a missing still or
    # a hash mismatch refuses HERE, not at the join.
    with tempfile.TemporaryDirectory() as tmp:
        proj = make_project(tmp)
        shotlist = Path(tmp) / "shotlist.json"
        shotlist.write_text(PLAN)
        shotlist.with_name("manifest.json").write_text(PLAN)
        sdir = Path(tmp) / "keyframes"
        sdir.mkdir()
        still_bytes = b"\x89PNG-still-one"
        (sdir / "key1.png").write_bytes(still_bytes)
        probes = [{"shot_id": "S1", "key_still": "key1.png",
                   "key_still_sha256": hashlib.sha256(
                       still_bytes).hexdigest(),
                   "frame_in_shot": 3}]
        rec = make_record(tmp, shotlist, probes=probes,
                          stills_dir=sdir)
        out_zip = Path(tmp) / "stills.zip"
        r = run_packager(
            ["--project", str(proj), "--shotlist",
             str(shotlist), "--manifest",
             str(shotlist.with_name("manifest.json")), "--preflight-record", str(rec),
             "--out", str(out_zip)], tmp)
        ok = r.returncode == 0 and out_zip.is_file()
        check("probes record packages with its key stills",
              ok, (r.stdout + r.stderr)[:300])
        if ok:
            with zipfile.ZipFile(out_zip) as z:
                names = z.namelist()
                entry = z.read("gates/stills/key1.png")
            check("zip carries gates/stills/key1.png "
                  "byte-identical, beside the record",
                  "gates/stills/key1.png" in names
                  and entry == still_bytes
                  and "determinism key stills packaged"
                  in r.stdout, str(names))

        # missing still -> refuse at packaging time
        probes2 = [{"shot_id": "S1", "key_still": "gone.png",
                    "frame_in_shot": 3}]
        rec2 = make_record(tmp, shotlist, probes=probes2,
                           stills_dir=sdir,
                           name="record2.json")
        r = run_packager(
            ["--project", str(proj), "--shotlist",
             str(shotlist), "--manifest",
             str(shotlist.with_name("manifest.json")), "--preflight-record", str(rec2),
             "--out", str(Path(tmp) / "s2.zip")], tmp)
        check("a probe whose still is missing refuses the "
              "package (not the join)",
              r.returncode != 0
              and "key still not found" in (r.stdout
                                            + r.stderr),
              (r.stdout + r.stderr)[:240])

        # hash mismatch -> refuse (altered reference set)
        probes3 = [{"shot_id": "S1", "key_still": "key1.png",
                    "key_still_sha256": "0" * 64,
                    "frame_in_shot": 3}]
        rec3 = make_record(tmp, shotlist, probes=probes3,
                           stills_dir=sdir,
                           name="record3.json")
        r = run_packager(
            ["--project", str(proj), "--shotlist",
             str(shotlist), "--manifest",
             str(shotlist.with_name("manifest.json")), "--preflight-record", str(rec3),
             "--out", str(Path(tmp) / "s3.zip")], tmp)
        check("a still failing the record's bound hash "
              "refuses the package",
              r.returncode != 0
              and "does not match the SHA-256"
              in (r.stdout + r.stderr),
              (r.stdout + r.stderr)[:240])

        # beside-the-record resolution: no stills_dir in
        # the record, stills in <record dir>/stills/
        beside = Path(tmp) / "stills"
        beside.mkdir()
        (beside / "key1.png").write_bytes(still_bytes)
        rec4 = make_record(tmp, shotlist, probes=probes,
                           name="record4.json")
        out4 = Path(tmp) / "s4.zip"
        r = run_packager(
            ["--project", str(proj), "--shotlist",
             str(shotlist), "--manifest",
             str(shotlist.with_name("manifest.json")), "--preflight-record", str(rec4),
             "--out", str(out4)], tmp)
        check("stills beside the record resolve through "
              "the checker's own chain",
              r.returncode == 0 and out4.is_file(),
              (r.stdout + r.stderr)[:240])

    # 7 — the workflow verdict step, EXECUTED from both
    # the single render.yml: a packaged master with no film
    # FAILS; no master and no film keeps the mechanics
    # exit-0; a film with its bound PASS verdict passes; a
    # film without one fails.
    repo = HERE.parents[2]
    wf_texts = [
        (repo / ".github" / "workflows" / "render.yml")
        .read_text()]
    seg = wf_texts[0].split(
        "Verify the final film's gate verdict", 1)[1]
    script = seg.split("python3 - <<'EOF'", 1)[1] \
        .split("\n          EOF", 1)[0]
    # The heredoc body is indented to the step's level.
    import textwrap
    script = textwrap.dedent(script)

    def run_verdict(with_master, with_film, verdict_pass):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            (td / "inputs" / "gates").mkdir(parents=True)
            (td / "out").mkdir()
            if with_master:
                (td / "inputs" / "gates"
                 / "audio-master.m4a").write_bytes(b"x")
            outcomes = []
            if with_film:
                film = td / "out" / "final.mp4"
                film.write_bytes(b"film-bytes")
                sha = hashlib.sha256(b"film-bytes").hexdigest()
                if verdict_pass:
                    outcomes = [{
                        "check_id": "final_gates:final",
                        "outcome": "PASS",
                        "detail": f"bound to {sha}"}]
            (td / "out" / "run-record.json").write_text(
                json.dumps({"gate_outcomes": outcomes}))
            vf = td / "verdict.py"
            vf.write_text(script)
            return subprocess.run(
                [sys.executable, str(vf)], cwd=td,
                capture_output=True, text=True)

    r = run_verdict(True, False, False)
    check("verdict step FAILS when a master was packaged "
          "but no film exists (the vacuous pass is closed)",
          r.returncode == 1
          and "deliverable is missing" in r.stdout,
          (r.stdout + r.stderr)[:200])
    r = run_verdict(False, False, False)
    check("verdict step keeps exit-0 for a master-less "
          "segments-only run",
          r.returncode == 0
          and "nothing to verdict" in r.stdout,
          (r.stdout + r.stderr)[:200])
    r = run_verdict(True, True, True)
    check("verdict step passes a film with its bound PASS",
          r.returncode == 0 and "PASS bound" in r.stdout,
          (r.stdout + r.stderr)[:200])
    r = run_verdict(True, True, False)
    check("verdict step fails a film with no PASS verdict",
          r.returncode == 1, (r.stdout + r.stderr)[:200])

    print()
    if FAILURES:
        print(f"{len(FAILURES)} FAILING: {FAILURES}")
        return 1
    print("ALL PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
