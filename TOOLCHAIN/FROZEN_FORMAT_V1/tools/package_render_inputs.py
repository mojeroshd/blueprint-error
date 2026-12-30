#!/usr/bin/env python3
"""FROZEN FORMAT — package a prepped host project as render inputs
for the GitHub Actions render workflow (render-speed build).

The package is a zip holding exactly what a render worker needs and
nothing else:

  project/src/**            the host project sources + data.json
  project/public/img/*      ONLY the baked images data.json names
                            (plus grain.png and the synced QuoteCard
                            backdrop bank, quote-bg-*.jpg — the
                            renderer loads those by bank name, not
                            via data.json, and a package without
                            them 404s every bare QuoteCard chunk;
                            stability build, 2026-11-24), never the
                            whole public/
  project/package.json      the project's own, or --package-json
  project/package-lock.json when the project has one
  gates/shotlist.json       when --shotlist is given
  gates/manifest.json       when --manifest is given
  gates/pool.json           when --pool is given (the join's
                            blocking eye-framing reads it;
                            a305aafe required --pool at the
                            join without packaging it)
  gates/preflight-record.json  when --preflight-record is given
  gates/samples-record.json    when --samples is given (v2.10,
                            D11): a samples package is built
                            from a proxy shotlist BEFORE any
                            stills exist, so no preflight
                            record can exist for it — the
                            chicken-and-egg the lab hit
                            (F-PIPE-1). It carries its own
                            record kind, {kind:
                            "samples-package", + the hashes
                            of whatever was packaged}, under
                            a different name, so it can never
                            be mistaken for a preflight
                            record; the workflow's join
                            accepts either record and passes
                            --preflight-record only when the
                            preflight record is actually
                            present (render_chunks.py already
                            records the determinism
                            spot-check NOT_APPLICABLE without
                            one).
  gates/audio-master.m4a    when --audio-master is given: the
                            episode's audio master, at the one
                            path the workflow's join looks for
                            (render.yml passes --audio-master
                            only when inputs/gates/
                            audio-master.m4a exists). Until
                            this entry existed the packager
                            wrote no audio at all, so an
                            Actions run could never assemble
                            out/final.mp4 and its verdict step
                            passed vacuously on segments only
                            (parity build, 2026-12-07). An
                            .m4a source is packaged byte-
                            identical; any other source is
                            transcoded once to AAC-LC 256k /
                            48 kHz in an M4A container (the
                            encode bake_master_audio itself
                            produces from the decoded master),
                            and the packaged file must probe
                            as an M4A-family audio file or
                            the build refuses.
  gates/narration-stem.wav  when --narration-stem is given
  gates/bed-stem.wav        when --bed-stem is given
                            (small_speaker_check inputs;
                            absent = NOT_RUN = join blocks)
  gates/stills/<name>       when the preflight record binds
                            determinism probes: every probe's
                            key still, beside the record —
                            the place determinism_check's
                            relocatable chain looks (a
                            `stills` directory beside the
                            preflight record). Until this
                            entry existed the package carried
                            no stills, so a governed record's
                            join on Actions had no resolvable
                            stills and the determinism
                            spot-check BLOCKED the join
                            (parity build, 2026-12-07, from
                            external audit 3). A probe whose
                            still cannot be found — or whose
                            bytes fail the record's bound
                            key_still_sha256 — refuses the
                            package here, not at the join.
  plan.json                 segments + frame counts from data.json,
                            plus the final_gates target when
                            --plan-frames names a single segment

Delivery route (decided in the render-speed build): the zip is
attached to a prerelease of the KIT repo itself, so the workflow
downloads it with the built-in GITHUB_TOKEN of the same repo — no
extra credential anywhere. (A Studio-repo prerelease would need a
cross-repo token; that route was rejected on exactly that ground.)

Trust boundary (audit round 2, item 9): the zip is built only from
paths proven to be what they claim —
  * no symlinks anywhere: a symlink in the walked trees, a symlinked
    baked image, or a symlinked named input fails the build (a link
    inside src/ otherwise smuggles its target's bytes into the zip
    under the link's name);
  * every walked file must resolve inside its root (project/src,
    project/public/img);
  * data.json asset names must be plain basenames — a traversal
    name (../, a/b, an absolute path) fails the build instead of
    escaping the image dir;
  * after writing, the zip's entries are compared against the exact
    allowlist of arcnames the build intended; any other entry fails
    the build and the zip is removed.

Render readiness (E1 Actions run 45046116526 failed on all 42
chunks with "remotion CLI not found" because the first package
carried an unprepared project): the packaged project must be able
to render — its package.json must declare @remotion/cli (the
package that provides the `remotion` bin) and a package-lock.json
must be packaged whose install tree contains a package providing
that bin, because the workflow installs with `npm ci`. Anything
less fails here, at package time, not on every runner.

The zip's SHA-256 is printed at the end: the render workflow takes
it as the `inputs_sha256` dispatch input and verifies the download
against it before extraction (audit round 2, item 10).

Usage:
  python3 tools/package_render_inputs.py --project DIR --out F.zip \
      [--shotlist F] [--manifest F] [--package-json F] \
      [--audio-master F] [--plan-frames SEG=N]

Preflight hash set (R4-B / R5-#26, post-E8 fix build): when a
shotlist is packaged, the preflight record's FULL hash set —
shotlist / pool / cues / manifest / pack — is compared against
every corresponding file the caller provides (--shotlist,
--pool, --cues, --manifest, --pack); any mismatch refuses the
package. A recorded hash whose file the caller did not provide
is reported NOT VERIFIED in the output, never silently skipped.
The record's own self-hash (record_sha256, the _seal pattern) is
verified when present and tolerated when absent (records written
before the self-hash landed carry no such field).
"""
import argparse
import hashlib
import json
import subprocess
import tempfile
import zipfile
from pathlib import Path


def record_self_hash(record):
    """SHA-256 of a preflight record minus its record_sha256
    field, in the codebase's _seal pattern (the canonical
    encoding of TOOLCHAIN/SYSTEM/scripts/python/episode_state.py:
    JSON, sorted keys, indent 2, trailing newline)."""
    body = {k: v for k, v in record.items() if k != "record_sha256"}
    enc = (json.dumps(body, sort_keys=True, ensure_ascii=False,
                      indent=2, allow_nan=False) + "\n").encode()
    return hashlib.sha256(enc).hexdigest()


def verify_preflight_hashes(record, named):
    """Compare the preflight record's full hash set against the
    files being packaged. `named` maps each record hash field to
    the caller-provided file for it (or None). A provided file
    whose bytes hash differently from the record refuses the
    package; a recorded hash with no file provided is reported
    NOT VERIFIED, loudly. The record's record_sha256 self-hash
    is verified when present, tolerated when absent."""
    if "record_sha256" in record:
        if record["record_sha256"] != record_self_hash(record):
            raise SystemExit(
                "preflight record fails its own record_sha256 "
                "self-hash — the record was altered after the "
                "preflight wrote it; re-run tools/"
                "still_preflight.py and package again")
    else:
        print("preflight record carries no record_sha256 "
              "(pre-build record) — self-hash not verified")
    for field, path in named.items():
        want = record.get(field)
        if path is not None:
            got = hashlib.sha256(
                Path(path).expanduser().read_bytes()).hexdigest()
            if want != got:
                raise SystemExit(
                    f"preflight record does not match this "
                    f"{field[:-7]} ({field} differs) — the "
                    "preflight ran on different data; re-run "
                    "tools/still_preflight.py and package again")
        elif want is not None:
            print(f"preflight hash NOT VERIFIED: {field} — no "
                  "file provided for it in this packaging run")


def check_named_input(path, what):
    """A CLI-named input file: must exist and must not be a symlink."""
    p = Path(path)
    if p.is_symlink():
        raise SystemExit(f"{what} is a symlink ({p}) — refusing to "
                         "package a linked file")
    if not p.is_file():
        raise SystemExit(f"{what} not found: {p}")
    return p


def _probe_audio(path):
    """ffprobe facts about a candidate packaged audio master:
    (format_name, audio codec) of its first audio stream, or
    None when the file cannot be probed as audio at all.
    Fails closed (SystemExit) when ffprobe itself is absent —
    an --audio-master package must not ship on an unverified
    master."""
    try:
        r = subprocess.run(
            ["ffprobe", "-v", "error", "-show_format",
             "-show_streams", "-of", "json", str(path)],
            capture_output=True, text=True)
    except OSError as exc:
        raise SystemExit(
            f"cannot package an audio master: ffprobe is not "
            f"available to verify it ({exc})")
    if r.returncode != 0:
        return None
    try:
        doc = json.loads(r.stdout)
    except ValueError:
        return None
    audio = [s for s in doc.get("streams", [])
             if s.get("codec_type") == "audio"]
    if not audio:
        return None
    return ((doc.get("format") or {}).get("format_name", ""),
            audio[0].get("codec_name", ""))


def prepare_audio_master(src, workdir):
    """Produce the file that ships as gates/audio-master.m4a
    from the caller's master (parity build, 2026-12-07).

    An .m4a source ships byte-identical. Any other source is
    transcoded once to AAC-LC 256k / 48 kHz in an M4A
    container — the encode render_chunks' bake produces from
    the decoded master, so the packaged artifact is the
    workflow's documented contract, not a container lie.
    Either way the result must probe as an M4A-family audio
    file (an .m4a-named WAV refuses here, by probe, not by
    suffix trust). Returns the packaged file's path."""
    src = Path(src)
    if src.suffix.lower() == ".m4a":
        candidate = src
    else:
        candidate = Path(workdir) / "audio-master.m4a"
        r = subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", str(src),
             "-map", "0:a", "-c:a", "aac", "-profile:a",
             "aac_low", "-b:a", "256k", "-ar", "48000",
             str(candidate)],
            capture_output=True, text=True)
        if r.returncode != 0 or not candidate.is_file():
            raise SystemExit(
                f"audio master does not transcode to M4A: "
                f"{src} ({(r.stderr or '').strip()[:200]})")
    probe = _probe_audio(candidate)
    if probe is None:
        raise SystemExit(
            f"audio master does not probe as an audio file: "
            f"{src} — refusing to package an unverified master")
    fmt, codec = probe
    if not any(tag in fmt for tag in ("m4a", "mp4", "mov")) \
            or codec not in ("aac", "alac"):
        raise SystemExit(
            f"audio master probes as format={fmt!r} "
            f"codec={codec!r}, not an M4A-family audio file — "
            "the packaged name gates/audio-master.m4a must be "
            "true; supply an AAC/ALAC .m4a or a master the "
            "packager can transcode")
    return candidate


def resolve_det_stills(record, record_path, explicit):
    """The determinism key stills a preflight record's
    probes bind, resolved with determinism_check's own
    relocatable chain (parity build, 2026-12-07):
    --stills-dir, the record's stills_dir, a `stills`
    directory beside the record, the recorded dir's
    basename beside the record, the record's stills
    provenance dir (same two shapes). Returns a list of
    (source path, arcname) — or [] when the record binds
    no probes (the pre-era shape: the join's spot-check
    records NOT_APPLICABLE and needs nothing). A record
    WITH probes whose stills cannot be resolved, whose
    key_still is not a plain file name, or whose bytes
    fail the bound key_still_sha256 refuses here: such a
    package would only BLOCK at a governed join."""
    probes = record.get("probes")
    if not isinstance(probes, list) or not probes:
        return []
    record_path = Path(record_path)
    candidates = []
    if explicit:
        candidates.append(Path(explicit).expanduser())
    recorded = record.get("stills_dir")
    if isinstance(recorded, str) and recorded:
        candidates.append(Path(recorded).expanduser())
        candidates.append(record_path.parent / "stills")
        candidates.append(
            record_path.parent / Path(recorded).name)
    provenance = record.get("stills")
    if isinstance(provenance, dict):
        pdir = provenance.get("dir")
        if isinstance(pdir, str) and pdir:
            candidates.append(Path(pdir).expanduser())
            candidates.append(
                record_path.parent / Path(pdir).name)
    candidates.append(record_path.parent / "stills")
    src_dir = next((c for c in candidates if c.is_dir()),
                   None)
    if src_dir is None:
        raise SystemExit(
            "the preflight record binds determinism probes "
            "but no stills directory resolves (looked in: "
            + ", ".join(str(c) for c in candidates)
            + ") — the package would carry no key stills "
            "and a governed join would BLOCK on the "
            "determinism spot-check; pass --stills-dir")
    out = []
    for probe in probes:
        name = probe.get("key_still")
        if not name or Path(name).name != name:
            raise SystemExit(
                f"a determinism probe binds a non-basename "
                f"key_still: {name!r} — refusing to package")
        src = src_dir / name
        if src.is_symlink() or not src.is_file():
            raise SystemExit(
                f"determinism key still not found (or a "
                f"symlink): {src} — the package would BLOCK "
                "at the join's spot-check")
        want = probe.get("key_still_sha256")
        if isinstance(want, str) and want:
            got = hashlib.sha256(src.read_bytes()).hexdigest()
            if got != want:
                raise SystemExit(
                    f"determinism key still {src} does not "
                    f"match the SHA-256 the preflight record "
                    f"binds for it — refusing to package an "
                    "altered reference set")
        out.append((src, f"gates/stills/{name}"))
    return out


def derive_package_kind(pkg_ids, pkg_res, plan_ids):
    """The package kind, DERIVED from the plan envelope
    (v2.11, Class A1, item 12). The plan is the full shotlist
    the episode locked; the package is what data.json will
    actually render (its shot ids + segment resolutions):

    - a proper subset of the plan -> SAMPLES (including,
      vacuously, an empty package: it renders nothing and
      can smuggle nothing past the gate);
    - the full plan at full resolution (>= 1920x1080 on
      every segment) -> FULL;
    - anything else -> INCOMPLETE: the full shot count at
      proxy resolution is not "samples" (addendum-sol #5),
      and a package naming shots outside the plan is not
      derivable.

    Degenerate edge: an empty plan with an empty package
    derives SAMPLES (the shipped fix3_packager stub shape —
    nothing is packaged, nothing is hidden); an empty plan
    with a non-empty package is INCOMPLETE, since those
    shots stand outside any plan.

    Until this batch the kind was SELF-DECLARED: the
    --samples flag wrote "samples-package" into the record
    and every downstream consumer trusted the declaration,
    so a full render packaged as "samples" skipped the
    preflight gate at the workflow and at the join."""
    pkg, plan = set(pkg_ids), set(plan_ids)
    if not plan:
        return 'SAMPLES' if not pkg else 'INCOMPLETE'
    if not pkg <= plan:
        return 'INCOMPLETE'
    if pkg < plan:
        return 'SAMPLES'
    if pkg_res and all(w >= 1920 and h >= 1080
                       for (w, h) in pkg_res):
        return 'FULL'
    return 'INCOMPLETE'


def _data_envelope(data):
    """(shot_ids, {(w, h)}) of a project data.json document."""
    ids, res = [], set()
    for seg in data.get('segments', []):
        if isinstance(seg.get('w'), int) \
                and isinstance(seg.get('h'), int):
            res.add((seg['w'], seg['h']))
        for s in seg.get('shots', []):
            shot = s.get('shot') if isinstance(s, dict) else None
            if isinstance(shot, dict) \
                    and isinstance(shot.get('shot_id'), str):
                ids.append(shot['shot_id'])
    return ids, res


def _record_self_hash_ok(record):
    """The preflight record self-hash canon (the same
    encoding the seal verifies): sha256 of the record minus
    its record_sha256 field, canonical JSON + newline."""
    stored = record.get('record_sha256')
    if not isinstance(stored, str):
        return False
    body = {k: v for k, v in record.items()
            if k != 'record_sha256'}
    canon = (json.dumps(body, sort_keys=True, ensure_ascii=False,
                        indent=2, allow_nan=False) + '\n').encode()
    return hashlib.sha256(canon).hexdigest() == stored


def verify_inputs(inputs):
    """--verify-inputs: re-derive a packaged inputs tree's
    gate record (v2.11, Class A1, item 12). The workflow's
    gate step runs this on the extracted package instead of
    testing that a record file merely EXISTS: a preflight
    record must verify its self-hash and bind the packaged
    shotlist, and the package must derive FULL against it; a
    samples record must bind the packaged shotlist and the
    package must re-derive SAMPLES against the plan envelope.
    Returns 0 when the gate record derives, 1 on refusal."""
    inputs = Path(inputs)
    data_p = inputs / 'project' / 'src' / 'data.json'
    try:
        data = json.loads(data_p.read_text())
    except (OSError, ValueError) as exc:
        print(f'inputs verification: cannot read {data_p}: {exc}')
        return 1
    pkg_ids, pkg_res = _data_envelope(data)
    gates = inputs / 'gates'
    sl_p = gates / 'shotlist.json'
    pf_p = gates / 'preflight-record.json'
    sr_p = gates / 'samples-record.json'
    # F1 (2026-12-28): the render workflow passes --manifest
    # inputs/gates/manifest.json whenever gates/shotlist.json
    # is packaged, so a shotlist without its manifest crashed
    # the join after the whole render (FileNotFoundError, KB
    # e28 2026-12-25, e31 2026-12-28). Refuse it here instead.
    if sl_p.is_file() and not (gates / 'manifest.json').is_file():
        print('inputs verification: gates/shotlist.json is '
              'packaged without gates/manifest.json — the '
              'render workflow passes both together — refusing')
        return 1
    if pf_p.is_file():
        try:
            rec = json.loads(pf_p.read_text())
        except ValueError:
            print('inputs verification: the preflight record '
                  'is not readable JSON — refusing')
            return 1
        if not _record_self_hash_ok(rec):
            print('inputs verification: the preflight record '
                  'fails its own record_sha256 self-hash — '
                  'refusing')
            return 1
        # WS4: the WS3 producer shape (check_verdicts) is
        # accepted and validated — count equality over the
        # producer-owned ids, no conflicts — in every render
        # job, not only at the join (verdict 5 A5).
        import sys as _sys
        _sys.path.insert(0, str(Path(__file__).resolve().parent))
        import lean_contract as _lc
        _problems = _lc.producer_verdict_problems(rec)
        if _problems:
            print('inputs verification: the preflight '
                  'record check_verdicts are malformed: '
                  + '; '.join(_problems) + ' — refusing')
            return 1
        if not sl_p.is_file() or rec.get('shotlist_sha256') \
                != hashlib.sha256(sl_p.read_bytes()).hexdigest():
            print('inputs verification: the preflight record '
                  'does not bind the packaged shotlist by '
                  'hash — refusing')
            return 1
        if rec.get('data_sha256') and rec['data_sha256'] \
                != hashlib.sha256(data_p.read_bytes()).hexdigest():
            print('inputs verification: the preflight record '
                  'does not bind the packaged data.json by '
                  'hash — refusing')
            return 1
        plan_ids = [s['shot_id'] for s in
                    json.loads(sl_p.read_text())['shots']]
        kind = derive_package_kind(pkg_ids, pkg_res, plan_ids)
        if kind != 'FULL':
            print('inputs verification: a package gated by a '
                  'preflight record must derive FULL against '
                  'the bound shotlist; it derives ' + kind
                  + ' — refusing')
            return 1
        print('inputs verification: preflight record verified '
              '(self-hash + shotlist binding; package derives '
              'FULL)')
        return 0
    if sr_p.is_file():
        try:
            rec = json.loads(sr_p.read_text())
        except ValueError:
            print('inputs verification: the samples record '
                  'is not readable JSON — refusing')
            return 1
        if rec.get('kind') != 'samples-package':
            print('inputs verification: the samples record '
                  'does not carry the samples-package kind — '
                  'refusing')
            return 1
        if not sl_p.is_file() or rec.get('shotlist_sha256') \
                != hashlib.sha256(sl_p.read_bytes()).hexdigest():
            print('inputs verification: the samples record '
                  'does not bind the packaged shotlist by '
                  'hash — refusing')
            return 1
        # v2.11 Batch 15 (H12): the plan comes from the
        # record's bound id lists (anchored to the
        # packaged manifest where one is packaged), not
        # from the packaged shotlist file alone — a
        # padded shotlist in the package cannot shrink
        # the envelope here either.
        man_p = gates / 'manifest.json'
        if man_p.is_file():
            man_ids = [s['shot_id'] for s in
                       json.loads(man_p.read_text())['shots']]
            if rec.get('plan_shot_ids') and \
                    rec['plan_shot_ids'] != man_ids:
                print('inputs verification: the samples '
                      'record plan ids disagree with the '
                      'packaged manifest — refusing')
                return 1
            plan_ids = man_ids
        elif rec.get('plan_shot_ids'):
            # Batch 16 (Class A): with no manifest
            # packaged, the plan is DERIVED from the
            # hash-bound shotlist — the record's own
            # list is a cross-check, never the source:
            # a padded plan_shot_ids (ids the bound
            # shotlist does not carry) used to shrink
            # the envelope until a full package derived
            # SAMPLES. The honest writer always records
            # exactly the shotlist's ids (or the
            # manifest's, asserted equal at write).
            sl_ids = [s['shot_id'] for s in
                      json.loads(sl_p.read_text())['shots']]
            if rec['plan_shot_ids'] != sl_ids:
                print('inputs verification: the samples '
                      'record plan ids disagree with the '
                      'shotlist it binds by hash — '
                      'refusing')
                return 1
            plan_ids = sl_ids
        else:
            plan_ids = [s['shot_id'] for s in
                        json.loads(sl_p.read_text())['shots']]
        kind = derive_package_kind(pkg_ids, pkg_res, plan_ids)
        if kind != 'SAMPLES':
            print('inputs verification: the package claims '
                  'samples but derives ' + kind + ' against '
                  'the plan envelope — refusing')
            return 1
        print('inputs verification: samples record verified '
              '(shotlist binding; package derives SAMPLES)')
        return 0
    print('inputs verification: the package carries neither '
          'gates/preflight-record.json nor '
          'gates/samples-record.json — refusing')
    return 1


class IncompleteError(Exception):
    """Render-readiness is UNDERIVABLE from the lock (v2.11,
    Class M1, F-41): the lock's dependency closure does not
    resolve, so whether `npm ci` can install the project
    cannot be proven from the lock's own data. Distinct from
    the SystemExit refusals — the project is not proven
    unready; the check could not complete."""


def _resolve_lock_entry(packages, name, parent_path):
    """npm's resolution: the entry for `name` as seen from
    `parent_path` — the nearest node_modules ancestor wins,
    the root install is the fallback."""
    path = parent_path
    while True:
        cand = (f"{path}/node_modules/{name}" if path
                else f"node_modules/{name}")
        if cand in packages:
            return cand
        if not path:
            return None
        path = path.rsplit("/node_modules/", 1)[0] \
            if "/node_modules/" in path else ""


def _lock_closure_missing(packages, root_deps):
    """Walk the dependency closure from the root's declared
    dependencies over the lock's own entries. Returns the
    list of (requirer, name) pairs that resolve to no entry.
    Optional dependencies are exempt (npm legitimately
    omits uninstalled optional entries)."""
    missing = []
    seen = set()
    queue = [("", name) for name in root_deps]
    while queue:
        parent, name = queue.pop()
        entry_path = _resolve_lock_entry(packages, name, parent)
        if entry_path is None:
            missing.append((parent or "<root>", name))
            continue
        if entry_path in seen:
            continue
        seen.add(entry_path)
        entry = packages.get(entry_path) or {}
        optional = set(entry.get("optionalDependencies") or {})
        for dep in (entry.get("dependencies") or {}):
            if dep not in optional:
                queue.append((entry_path, dep))
    return missing


def check_render_ready(pkg_path, lock_path):
    """Fail unless the packaged project can actually render: its
    package.json declares @remotion/cli and the packaged lock's
    install tree provides the `remotion` bin to `npm ci`."""
    try:
        pkg = json.loads(pkg_path.read_text())
    except (OSError, json.JSONDecodeError) as exc:
        raise SystemExit(f"package.json is not readable JSON: {exc}")
    deps = {}
    for key in ("dependencies", "devDependencies"):
        if isinstance(pkg.get(key), dict):
            deps.update(pkg[key])
    if "@remotion/cli" not in deps:
        raise SystemExit(
            "packaged project is not render-ready: its package.json "
            "does not declare @remotion/cli, so `npm ci` produces no "
            "remotion CLI and every render chunk fails (E1 run "
            "45046116526)")
    if lock_path is None:
        raise SystemExit(
            "packaged project is not render-ready: no "
            "package-lock.json to package, so the workflow's "
            "`npm ci` cannot install the project at all")
    try:
        lock = json.loads(lock_path.read_text())
    except (OSError, json.JSONDecodeError) as exc:
        raise SystemExit(f"package-lock.json is not readable JSON: {exc}")
    providers = []
    if isinstance(lock.get("packages"), dict):
        providers = [name for name, entry in lock["packages"].items()
                     if isinstance(entry, dict)
                     and isinstance(entry.get("bin"), dict)
                     and "remotion" in entry["bin"]]
    elif isinstance(lock.get("dependencies"), dict):
        providers = [name for name in lock["dependencies"]
                     if name == "@remotion/cli"]
    if not providers:
        raise SystemExit(
            "packaged project is not render-ready: package-lock.json "
            "installs no package providing the `remotion` bin "
            "(@remotion/cli) — regenerate the lock from the project's "
            "package.json")
    # v2.11 (Class M1, F-41): presence is not readiness. A
    # lock can carry every presence answer (>= 7 entries, a
    # bin provider) while its dependency closure does not
    # resolve — `npm ci` then fails on the render box, after
    # the package shipped. Derive completeness from the
    # lock's own data: walk the closure from the declared
    # dependencies; anything unresolvable makes readiness
    # UNDERIVABLE — INCOMPLETE, not a packaged zip.
    if isinstance(lock.get("packages"), dict):
        missing = _lock_closure_missing(lock["packages"], deps)
        if missing:
            raise IncompleteError(
                "render-readiness cannot be derived: the "
                "lock's dependency closure does not resolve — "
                + ", ".join(f"{name} (required by {parent})"
                            for parent, name in missing)
                + " — regenerate the lock from the project's "
                "package.json")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--project")
    ap.add_argument("--out")
    ap.add_argument("--verify-inputs",
                    help="verify an extracted inputs tree's gate "
                         "record by re-derivation and exit "
                         "(v2.11, Class A1, item 12); takes the "
                         "inputs directory, no packaging")
    ap.add_argument("--shotlist")
    ap.add_argument("--manifest")
    ap.add_argument("--pool", help="asset pool file the preflight "
                    "bound (pool_sha256 is verified against it)")
    ap.add_argument("--cues", help="cue sheet the preflight bound "
                    "(cues_sha256 is verified against it)")
    ap.add_argument("--pack", help="stills-pack pack.json the "
                    "preflight bound (pack_sha256 is verified "
                    "against it)")
    ap.add_argument("--audio-master", help="the episode's audio "
                    "master file: packaged at gates/"
                    "audio-master.m4a, the path the render "
                    "workflow's join passes to render_chunks "
                    "--audio-master so an Actions run assembles "
                    "the final film (parity build, 2026-12-07). "
                    "An .m4a ships byte-identical; any other "
                    "format is transcoded to AAC-LC M4A. Without "
                    "it a full package is segments-only and "
                    "cannot assemble a film.")
    ap.add_argument("--narration-stem", help="narration stem "
                    "for final_gates' small_speaker_check; "
                    "packaged at gates/narration-stem.wav. "
                    "Without stems the advisory is NOT_RUN "
                    "and the full join BLOCKS (round 2).")
    ap.add_argument("--bed-stem", help="music bed stem for "
                    "small_speaker_check; packaged at "
                    "gates/bed-stem.wav")
    ap.add_argument("--stills-dir", help="directory holding "
                    "the preflight record's determinism key "
                    "stills (default: determinism_check's "
                    "relocatable chain — the record's "
                    "stills_dir, else a stills directory "
                    "beside the record). The stills ship at "
                    "gates/stills/ beside the packaged record "
                    "so a governed join on Actions can run "
                    "its spot-check (parity build, "
                    "2026-12-07).")
    ap.add_argument("--preflight-record", help="still-preflight "
                    "record (tools/still_preflight.py); REQUIRED "
                    "when --shotlist is given — a full render may "
                    "only be packaged from data a preflight bound "
                    "(stability build, 2026-11-24)")
    ap.add_argument("--samples", action="store_true",
                    help="package a SAMPLES render (v2.10, D11): "
                         "with --shotlist, no preflight record "
                         "is required — the package carries "
                         "gates/samples-record.json instead. "
                         "Never use for a full render.")
    ap.add_argument("--package-json")
    ap.add_argument("--package-lock", help="package-lock.json to include "
                    "(default: the project's own, when present)")
    ap.add_argument("--plan-frames", help="SEG=N — legacy segment label; N is the frame count final_gates asserts (on the Batch 15 assembly path, the FINAL film's total frames); validated against data.json's segment total, or SEG=auto to derive it")
    ap.add_argument("--last-failed-run", help="failed-run record "
                    "written by rerender_guard.py record (default: "
                    "<shotlist dir>/render-failed-run.json when present)")
    ap.add_argument("--allow-unchanged", action="store_true",
                    help="F4 escape hatch: package a re-render even "
                    "though the failing shots and TOOLCHAIN/ are "
                    "byte-identical to the last failed run (transient "
                    "CI retries only)")
    args = ap.parse_args()
    if args.verify_inputs:
        return verify_inputs(args.verify_inputs)
    if not args.project or not args.out:
        ap.error("--project and --out are required when "
                 "packaging (or pass --verify-inputs INPUTS)")

    # Still-preflight gate (stability build, 2026-11-24; shora
    # #4 item 3): packaging a full render from a shotlist
    # requires the preflight record that binds THAT shotlist's
    # hash. No record, or a record for different data, fails
    # closed before anything is packaged.
    # v2.10 (D11, lab F-PIPE-1): a SAMPLES package is the one
    # designed exception — it packages a proxy shotlist before
    # any stills exist, so no preflight record can exist yet.
    # It declares itself with --samples and carries its own
    # record kind (gates/samples-record.json, written below);
    # the full-render path is unchanged.
    if args.samples and not args.shotlist:
        raise SystemExit(
            "--samples requires --shotlist: a samples package "
            "is a shotlist package without a preflight record "
            "(v2.10, D11)")
    if args.shotlist and not args.manifest:
        # F1 (2026-12-28): see verify_inputs — the workflow
        # always pairs gates/shotlist.json with
        # gates/manifest.json.
        raise SystemExit(
            "packaging with --shotlist requires --manifest: the "
            "render workflow passes gates/manifest.json whenever "
            "gates/shotlist.json is packaged")
    if args.shotlist:
        if not args.preflight_record and not args.samples:
            raise SystemExit(
                "packaging with --shotlist requires "
                "--preflight-record (tools/still_preflight.py): "
                "a full render may only start from data a "
                "still-preflight has validated, laid out, "
                "geometry-checked and packed — refusing to "
                "package unpreflighted data")
        if args.preflight_record:
            rec_path = Path(args.preflight_record).expanduser()
            try:
                record = json.loads(rec_path.read_text())
            except (OSError, ValueError) as exc:
                raise SystemExit(f"preflight record unreadable: {exc}")
            # Full hash set (R4-B / R5-#26): every hash the record
            # carries is compared against the file provided for it —
            # not only the shotlist hash this gate originally checked.
            verify_preflight_hashes(record, {
                "shotlist_sha256": args.shotlist,
                "pool_sha256": args.pool,
                "cues_sha256": args.cues,
                "manifest_sha256": args.manifest,
                "pack_sha256": args.pack,
            })

    # F4 re-render guard (owner 2026-12-28): a re-render after a
    # failed run on the same episode must change a failing shot
    # (shotlist.json + manifest.json record) or the TOOLCHAIN/
    # tree; an identical re-run is refused before packaging.
    if args.shotlist:
        import sys as _gsys
        _gsys.path.insert(0, str(Path(__file__).resolve().parent))
        import rerender_guard
        rec_path = (Path(args.last_failed_run).expanduser()
                    if args.last_failed_run
                    else rerender_guard.default_record_path(args.shotlist))
        if rec_path.is_file():
            manifest = args.manifest or str(
                Path(args.shotlist).expanduser().resolve().parent
                / "manifest.json")
            if not Path(manifest).is_file():
                raise SystemExit(
                    f"failed-run record {rec_path} present but no "
                    "manifest to compare (--manifest) — refusing")
            try:
                rerender_guard.guard(rec_path, args.shotlist, manifest,
                                     args.allow_unchanged)
            except rerender_guard.UnchangedRerender as exc:
                raise SystemExit(str(exc))
        elif args.last_failed_run:
            raise SystemExit(
                f"--last-failed-run {rec_path} does not exist")

    project = Path(args.project).expanduser().resolve()
    data = json.loads((project / "src" / "data.json").read_text())
    needed = {"grain.png"}
    for seg in data["segments"]:
        for s in seg["shots"]:
            if s["shot"].get("asset"):
                needed.add(s["shot"]["asset"]["file"])
            # Parallax layers are loaded by templates via staticFile
            # but named only in props.parallax.layers (E21 red-team:
            # tanker layers were absent from the render zip).
            for layer in ((s["shot"].get("props") or {}).get("parallax") or {}).get("layers") or []:
                if layer.get("file"):
                    needed.add(layer["file"])
            # QuoteCard source-scan chip (S23 amendment 2026-12-30):
            # loaded via staticFile, named only in props.source_chip.
            chip = (s["shot"].get("props") or {}).get("source_chip")
            if isinstance(chip, dict) and chip.get("file"):
                needed.add(chip["file"])
    for g in data.get("goldens", []):
        if g["shot"].get("asset"):
            needed.add(g["shot"]["asset"]["file"])
    # The QuoteCard backdrop bank (stability build, 2026-11-24,
    # hardening (b)): sync_library.py copies assets/quote-backdrops/
    # into public/img, and templates.tsx loads a bare QuoteCard's
    # backdrop by bank file name — no data.json entry names them,
    # so the name-driven set above missed them and E7's QuoteCard
    # chunk 404'd on the runner. Every bank file present in the
    # project's public/img ships; the symlink / containment /
    # allowlist discipline below applies to them unchanged.
    img_dir_pre = project / "public" / "img"
    if img_dir_pre.is_dir():
        for p in sorted(img_dir_pre.iterdir()):
            if p.name.startswith("quote-bg-") \
                    and p.suffix.lower() in (".jpg", ".jpeg", ".png"):
                needed.add(p.name)
    for name in sorted(needed):
        if Path(name).name != name or name in ("", ".", ".."):
            raise SystemExit(
                f"data.json names a non-basename asset: {name!r} — "
                "asset names must be plain file names inside "
                "public/img; refusing to package a traversal path")
    # Segment dimensions are part of the package contract
    # (root-fix build, 2026-11-23): plan.json carries w/h so the
    # render side can verify what it produced, and a segment
    # without declared dimensions is not render-ready — the host
    # used to default it to 960x540 silently.
    for s in data["segments"]:
        if not (isinstance(s.get("w"), int) and isinstance(s.get("h"), int)
                and s["w"] > 0 and s["h"] > 0):
            raise SystemExit(
                f"segment {s.get('id')}: data.json declares no w/h — every "
                f"segment must carry its render dimensions (root-fix build)")
    # v2.11 (Class A1, item 12): a samples package's kind is
    # DERIVED from the plan envelope before anything is
    # packaged — the full shotlist (--shotlist, the plan)
    # against what data.json will actually render. A package
    # of the full plan at full resolution labelled "samples"
    # is a full render evading the preflight gate and refuses
    # here; the full shot count at proxy resolution is
    # INCOMPLETE, not samples (addendum-sol #5). The samples
    # record written below carries the derivation as evidence;
    # downstream re-derives and never trusts the declaration.
    samples_derived = None
    if args.samples:
        try:
            plan_doc = json.loads(Path(args.shotlist).read_text())
            plan_ids = [s['shot_id'] for s in plan_doc['shots']]
        except (OSError, ValueError, KeyError, TypeError) as exc:
            print('INCOMPLETE: the samples kind cannot be '
                  'derived — the plan shotlist at '
                  + str(args.shotlist) + ' cannot be read ('
                  + str(exc) + ') (v2.11, Class A1, item 12)')
            return 3
        pkg_ids, pkg_res = _data_envelope(data)
        # v2.11 Batch 15 (H12): the plan envelope binds
        # the RENDERED plan — the manifest the render
        # pipeline consumes — not only the author-
        # packaged shotlist. When a manifest is bound,
        # its shot ids ARE the plan, and a shotlist that
        # disagrees with it refuses the package (the
        # pad-the-shotlist repro: padding the shotlist
        # alone used to shrink the plan envelope until a
        # full package derived SAMPLES).
        if args.manifest:
            try:
                man_doc = json.loads(
                    Path(args.manifest).read_text())
                man_ids = [s['shot_id']
                           for s in man_doc['shots']]
            except (OSError, ValueError, KeyError,
                    TypeError) as exc:
                print('INCOMPLETE: the samples kind cannot '
                      'be derived — the manifest at '
                      + str(args.manifest) + ' cannot be '
                      'read (' + str(exc) + ')')
                return 3
            if man_ids != plan_ids:
                raise SystemExit(
                    'refusing to package samples: the '
                    'shotlist plan (' + str(len(plan_ids))
                    + ' shots) disagrees with the bound '
                    'manifest plan (' + str(len(man_ids))
                    + ' shots) — the plan envelope binds '
                    'the rendered manifest, not the '
                    'author-packaged shotlist (v2.11 '
                    'Batch 15, H12)')
            plan_ids = man_ids
        samples_derived = derive_package_kind(
            pkg_ids, pkg_res, plan_ids)
        if samples_derived == 'FULL':
            raise SystemExit(
                'refusing to package a full render as '
                '"samples": the package covers the full '
                'shotlist (' + str(len(plan_ids)) + ' shots) '
                'at full resolution — package it on the '
                'preflight path (--preflight-record), not '
                '--samples (v2.11, Class A1, item 12)')
        if samples_derived != 'SAMPLES':
            print('INCOMPLETE: the samples kind cannot be '
                  'derived as SAMPLES — the package derives '
                  + samples_derived + ' against the plan '
                  'envelope (a full shot count at proxy '
                  'resolution is INCOMPLETE, not samples; '
                  'addendum-sol #5) (v2.11, Class A1, item 12)')
            return 3

    plan = {"fps": data.get("fps", 30),
            "segments": [{"id": s["id"], "frames": s["frames"],
                          "w": s["w"], "h": s["h"]}
                         for s in data["segments"]]}
    if args.plan_frames:
        seg_id, _, n = args.plan_frames.partition("=")
        # Phase 2 item 7 (2026-12-26): N is validated against
        # data.json HERE, at packaging — it must equal the sum
        # of every segment's frames (the total final_gates
        # asserts on the assembled film). Run 51768518197
        # packaged --plan-frames SEG=5790 against a 17229-frame
        # data.json and burned 40 min of join before the gate
        # refused it. N may also be given as "auto" (SEG=auto)
        # to derive the total from data.json.
        _total = sum(s["frames"] for s in data["segments"])
        if n.strip().lower() == "auto":
            n_val = _total
        else:
            try:
                n_val = int(n)
            except ValueError:
                raise SystemExit(
                    f"--plan-frames {args.plan_frames!r}: N must "
                    f"be an integer or 'auto'")
        if n_val != _total:
            raise SystemExit(
                f"--plan-frames {args.plan_frames}: {n_val} does "
                f"not equal data.json's total of {_total} frames "
                f"(sum of segment.frames over "
                f"{len(data['segments'])} segment(s)) — "
                f"final_gates asserts the assembled film's total "
                f"and would refuse this plan after the whole "
                f"join; pass SEG={_total} or SEG=auto")
        plan["final_gates"] = {"segment": seg_id, "plan_frames": n_val}

    # The host entry must not carry the silent 960x540 fallback
    # (root-fix build): a packaged index.tsx that defaults a
    # missing segment size would render quarter-resolution and
    # pass frame counts — refuse the package.
    index_tsx = project / "src" / "index.tsx"
    if index_tsx.is_file():
        import re as _re
        if _re.search(r"\?\?\s*(960|540)\b", index_tsx.read_text()):
            raise SystemExit(
                "src/index.tsx carries a silent ?? 960 / ?? 540 segment-size "
                "default — a segment without w/h must fail closed, not "
                "render at a fallback size (root-fix build)")

    pkg = check_named_input(
        Path(args.package_json) if args.package_json
        else project / "package.json", "package.json")
    lock_given = (Path(args.package_lock) if args.package_lock
                  else project / "package-lock.json")
    lock = None
    if lock_given.is_symlink():
        raise SystemExit(f"package-lock.json is a symlink ({lock_given}) "
                         "— refusing to package a linked file")
    if lock_given.is_file():
        lock = lock_given
    try:
        check_render_ready(pkg, lock)
    except IncompleteError as exc:
        print(f"INCOMPLETE: {exc}")
        return 3

    # Audio master (parity build, 2026-12-07): prepared before
    # the zip opens — a transcode lands in a temp dir that must
    # outlive the write. A full (preflight-record) package
    # WITHOUT a master is the segments-only shape that let an
    # Actions run pass its verdict step with no film at all;
    # it stays legal (mechanics runs use it) but is announced
    # loudly, never silently.
    audio_tmp = None
    audio_pkg = None
    audio_src_sha = None
    if args.audio_master:
        audio_src = check_named_input(args.audio_master,
                                      "audio master")
        audio_src_sha = hashlib.sha256(
            audio_src.read_bytes()).hexdigest()
        audio_tmp = tempfile.TemporaryDirectory()
        audio_pkg = prepare_audio_master(audio_src,
                                         audio_tmp.name)
    elif args.preflight_record:
        print("WARNING: packaging a full render WITHOUT "
              "--audio-master — this package is segments-only: "
              "the Actions join will assemble no final film "
              "from it (parity build, 2026-12-07)")

    # Determinism key stills (parity build, 2026-12-07):
    # a record that binds probes must ship its key stills
    # beside the packaged record, or a governed join has
    # nothing to spot-check against and BLOCKS.
    det_stills = []
    if args.preflight_record:
        rec_path = Path(args.preflight_record).expanduser()
        try:
            rec_doc = json.loads(rec_path.read_text())
        except (OSError, ValueError) as exc:
            raise SystemExit(
                f"preflight record unreadable: {exc}")
        det_stills = resolve_det_stills(rec_doc, rec_path,
                                        args.stills_dir)

    out = Path(args.out).expanduser().resolve()
    written = []
    n_files = 0
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        src_root = (project / "src").resolve()
        for p in sorted((project / "src").rglob("*")):
            if p.is_symlink():
                raise SystemExit(
                    f"symlink inside project/src: {p} — refusing to "
                    "package a linked path (its target would enter "
                    "the zip under the link's name)")
            if p.is_file():
                if not p.resolve().is_relative_to(src_root):
                    raise SystemExit(
                        f"project/src file escapes its root: {p}")
                arc = f"project/src/{p.relative_to(project / 'src')}"
                z.write(p, arc)
                written.append(arc)
                n_files += 1
        img_dir = project / "public" / "img"
        img_root = img_dir.resolve()
        for name in sorted(needed):
            p = img_dir / name
            if p.is_symlink():
                raise SystemExit(
                    f"baked image is a symlink: {p} — refusing to "
                    "package a linked file")
            if not p.exists():
                raise SystemExit(f"data.json names a missing baked image: {name}")
            if not p.resolve().is_relative_to(img_root):
                raise SystemExit(f"baked image escapes public/img: {p}")
            arc = f"project/public/img/{name}"
            z.write(p, arc)
            written.append(arc)
            n_files += 1
        z.write(pkg, "project/package.json")
        written.append("project/package.json")
        if lock is not None:
            z.write(lock, "project/package-lock.json")
            written.append("project/package-lock.json")
        if args.shotlist:
            z.write(check_named_input(args.shotlist, "shotlist"),
                    "gates/shotlist.json")
            written.append("gates/shotlist.json")
        if args.manifest:
            z.write(check_named_input(args.manifest, "manifest"),
                    "gates/manifest.json")
            written.append("gates/manifest.json")
        if args.pool:
            z.write(check_named_input(args.pool, "pool"),
                    "gates/pool.json")
            written.append("gates/pool.json")
        if args.preflight_record:
            z.write(check_named_input(args.preflight_record,
                                      "preflight record"),
                    "gates/preflight-record.json")
            written.append("gates/preflight-record.json")
        if audio_pkg is not None:
            z.write(audio_pkg, "gates/audio-master.m4a")
            written.append("gates/audio-master.m4a")
        for _stem, _arc in (
                (args.narration_stem,
                 "gates/narration-stem.wav"),
                (args.bed_stem, "gates/bed-stem.wav")):
            if _stem:
                z.write(check_named_input(_stem, _arc), _arc)
                written.append(_arc)
        for still_src, still_arc in det_stills:
            z.write(still_src, still_arc)
            written.append(still_arc)
        if args.samples:
            def _sha(p):
                return (hashlib.sha256(Path(p).read_bytes())
                        .hexdigest() if p else None)
            samples_rec = {
                "kind": "samples-package",
                "tool": "package_render_inputs.py/2.10 (D11)",
                # v2.11 (Class A1, item 12): the derivation
                # evidence — recorded for the reader, never
                # trusted downstream (the workflow and the
                # join re-derive the kind themselves).
                "derived_kind": samples_derived,
                # v2.11 Batch 15 (H12 + §H F1): the plan
                # and package shot-id lists the derivation
                # ran on, and the packaged data.json's
                # hash — downstream binds the plan from
                # THIS record, not from a handed-in file.
                "plan_shot_ids": plan_ids,
                "pkg_shot_ids": pkg_ids,
                "data_sha256": hashlib.sha256(
                    (project / "src" / "data.json")
                    .read_bytes()).hexdigest(),
                "shotlist_sha256": _sha(args.shotlist),
                "pool_sha256": _sha(args.pool),
                "cues_sha256": _sha(args.cues),
                "manifest_sha256": _sha(args.manifest),
                "pack_sha256": _sha(args.pack),
                "preflight_record": bool(args.preflight_record),
            }
            z.writestr("gates/samples-record.json",
                       json.dumps(samples_rec, indent=1) + "\n")
            written.append("gates/samples-record.json")
        z.writestr("plan.json", json.dumps(plan, indent=1) + "\n")
        written.append("plan.json")
    with zipfile.ZipFile(out) as z:
        actual = z.namelist()
    if sorted(actual) != sorted(written):
        out.unlink()
        raise SystemExit(
            "packaged zip holds entries outside the intended allowlist "
            f"(extra: {sorted(set(actual) - set(written))}, missing: "
            f"{sorted(set(written) - set(actual))}) — zip removed")
    if audio_tmp is not None:
        audio_pkg_sha = hashlib.sha256(
            audio_pkg.read_bytes()).hexdigest()
        audio_tmp.cleanup()
        print(f"audio master packaged at gates/audio-master.m4a "
              f"(source sha256 {audio_src_sha}, packaged sha256 "
              f"{audio_pkg_sha})")
    if det_stills:
        print(f"determinism key stills packaged: "
              f"{len(det_stills)} -> gates/stills/ (beside "
              "the preflight record, where determinism_check "
              "resolves them)")
    # F1 (2026-12-28): self-verify before the zip is handed
    # out. The render workflow's plan job runs exactly this
    # check (--verify-inputs on the extracted package) and
    # refuses; running it here moves that refusal from an
    # upload + dispatch to second 0 (KB e29-e32 plan refusals
    # on a FAIL/INCOMPLETE preflight verdict).
    # A package with no gate record (no --shotlist: a local
    # mechanics package) is never accepted by the workflow's
    # plan job; it is still packaged for local use, but
    # announced loudly instead of refused.
    with tempfile.TemporaryDirectory() as _vt:
        with zipfile.ZipFile(out) as z:
            z.extractall(_vt)
        _vrc = verify_inputs(_vt)
    if _vrc != 0 and args.shotlist:
        out.unlink()
        raise SystemExit(
            "package self-verification failed (the render "
            "workflow's --verify-inputs would refuse this "
            "package) — zip removed")
    if _vrc != 0:
        print("WARNING: this package carries no gate record "
              "(no --shotlist); the render workflow's plan job "
              "will refuse it — local mechanics use only")
    digest = hashlib.sha256(out.read_bytes()).hexdigest()
    print(f"packaged {n_files} project files + plan.json "
          f"({', '.join(s['id'] for s in plan['segments'])}) -> {out} "
          f"({out.stat().st_size / 1e6:.1f} MB)")
    print(f"sha256: {digest} (pass as the render workflow's "
          "inputs_sha256 dispatch input)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
