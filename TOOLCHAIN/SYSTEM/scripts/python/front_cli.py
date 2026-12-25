"""Active TimeLedger front-half commands. Render remains legacy, not deleted."""
from front_common import *
import argparse,datetime,sys,uuid,traceback

def catalogue_next_episode():
 # Next episode = one past the highest published/scheduled
 # catalogue number (E21 while E17-E20 are scheduled).
 import json as _json
 for parent in Path(__file__).resolve().parents:
  cat=parent/'docs'/'series-catalogue.json'
  if cat.is_file():
   try:d=_json.loads(cat.read_text(encoding='utf-8'))
   except (OSError,ValueError):return None
   ns=[r.get('n') for k in ('published','scheduled') for r in (d.get(k) or []) if isinstance(r,dict) and isinstance(r.get('n'),int)]
   return max(ns)+1 if ns else None
 return None

def init(root,slug,episode,front_gate_model="autonomous"):
 require(re.fullmatch('[a-z0-9]+(?:-[a-z0-9]+)*',slug) and episode>0,'Lowercase slug and positive episode number required')
 # Episode identity is not caller-chosen for new episodes:
 # from E2 it must equal the catalogue's next number, so a
 # project cannot downgrade itself past the E2+ gates (era
 # skips removed 2026-12-25). Sealed E1 keeps its number.
 if episode>=2:
  nxt=catalogue_next_episode()
  require(nxt is not None and episode==nxt,'front init episode '+str(episode)+' != catalogue next episode '+str(nxt)+' — episode identity comes from docs/series-catalogue.json, not the caller')
 p=Path(root).absolute();require(not p.exists() or not any(p.iterdir()),'front init requires a new empty project; never relabel an existing episode')
 run='RUN-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%d')+'-'+slug+'-e'+str(episode)
 from project_workflow import fresh_identity
 c={**fresh_identity(),'schema':'ledger.project-workflow.v1','front_policy':POLICY,'run_key':run,'language':'en','host':'04_REMOTION_EPISODE','storyboard':'AUDIO_HANDOFF/spans.json','inputs':[],'authoritative':{},'policy':{'automatic_paid_calls':False,'automatic_model_retry':False,'render_path':'RETIRED; use separate studio after verified handoff'}}
 if front_gate_model is not None:
  # Autonomous route is the default (docs/RULES.md C16:
  # no owner-consent stops; the only owner act is the
  # final viewing). 'v31' remains selectable for a
  # witnessed legacy project, never the default.
  require(front_gate_model in ('v31','autonomous'),'Unknown gate model');c['front_gate_model']=front_gate_model
 publish_dir(p,{'PROJECT.json':encode(c)})
 from front_safety import finish_stage,new_epoch
 new_epoch(p);return finish_stage(p,'init',{'status':'CREATED','run_key':run,'project_id':c['authorization_origin']['project_id']})

def parser():
 p=argparse.ArgumentParser(description='Active front only: research, draft, ledger, Text Lock, owner audio/timing, studio handoff. No render.')
 s=p.add_subparsers(dest='cmd',required=True)
 q=s.add_parser('init');q.add_argument('project');q.add_argument('--slug',required=True);q.add_argument('--episode',type=int,required=True)
 q=s.add_parser('setup');q.add_argument('--fetch',action='store_true');q.add_argument('--verify',action='store_true')
 q=s.add_parser('ledger');q.add_argument('action',choices=['create']);q.add_argument('project');q.add_argument('--spec',required=True)
 q=s.add_parser('quantities-review');q.add_argument('--ledger',required=True);q.add_argument('--out',required=True)
 for name,arg in [('draft','spec'),('review','answer'),('carry-review','old-review')]:
  q=s.add_parser(name);q.add_argument('project');q.add_argument('--'+arg,required=True)
  if name=='draft':q.add_argument('--source-rebind-from',help='Project-relative original ledger for a source-only correction; creates a new full review packet with identical draft bytes')
 q=s.add_parser('prepare-review');q.add_argument('project');q.add_argument('--message-file',required=True);q.add_argument('--reviewer-id',required=True);q.add_argument('--intent-ref',required=True);q.add_argument('--out',required=True)
 q=s.add_parser('v31-topic');q.add_argument('action',choices=['prepare','accept']);q.add_argument('project');q.add_argument('--topic');q.add_argument('--brief');q.add_argument('--limitations');q.add_argument('--packet-sha256');q.add_argument('--message-file');q.add_argument('--intent-ref')
 q=s.add_parser('v31-listening');q.add_argument('action',choices=['prepare','confirm']);q.add_argument('project');q.add_argument('--packet-sha256');q.add_argument('--message-file');q.add_argument('--intent-ref')
 q=s.add_parser('v31-consent-packet');q.add_argument('project');q.add_argument('--scope',choices=['topic','audio','handoff'],required=True);q.add_argument('--receipt',required=True)
 q=s.add_parser('v31-shots');q.add_argument('project')
 q=s.add_parser('text-lock');q.add_argument('project')
 q=s.add_parser('doctor');q.add_argument('project');q.add_argument('--route',action='store_true',help='Read-only episode route diagnostics')
 q=s.add_parser('consent');q.add_argument('project');q.add_argument('--message',required=True);q.add_argument('--intent-ref',required=True);q.add_argument('--quota-units',type=int,required=True)
 q=s.add_parser('checkpoint');q.add_argument('project');q.add_argument('--stage',default='manual')
 q=s.add_parser('handoff');q.add_argument('project');q.add_argument('--out',required=True)
 q=s.add_parser('handoff-v31');q.add_argument('project');q.add_argument('--out',required=True);q.add_argument('--listening-receipt')
 q=s.add_parser('restore');q.add_argument('archive');q.add_argument('--into',required=True);q.add_argument('--overwrite',action='store_true');q.add_argument('--research-db')
 q=s.add_parser('research');q.add_argument('action',choices=['plan','v31-plan','discovery-plan','v31-topic-check-plan','v31-topic-check-run','run','bind','status','reference']);q.add_argument('project');q.add_argument('--config');q.add_argument('--pack');q.add_argument('--topic-receipt');q.add_argument('--discovery-plan');q.add_argument('--topics');q.add_argument('--output');q.add_argument('--topic-check-plan')
 q=s.add_parser('comments');q.add_argument('action',choices=['plan','v31-plan','manifest','run']);q.add_argument('project');q.add_argument('--topic-receipt');q.add_argument('--config');q.add_argument('--video-id');q.add_argument('--confirm-plan');q.add_argument('--max-requests',type=int,default=1);q.add_argument('--plans-index');q.add_argument('--total-requests',type=int);q.add_argument('--manifest-hash')
 q=s.add_parser('audio');q.add_argument('project');q.add_argument('action',choices=['export','auto-plan','auto-run','v31-plan','v31-run','intake','align','confirm','asr-plan','asr-run']);q.add_argument('--package',default='OWNER_AUDIO');q.add_argument('--message');q.add_argument('--results');q.add_argument('--all-pass',action='store_true');q.add_argument('--timing-report');q.add_argument('--asr-config');q.add_argument('--confirm-plan');q.add_argument('--route',choices=['gemini_tts_groq_whisper','owner_manual']);q.add_argument('--asr-max-requests',type=int,default=10)
 return p

def dispatch(a):
 import front_safety as S,front_text as T,front_quantities as Q,front_research as R
 if a.cmd=='init':return init(a.project,a.slug,a.episode)
 if a.cmd=='setup':return R.setup(a.fetch)
 if a.cmd=='quantities-review':return Q.review_legacy(a.ledger,a.out)
 if a.cmd=='restore':return S.restore(a.archive,a.into,a.overwrite,a.research_db)
 root=Path(a.project).absolute()
 if a.cmd=='doctor':
  result=S.doctor(root)
  if getattr(a,'route',False):
   try:
    from front_route import route
    result['route']=route(root,result)
   except Exception as e:
    detail=failure(a,e,2,record=False)
    result['route']={'status':'FAIL','error_type':detail['error_type'],'error_text':detail['error_text']}

  return result
 if a.cmd=='checkpoint':return S.create(root,a.stage)
 if a.cmd=='consent':return S.consent(root,a.message,a.intent_ref,a.quota_units)
 project(root)
 if a.cmd=='handoff':
  require(project(root).get('front_gate_model')!='v31' and not list((root/'FRONT').glob('v31-text-approval-*')),'V3.1 witnessed projects require listening-bound handoff-v31')
  d=S.doctor(root);require(d['status']=='READY_FOR_HANDOFF','Front doctor blocked: '+json.dumps(d['missing']))
  from front_handoff_v2 import export
  c=project(root);result=export(root,a.out,c['front_handoff_ledger']['file']);return S.finish_stage(root,'handoff',result)
 if a.cmd=='handoff-v31':
  d=S.doctor(root)
  if d['status']!='READY_FOR_HANDOFF':
   message='Front doctor blocked: '+json.dumps(d['missing'])
   if a.listening_receipt and any(q.get('check')=='fresh_consent' for q in d['missing']):
    from v31_listening import _verified_receipt,consent_packet
    try:_,_,packet,_=_verified_receipt(root,a.listening_receipt)
    except (ValueError,OSError,KeyError,TypeError) as error:
     raise ValueError(message+'; listening receipt cannot be verified: '+str(error)) from error
    epoch=sha(safe(root,'.front-runtime/EPOCH.json').read_bytes())
    if epoch!=packet['epoch_sha256']:
     message+='; accepted sentence: '+consent_packet(root,a.listening_receipt)['accepted_sentence']
   raise ValueError(message)
  require(a.listening_receipt or project(root).get('front_gate_model')!='v31','V3.1 projects require listening-bound export')
  if a.listening_receipt:
   from v31_listening import export,consent_packet
   try:result=export(root,a.listening_receipt,a.out)
   except ValueError as error:
    if str(error)=='Fresh scoped listening-export consent required after restore':
     raise ValueError(str(error)+'; accepted sentence: '+consent_packet(root,a.listening_receipt)['accepted_sentence']) from error
    raise
  else:
   from front_handoff_v31_export import export
   c=project(root);result=export(root,a.out,c['front_handoff_ledger']['file'])
  return S.finish_stage(root,'handoff',result)
 if a.cmd=='ledger':return Q.create_ledger(root,a.spec)
 if a.cmd in ('draft','prepare-review','review','carry-review'):
  require(bool(project(root).get('front_research')),'Bind a verified EpisodePack with eligible claim sources before draft/review')
  R.require_research(root)
 if a.cmd=='draft':
  if a.source_rebind_from:
   from front_source_rebind import draft as source_rebind_draft
   return source_rebind_draft(root,a.spec,a.source_rebind_from)
  return T.draft(root,a.spec)
 if a.cmd=='prepare-review':return T.prepare_review_answer(root,a.message_file,a.reviewer_id,a.intent_ref,a.out)
 if a.cmd=='review':return T.record_review(root,a.answer)
 if a.cmd=='carry-review':return T.mechanical_carry(root,a.old_review)
 if a.cmd=='v31-consent-packet':
  if a.scope=='topic':import v31_topic as V
  elif a.scope=='audio':import v31_content_audio as V
  else:import v31_listening as V
  return V.consent_packet(root,a.receipt)
 if a.cmd=='v31-topic':
  import v31_topic as V
  if a.action=='prepare':
   require(a.topic and a.brief and a.limitations,'--topic, --brief and --limitations required')
   return V.prepare(root,a.topic,a.brief,a.limitations)
  require(a.packet_sha256 and a.message_file and a.intent_ref,'--packet-sha256, --message-file and --intent-ref required')
  message=Path(a.message_file).read_text(encoding='utf-8')
  return S.finish_stage(root,'research',V.accept(root,a.packet_sha256,message,a.intent_ref))
 if a.cmd=='v31-listening':
  import v31_listening as L
  if a.action=='prepare':return L.prepare(root)
  require(a.packet_sha256 and a.message_file and a.intent_ref,'--packet-sha256, --message-file and --intent-ref required')
  return S.finish_stage(root,'timing',L.confirm(root,a.packet_sha256,Path(a.message_file).read_text(encoding='utf-8'),a.intent_ref))
 if a.cmd=='v31-shots':
  from v31_gate_receipts import prepare_shot_review
  return prepare_shot_review(root)
 if a.cmd=='text-lock':
  c=project(root);packet=load(safe(root,c['front_draft']['directory']+'/OWNER_REVIEW_PACKET.json'))
  if 'v31_shots' not in packet:
   require(c.get('front_gate_model')!='v31','V3.1 projects require the reviewed shot witness')
   return T.lock(root)
  from v31_gate_receipts import verify_shot_packet,record_shot_review
  verify_shot_packet(root);result=T.lock(root);result['v31_shot_receipt']=record_shot_review(root)
  result['checkpoint']=S.create(root,'text-lock')
  atomic(root/'FRONT_LATEST_CHECKPOINT.json',encode(result['checkpoint']))
  return result
 if a.cmd in ('research','comments') and a.action=='plan':
  require(project(root).get('front_gate_model')!='v31' and not (root/'FRONT/v31-topic-reviews').exists() and not (root/'FRONT/v31-topic-receipts').exists(),'V3.1 topic review requires v31-plan')
 if a.cmd=='comments':
  import front_comments as CC
  if a.action=='v31-plan':
   require(a.config and a.video_id and a.topic_receipt,'--config, --video-id and --topic-receipt required')
   from v31_topic import comments_plan
   return S.finish_stage(root,'research',comments_plan(root,a.topic_receipt,a.config,a.video_id,a.max_requests))
  if a.action=='plan':
   require(a.config and a.video_id,'--config and --video-id required');result=CC.plan(root,a.config,a.video_id,max_requests=a.max_requests)
   result['accepted_sentence']=CC.legacy_consent_sentence(result['consent_sha256'],a.max_requests)
   return result
  if a.action=='manifest':
   require(a.plans_index and a.total_requests,'--plans-index and --total-requests required');result=CC.manifest(root,a.plans_index,a.total_requests)
   from v31_topic import uses_v31
   if not uses_v31(root):result['accepted_sentence']=CC.legacy_consent_sentence(result['manifest_sha256'],None)
   return result
  require(a.confirm_plan,'--confirm-plan required');return S.finish_stage(root,'research',CC.run(root,a.confirm_plan,manifest_hash=a.manifest_hash,topic_receipt=a.topic_receipt))
 if a.cmd=='research':
  if a.action=='v31-topic-check-plan':
   require(a.topic_receipt and a.config and a.topics and a.output,'--topic-receipt, --config, --topics and --output required')
   import v31_topic_check as TC
   return S.finish_stage(root,'research',TC.plan(root,a.topic_receipt,a.config,a.topics,a.output))
  if a.action=='v31-topic-check-run':
   require(a.topic_receipt and a.topic_check_plan,'--topic-receipt and --topic-check-plan required')
   import v31_topic_check as TC
   return TC.run(root,a.topic_receipt,a.topic_check_plan)
  if a.action=='reference':
   from current_consent import accounting_reference
   return accounting_reference(root)
  if a.action=='discovery-plan':
   require(a.config,'--config required');return R.discovery_plan(root,a.config)
  if a.action=='v31-plan':
   require(a.config and a.topic_receipt,'--config and --topic-receipt required')
   from v31_topic import research_plan
   return S.finish_stage(root,'research',research_plan(root,a.topic_receipt,a.config))
  if a.action=='plan':
   require(a.config,'--config required');result=R.plan(root,a.config)
   result['accepted_sentence']=S.legacy_plan_sentence(sha(safe(root,'FRONT/RESEARCH_PLAN.json').read_bytes()))
   return result
  if a.action=='run':
   if project(root).get('front_gate_model')=='v31':require(a.topic_receipt or a.discovery_plan,'--topic-receipt or --discovery-plan required for v3.1 research')
   return R.run(root,topic_receipt=a.topic_receipt,discovery_plan=a.discovery_plan)
  if a.action=='bind':require(a.pack,'--pack required');return R.bind(root,a.pack)
  return R.round_state(root)
 if a.cmd=='audio':
  if a.action=='confirm':
   require(project(root).get('front_gate_model')!='v31' and not list((root/'FRONT').glob('v31-text-approval-*')),'V3.1 projects must use v31-listening confirmation')
  # Old provider routes do not bind the reviewed v3.1 visual witness.
  # Keep them only for pre-v3.1 projects; never downgrade a witnessed project.
  if a.action in ('auto-plan','auto-run','asr-plan','asr-run'):
   c=project(root);folder=c.get('front_draft',{}).get('directory')
   packet=load(safe(root,folder+'/OWNER_REVIEW_PACKET.json')) if folder else {}
   witnessed=bool(list((root/'FRONT').glob('v31-text-approval-*')))
   require(c.get('front_gate_model')!='v31' and not witnessed and 'v31_shots' not in packet,'V3.1 projects must use v31-plan and v31-run')
  if project(root).get('front_gate_model')=='v31' and a.action in ('export','intake','align'):
   from v31_gate_receipts import require_shot_receipt
   require_shot_receipt(root)
  from audioflow import owner_audio as O
  if a.action=='export':result=O.export(root,route=a.route)
  else:
   try:S.require_consent(root)
   except ValueError as error:
    # Only the restored v3.1 run has this existing, receipt-bound verifier.
    # Never suggest its provider-authorizing text for offline alignment.
    stops={'Missing file: .front-runtime/CONSENT.json','Fresh bounded owner consent required after restore/rebuild','Restore-check-only consent does not authorize operations','Dry-run-only consent does not authorize operations'}
    if a.action=='v31-run' and str(error) in stops:
     from v31_gate_receipts import require_shot_receipt
     from v31_listening import positive
     from v31_content_audio import consent_packet
     text=require_shot_receipt(root);epoch=sha(safe(root,'.front-runtime/EPOCH.json').read_bytes())
     if epoch!=text['review_epoch_sha256'] and positive(text['owner_message']):
      packet=consent_packet(root,sha(encode(text)))
      raise ValueError(str(error)+'; accepted sentence: '+packet['accepted_sentence']) from error
    raise
   if a.action=='v31-plan':
    from v31_content_audio import plan
    record=plan(root,a.asr_max_requests)
    return S.finish_stage(root,'audio',{'status':'V31_PLAN_BOUND','plan_sha256':record['plan_sha256'],'text_receipt_sha256':record['text_receipt_sha256'],'record':'FRONT/v31-audio-plans/'+record['epoch_sha256']+'/plan.json'})
   if a.action=='v31-run':
    from v31_content_audio import run
    result=run(root,a.asr_max_requests)
    return S.finish_stage(root,'audio',result)
   if a.action=='auto-plan':
    from front_audio import auto_plan,_v31_audio_witnessed
    result=auto_plan(root,a.asr_max_requests)
    if not _v31_audio_witnessed(root):result['accepted_sentence']=S.legacy_plan_sentence(result['consent_sha256'])
    return result
   elif a.action=='auto-run':
    from front_audio import auto_run
    require(a.confirm_plan,'--confirm-plan required')
    result=auto_run(root,a.confirm_plan,a.asr_max_requests)
   elif a.action=='intake':
    from front_audio import intake
    result=intake(root,a.package)
   elif a.action=='asr-plan':
    from front_audio import asr_plan,_v31_audio_witnessed
    require(a.asr_config,'--asr-config required')
    result=asr_plan(root,a.package,a.asr_config)
    if not _v31_audio_witnessed(root):result['accepted_sentence']=S.legacy_plan_sentence(result['consent_sha256'])
    return result
   elif a.action=='asr-run':
    from front_audio import asr_run
    require(a.asr_config and a.confirm_plan,'--asr-config and --confirm-plan required')
    result=asr_run(root,a.package,a.asr_config,a.confirm_plan)
   elif a.action=='align':result=O.align(root)
   else:
    from front_audio import confirm
    result=confirm(root,message=a.message,results=a.results,all_pass=a.all_pass,timing_report=a.timing_report)
  return S.finish_stage(root,'timing' if a.action=='confirm' else 'audio',result)
 raise ValueError('Unsupported front command')

def failure(a,error,code,record=True):
 """No credentials/CLI values. Restore rejection must not mutate the target."""
 import runlog
 message=str(error)
 for key,value in os.environ.items():
  if value and len(value)>=6 and any(t in key.upper() for t in ('KEY','TOKEN','PASSWORD','SECRET')):message=message.replace(value,'[REDACTED]')
 message=re.sub(r'AIza[0-9A-Za-z_-]{20,}','[REDACTED]',message)
 detail={'exit_code':code,'error_type':type(error).__name__,'error_text':message,'command':'front '+getattr(a,'cmd','parse')}
 if not record:return detail
 root=Path(getattr(a,'project',''))
 if getattr(a,'cmd',None)!='restore' and getattr(a,'project',None) and (root/'PROJECT.json').is_file():
  try:
   runlog.append_step(root,detail['command'],'rejected',detail=detail)
   from front_safety import create
   detail['failure_checkpoint']=create(root,'manual');return detail
  except (ValueError,OSError) as secondary:detail['logging_error']=type(secondary).__name__
 # F13: the default failure log lives in the per-user state dir, outside any
 # checkout, so the documentation test suite never trips over it (audit 01).
 state=Path(os.environ.get('XDG_STATE_HOME',str(Path.home()/'.local'/'state')))
 dest=Path(os.environ.get('LEDGER_FRONT_FAILURE_LOG',str(state/'kit-builder'/'FRONT_FAILURES.jsonl')));dest.parent.mkdir(parents=True,exist_ok=True)
 with dest.open('a') as f:f.write(json.dumps(detail,ensure_ascii=False)+'\n');f.flush();os.fsync(f.fileno())
 return detail

def main(argv=None):
 # Argparse rejects invalid commands before any project write; keep error/exit code
 # in the external log without storing raw argument values (which may be private).
 a=argparse.Namespace(cmd='parse')
 route_requested=bool(argv and argv[0]=='doctor' and '--route' in argv)
 try:
  a=parser().parse_args(argv);d=dispatch(a)
  blocked=d.get('owner_review_ready') is False or d.get('status') in ('BLOCKED','FAIL','MISSING','SHOTS_BLOCKED') or d.get('result')=='FAIL'
  if blocked and not (a.cmd=='doctor' and a.route):failure(a,ValueError('Command did not pass; see returned complete report'),2)
  print(encode(d).decode(),end='');return 2 if blocked else 0
 except SystemExit as e:
  if e.code:failure(a,ValueError('Invalid command arguments; see argparse error'),int(e.code),record=not route_requested)
  return e.code
 except Exception as e:
  d=failure(a,e,2,record=not (getattr(a,'cmd',None)=='doctor' and getattr(a,'route',False)));print(encode({'status':'FAIL',**d}).decode(),end='',file=sys.stderr);return 2
