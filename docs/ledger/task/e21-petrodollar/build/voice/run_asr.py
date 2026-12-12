import difflib, json, os, shutil, subprocess, sys, tempfile, time, wave
from pathlib import Path

KIT = Path('/home/hatch/workspace/studio-work/kit-wt-e21/TOOLCHAIN/SYSTEM/scripts/python')
sys.path.insert(0, str(KIT))
from audioflow import asr_audio, providers
from audioflow.core import norm

WORK = Path('/home/hatch/workspace/studio-work/runtime/e21/voice')
TAKE = sys.argv[1]
master = WORK / 'narration-master.wav'
assert master.is_file(), master
spec = json.loads((WORK / 'spec.json').read_text(encoding='utf-8'))
gkey = os.environ['GROQ_API_KEY'].strip()
journal = WORK / f'asr-journal-{TAKE}.jsonl'

def log(event):
    with journal.open('a', encoding='utf-8') as f:
        f.write(json.dumps({'ts': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), **event}, ensure_ascii=False) + '\n')

def curl_send(url, headers, body):
    fd, path = tempfile.mkstemp(prefix='asr-body-')
    try:
        with os.fdopen(fd, 'wb') as f: f.write(body)
        args = ['curl', '-sS', '--fail-with-body', '-X', 'POST', '--data-binary', '@' + path]
        for k, v in headers.items(): args += ['-H', f'{k}: {v}']
        args.append(url)
        done = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=900)
        if done.returncode != 0:
            raise RuntimeError(f'curl transport rc={done.returncode}: ' + done.stderr.decode('utf-8', 'replace')[:300])
        return done.stdout
    finally:
        os.unlink(path)

with wave.open(str(master), 'rb') as r:
    audio_dur = r.getnframes() / r.getframerate()

work = WORK / f'asr-work-{TAKE}'
if work.exists(): shutil.rmtree(work)
rec = asr_audio.prepare(master, work, limit=5_000_000)
print('derivative chunks:', len(rec['chunks']), 'master_sha:', rec['master_sha256'][:12], flush=True)

cfg = {'model': 'whisper-large-v3'}
cache_dir = WORK / f'asr-chunks-{TAKE}'; cache_dir.mkdir(exist_ok=True)
words = []
for idx, c in enumerate(rec['chunks']):
    cache = cache_dir / f'chunk-{idx}.json'
    if cache.exists():
        ws = json.loads(cache.read_text(encoding='utf-8'))
        print(f'chunk {idx}: cached {len(ws)} words', flush=True)
    else:
        ws = None; last = None
        for attempt in (1, 2, 3):
            try:
                ws = providers.groq_words(c['path'], cfg, 'en', gkey, curl_send,
                                          master_sha256=rec['master_sha256'], derivative_sha256=c['sha256'])
                break
            except Exception as e:
                last = e; print(f'chunk {idx} attempt {attempt} failed: {str(e)[:200]}', flush=True)
        if ws is None: raise last
        cache.write_text(json.dumps(ws), encoding='utf-8')
        print(f'chunk {idx}: {len(ws)} words', flush=True)
    for w in ws:
        words.append({'word': w['word'], 'start': w['start'] + c['offset_seconds'], 'end': w['end'] + c['offset_seconds']})
words.sort(key=lambda w: w['start'])
(WORK / f'asr-words-{TAKE}.json').write_text(json.dumps(words, indent=1), encoding='utf-8')
log({'file': master.name, 'words': len(words), 'chunks': len(rec['chunks'])})

# K26 [V7]: impossible-timestamp words
exclusions = []
kept = []
for w in words:
    if w['start'] > audio_dur:
        exclusions.append({**w, 'reason': 'starts after end of audio'}); continue
    if kept and w['start'] < kept[-1]['start'] - (1/3):
        exclusions.append({**w, 'reason': 'starts >1/3s before preceding kept word start'}); continue
    kept.append(w)
print(f'K26: {len(exclusions)} impossible-timestamp words excluded')
for e in exclusions: print('  EXCLUDED:', e)

def tokens(text): return [t for t in (norm(w) for w in text.split()) if t]
body = '\n\n'.join(s['text'] for s in spec['sections'])
locked = tokens(body)
heard = [t for t in (norm(w['word']) for w in kept) if t]
sm = difflib.SequenceMatcher(a=locked, b=heard, autojunk=False)
matched = sum(o[2] - o[1] for o in sm.get_opcodes() if o[0] == 'equal')
print(f'TAKE {TAKE}: locked {len(locked)} heard {len(heard)} strict matched {matched} = {100.0*matched/len(locked):.2f}%')
devs = []
for t_, i1, i2, j1, j2 in sm.get_opcodes():
    if t_ == 'equal': continue
    ts = round(kept[j1]['start'], 2) if j1 < len(kept) else None
    lo = max(0, j1 - 5); hi = min(len(kept), j2 + 5)
    raw = ' '.join(w['word'] for w in kept[lo:hi])
    devs.append({'op': t_, 'locked': locked[i1:i2], 'heard': heard[j1:j2], 't': ts, 'ctx': raw})
    print('  DEV', t_, '| locked:', locked[i1:i2], '| heard:', heard[j1:j2], '| t=', ts, '| raw ctx:', raw)
(WORK / f'asr-report-{TAKE}.json').write_text(json.dumps(
    {'take': TAKE, 'audio_duration': audio_dur, 'locked_tokens': len(locked), 'heard_tokens': len(heard),
     'strict_matched': matched, 'k26_exclusions': exclusions, 'deviations': devs}, indent=1), encoding='utf-8')
print('last heard word:', kept[-1] if kept else None)
