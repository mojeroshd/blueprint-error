#!/usr/bin/env python3
"""Canonical/export local workflow front door: read-only preflight and existing offline adapters.
Not an approval signer, external-service dispatcher, renderer or canonical run.py.
"""
from pathlib import Path
import argparse,datetime,hashlib,json,os,platform,shutil,subprocess,sys
BASE=Path(__file__).resolve().parent
def canonical_root(base):
 # parent chaining saturates at root; shallow standalone exports are valid.
 candidate=base.parent.parent.parent
 return candidate if (candidate/'SYSTEM/front_build.py').is_file() else None
CANONICAL=canonical_root(BASE)
DATA=CANONICAL/'SYSTEM/config/shared' if CANONICAL else BASE
JOURNAL='EXPERIENCE_JOURNAL.jsonl'
FIELDS=('stage','symptom','root_cause','tested_remedy','evidence','applicability_conditions','resolution_status')
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def emit(o):print(json.dumps(o,ensure_ascii=False,indent=2))
def workflow():return load(DATA/'workflow.json')
def render_workflow(w):
 startup=w['startup_sequence']
 lines=['# Workflow — generated from workflow.json', '', 'Use POLICIES.md and the project journal. This is the quick route; stage contracts, blockers, and decisions are defined once in workflow.json and surfaced by the preflight.',
        'When relevant, use `TASK_BRIEFS/`, `SCOPED_REVIEW.md`, `SINGLE_CHAT_OPERATOR.md`, `AI1_AUTONOMY.md`, `RESEARCH_STORY.md`, `AUDIENCE_SELECTION.md`, `OFFLINE_AUTHORING.md`, and `CHANNEL_CONCEPT_EN.txt`. These are stage references, not extra approval checkpoints. Before AI1 research/resume or accepting its handoff, read `AI1_AUTONOMY.md`; role labels and local PASS are not acceptance.', '',
        '## Start once per unchanged project context', startup.get('local_inspection',startup['execution_context_preflight'])+' is read-only. Standalone exports use `python kit.py start PROJECT --compact`. Add --require-execution-context when execution is actually next; `python kit.py start PROJECT --require-execution-context` remains available. Repeat after project inputs, runtime, or execution context change. It grants no authority. '+startup['blocked'],
        'If a runtime is needed, read WORKING_RECIPE.md and run `python run.py setup --project PROJECT` without `--fetch`; setup validates the exact recipe before writing. Fetch only with current permission. Native action gates still recheck scope and hashes immediately before dispatch.', '',
        '## Stage route']
 for stage in w['stages']:
  first=stage['route'][0] if stage['route'] else 'Use the stage-specific adapter in workflow.json.'
  done=stage['completion'][0] if stage['completion'] else 'See workflow.json for the stage exit conditions.'
  lines += ['### '+stage['id']+' — '+stage['objective'], 'Next: '+first, 'Done when: '+done, 'Resume: '+stage['resume'], '']
 return '\n'.join(lines)+'\n'
def health():
 # Executable presence only; never launch pnpm/corepack (could auto-download).
 return {'verification':'METADATA_ONLY_NOT_RUNTIME_READINESS','maintenance_environment':{'python':platform.python_version(),'os':platform.system(),'release':platform.release(),'architecture':platform.machine()},'executables':{k:bool(shutil.which(k)) for k in ['python3','node','pnpm','ffmpeg','ffprobe','chromium']},'recommended':workflow()['environment']['runtime'],'disk_free_bytes':shutil.disk_usage(BASE).free,'distribution':platform.freedesktop_os_release() if hasattr(platform,'freedesktop_os_release') and platform.system()=='Linux' else {},'bundled_runtime':False,'canonical_source':'PRESENT' if CANONICAL else 'STANDALONE_ROLE' ,'external_calls':0,'model_loads':0}
def inspect_project(root,stage='auto',host=None,audio_config=None,require_execution_context=False):
 root=Path(root).resolve()
 if (root/'PROJECT.json').is_file():
  try:front=load(root/'PROJECT.json').get('front_policy')=='timeledger.front.v31'
  except (ValueError,AttributeError):front=False
  if front:
   from front_safety import doctor
   from front_research import setup as verify_phase1_recipe
   recipe=verify_phase1_recipe()
   report=doctor(root)
   report['phase1_recipe']=recipe['recipe']
   return report
 markers={n:(root/n).is_file() for n in ['PROJECT.json','OFFLINE_AUTHORING.json',JOURNAL,'PROJECT_CONSENT.json']}
 errors=[];mode='FRESH_LOCAL';local_project=None
 if markers['PROJECT.json']:
  mode='GOVERNED_RECORD_PRESENT_NOT_VALIDATED'
  try:
   if not isinstance(load(root/'PROJECT.json'),dict):raise ValueError('not object')
  except (ValueError,OSError):mode='INVALID_PROJECT_STOP';errors.append('Invalid PROJECT.json: preserve it; do not fallback or overwrite.')
 elif markers['OFFLINE_AUTHORING.json']:
  mode='PROVISIONAL_RECORD_PRESENT_NOT_VALIDATED'
  try:
   import offline_authoring as offline
   local=offline.load(root)
   local_project=offline.resume_local(root) if local['schema']==offline.LOCAL_SCHEMA else offline.check(root)
   mode='LOCAL_PROJECT_VALIDATED' if local['schema']==offline.LOCAL_SCHEMA else 'PROVISIONAL_INPUTS_VALIDATED'
  except (ValueError,OSError,KeyError,TypeError,UnicodeError) as exc:mode='INVALID_OFFLINE_STOP';errors.append('Invalid local record: preserve it; do not overwrite. '+str(exc))
 observations=[]
 # Bounded known operational directories, no account probing or credential reading.
 paths=[]
 for d in ['.audioflow','.ledger']:
  if (root/d).is_dir():paths.extend(sorted((root/d).rglob('*.json*'))[:200])
 for n in ['CONTINUATION_STATUS.json','ACCOUNTING_SCOPE.json','OFFLINE_AUTHORING.json']:
  if (root/n).is_file():paths.append(root/n)
 for p in paths:
  if p.is_symlink() or p.stat().st_size>2_000_000:continue
  text=p.read_text(encoding='utf-8',errors='replace')
  tags=[s for s in ['UNKNOWN','RECONCILIATION_REQUIRED','IN_FLIGHT','AMBIGUOUS','PENDING'] if s in text]
  if tags:observations.append({'file':str(p.relative_to(root)),'tags':tags,'meaning':'Observed text, not validated live provider state; do not clear/reset/retry from this report.'})
 if not markers[JOURNAL]:errors.append('Project journal absent: journal-init creates only a local journal, no operational authority.')
 integrity=verify()
 from workflow_checks import discover,lesson_context
 discovered=discover(root,host,audio_config)
 journal_path=CANONICAL/'../docs/experience-journal.jsonl' if CANONICAL else BASE/JOURNAL
 lessons=lesson_context(root,stage,workflow(),journal_path)
 from runtime_reuse import discover as discover_runtime
 reuse=discover_runtime(root)
 from research_stage import project_status as research_status
 research=research_status(root)
 if stage in ('audio','candidate','delivery') and not research['ready_for_research_review']:errors.append('Research dependency: '+research['status'])
 errors.extend(lessons['errors'])
 from working_recipe import describe as recipe_description
 recipe=recipe_description(str(root))
 from execution_readiness import inspect_context
 # Invalid PROJECT is already diagnosed above. Do not parse it again downstream.
 execution=({'status':'BLOCKED_INVALID_PROJECT','metadata_prerequisites_available':False,'reason':'Invalid PROJECT.json; preserve original bytes and repair before dependent work.'} if mode=='INVALID_PROJECT_STOP' else inspect_context(root))
 execution_blocked=(require_execution_context or stage in ('audio','candidate','delivery')) and not execution['metadata_prerequisites_available']
 if execution_blocked:errors.append('Execution context: '+execution['status']+'; no authority/fallback inferred.')
 discovered['findings'].append({'code':'EXECUTION_AUTHORITY_PREREQUISITES','stage':'inputs','state':execution['status'],'action':execution['reason']})
 return {'status':'BLOCKED_INVALID_RECORD' if 'STOP' in mode or lessons['errors'] else 'BLOCKED_SOURCE_INTEGRITY' if integrity['errors'] else 'BLOCKED_EXECUTION_CONTEXT' if require_execution_context and execution_blocked else 'BLOCKED_RESEARCH_DEPENDENCY' if stage in ('audio','candidate','delivery') and not research['ready_for_research_review'] else 'BLOCKED_EXECUTION_CONTEXT' if execution_blocked else 'LOCAL_INSPECTION_ONLY','project':str(root),'mode':mode,'selected_stage':stage,'local_project':local_project,'markers':markers,'local_notices':errors,'operational_observations':observations,'provider_remaining_quota':'UNKNOWN_NOT_QUERIED','account_snapshot_activated':False,'startup_sequence':workflow()['startup_sequence'],'all_stage_preflight':[{'stage':s['id'],'checks':s['preflight'],'human_only_if_unresolved':s['human'],'resume':s['resume']} for s in workflow()['stages']],'known_future_blockers':[{'dependency':x,'scope':'Source integrity; resolve before dependent execution'} for x in integrity['errors']]+discovered['findings'],'execution_preflight':discovered,'execution_context':execution,'working_software_recipe':recipe,'lessons_consulted':lessons,'existing_command_routes':{s['id']:s['route'] for s in workflow()['stages']},'research_stage':research,'environment_reuse':reuse,'environment':health(),'source_integrity':integrity,'approval_created':False,'automatic_fallback':False}
def append_event(root,entry):
 p=Path(root)/JOURNAL
 if not p.is_file():raise ValueError('Initialize the local journal first; never infer project identity or authority.')
 if not isinstance(entry,dict) or any(k not in entry for k in FIELDS):raise ValueError('Journal entry lacks required fields: '+', '.join(FIELDS))
 if entry['stage'] not in [s['id'] for s in workflow()['stages']]+['maintenance']:raise ValueError('Unknown stage')
 e=dict(entry);e.setdefault('recorded_at',datetime.datetime.now(datetime.timezone.utc).isoformat());e['record_kind']='OBSERVATION_NOT_APPROVAL'
 with p.open('a',encoding='utf-8') as f:f.write(json.dumps(e,ensure_ascii=False)+'\n')
 return e
def journal_init(root):
 root=Path(root).resolve()
 if root==(CANONICAL or BASE) or (CANONICAL or BASE) in root.parents:raise ValueError('Project must be outside the starter; reusable journal must not become episode state.')
 root.mkdir(parents=True,exist_ok=True);p=root/JOURNAL
 if p.exists():return {'status':'PRESERVED_EXISTING_JOURNAL'}
 # Atomic exclusive creation, no current account/identity/approval objects.
 with p.open('x',encoding='utf-8') as f:pass
 append_event(root,dict(stage='inputs',symptom='Local journal initialized',root_cause='New project or missing journal; no historical reconstruction',tested_remedy='Created only project-local journal',evidence=['Filesystem exclusive creation'],applicability_conditions='No project, spend or processing approval implied',resolution_status='LOCAL_JOURNAL_READY'))
 return {'status':'LOCAL_JOURNAL_READY','authority_created':False}
def artifact_name(root,value):
 p=Path(value)
 resolved=(root/p).resolve() if not p.is_absolute() else p.resolve()
 try:return str(resolved.relative_to(root))
 except ValueError:raise ValueError('Input must be retained inside project; do not create hidden external dependencies.')
def do_action(a):
 root=Path(a.project).resolve()
 if not (root/JOURNAL).is_file():raise ValueError('Project journal required; run journal-init first.')
 info=inspect_project(root)
 if info['status'].startswith('BLOCKED'):raise ValueError('Invalid source/record; preserve inputs, no fallback or overwrite.')
 cmd=[sys.executable,str(BASE/'project_workflow.py'),a.action,str(root)]
 if a.action=='init-local':
  if not all((a.brief,a.outline,a.script,a.visual_treatment)):raise ValueError('Brief, outline, script and visual treatment required')
  cmd+=['--brief',artifact_name(root,a.brief),'--outline',artifact_name(root,a.outline),'--script',artifact_name(root,a.script),'--visual-treatment',artifact_name(root,a.visual_treatment)]
 elif a.action=='prepare-offline':
  if not a.brief or not a.outline:raise ValueError('Both --brief and --outline required; no reconstructed evidence.')
  cmd+=['--brief',artifact_name(root,a.brief),'--outline',artifact_name(root,a.outline)]
 elif a.action=='record-offline-draft':
  if not a.file:raise ValueError('--file required')
  cmd+=['--file',artifact_name(root,a.file)]
 # Fixed local allowlist. No arbitrary subprocess passthrough/external request/production action.
 result=subprocess.run(cmd,cwd=BASE,capture_output=True,text=True)
 append_event(root,dict(stage='inputs',symptom='Existing local adapter '+a.action+' returned '+str(result.returncode),root_cause='See original consumer diagnostics; root cause not inferred from return code',tested_remedy='Delegated unchanged local project_workflow consumer',evidence=[{'command':cmd,'exit_code':result.returncode,'stdout':result.stdout[-16000:],'stderr':result.stderr[-4000:]}],applicability_conditions='Observed local structural result only; not evidence truth, approval or runtime readiness',resolution_status='LOCAL_CONSUMER_EXIT_0' if result.returncode==0 else 'BLOCKED_CONSUMER_DIAGNOSTIC'))
 print(result.stdout,end='');print(result.stderr,end='',file=sys.stderr)
 return result.returncode
def verify():
 errors=[]
 if CANONICAL:
  # Legacy manager packaging deleted simplify round 3;
  # source integrity here is config readability only.
  try:workflow();r={'status':'CONFIG_READABLE'}
  except (ValueError,OSError) as e:errors.append(str(e));r={}
 else:
  inv=BASE/'WORKFLOW_FILES.json'
  if not inv.is_file():errors.append('Missing generated role inventory')
  else:
   expected=load(inv)['files'];actual={str(p.relative_to(BASE)):p for p in BASE.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix!='.pyc' and p!=inv}
   if set(expected)!=set(actual):errors.append('Role inventory set mismatch')
   for n,h in expected.items():
    if n not in actual or hashlib.sha256(actual[n].read_bytes()).hexdigest()!=h:errors.append('Role file changed: '+n)
  r={}
 return {'status':'SOURCE_INTEGRITY_PASS' if not errors else 'FAIL','errors':errors,'manager_status':r,'independent_acceptance':'NOT_RUN','approval_created':False}
def compact_report(info):
 stage=info['selected_stage'];selected=next((s for s in workflow()['stages'] if s['id']==stage),workflow()['stages'][0])
 # Project presence is continuity metadata, never permission or a guessed stage.
 # Auto previously printed the first research command even for a resumed episode.
 markers=info.get('markers',{})
 resume=bool(markers.get('PROJECT.json') or markers.get('OFFLINE_AUTHORING.json') or info.get('operational_observations'))
 lessons=info.get('lessons_consulted',{})
 actions=lessons.get('actions',[])
 references=sorted({c for row in actions for c in row.get('components',[]) if c.startswith('../docs/archive/TOOLCHAIN-RULES/')})
 # Preserve status/exit-code and native gates; project-stage blockage is not a
 # blanket ban on independent local authoring. No readiness or authority inferred.
 status=info['status'];blocked=status.startswith('BLOCKED')
 independent=bool(info['execution_preflight'].get('can_continue_local_authoring',False)) and (not blocked or status in ('BLOCKED_RESEARCH_DEPENDENCY','BLOCKED_EXECUTION_CONTEXT'))
 normal=('Resume the existing project from its journal and exact retained artifacts; no fresh research, identity reset or implied stage completion. Use --stage only after confirming the actual next stage.' if stage=='auto' and resume else selected['route'][0])
 remedy=None
 if status=='BLOCKED_RESEARCH_DEPENDENCY':
  research=info.get('research_stage',{})
  remedy={'dependency':'research','status':research.get('status','NOT_REPORTED'),'action':workflow()['stages'][0]['route'][0],
          'reason':research.get('reason'),'allowed_while_waiting':research.get('allowed_while_waiting','Independent source research and provisional notes only; no text lock, narration acquisition or render.')}
 elif status=='BLOCKED_EXECUTION_CONTEXT':
  remedy={'dependency':'execution_context','status':info['execution_context']['status'],'action':'Read the execution-context diagnosis below and preserve the current mode/state; no install, trust-root creation, signature fallback or execution is authorized.', 'reason':info['execution_context'].get('reason')}
 elif blocked:
  remedy={'dependency':'source_or_record_integrity','status':status,'action':'Stop dependent actions; inspect source_integrity/notices and preserve original invalid records or dirty exports. Resolve only under current maintenance/repair authority; do not overwrite or fall back.'}
 elif stage in ('audio','candidate','delivery') and info.get('operational_observations'):
  remedy={'dependency':'unvalidated_operational_observation','status':'RECONCILIATION_REQUIRED_BEFORE_RELEVANT_EXTERNAL_ACTION','action':'Resume the retained project journal and inspect the flagged attempts. Reconcile actual provider state under current authority before any relevant retry; text tags alone do not prove provider state.'}
 next_action=remedy['action'] if remedy else normal
 import workflow_state
 production_state=workflow_state.summary(info['project'])
 import build_identity
 lineage=build_identity.status()
 if lineage['status']=='MISMATCH':
  next_action='Stop dependent production actions: package canonical hash differs from latest maintenance identity; use the matching package. Checkpoints remain allowed.'
 from quiet_runner import EXCLUDED_READING
 task_packet=production_state.get('task_packet') or {'goal':selected['objective'],'required_inputs':selected.get('inputs',[]),'relevant_rules':['workflow.json stage '+stage],'allowed_edit_scope':selected.get('allowed_edit_scope',[]),'expected_output':selected.get('completion',[])}
 if lineage['status']!='MISMATCH' and (production_state.get('consistent') is False or (not remedy and production_state.get('consistent') is True)):
  next_action=production_state['next_safe_action']
 return {'status':info['status'],'project':info['project'],'stage':stage,
         'source_integrity':info['source_integrity']['status'],
         'execution_prerequisites':info['execution_context']['status'],
         'local_authoring_possible':independent,
         'blocked_stage':stage if blocked else None,
         'prerequisite_remedy':remedy,
         'next_safe_action':next_action,
         'production_state':production_state,
         'build_identity':lineage,
         'mode':'production','task_packet':task_packet,'default_read_exclusions':EXCLUDED_READING,
         'unrelated_local_work':{'possible':independent,'scope':'Independent read-only source research and explicitly provisional/offline notes only; not dependent text locks, providers, narration, rendering or acceptance.','authority_created':False},
         'next':next_action,
         'continuation':{'existing_project_observed':resume,'stage_inferred':False,'accounting_reset':False},
         'known_future_blockers':info.get('known_future_blockers',[]),
         'lessons_consulted':{'ids':sorted({x for row in actions for x in row.get('lessons',[])}),
                              'read_when_relevant':references,
                              'project_journal_status':lessons.get('project_journal_status','NOT_REPORTED'),
                              'project_entries':lessons.get('project_entries',0)},
         'notices':info['source_integrity']['errors']+info['local_notices'],
         'mandatory_visual_baseline':workflow().get('mandatory_visual_baseline',{}),
         'stage_contract':'SYSTEM/config/shared/workflow.json: '+selected['id'],
         'details':'Repeat without --compact only for detailed diagnosis.',
         'approval_created':False,'external_calls':0,'media_acceptance':'NOT_ASSESSED'}

def main():
 ap=argparse.ArgumentParser(description=__doc__);sub=ap.add_subparsers(dest='cmd',required=True)
 q=sub.add_parser('start');q.add_argument('project');q.add_argument('--stage',choices=['auto']+[s['id'] for s in workflow()['stages']],default='auto');q.add_argument('--host',help='Project-relative host; read only');q.add_argument('--audio-config',help='Project-relative audio JSON; never an env/key file');q.add_argument('--require-execution-context',action='store_true',help='Conservative early stop when kit execution prerequisites are unavailable; no authorization')
 q.add_argument('--compact',action='store_true',help='Compact projection of the SAME complete preflight; no gate bypass')
 q.add_argument('--mode',choices=['production','repair'],help='production implies compact; repair opens only explicit related-file scope')
 q.add_argument('--error');q.add_argument('--related-file',action='append',default=[])
 q=sub.add_parser('history');q.add_argument('project');q.add_argument('--events',required=True);q.add_argument('--head',required=True)
 sub.add_parser('health');sub.add_parser('verify')
 q=sub.add_parser('journal-init');q.add_argument('project')
 q=sub.add_parser('journal-add');q.add_argument('project');q.add_argument('--entry',required=True)
 q=sub.add_parser('do');q.add_argument('action',choices=['prepare-offline','check-offline','record-offline-draft','init-local','resume-local']);q.add_argument('project');q.add_argument('--brief');q.add_argument('--outline');q.add_argument('--file');q.add_argument('--script');q.add_argument('--visual-treatment')
 a=ap.parse_args()
 try:
  if a.cmd=='start':
   r=inspect_project(a.project,a.stage,a.host,a.audio_config,a.require_execution_context)
   view=compact_report(r) if a.compact or a.mode else r
   if a.mode=='repair':
    if not a.error or not a.related_file:raise ValueError('Repair mode requires --error and explicit --related-file scope; no broad kit discovery')
    view.update(mode='repair',repair_scope={'error':a.error,'related_files':a.related_file,'instruction':'Open only these files for this error; preserve original invalid records. No kit maintenance during an episode.'})
   emit(view);return 2 if r['status'].startswith('BLOCKED') else 0
  if a.cmd=='history':
   from execution_readiness import inspect_history
   emit(inspect_history(a.project,a.events,a.head));return 0
  if a.cmd=='health':emit(health());return 0
  if a.cmd=='verify':r=verify();emit(r);return int(bool(r['errors']))
  if a.cmd=='journal-init':emit(journal_init(a.project));return 0
  if a.cmd=='journal-add':emit(append_event(a.project,load(Path(a.entry))));return 0
  return do_action(a)
 except (ValueError,OSError) as e:emit({'status':'BLOCKED','reason':str(e),'approval_created':False});return 2
if __name__=='__main__':sys.exit(main())
