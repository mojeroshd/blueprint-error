#!/usr/bin/env python3
"""Live probe: does Gemini TTS honour the locked seed/temperature?

Owner order 2027-01-01 (E11 Pass 2 voice shift at 01:43 with the seed
locked). Sends the SAME short text N times (default 2) with the episode's
exact model/voice/style/seed/temperature from its voice spec.json, then a
control run with seed+1, and reports:

  BYTE_IDENTICAL        every same-seed take has the same sha256
  ACOUSTIC_MATCH        hashes differ, but pitch/centroid/loudness of each
                        take sit inside the seam tolerances of take 1
  SEED_NOT_HONOURED     same-seed takes differ beyond the seam tolerances
                        -- the seed is no continuity guarantee; use the
                        structural fix (see DECISIONS 2027-01-01)

The control tells us whether the seed changes anything at all. The key is
read from GEMINI_API_KEY and never printed. Costs N+1 short TTS requests.

Usage:
  tts_seed_probe.py --spec build/voice/spec.json [--runs 2]
                    [--text "..."] [--record tts-seed-probe.json]
"""
import argparse
import hashlib
import io
import json
import os
import sys
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audioflow import providers  # noqa: E402
import voice_hygiene as vh  # noqa: E402

DEFAULT_TEXT = ("In the spring of that year, the engineers signed off on "
                "a design that nobody had tested at full load. The "
                "numbers looked fine on paper. They were not fine.")


def features(raw):
    x, rate = vh._mono_array(raw)
    dur = len(x) / rate
    f = vh._window_features(x, rate, 0.0, dur)
    f['duration_s'] = round(dur, 3)
    return f


def compare(ref, f):
    return {'loudness_db': round(abs(f['loudness_dbfs']
                                     - ref['loudness_dbfs']), 3),
            'pitch_pct': round(vh._pct(ref['pitch_hz'], f['pitch_hz']), 3),
            'centroid_pct': round(vh._pct(ref['centroid_hz'],
                                          f['centroid_hz']), 3)}


def within(d):
    return (d['loudness_db'] <= vh.SEAM_MAX_LOUDNESS_DB
            and d['pitch_pct'] <= vh.SEAM_MAX_PITCH_PCT
            and d['centroid_pct'] <= vh.SEAM_MAX_CENTROID_PCT)


def run(spec, text, runs, key, send=providers.request):
    part = (spec.get('parts') or [{}])[0]
    cfg = {'provider': 'gemini_interactions_tts', 'model': spec['model'],
           'voice': spec['voice'], 'api_key_env': 'GEMINI_API_KEY',
           'max_characters_per_request': max(len(text), 1000),
           'style': part.get('style') or spec.get('style') or ''}
    for k in ('seed', 'temperature'):
        if k in spec:
            cfg[k] = spec[k]
    if not isinstance(cfg.get('seed'), int):
        raise SystemExit('spec carries no integer seed; nothing to probe')
    if not cfg['style']:
        cfg.pop('style')
    takes = []
    for i in range(runs):
        raw = providers.gemini_tts(text, cfg, key, send)
        takes.append({'run': i + 1, 'seed': cfg['seed'],
                      'sha256': hashlib.sha256(raw).hexdigest(),
                      **features(raw)})
    ctl_raw = providers.gemini_tts(text, dict(cfg, seed=cfg['seed'] + 1),
                                   key, send)
    control = {'seed': cfg['seed'] + 1,
               'sha256': hashlib.sha256(ctl_raw).hexdigest(),
               **features(ctl_raw)}
    ref = takes[0]
    deltas = [compare(ref, t) for t in takes[1:]]
    if len({t['sha256'] for t in takes}) == 1:
        verdict = 'BYTE_IDENTICAL'
    elif all(within(d) for d in deltas):
        verdict = 'ACOUSTIC_MATCH'
    else:
        verdict = 'SEED_NOT_HONOURED'
    return {'schema': 'tts-seed-probe.v1', 'verdict': verdict,
            'model': cfg['model'], 'voice': cfg['voice'],
            'seed': cfg['seed'], 'temperature': cfg.get('temperature'),
            'takes': takes, 'same_seed_deltas': deltas,
            'control': control,
            'control_delta': compare(ref, control),
            'control_byte_identical': control['sha256'] == ref['sha256'],
            'tolerances': {'loudness_db': vh.SEAM_MAX_LOUDNESS_DB,
                           'pitch_pct': vh.SEAM_MAX_PITCH_PCT,
                           'centroid_pct': vh.SEAM_MAX_CENTROID_PCT}}


def main(argv=None):
    ap = argparse.ArgumentParser(prog='tts_seed_probe')
    ap.add_argument('--spec', required=True)
    ap.add_argument('--runs', type=int, default=2)
    ap.add_argument('--text', default=DEFAULT_TEXT)
    ap.add_argument('--record')
    a = ap.parse_args(argv)
    key = os.environ.get('GEMINI_API_KEY', '').strip()
    if not key:
        print('GEMINI_API_KEY is not set')
        return 2
    spec = json.loads(Path(a.spec).read_text(encoding='utf-8'))
    try:
        rec = run(spec, a.text, max(2, a.runs), key)
    except (providers.Blocked, vh.HygieneError) as exc:
        print('PROBE COULD NOT RUN: ' + str(exc))
        return 2
    text = json.dumps(rec, indent=1) + '\n'
    if a.record:
        Path(a.record).write_text(text, encoding='utf-8')
    print(text, end='')
    print('tts seed probe: ' + rec['verdict'])
    return 0 if rec['verdict'] != 'SEED_NOT_HONOURED' else 1


if __name__ == '__main__':
    raise SystemExit(main())
