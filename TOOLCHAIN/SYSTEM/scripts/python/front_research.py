"""Front research orchestration; native collector/scoring and all source gates retained.
No thresholds changed. Planning is offline; execution is topic- or discovery-plan-bound.
"""
from front_common import *
import io,sys,subprocess,sqlite3,zipfile,importlib,contextlib,importlib.metadata as metadata
import csv_io
TOOL='TOOLS/youtube-outlier-research-v1.10.1/'
DEPS={'typer':'typer','langdetect':'langdetect','requests':'requests','PyYAML':'yaml','python-dotenv':'dotenv'}
def dependencies():
 bundled=ROOT.parent/'test-deps'
 if bundled.is_dir() and str(bundled) not in sys.path:sys.path.insert(0,str(bundled))
 rows=[]
 for name,module in DEPS.items():
  try:importlib.import_module(module);rows.append({'package':name,'version':metadata.version(name),'status':'PASS'})
  except (ImportError,metadata.PackageNotFoundError) as e:rows.append({'package':name,'status':'MISSING','error':str(e)})
 return {'status':'PASS' if all(r['status']=='PASS' for r in rows) else 'MISSING','packages':rows,'skipped':0}
def setup(fetch=False):
 d=dependencies()
 if d['status']=='PASS':
  from front_recipe import verify
  d['recipe']=verify()
  return d
 require(fetch,'Missing Python dependencies; front setup --fetch explicitly authorizes pip download (size depends on platform/wheel cache; no model/browser downloads).')
 req=ROOT/'SYSTEM/config/shared/front-requirements.lock'
 subprocess.run([sys.executable,'-m','pip','install','--target',str(ROOT.parent/'test-deps'),'-r',str(req),'--disable-pip-version-check'],check=True)
 importlib.invalidate_caches();d=dependencies();require(d['status']=='PASS','Dependency self-check failed after install')
 from front_recipe import verify
 d['recipe']=verify()
 return d

def tool():
 require(dependencies()['status']=='PASS','Run front setup --verify / --fetch first')
 sys.path.insert(0,str(ROOT))
 from SYSTEM.front_build import research_files
 files=research_files(ROOT)
 require(files,'Pinned research tool assets missing');digest=sha(encode({n:sha(b) for n,b in files.items()}));dest=ROOT.parent/'.front-tool-cache'/digest
 publish_dir(dest,files);src=str(dest/'src')
 if src not in sys.path:sys.path.insert(0,src)
 return dest,digest

def bind(root,pack):
 from front_text import ledger
 import research_bridge as B
 c=project(root);result=B.inspect_pack(pack,expected_run_key=c['run_key'],require_native=True,project_root=root)
 raw=Path(pack).read_bytes()
 with zipfile.ZipFile(pack) as z:
  names=[n for n in z.namelist() if n.startswith('Episode_Claim_Ledger_') and n.endswith('.csv')];require(len(names)==1,'One original ledger required');old={r['claim_id']:r for r in csv_io.dict_reader(io.StringIO(z.read(names[0]).decode('utf-8-sig')))}
 for q in ledger(root,c)['claims']:
  require(q['claim_id'] in old,'New claim absent from verified research pack: '+q['claim_id']);a=old[q['claim_id']]
  require(q['text']==a['claim'] and B.evidence_status(q['evidence_status'])==B.evidence_status(a['evidence_status']) and q['limitations']==a.get('limitations',''),'Research claim wording/status/limitation mismatch: '+q['claim_id'])
  require(';'.join(q['source']['refs'])==a.get('source_refs','') and q['source']['urls']==[x.strip() for x in a.get('source_urls','').split(';') if x.strip()] and q['source']['locator']==a.get('source_locator',''),'Research source mismatch: '+q['claim_id'])
 name='FRONT/research-'+sha(raw)[:20];publish_dir(Path(root)/name,{'EpisodePack.zip':raw,'INSPECTION.json':encode(result)})
 c['front_research']={'file':name+'/EpisodePack.zip','sha256':sha(raw),'ledger_sha256':c['front_ledger']['sha256']};atomic(Path(root)/'PROJECT.json',encode(c))
 from front_safety import finish_stage
 status={'owner_supplied':'VERIFIED_OWNER_TRANSCRIPT_RESEARCH','agent_fetched':'VERIFIED_AGENT_TRANSCRIPT_RESEARCH'}.get(result.get('transcript_origin'),'VERIFIED_NATIVE_RESEARCH')
 return finish_stage(root,'research',{'status':status,'transcript_origin':result.get('transcript_origin','legacy_native_transfer_origin_unspecified'),'binding':c['front_research']})
def require_research(root):
 import research_bridge as B
 c=project(root);ref=c.get('front_research',{});p=safe(root,ref.get('file'));require(sha(p.read_bytes())==ref.get('sha256') and ref.get('ledger_sha256')==c['front_ledger']['sha256'],'Original research changed; bind current native EpisodePack')
 return B.inspect_pack(p,expected_run_key=c['run_key'],require_native=True,project_root=root)

def reservation(cfg):
 # All conversions/caps come from the native shared quota module, never a second
 # guessed endpoint-cost table. Combined owner budget does not transfer buckets.
 from yt_outlier.quota import quota_model,pool_budget,bucket_budget,search_in_pool
 caps={'general_pool_units':pool_budget(cfg),'search_bucket_units':bucket_budget(cfg,'search')}
 return {'model':quota_model(cfg),'caps':caps,'units':caps['general_pool_units']+(0 if search_in_pool(cfg) else caps['search_bucket_units'])}

def plan(root,config):
 c=project(root)
 # Packaging before research from E21: refuse plan until
 # packaging.md (Title/Thumbnail/Hook) exists in project.
 import re as _re
 m=_re.search(r'-e(\d+)$',str(c.get('run_key','')))
 # Fail closed: an edited/unparseable run_key must not skip
 # packaging-before-research; unknown episode is judged as
 # E21+ (front init always writes RUN-<date>-<slug>-e<N>).
 _ep=int(m.group(1)) if m else 21
 if _ep>=21:
  candidates=[Path(root)/'packaging.md',Path(root)/'FRONT/packaging.md']
  text=next((p.read_text(encoding='utf-8',errors='replace') for p in candidates if p.is_file()),'')
  import episode_state as _es,json as _json
  # Packaging Query must equal the demand evidence query —
  # read it from the project's demand-evidence file and pass
  # it to the validator; a self-declared Query refuses.
  _demand={}
  for _cand in ('demand-evidence.json','FRONT/demand-evidence.json','demand.json','FRONT/demand.json'):
   _dp=Path(root)/_cand
   if _dp.is_file():
    try:_demand=_json.loads(_dp.read_text(encoding='utf-8'))
    except (OSError,ValueError):_demand={}
    break
  _q=str((_demand or {}).get('query') or ((_demand or {}).get('demand_evidence') or {}).get('query') or '')
  require(bool(_q),'Packaging before research (E21+): demand-evidence.json with the exact target query required before research plan')
  _errs=_es._producer_problems('packaging',[('packaging.md',text.encode())],{'demand_evidence':{'query':_q}},None,_ep,{})
  require(not _errs,'Packaging before research (E21+): '+'; '.join(_errs))
  _dist=[Path(root)/'distribution-48h.json',Path(root)/'FRONT/distribution-48h.json']
  require(any(p.is_file() for p in _dist),'Topic seal before research (E21+): previous_distribution evidence (distribution-48h.json) required')
 dest,digest=tool()
 from yt_outlier.config import load_config
 from yt_outlier.db import Database
 from yt_outlier.workflow import quota_estimate_with_usage
 config=Path(config).absolute();require(config.is_relative_to(Path(root).absolute()),'Keep config inside project for reset recovery');safe(root,config.relative_to(Path(root).absolute()).as_posix())
 cfg=load_config(config)
 base=Path(root).absolute()
 for field in ('database_path','export'):
  name=cfg[field] if field=='database_path' else cfg['export']['directory']
  target=Path(name);target=target if target.is_absolute() else base/target
  target=target.absolute();require(target.is_relative_to(base),'Research DB/export paths must be inside the project');safe(root,target.relative_to(base).as_posix(),False)
  if field=='database_path':cfg[field]=str(target)
  else:cfg['export']['directory']=str(target)
 db=Database(cfg['database_path']);db.init();estimate=quota_estimate_with_usage(db,cfg)
 budget=reservation(cfg)
 doc={'schema':'timeledger.research-plan.v1','config':config.relative_to(Path(root).absolute()).as_posix(),'config_sha256':sha(config.read_bytes()),'tool_sha256':digest,'estimate':estimate,'reservation_units':budget['units'],'quota_reservation':budget,'key_env':cfg['api_key_env'],'env_location':(config.parent.relative_to(Path(root).absolute())/'.env').as_posix(),'network_calls':0,'thresholds':cfg['filters'],'api':'YouTube Data API v3; no key needed for this plan/offline DB analysis','scope':'One native run, no auto-resume/retry; full configured pool reserved against one fresh owner grant, not per-request prices.'}
 atomic(Path(root)/'FRONT/RESEARCH_PLAN.json',encode(doc))
 from front_safety import finish_stage
 return finish_stage(root,'research',doc)

def discovery_plan(root,config):
 # Pre-topic research is a separate route, not a substitute topic receipt.
 from v31_gate_receipts import private_project
 from v31_quota import check_caps
 root=private_project(root);dest,digest=tool()
 from yt_outlier.config import load_config
 cfg=load_config(Path(config))
 require(cfg['runtime']['max_retries']==0,'Set runtime.max_retries to 0 before discovery')
 require(not cfg['language']['enable_caption_language'],'Caption acquisition must be disabled')
 check_caps(cfg)
 result=plan(root,config)
 research=safe(root,'FRONT/RESEARCH_PLAN.json')
 require(result['estimate']['can_safely_complete'],'Discovery estimate exceeds available configured quota')
 c=project(root)
 doc={'schema':'timeledger.pre-topic-discovery-plan.v1','project_id':c['authorization_origin']['project_id'],
      'epoch_sha256':sha(safe(root,'.front-runtime/EPOCH.json').read_bytes()),
      'research_plan_sha256':sha(research.read_bytes()),'tool_sha256':digest,
      'scope':'public metadata only: search, videos, channels, playlistItems; no comments, captions or transcripts; no retry; candidate evidence only'}
 raw=encode(doc);atomic(root/'FRONT/DISCOVERY_PLAN.json',raw)
 return {'discovery_plan_sha256':sha(raw),'research_plan':result,'network_calls':0}

def require_discovery(root,digest):
 from v31_gate_receipts import private_project
 from front_safety import require_consent
 from v31_quota import check_caps
 root=private_project(root)
 if 'yt_outlier.config' not in sys.modules:tool()
 from yt_outlier.config import load_config
 require(isinstance(digest,str) and re.fullmatch('[0-9a-f]{64}',digest),'Invalid discovery-plan hash')
 path=safe(root,'FRONT/DISCOVERY_PLAN.json');raw=path.read_bytes()
 require(sha(raw)==digest,'Discovery plan changed; plan again')
 doc=load(path);c=project(root)
 require(doc.get('schema')=='timeledger.pre-topic-discovery-plan.v1' and doc.get('project_id')==c['authorization_origin']['project_id'],'Invalid discovery scope or project')
 require(doc.get('scope')=='public metadata only: search, videos, channels, playlistItems; no comments, captions or transcripts; no retry; candidate evidence only','Discovery scope changed')
 require(doc.get('epoch_sha256')==sha(safe(root,'.front-runtime/EPOCH.json').read_bytes()),'Discovery plan must be prepared in current epoch')
 grant=require_consent(root)
 research=safe(root,'FRONT/RESEARCH_PLAN.json');require(sha(research.read_bytes())==doc['research_plan_sha256'],'Research plan changed; plan again')
 base=load(research);config=safe(root,base['config']);require(sha(config.read_bytes())==base['config_sha256'],'Discovery configuration changed; plan again')
 require(base['tool_sha256']==doc['tool_sha256'],'Discovery tool binding changed')
 cfg=load_config(config);require(cfg['runtime']['max_retries']==0,'Set runtime.max_retries to 0 before discovery')
 require(not cfg['language']['enable_caption_language'],'Caption acquisition must be disabled');check_caps(cfg)
 return {'plan_sha256':digest,'config':config,'grant_sha256':sha(encode(grant))}

def round_state(root):
 p=Path(root)/'FRONT/RESEARCH_ROUNDS.json';d=load(p) if p.exists() else {'schema':'timeledger.research-rounds.v1','rounds':[]};empty=0
 for row in reversed(d['rounds']):
  if not row.get('completed'):continue
  if row.get('qualified')==0:empty+=1
  else:break
 if empty>=2:d['warning']='No qualifying outlier in two completed rounds: demand is NOT ESTABLISHED. Offer EDITORIAL_TEST; only the owner may explicitly select it. Another research run still requires a fresh scoped consent and quota.'
 else:d.pop('warning',None)
 require(not any(r.get('status')=='IN_PROGRESS' for r in d['rounds']),'Unfinished round: inspect native DB/doctor first; do not retry automatically')
 return d

def run(root,topic_receipt=None,discovery_plan=None):
 from v31_topic import uses_v31
 v31=uses_v31(root)
 if discovery_plan:
  require(not topic_receipt,'Discovery is separate from topic research')
  require_discovery(root,discovery_plan)
 elif v31:
  require(bool(topic_receipt),'--topic-receipt required for v3.1 research')
  from v31_topic import require_research_run
  require_research_run(root,topic_receipt)
 from front_safety import require_consent,finish_stage
 c=project(root);history=round_state(root);grant=require_consent(root);p=safe(root,'FRONT/RESEARCH_PLAN.json');doc=load(p);config=safe(root,doc['config']);require(sha(config.read_bytes())==doc['config_sha256'],'Config changed after estimate; plan again')
 dest,digest=tool();require(digest==doc['tool_sha256'],'Pinned tool changed after estimate; plan again')
 if v31 or discovery_plan:
  require(doc['reservation_units']>0,'Invalid native quota reservation')
  gh=sha(encode(grant))
 else:
  require(grant['quota_units']>=doc['reservation_units']>0,'Fresh quota-unit budget must cover the configured native pool; no automatic overspend or multiday work')
  plan_sha=sha(p.read_bytes())
  if c.get('front_gate_model')!='autonomous':
   from front_safety import require_legacy_plan
   require_legacy_plan(root,plan_sha)
  gh=sha(encode(grant))
 if not v31 and not discovery_plan:require(not any(r.get('grant_sha256')==gh for r in history['rounds']),'Grant already reserved; no automatic retry')
 from dotenv import load_dotenv
 if not discovery_plan:load_dotenv(config.parent/'.env',override=False)
 require(bool(os.getenv(doc['key_env'])),'Missing '+doc['key_env']+'; configure environment or .env beside research config; never put key in YAML/checkpoint')
 from yt_outlier.config import load_config
 cfg=load_config(config);dbpath=Path(cfg['database_path']);dbpath=dbpath if dbpath.is_absolute() else Path(root).absolute()/dbpath
 if v31 or discovery_plan:
  require(cfg['runtime']['max_retries']==0,'Set runtime.max_retries to 0 before research')
  require(not cfg['language']['enable_caption_language'],'Caption acquisition must be disabled')
  from v31_quota import check_caps
  check_caps(cfg)
 with contextlib.closing(sqlite3.connect(dbpath)) as con:before={r[0] for r in con.execute('SELECT id FROM runs')}
 row={'grant_sha256':gh,'plan_sha256':sha(p.read_bytes()),'reserved_units':doc['reservation_units'],'status':'IN_PROGRESS','completed':False}
 if topic_receipt:row['topic_receipt_sha256']=topic_receipt
 if discovery_plan:row['discovery_plan_sha256']=discovery_plan
 import runlog
 with runlog.project_lock(root):
  history=round_state(root)
  if not v31 and not discovery_plan:require(not any(r.get('grant_sha256')==gh for r in history['rounds']),'Grant already reserved; no concurrent use')
  if discovery_plan:
   require(not any(r.get('discovery_plan_sha256')==discovery_plan for r in history['rounds']),'Discovery plan already attempted; no automatic retry')
  elif v31:
   require(not any(r.get('topic_receipt_sha256')==topic_receipt and (not r.get('completed') or r.get('plan_sha256')==row['plan_sha256']) for r in history['rounds']),'Research plan already attempted or failed; no automatic retry')
  history['rounds'].append(row);atomic(Path(root)/'FRONT/RESEARCH_ROUNDS.json',encode(history))
 require(reservation(cfg)==doc['quota_reservation'],'Native pool changed; plan again')
 env={**os.environ,'PYTHONPATH':os.pathsep.join([str(dest/'src'),str(ROOT.parent/'test-deps')]),'PYTHONDONTWRITEBYTECODE':'1'}
 if discovery_plan:require_discovery(root,discovery_plan)
 elif v31:require_research_run(root,topic_receipt)
 elif c.get('front_gate_model')!='autonomous':require(sha(p.read_bytes())==plan_sha and sha(encode(require_legacy_plan(root,plan_sha)))==gh,'Owner consent or research plan changed before dispatch')
 launcher=str(Path(__file__).with_name('v31_research_dispatch.py'))
 command=([sys.executable,'-B',launcher,str(root),'--discovery',discovery_plan,gh,str(config)] if discovery_plan else [sys.executable,'-B',launcher,str(root),topic_receipt,str(config)] if v31 else [sys.executable,'-B',launcher,str(root),'--legacy',plan_sha,gh,str(config)])
 try:
  result=subprocess.run(command,env=env,capture_output=True,text=True,cwd=str(Path(root).absolute()))
 except Exception:
  row.update({'status':'FAILED','completed':False});atomic(Path(root)/'FRONT/RESEARCH_ROUNDS.json',encode(history));raise
 # Never persist provider output/credentials in a public checkpoint. Native DB is authority.
 with contextlib.closing(sqlite3.connect(dbpath)) as con:
  ids=[r[0] for r in con.execute('SELECT id FROM runs') if r[0] not in before];require(len(ids)<=1,'Unexpected concurrent research runs; inspect native DB')
  if ids:
   rid=ids[0];status=con.execute('SELECT status FROM runs WHERE id=?',(rid,)).fetchone()[0];qualified=con.execute("SELECT COUNT(*) FROM run_videos WHERE run_id=? AND state='qualified'",(rid,)).fetchone()[0]
  else:rid=None;status='NO_NATIVE_RUN';qualified=None
 row.update({'status':status,'run_id':rid,'completed':status=='completed','qualified':qualified,'exit_code':result.returncode});atomic(Path(root)/'FRONT/RESEARCH_ROUNDS.json',encode(history))
 if result.returncode:
  from yt_outlier.api import redact_secrets
  raise ValueError('Native research failed, exit '+str(result.returncode)+': '+redact_secrets(result.stderr[-5000:]))
 return finish_stage(root,'research',{'status':status,'run_id':rid,'qualified':qualified,'next':'If two completed rounds are empty, warn demand NOT ESTABLISHED and offer owner EDITORIAL_TEST; no threshold changes or automatic retry'})
