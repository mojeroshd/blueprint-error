"""Post-TTS hygiene for one narration part (Phase 2 section 5).

Three mechanical defects a Gemini TTS take can carry that the
listening check has had to catch by ear:

1. LEADING PROMPT LEAK — the provider speaks some of its
   instruction (the style line, a stray preamble) before the
   first scripted word. Detected with the ASR words the voice
   stage already acquires (groq_whisper, docs/RULES.md K07):
   the locked part text and the heard words are folded by the
   ONE comparison normaliser (audioflow.spoken.compare_tokens)
   and the first LEAK_ANCHOR_TOKENS scripted tokens are found
   in the heard stream. Every heard word before that anchor is
   leaked speech; the audio is trimmed to just before the
   anchor word (never earlier than the end of the last leaked
   word) with a short fade-in. No anchor found = the take
   cannot be bound to its script: nothing is trimmed and the
   record says NO_ANCHOR (the alignment stage then refuses
   the take on its own terms).
2. TRAILING DC / CLIPPING BURST — a take that ends on an
   offset or full-scale burst. Detected when |mean| of the
   final DC_WINDOW_S (0.5 s) exceeds DC_THRESHOLD (0.05 of
   full scale) or that window carries a clipped run; the
   burst is located window by window from the end (10 ms
   windows, bad = |mean| > DC_THRESHOLD or >= 10% clipped
   samples) and cut at its onset with a short fade-out.
3. PART 1 vs PART 2 SPEAKING-RATE PARITY — the two-part
   narration (docs/RULES.md K06) must sound like one read.
   Rate = heard tokens per minute of speech span (first word
   start to last word end), tokens folded by the same
   normaliser so digit/word forms count alike; parity holds
   when |WPM2 - WPM1| / WPM1 <= WPM_TOLERANCE (0.10, ±10%).
   ADVISORY by repo convention (docs/RULES.md C03: a new
   check is advisory by default and blocks only if made core
   evidence of a release gate): it is reported and recorded,
   never blocks; the CLI exits 0 whatever the verdict.

4. NARRATION-STEM DROPOUT (Phase 2B) — a TTS take or a joined
   narration stem that goes dead mid-read. `silence
   --narration-stem` runs ffmpeg silencedetect
   (noise=STEM_SILENCE_NOISE_DB, d=STEM_SILENCE_MIN_S) over the
   whole stem and refuses (exit 1) when any silence run that
   touches neither the head nor the tail lasts
   MAX_INTERNAL_SILENCE_S or longer; head and tail silences
   are reported, never refused (the edit trims them). A stem
   ffmpeg cannot decode cannot be judged (exit 2). This is a
   voice-stage hygiene refusal, not a release gate: the six
   release gates are unchanged (docs/RULES.md C03), and
   final_gates' own 5 s film silence check still runs.

The input bytes are never modified in place; `clean` writes a
new WAV and a record binding input and output by SHA-256.

Usage:
  voice_hygiene.py clean --wav P1-main.wav --words P1-words.json \
      --script part1.txt --out P1-main.clean.wav [--record R.json] \
      [--words-out P1-words.clean.json]
  voice_hygiene.py parity --part1-words W1.json --part2-words W2.json \
      [--tolerance 0.10] [--record R.json]
  voice_hygiene.py silence --narration-stem narration.wav \
      [--max-internal-s 2.0] [--record R.json]
  voice_hygiene.py voice-lock --journal tts-journal.jsonl [--record R.json]
  voice_hygiene.py chain --narration-stem joined.wav --out vo.wav \
      [--record R.json]
Words JSON: a list of {"word", "start", "end"} or {"words": [...]}.
"""
import argparse
import array
import hashlib
import io
import json
import sys
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audioflow import spoken  # noqa: E402

SCHEMA = 'timeledger.voice-hygiene.v1'
LEAK_ANCHOR_TOKENS = 3
LEAK_SEARCH_TOKENS = 60
LEAK_PAD_S = 0.08
EDGE_FADE_S = 0.005
DC_WINDOW_S = 0.5
DC_THRESHOLD = 0.05
DC_SCAN_WINDOW_S = 0.01
DC_MAX_SCAN_S = 2.0
DC_CLEAN_RUN = 3
CLIP_LEVEL = 0.999
CLIP_SHARE = 0.10
WPM_TOLERANCE = 0.10
STEM_SILENCE_NOISE_DB = -50.0
STEM_SILENCE_MIN_S = 0.5
MAX_INTERNAL_SILENCE_S = 2.0
EDGE_TOLERANCE_S = 0.05


class HygieneError(ValueError):
    """The input cannot be judged (malformed audio or words)."""


# ---------- audio ----------

def _read(raw):
    try:
        with wave.open(io.BytesIO(raw), 'rb') as w:
            params = (w.getnchannels(), w.getsampwidth(),
                      w.getframerate())
            frames = w.readframes(w.getnframes())
    except (wave.Error, EOFError) as exc:
        raise HygieneError('not a PCM WAV: ' + str(exc))
    if params[1] != 2:
        raise HygieneError('only 16-bit PCM is supported')
    samples = array.array('h')
    samples.frombytes(frames)
    if sys.byteorder == 'big':
        samples.byteswap()
    return params, samples


def _write(params, samples):
    channels, width, rate = params
    out = array.array('h', samples)
    if sys.byteorder == 'big':
        out.byteswap()
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as w:
        w.setnchannels(channels)
        w.setsampwidth(width)
        w.setframerate(rate)
        w.writeframes(out.tobytes())
    return buf.getvalue()


def _fade(samples, channels, rate, head):
    n = len(samples) // channels
    span = min(n, max(1, int(round(EDGE_FADE_S * rate))))
    for f in range(span):
        g = (f + 1) / span
        idx = f if head else n - 1 - f
        for c in range(channels):
            k = idx * channels + c
            samples[k] = int(round(samples[k] * g))


def _mono(samples, channels, start, end):
    """Mono floats in [-1, 1] for frames [start, end)."""
    out = []
    for f in range(start, end):
        base = f * channels
        out.append(sum(samples[base:base + channels])
                   / (channels * 32768.0))
    return out


def _clipped(xs):
    return bool(xs) and sum(
        1 for x in xs if abs(x) >= CLIP_LEVEL) >= CLIP_SHARE * len(xs)


def _bad_window(xs):
    if not xs:
        return False
    return abs(sum(xs) / len(xs)) > DC_THRESHOLD or _clipped(xs)


def trailing_burst(params, samples):
    """Frame index where a trailing DC/clipping burst starts,
    or None when the final DC_WINDOW_S is clean."""
    channels, _width, rate = params
    n = len(samples) // channels
    tail0 = max(0, n - int(round(DC_WINDOW_S * rate)))
    tail = _mono(samples, channels, tail0, n)
    if not tail:
        return None
    win = max(1, int(round(DC_SCAN_WINDOW_S * rate)))
    clipped_tail = any(_clipped(tail[i:i + win])
                       for i in range(0, len(tail), win))
    if abs(sum(tail) / len(tail)) <= DC_THRESHOLD and not clipped_tail:
        return None
    floor = max(0, n - int(round(DC_MAX_SCAN_S * rate)))
    cut = None
    clean_run = 0
    end = n
    while end > floor:
        start = max(floor, end - win)
        if _bad_window(_mono(samples, channels, start, end)):
            cut = start
            clean_run = 0
        else:
            clean_run += 1
            if cut is not None and clean_run >= DC_CLEAN_RUN:
                break
        end = start
    return cut


# ---------- words ----------

def load_words(path_or_obj):
    data = path_or_obj
    if isinstance(path_or_obj, (str, Path)):
        data = json.loads(Path(path_or_obj).read_text(encoding='utf-8'))
    if isinstance(data, dict):
        data = data.get('words')
    if not isinstance(data, list) or not data:
        raise HygieneError('words must be a nonempty list')
    prev = 0.0
    for w in data:
        if not isinstance(w, dict) or not isinstance(w.get('word'), str):
            raise HygieneError('each word needs a string "word"')
        a, b = w.get('start'), w.get('end')
        if not all(isinstance(v, (int, float)) and not isinstance(v, bool)
                   for v in (a, b)) or b < a or a < prev - 1e-6:
            raise HygieneError('word timestamps must be ordered numbers')
        prev = a
    return data


def _heard_tokens(words):
    out = []
    for i, w in enumerate(words):
        for tok in spoken.compare_tokens(w['word']):
            out.append((tok[0], i))
    return out


def find_leading_leak(words, script_text, anchor=LEAK_ANCHOR_TOKENS):
    """{'status': CLEAN|LEAK|NO_ANCHOR, ...}: where the locked
    part's opening tokens start in the heard words."""
    script = [t[0] for t in spoken.compare_tokens(script_text)]
    if not script:
        raise HygieneError('the part script has no words')
    want = script[:anchor]
    heard = _heard_tokens(words)
    limit = min(len(heard), LEAK_SEARCH_TOKENS)
    for j in range(0, limit):
        if [t for t, _ in heard[j:j + len(want)]] == want:
            first = heard[j][1]
            # a leaked word whose tail tokens precede the anchor
            # inside the same ASR word is not separable; the
            # anchor must start a heard word
            if j and heard[j - 1][1] == first:
                continue
            if first == 0:
                return {'status': 'CLEAN', 'anchor_word': 0}
            leak = words[:first]
            trim = max(leak[-1]['end'],
                       words[first]['start'] - LEAK_PAD_S)
            return {'status': 'LEAK', 'anchor_word': first,
                    'leak_words': [w['word'] for w in leak],
                    'leak_text': ' '.join(w['word'].strip() for w in leak),
                    'trim_at_s': round(trim, 4)}
    return {'status': 'NO_ANCHOR', 'expected_opening': want}


def clean(raw, words, script_text):
    """(cleaned WAV bytes, shifted words, record) for one part."""
    params, samples = _read(raw)
    channels, _width, rate = params
    n_in = len(samples) // channels
    words = load_words(words)
    leak = find_leading_leak(words, script_text)
    head = 0
    out_words = [dict(w) for w in words]
    if leak['status'] == 'LEAK':
        head = min(n_in - 1, int(round(leak['trim_at_s'] * rate)))
        shift = head / rate
        out_words = [{**w, 'start': round(w['start'] - shift, 4),
                      'end': round(w['end'] - shift, 4)}
                     for w in words[leak['anchor_word']:]]
        samples = samples[head * channels:]
        _fade(samples, channels, rate, head=True)
    burst = trailing_burst(params, samples)
    tail_cut_s = 0.0
    if burst is not None and burst > 0:
        n_now = len(samples) // channels
        tail_cut_s = (n_now - burst) / rate
        samples = samples[:burst * channels]
        _fade(samples, channels, rate, head=False)
        end_s = burst / rate
        out_words = [w for w in out_words if w['start'] < end_s]
        for w in out_words:
            w['end'] = round(min(w['end'], end_s), 4)
    out = _write(params, samples)
    record = {
        'schema': SCHEMA,
        'input_sha256': hashlib.sha256(raw).hexdigest(),
        'output_sha256': hashlib.sha256(out).hexdigest(),
        'input_duration_s': round(n_in / rate, 4),
        'output_duration_s': round(len(samples) / channels / rate, 4),
        'leading_leak': leak,
        'head_trim_s': round(head / rate, 4),
        'trailing_burst': {
            'detected': burst is not None,
            'rule': f'|mean| > {DC_THRESHOLD} or clipped run in the '
                    f'final {DC_WINDOW_S} s',
            'tail_cut_s': round(tail_cut_s, 4)},
        'changed': head > 0 or tail_cut_s > 0}
    return out, out_words, record


# ---------- speaking-rate parity ----------

def speaking_rate(words):
    """Heard tokens per minute over the speech span."""
    words = load_words(words)
    tokens = sum(len(spoken.compare_tokens(w['word'])) for w in words)
    span = words[-1]['end'] - words[0]['start']
    if span <= 0:
        raise HygieneError('speech span is not positive')
    return {'tokens': tokens, 'span_s': round(span, 4),
            'wpm': tokens / (span / 60.0)}


def rate_parity(part1_words, part2_words, tolerance=WPM_TOLERANCE):
    """ADVISORY Part 1 vs Part 2 speaking-rate parity."""
    r1, r2 = speaking_rate(part1_words), speaking_rate(part2_words)
    dev = (r2['wpm'] - r1['wpm']) / r1['wpm']
    ok = abs(dev) <= tolerance
    return {'schema': SCHEMA + '.rate-parity',
            'part1': {**r1, 'wpm': round(r1['wpm'], 2)},
            'part2': {**r2, 'wpm': round(r2['wpm'], 2)},
            'deviation': round(dev, 4),
            'tolerance': tolerance,
            'verdict': 'PASS' if ok else 'ADVISORY_FAIL',
            'blocking': False,
            'rule': '|WPM2 - WPM1| / WPM1 <= tolerance; advisory '
                    '(docs/RULES.md C03), never blocks'}


# ---------- narration stem silence ----------

def _parse_silencedetect(stderr):
    """[(start, end_or_None)] from ffmpeg silencedetect output."""
    import re
    runs, cur = [], None
    for line in stderr.splitlines():
        m = re.search(r'silence_start:\s*(-?[0-9.]+)', line)
        if m:
            cur = max(0.0, float(m.group(1)))
            continue
        m = re.search(r'silence_end:\s*(-?[0-9.]+)', line)
        if m and cur is not None:
            runs.append((cur, float(m.group(1))))
            cur = None
    if cur is not None:
        runs.append((cur, None))
    return runs


def _stem_duration(path):
    import subprocess
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries',
                        'format=duration', '-of',
                        'default=noprint_wrappers=1:nokey=1', str(path)],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        raise HygieneError('narration stem cannot be probed: '
                           + (r.stderr.strip() or 'no duration'))


def stem_silence(path, max_internal_s=MAX_INTERNAL_SILENCE_S,
                 noise_db=STEM_SILENCE_NOISE_DB,
                 min_s=STEM_SILENCE_MIN_S):
    """silencedetect verdict for a narration stem: FAIL when an
    internal silence run (touching neither edge) lasts
    max_internal_s or longer; head/tail silences are reported."""
    import subprocess
    path = Path(path)
    if not path.is_file():
        raise HygieneError(f'narration stem {path} does not exist')
    duration = _stem_duration(path)
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i',
                        str(path), '-af',
                        f'silencedetect=noise={noise_db}dB:d={min_s}',
                        '-f', 'null', '-'],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise HygieneError('ffmpeg could not decode the narration '
                           'stem: ' + r.stderr.strip()[-400:])
    runs = []
    for start, end in _parse_silencedetect(r.stderr):
        end = duration if end is None else min(end, duration)
        where = ('head' if start <= EDGE_TOLERANCE_S else
                 'tail' if end >= duration - EDGE_TOLERANCE_S else
                 'internal')
        runs.append({'start_s': round(start, 3), 'end_s': round(end, 3),
                     'length_s': round(end - start, 3), 'where': where})
    bad = [x for x in runs if x['where'] == 'internal'
           and x['length_s'] >= max_internal_s]
    return {'schema': SCHEMA + '.stem-silence',
            'stem': str(path),
            'stem_sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
            'duration_s': round(duration, 3),
            'silencedetect': {'noise_db': noise_db, 'min_s': min_s},
            'max_internal_s': max_internal_s,
            'runs': runs, 'dropouts': bad,
            'verdict': 'FAIL' if bad else 'PASS',
            'rule': 'no internal silence run >= max_internal_s '
                    '(TTS dropout); head/tail runs reported only'}


# ---------- CLI ----------

# 5. VOICE LOCK + ONE VO CHAIN (broadcast standard, owner order
# 2026-12-31). The episode's VO is one locked voice session: every
# journal DISPATCH row carries the same voice id, model and style
# (`voice-lock` refuses any difference). The joined VO then passes ONE
# chain, once, over the whole stem — a high-pass, a fixed broadcast
# EQ, one continuous room-tone bed and one loudness target — never a
# per-segment chain or per-part loudness matching (`chain` builds it
# and records it; check_vo_chain refuses anything else).
VO_LOCK_KEYS = ('voice', 'model', 'style', 'seed', 'temperature',
                'session_sha256')
VO_CHAIN_ID = 'vo-chain@1'
VO_HIGHPASS_HZ = 80
VO_EQ = ((200, 1.0, -2.0), (3000, 1.2, 2.0))   # (Hz, width q, gain dB)
VO_ROOM_TONE_DBFS = -62.0
VO_LOUDNESS_LUFS = -16.0
VO_TRUE_PEAK_DB = -1.5


def journal_voice_lock(rows):
    """{verdict, lock, problems} over tts-journal rows: every DISPATCH
    row shares one voice/model/style."""
    seen = {}
    problems = []
    for r in rows or []:
        if not isinstance(r, dict) or r.get('status') != 'DISPATCH':
            continue
        for key in VO_LOCK_KEYS:
            if key not in r:
                continue
            if key in seen and r[key] != seen[key][0]:
                problems.append(
                    'segment part ' + str(r.get('part')) + ' take ' +
                    str(r.get('take')) + ' ' + key + ' ' + repr(r[key]) +
                    ' differs from part ' + str(seen[key][1]) + ' ' +
                    repr(seen[key][0]) + ' — one locked voice session')
            seen.setdefault(key, (r[key], r.get('part')))
    # ONE GENERATION PER MASTER (2027-01-01, the E38 voice-shift class):
    # once the journal carries voice sessions (session_sha256, written by
    # voice_dispatch from VOICE_SESSION_FROM_EPISODE), the newest OK take
    # of every part must be the SAME take — a part-1 repair joined to an
    # older part 2 is two generations in one master.
    if any(isinstance(r, dict) and 'session_sha256' in r for r in rows or []):
        dispatched = {}
        for r in rows or []:
            if isinstance(r, dict) and r.get('status') == 'DISPATCH' \
                    and r.get('part') is not None:
                dispatched[(r.get('part'), r.get('take'))] = r
        newest = {}
        for r in rows or []:
            if isinstance(r, dict) and r.get('status') == 'OK' \
                    and (r.get('part'), r.get('take')) in dispatched:
                newest[r.get('part')] = r.get('take')
        takes = sorted({str(t) for t in newest.values()})
        if len(takes) > 1:
            problems.append(
                'the master would join different takes (' + ', '.join(
                    'part ' + str(k) + ' ' + str(v)
                    for k, v in sorted(newest.items(), key=str)) +
                ') — re-voice every part in the same take so the whole '
                'VO is one generation')
    return {'schema': SCHEMA, 'check': 'voice-lock',
            'verdict': 'PASS' if not problems else 'FAIL',
            'lock': {k: v[0] for k, v in seen.items()},
            'problems': problems}


def vo_chain_filter():
    """The one VO chain as an ffmpeg filter graph over input 0 (the
    joined narration) and input 1 (the room-tone source)."""
    eq = ','.join(f'equalizer=f={f}:t=q:w={w}:g={g}' for f, w, g in VO_EQ)
    return (f'[0:a]highpass=f={VO_HIGHPASS_HZ},{eq}[vo];'
            f'[1:a]volume={VO_ROOM_TONE_DBFS}dB[rt];'
            f'[vo][rt]amix=inputs=2:duration=first:normalize=0,'
            f'loudnorm=I={VO_LOUDNESS_LUFS}:TP={VO_TRUE_PEAK_DB}:LRA=11[out]')


def vo_chain_command(stem, out):
    return ['ffmpeg', '-y', '-i', str(stem), '-f', 'lavfi', '-i',
            'anoisesrc=color=pink:amplitude=1:sample_rate=48000',
            '-filter_complex', vo_chain_filter(), '-map', '[out]',
            '-ar', '48000', '-ac', '1', '-c:a', 'pcm_s16le', str(out)]


def apply_vo_chain(stem, out):
    """Run the one chain over the WHOLE joined VO stem; returns the
    chain record binding input and output by SHA-256."""
    import subprocess
    stem, out = Path(stem), Path(out)
    if stem.resolve() == out.resolve():
        raise HygieneError('--out must not overwrite the narration stem')
    proc = subprocess.run(vo_chain_command(stem, out),
                          capture_output=True, text=True)
    if proc.returncode != 0:
        out.unlink(missing_ok=True)
        raise HygieneError('vo chain failed: ' + proc.stderr[-800:])
    return {'schema': SCHEMA, 'check': 'vo-chain', 'chain': VO_CHAIN_ID,
            'applied_to': 'whole-vo', 'filter': vo_chain_filter(),
            'highpass_hz': VO_HIGHPASS_HZ, 'eq': [list(x) for x in VO_EQ],
            'room_tone_dbfs': VO_ROOM_TONE_DBFS,
            'loudness_lufs': VO_LOUDNESS_LUFS,
            'input_sha256': hashlib.sha256(stem.read_bytes()).hexdigest(),
            'output_sha256': hashlib.sha256(out.read_bytes()).hexdigest()}


def check_vo_chain(record):
    """Problems with a mix's VO chain record ([] = one chain, once,
    over the whole VO at the one loudness target)."""
    if not isinstance(record, dict):
        return ['no vo chain record — run voice_hygiene.py chain over '
                'the joined VO']
    out = []
    if record.get('chain') != VO_CHAIN_ID:
        out.append('vo chain ' + repr(record.get('chain')) + ' is not '
                   + VO_CHAIN_ID)
    if record.get('applied_to') != 'whole-vo':
        out.append('vo chain applied to ' + repr(record.get('applied_to'))
                   + ' — one chain runs once over the whole VO')
    if record.get('segments') or record.get('per_part'):
        out.append('per-segment chains/loudness matching are refused — '
                   'one EQ/room-tone chain over the whole VO')
    if record.get('loudness_lufs') != VO_LOUDNESS_LUFS:
        out.append('vo loudness target ' + repr(record.get('loudness_lufs'))
                   + ' is not the one channel target '
                   + str(VO_LOUDNESS_LUFS) + ' LUFS')
    return out


# ---------- two-part seam continuity (port from Time And Ledger, 2027-01-01) ----------
#
# WHY (Blueprint Error): the two narration parts are two stateless TTS
# requests. E11 Pass 2 still reported an audible voice shift with the
# session seed locked, and this repo had no measurement of the join at
# all: the voice lock compares config strings, never the audio. This is
# the Time And Ledger seam gate verbatim (same tolerances, same record
# schema): `seam_continuity` measures the last SEAM_WINDOW_S of Part 1's
# speech against the first SEAM_WINDOW_S of Part 2's (loudness, median
# pitch, spectral centroid, speaking rate), binds both part hashes, and
# FAILS a shift; the fix is a part regeneration, never a mix cover-up.
# The validator requires the PASS record from VOICE_SEAM_FROM_EPISODE.
# Music REL (-21.0 dB) and the VO chain are untouched: the gate reads the
# raw part WAVs before any mix.
SEAM_WINDOW_S = 15.0
SEAM_FRAME_S = 0.040
SEAM_MAX_LOUDNESS_DB = 1.5
SEAM_MAX_PITCH_PCT = 6.0       # about one semitone
SEAM_MAX_CENTROID_PCT = 10.0
SEAM_MAX_RATE_PCT = 10.0
SEAM_PITCH_HZ = (60.0, 320.0)
SEAM_VOICED_CORR = 0.45
SEAM_SILENCE_DB = 30.0         # frames this far under the window peak are pauses


def _np():
    try:
        import numpy
    except ImportError:  # pragma: no cover - CI installs numpy
        raise HygieneError('seam continuity needs numpy (pip install '
                           'numpy); an unmeasured seam is not a pass')
    return numpy


def _mono_array(raw):
    np = _np()
    params, samples = _read(raw)
    channels, _width, rate = params
    x = np.frombuffer(samples.tobytes(), dtype='<i2').astype(np.float64)
    if channels > 1:
        x = x.reshape(-1, channels).mean(axis=1)
    return x / 32768.0, rate


def _window_features(x, rate, t0, t1):
    """Loudness (dBFS, energy mean of the non-pause frames), median F0
    (Hz), median spectral centroid (Hz) over [t0, t1) seconds."""
    np = _np()
    a = max(0, int(round(t0 * rate)))
    b = min(len(x), int(round(t1 * rate)))
    seg = x[a:b]
    n = int(round(SEAM_FRAME_S * rate))
    if n < 64 or len(seg) < 4 * n:
        raise HygieneError('seam window holds too little audio to measure')
    frames = seg[:len(seg) // n * n].reshape(-1, n)
    rms = np.sqrt((frames ** 2).mean(axis=1)) + 1e-12
    db = 20 * np.log10(rms)
    speech = db > db.max() - SEAM_SILENCE_DB
    if speech.sum() < 4:
        raise HygieneError('seam window holds no speech to measure')
    loud = 10 * np.log10((rms[speech] ** 2).mean())
    win = np.hanning(n)
    lo = int(rate / SEAM_PITCH_HZ[1])
    hi = min(n - 1, int(rate / SEAM_PITCH_HZ[0]))
    f0s, cents = [], []
    freqs = np.fft.rfftfreq(2 * n, 1.0 / rate)
    for fr in frames[speech]:
        fr = fr - fr.mean()
        spec = np.fft.rfft(fr * win, 2 * n)
        mag = np.abs(spec)
        if mag.sum() > 0:
            cents.append(float((freqs * mag).sum() / mag.sum()))
        ac = np.fft.irfft(np.abs(np.fft.rfft(fr, 2 * n)) ** 2)[:n]
        if ac[0] <= 0 or hi <= lo:
            continue
        ac = ac / ac[0]
        k = lo + int(np.argmax(ac[lo:hi]))
        if ac[k] >= SEAM_VOICED_CORR:
            # parabolic refinement of the lag
            if 0 < k < n - 1:
                y0, y1, y2 = ac[k - 1], ac[k], ac[k + 1]
                den = y0 - 2 * y1 + y2
                k = k + (0.5 * (y0 - y2) / den if den else 0.0)
            f0s.append(rate / k)
    if len(f0s) < 4:
        raise HygieneError('seam window holds too few voiced frames to '
                           'measure pitch')
    return {'loudness_dbfs': round(float(loud), 3),
            'pitch_hz': round(float(np.median(f0s)), 3),
            'centroid_hz': round(float(np.median(cents)), 3),
            'voiced_frames': len(f0s)}


def _window_rate(words, t0, t1):
    ws = [w for w in words if w['start'] >= t0 - 1e-6 and w['end'] <= t1 + 1e-6]
    if len(ws) < 3:
        raise HygieneError('seam window holds fewer than 3 heard words')
    tokens = sum(len(spoken.compare_tokens(w['word'])) for w in ws)
    span = ws[-1]['end'] - ws[0]['start']
    if span <= 0:
        raise HygieneError('seam window speech span is not positive')
    return round(tokens / (span / 60.0), 3)


def _pct(a, b):
    return abs(b - a) / abs(a) * 100.0 if a else float('inf')


def seam_continuity(p1_raw, p2_raw, p1_words, p2_words,
                    window_s=SEAM_WINDOW_S):
    """BLOCKING: Part 2 sounds like the same read as Part 1 across the
    seam. Measures the last `window_s` of Part 1's speech (from its
    heard words) against the first `window_s` of Part 2's and returns
    a record binding both part hashes, every measurement, the
    tolerances, the Part 2 gain that matches the seam loudness, and
    verdict PASS/FAIL with the problems named."""
    w1, w2 = load_words(p1_words), load_words(p2_words)
    x1, r1 = _mono_array(p1_raw)
    x2, r2 = _mono_array(p2_raw)
    e1 = w1[-1]['end']
    a1 = max(w1[0]['start'], e1 - window_s)
    s2 = w2[0]['start']
    b2 = min(w2[-1]['end'], s2 + window_s)
    f1 = _window_features(x1, r1, a1, e1)
    f2 = _window_features(x2, r2, s2, b2)
    f1['wpm'] = _window_rate(w1, a1, e1)
    f2['wpm'] = _window_rate(w2, s2, b2)
    gain = round(f1['loudness_dbfs'] - f2['loudness_dbfs'], 3)
    checks = {
        'loudness_db': (abs(gain), SEAM_MAX_LOUDNESS_DB),
        'pitch_pct': (_pct(f1['pitch_hz'], f2['pitch_hz']), SEAM_MAX_PITCH_PCT),
        'centroid_pct': (_pct(f1['centroid_hz'], f2['centroid_hz']),
                         SEAM_MAX_CENTROID_PCT),
        'rate_pct': (_pct(f1['wpm'], f2['wpm']), SEAM_MAX_RATE_PCT),
    }
    problems = []
    names = {'loudness_db': 'loudness', 'pitch_pct': 'median pitch',
             'centroid_pct': 'spectral centroid (timbre)',
             'rate_pct': 'speaking rate'}
    for k, (got, tol) in checks.items():
        if got > tol + 1e-9:
            unit = 'dB' if k == 'loudness_db' else '%'
            problems.append('%s shifts %.2f %s across the seam (limit '
                            '%.2f %s) -- regenerate the part with the '
                            'episode seed; never patch the join in the mix'
                            % (names[k], got, unit, tol, unit))
    return {'schema': SCHEMA + '.vo-seam',
            'verdict': 'FAIL' if problems else 'PASS',
            'blocking': True,
            'parts': [{'part': 1, 'sha256': hashlib.sha256(p1_raw).hexdigest(),
                       'window_s': [round(a1, 3), round(e1, 3)], **f1},
                      {'part': 2, 'sha256': hashlib.sha256(p2_raw).hexdigest(),
                       'window_s': [round(s2, 3), round(b2, 3)], **f2}],
            'deltas': {k: round(v[0], 3) for k, v in checks.items()},
            'tolerances': {k: v[1] for k, v in checks.items()},
            'part2_gain_db': gain,
            'problems': problems,
            'rule': 'the last %.0f s of Part 1 and the first %.0f s of '
                    'Part 2 match in loudness, pitch, timbre and rate'
                    % (window_s, window_s)}


def seam_gain_db(p1_raw, p2_raw, p1_words, p2_words,
                 window_s=SEAM_WINDOW_S):
    """The gain (dB) to apply to Part 2 so its opening speech matches
    the loudness of Part 1's closing speech -- the seam windows, not
    whole-part integrated loudness."""
    return seam_continuity(p1_raw, p2_raw, p1_words, p2_words,
                           window_s)['part2_gain_db']


def _seam_session_rows(journal_rows):
    """sha256 -> the sampling session (seed, temperature) of each OK
    journal row. An OK row that does not carry the session itself
    inherits it from the latest DISPATCH row of the same part and
    take before it (older journals log the session on DISPATCH)."""
    last, out = {}, {}
    for r in journal_rows or []:
        if not isinstance(r, dict):
            continue
        key = (r.get('part'), r.get('take'))
        if r.get('status') == 'DISPATCH':
            last[key] = r
        elif r.get('status') == 'OK' and r.get('sha256'):
            d = last.get(key) or {}
            out[r['sha256']] = {
                'part': r.get('part'),
                'seed': r['seed'] if 'seed' in r else d.get('seed'),
                'temperature': (r['temperature'] if 'temperature' in r
                                else d.get('temperature'))}
    return out


def seam_record_problems(record, journal_rows):
    """BLOCKING: the packet's vo-seam.json is a PASS seam record, and
    both part hashes it binds are journal OK rows generated in one
    sampling session: the same episode decoding seed and, when either
    part carries one, the same temperature."""
    if not isinstance(record, dict):
        return ['no seam record (build/vo-seam.json) -- the two-part '
                'join carries no measured continuity (voice_hygiene.py '
                'seam)']
    out = []
    if record.get('schema') != SCHEMA + '.vo-seam':
        out.append('seam record schema is %r' % record.get('schema'))
    if record.get('verdict') != 'PASS':
        out.append('seam record verdict is %r: %s' % (
            record.get('verdict'), '; '.join(record.get('problems') or [])))
    parts = record.get('parts') if isinstance(record.get('parts'), list) else []
    if len(parts) != 2:
        out.append('seam record binds %d parts, not 2' % len(parts))
        return out
    rows = _seam_session_rows(journal_rows)
    seeds, temps = [], []
    for p in parts:
        row = rows.get(p.get('sha256'))
        if row is None:
            out.append('seam part %s (sha256 %s) is no OK row of the TTS '
                       'journal -- a part from another session or cache '
                       'cannot be joined' % (p.get('part'),
                                             str(p.get('sha256'))[:12]))
            continue
        sd = row.get('seed')
        if not isinstance(sd, int) or isinstance(sd, bool):
            out.append('seam part %s was generated with no decoding seed '
                       '-- every part carries the one episode seed '
                       '(voice_dispatch spec.seed)' % p.get('part'))
        seeds.append(sd)
        temps.append(row.get('temperature'))
    if len(seeds) == 2 and seeds[0] != seeds[1]:
        out.append('seam parts were generated with different seeds '
                   '(%r != %r) -- one seed per episode' % tuple(seeds))
    if len(temps) == 2 and temps[0] != temps[1]:
        out.append('seam parts were generated with different temperatures '
                   '(%r != %r) -- one sampling session per episode'
                   % tuple(temps))
    return out



# ---------- CLI ----------

def main(argv=None):
    ap = argparse.ArgumentParser(prog='voice_hygiene',
                                 description='Post-TTS hygiene for '
                                 'a narration part (Phase 2 section 5).')
    sub = ap.add_subparsers(dest='cmd', required=True)
    c = sub.add_parser('clean', help='trim a leading prompt leak and '
                       'strip a trailing DC/clipping burst')
    c.add_argument('--wav', required=True)
    c.add_argument('--words', required=True)
    c.add_argument('--script', required=True,
                   help='the locked text of this part')
    c.add_argument('--out', required=True)
    c.add_argument('--record')
    c.add_argument('--words-out')
    r = sub.add_parser('parity', help='advisory Part 1 vs Part 2 '
                       'speaking-rate parity')
    r.add_argument('--part1-words', required=True)
    r.add_argument('--part2-words', required=True)
    r.add_argument('--tolerance', type=float, default=WPM_TOLERANCE)
    r.add_argument('--record')
    s = sub.add_parser('silence', help='silencedetect a narration '
                       'stem for internal dropouts')
    s.add_argument('--narration-stem', required=True)
    s.add_argument('--max-internal-s', type=float,
                   default=MAX_INTERNAL_SILENCE_S)
    s.add_argument('--record')
    vl = sub.add_parser('voice-lock', help='refuse VO segments that '
                        'differ in voice id, model or style')
    vl.add_argument('--journal', required=True)
    vl.add_argument('--record')
    ch = sub.add_parser('chain', help='run the one EQ/room-tone/'
                        'loudness chain over the whole joined VO')
    ch.add_argument('--narration-stem', required=True)
    ch.add_argument('--out', required=True)
    ch.add_argument('--record')
    sm = sub.add_parser('seam', help='BLOCKING two-part seam '
                        'continuity (loudness, pitch, timbre, rate)')
    sm.add_argument('--part1-wav', required=True)
    sm.add_argument('--part2-wav', required=True)
    sm.add_argument('--part1-words', required=True)
    sm.add_argument('--part2-words', required=True)
    sm.add_argument('--record')
    a = ap.parse_args(argv)
    try:
        if a.cmd == 'seam':
            record = seam_continuity(
                Path(a.part1_wav).read_bytes(),
                Path(a.part2_wav).read_bytes(),
                a.part1_words, a.part2_words)
        elif a.cmd == 'voice-lock':
            rows = [json.loads(x) for x in Path(a.journal).read_text(
                encoding='utf-8').splitlines() if x.strip()]
            record = journal_voice_lock(rows)
        elif a.cmd == 'chain':
            record = apply_vo_chain(a.narration_stem, a.out)
        elif a.cmd == 'clean':
            raw = Path(a.wav).read_bytes()
            script = Path(a.script).read_text(encoding='utf-8')
            out, words, record = clean(raw, a.words, script)
            if Path(a.out).resolve() == Path(a.wav).resolve():
                raise HygieneError('--out must not overwrite --wav')
            Path(a.out).write_bytes(out)
            if a.words_out:
                Path(a.words_out).write_text(
                    json.dumps(words, indent=1) + '\n', encoding='utf-8')
        elif a.cmd == 'silence':
            record = stem_silence(a.narration_stem, a.max_internal_s)
        else:
            record = rate_parity(a.part1_words, a.part2_words, a.tolerance)
    except (OSError, HygieneError, wave.Error) as exc:
        print('VOICE HYGIENE COULD NOT RUN: ' + str(exc))
        return 2
    text = json.dumps(record, indent=1, ensure_ascii=False) + '\n'
    if a.record:
        Path(a.record).write_text(text, encoding='utf-8')
    print(text, end='')
    if a.cmd == 'parity':
        print('rate parity: ' + record['verdict'] + ' (advisory)')
    if a.cmd == 'voice-lock':
        print('voice lock: ' + record['verdict'])
        return 1 if record['verdict'] != 'PASS' else 0
    if a.cmd == 'silence':
        print('narration stem silence: ' + record['verdict'])
        return 1 if record['verdict'] != 'PASS' else 0
    if a.cmd == 'seam':
        print('seam continuity: ' + record['verdict'])
        return 0 if record['verdict'] == 'PASS' else 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
