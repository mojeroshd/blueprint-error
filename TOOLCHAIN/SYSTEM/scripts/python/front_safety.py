"""Front-stage checkpoints and reset consent. No render/runtime installation."""
from pathlib import Path
import argparse,datetime,json,os,uuid,zipfile
from front_common import *
STAGES={'init','research','draft','review','text-lock','audio','timing','handoff','manual'}
REBUILD={'.work','.build','node_modules','__pycache__','.pytest_cache','.git','runtime','.runtime','dist','cache','.front-runtime'}
EPOCH_REL='.front-runtime/EPOCH.json';CONSENT_REL='.front-runtime/CONSENT.json'
EPOCH_KEY='PROJECT/'+EPOCH_REL;CONSENT_KEY='PROJECT/'+CONSENT_REL
def check_grant(doc,project_id):
 # The existing require_consent binding, reused for transport: a recorded grant
 # may be carried only for the project it was recorded for, with its fields intact.
 require(isinstance(doc,dict) and doc.get('schema')=='timeledger.front-consent.v1' and doc.get('project_id')==project_id and isinstance(doc.get('epoch_sha256'),str) and re.fullmatch(r'[0-9a-f]{64}',doc['epoch_sha256']) and isinstance(doc.get('grant_nonce'),str) and bool(doc['grant_nonce']) and isinstance(doc.get('owner_message'),str) and bool(doc['owner_message'].strip()) and isinstance(doc.get('intent_ref'),str) and bool(doc['intent_ref'].strip()) and type(doc.get('quota_units')) is int and doc['quota_units']>=0 and doc.get('paid_services') is False and doc.get('automatic_retries') is False,'Recorded consent is not bound to this project; refusing transport')
def check_epoch(raw):
 doc=decode(raw);require(isinstance(doc,dict) and isinstance(doc.get('nonce'),str) and bool(doc['nonce']),'Invalid epoch record');return doc
def carried_runtime(root):
 # Minimal runtime state for transport (F2): the epoch, plus the consent recorded
 # under it. Nothing else in .front-runtime is carried. A consent without its
 # epoch is incoherent transport and is refused, never silently dropped or minted.
 epoch_path=safe(root,EPOCH_REL,False);consent_path=safe(root,CONSENT_REL,False)
 carried={}
 if epoch_path.is_file():
  raw=epoch_path.read_bytes();check_epoch(raw);carried[EPOCH_REL]=raw
 if consent_path.is_file():
  require(EPOCH_REL in carried,'Recorded consent without an epoch cannot be checkpointed; record consent again so it binds a current epoch')
  raw=consent_path.read_bytes();check_grant(decode(raw),project(root)['authorization_origin']['project_id']);carried[CONSENT_REL]=raw
 return carried
def store(root):return Path(os.environ.get('LEDGER_FRONT_CHECKPOINT_DIR',str(Path(root).parent/'FRONT_CHECKPOINTS')))
def cap():
 from workflow_state import policy
 v=policy()['checkpoint']['attach_cap_mb'];require(type(v)in(int,float) and 0<v<=10000,'attach_cap_mb must be positive <=10000');return v*1_000_000

def create(root,stage):
 from checkpoint_safety import private,screen_bytes
 import checkpoint as K
 root=Path(root).resolve();require(stage in STAGES,'Unknown front stage');files={};dbs={};observed={};skipped=[];restored_locks=[]
 for p in sorted(root.rglob('*')):
  rel=p.relative_to(root).as_posix()
  if any(t in REBUILD for t in Path(rel).parts):continue
  require(not p.is_symlink(),'Symlink refused in checkpoint: '+rel)
  if not p.is_file():continue
  if private(rel):skipped.append(rel);continue
  # Retired host implementation is not needed for the front-half data contract.
  if p.suffix.lower() in ('.tsx','.ts','.js','.cjs','.map','.mp4') or p.name in ('package.json','package-lock.json'):continue
  if p.name.endswith(('.db-wal','.db-shm')):
   require(p.stat().st_size==0 or p.name.endswith('.db-shm'),'Active SQLite WAL: close research processes to checkpoint SQLite safely, then retry; never delete WAL by hand');continue
  raw=p.read_bytes();observed[rel]=sha(raw)
  if rel in ('FRONT/auto-work/run.lock','FRONT/asr-work/run.lock'):
   # Never treat a foreign PID/lock as a live process after restore. Preserve
   # its digest and require quiescence while leaving request journals intact.
   marker_rel=str(Path(rel).with_name('resume-required.json'))
   existing=safe(root,marker_rel,False)
   if not existing.exists():
    files['PROJECT/'+marker_rel]=encode({'schema':'audioflow.restore-required.v1','prior_run_lock_sha256':sha(raw),'process_liveness':'UNKNOWN_ON_RESTORED_HOST','retry_authorized':False,'required_action':'Verify local quiescence and acknowledge exact marker; unresolved request journals still require their own explicit reconciliation'})
   restored_locks.append({'source':rel,'sha256':sha(raw),'restore_marker':marker_rel})
   continue
  if p.suffix=='.db':dbs[rel]=raw;continue
  screen_bytes(rel,raw);files['PROJECT/'+rel]=raw
 # Carry the minimal epoch/consent runtime state under the same hash binding as
 # every other member, so a restore can reinstate the recorded grant (F2).
 for rel,raw in sorted(carried_runtime(root).items()):
  screen_bytes(rel,raw);files['PROJECT/'+rel]=raw;observed[rel]=sha(raw)
 # Reuse the frozen-master integrity boundary from the acquisition checkpoint:
 # an active audio lock must never survive without its exact master bytes.
 lock_key='PROJECT/FRONT/auto-work/audio-lock.json'
 if lock_key in files:
  audio_lock=decode(files[lock_key]);require(isinstance(audio_lock,dict) and isinstance(audio_lock.get('file'),str),'Invalid frozen master lock')
  master_rel='FRONT/auto-work/'+audio_lock['file'];safe(root,master_rel,False)
  master_key='PROJECT/'+master_rel
  require(master_key in files,'Frozen master missing from acquisition checkpoint')
  require(sha(files[master_key])==audio_lock.get('audio_sha256'),'Frozen master changed before checkpoint')
 rootsha=sha(encode(observed));dest=store(root);require(not dest.resolve().is_relative_to(root),'Checkpoint store must be outside project');dest.mkdir(parents=True,exist_ok=True)
 external=None
 if dbs:
  name='RESEARCH_DB_'+sha(encode({n:sha(b) for n,b in dbs.items()}))[:20]+'.zip';target=dest/name
  if not target.exists():
   import tempfile
   fd,temp=tempfile.mkstemp(dir=dest,prefix='.research-');os.close(fd)
   try:
    with zipfile.ZipFile(temp,'w',zipfile.ZIP_DEFLATED) as z:
     for n,b in sorted(dbs.items()):z.writestr(zipfile.ZipInfo(n,(1980,1,1,0,0,0)),b,compress_type=zipfile.ZIP_DEFLATED)
    os.replace(temp,target)
   finally:
    if os.path.exists(temp):os.unlink(temp)
  with zipfile.ZipFile(target) as z:require(set(z.namelist())==set(dbs) and all(z.read(n)==b for n,b in dbs.items()),'Research archive mismatch')
  external={'filename':name,'sha256':sha(target.read_bytes()),'files':{n:sha(b) for n,b in sorted(dbs.items())},'restore':'front restore --research-db ARCHIVE; never delete originals as part of archive'}
  files['PROJECT/RESEARCH_DB_ARCHIVE.json']=encode(external)
 c=load(root/'PROJECT.json') if (root/'PROJECT.json').is_file() else {};master=None
 for rel in ('audio/owner/narration_master.wav','OWNER_AUDIO/narration_master.wav'):
  if (root/rel).is_file():master={'sha256':sha((root/rel).read_bytes()),'restore_to':[rel]};break
 # WAV is INCLUDED in this front checkpoint; no phantom external audio dependency.
 readme=f'''# Front-half stage handoff: {stage}\n\nRestore to a new directory with front restore. No renderer/runtime is required.\nVerify SHA-256 first; run front doctor. If the manifest records consent_transfer,\nrestore reinstates the recorded epoch and consent; otherwise record ONE fresh\nbounded consent. Do not repeat intake, synthesis, ASR or research on resume unless the doctor finds\na missing artifact and the owner explicitly authorizes that action.\nNo render, G021-G026 or publication gate is part of this path.\nPersist finished work in GitHub in accordance with the current storage rule.\nOne transfer attempt only; never retry automatically or delete local evidence.\n'''
 files['PROJECT/FRONT_STAGE_HANDOFF.md']=readme.encode()
 runtime_transfer={'epoch':EPOCH_KEY in files,'consent':CONSENT_KEY in files,'epoch_sha256':sha(files[EPOCH_KEY]) if EPOCH_KEY in files else None,'consent_sha256':sha(files[CONSENT_KEY]) if CONSENT_KEY in files else None}
 manifest={'schema':K.SCHEMA,'project_dir_name':root.name,'episode':c.get('run_key',root.name),'stage':stage,'front_policy':POLICY,'files':{n:sha(b) for n,b in sorted(files.items())},'master_audio':None,'embedded_master':master,'research_archive':external,'skipped_private_paths':skipped,'consent_transfer':bool(runtime_transfer['epoch'] and runtime_transfer['consent']),'runtime_transfer':runtime_transfer,'source_inventory_sha256':rootsha}
 if restored_locks:manifest['foreign_run_locks']=restored_locks
 files['CHECKPOINT_MANIFEST.json']=encode(manifest);name='CHECKPOINT_FRONT_'+re.sub(r'[^A-Za-z0-9_-]','-',c.get('run_key',root.name))+'_'+stage+'_'+sha(encode(manifest))[:16]+'.zip';out=dest/name
 if not out.exists():
  import tempfile
  fd,temp=tempfile.mkstemp(dir=dest,prefix='.checkpoint-');os.close(fd)
  try:
   with zipfile.ZipFile(temp,'w',zipfile.ZIP_DEFLATED) as z:
    for n,b in sorted(files.items()):z.writestr(zipfile.ZipInfo(n,(1980,1,1,0,0,0)),b,compress_type=zipfile.ZIP_DEFLATED)
   # Input consistency immediately before commit, including all separated DBs.
   require(all(sha(safe(root,n).read_bytes())==digest for n,digest in observed.items()),'Project changed during checkpoint; no commit')
   for lock_rel in ('FRONT/auto-work/run.lock','FRONT/asr-work/run.lock'):
    marker_rel=str(Path(lock_rel).with_name('resume-required.json'))
    require(safe(root,lock_rel,False).exists()==(lock_rel in observed),'Audio lock changed during checkpoint; no commit')
    if lock_rel in observed:require(safe(root,marker_rel,False).exists()==(marker_rel in observed),'Audio restore marker changed during checkpoint; no commit')
   os.replace(temp,out)
  finally:
   if os.path.exists(temp):os.unlink(temp)
 with zipfile.ZipFile(out) as z:require(z.testzip() is None and all(z.read(n)==b for n,b in files.items()),'Checkpoint integrity mismatch')
 size=out.stat().st_size;return {'status':'CREATED_OVERSIZE' if size>cap() else 'CREATED','zip':str(out),'sha256':sha(out.read_bytes()),'bytes':size,'attach_cap_bytes':cap(),'attachable':size<=cap(),'research_archive':external,'attachment_policy':'one attempt; GitHub only; no automatic retry or local auto-deletion','stage':stage}

def finish_stage(root,stage,result):
 # Audit the action before capture; checkpoint delivery is never claimed automatic.
 import runlog
 runlog.append_step(root,'front '+stage,'accepted',detail={'exit_code':0,'result_scope':'stage output, not owner/claim/media approval'})
 result={**result,'checkpoint':create(root,stage)}
 atomic(Path(root)/'FRONT_LATEST_CHECKPOINT.json',encode(result['checkpoint']))
 return result

def new_epoch(root):
 atomic(Path(root)/'.front-runtime/EPOCH.json',encode({'nonce':uuid.uuid4().hex,'scope':'fresh owner consent required after restore/rebuild'}))
def consent(root,message,intent_ref,quota_units):
 c=project(root);require(message.strip() and intent_ref.strip() and type(quota_units)is int and quota_units>=0,'Actual bounded owner message/reference and nonnegative quota units required')
 if not (Path(root)/'.front-runtime/EPOCH.json').exists():new_epoch(root)
 doc={'grant_nonce':uuid.uuid4().hex,'schema':'timeledger.front-consent.v1','project_id':c['authorization_origin']['project_id'],'epoch_sha256':sha(safe(root,'.front-runtime/EPOCH.json').read_bytes()),'owner_message':message,'intent_ref':intent_ref,'quota_units':quota_units,'paid_services':False,'automatic_retries':False}
 atomic(Path(root)/'.front-runtime/CONSENT.json',encode(doc));return {'status':'RECORDED','scope':doc}
def restore_check_consent(root,message,intent_ref):
 # This is not permission to rebind, lock, hand off, or call any provider.
 c=project(root);require(message.strip() and intent_ref.strip(),'Actual restore-check owner message and reference required')
 if not (Path(root)/'.front-runtime/EPOCH.json').exists():new_epoch(root)
 doc={'grant_nonce':uuid.uuid4().hex,'schema':'timeledger.front-consent.v1','project_id':c['authorization_origin']['project_id'],'epoch_sha256':sha(safe(root,'.front-runtime/EPOCH.json').read_bytes()),'owner_message':message,'intent_ref':intent_ref,'quota_units':0,'paid_services':False,'automatic_retries':False,'scope':'restore-check-only'}
 atomic(Path(root)/'.front-runtime/CONSENT.json',encode(doc));return doc

def dry_run_check_consent(root,message,intent_ref):
 # A fresh, one-use dry-run grant never permits production or provider operations.
 c=project(root);require(message.strip() and intent_ref.strip(),'Actual dry-run owner message and reference required')
 require(not safe(root,'.front-runtime/CONSENT.json',False).exists(),'Existing consent must not be replaced')
 if not (Path(root)/'.front-runtime/EPOCH.json').exists():new_epoch(root)
 doc={'grant_nonce':uuid.uuid4().hex,'schema':'timeledger.front-consent.v1','project_id':c['authorization_origin']['project_id'],'epoch_sha256':sha(safe(root,'.front-runtime/EPOCH.json').read_bytes()),'owner_message':message,'intent_ref':intent_ref,'quota_units':0,'paid_services':False,'automatic_retries':False,'scope':'dry-run-only'}
 atomic(Path(root)/'.front-runtime/CONSENT.json',encode(doc));return doc

def require_consent(root,purpose='operation'):
 c=project(root)
 if c.get('front_gate_model')=='autonomous':
  # Autonomous route (RULES C16): no owner-consent stop;
  # quota is the configured free-tier pool, not a grant.
  return {'schema':'timeledger.front-consent.v1','project_id':c['authorization_origin']['project_id'],'grant_nonce':uuid.uuid4().hex,'owner_message':'autonomous route','intent_ref':'RULES C16','quota_units':10**9,'paid_services':False,'automatic_retries':False}
 d=load(safe(root,'.front-runtime/CONSENT.json'))
 # An existing project-bound grant survives a new epoch, but no grant is inferred.
 safe(root,'.front-runtime/EPOCH.json').read_bytes()
 require(isinstance(d,dict) and d.get('schema')=='timeledger.front-consent.v1' and d.get('project_id')==c['authorization_origin']['project_id'] and isinstance(d.get('epoch_sha256'),str) and re.fullmatch(r'[0-9a-f]{64}',d['epoch_sha256']) and isinstance(d.get('grant_nonce'),str) and bool(d['grant_nonce']) and isinstance(d.get('owner_message'),str) and bool(d['owner_message'].strip()) and isinstance(d.get('intent_ref'),str) and bool(d['intent_ref'].strip()) and type(d.get('quota_units')) is int and d['quota_units']>=0 and d.get('paid_services') is False and d.get('automatic_retries') is False,'Fresh bounded owner consent required after restore/rebuild')
 require(d.get('scope')!='restore-check-only' or purpose=='doctor','Restore-check-only consent does not authorize operations')
 require(d.get('scope')!='dry-run-only' or purpose=='doctor','Dry-run-only consent does not authorize operations')
 return d

def legacy_plan_sentence(plan_hash):
 require(isinstance(plan_hash,str) and re.fullmatch(r'[0-9a-f]{64}',plan_hash),'Invalid owner plan hash')
 return 'تأیید طرح '+plan_hash

def require_legacy_plan(root, plan_hash):
 """Require actual approval of the exact legacy plan, not a planning grant."""
 require(isinstance(plan_hash,str) and re.fullmatch(r'[0-9a-f]{64}',plan_hash),'Invalid owner plan hash')
 grant=require_consent(root)
 require(isinstance(grant.get('intent_ref'),str) and bool(grant['intent_ref'].strip()) and
         isinstance(grant.get('owner_message'),str) and grant['owner_message'].strip()==legacy_plan_sentence(plan_hash),
         'Actual owner approval of exact plan required')
 return grant

def require_legacy_audio_plan(root, plan_hash):
 return require_legacy_plan(root,plan_hash)

def restore(archive,into,overwrite=False,research_db=None):
 import checkpoint as K,runlog
 target=Path(into).absolute();require(not any(p.is_symlink() for p in (target,*target.parents)),'Linked restore target')
 epoch=safe(target,'.front-runtime/EPOCH.json',False)
 require(not epoch.exists() or epoch.is_file(),'Unsafe epoch output type')
 require(all(not p.exists() or p.is_dir() for p in epoch.parents),'Unsafe epoch output parent type')
 raw=Path(archive).read_bytes();extras={}
 with zipfile.ZipFile(archive) as z:
  m=decode(z.read('CHECKPOINT_MANIFEST.json'));main_members=set(z.namelist())
  # Pre-validate any carried epoch/consent before a single byte is restored:
  # hash-bound to the manifest and project-bound to the archived project.
  carried={}
  listed=m.get('files') or {}
  require(CONSENT_KEY not in listed or EPOCH_KEY in listed,'Checkpoint carries consent without its epoch; refusing restore')
  if EPOCH_KEY in listed:
   epoch_raw=z.read(EPOCH_KEY);require(sha(epoch_raw)==listed[EPOCH_KEY],'Carried epoch hash mismatch');check_epoch(epoch_raw);carried[EPOCH_REL]=epoch_raw
   descriptor=m.get('runtime_transfer')
   if isinstance(descriptor,dict):require(descriptor.get('epoch') is True and descriptor.get('epoch_sha256')==listed[EPOCH_KEY],'Checkpoint runtime transfer descriptor mismatch')
  if CONSENT_KEY in listed:
   consent_raw=z.read(CONSENT_KEY);require(sha(consent_raw)==listed[CONSENT_KEY],'Carried consent hash mismatch')
   archived_project=decode(z.read('PROJECT/PROJECT.json'))
   require(isinstance(archived_project,dict) and m.get('episode')==archived_project.get('run_key'),'Checkpoint run key does not match archived project')
   check_grant(decode(consent_raw),archived_project['authorization_origin']['project_id']);carried[CONSENT_REL]=consent_raw
   descriptor=m.get('runtime_transfer')
   if isinstance(descriptor,dict):require(descriptor.get('consent') is True and descriptor.get('consent_sha256')==listed[CONSENT_KEY],'Checkpoint runtime transfer descriptor mismatch')
 ref=m.get('research_archive')
 if ref:
  require(research_db is not None,'Reattach hash-bound research DB archive: '+ref['filename'])
  require(sha(Path(research_db).read_bytes())==ref['sha256'],'Research DB archive SHA mismatch')
  with zipfile.ZipFile(research_db) as z:
   require(len(z.namelist())==len(set(z.namelist())) and set(z.namelist())==set(ref['files']),'Research archive membership mismatch')
   for n,h in ref['files'].items():
    require('PROJECT/'+n not in main_members,'Duplicate DB/main checkpoint path');p=safe(target,n,False);b=z.read(n);require(sha(b)==h,'Research DB member mismatch');require(not p.exists() or p.is_file() and (overwrite or p.read_bytes()==b),'Existing research DB conflict; explicit --overwrite required');extras[n]=b
 # Native restore retains all original runlog conflict/no-write preflight semantics.
 result=K.restore(archive,into=target,overwrite=overwrite)
 for n,b in extras.items():atomic(safe(target,n,False),b)
 if carried:
  # The archive carried the epoch (and any recorded consent) under the bindings
  # verified above; reinstate them exactly instead of minting a new epoch, so
  # epoch-bound review packets and the recorded grant remain valid (F2).
  for rel,raw in carried.items():require(safe(target,rel).read_bytes()==raw,'Restored runtime state differs from checkpoint: '+rel)
 else:
  new_epoch(target)
 try:
  require_consent(target,'doctor');grant_status='RETAINED; existing project-bound grant, subject to its scope'
 except (ValueError,OSError,KeyError,TypeError):grant_status='REQUIRED; checkpoint contains no reusable grant'
 return {**result,'fresh_consent':grant_status,'epoch_transfer':EPOCH_REL in carried,'consent_transfer':CONSENT_REL in carried,'research_db_files':len(extras),'checkpoint_sha256':sha(raw)}

def doctor(root):
 root=Path(root);issues=[];checks=[]
 def check(name,fn,command):
  try:value=fn();checks.append({'check':name,'status':'PASS','detail':value})
  except (ValueError,OSError,KeyError,TypeError) as e:issues.append({'check':name,'error':str(e),'command':command})
 check('project',lambda:project(root).get('run_key'),'front init NEW_PROJECT --slug SLUG --episode N')
 if issues:return {'status':'BLOCKED','checks':checks,'missing':issues}
 c=project(root)
 from front_text import ledger,current,verify_review
 check('structured_claims',lambda:len(ledger(root,c)['claims']),'front ledger create PROJECT --spec claims.json')
 from front_research import require_research
 check('original_research',lambda:require_research(root),'front research bind PROJECT --pack ORIGINAL_EPISODE_PACK.zip')
 check('draft_mechanical',lambda:current(root)[1],'front draft PROJECT --spec draft.json')
 autonomous=c.get('front_gate_model')=='autonomous'
 if autonomous:
  # No owner-consent stops on the autonomous route
  # (docs/RULES.md C16); story review is the council's,
  # recorded in the packet, not an owner answer.
  checks.append({'check':'owner_text_review','status':'PASS','detail':'autonomous route: no owner text-review stop (RULES C16)'})
 else:
  check('owner_text_review',lambda:verify_review(root,c)['result'],'front review PROJECT --answer actual_owner_answer.json')
 def locked():
  from audioflow.owner_audio import _verify_text_lock
  return _verify_text_lock(safe(root,c['authoritative']['script']['file']))
 check('Text_Lock',locked,'front text-lock PROJECT')
 from front_text import verify_projection
 check('handoff_claim_mapping',lambda:verify_projection(root),'front text-lock PROJECT')
 grant={}
 def grant_check():
  grant.update(require_consent(root,'doctor'));return grant['intent_ref']
 if autonomous:
  checks.append({'check':'fresh_consent','status':'PASS','detail':'autonomous route: no fresh-consent stop (RULES C16)'})
 else:
  check('fresh_consent',grant_check,'front consent PROJECT --message OWNER_MESSAGE --intent-ref CHAT_REFERENCE --quota-units N')
 import workflow_state as W
 state=W.verify(root)
 if state.get('state')=='TIMING_ACCEPTED':check('accepted_timing',lambda:require(state['consistent'],'Timing evidence mismatch') or 'TIMING_ACCEPTED','audio owner-confirm PROJECT (only after actual owner listening)')
 else:issues.append({'check':'accepted_timing','error':'Owner audio intake/timing not yet accepted','command':'front audio PROJECT export; reattach OWNER_AUDIO; front audio PROJECT intake; front audio PROJECT align; front audio PROJECT confirm --message REAL_LISTENING_RESULT --all-pass'})
 scope=grant.get('scope') if not issues else None
 return {'status':('RESTORE_CHECK_PASS' if scope=='restore-check-only' else 'DRY_RUN_CHECK_PASS' if scope=='dry-run-only' else 'READY_FOR_HANDOFF') if not issues else 'BLOCKED','checks':checks,'missing':issues,'scope':'Front only; render and publication are retired. No approval inferred.'}
