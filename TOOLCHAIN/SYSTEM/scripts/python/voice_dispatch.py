"""Canonical voice dispatcher (v2.12 item 6, Decision 4).

The one committed tool that synthesizes an episode's voice
takes and writes the DISPATCH/OK tts-journal the episode-state
gate binds (checks.tts_journal). Built from the lineage of the
per-episode runtime scripts (runtime/e11/voice/gen.py,
runtime/e12/voice/gen.py) that voiced E11 and E12 — the route
that actually wrote both packets' journals — canonicalized so
no future episode needs an uncommitted script.

The narration ceiling lives HERE, at the dispatch door
(owner ruling 2026-12-12, from E20: two parts, split at a
section/breath boundary near the middle, same voice/style,
joined seamlessly — the single whole take turned robotic
past halfway; E19 blind test, owner ear):

- a plan (spec) holding more than two parts is refused
  outright, before anything is dispatched;
- a 'main' take is dispatched exactly once per part: once
  the journal holds a main DISPATCH for that part (let alone
  a main OK), a second main dispatch for it is refused — a
  re-synthesis is a repair take (r<n>), never a second main
  (the checker's attempt discipline is the same rule read
  from the other side).

Pre-dispatch text door (Phase 2 section 5, delivery_for_tts):
the pronounceability lint's high-severity classes block, and
the locked `delivery` is converted to its spoken form
(audioflow.spoken + AUDIO_ALIASES.json) only for the request
— the locked text, the spec hash and the journal keep the
exact digits; the DISPATCH row records both hashes.

One attempt per invocation; no automatic retries, ever. A
provider refusal (429) is logged as a FAIL row — an attempt,
not a synthesis — and is a hard stop (CLI exit 42).

Usage:
  voice_dispatch.py --work DIR --spec SPEC.json --part 1 \
      --take main [--dry-run]

The spec is the runtime scripts' spec.json shape:
{"model": ..., "voice": ..., "max_characters_per_request": N,
 "parts": [{"part": 1, "delivery": <text>, "chars": N,
            "words": N, "style": ...}]}
The provider key is read from the GEMINI_API_KEY environment
variable (GEMINI_KEY_LABEL labels it in the journal); the key
itself is never printed or journaled. --dry-run validates the
plan and the journal state and dispatches nothing.
"""
import argparse
import hashlib
import io
import json
import os
import sys
import time
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audioflow import providers  # noqa: E402
from audioflow.core import pcm_wav_info, sha  # noqa: E402

JOURNAL_NAME = 'tts-journal.jsonl'


class DispatchRefused(ValueError):
    """The plan or the journal state forbids this dispatch."""


class ProviderFailure(Exception):
    """The provider call failed; `rate_limited` marks a 429."""

    def __init__(self, message, rate_limited=False):
        super().__init__(message)
        self.rate_limited = rate_limited


def journal_rows(work):
    """The project's existing journal rows ([] when none)."""
    path = Path(work) / JOURNAL_NAME
    if not path.is_file():
        return []
    rows = []
    for line in path.read_text(encoding='utf-8').splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def _log(work, event):
    with (Path(work) / JOURNAL_NAME).open(
            'a', encoding='utf-8') as f:
        f.write(json.dumps(
            {'ts': time.strftime('%Y-%m-%dT%H:%M:%SZ',
                                 time.gmtime()),
             **event}, ensure_ascii=False) + '\n')


# VOICE LOCK (broadcast standard, owner order 2026-12-31; from
# VOICE_LOCK_FROM_EPISODE = 10): the whole episode's VO is one locked
# voice session — every segment carries the same voice id, model and
# settings (style and any provider setting). The lock is the plan's
# top-level voice/model/settings plus the one style every part shares;
# a part may not override them, and every journal DISPATCH row already
# written for the episode must match the lock.
VOICE_LOCK_FROM_EPISODE = 10
VOICE_SETTING_KEYS = ('style', 'temperature', 'speaking_rate', 'pitch',
                      'seed', 'language_code', 'voice_settings')

# VOICE SESSION (owner order 2027-01-01, mirror of the Time And Ledger
# E38 Render #3 voice shift; from VOICE_SESSION_FROM_EPISODE = 11, the
# next unvoiced episode — E10 is already rendered).
# ROOT CAUSE: the voice lock above compared LABELS only (voice id, model,
# style) while every part went to the provider as an independent,
# unseeded request — the plan's seed/temperature were validated into the
# lock and then dropped: dispatch() built the request from
# model/voice/style alone and providers.gemini_tts sent only the voice.
# Two parts with identical labels were two different random samples of
# the voice, so the timbre/pace moved at the part seam, and the one
# vo-chain over the joined stem (voice_hygiene) cannot undo a timbre
# shift — it applies the same EQ/loudness to both sides of it.
# FIX: the plan carries one integer session seed; every request carries
# the locked sampling settings (seed, temperature) to the provider; every
# DISPATCH row journals them plus the lock's hash (session_sha256), and
# the lock compares all of them, not just the labels. voice_hygiene's
# voice-lock additionally refuses a master whose parts come from
# different takes (a part-1 repair joined to an old part 2).
VOICE_SESSION_FROM_EPISODE = 11
PROVIDER_SESSION_KEYS = ('seed', 'temperature')


def session_sha256(lock):
    """The identity of one voice session: the hash of its full lock."""
    return hashlib.sha256(json.dumps(
        lock, sort_keys=True, ensure_ascii=False).encode('utf-8')).hexdigest()


def session_settings(spec, p):
    """The provider sampling settings one part's request carries
    (seed/temperature from the part, else the plan top level)."""
    out = {}
    for key in PROVIDER_SESSION_KEYS:
        val = p.get(key, spec.get(key))
        if val is not None:
            out[key] = val
    return out


def voice_lock(spec):
    """The episode's locked voice config, or (None, why)."""
    parts = [p for p in (spec.get('parts') or []) if isinstance(p, dict)]
    lock = {'voice': spec.get('voice'), 'model': spec.get('model')}
    for key in VOICE_SETTING_KEYS:
        vals = {json.dumps(p.get(key, spec.get(key)), sort_keys=True)
                for p in parts}
        if len(vals) > 1:
            return None, ('voice lock: parts differ in ' + key + ' (' +
                          ', '.join(sorted(vals)) + ') — one voice '
                          'session: the same voice id, model and '
                          'settings for every segment')
        if vals:
            val = json.loads(vals.pop())
            if val is not None:
                lock[key] = val
    for p in parts:
        for key in ('voice', 'model'):
            if key in p and p[key] != spec.get(key):
                return None, ('voice lock: part ' + str(p.get('part')) +
                              ' overrides ' + key + ' (' + repr(p[key]) +
                              ' vs ' + repr(spec.get(key)) + ')')
    return lock, None


def voice_lock_refusal(spec, rows, episode):
    """Why the plan or the journal breaks the voice lock, or None."""
    if not isinstance(episode, int) or episode < VOICE_LOCK_FROM_EPISODE:
        return None
    lock, why = voice_lock(spec)
    if why:
        return why
    if episode >= VOICE_SESSION_FROM_EPISODE:
        seed = lock.get('seed')
        if not isinstance(seed, int) or isinstance(seed, bool):
            return ('voice session: the plan carries no integer seed — '
                    'each part would be an independent random sample of '
                    'the voice and the timbre shifts at the part seam '
                    '(the vo-chain cannot undo it); lock one seed for '
                    'every part')
    sess = session_sha256(lock)
    for r in rows:
        if r.get('status') != 'DISPATCH':
            continue
        if 'session_sha256' in r and r['session_sha256'] != sess:
            return ('voice session: the journal already holds part ' +
                    str(r.get('part')) + ' take ' + str(r.get('take')) +
                    ' from another session (seed/settings differ) — every '
                    'segment is one voice session')
        for key in ('voice', 'model', 'style') + PROVIDER_SESSION_KEYS:
            if key in r and key in lock and r[key] != lock[key]:
                return ('voice lock: the journal already holds part ' +
                        str(r.get('part')) + ' take ' +
                        str(r.get('take')) + ' with ' + key + ' ' +
                        repr(r[key]) + ' but the plan locks ' +
                        repr(lock[key]) + ' — every segment is one '
                        'voice session')
    return None


def refusal(spec, rows, take, part=None):
    """Why this dispatch is refused, or None when it may run.

    Pure plan/journal arithmetic — the same function the
    dry-run path and the tests exercise, so what is validated
    is what would be enforced."""
    parts = spec.get('parts')
    _ep = spec.get('episode') or spec.get('episode_number')
    if not isinstance(_ep, int) or isinstance(_ep, bool) or _ep <= 0:
        return ('voice spec must carry an explicit positive '
                'integer episode — slug/run-key parsing is not '
                'episode evidence (fail closed)')
    if _ep >= 2 and isinstance(parts,list):
        for _part in parts:
            _d = str(_part.get('delivery','')) if isinstance(_part,dict) else ''
            if len(_d) < 1000 or not isinstance(_part.get('chars'),int) or _part['chars'] < 1000:
                return ('two-part narration part below the '
                        '>=1000-char floor — a stub part is '
                        'not half a narration')
    if _ep >= 2 and isinstance(parts,list) and len(parts) != 2:
        return 'two-part narration mandatory from E2: 1-part plan refused before provider'
    if not isinstance(parts, list) or not 1 <= len(parts) <= 2:
        return ('the voice plan holds ' +
                (str(len(parts)) if isinstance(parts, list)
                 else 'no') +
                ' part(s); the narration rule allows one or '
                'two planned parts per episode (owner '
                '2026-12-12: two from E20)')
    if isinstance(parts,list) and len(parts)==2:
        _d=[str(x.get('delivery','')) for x in parts]
        if _d[0]==_d[1] or not all(_d):
            return 'two narration parts must carry distinct delivery text'
    why = voice_lock_refusal(spec, rows, _ep)
    if why is not None:
        return why
    if take == 'main':
        prior = [r for r in rows
                 if r.get('take') == 'main'
                 and r.get('status') in ('DISPATCH', 'OK')
                 and (part is None or r.get('part') == part)]
        if prior:
            return ('a main take is already dispatched for '
                    'this part (the journal holds a main '
                    'DISPATCH/OK row for it); a re-synthesis '
                    'is a repair take (r<n>), never a second '
                    'main')
    return None


def _spoken_figures(work, spec):
    """The episode's spoken-figures manifest (the key/non-key
    rounding distinction): spec['spoken_figures'] inline or as
    a path relative to the work dir, else
    work/spoken-figures.json when present, else None."""
    import pronounceability_lint as lint
    declared = spec.get('spoken_figures')
    if isinstance(declared, dict):
        return declared
    path = (Path(work) / declared) if isinstance(declared, str) \
        else Path(work) / 'spoken-figures.json'
    if path.is_file():
        try:
            return lint.load_manifest(path)
        except ValueError as exc:
            raise DispatchRefused(
                'spoken-figures manifest unreadable: ' + str(exc))
    if isinstance(declared, str):
        raise DispatchRefused(
            'the spec names a spoken-figures manifest that does '
            'not exist: ' + declared)
    return None


def delivery_for_tts(work, spec, p):
    """(text sent to the provider, record) for one planned
    part — the Phase 2 section 5 pre-dispatch door.

    The part's `delivery` is the LOCKED text: it keeps its
    exact digits and spelling and is what spec_sha256 binds.
    Before anything is journaled or sent:
      1. the pronounceability lint's high-severity classes
         (season-year-phrase, long-digit-string 7+ digits,
         decimal-tail) BLOCK the dispatch — a declared key
         figure in the spoken-figures manifest is exempt;
      2. the locked text is converted to its spoken form by
         audioflow.spoken (channel AUDIO_ALIASES.json, then
         the work dir's own AUDIO_ALIASES.json, then
         spec['aliases']); quotation marks and pause tags
         pass through untouched; a form no rule or alias can
         read refuses (never silently read)."""
    import pronounceability_lint as lint
    from audioflow import spoken
    locked = p['delivery']
    _report, blocking = lint.pre_dispatch_check(
        locked, _spoken_figures(work, spec))
    if blocking:
        raise DispatchRefused(
            'pronounceability pre-dispatch check blocks part ' +
            str(p.get('part')) + ': ' +
            lint.describe_blocking(blocking) +
            ' — rewrite the figure in rounded word form / '
            're-anchor the year before lock, or declare the '
            'story key figure in the spoken-figures manifest')
    docs = []
    own = Path(work) / 'AUDIO_ALIASES.json'
    if own.is_file():
        docs.append(json.loads(own.read_text(encoding='utf-8')))
    if isinstance(spec.get('aliases'), dict):
        docs.append({'aliases': spec['aliases']})
    try:
        aliases = spoken.channel_aliases(*docs)
    except ValueError as exc:
        raise DispatchRefused('AUDIO_ALIASES unreadable: ' + str(exc))
    out = spoken.tts_delivery(locked, aliases)
    if out['unknown']:
        raise DispatchRefused(
            'unresolved spoken forms in part ' + str(p.get('part')) +
            ' (never silently read; resolve once in '
            'AUDIO_ALIASES.json): ' + ', '.join(
                repr(u['original']) + ' -> suggested ' +
                repr(u['suggested_reading'])
                for u in out['unknown'][:5]))
    return out['text'], {
        'locked_delivery_sha256': sha(locked.encode('utf-8')),
        'delivery_sha256': sha(out['text'].encode('utf-8')),
        'normalization': out['version'],
        'spoken_readings': len(out['readings'])}


def dispatch(work, spec, part, take, key_label='unknown',
             send=None, dry_run=False, environ=None):
    """Dispatch one take of one part of the narration plan.

    `send` is the provider call (delivery_text, cfg, key) ->
    wav bytes; it defaults to the Gemini TTS provider the
    runtime scripts used, and tests inject a fake so no
    provider is ever called. Returns a result dict; raises
    DispatchRefused before any journal write or provider call
    when the ceiling forbids the dispatch, and ProviderFailure
    after logging a FAIL row when the provider refuses."""
    work = Path(work)
    rows = journal_rows(work)
    why = refusal(spec, rows, take, part)
    if why is not None:
        raise DispatchRefused(why)
    p = next((x for x in spec['parts'] if x.get('part') == part),
             None)
    if p is None:
        raise DispatchRefused(
            'the plan holds no part ' + str(part))
    text, delivery = delivery_for_tts(work, spec, p)
    if dry_run:
        return {'status': 'DRY_RUN', 'part': part, 'take': take,
                'chars': p.get('chars'), **delivery}
    environ = os.environ if environ is None else environ
    settings = session_settings(spec, p)
    cfg = {'provider': 'gemini_interactions_tts',
           'model': spec['model'], 'voice': spec['voice'],
           'api_key_env': 'GEMINI_API_KEY',
           'max_characters_per_request':
               spec['max_characters_per_request'],
           'style': p['style'], **settings}
    lock, _why = voice_lock(spec)
    session = {**settings}
    if lock is not None:
        session['session_sha256'] = session_sha256(lock)
    if send is None:
        key = environ['GEMINI_API_KEY'].strip()
        send = providers.gemini_tts
    else:
        key = environ.get('GEMINI_API_KEY', 'TEST-ONLY').strip()
    spec_sha = hashlib.sha256(json.dumps(
        spec, sort_keys=True).encode()).hexdigest()
    _log(work, {'part': part, 'take': take, 'key': key_label,
                'status': 'DISPATCH', 'spec_sha256': spec_sha,
                'chars': p['chars'], 'words': p['words'],
                'model': spec['model'], 'voice': spec['voice'],
                'style': p['style'], **session, **delivery})
    try:
        data = send(text, cfg, key)
    except Exception as exc:  # one attempt; no retry
        msg = type(exc).__name__ + ': ' + str(exc)[:600]
        _log(work, {'part': part, 'take': take, 'key': key_label,
                    'status': 'FAIL', 'error': msg})
        raise ProviderFailure(
            msg, rate_limited='429' in str(exc)) from exc
    pcm_wav_info(data)
    outdir = work / 'candidates'
    outdir.mkdir(exist_ok=True)
    out = outdir / f'P{part}-{take}.wav'
    out.write_bytes(data)
    with wave.open(io.BytesIO(data), 'rb') as r:
        dur = r.getnframes() / r.getframerate()
    _log(work, {'part': part, 'take': take, 'key': key_label,
                'status': 'OK', 'bytes': len(data),
                'sha256': sha(data),
                'duration_s': round(dur, 2),
                # the OK row carries its sampling session too, so the
                # seam gate binds a part hash to its seed/temperature
                **session})
    return {'status': 'OK', 'part': part, 'take': take,
            'bytes': len(data), 'sha256': sha(data),
            'duration_s': round(dur, 2), 'file': str(out)}


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog='voice_dispatch',
        description='Canonical narration voice dispatcher '
                    '(two parts from E20, owner 2026-12-12).')
    ap.add_argument('--work', required=True,
                    help='project voice work directory (holds '
                         'the spec and the tts journal)')
    ap.add_argument('--spec', required=True,
                    help='the voice plan (spec.json)')
    ap.add_argument('--part', type=int, required=True)
    ap.add_argument('--take', required=True,
                    help="'main' for the planned take, 'r<n>' "
                         'for a part repair')
    ap.add_argument('--dry-run', action='store_true',
                    help='validate the plan and journal state; '
                         'dispatch nothing')
    a = ap.parse_args(argv)
    spec = json.loads(Path(a.spec).read_text(encoding='utf-8'))
    try:
        result = dispatch(
            a.work, spec, a.part, a.take,
            key_label=os.environ.get('GEMINI_KEY_LABEL',
                                     'unknown'),
            dry_run=a.dry_run)
    except DispatchRefused as exc:
        print('REFUSED: ' + str(exc))
        return 2
    except ProviderFailure as exc:
        if exc.rate_limited:
            print('RATE_LIMITED: ' + str(exc))
            return 42
        print('FAILED: ' + str(exc))
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
