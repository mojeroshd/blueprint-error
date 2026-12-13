"""Local speech plumbing test, not research, editorial acceptance or publication.
The real production process_master and diagnostic installer are the only processors.
No TTS, cloud adapter, installation, model selection fallback or automatic retry.
"""
from pathlib import Path
import importlib.util
import importlib.metadata
import json
import math
import re
import shutil
import subprocess
import sys
from html import escape
from . import core as C, workflow as W, providers as P, remotion as A

WINDOW='Shot_TechnicalSpeech'
COMPOSITION='TechnicalSpeech'
NO_AUTHORITY={'owner_approval_created':False,'episode_acceptance':False,
              'production_authority':False,'publish_ready':False,
              'independent_review':'NOT_PERFORMED','historical_usage':'UNKNOWN_NOT_READ_OR_CHANGED'}

def regular(value):
    import locked_setup as L
    p=L.plain(value)
    if not p.is_file() or any(q.is_symlink() for q in (p,*p.parents)):
        raise C.Blocked('Existing regular local input required; links refused')
    return p.resolve()

def no_episode(path):
    # Technical output must not be written in an existing production project.
    for p in (Path(path),*Path(path).parents):
        if (p/'PROJECT.json').exists():
            raise C.Blocked('Technical test must remain outside any PROJECT.json tree')

def prerequisites(model):
    import runtime_reuse as R
    import locked_setup as L
    found=R.discover();missing=[];versions={}
    for name,expected in {'faster-whisper':'1.2.1','ctranslate2':'4.8.3','av':'16.1.0'}.items():
        try:
            versions[name]=importlib.metadata.version(name)
            if versions[name]!=expected:missing.append(name+' differs from existing documented version '+expected)
        except importlib.metadata.PackageNotFoundError:
            versions[name]='NOT_INSTALLED';missing.append(name+' is not installed')
    if model is None:missing.append('Explicit existing local ASR model directory is missing')
    else:
        try:
            digest=C.model_digest(model)
            if digest!='2d44226f8bd9e3a38b1189993616d23824a901e6f88f7c386370dbe8b449b3b5':
                missing.append('Model differs from documented base.en revision; no substitution')
        except (OSError,ValueError) as exc:missing.append(str(exc))
    if found['errors']:missing.extend(found['errors'])
    elif not found['candidates']:missing.append('No accessible owned exact render runtime')
    try:base=L.base_check()
    except (OSError,ValueError,subprocess.SubprocessError) as exc:
        base={'status':'BLOCKED','reason':str(exc)};missing.append('Exact base contract: '+str(exc))
    return {'missing':missing,'packages':versions,'runtime_locator':found,
            'base_check':base,'model_requested':str(model) if model else None,
            'network_used':False,'install_performed':False}

def process_existing(project,audio):
    """Local-only caller of the exact production core. Not a production entrypoint."""
    if project['config']['alignment']['provider']!='faster_whisper_local':
        raise C.Blocked('Technical speech test requires real offline ASR, not imported words or cloud')
    if project['config'].get('tts'):raise C.Blocked('No TTS config in technical test')
    no_episode(project['root'])
    inputs=C.alignment_inputs(project)
    plan={'technical_input_sha256':C.fingerprint({'config':project['config_sha256'],
          'source':project['source_sha256'],'audio':C.file_sha(audio),**inputs}),
          **inputs,'production_profile':'legacy-cinema@1'}
    lockfile=W.assert_unlocked(project)
    try:
        raw=Path(audio).read_bytes()
        if C.sha(raw)!=C.file_sha(audio):raise C.Blocked('Audio changed before freezing')
        lock,master=W.lock_master(project,raw,Path(audio).suffix,'imported')
        return W.process_master(project,plan,lock,master,{},None)
    finally:lockfile.unlink(missing_ok=True)

def jsx(text):
    return escape(text,quote=True).replace('{','&#123;').replace('}','&#125;')

def make_host(project,host,kit):
    """Consume actual proposal through the existing checked diagnostic installer."""
    import locked_setup as L
    host=L.plain(host)
    latest=C.read_json(project['workspace']/'latest.json')
    proposal=C.local(project['workspace'],latest['proposal'])
    timing=C.read_json(proposal/'timing.proposed.json')
    n=C.jsround(timing['audio']['duration_seconds']*project['config']['fps'])
    if n<1:raise C.Blocked('Nonpositive real audio frame count')
    data=host/'src/data';data.mkdir(parents=True)
    rows=[dict(s,composition_key=WINDOW) for s in project['spans']]
    C.atomic_json(data/'meta.json',{'fps':project['config']['fps'],
                  'run_key':project['config']['run_key'],'production_guard_version':'1.0'})
    C.atomic_json(data/'spans.json',{'spans':rows})
    C.atomic_json(data/'motion-plan.json',{'run_key':project['config']['run_key'],
        'windows':{WINDOW:{'local_duration_frames':n,'quantity_cues':[],
        'verb':{'before':'Locked local test text','action':'Reveal each text card on its acoustic cue'}}}})
    C.atomic_json(data/'cinema.json',{'windows':{WINDOW:{'transition_in':'cut','transition_frames':0}}})
    helper=kit/'SYSTEM/runtime/production/ProductionCue.tsx'
    C.atomic_bytes(host/'src/ProductionCue.tsx',helper.read_bytes(),replace=False)
    installation=A.install_diagnostic(project,host)
    clock=A.audit_clock(host,host/'src/data/timing.estimated.json')
    if clock['changed_windows'] or clock['windows_with_schedule_violations']:
        raise C.Blocked('Actual diagnostic clock is inconsistent')
    # Literal JSX is checked by the same production scanner, not a hidden data tree.
    count=len(rows);height=650/count;cards=[]
    for i,row in enumerate(rows):
        cid='technical-'+str(i)
        card=f'<div style={{{{position:"absolute",left:160,top:{230+i*height},width:1600,fontSize:40,lineHeight:1.3,color:"#f1efe7"}}}}>{jsx(row["narration"])}</div>'
        if any(c['id']==cid for c in project['config']['cues']):
            cards.append(f'<ProductionCue windowKey="{WINDOW}" cueId="{cid}">{card}</ProductionCue>')
        else:
            start=timing['spans'][i]['start_frame']
            if not 0<=start<n:raise C.Blocked('Acoustic span has no renderable frame')
            cards.append(f'<Sequence from={{{start}}} durationInFrames={{{n-start}}}>{card}</Sequence>')
    scene="import React from 'react';\nimport {AbsoluteFill,Sequence} from 'remotion';\nimport {ProductionCue} from '../ProductionCue';\n"
    scene+=f'export const {WINDOW}=()=> <AbsoluteFill style={{{{background:"#101820"}}}}><div style={{{{position:"absolute",left:160,top:100,fontSize:32,color:"#80bfff"}}}}>TECHNICAL TEST — UNVERIFIED — NOT FOR PUBLICATION</div>'+''.join(cards)+'</AbsoluteFill>;\n'
    C.atomic_bytes(host/f'src/scenes/{WINDOW}.tsx',scene.encode(),replace=False)
    entry="import React from 'react';\nimport {Composition,registerRoot} from 'remotion';\nimport {AudioFlowDiagnosticNarration} from './src/AudioFlowDiagnosticNarration';\n"
    entry+=f"import {{{WINDOW}}} from './src/scenes/{WINDOW}';\n"
    entry+=f'const Main=()=> <><{WINDOW}/><AudioFlowDiagnosticNarration enabled={{true}} final={{false}}/></>;\n'
    entry+=f'const Root=()=> <Composition id="{COMPOSITION}" component={{Main}} durationInFrames={{{n}}} fps={{{project["config"]["fps"]}}} width={{1920}} height={{1080}}/>;registerRoot(Root);\n'
    C.atomic_bytes(host/'entry.tsx',entry.encode(),replace=False)
    return {'installation':installation,'clock':clock,'frames':n,
            'seconds':timing['audio']['duration_seconds'],'fps':project['config']['fps']}

def render_host(project,host,workspace,clock):
    import locked_setup as L
    import runtime_reuse as R
    w,*_=R.verify_source(workspace)
    for name in ('package.json','pnpm-lock.yaml'):shutil.copyfile(w/'host'/name,host/name)
    shutil.copytree(w/'host/node_modules',host/'node_modules',symlinks=True,copy_function=shutil.copy2)
    if L.dependency_inventory(host)!=R.dependency_record(w):raise C.Blocked('Dependency bytes differ')
    out=project/'out';out.mkdir()
    cli=json.loads((host/'node_modules/@remotion/cli/package.json').read_bytes())['bin']['remotion']
    command=['/runtime/bin/node','/deps/@remotion/cli/'+cli,'render','entry.tsx',COMPOSITION,
             '/output/technical-speech.mp4','--codec=h264','--audio-codec=aac','--pixel-format=yuv420p',
             '--crf=20','--browser-executable=/browser/chrome','--chrome-mode=chrome-for-testing',
             '--enable-multiprocess-on-linux','--concurrency=2']
    args=L.isolated_command(host,w/'runtime',command,out,project/'dispatch.json')
    with (project/'render.log').open('x') as log:
        subprocess.run(args,env={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8'},stdout=log,
                       stderr=subprocess.STDOUT,check=True,timeout=1800)
    if 'BOUNDARY_PASS_PRIVATE_PID_PROC_ZERO_CAPS_NO_NEW_PRIVS_READONLY_NO_EXTERNAL_ROUTE' not in (project/'render.log').read_text():
        raise C.Blocked('Actual isolation marker absent; no alternate renderer')
    media=out/'technical-speech.mp4'
    probe=json.loads(subprocess.run(['/usr/local/bin/ffprobe','-v','error','-count_frames',
        '-show_streams','-of','json',str(media)],check=True,capture_output=True,text=True,timeout=120).stdout)
    C.atomic_json(out/'media-info.json',probe,replace=False)
    video=[s for s in probe['streams'] if s['codec_type']=='video']
    audio=[s for s in probe['streams'] if s['codec_type']=='audio']
    if len(video)!=1 or len(audio)!=1:raise C.Blocked('Expected exactly one video and audio stream')
    v=video[0];a=audio[0]
    if (v['width'],v['height'],v['codec_name'],v['r_frame_rate'],int(v['nb_read_frames']))!=(1920,1080,'h264',str(clock['fps'])+'/1',clock['frames']):
        raise C.Blocked('Encoded video differs from actual acoustic timeline')
    if a['codec_name']!='aac' or abs(float(a['duration'])-clock['seconds'])>max(.1,2/clock['fps']):
        raise C.Blocked('Encoded audio duration/codec differs; no listening claim')
    subprocess.run(['/usr/local/bin/ffmpeg','-v','error','-xerror','-i',str(media),'-f','null','-'],
                   check=True,capture_output=True,timeout=180)
    for frame in sorted({0,clock['frames']//2,clock['frames']-1}):
        subprocess.run(['/usr/local/bin/ffmpeg','-v','error','-ss',str(frame/clock['fps']),
            '-i',str(media),'-frames:v','1',str(out/f'frame-{frame}.png')],check=True,capture_output=True,timeout=60)
    return {'file':str(media),'sha256':C.file_sha(media),'full_decode':'PASS',
            'visual_review':'NOT_PERFORMED','listening_review':'NOT_PERFORMED'}

def run(project,spans,audio,model,intent_ref):
    import synthetic_test as S
    import locked_setup as L
    p=S.project_path(project);no_episode(p)
    if p.exists():raise C.Blocked('Fresh absent technical output required; no overwrite/retry')
    if not isinstance(intent_ref,str) or not intent_ref.startswith('current-chat:'):
        raise C.Blocked('Current chat reference required, not approval proof')
    src=regular(spans);master=regular(audio)
    rows=C.read_json(src);rows=rows.get('spans') if isinstance(rows,dict) else rows
    if not isinstance(rows,list) or not 1<=len(rows)<=4:raise C.Blocked('Short technical card scene supports one to four spans')
    source_sha=C.file_sha(src);audio_sha=C.file_sha(master)
    meta=C.probe_audio(master)
    if not 0<meta['duration_seconds']<=60:raise C.Blocked('Use existing short audio, at most sixty seconds; no clipping')
    # Parse using the real project loader below; do not modify supplied source text.
    p.mkdir(mode=0o700)
    result={'status':'TECHNICAL_TEST_INCOMPLETE',**NO_AUTHORITY,'stages':{},
        'intent_reference':intent_ref,'intent_is_authenticated':False,
        'external_requests_this_run':0,'install_performed':False,'automatic_retry':False}
    stage='input_preparation'
    try:
        source_raw=src.read_bytes();audio_raw=master.read_bytes()
        if C.sha(source_raw)!=source_sha or C.sha(audio_raw)!=audio_sha:
            raise C.Blocked('Existing input changed during preparation')
        C.atomic_bytes(p/'spans.json',source_raw,replace=False)
        C.atomic_bytes(p/('input'+master.suffix),audio_raw,replace=False)
        C.atomic_json(p/'inputs.json',{'source_file':str(src),'source_sha256':source_sha,
            'audio_file':str(master),'audio_sha256':audio_sha,'metadata':meta},replace=False)
        stage='prerequisites';pre=prerequisites(model)
        C.atomic_json(p/'prerequisites.json',pre,replace=False)
        if pre['missing']:raise C.Blocked('; '.join(pre['missing']))
        model=Path(model).resolve();before=C.model_digest(model)
        shutil.copytree(model,p/'model')
        if C.model_digest(p/'model')!=before:raise C.Blocked('Prepared model copy changed')
        cfg={'schema_version':'audioflow.project.v1','project_id':'technical-speech',
            'run_key':'RUN-20261028-technical-speech-e1','fps':30,'language':'en',
            'spans_file':'spans.json','workspace':'.audioflow',
            'alignment':{'provider':'faster_whisper_local','model_path':'model','device':'cpu','compute_type':'int8'},
            'motion':{'entry_frames':6,'min_read_frames':15},
            'cues':[{'id':'technical-'+str(i),'shot_id':r['shot_id'],'quote':r['narration'],'display':r['narration']} for i,r in enumerate(rows) if re.search(r'\d',r['narration'])]}
        C.atomic_json(p/'audio.project.json',cfg,replace=False)
        pr=C.load_project(p/'audio.project.json')
        stage='offline_model_load';result['stages'][stage]=P.local_readiness(cfg['alignment'],p)
        stage='actual_asr_exact_match_proposals'
        result['stages'][stage]=process_existing(pr,p/('input'+master.suffix))
        stage='scene_install_clock';host=p/'fixture'
        clock=make_host(pr,host,L.ROOT);result['stages'][stage]=clock
        stage='production_diagnostic_inspection';inspection=inspect_host(host,L.ROOT)
        C.atomic_json(p/'diagnostic-inspection.json',inspection,replace=False)
        if inspection['errors']:raise C.Blocked('; '.join(inspection['errors']))
        result['stages'][stage]=inspection
        stage='isolated_1080p_render_decode'
        result['stages'][stage]=render_host(p,host,pre['runtime_locator']['candidates'][0]['workspace'],clock)
        result['status']='TECHNICAL_MEDIA_CREATED_UNVERIFIED'
    except (OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError) as exc:
        result.update(status='BLOCKED_TECHNICAL_TEST',blocked_stage=stage,reason=str(exc))
    C.atomic_json(p/'technical-result.json',result,replace=False)
    return result
