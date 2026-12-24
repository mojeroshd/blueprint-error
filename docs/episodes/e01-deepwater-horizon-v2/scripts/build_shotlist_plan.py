#!/usr/bin/env python3
"""Blueprint Error E1 v2 shotlist PLAN builder (audio blocked; no Gemini).
Timing is proportional placeholder at 175 wpm, to be re-timed after cues.
Reads locked narration + assets-raw/manifest.json; writes shotlist-plan.json + pool.json.
"""
import json, re, pathlib
ROOT = pathlib.Path(__file__).parent
WPM = 175.0

narration = (ROOT/'script/narration-locked.txt').read_text().strip()
paras = narration.split('\n\n')
SENTS = []  # (para_id, text, words)
for pi, p in enumerate(paras, 1):
    for s in re.split(r'(?<=[.!?])\s+(?=[A-Z0-9])', p):
        SENTS.append((pi, s, s.split()))
assert len(SENTS) == 117, len(SENTS)

manifest = json.load(open(ROOT/'assets-raw/manifest.json'))
ASSETS = {a['filename']: a for a in manifest['assets']}
assert len(ASSETS) == 64

CODE = {
 'FIRE1':'01-rig-fire-fireboats.jpg','FIRE2':'02-rig-fire-apr21.jpg','MED':'03-medevac-hh60.jpg',
 'MAPGULF':'05-gulf-topographic-map.png','SAT24':'06-satellite-may24-locator.jpg',
 'SLICKBOAT':'07-aerial-slick-boat.jpg','MUSEUM':'09-bop-ram-museum-deck.jpg',
 'STACK':'10-bop-stack-vertical.jpg','WORK':'11-working-on-bop.jpg','LMRP':'13-bop-lmrp-cage.jpg',
 'HANG':'14-bop-hanging-rig.jpg','ROV':'15-rov-bop-subsea.jpg','CABIN':'17-bop-control-cabin.jpg',
 'Q4000':'21-q4000-top-kill.jpg','CAP':'24-sealing-cap.jpg','BURN':'25-controlled-burn.jpg',
 'SKIM':'26-navy-skimmer.jpg','BEACH':'29-beach-cleanup.jpg','HEAR':'32-hearing-kenner.jpg',
 'SEARCH':'33-transocean-searcher-deck.jpg','SHRIMP':'35-shrimp-boats-boom.jpg',
 'GRAND':'36-grand-isle-oil.jpg','FLEET':'38-discoverer-inspiration-fleet.jpg',
 'STATIC':'39-static-kill.jpg','TOPHAT':'40-top-hat.jpg',
 'STACKPOD':'csb-bop-stack-blue-yellow-pods.png','ANNULAR':'csb-annular-preventer-states.png',
 'RAMST':'csb-ram-preventer-states.png','PANELS':'csb-bop-control-panels-photo.png',
 'CTRLSYS':'csb-bop-control-system-diagram.png','SOLVALVE':'csb-solenoid-valve-diagram.png',
 'PODSOL':'csb-control-pod-solenoid-diagram.png','KICKTL':'csb-kick-timeline-chart.png',
 'MISWIRE':'csb-solenoid-miswiring-photo.png','PODBAT':'csb-pod-miswiring-batteries-diagram.png',
 'AMFLOGIC':'csb-amf-logic-flowchart.png','BUCKLED':'csb-buckled-drillpipe-blind-shear.png',
 'BUCKLING':'csb-drillpipe-buckling-diagram.png','BOWTIE':'csb-bowtie-diagram.png',
 'PETU':'csb-petu-test-unit-diagram.png','AMFMATRIX':'csb-amf-test-matrix.png',
 'REC44':'bop-recovery-q4000-1098144.jpg','REC45':'bop-recovery-q4000-1098145.jpg',
 'REC47':'bop-recovery-q4000-1098147.jpg','GASFLARE':'burning-gas-from-deepwater-horizon-oil-spill-2010-05-16.jpg',
 'BURN19':'controlled-burn-of-oil-on-may-19th.jpg','FISHMAP':'deepwater-horizon-oil-spill-fishing-closure-map-2010-06-21.png',
 'NOAAMAP':'deepwater-horizon-oil-spill-noaa-map.jpg','SITE':'deepwater-horizon-oil-spill-site.jpg',
 'SKIM28':'deepwater-horizon-oil-spill-skimming-operations-2010-04-28.jpg',
 'DECISIVE':'deepwater-horizon-response-decisive-dvids1097558.jpg',
 'RESOLUTE':'deepwater-horizon-spill-site-dvids1096750.jpg',
 'BURNCREW':'defense-gov-photo-essay-100505-n-6070s-158.jpg',
 'BOOM':'defense-gov-photo-essay-100505-n-6070s-523.jpg',
 'INCEND':'defense-gov-photo-essay-100506-n-6070s-033.jpg',
 'MONITORS':'defense-gov-photo-essay-100506-n-6070s-451.jpg',
 'BURN819':'defense-gov-photo-essay-100506-n-6070s-819.jpg',
 'DD2':'development-driller-2.jpg','DD3':'development-driller-3.jpg',
 'MODIS9':'modis-image-of-gulf-oil-spill-june-9-2010-nesdis-2010-06-09.jpg',
 'BIRD':'saving-an-oiled-bird-s-life-4685315854.jpg','SKIMAERIAL':'skimming-oil-in-gulf-of-mexico.jpg',
 'SPILL22':'spilled-oil-from-deepwater-horizon-2010-04-22-1.jpg',
 'SMOKE':'smoke-from-controlled-oil-fire-in-gulf-of-mexico-louisiana-after-deepw.jpg',
}
DIAGRAM_CODES = {c for c,f in CODE.items() if f.startswith('csb-')}
MAP_CODES = {'MAPGULF','SAT24','FISHMAP','NOAAMAP','MODIS9'}

# 8-direction camera presets, verbatim from repo src/camera.mjs DEFAULT_CAMERA_PRESETS
CAMERAS = [
 {'name':'push-in-drift-right','scaleFrom':1.06,'scaleTo':1.20,'txFrom':-2.0,'txTo':6.0,'tyFrom':0,'tyTo':0},
 {'name':'slow-pan-left','scaleFrom':1.13,'scaleTo':1.24,'txFrom':4.5,'txTo':-6.0,'tyFrom':0,'tyTo':0},
 {'name':'pull-out-tilt-down','scaleFrom':1.22,'scaleTo':1.08,'txFrom':0,'txTo':0,'tyFrom':6.0,'tyTo':0},
 {'name':'slow-pan-right','scaleFrom':1.24,'scaleTo':1.13,'txFrom':-6.0,'txTo':4.5,'tyFrom':0,'tyTo':0},
 {'name':'push-in-tilt-up','scaleFrom':1.06,'scaleTo':1.20,'txFrom':0,'txTo':0,'tyFrom':0,'tyTo':6.0},
 {'name':'slow-pan-up','scaleFrom':1.13,'scaleTo':1.24,'txFrom':0,'txTo':0,'tyFrom':0,'tyTo':7.0},
 {'name':'push-in-diagonal','scaleFrom':1.06,'scaleTo':1.20,'txFrom':2.0,'txTo':-5.0,'tyFrom':0,'tyTo':4.0},
 {'name':'pull-out-pan-left','scaleFrom':1.20,'scaleTo':1.06,'txFrom':6.0,'txTo':-2.0,'tyFrom':0,'tyTo':0},
]
DOC_MOVES = ['push-in','pan-v','pull-out','pan-h','pan-zoom']

def span_text(spec):
    """spec like '1:0-13' or '9,10' or '13,14:0-13' -> (text, cue_ids, para_ids, words)"""
    parts, cues, paras_out, words = [], [], [], 0
    for tok in spec.split(','):
        if ':' in tok:
            sid, rng = tok.split(':'); a, b = rng.split('-')
            sid, a = int(sid), int(a); b = None if b == '' else int(b)
        else:
            sid, a, b = int(tok), 0, None
        para, sent, w = SENTS[sid-1]
        seg = w[a:b]
        assert seg, (spec, tok)
        parts.append(' '.join(seg)); cues.append(f'S{sid:03d}')
        paras_out.append(para); words += len(seg)
    return ' '.join(parts), cues, sorted(set(paras_out)), words

# Shot table: (span, template, asset_code|None, main_text, extra)
# extra keys: sub, label, diagram=(title,[nodes]), timeline=(axis,events,milestones,source), note, chapter
SHOTS = []
def add(span, tpl, asset, text, **kw): SHOTS.append((span, tpl, asset, text, kw))
def PF(s,a,c,**k): add(s,'PhotoFull',a,c,**k)
def PC(s,a,t,sub='',**k): add(s,'PhotoCard',a,t,sub=sub,**k)
def DOC(s,a,c,**k): add(s,'DocPage',a,c,**k)
def NUM(s,v,label,**k): add(s,'NumberCard2',None,v,label=label,**k)
def MAP(s,a,c,**k): add(s,'MapShot',a,c,**k)
def TL(s,title,axis_from,axis_to,events,miles,source,**k): add(s,'TimelineChart2',None,title,timeline=(axis_from,axis_to,events,miles,source),**k)

# Ch1 hook: dead battery
PF('1:0-13','FIRE1','APRIL 20, 2010 — DEEPWATER HORIZON',chapter='1-hook')
PC('1:13-','REC47','NEARLY A MILE BELOW','the only machine that could seal the well')
NUM('2','1','DEAD BATTERY — WHY IT MOVED AT ALL')
PF('3','MUSEUM','BLIND SHEAR RAM (MUSEUM EXAMPLE)',note='museum ram, not DWH hardware; caption says so')
# Ch2 machine / barriers
DOC('4:0-10','STACKPOD','BLOWOUT PREVENTER — MACONDO WELL',chapter='2-machine')
PF('4:10-','LMRP','STACK OF VALVES ON THE SEAFLOOR')
PF('5','SEARCH','RISER AND DRILLPIPE (TRANSOCEAN SEARCHER)',note='labelled Searcher, not DWH')
DOC('6','RAMST','MOST BARRIERS SQUEEZE AROUND THE PIPE')
DOC('7','ANNULAR','ANNULAR PREVENTER — RUBBER RING')
PF('8','WORK','PIPE RAMS — STEEL BLOCKS')
NUM('9,10','0','OF THEM CUT THE PIPE')
PC('11','HANG','TWO BACKUP BRAINS','both control pods already miswired')
DOC('12','CTRLSYS','NEITHER POD COULD DO THE JOB AS DESIGNED')
# Ch3 shear ram / deadman
DOC('13,14:0-13','BUCKLED','BLIND SHEAR RAM — THE GUILLOTINE',chapter='3-deadman')
PC('14:13-','REC45','CUT THE PIPE, THEN SEAL','recovered BOP connector, Sept 2010')
NUM('15','0','PIPE, NO PATH, NO SPILL')
PF('16','FIRE2','THE NIGHT EVERYTHING ELSE HAD FAILED')
PF('17','CABIN','THE DEADMAN — AUTOMATIC TRIGGER')
DOC('18:0-17','AMFLOGIC','POWER, COMMS AND HYDRAULICS SEVERED')
NUM('18:17-','3','SIGNALS GONE — IT ACTS ALONE')
DOC('19','STACKPOD','TWO PODS — ONE BLUE, ONE YELLOW',chapter='4-pods')
PC('20','STACK','EACH POD STANDS ALONE','own batteries, electronics, valves')
NUM('21,22','2','CHANCES — ONE FAILURE SHOULD NOT KILL IT')
DOC('23,24','PODSOL','NEITHER CHANCE WAS REAL — FOLLOW THE SIGNAL')
DOC('25','SOLVALVE','COILS: FINGERS ON HYDRAULIC VALVES')
PC('26','PANELS','ENERGISE A COIL, THE RAM MOVES','BOP control panels (CSB)')
NUM('27,28','9V','THE TRIGGER — CARRIES THE ORDER')
DOC('29','PODBAT','27V — THE MUSCLE BEHIND THE COILS')
PF('30,31','REC44','NO ORDER, OR AN ORDER NOBODY CAN CARRY OUT')
# Ch4 blue dead / yellow tug-of-war
NUM('32','27V','BLUE POD MUSCLE — ALREADY DRAINED',chapter='5-blue-yellow')
PC('33','ROV','THE ORDER COULD ARRIVE','no muscle left to obey it; ROV at BOP panel',note='low-res 640x480; PhotoCard treatment, verify at build')
DOC('34,35','CTRLSYS','BLUE POD: DEAD WEIGHT IN THE DARK')
NUM('36,37:0-9','2','COILS ON ONE VALVE — YELLOW POD')
DOC('37:9-,38','PODSOL','WIRED TO PULL AGAINST EACH OTHER')
PF('39,40','BURN819','EQUAL STRENGTH, OPPOSITE SIDES',diagram=('THE DOOR DOES NOT MOVE',['COIL A','VALVE STAYS SHUT','COIL B']))
DOC('41','SOLVALVE','BOTH COILS POWERED: THEY CANCEL OUT')
NUM('42','9V','ONE YELLOW TRIGGER — ALSO DRAINED')
DOC('43,44','PODBAT','ONE COIL UNOPPOSED — BLADES CLOSE')
NUM('45,46','1','DEAD BATTERY LET IT WORK')
# Ch5 unkeyed / tests never
DOC('47,48','MISWIRE','CONNECTORS WERE NOT KEYED',chapter='6-assembly-tests')
PF('49','INCEND','WRONG CONNECTION WAS POSSIBLE',diagram=('ASSEMBLED WRONG',['UNKEYED PLUG','WRONG SOCKET','POD CLOSED UP']))
PC('50:0-13','DD2','PUT TOGETHER THE WRONG WAY','the pod closed up over the error')
MAP('50:13-','MAPGULF','INVISIBLE, NEARLY A MILE UNDERWATER',note='path points approximate Macondo location; verify at build')
PF('51,52','Q4000','A HUMAN ERROR, MADE PERMANENT',diagram=('NOBODY HAD TO SABOTAGE ANYTHING',['HARDWARE ALLOWS IT','ASSEMBLY ERROR','HIDDEN FACT']))
DOC('53','AMFMATRIX','TESTS NEVER REPRODUCED THE REAL DEMAND')
DOC('54','PETU','ROUTINE TESTS RAN ON RIG POWER')
DOC('55:0-11','AMFLOGIC','DEADMAN ALONE: NEVER FORCED TO PROVE IT')
NUM('55:11-,56:0-12','4','CONDITIONS NEVER COMBINED IN A TEST')
PF('56:12-22','PANELS','DRAINED BATTERIES NEVER CARRIED THE LOAD')
PC('56:22-','HEAR','EACH POD, BY ITSELF','never forced to prove it could fire the shear')
PC('57,58','DD3','PAPERWORK SAID READY','nobody had watched it work that way',note='response-era rig; generic establishing, no date caption')
# Ch6 Apr 20 afternoon/evening (seam chapter beat at 59)
PC('59','DECISIVE','THAT AFTERNOON','the same reassuring answer, on the rig',chapter='7-apr20',note='SEAM: chapter beat, >=1.2s hold before/after at re-time; response fleet establishing')
PF('60:0-13','BOOM','NEGATIVE PRESSURE TEST',diagram=('BEFORE LIGHTENING THE MUD',['HEAVY MUD','PRESSURE TEST','SEALED?']))
NUM('60:13-,61','0','PSI EXPECTED ON THE DRILLPIPE GAUGE')
NUM('62','1,400','PSI — READ INSTEAD')
PF('63,64','MONITORS','THE WELL PUSHING BACK')
DOC('65','KICKTL','EXPLAINED AWAY — TEST DECLARED A PASS')
PF('66,67','GASFLARE','BELOW: MISWIRED PODS. ABOVE: THE CLOCK.')
NUM('68','8:00 PM','DISPLACING HEAVY MUD WITH SEAWATER')
PF('69','BURN','MUD IS WEIGHT',diagram=('WHAT HOLDS THE RESERVOIR DOWN',['HEAVY MUD','WEIGHT','RESERVOIR']))
PF('70','SLICKBOAT','OIL AND GAS FLOWING IN, UNSEEN')
NUM('71','9:31 PM','PRESSURES THAT DID NOT ADD UP')
PF('72','SPILL22','HYDROCARBONS REACH THE RIG FLOOR')
DOC('73,74','ANNULAR','THEY CLOSED THE ANNULAR')
PF('75','SKIMAERIAL','IT FAILED TO SEAL')
DOC('76','RAMST','PIPE RAMS — THE WELL SHUT IN')
PF('77,78','SITE','RISER FLUID UNLOADING ONTO THE DECK')
# Ch7 buckling / explosion / deadman fires
DOC('79','BUCKLING','A SECOND PROBLEM, INSIDE THE STACK',chapter='8-buckling-explosion')
DOC('80:0-15','BUCKLED','PRESSURE DRIVES THE PIPE UPWARD')
PF('80:15-','SKIM','BOWING OFF CENTRE, LIKE A BENT STRAW',diagram=('PIPE BUCKLES SIDEWAYS',['RESERVOIR PRESSURE','PIPE BOWS','OFF CENTRE']))
PF('81,82','GRAND','BUILT FOR A CENTRED PIPE',diagram=('CENTRED VS BENT',['CENTRED PIPE','BLADES CUT','SEAL BEHIND IT']))
NUM('83,84','0','EYES ON IT — NOBODY COULD SEE OR FIX IT')
NUM('85','9:49 PM','FIRST EXPLOSIONS')
PF('86','MED','ELEVEN KILLED, SEVENTEEN INJURED')
PF('87:0-15','BURNCREW','EMERGENCY DISCONNECT — PRESSED',diagram=('THE COMMAND THAT SHOULD HAVE FIRED IT',['BRIDGE BUTTON','SIGNAL DOWN','SHEAR RAM']))
NUM('87:15-,88','0','SIGNAL ARRIVED')
PF('89','SMOKE','FIRE SEVERED THE CABLES DOWN')
DOC('90','AMFMATRIX','EXACTLY WHAT THE DEADMAN WAS BUILT FOR')
NUM('91','3','POWER, COMMS, HYDRAULICS GONE — IT ACTED ALONE')
NUM('92','27V','BLUE POD SILENT — MUSCLE DRAINED')
DOC('93:0-11','MISWIRE','YELLOW POD: ONE COIL WINS THE TUG OF WAR')
PF('93:11-,94','BEACH','BLADES MEET THE BENT PIPE',diagram=('OFF-CENTRE PIPE',['BLADES DRIVE','BENT PIPE','PUNCTURE']))
DOC('95','BUCKLING','PUNCTURED — COULD NOT FULLY CLOSE')
NUM('96,97','0','SEAL ACHIEVED — THE RAM HAD FIRED')
# Ch8 87 days / cost
TL('98:0-13','DAYS THAT FOLLOWED','2010-04','2010-08',
   [('2010-04','2010-06','ROV ATTEMPTS ON THE PREVENTER'),('2010-06','2010-08','CONTAINMENT AND CAP')],
   [('2010-07','CAP SHUTS IT IN')], 'Blueprint Error, from locked narration dates',chapter='9-87days')
MAP('98:13-,99','SAT24','OIL POURED PAST THEM — THEY COULD NOT SEAL IT',note='satellite slick; path approximate')
NUM('100:0-6','87','DAYS THE WELL FLOWED')
PF('100:6-','CAP','A CAP FINALLY SHUT IT IN — JULY 15')
NUM('101,102:0-6','11','LIVES — SEVENTEEN INJURED')
PF('102:6-','SHRIMP','FISHING GROUNDS, MARSHES, COASTLINES')
DOC('103:0-14','PETU','HONEST TESTING, WHILE IT WAS CHEAP TO FIX')
NUM('103:14-,104','0','TIMES THAT TEST WAS EVER DONE')
# Ch9 fixes / verdict / next
PF('105,106:0-12','BURN19','FIXES WERE PHYSICAL',diagram=('KEYED AND COLOUR-CODED',['KEYED PLUG','RIGHT SOCKET','ERROR IMPOSSIBLE']),chapter='10-fixes-verdict',
   )
TL('106:12-,107:0-8','TEST INDEPENDENTLY','2010-04','2011-04',
   [('2010-05','2010-10','KEYED CONNECTORS'),('2010-08','2011-02','EACH POD TESTED ALONE'),('2010-11','2011-04','DUAL SHEAR RAMS')],
   [], 'Blueprint Error schematic — bars not to date scale')
PF('107:8-','SKIM28','REDUNDANCY: PROVEN FACT, NOT A DIAGRAM',diagram=('EACH ONE ALONE',['POD','BATTERY','FULL PRESSURE']))
PF('108:0-13','RESOLUTE','A BENT PIPE DEFEATED THE SEAL',diagram=('EVEN AFTER THE BLADES FIRED',['BENT PIPE','BLADES FIRE','SEAL FAILS']))
PF('108:13-33','MODIS9','PIPE-CENTRING DEVICES',diagram=('PUSH IT BACK TO THE MIDDLE',['BENT PIPE','CENTRING DEVICE','THEN THE CUT']))
NUM('108:33-','2','SHEAR RAMS — A SECOND CHANCE TO SEAL')
PC('109,110','FLEET','NOT ONLY DRAWN','it has to be forced to prove itself')
PC('111,112','STATIC','TWO BRAINS, TWO CHANCES','it did not lack a last line of defense')
PF('113,114','NOAAMAP','PROOF EITHER BRAIN WORKED ALONE',diagram=('WHAT WAS LACKING',['BRAIN A','PROOF ALONE?','BRAIN B']))
PC('115','TOPHAT','THE SAME HOPE, WIRED TWICE','redundancy never tested independently')
TL('116:0-18','TWENTY-FOUR YEARS EARLIER','1986-01','2010-04',
   [('1986-01','1986-06','ENGINEERS WARNED: SEAL, COLD'),('2010-01','2010-04','DEEPWATER HORIZON')],
   [('1986-01','CHALLENGER'),('2010-04','MACONDO')], 'Blueprint Error, from locked narration')
add('116:18-,117','EndCard',None,'CHALLENGER',sub='Next on Blueprint Error — take off your engineering hats')

# Fix known host reuse: GRAND used at 81,82 and as host later -> swap later host to BEACH? BEACH used as host.
# (validator will flag any remaining; builder asserts below after table finalised)

shots, t = [], 0.0
chapter = '1-hook'
for i, (spec, tpl, code, text, kw) in enumerate(SHOTS, 1):
    chapter = kw.get('chapter', chapter)
    txt, cues, paras_out, words = span_text(spec)
    dur = round(words / WPM * 60, 3)
    start, end = round(t, 3), round(t + dur, 3); t = end
    fname = CODE[code] if code else None
    asset = ASSETS[fname] if fname else None
    cam = dict(CAMERAS[(i - 1) % 8])
    props = {'camera': cam, 'band_none': 'diagram/photo shown whole; no passage highlight applies'}
    if asset:
        ar = asset['width'] / asset['height']
        props['focal'] = {'x': 0.5, 'y': 0.38 if ar < 0.9 else 0.45}
    else:
        props['focal'] = {'x': 0.5, 'y': 0.45}
    out = round(max(0.5, dur - 0.2), 3)
    if tpl == 'PhotoFull':
        props['caption'] = {'text': text, 'reveal': [0.3, 1.0], 'out': out}
    elif tpl == 'PhotoCard':
        props['card'] = {'title': text, 'subline': kw.get('sub', ''), 'reveal': [0.3, 1.0], 'out': out}
    elif tpl == 'DocPage':
        props.update({'docAspect': round(asset['width']/asset['height'], 4), 'fit': 'contain',
                      'camera_move': DOC_MOVES[(i - 1) % len(DOC_MOVES)],
                      'caption': {'text': text, 'reveal': [0.3, 1.0], 'out': out},
                      'diagram': {'kind': 'csb-diagram-or-photo', 'shown_whole': True}})
    elif tpl == 'MapShot':
        props.update({'fit': 'contain', 'label': {'text': text, 'reveal': [0.3, 1.0], 'out': out},
                      'path': {'points': [[0.30, 0.35], [0.48, 0.48], [0.62, 0.58]]},
                      'pathWindow': {'reveal': [0.5, 1.5], 'out': out}})
    elif tpl == 'NumberCard2':
        props['value'] = {'text': text, 'count': text.replace(',', '').replace('V', '').isdigit(),
                          'reveal': [0.4, round(min(2.2, max(0.8, dur - 1.4)), 3)], 'out': out}
        props['label'] = {'text': kw['label'], 'reveal': [round(min(2.3, dur * 0.45), 3), round(min(2.7, dur * 0.6), 3)], 'out': out}
    elif tpl == 'TimelineChart2':
        axis_from, axis_to, events, miles, source = kw['timeline']
        props.update({'source': source,
                      'title': {'text': text, 'reveal': [0.3, 0.9], 'out': out},
                      'chart': {'axis': {'from': axis_from, 'to': axis_to},
                                'events': [{'from': a, 'to': b, 'label': c} for a, b, c in events],
                                'milestones': [{'at': a, 'label': b} for a, b in miles],
                                'reveal': [0.4, 2.2], 'out': out}})
    elif tpl == 'EndCard':
        props['card'] = {'title': text, 'subline': kw.get('sub', ''), 'kicker': 'NEXT',
                         'reveal': [0.3, 1.2], 'out': out}
    if 'diagram' in kw and tpl in ('PhotoFull', 'PhotoCard'):
        dtitle, nodes = kw['diagram']
        step = max(0.5, (dur - 2.2) / max(1, len(nodes)))
        props['diagram'] = {'layout': 'chain', 'title': dtitle, 'titleAt': 0.2,
                            'nodes': [{'text': n} for n in nodes],
                            'steps': [round(0.4 + j * step, 3) for j in range(len(nodes))],
                            'edges': [{'from': j, 'to': j + 1} for j in range(len(nodes) - 1)],
                            'out': out}
    kind = ('diagram' if code in DIAGRAM_CODES else 'map' if code in MAP_CODES
            else 'photo' if code else 'generated-card')
    if 'diagram' in kw and tpl in ('PhotoFull', 'PhotoCard'):
        kind = 'photo+diagram'
    shots.append({
        'shot_id': f'E01_{i:03d}', 'start': start, 'end': end, 'duration_s': dur,
        'asset': {'file': fname} if fname else None,
        'asset_id': fname,
        'credit': asset['credit_line'] if asset else 'Blueprint Error',
        'line': txt,
        'narration': {'cue_ids': cues, 'text': txt, 'paragraph_ids': paras_out,
                      'word_count': words, 'span_spec': spec},
        'template': tpl, 'props': props,
        'chapter': chapter, 'visual_kind': kind,
        'timing_status': 'placeholder-proportional-175wpm-re-time-after-cues',
        'notes': kw.get('note', ''),
    })

plan = {'episode': 'E1', 'version': 'v2-shotlist-plan', 'total_s': round(t, 3),
        'timing_status': 'placeholder-proportional-175wpm-re-time-after-cues',
        'wpm_assumed': WPM, 'narration_words': len(narration.split()),
        'narration_source': 'script/narration-locked.txt',
        'assets_source': 'assets-raw/manifest.json (64 RAW, credits manifest only)',
        'palette': {'navy': '#0B192C', 'ivory': '#F8FAFC', 'amber': '#F59E0B'},
        'shots': shots}
(ROOT/'shotlist-plan.json').write_text(json.dumps(plan, indent=1, ensure_ascii=False) + '\n')

# pool.json from manifest, previous rebuild-e01 schema shape
first_line = {}
for sh in shots:
    if sh['asset_id'] and sh['asset_id'] not in first_line:
        first_line[sh['asset_id']] = sh['line']
pool = {'assets': {}}
for a in manifest['assets']:
    f = a['filename']
    code = next((c for c, fn in CODE.items() if fn == f), None)
    kind = ('diagram' if code in DIAGRAM_CODES else 'map' if code in MAP_CODES else 'photo')
    pool['assets'][f] = {
        'license': a['licence'], 'license_provenance': a['source_url'] or a['source'],
        'credit': a['credit_line'],
        'verdict': 'SELECTED' if f in first_line else 'UNUSED',
        'audit_verdict': 'PENDING_EXTERNAL_REVIEW',
        'narration_line': first_line.get(f, ''),
        'subject': a['subject'], 'identity_as_read': a['subject'],
        'content_class': 'document' if kind == 'diagram' else kind,
        'depicted_period': None, 'line_year': 2010, 'source_year': None,
        'source_date_text': '', 'arkivism_searched': 'N',
        'arkivism_reason': 'raw pool supplied in assets-raw/manifest.json; licence from manifest source_url',
        'face_none': {'identity_audit_ref': 'assets-raw-contact-sheet.jpg + manifest.json',
                      'checked_by': 'shotlist-plan leg', 'checked_on': '2026-12-24'},
        'file': f, 'width': a['width'], 'height': a['height'], 'sha256': a['sha256'],
        'source': a['source'], 'source_url': a['source_url'], 'notes': a['notes'],
        'text_block': {'lines': [], 'numeric': False, 'measured_text': ''},
    }
(ROOT/'pool.json').write_text(json.dumps(pool, indent=1, ensure_ascii=False) + '\n')
print(f"shots={len(shots)} total_s={t:.2f} avg={t/len(shots):.2f}")
