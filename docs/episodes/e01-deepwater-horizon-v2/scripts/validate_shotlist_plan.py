#!/usr/bin/env python3
"""Structural validation for E1 v2 shotlist-plan.json + pool.json (plan stage, pre-cues)."""
import json, collections, pathlib, sys
ROOT = pathlib.Path(__file__).parent
plan = json.load(open(ROOT/'shotlist-plan.json'))
pool = json.load(open(ROOT/'pool.json'))
manifest = json.load(open(ROOT/'assets-raw/manifest.json'))
man = {a['filename']: a for a in manifest['assets']}
shots = plan['shots']
errs, warns = [], []

# narration coverage: concatenated spans == locked narration (normalised)
locked = ' '.join((ROOT/'script/narration-locked.txt').read_text().split())
joined = ' '.join(' '.join(s['line'].split()) for s in shots)
if joined != locked:
    errs.append('narration coverage mismatch vs narration-locked.txt')
    for i, (a, b) in enumerate(zip(joined.split(), locked.split())):
        if a != b:
            errs.append(f' first word diff at {i}: plan={a!r} locked={b!r}'); break
    errs.append(f' words plan={len(joined.split())} locked={len(locked.split())}')

# timing contiguity / durations
t = 0.0
for s in shots:
    if abs(s['start'] - t) > 0.002: errs.append(f"{s['shot_id']} start gap {s['start']} vs {t}")
    if abs(s['end'] - s['start'] - s['duration_s']) > 0.002: errs.append(f"{s['shot_id']} duration math")
    t = s['end']
if abs(plan['total_s'] - t) > 0.01: errs.append('total_s mismatch')

tpl = collections.Counter(s['template'] for s in shots)
asset_uses = collections.Counter(s['asset_id'] for s in shots if s['asset_id'])
diagram_files = {f for f in man if f.startswith('csb-')}
photo_repeats = {f: n for f, n in asset_uses.items() if f not in diagram_files and n > 1}
diagram_over = {f: n for f, n in asset_uses.items() if f in diagram_files and n > 2}
if photo_repeats: errs.append(f'repeated real photos: {photo_repeats}')
if diagram_over: errs.append(f'diagrams used >2: {diagram_over}')
# diagram repeat distance
pos = collections.defaultdict(list)
for i, s in enumerate(shots, 1):
    if s['asset_id'] in diagram_files: pos[s['asset_id']].append(i)
distances = {f: (v[1]-v[0]) for f, v in pos.items() if len(v) == 2}
close = {f: d for f, d in distances.items() if d < 10}
if close: warns.append(f'diagram repeats <10 shots apart: {close}')

# credit verbatim from manifest; pool completeness
for s in shots:
    if s['asset_id']:
        if s['asset_id'] not in man: errs.append(f"{s['shot_id']} asset not in manifest")
        elif s['credit'] != man[s['asset_id']]['credit_line']:
            errs.append(f"{s['shot_id']} credit != manifest credit_line")
        if s['asset'] != {'file': s['asset_id']}: errs.append(f"{s['shot_id']} asset/asset_id mismatch")
if set(pool['assets']) != set(man): errs.append('pool assets != manifest assets (64)')
for f, rec in pool['assets'].items():
    if rec['credit'] != man[f]['credit_line']: errs.append(f'pool credit mismatch {f}')

# text-card runs (NumberCard2/TimelineChart2/EndCard) and same-template runs
TEXT = {'NumberCard2', 'TimelineChart2', 'EndCard'}
def max_run(pred):
    best = cur = 0
    for s in shots:
        cur = cur + 1 if pred(s) else 0; best = max(best, cur)
    return best
text_run = max_run(lambda s: s['template'] in TEXT)
if text_run > 2: errs.append(f'text-card run {text_run} > 2')
same_tpl_run, cur, prev = 0, 0, None
for s in shots:
    cur = cur + 1 if s['template'] == prev else 1; prev = s['template']
    same_tpl_run = max(same_tpl_run, cur)
if same_tpl_run > 3: warns.append(f'same-template run {same_tpl_run} > 3')

# camera variety
cams = collections.Counter(s['props']['camera']['name'] for s in shots)
if len(cams) != 8: errs.append(f'camera directions used {len(cams)} != 8')
adj_cam = sum(1 for a, b in zip(shots, shots[1:])
              if a['props']['camera']['name'] == b['props']['camera']['name'])
if adj_cam: errs.append(f'adjacent same camera x{adj_cam}')

# required fields / template allowlist / EndCard
ALLOWED = {'PhotoFull','PhotoCard','DocPage','NumberCard2','TimelineChart2','MapShot','EndCard'}
for s in shots:
    for f in ('shot_id','template','start','end','duration_s','narration','credit','line','props'):
        if f not in s: errs.append(f"{s['shot_id']} missing {f}")
    if s['template'] not in ALLOWED: errs.append(f"{s['shot_id']} template {s['template']} not allowed")
    if s['template'] in ('PhotoFull','PhotoCard','DocPage','MapShot') and not s['asset_id']:
        errs.append(f"{s['shot_id']} {s['template']} without asset")
    cap = (s['props'].get('caption') or s['props'].get('label') or {}).get('text','')
    if len(cap) > 60: warns.append(f"{s['shot_id']} caption {len(cap)} chars > 60")
last = shots[-1]
if not (last['template'] == 'EndCard' and last['props']['card']['title'] == 'CHALLENGER'
        and last['props']['card'].get('kicker') == 'NEXT'):
    errs.append('final shot is not EndCard NEXT:CHALLENGER')

n = len(shots)
real = sum(1 for s in shots if s['asset_id'])
distinct_photos = len([f for f in asset_uses if f not in diagram_files])
distinct_diagrams = len([f for f in asset_uses if f in diagram_files])
hero_diagrams = sum(1 for s in shots if s['visual_kind'] == 'photo+diagram')
durations = [s['duration_s'] for s in shots]
print(f"shots={n} total_s={plan['total_s']} ({plan['total_s']/60:.2f} min) avg_s={plan['total_s']/n:.2f} "
      f"min_s={min(durations)} max_s={max(durations)}")
print(f"templates={dict(tpl)}")
print(f"real_asset_shots={real} ({real/n:.1%}) distinct_real_photos_maps={distinct_photos} "
      f"distinct_csb_diagrams={distinct_diagrams} diagram_uses={sum(v for f,v in asset_uses.items() if f in diagram_files)} "
      f"hero_diagram_overlays={hero_diagrams}")
print(f"photo_repeats={photo_repeats} diagram_uses_over2={diagram_over} diagram_repeat_distances={sorted(distances.values())}")
print(f"slideshow_PhotoFull={tpl['PhotoFull']} ({tpl['PhotoFull']/n:.1%}) text_cards={sum(tpl[t] for t in TEXT)} "
      f"max_text_card_run={text_run} max_same_template_run={same_tpl_run}")
print(f"cameras={dict(cams)}")
print(f"unused_manifest_assets={len(man)-len(asset_uses)}: {sorted(set(man)-set(asset_uses))}")
print(f"chapters={dict(collections.Counter(s['chapter'] for s in shots))}")
for w in warns: print('WARN', w)
for e in errs: print('ERROR', e)
print('RESULT', 'FAIL' if errs else 'PASS')
sys.exit(1 if errs else 0)
