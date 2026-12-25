#!/usr/bin/env python3
"""build_samples — the toolchain sample builder (programme
items (e)+(m), 2026-12-05): one sample path, atomic when
built, its windows from the one implementation.

Replaces the per-episode sample builders (E12's
build_samples_e12.py, E14's build_samples_e14.py — runtime
copies, re-authored per episode, outside every test). The
defects this build closes, each measured on E14:

- the window plan was a hand-typed frame table in the
  episode copy, and the seal's first refusal of it cost a
  re-cut (7 D12 violations). Here the windows come from
  sample_windows.compute_windows — the same module the
  seal recomputes from — never from a plan constant.
- the episode copy reused per-window videos by FILE
  EXISTENCE (`if not vid.exists()`): the EndCard rebuild
  came out byte-identical to the sealed file because a
  stale sample-end-video.mp4 was silently reused (AGENTS.md
  lesson, 2026-12-04). Here every build runs in a fresh
  run-scoped directory — no file from a previous build
  exists inside it — and every input is bound by SHA-256
  into the completion manifest, so a stale input is a
  different, visible identity, never a silent reuse.
- the outputs were written in place: an interrupted build
  could leave a partial samples file indistinguishable
  from a good one. Here nothing is consumable until the
  whole set — samples file, excerpt map, completion
  manifest — is verified and promoted; the manifest is
  promoted LAST, and consumers (the seal, the review) read
  the set only through it.
- the first E14 cut carried the narration only and the
  owner caught the missing music by ear. The mix is a
  required, hash-bound input, and the builder MEASURES
  that it is the full mix: the bed must be audible in the
  narration-inactive windows, or the build refuses.

The mix itself (the episode's mastered full mix) and the
window renders are inputs, produced by the audio build and
the render route; this builder owns the windows, the
assembly, the verification and the publication of the set.
Window videos are either supplied (each probed against its
window — a video of the wrong length is refused) or
rendered fresh into the run directory from the episode
project (--project, the frozen pilot layout E14 used).

Exit vocabulary (check_runner): 0 OK, 1 FAIL/refusal,
3 INCOMPLETE.
"""

import argparse
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

import sample_windows as W

EXIT_OK = 0
EXIT_FAIL = 1
EXIT_INCOMPLETE = 3

SR = 48000
# The encode recipe the sealed E14 cut used; recorded in the
# manifest and part of the build identity, so a recipe change
# is a new identity, never a silent drift.
ENCODE = {'width': W.SAMPLE_WIDTH, 'height': W.SAMPLE_HEIGHT,
          'fps': W.SAMPLE_FPS, 'video_codec': 'libx264',
          'crf': 20, 'preset': 'medium', 'audio_codec': 'aac',
          'audio_bitrate': '160k'}
# The full-mix measurement floor: pooled mix level over the
# narration-inactive 50 ms windows. The approved mix carries
# its bed 21.0 dB under the narration's active level (owner
# order 2026-12-24, deliverable-spec music.approved_gap_rel_db;
# speech near -25 dBFS, bed near -46 dBFS); a narration-only
# file measures digital silence there. -55 dBFS sits between
# the two with margin on both sides.
BED_FLOOR_DBFS = -55.0
NARRATION_ACTIVE_DBFS = -50.0
# The delivered-file fidelity tolerance the E14 build
# verified to (decoded vs master slices, per window).
RMS_TOLERANCE_DB = 0.25


class BuildError(Exception):
    """A named refusal: the build stops, nothing is
    promoted, the message is the record."""


def _run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True,
                       stdin=subprocess.DEVNULL, **kw)
    if r.returncode != 0:
        tail = (r.stderr or '').strip().splitlines()[-3:]
        raise BuildError(
            'command failed (' + ' '.join(str(c) for c in cmd[:4])
            + '...): ' + ' | '.join(tail))
    return r


def _decode_f32(path):
    r = subprocess.run(
        ['ffmpeg', '-y', '-v', 'error', '-i', str(path),
         '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
        capture_output=True, stdin=subprocess.DEVNULL)
    if r.returncode != 0:
        raise BuildError('cannot decode audio from ' + str(path))
    return np.frombuffer(r.stdout, dtype=np.float32) \
        .astype(np.float64)


def _write_wav(path, x):
    raw = (np.clip(x, -1.0, 1.0) * 32767).astype(np.int16) \
        .tobytes()
    r = subprocess.run(
        ['ffmpeg', '-y', '-v', 'error', '-f', 's16le',
         '-ar', str(SR), '-ac', '1', '-i', '-',
         '-c:a', 'pcm_s16le', str(path)],
        input=raw, capture_output=True)
    if r.returncode != 0:
        raise BuildError('cannot write wav ' + str(path))


def _rms_db(x):
    return 10.0 * math.log10(float(np.mean(x ** 2)) + 1e-12)


def _pooled_db(levels, mask):
    if not mask.any():
        return float('-inf')
    return float(10 * np.log10(
        np.mean(10 ** (levels[mask] / 10.0))))


def measure_bed_level(mix, narration):
    """Pooled mix level (dBFS) over the 50 ms windows where
    the narration is inactive — the full-mix measurement.
    Returns (bed_dbfs, active_dbfs)."""
    hop = int(0.05 * SR)
    n = min(len(mix), len(narration)) // hop
    if n == 0:
        raise BuildError('mix and narration are too short '
                         'to measure')
    def levels(x):
        return np.array([_rms_db(x[i * hop:(i + 1) * hop])
                         for i in range(n)])
    nw, mw = levels(narration), levels(mix)
    active = nw >= NARRATION_ACTIVE_DBFS
    return _pooled_db(mw, ~active), _pooled_db(nw, active)


def _probe_duration(path):
    """ffprobe the format duration of any media file
    (audio included), or None when the probe cannot run."""
    try:
        r = subprocess.run(
            ['ffprobe', '-v', 'error', '-show_entries',
             'format=duration', '-of', 'json', str(path)],
            capture_output=True, text=True, timeout=60)
        return float(json.loads(r.stdout)['format']
                     ['duration'])
    except (OSError, ValueError, KeyError,
            subprocess.SubprocessError):
        return None


def _load_cues(path):
    try:
        doc = json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError, ValueError) as exc:
        raise BuildError('cues file is not readable JSON: '
                         + str(exc))
    spans = doc.get('spans') if isinstance(doc, dict) else None
    if not isinstance(spans, list) or not spans:
        raise BuildError('cues file carries no spans list')
    try:
        W.cue_boundaries(spans)
    except ValueError as exc:
        raise BuildError('cues file is malformed: ' + str(exc))
    return doc, spans


def _identity_payload(mix_sha, narration_sha, cues_sha,
                      window_videos, windows):
    return {
        'mix_sha256': mix_sha,
        'narration_sha256': narration_sha,
        'cues_sha256': cues_sha,
        'window_videos': [
            {'label': v['label'], 'sha256': v['sha256']}
            for v in window_videos],
        'windows': windows,
        'encode': ENCODE,
        'toolchain': {
            'sample_windows_sha256': W.module_sha256(),
            'build_samples_sha256': W.sha256_file(
                Path(__file__)),
        },
    }


def _excerpt_map(samples_name, windows, spans, identity,
                shotlist=None):
    lines = [
        '# Samples — excerpt map (generated by build_samples '
        'from the sealed shotlist inputs BEFORE any review)',
        '',
        f'Sample file: {samples_name} = three excerpts '
        '(beginning, middle, end) at '
        f'{W.SAMPLE_WIDTH}x{W.SAMPLE_HEIGHT}, {W.SAMPLE_FPS} '
        'fps, with the episode\'s FULL MIX (narration + music '
        'bed, measured by the builder — a narration-only mix '
        'is refused). Build identity: ' + identity + '. '
        'A timed finding naming content absent from this map '
        'is rejected outright.',
        '']
    shots = []
    if shotlist is not None:
        shots = shotlist.get('shots') or []
    offset = 0.0
    for w in windows:
        t0, t1 = w['start_s'], w['end_s']
        lines.append(
            f"## {w['label']}: sample {offset:.2f}-"
            f"{offset + (t1 - t0):.2f}s = episode "
            f"{t0:.3f}-{t1:.3f}s")
        for s in shots:
            if s.get('start', 0) < t1 and s.get('end', 0) > t0:
                lines.append(
                    f"- {s.get('shot_id') or s.get('id')} "
                    f"({s.get('template')}) episode "
                    f"{s['start']:.2f}-{s['end']:.2f}s")
        for c in spans:
            cs, ce = c['span_start'], c['span_end']
            if cs < t1 - 1e-9 and ce > t0 + 1e-9:
                whole = cs >= t0 - 1e-9 and ce <= t1 + 1e-9
                overlap = min(ce, t1) - max(cs, t0)
                if whole:
                    tag = ''
                elif overlap < 1 / W.SAMPLE_FPS:
                    tag = ' (sub-frame edge touch only)'
                else:
                    tag = ' (partial)'
                lines.append(
                    f"  - cue {c.get('id')} episode "
                    f"{cs:.3f}-{ce:.3f}s{tag}: "
                    f"{c.get('text', '')}")
        lines.append('')
        offset += t1 - t0
    return '\n'.join(lines)


def _render_window_videos(project, windows, run_dir):
    """Render each window fresh from the episode project
    (the frozen pilot layout: src/data.json segments with
    absolute starts, the Remotion CLI in node_modules).
    Fresh into the run directory — no file from a previous
    build can be reused, by construction."""
    pilot = Path(project)
    data_path = pilot / 'src' / 'data.json'
    remotion = pilot / 'node_modules' / '.bin' / 'remotion'
    if not data_path.is_file() or not remotion.exists():
        raise BuildError(
            'project ' + str(project) + ' is not a frozen '
            'pilot (src/data.json + node_modules/.bin/'
            'remotion required)')
    data = json.loads(data_path.read_text(encoding='utf-8'))
    segments = data.get('segments') or []
    out = []
    for w in windows:
        seg = None
        for cand in segments:
            nxt = min((s['start'] for s in segments
                       if s['start'] > cand['start']),
                      default=None)
            seg_end = nxt if nxt is not None else float('inf')
            if cand['start'] <= w['start_s'] < seg_end \
                    and w['end_s'] <= seg_end + 1e-6:
                seg = cand
                break
        if seg is None:
            raise BuildError(
                'window ' + w['label'] + ' ('
                + f"{w['start_s']:.3f}-{w['end_s']:.3f}s) "
                'does not fall inside one project segment')
        f0 = int(round((w['start_s'] - seg['start'])
                       * W.SAMPLE_FPS))
        f1 = int(round((w['end_s'] - seg['start'])
                       * W.SAMPLE_FPS)) - 1
        vid = run_dir / f"window-{w['label']}-video.mp4"
        _run([str(remotion), 'render', seg['id'], str(vid),
              '--frames', f'{f0}-{f1}', '--log', 'error'],
             cwd=str(pilot))
        out.append({'label': w['label'], 'path': vid,
                    'provenance': 'rendered-fresh',
                    'segment': seg['id'], 'frames': [f0, f1]})
    return out


def build(req):
    """Run one sample build. `req` is a dict with keys:
    mix, mix_sha256, narration, narration_sha256, cues,
    out_dir, samples_name, manifest_name, and either
    window_videos ({label: path}) or project (pilot dir);
    optional: duration_s, shotlist, record, keep_scratch.
    Returns the manifest dict. Raises BuildError on any
    refusal — with nothing promoted."""
    mix_p, narr_p, cues_p = (Path(req['mix']),
                             Path(req['narration']),
                             Path(req['cues']))
    out_dir = Path(req['out_dir'])
    samples_name = req.get('samples_name', 'samples.mp4')
    manifest_name = req.get('manifest_name',
                            'samples-manifest.json')
    for label, p, want in (
            ('mix', mix_p, req.get('mix_sha256')),
            ('narration', narr_p, req.get('narration_sha256'))):
        if not p.is_file():
            raise BuildError(f'the {label} file is missing: '
                             + str(p) + ' — samples are cut '
                             'from the episode\'s full mix and '
                             'narration, both hash-bound; '
                             'without them the build refuses')
        got = W.sha256_file(p)
        if want is not None and got != want:
            raise BuildError(
                f'the {label} file\'s SHA-256 is {got}, not '
                f'the declared {want} — a stale or wrong '
                f'{label} is refused, never silently used')
    if not cues_p.is_file():
        raise BuildError('the cues file is missing: '
                         + str(cues_p))
    cues_doc, spans = _load_cues(cues_p)
    cues_sha = W.sha256_file(cues_p)

    probe = W.probe_media(mix_p)
    if probe is not None:
        probed_s = probe['duration_s']
    else:
        # The mix is an audio file: probe_media measures
        # video streams, so fall back to the format
        # duration — the only mix measurement the window
        # calculation needs.
        probed_s = _probe_duration(mix_p)
    if probed_s is None:
        raise BuildError('ffprobe could not measure the mix')
    duration = float(req.get('duration_s') or probed_s)
    windows = W.compute_windows(duration, spans)

    mix = _decode_f32(mix_p)
    narration = _decode_f32(narr_p)
    bed_db, _active_db = measure_bed_level(mix, narration)
    if not bed_db > BED_FLOOR_DBFS:
        raise BuildError(
            f'the mix measures {bed_db:.2f} dBFS of bed '
            f'under narration-inactive windows (floor '
            f'{BED_FLOOR_DBFS:.0f}) — this is a '
            'narration-only file, not the episode\'s full '
            'mix; samples carry the full mix (owner rule, '
            '2026-12-04)')

    out_dir.mkdir(parents=True, exist_ok=True)
    supplied = req.get('window_videos') or {}
    need = sum(p.stat().st_size for p in
               [mix_p, narr_p, cues_p]
               + [Path(v) for v in supplied.values()])
    free = shutil.disk_usage(out_dir).free
    if free < 6 * need + 512 * 1024 * 1024:
        raise BuildError(
            f'free space on {out_dir} is {free} bytes; the '
            f'build needs at least {6 * need + 512 * 1024 * 1024} '
            '(inputs x6 + headroom) — refusing before any '
            'partial output exists (the 15 GB scratch death '
            'class, synthesis §2e rider)')

    run_dir = Path(tempfile.mkdtemp(
        prefix='.samples-build-', dir=str(out_dir)))
    keep = bool(req.get('keep_scratch'))
    try:
        # --- window videos (fresh renders or bound copies)
        videos = []
        if req.get('project'):
            videos = _render_window_videos(
                req['project'], windows, run_dir)
        else:
            for w in windows:
                src = supplied.get(w['label'])
                if src is None:
                    raise BuildError(
                        'no window video supplied for '
                        + w['label'] + ' and no --project '
                        'to render it')
                src = Path(src)
                if not src.is_file():
                    raise BuildError('window video missing: '
                                     + str(src))
                dst = run_dir / f"window-{w['label']}-video.mp4"
                shutil.copyfile(src, dst)
                videos.append({'label': w['label'], 'path': dst,
                               'provenance': 'supplied'})
        for v, w in zip(videos, windows):
            vp = W.probe_media(v['path'])
            if vp is None:
                raise BuildError('ffprobe could not measure '
                                 'the ' + w['label']
                                 + ' window video')
            want_s = w['end_s'] - w['start_s']
            if abs(vp['duration_s'] - want_s) > W.TOLERANCE_S:
                raise BuildError(
                    f"the {w['label']} window video measures "
                    f"{vp['duration_s']:.3f}s but its window "
                    f"is {want_s:.3f}s — a stale or wrong "
                    'window render is refused')
            v['sha256'] = W.sha256_file(v['path'])
            v['probe'] = vp

        # --- audio: the mix sliced at the windows, one file
        slices = []
        for w in windows:
            a = int(round(w['start_s'] * SR))
            b = int(round(w['end_s'] * SR))
            slices.append(mix[a:b])
        samples_audio = run_dir / 'samples-audio.wav'
        _write_wav(samples_audio, np.concatenate(slices))

        # --- video: concat (stream copy), then the one mux
        concat = run_dir / 'vconcat.txt'
        concat.write_text(
            ''.join(f"file '{v['path']}'\n" for v in videos),
            encoding='utf-8')
        samples_video = run_dir / 'samples-video.mp4'
        _run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat',
              '-safe', '0', '-i', str(concat), '-c', 'copy',
              str(samples_video)])
        samples_tmp = run_dir / samples_name
        _run(['ffmpeg', '-y', '-v', 'error', '-i',
              str(samples_video), '-i', str(samples_audio),
              '-map', '0:v:0', '-map', '1:a:0',
              '-vf', f"scale={ENCODE['width']}:{ENCODE['height']}",
              '-c:v', ENCODE['video_codec'],
              '-crf', str(ENCODE['crf']),
              '-preset', ENCODE['preset'],
              '-c:a', ENCODE['audio_codec'],
              '-b:a', ENCODE['audio_bitrate'],
              '-movflags', '+faststart', str(samples_tmp)])

        # --- verify the built file before anything promotes
        sp = W.probe_media(samples_tmp)
        if sp is None:
            raise BuildError('ffprobe could not measure the '
                             'built samples file')
        total_s = sum(w['end_s'] - w['start_s']
                      for w in windows)
        problems = []
        if (sp['width'], sp['height']) != (ENCODE['width'],
                                           ENCODE['height']):
            problems.append(
                f"samples measure {sp['width']}x{sp['height']}")
        if abs(sp['fps'] - ENCODE['fps']) > 0.01:
            problems.append(f"samples measure {sp['fps']:.2f} "
                            'fps')
        if abs(sp['duration_s'] - total_s) > 1.5:
            problems.append(
                f"samples measure {sp['duration_s']:.2f}s, "
                f'not the three windows ({total_s:.2f}s)')
        decoded = _decode_f32(samples_tmp)
        rms_rows = []
        pos = 0
        for sl, w in zip(slices, windows):
            n = len(sl)
            seg = decoded[pos:pos + n]
            if len(seg) < n * 0.99:
                problems.append('decoded samples audio is '
                                'short in the ' + w['label']
                                + ' window')
                break
            m_rms, d_rms = _rms_db(sl), _rms_db(seg)
            rms_rows.append({
                'window': w['label'],
                'master_rms_db': round(m_rms, 2),
                'decoded_rms_db': round(d_rms, 2)})
            if abs(m_rms - d_rms) > RMS_TOLERANCE_DB:
                problems.append(
                    f"the {w['label']} window's decoded RMS "
                    f'{d_rms:.2f} dB disagrees with the mix '
                    f'slice ({m_rms:.2f} dB)')
            pos += n
        if problems:
            raise BuildError('the built samples file failed '
                             'verification: '
                             + '; '.join(problems))

        # --- manifest + excerpt map (the published set)
        identity = W.input_identity(_identity_payload(
            W.sha256_file(mix_p), W.sha256_file(narr_p),
            cues_sha,
            [{'label': v['label'], 'sha256': v['sha256']}
             for v in videos], windows))
        shotlist = None
        if req.get('shotlist'):
            shotlist = json.loads(Path(
                req['shotlist']).read_text(encoding='utf-8'))
        map_text = _excerpt_map(samples_name, windows, spans,
                                identity, shotlist)
        map_tmp = run_dir / 'excerpt-map.md'
        map_tmp.write_text(map_text, encoding='utf-8')
        samples_sha = W.sha256_file(samples_tmp)
        manifest = {
            'schema': W.MANIFEST_SCHEMA,
            'builder': 'build_samples.py',
            'input_identity': identity,
            'episode_duration_s': duration,
            'inputs': {
                'mix': {'file': mix_p.name,
                        'sha256': W.sha256_file(mix_p)},
                'narration': {
                    'file': narr_p.name,
                    'sha256': W.sha256_file(narr_p)},
                'cues': {'file': cues_p.name,
                         'sha256': cues_sha,
                         'spans': spans},
                'window_videos': [
                    {'label': v['label'],
                     'sha256': v['sha256'],
                     'provenance': v['provenance']}
                    for v in videos],
            },
            'full_mix_measurement': {
                'bed_dbfs_over_narration_inactive':
                    round(bed_db, 2),
                'floor_dbfs': BED_FLOOR_DBFS},
            'windows': windows,
            'encode': ENCODE,
            'outputs': {
                'samples': {
                    'file': samples_name, 'sha256': samples_sha,
                    'size_bytes': samples_tmp.stat().st_size,
                    'probe': {
                        'width': sp['width'],
                        'height': sp['height'],
                        'fps': round(sp['fps'], 3),
                        'frames': sp['frames'],
                        'duration_s': round(
                            sp['duration_s'], 3)}},
                'excerpt_map': {
                    'file': 'excerpt-map.md',
                    'sha256': W.sha256_bytes(
                        map_text.encode('utf-8'))},
            },
            'verification': {
                'window_rms_master_vs_decoded': rms_rows},
        }
        manifest_tmp = run_dir / manifest_name
        manifest_tmp.write_text(
            json.dumps(manifest, indent=1) + '\n',
            encoding='utf-8')

        # --- promote: assets first, the manifest LAST (the
        # manifest is the consumable token — a consumer that
        # can read it can read a complete, verified set).
        os.replace(map_tmp, out_dir / 'excerpt-map.md')
        os.replace(samples_tmp, out_dir / samples_name)
        os.replace(manifest_tmp, out_dir / manifest_name)

        if req.get('record'):
            _write_deliverable_block(
                Path(req['record']), manifest, manifest_name)
        return manifest
    finally:
        if not keep:
            shutil.rmtree(run_dir, ignore_errors=True)


def _write_deliverable_block(record_path, manifest,
                             manifest_name):
    """Generate the scene-sample record's D12 deliverable
    block FROM the completion manifest — the record declares
    what the manifest measured, never a hand copy."""
    try:
        doc = json.loads(record_path.read_text(
            encoding='utf-8'))
    except (OSError, ValueError) as exc:
        raise BuildError('the scene-sample record is not '
                         'readable: ' + str(exc))
    out = manifest['outputs']['samples']
    probe = out['probe']
    doc['deliverable'] = {
        'file': out['file'],
        'sha256': out['sha256'],
        'resolution': f"{probe['width']}x{probe['height']}",
        'fps': int(round(probe['fps'])),
        'frames': probe['frames'],
        'duration_s': probe['duration_s'],
        'episode_duration_s': manifest['episode_duration_s'],
        'excerpts': [
            {'label': w['label'], 'start_s': w['start_s'],
             'end_s': w['end_s']}
            for w in manifest['windows']],
        'completion_manifest': {
            'file': manifest_name,
            'sha256': W.sha256_file(
                Path(record_path).parent / manifest_name)
            if (Path(record_path).parent
                    / manifest_name).is_file()
            else None},
    }
    if doc['deliverable']['completion_manifest']['sha256'] \
            is None:
        raise BuildError(
            'the completion manifest is not beside the '
            'record — promote the published set into the '
            'packet first, then write the block')
    tmp = record_path.with_suffix('.tmp')
    tmp.write_text(json.dumps(doc, indent=1) + '\n',
                   encoding='utf-8')
    os.replace(tmp, record_path)


def verify_published(out_dir, manifest_name=
                     'samples-manifest.json', live=None):
    """Verify a published sample set through its manifest.
    Returns a list of error strings (empty = the set
    stands). With `live` (a dict of current input paths:
    mix, narration, cues, window_videos), the input identity
    is recomputed from the live inputs and a set built from
    different inputs is refused as stale — the consumption
    half of the identity rule."""
    out_dir = Path(out_dir)
    errors = []
    mpath = out_dir / manifest_name
    if not mpath.is_file():
        return ['no completion manifest at ' + str(mpath)
                + ' — an unpublished or interrupted build '
                'leaves nothing consumable']
    try:
        manifest = json.loads(mpath.read_text(
            encoding='utf-8'))
    except ValueError:
        return ['the completion manifest is not readable '
                'JSON']
    if manifest.get('schema') != W.MANIFEST_SCHEMA:
        errors.append('the completion manifest carries an '
                      'unknown schema')
    samples = out_dir / manifest['outputs']['samples']['file']
    if not samples.is_file():
        errors.append('the samples file the manifest names '
                      'is missing')
    elif W.sha256_file(samples) != \
            manifest['outputs']['samples']['sha256']:
        errors.append('the samples file\'s SHA-256 does not '
                      'match the manifest — the set was '
                      'altered after publication')
    emap = out_dir / manifest['outputs']['excerpt_map']['file']
    if not emap.is_file() or W.sha256_file(emap) != \
            manifest['outputs']['excerpt_map']['sha256']:
        errors.append('the excerpt map does not match the '
                      'manifest')
    errs = W.validate_windows(
        manifest.get('windows'),
        manifest.get('episode_duration_s', 0),
        spans=(manifest.get('inputs', {}).get('cues') or {})
        .get('spans'))
    errors.extend('manifest windows: ' + e for e in errs)
    if live:
        try:
            _doc, spans = _load_cues(live['cues'])
            windows = W.compute_windows(
                manifest['episode_duration_s'], spans)
            videos = []
            for label in W.LABELS:
                p = Path(live['window_videos'][label])
                videos.append({'label': label,
                               'sha256': W.sha256_file(p)})
            identity = W.input_identity(_identity_payload(
                W.sha256_file(live['mix']),
                W.sha256_file(live['narration']),
                W.sha256_file(live['cues']), videos, windows))
            if identity != manifest['input_identity']:
                errors.append(
                    'the published set\'s input identity '
                    'does not recompute from the live '
                    'inputs — the set is STALE (an input '
                    'changed after the build) and is '
                    'refused at consumption')
        except (BuildError, KeyError, OSError) as exc:
            errors.append('live-input verification could '
                          'not run: ' + str(exc))
    return errors


def main(argv=None):
    ap = argparse.ArgumentParser(
        description='Build or verify the D12 sample set '
                    '(one path, atomic, full mix).')
    sub = ap.add_subparsers(dest='cmd', required=True)
    b = sub.add_parser('build')
    b.add_argument('--mix', required=True)
    b.add_argument('--mix-sha256')
    b.add_argument('--narration', required=True)
    b.add_argument('--narration-sha256')
    b.add_argument('--cues', required=True)
    b.add_argument('--out-dir', required=True)
    b.add_argument('--samples-name', default='samples.mp4')
    b.add_argument('--manifest-name',
                   default='samples-manifest.json')
    b.add_argument('--window-video', action='append',
                   default=[], metavar='LABEL=PATH')
    b.add_argument('--project')
    b.add_argument('--duration', type=float)
    b.add_argument('--shotlist')
    b.add_argument('--record')
    b.add_argument('--keep-scratch', action='store_true')
    v = sub.add_parser('verify')
    v.add_argument('--out-dir', required=True)
    v.add_argument('--manifest-name',
                   default='samples-manifest.json')
    a = ap.parse_args(argv)
    if a.cmd == 'build':
        req = {'mix': a.mix, 'mix_sha256': a.mix_sha256,
               'narration': a.narration,
               'narration_sha256': a.narration_sha256,
               'cues': a.cues, 'out_dir': a.out_dir,
               'samples_name': a.samples_name,
               'manifest_name': a.manifest_name,
               'project': a.project,
               'duration_s': a.duration,
               'shotlist': a.shotlist, 'record': a.record,
               'keep_scratch': a.keep_scratch,
               'window_videos': {}}
        for item in a.window_video:
            label, _, path = item.partition('=')
            req['window_videos'][label] = path
        try:
            manifest = build(req)
        except BuildError as exc:
            print('build_samples: REFUSED: ' + str(exc),
                  file=sys.stderr)
            return EXIT_FAIL
        except ValueError as exc:
            print('build_samples: INCOMPLETE: ' + str(exc),
                  file=sys.stderr)
            return EXIT_INCOMPLETE
        print(json.dumps(
            {'samples': manifest['outputs']['samples'],
             'input_identity': manifest['input_identity']},
            indent=1))
        return EXIT_OK
    errors = verify_published(a.out_dir, a.manifest_name)
    if errors:
        for e in errors:
            print('build_samples verify: ' + e,
                  file=sys.stderr)
        return EXIT_FAIL
    print('build_samples verify: the published set stands')
    return EXIT_OK


if __name__ == '__main__':
    sys.exit(main())
