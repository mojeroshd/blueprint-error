"""Existing owner-audio route to the frozen accepted-timing evidence contract.
No provider call, web-app change, ASR, synthesis, trimming or timing correction.
"""
from front_common import *

def validate_span_shots(spans, shots, timing_shots):
 """Enforce the sentence-span/shot contract once actual timing is available."""
 from decimal import Decimal, InvalidOperation
 require(isinstance(spans,list) and spans and isinstance(shots,list) and isinstance(timing_shots,list)
         and len(spans)==len(shots)==len(timing_shots),'Span/shot count mismatch')
 seen=set()
 for span,shot,timed in zip(spans,shots,timing_shots):
  require(all(isinstance(x,dict) for x in (span,shot,timed)),'Invalid span/shot record')
  sid=span.get('shot_id'); text=span.get('narration')
  require(isinstance(sid,str) and sid and sid not in seen,'Missing or duplicate span ID')
  seen.add(sid)
  require(isinstance(text,str) and text and sid==shot.get('shot_id')==timed.get('shot_id')
          and text==shot.get('text')==timed.get('narration'),'Spans and shots differ in identity, order, or narration: '+sid)
  a,b=timed.get('start_seconds'),timed.get('end_seconds')
  require(type(a) in (int,float) and type(b) in (int,float),'Invalid span timing: '+sid)
  try:
   start,end=Decimal(str(a)),Decimal(str(b))
   require(start.is_finite() and end.is_finite() and end>start,'Invalid span timing: '+sid)
   require(end-start<=Decimal('30'),'Span exceeds 30 seconds: '+sid)
  except InvalidOperation: raise ValueError('Invalid span timing: '+sid) from None

def intake(root,package):
 from audioflow import owner_audio as O
 # Frozen handoff v1 preserves the original owner timing, never reconstructs it.
 for n in ('narration_master.wav','words.json'):
  safe(root,package+'/'+n)
 origin=O.audio_origin(root,safe(root,package+'/narration_master.wav'))
 if origin != 'kit_synthesis': safe(root,package+'/timing.json')
 c=project(root)
 from front_text import short_spans
 script=safe(root,c['front_draft']['directory']+'/script.md')
 spans=load(safe(root,'AUDIO_HANDOFF/spans.json')).get('spans')
 require(spans==short_spans(root,script)['spans'],'Spans differ from reviewed sentence-level script')
 shots=load(safe(root,'AUDIO_HANDOFF/NARRATION_SHOTS.json')).get('shots')
 timing_path=safe(root,package+'/timing.json',False)
 if timing_path.is_file():
  timing=load(timing_path);validate_span_shots(spans,shots,timing.get('shots'))
 else: require(origin=='kit_synthesis','Owner-supplied timing is required')
 source=safe(root,package+'/words.json');raw=source.read_bytes()
 if origin=='kit_synthesis': require(load(source).get('audio_sha256')==sha(safe(root,package+'/narration_master.wav').read_bytes()),'ASR words not bound to synthesized master')
 dest=safe(root,c['host']+'/src/data/words.json',False)
 if dest.exists():require(dest.read_bytes()==raw,'Existing host words conflict; do not replace accepted timing evidence')
 result=O.intake(root,package=package)
 if result['status']=='PASS':
  require(sha(source.read_bytes())==sha(raw),'Owner words changed during intake');atomic(dest,raw);require(sha(dest.read_bytes())==sha(raw),'Owner words copy verification failed')
 return result

def confirm(root,message=None,results=None,all_pass=False,timing_report=None):
 from audioflow import owner_audio as O
 import workflow_state as W
 root=Path(root)
 if timing_report or (not results and not all_pass and (root/'audio/owner/timing_report.json').is_file()):
  return O.confirm(root,message=message,timing_report=timing_report)
 # Preserve the existing real manual listening route, but also produce the exact
 # source report hashed by frozen schema v1. Never mark an unprovided answer PASS.
 require(isinstance(message,str) and message.strip(),'Actual verbatim owner listening answer required')
 cps=load(safe(root,'audio/LISTENING_CHECKPOINTS.json'))['checkpoints'];ids=[q['id'] for q in cps]
 require(len(ids)==len(set(ids)),'Duplicate listening checkpoint identity')
 answers={i:{'result':'PASS'} for i in ids} if all_pass else load(results) if results else None
 require(isinstance(answers,dict) and set(answers)==set(ids),'Every actual listening checkpoint must have an owner answer')
 normalized={k:({'result':v} if isinstance(v,str) else v) for k,v in answers.items()}
 require(all(isinstance(v,dict) and v.get('result') in ('PASS','FAIL') for v in normalized.values()),'Each actual answer is PASS or FAIL')
 raw_timing=safe(root,'audio/owner/timing.json');master=safe(root,'audio/owner/narration_master.wav')
 report={'schema':'timeledger.owner-listening-source.v1','timing_json_sha256':sha(raw_timing.read_bytes()),'master_audio_sha256':sha(master.read_bytes()),'verbatim_owner_message':message,'origin':'actual manual checkpoint answer, converted to existing timing report contract; not automatic or authenticated review','checkpoints':[{**q,'owner_result':normalized[q['id']]['result'],'review_status':'ok' if normalized[q['id']]['result']=='PASS' else 'off','offset_seconds':normalized[q['id']].get('offset_seconds',0)} for q in cps]}
 raw=encode(report);folder='FRONT/listening-'+sha(raw);publish_dir(root/folder,{'timing_report.json':raw})
 return O.confirm(root,message=message,timing_report=root/folder/'timing_report.json')


def _v31_audio_witnessed(root):
 c=project(root);folder=c.get('front_draft',{}).get('directory')
 packet=load(safe(root,folder+'/OWNER_REVIEW_PACKET.json')) if folder else {}
 return c.get('front_gate_model')=='v31' or bool(list((Path(root)/'FRONT').glob('v31-text-approval-*'))) or 'v31_shots' in packet

def asr_plan(root, package, config):
 from audioflow import groq_acquisition as GA, owner_audio as O
 root=Path(root);c=project(root)
 O._state_ok(root,{'WAITING_OWNER_AUDIO'})
 cfg=load(safe(root,config));master=safe(root,package+'/narration_master.wav')
 safe(root,'AUDIO_HANDOFF/NARRATION_EXPORT.json')
 import workflow_state as W
 fps=O._fps(root,c.get('host','04_REMOTION_EPISODE')); tolerance=W.policy()['alignment'].get('frame_tolerance',1)
 return GA.plan(master,cfg,c.get('language','en'),fps=fps,frame_tolerance=tolerance)

def asr_run(root,package,config,confirm):
 from audioflow import groq_acquisition as GA, providers as P
 from audioflow.core import atomic_bytes
 from front_safety import require_legacy_audio_plan
 root=Path(root);c=project(root);expected=asr_plan(root,package,config)
 require(confirm==expected['consent_sha256'],'Exact current ASR plan consent hash required')
 require(not _v31_audio_witnessed(root),'V3.1 projects must use v31-run')
 grant=require_legacy_audio_plan(root,confirm)
 def guarded_send(url,headers,body):
  require(require_legacy_audio_plan(root,confirm)==grant,'Audio consent changed before provider request')
  require(asr_plan(root,package,config)==expected,'ASR plan changed before provider request')
  return P.request(url,headers,body)
 target=safe(root,package+'/words.json',False)
 require(not target.exists(),'Existing owner words must not be overwritten')
 master=safe(root,package+'/narration_master.wav');cfg=load(safe(root,config))
 work=safe(root,'FRONT/asr-work',False)
 result=GA.acquire(master,cfg,c.get('language','en'),work,confirm,fps=expected['fps'],frame_tolerance=expected['frame_tolerance'],send=guarded_send)
 require(result['audio_sha256']==sha(master.read_bytes()),'Master changed during acquisition')
 atomic_bytes(target,encode(result),replace=False)
 return {'status':'WORDS_ACQUIRED_UNVERIFIED','words_file':str(target.relative_to(root)),
         'master_sha256':result['audio_sha256'],'word_count':len(result['words']),
         'requests_maximum':expected['external_requests'][0]['maximum_requests'],'alignment_status':'UNVERIFIED'}


def synthesis_ceiling(root):
 """The planned-main synthesis ceiling: exactly 2 from
 E20 (owner 2026-12-12, two-part narration). Closed
 packets are hash-only and never re-planned. `root` is
 kept for call-site compatibility."""
 return 2


def _locked_tts_parts(root, script):
 from audioflow import owner_audio as O
 from front_text import tts_parts, clean
 _, rows=O._chunks(script)
 original=tts_parts(rows,max_requests=synthesis_ceiling(root))
 require(load(safe(root,'AUDIO_HANDOFF/TTS_REQUEST_PLAN.json'))==original,'TTS plan differs from locked narration')
 clean_rows=[(sid,clean(text)) for sid,text in rows]
 texts=[text for _,text in clean_rows]
 if original['requests']==1:
  parts=['\n\n'.join(texts)+'\n']
 else:
  index=next(i for i,(sid,_) in enumerate(clean_rows) if sid==original['boundary_before'])
  parts=['\n\n'.join(texts[:index])+'\n\n','\n\n'.join(texts[index:])+'\n']
 return original,parts


def auto_plan(root, max_asr_requests=10):
 """Bind the locked export, both providers and request ceilings before synthesis."""
 require(0 < max_asr_requests <= 10,'ASR hard cap is 10 requests per run')
 from audioflow import owner_audio as O, providers as P
 from audioflow.core import fingerprint
 import workflow_state as W
 root=Path(root).resolve();c=project(root)
 O._state_ok(root,{'AUDIO_PLAN_PENDING'})
 script=safe(root,c['authoritative']['script']['file'])
 lock=O._verify_text_lock(script)
 export=load(safe(root,'AUDIO_HANDOFF/NARRATION_EXPORT.json'))
 route=load(safe(root,'AUDIO_HANDOFF/AUDIO_ROUTE.json'))
 require(route.get('route')=='gemini_tts_groq_whisper' and route.get('narration_export_sha256')==sha(safe(root,'AUDIO_HANDOFF/NARRATION_EXPORT.json').read_bytes()),'Automatic route must be selected and bound at export; no fallback')
 require(export['script_sha256']==sha(script.read_bytes()) and export['text_lock']==lock,'Narration export or Text Lock changed')
 narration=safe(root,'AUDIO_HANDOFF/NARRATION_SCRIPT.txt').read_bytes()
 require(export['narration_sha256']==sha(narration),'Narration export changed')
 expected,parts=_locked_tts_parts(root,script)
 require(''.join(parts).encode()==narration,'TTS plan differs from narration export')
 ceiling=synthesis_ceiling(root)
 require(type(max_asr_requests) is int and max_asr_requests>0,'Explicit positive ASR request ceiling required')
 policy=W.policy();tts=policy.get('synthesis',{});align=policy.get('alignment',{})
 require(policy.get('synthesis_enabled') is True,'Automatic synthesis disabled in channel policy')
 P.validate_tts_config(tts)
 require(tts['model']=='gemini-3.8-flash-tts' and tts['voice']=='Charon' and tts.get('style')=='Investigative, conversational','Channel voice/model/style mismatch')
 from audioflow.groq_acquisition import _config
 asr={k:align.get(k) for k in ('provider','model','api_key_env','free_only')};_config(asr,c.get('language','en'))
 require(0<len(parts)<=5 and all(len(x)<=tts['max_characters_per_request'] for x in parts),'TTS plan exceeds the five-request limit')
 require(len(parts)<=ceiling,'TTS plan has '+str(len(parts))+' part(s); the synthesis ceiling for this project is '+str(ceiling)+' (v2.12 item 6, Decision 4)')
 md=load(safe(root,'AUDIO_HANDOFF/speech_metadata.json'))
 require(md.get('voice')==tts['voice'] and md.get('style')==tts['style'],'Locked voice metadata differs from policy')
 plan={'schema':'timeledger.auto-audio-plan.v1','project_id':c['authorization_origin']['project_id'],
       'synthesis_requests_maximum':ceiling,
       'export_sha256':sha(safe(root,'AUDIO_HANDOFF/NARRATION_EXPORT.json').read_bytes()),
       'narration_sha256':sha(narration),'route_sha256':sha(safe(root,'AUDIO_HANDOFF/AUDIO_ROUTE.json').read_bytes()),'parts_sha256':sha(encode(expected)),'synthesis_text_sha256':sha(encode(parts)),
       'alignment_policy':align,'aliases_sha256':sha(encode(W.aliases(root))),
       'tts':tts,'alignment':asr,'language':c.get('language','en'),
       'fps':O._fps(root,c.get('host','04_REMOTION_EPISODE')),
       'frame_tolerance':align.get('frame_tolerance',1),
       'external_requests':[{'provider':'gemini_interactions_tts','maximum_requests':len(parts)},
                            {'provider':'groq_whisper','maximum_requests':max_asr_requests}],
       'automatic_retry':False,'free_only':True}
 plan['consent_sha256']=fingerprint(plan)
 return plan


def auto_run(root, confirm, max_asr_requests=10, send=None):
 require(0 < max_asr_requests <= 10,'ASR hard cap is 10 requests per run')
 """Execute one approved automatic plan through the existing intake/alignment gates."""
 from audioflow import core as C, workflow as W, providers as P, groq_acquisition as G, owner_audio as O
 root=Path(root).resolve();plan=auto_plan(root,max_asr_requests)
 require(confirm==plan['consent_sha256'],'Exact current automatic audio plan consent required')
 from front_safety import require_legacy_audio_plan
 v31=_v31_audio_witnessed(root)
 if v31:
  from v31_gate_receipts import require_shot_receipt
  from v31_content_audio import _require_audio_authority, plan as witness_plan
  text=require_shot_receipt(root);grant=_require_audio_authority(root,text);record=witness_plan(root,max_asr_requests)
  require(record['plan_sha256']==confirm,'Current v3.1 plan differs from witnessed audio plan')
 else:grant=require_legacy_audio_plan(root,confirm)
 def guarded_send(url,headers,body):
  if v31:
   require(require_shot_receipt(root)==text and _require_audio_authority(root,text)==grant,'Audio consent or text receipt changed before provider request')
   require(witness_plan(root,max_asr_requests)==record,'Witnessed audio plan changed before provider request')
  else:
   require(require_legacy_audio_plan(root,confirm)==grant,'Audio consent changed before provider request')
   require(auto_plan(root,max_asr_requests)==plan,'Audio plan changed before provider request')
  return (send or P.request)(url,headers,body)
 script=safe(root,project(root)['authoritative']['script']['file'])
 _,parts=_locked_tts_parts(root,script)
 rows=[{'shot_id':'part-'+str(i+1),'narration':text} for i,text in enumerate(parts)]
 tts={**plan['tts'],'turn_groups':[[r['shot_id']] for r in rows]}
 cfg={'tts':tts,'alignment':plan['alignment'],'stitch':{'gap_ms':0}}
 work=safe(root,'FRONT/auto-work',False)
 audio_project={'root':root,'workspace':work,'config':cfg,'spans':rows,'source_sha256':C.fingerprint(rows)}
 secrets=C.read_private_env(None,{tts['api_key_env'],plan['alignment']['api_key_env']})
 lock=W.assert_unlocked(audio_project)
 try:
  raw,stitch=W.synthesize(audio_project,secrets,guarded_send,max_requests=plan['synthesis_requests_maximum'])
  master_lock,master=W.lock_master(audio_project,raw,'.wav','tts')
  stitch_path=work/'stitch-record.json'
  if stitch_path.exists(): require(load(stitch_path)==stitch,'Synthesis stitch record changed')
  else: C.atomic_json(stitch_path,stitch,replace=False)
 finally:
  lock.unlink(missing_ok=True)
 package=safe(root,'FRONT/AUTO_AUDIO/narration_master.wav',False)
 if package.exists(): require(package.read_bytes()==raw,'Existing automatic master conflicts; no replacement')
 else: C.atomic_bytes(package,raw,replace=False)
 require(auto_plan(root,max_asr_requests)==plan,'Audio policy or locked inputs changed during synthesis; no ASR request sent')
 asr_plan=G.plan(package,plan['alignment'],plan['language'],fps=plan['fps'],frame_tolerance=plan['frame_tolerance'])
 require(asr_plan['external_requests'][0]['maximum_requests']<=max_asr_requests,'ASR chunks exceed approved request ceiling; no ASR request sent')
 words=G.acquire(package,plan['alignment'],plan['language'],work,asr_plan['consent_sha256'],fps=plan['fps'],frame_tolerance=plan['frame_tolerance'],send=guarded_send)
 target=package.parent/'words.json';encoded=encode(words)
 if target.exists(): require(target.read_bytes()==encoded,'Existing automatic words conflict; no overwrite')
 else: C.atomic_bytes(target,encoded,replace=False)
 result=intake(root,'FRONT/AUTO_AUDIO')
 require(result['status']=='PASS','Automatic audio failed existing intake')
 aligned=O.align(root)
 if aligned['status'] in ('FAIL','BLOCKED'): return aligned
 report=load(safe(root,'audio/ALIGNMENT_REPORT.json'));checkpoints=load(safe(root,'audio/LISTENING_CHECKPOINTS.json'))
 return {'status':'LISTENING_REVIEW_PENDING','origin':'kit_synthesis','alignment':report['policy'],
         'coverage_percent':report['coverage_percent'],'word_count':len(words['words']),
         'listening_checkpoints':len(checkpoints['checkpoints']),'automatic_retry':False}
