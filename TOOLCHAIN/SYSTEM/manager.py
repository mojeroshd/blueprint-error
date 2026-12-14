"""Stdlib-only source manager. Production payloads retain their original paths/bytes."""
import argparse,hashlib,json,os,re,subprocess,sys,tempfile,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
IGNORED={'__pycache__','.pytest_cache'}
def sha(b):return hashlib.sha256(b).hexdigest()
def safe(root,name):
 p=Path(name)
 # Archived RULES live in repo docs/ since 2026-12-11; only that one
 # ../docs/ escape from the TOOLCHAIN root is permitted.
 if name.startswith('../docs/'):p=Path(name[3:]);root=root.parent
 if p.is_absolute() or not p.parts or '..' in p.parts or '\\' in name:raise ValueError('Unsafe path: '+name)
 out=root/p
 if not out.resolve().is_relative_to(root.resolve()):raise ValueError('Path escapes root')
 if any(x.is_symlink() for x in [out,*out.parents] if x.is_relative_to(root)):raise ValueError('Symlink prohibited')
 return out

def load(root):
 # Simplify round 3 (2026-12-12): the modules.json
 # registry and the legacy multi-role packaging route
 # are deleted (archive tag
 # archive/pre-simplify3-2026-12-12). Named run.py
 # commands are the whole surface.
 raise ValueError('Legacy packaging registry deleted '
                  '(simplify round 3); use named run.py '
                  'commands — front/test/friction — see '
                  'docs/RUNBOOK.md')
def section(raw,key):
 if '\n' in key or '-->' in key:raise ValueError('Invalid block ID')
 a=('<!-- MODULE: '+key+' -->\n').encode();b=('<!-- END MODULE: '+key+' -->\n').encode()
 if raw.count(a)!=1 or raw.count(b)!=1:raise ValueError('Missing/duplicate block markers: '+key)
 start=raw.index(a)+len(a);stop=raw.index(b)
 if stop<start:raise ValueError('Reversed block')
 return raw[start:stop]
def private_name(name):
 base=Path(name).name.lower()
 return (base=='.env' or base.startswith('.env.') or base.endswith('.env') or base.endswith('.key')) and not base.endswith('.example')
def render(root=ROOT):
 m=load(root)
 if m.get('format')!=2 or m.get('managed_roots')!=['AI1_Research_Agent','AI2_Pipeline_Agent']:raise ValueError('Unsupported registry')
 frags={}
 for k,x in m.get('fragments',{}).items():
  if not x['source'].startswith('SYSTEM/rules-live/'):raise ValueError('Invalid fragment source')
  frags[k]=section(safe(root,x['source']).read_bytes(),x['section'])
  if b'{{shared:' in frags[k]:raise ValueError('Recursive fragment')
 def expand(raw):
  def f(match):
   key=match.group(1).decode()
   if key not in frags:raise ValueError('Unknown shared fragment: '+key)
   return frags[key]
  return re.sub(rb'\{\{shared:([^}]+)\}\}',f,raw)
 result={};cache={};used={}
 for row in m['files']:
  source=row['source']
  if private_name(source):raise ValueError('Private credential file cannot be registered/exported')
  if source.split('/')[0] not in ['RULES','SYSTEM','tests','..'] and source!='PROJECT_MEMORY/CURRENT_STATE.md':raise ValueError('Invalid source root')
  if source not in cache:cache[source]=expand(safe(root,source).read_bytes())
  data=cache[source]
  if 'section' in row:
   used.setdefault(source,set()).add(row['section']);data=section(data,row['section'])
  for target in row['targets']:
   if private_name(target):raise ValueError('Private credential file cannot be registered/exported')
   safe(root,target)
   if target.split('/')[0] not in m['managed_roots'] or target in result:raise ValueError('Invalid/duplicate target: '+target)
   result[target]=data
 for source,keys in used.items():
  if cache[source].count(b'<!-- MODULE: ')!=len(keys) or cache[source].count(b'<!-- END MODULE: ')!=len(keys):raise ValueError('Unmapped policy block')
 if m.get('unified_workflow'):
  from SYSTEM.unified_workflow import validate
  validate(result,root)
  validate_brand_direction(result,root)
  validate_visual_direction(result,root)
  validate_silent_comprehension(result,root)
  if m.get('continuity'):validate_continuity(result,safe(root,'PROJECT_MEMORY/CURRENT_STATE.md').read_bytes())
 else:
  if m.get('offline_authoring'):validate_offline_authoring(result,root)
  if m.get('brand_direction'):validate_brand_direction(result,root)
  if m.get('visual_direction'):validate_visual_direction(result,root)
  if m.get('silent_comprehension'):validate_silent_comprehension(result,root)
  if m.get('single_chat_operator'):
   validate_single_chat_operator(result)
   validate_bounded_execution(result,root)
  if m.get('continuity'):
   validate_continuity(result,safe(root,'PROJECT_MEMORY/CURRENT_STATE.md').read_bytes())
  if m.get('research_autonomy'):
   validate_research_autonomy(result)
  if m.get('research_bridge'):
   validate_research_bridge(result)
  if m.get('audience_selection'):
   validate_audience_selection(result)
  if m.get('scoped_review'):
   validate_scoped_review(result,root)
 # Generic format-2 fixture/source managers need not be a production toolchain.
 # Production dispatch still requires the complete signed executable manifest.
 if not m.get('scoped_review'):return result
 # Generated brief and executable module manifests are derived, never hand-authored exports.
 briefs=json.loads(safe(root,'SYSTEM/rules-live/task-briefs.json').read_text())
 for role in m['managed_roots']:
  for task,brief in briefs.items():
   if m.get('unified_workflow'):
    rows=['# '+task.title()+' stage adapter','', 'Stage: '+brief['stage'], brief['objective'], '', 'Canonical: python run.py workflow start PROJECT --stage '+brief['stage'], 'Standalone: python kit.py start PROJECT --stage '+brief['stage'], 'Use workflow.json / POLICIES.md and the same project journal. No owner relay. This role label grants neither independent identity nor authorization.']
   else:
    rows=['# '+task.title()+' task brief','',brief['objective'],'',
          '| Priority | Authority | Gate/source |','| --- | --- | --- |']
    rows += ['| '+str(i+1)+' | '+name+' | '+source+' |' for i,(name,source) in enumerate(brief['precedence'])]
    rows += ['','## Required inputs',*['- '+x for x in brief['inputs']],'','## Execution',*['- '+x for x in brief['steps']],'','No role snapshot is owner authorization. No automatic render or ambiguous cloud retry.']
   if m.get('unified_workflow'):
    rows += ['','## Required inputs',*['- '+x for x in brief['inputs']],'','## Execution',*['- '+x for x in brief['steps']]]
   data=('\n'.join(rows)+'\n').encode()
   if len(data)>6500:raise ValueError('Task brief exceeds bounded entry context')
   result[role+'/TASK_BRIEFS/'+task+'.md']=data
  modules={}
  for row in m['files']:
   source=row['source'];suffix=Path(source).suffix
   if suffix not in ('.py','.ts','.tsx','.js','.cjs','.mjs','.html','.json','.yaml','.yml') or source.startswith('tests/') or '/test_' in source or source.endswith('modules.json'):continue
   targets=[n for n in row['targets'] if n.startswith(role+'/')]
   if not targets:continue
   actual=sha(safe(root,source).read_bytes())
   if row.get('release_sha256')!=actual:raise ValueError('Refresh canonical per-file hash before build: '+source)
   module='audioflow' if '/audioflow/' in source else 'research' if '/research/' in source or 'research_bridge' in source or 'owner_state' in source else 'production' if '/production/' in source else 'workflow'
   entry=modules.setdefault(module,{'source_files':{},'runtime_files':{}})
   entry['source_files'][source]=actual
   for target in targets:entry['runtime_files'][target[len(role)+1:]]=sha(result[target])
  for entry in modules.values():entry['sha256']=sha(json.dumps({'source_files':entry['source_files'],'runtime_files':entry['runtime_files']},sort_keys=True,separators=(',',':')).encode())
  result[role+'/TOOLCHAIN_MODULES.json']=(json.dumps({'schema':'ledger.module-files.v1','audit_status':json.loads(safe(root,'RELEASE.json').read_text()).get('status'),'modules':modules},indent=2)+'\n').encode()
  if m.get('unified_workflow'):
   files={n[len(role)+1:]:sha(raw) for n,raw in result.items() if n.startswith(role+'/')}
   result[role+'/WORKFLOW_FILES.json']=(json.dumps({'scope':'Role file integrity only; no approval','files':files},indent=2)+'\n').encode()
 return result

def validate_offline_authoring(out,root=ROOT):
 concept=safe(root,'SYSTEM/rules-live/channel-concept-en.txt').read_bytes()
 for token in (b'US-connected history',b'in English',b'primarily American audience',b'investigative history explainers'):
  if token not in concept:raise ValueError('Incomplete channel scope/concept')
 for role in ('AI1_Research_Agent','AI2_Pipeline_Agent'):
  for name,source in [('OFFLINE_AUTHORING.md','SYSTEM/rules-live/offline-authoring.md'),('offline_authoring.py','SYSTEM/scripts/python/offline_authoring.py'),('CHANNEL_CONCEPT_EN.txt','SYSTEM/rules-live/channel-concept-en.txt')]:
   if out.get(role+'/'+name)!=safe(root,source).read_bytes():raise ValueError('Missing/stale offline branch or concept: '+role+'/'+name)
  for entry in ('START_PROMPT.md','WORKFLOW.md'):
   for pointer in (b'`OFFLINE_AUTHORING.md`',b'`CHANNEL_CONCEPT_EN.txt`'):
    if pointer not in out.get(role+'/'+entry,b''):raise ValueError('Missing offline/concept entry pointer')
 return True

def validate_brand_direction(out,root=ROOT):
 """Build/export consistency only; not rendered-pixel or artistic validation."""
 expected={'background':'#080A0C','surface':'#171A1D','raised':'#24282C','text':'#F2EEE6','muted':'#B7B3AA','secondary':'#96938B','accent':'#D6B56C'}
 canonical=json.loads(safe(root,'SYSTEM/config/shared/BRAND_DIRECTION.json').read_text())
 if canonical.get('schema')!='ledger.brand-direction.v1' or canonical.get('profile')!='ledger-time-minimal-dark-gold-v1' or canonical.get('palette')!=expected:raise ValueError('Brand contract/palette drift')
 if canonical.get('benchmark_scope')!='motion-craft-only-not-palette-or-permission' or canonical.get('core_meaning_without_narrator') is not True or canonical.get('extra_routine_renders')!=0 or canonical.get('extra_owner_approval_rounds')!=0:raise ValueError('Brand reference scope drift')
 skeleton=json.loads(safe(root,'SYSTEM/config/production/EPISODE_SKELETON/src/data/brand.json').read_text())
 if skeleton.get('profile')!=canonical['profile'] or any(skeleton.get(k)!=v for k,v in expected.items()):raise ValueError('Skeleton brand drift')
 preset=json.loads(safe(root,'SYSTEM/config/shared/skills/explanatory-motion/preset.json').read_text())
 if preset.get('base_brand_profile')!=canonical['profile'] or preset.get('palette')!={('focus' if k=='accent' else k):v for k,v in expected.items() if k!='secondary'}:raise ValueError('Motion preset palette drift')
 for role in ('AI1_Research_Agent','AI2_Pipeline_Agent'):
  def get(n):return out.get(role+'/'+n,b'')
  if get('BRAND_DIRECTION.json')!=safe(root,'SYSTEM/config/shared/BRAND_DIRECTION.json').read_bytes() or get('CHANNEL_CONCEPT_EN.txt')!=safe(root,'SYSTEM/rules-live/channel-concept-en.txt').read_bytes():raise ValueError('Brand/concept export drift')
  if not get('CHANNEL_CONCEPT_EN.txt'):raise ValueError('Missing channel concept')
  for n in ('START_PROMPT.md','BRAND_STYLE.md','VISUAL_DIRECTION.md','SILENT_COMPREHENSION.md'):
   if any(x not in get(n) for x in (b'BRAND_STYLE.md',b'BRAND_DIRECTION.json',b'CHANNEL_CONCEPT_EN.txt',b'motion-craft-only-not-palette-or-permission')):raise ValueError('Missing joint brand routing: '+n)
  for n,row in canonical.get('brand_assets',{}).items():
   if sha(get('BRAND/'+n))!=row.get('sha256') or not get('BRAND/'+n):raise ValueError('Brand original asset drift: '+n)
  ref=json.loads(get('STYLE_REFERENCE/REFERENCE.json'))
  if ref.get('brand_authority')!='BRAND_STYLE.md' or ref.get('benchmark_scope')!=canonical['benchmark_scope'] or ref.get('palette_is_authoritative') is not False or ref.get('video_sha256')!=canonical.get('motion_reference',{}).get('video_sha256'):raise ValueError('Motion benchmark scope/hash drift')
 return True

def validate_silent_comprehension(out,root=ROOT):
 for role in ('AI1_Research_Agent','AI2_Pipeline_Agent'):
  if out.get(role+'/SILENT_COMPREHENSION.md')!=safe(root,'SYSTEM/rules-live/silent-comprehension.md').read_bytes():raise ValueError('Missing/changed silent comprehension policy')
  if b'SILENT_COMPREHENSION.md' not in out.get(role+'/START_PROMPT.md',b''):raise ValueError('Silent comprehension missing from actual entry')
  if out.get(role+'/silent_comprehension.py')!=safe(root,'SYSTEM/scripts/python/silent_comprehension.py').read_bytes():raise ValueError('Missing/changed silent comprehension runtime')
  expected={'policy':'ledger.silent-comprehension.v1','required_read':'SILENT_COMPREHENSION.md','core_meaning_without_narrator':True,'full_narration_on_screen_is_substitute':False,'extra_routine_renders':0,'extra_owner_approval_rounds':0}
  if json.loads(out[role+'/OWNER_PREFERENCES.json']).get('production_defaults',{}).get('silent_comprehension')!=expected:raise ValueError('Silent comprehension preferences drift')
 return True

def validate_visual_direction(out,root=ROOT):
 for role in ('AI1_Research_Agent','AI2_Pipeline_Agent'):
  if out.get(role+'/VISUAL_DIRECTION.md')!=safe(root,'SYSTEM/rules-live/visual-direction.md').read_bytes():raise ValueError('Missing/changed visual direction policy')
  entry=out.get(role+'/START_PROMPT.md',b'')
  if b'VISUAL_DIRECTION.md' not in entry or b'ledger.story-motion.v1' not in entry:raise ValueError('Visual direction absent from actual entry')
  p=json.loads(out[role+'/OWNER_PREFERENCES.json'])
  v=p.get('production_defaults',{}).get('visual_direction',{})
  if v!={'policy':'ledger.story-motion.v1','required_read':'VISUAL_DIRECTION.md','benchmark_sha256':json.loads(out.get(role+'/STYLE_REFERENCE/REFERENCE.json',b'{}')).get('video_sha256'),'whole_episode_treatment_before_audio':True,'fade_only_is_scene':False,'automatic_legacy_restamp':False}:raise ValueError('Visual preferences drift')
  for name in ('visual_direction.py','STYLE_REFERENCE/REFERENCE.json','STYLE_BRIEF.md','profiles/authored-svg/Visual.motion.tsx'):
   if not out.get(role+'/'+name):raise ValueError('Missing visual direction interface: '+name)
 return True

def validate_scoped_review(out,root=ROOT):
 """Check task-scoped routing and actual canonical detail; no duplicated full load."""
 for role in ('AI1_Research_Agent','AI2_Pipeline_Agent'):
  for entry in ('START_PROMPT.md','WORKFLOW.md'):
   data=out.get(role+'/'+entry,b'')
   if b'TASK_BRIEFS/' not in data or b'SCOPED_REVIEW.md' not in data:raise ValueError('Missing task-scoped review routing: '+role+'/'+entry)
  detail=out.get(role+'/SCOPED_REVIEW.md',b'')
  if detail!=safe(root,'SYSTEM/rules-live/scoped-review.md').read_bytes():raise ValueError('Changed/incomplete canonical scoped review policy')
  for token in (b'AI-mediated PRELISTEN',b'already GRANTED',b'Checkpoint B remains a separate'):
   if token not in detail:raise ValueError('Incomplete scoped review policy')
  for name in ('OWNER_PREFERENCES.json','review_evidence.py','PRELISTEN_REVIEW.template.json'):
   if not out.get(role+'/'+name):raise ValueError('Missing scoped review interface: '+role+'/'+name)
 return True

def validate_single_chat_operator(out):
 """Static export/entry-policy consistency, not a universal provider/render interceptor."""
 policy=None
 for role in ('AI1_Research_Agent','AI2_Pipeline_Agent'):
  raw=out.get(role+'/SINGLE_CHAT_OPERATOR.md',b'')
  if not raw or b'SINGLE_CHAT_2026_10' not in raw:raise ValueError('Missing standing operator policy')
  if policy is not None and policy!=raw:raise ValueError('Divergent operator policy')
  policy=raw
  prefs=json.loads(out[role+'/OWNER_PREFERENCES.json'])['single_chat_operator']
  expected=json.loads('{"automatic_unattended_scheduler": false, "checkpoint": {"carry_external_session": true, "latest_ledger_and_head_required": true, "new_chat_restarts_full_audit": false, "secrets_in_package": false}, "decision_economy": {"approval_unit": "COHERENT_BOUNDED_PHASE_NOT_EACH_DOCUMENT", "blocked_branch_blocks_unrelated_authorized_work": false, "explicit_cap_can_be_silently_expanded": false, "new_chat_requires_audit": false, "one_operator": true, "owner_is_routine_message_relay": false, "protocol": "BOUNDED_EXECUTION.md", "resume_restarts_research": false, "secure_input_must_match_actual_execution": true, "verification_scope": "BUILD_TIME_POLICY_AND_EXPORT_CONSISTENCY_NOT_LLM_BEHAVIOR_OR_NETWORK_ENFORCEMENT"}, "directive_id": "SINGLE_CHAT_2026_10", "editorial_scope": {"apply_before": "FIRST_TOPIC_SUGGESTION", "invalid_list_selection_waives_scope": false, "language": "en", "non_us_setting": "CENTRAL_EXPLICIT_SOURCE_SUPPORTED_US_CONNECTION", "primary_audience": "US", "required_topic_scope": "US_CONNECTED_HISTORY"}, "enforcement_scope": "Agent policy plus static export invariants; two-call runtime cap and explicit single-candidate project gates. No universal external spend/network/raw-CLI interceptor. Historical diagnostic media never promoted.", "external_services": ["Gemini", "YouTube Data API v3"], "free_only": true, "manual_start": true, "money_budget": {"currency": "USD", "max_cost_minor": 0}, "numeric_total_call_cap": "PROJECT_SPECIFIC_INITIAL_CONSENT_REQUIRED", "protocol": "SINGLE_CHAT_OPERATOR.md", "renders": {"after_sample_approval": "ONE_GATED_NATIVE1080_CANDIDATE_THEN_ACCEPT_SAME_BYTES", "automatic_retry": false, "complete_diagnostic_1080": "EXPLICIT_EXCEPTION_ONLY", "complete_preview_540_default": false, "full_render_route": "--candidate-full", "post_render_acceptance": "project delivery after actual whole-file independent and owner receipts; no encoding", "routine_sample_count_max": 1, "sample_duration_seconds_max": 60, "sample_start_seconds": 0, "upscale_540_to_final": false}, "transcripts": {"automated_acquisition_fallback": false, "default_route": "owner_supplied", "missing_action": "BATCH_VIDEO_URLS_AND_WAIT_FOR_FILES", "recover_supplied_first": true, "silent_waiver": false}, "tts": {"normal_synthesis_requests_up_to": 2, "retry_is_second_chunk": false, "same_initial_plan_covers_second_chunk": true, "style": "Investigative, conversational", "third_call_requires_new_decision": true, "voice": "Charon"}, "unknown_billing": "STOP_BEFORE_REQUEST"}')
  if json.dumps(prefs,sort_keys=True)!=json.dumps(expected,sort_keys=True):raise ValueError("Standing operator preferences differ from the complete approved object, including types")
  for entry in ('START_PROMPT.md','WORKFLOW.md'):
   if b'`SINGLE_CHAT_OPERATOR.md`' not in out.get(role+'/'+entry,b''):raise ValueError('Missing current operator entry route')
 return True


def validate_bounded_execution(out,root=ROOT):
 """Build-time routing/declaration checks only; never grants execution authority."""
 canonical=safe(root,'SYSTEM/rules-live/bounded-execution.md').read_bytes()
 required=(b'ledger.decision-economy.v1',b'Scope before suggestions',b'No retroactive widening',b'BRANCH BLOCKED',b'not tasks to shuttle between chats')
 if any(t not in canonical for t in required):raise ValueError('Incomplete bounded execution policy')
 concept=safe(root,'SYSTEM/rules-live/channel-concept-en.txt').read_bytes()
 if b'US-connected history' not in concept or b'primarily American audience' not in concept:raise ValueError('Missing early US concept scope')
 for name in ('ASSISTANT_BOOTSTRAP.md','START_HERE_FA.md','CONTINUE_HERE_FA.md'):
  p=root.parent/name
  # Installed standalone TOOLCHAIN has no kit parent; role routes below still required.
  if p.exists() and (b'US_CONNECTED_HISTORY' not in p.read_bytes() or b'BOUNDED_EXECUTION.md' not in p.read_bytes()):raise ValueError('Stale kit entry: '+name)
 for role in ('AI1_Research_Agent','AI2_Pipeline_Agent'):
  if out.get(role+'/BOUNDED_EXECUTION.md')!=canonical:raise ValueError('Bounded execution export mismatch')
  if out.get(role+'/CHANNEL_CONCEPT_EN.txt')!=concept:raise ValueError('Concept export mismatch')
  profile=json.loads(out[role+'/CHANNEL_PROFILE.json'])
  if profile.get('audience')!={'primary':'US','language':'en','require_us_connection':True}:raise ValueError('US channel profile drift')
  for name in ('START_PROMPT.md','WORKFLOW.md'):
   if b'Before the FIRST topic suggestion' not in out.get(role+'/'+name,b'') or b'`BOUNDED_EXECUTION.md`' not in out.get(role+'/'+name,b''):raise ValueError('Missing pre-topic bounded execution route')
 return True

AUTONOMY_CONTROLLERS=(
 'README_WORKFLOW.md','Outlier-to-Audit-Handoff-v1.1.2.md',
 'YouTube-Gap-Deep-Research-v1.1.3.md','YouTube-Pilot-Fast-Track-v1.0.2.md',
 'YouTube-Delta-Episode-Research-Runner-v1.2.2.md',
 'YouTube-Research-to-Series-Architect-v1.2.2.md',
)
def validate_research_autonomy(out):
 """Check active export routing, not actual LLM behaviour or research quality."""
 policy=None
 required=(
  b'Outlier Research -> Content Audit Collector -> Universal System',
  b'Resolve internally solvable gaps',b'A stage receipt is not a terminal outcome',
  b'does not prove unlimited provider quota',b'Do not enter AI2',
  b'Never fabricate COMPLETE, PASS, saturation or approval',
 )
 for role in ('AI1_Research_Agent','AI2_Pipeline_Agent'):
  key=role+'/AI1_AUTONOMY.md';data=out.get(key,b'')
  if not data or any(token not in data for token in required):
   raise ValueError('Missing/incomplete AI1 autonomy policy: '+key)
  if policy is not None and data!=policy:raise ValueError('Divergent role autonomy policy')
  policy=data
  for entry in ('START_PROMPT.md','WORKFLOW.md'):
   pointer=b'Before AI1 research/resume or accepting its handoff, read `AI1_AUTONOMY.md`'
   if pointer not in out.get(role+'/'+entry,b''):
    raise ValueError('Missing/misdirected AI1 autonomy routing: '+role+'/'+entry)
 base='AI1_Research_Agent/'
 for name in AUTONOMY_CONTROLLERS:
  key=base+'TOOLS/Universal_System-v1.3.2/'+name
  if b'`../../AI1_AUTONOMY.md`' not in out.get(key,b''):
   raise ValueError('Missing/misdirected autonomy controller routing: '+key)
 if b'not an approval checkpoint' not in out.get(base+'START_PROMPT.md',b''):
  raise ValueError('AI1 entry restores micro-approval checkpoint')
 contract=out.get(base+'EPISODE_PACK_CONTRACT.md',b'')
 if b'First recover supplied tracks' not in contract or b'Only when the missing input cannot be recovered' not in contract:
  raise ValueError('Transcript recovery must precede owner escalation')
 return True

def validate_research_bridge(out):
 """Require active integration in both exported roles; not LLM execution proof."""
 for role in ('AI1_Research_Agent','AI2_Pipeline_Agent'):
  for name in ('RESEARCH_STORY.md','TOOLS/research_bridge.py'):
   if not out.get(role+'/'+name):raise ValueError('Missing research bridge: '+role+'/'+name)
  for entry in ('START_PROMPT.md','WORKFLOW.md'):
   if b'`RESEARCH_STORY.md`' not in out.get(role+'/'+entry,b''):raise ValueError('Missing research bridge entry route')
  if b'research_pack_check' not in out.get(role+'/channel_contract.py',b''):raise ValueError('Research bridge not integrated in channel preflight')
  if b'attach-research' not in out.get(role+'/project_workflow.py',b''):raise ValueError('Missing original research binding route')
  if b'episode-check' not in out.get(role+'/TOOLS/evidence_tools.py',b''):raise ValueError('Missing executable episode check')
 for name in AUTONOMY_CONTROLLERS:
  if b'`../../RESEARCH_STORY.md`' not in out.get('AI1_Research_Agent/TOOLS/Universal_System-v1.3.2/'+name,b''):raise ValueError('Missing research bridge controller route')
 return True

def validate_audience_selection(out):
 """Routing/byte presence only, not actual agent execution or semantic acceptance."""
 policies=[]
 for role in ('AI1_Research_Agent','AI2_Pipeline_Agent'):
  data=out.get(role+'/AUDIENCE_SELECTION.md',b'')
  if any(token not in data for token in (b'audience-selection.v1',b'MARKET_LED',b'EDITORIAL_TEST')):raise ValueError('Missing current selection policy')
  policies.append(data)
  for entry in ('START_PROMPT.md','WORKFLOW.md'):
   if b'`AUDIENCE_SELECTION.md`' not in out.get(role+'/'+entry,b''):raise ValueError('Missing selection entry route')
  if b'validate_selection' not in out.get(role+'/TOOLS/research_bridge.py',b''):raise ValueError('Missing executable selection integration')
 if policies[0]!=policies[1]:raise ValueError('Divergent role selection policies')
 for name in AUTONOMY_CONTROLLERS:
  if b'`../../AUDIENCE_SELECTION.md`' not in out.get('AI1_Research_Agent/TOOLS/Universal_System-v1.3.2/'+name,b''):raise ValueError('Missing selection controller route')
 return True

def validate_continuity(out,current):
 required=(b'CLEAN_BASE_NO_ACTIVE_PROJECT',b'Accounting is NOT reset',b'No previous episode consent is inherited',b'Charon',b'Investigative, conversational')
 if any(x not in current for x in required):raise ValueError('Clean base lacks project/consent/accounting boundaries')
 expected={'schema': 'ledger.clean-base.v1', 'mode': 'CLEAN_BASE_NO_ACTIVE_PROJECT', 'active_project': None, 'selected_topic': None, 'episode_identifier': None, 'execution_authorized': False, 'publication_authorized': False, 'historical_consent_inherited': False, 'accounting_reset': False, 'operational_state': 'EXTERNAL_CONTINUITY_REQUIRED_BEFORE_GOVERNED_SPEND', 'api_calls_remaining': None, 'new_project_call_cap': None, 'runtime_ready': 'NOT_CHECKED', 'independent_acceptance': 'NOT_RUN', 'reference_media_scope': 'DESIGN_REFERENCE_ONLY_NOT_PROJECT_AUTHORITY'}
 for role in ['AI1_Research_Agent','AI2_Pipeline_Agent']:
  if json.dumps(json.loads(out.get(role+'/CLEAN_START.json',b'{}')),sort_keys=True)!=json.dumps(expected,sort_keys=True):raise ValueError('Clean start has active/inherited/reset state')
  if out.get(role+'/PROJECT_MEMORY/CURRENT_STATE.md')!=current:raise ValueError('Missing/stale exported current state: '+role)
  for entry in ['START_PROMPT.md','WORKFLOW.md']:
   if b'`PROJECT_MEMORY/CURRENT_STATE.md`' not in out.get(role+'/'+entry,b''):raise ValueError('Missing current-state routing: '+role+'/'+entry)
  if any('/PROJECT_MEMORY/archive/' in n or n.endswith('/PROJECT_STATE.md') or '/archive/configs/' in n for n in out):raise ValueError('Obsolete memory/provenance export')
 return True

def workspace(root):return safe(root,'.work')
def inventory(root):
 w=workspace(root);result={}
 if not w.exists():return result
 for p in w.rglob('*'):
  if any(x in IGNORED for x in p.relative_to(w).parts):continue
  if p.is_symlink():raise ValueError('Symlink in workspace')
  if p.is_file() and p!=w/'state.json':result[p.relative_to(w).as_posix()]=sha(p.read_bytes())
 return result

def atomic(p,data):
 p.parent.mkdir(parents=True,exist_ok=True);fd,name=tempfile.mkstemp(prefix='.clean-',dir=p.parent)
 try:
  with os.fdopen(fd,'wb') as f:f.write(data)
  os.replace(name,p)
 finally:
  if os.path.exists(name):os.unlink(name)
def check(root=ROOT):
 outputs=render(root) | profile_fixtures(root);w=workspace(root);now=inventory(root);p=safe(root,'.work/state.json')
 if not p.exists():
  if now:raise ValueError('Untracked workspace; refusing to adopt existing files')
  return {'status':'SOURCE_VALID_NOT_PREPARED','generated_files':0,'planned_files':len(outputs)}
 state=json.loads(p.read_text())
 if now!=state:raise ValueError('Workspace was edited/incomplete/unmanaged. Preserve edits; do not overwrite. See docs/RUNBOOK.md.')
 expected={p:sha(b) for p,b in outputs.items()}
 if now!=expected:raise ValueError('Sources changed; run build before production')
 return {'status':'PASS','generated_files':len(outputs)}
def checked_retirements(registry,state,outputs):
 removed=set(state)-set(outputs)
 allowed=registry.get('retired_exports',{})
 if any(name not in allowed or state[name]!=allowed[name] for name in removed):raise ValueError('Deleting exports requires reviewed exact-byte migration')
 return sorted(removed)

def build(root=ROOT):
 outputs=render(root) | profile_fixtures(root);w=workspace(root);now=inventory(root);p=safe(root,'.work/state.json')
 if p.exists():
  state=json.loads(p.read_text())
  if now!=state:raise ValueError('Dirty/incomplete workspace; build refuses overwrite')
  removed=checked_retirements(load(root),state,outputs)
 elif now:raise ValueError('Untracked workspace; build refuses overwrite')
 else:removed=[]
 changes=[n for n,b in outputs.items() if now.get(n)!=sha(b)]
 for name in changes:atomic(safe(w,name),outputs[name])
 for name in removed:safe(w,name).unlink() # exact frozen bytes only; modified snapshots already block above
 atomic(p,(json.dumps({n:sha(b) for n,b in sorted(outputs.items())},indent=2)+'\n').encode())
 check(root)
 archives=safe(root,'.build/role-archives');archives.mkdir(parents=True,exist_ok=True)
 for role in load(root)['managed_roots']:
  target=archives/(role+'.zip')
  fd,tmp=tempfile.mkstemp(prefix='.role-',dir=archives);os.close(fd)
  try:
   with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED) as z:
    for name,raw in sorted(outputs.items()):
     if name.startswith(role+'/'):
      info=zipfile.ZipInfo(name,date_time=(2026,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,raw)
   os.replace(tmp,target)
   if root.name=='TOOLCHAIN' and root.parent.name=='CURRENT':
    delivery=root.parent/'ROLES'
    if delivery.is_symlink():raise ValueError('Role archive destination is symlink')
    delivery.mkdir(exist_ok=True);atomic(delivery/(role+'.zip'),target.read_bytes())
  finally:
   if os.path.exists(tmp):os.unlink(tmp)
 if root==ROOT and load(root).get('unified_workflow') and load(root).get('distribution_profile')!='production':
  sys.path.insert(0,str(root/'SYSTEM/scripts/python'))
  import build_identity
  identity=build_identity.status(root)
  c=Path(os.environ.get('LEDGER_CHANNEL_DIR','/data/TimeLedger_CHANNEL'));c.mkdir(parents=True,exist_ok=True);atomic(c/'LAST_MAINTENANCE_BUILD.json',(json.dumps({'canonical_source_sha256':identity['canonical_source_sha256'],'release':json.loads((root/'RELEASE.json').read_text())['release']},indent=2)+'\n').encode())
 return {'status':'PASS','updated':len(changes),'workspace':'.work','role_archives':'.build/role-archives'}
def locate(query,root=ROOT):
 m=load(root);result=[]
 for row in m['files']:
  raw=safe(root,row['source']).read_bytes();extra=[x['source'] for k,x in m.get('fragments',{}).items() if ('{{shared:'+k+'}}').encode() in raw]
  if query.lower() in ' '.join([row['source'],*row['targets'],row.get('section',''),*extra]).lower():result.append({**row,**({'shared_sources':extra} if extra else {})})
 return result

def profile_fixtures(root=ROOT):
 return {} if load(root).get('distribution_profile')=='production' else fixture_payloads(root)

def fixture_payloads(root=ROOT):
 index=json.loads(safe(root,'tests/fixtures-index.json').read_text());result={}
 with zipfile.ZipFile(safe(root,'tests/fixtures.zip')) as z:
  if len(z.namelist())!=len(set(z.namelist())) or set(z.namelist())!=set(index):raise ValueError('Fixture inventory mismatch')
  for name,h in index.items():
   safe(root,name)
   allowed=name.startswith('TEST_SUPPORT/')
   if not allowed:raise ValueError('Fixture path outside support scope')
   b=z.read(name)
   if sha(b)!=h:raise ValueError('Fixture hash mismatch: '+name)
   result[name]=b
 locks=safe(root,'tests/role-byte-locks.json').read_bytes()
 if json.loads(locks).get('files_excluding_this_manifest'):result['CURRENT_ROLE_TEST_SNAPSHOT.json']=locks
 return result

def export_agent(agent,out,root=ROOT):
 build(root);name={'ai1':'AI1_Research_Agent','ai2':'AI2_Pipeline_Agent'}[agent];out=Path(out).resolve()
 if out.exists():raise ValueError('Export destination already exists')
 if out.is_relative_to(workspace(root).resolve()) or out.is_relative_to((root/'RULES').resolve()) or out.is_relative_to((root/'SYSTEM').resolve()) or out.is_relative_to((root/'tests').resolve()):raise ValueError('Do not export into system/source/workspace folders')
 out.parent.mkdir(parents=True,exist_ok=True)
 with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
  for p,b in sorted(render(root).items()):
   if p.startswith(name+'/'):
    info=zipfile.ZipInfo(p,date_time=(1980,1,1,0,0,0));info.create_system=3;info.external_attr=0o100644<<16;info.compress_type=zipfile.ZIP_DEFLATED
    z.writestr(info,b)
 return {'status':'PASS','agent':agent,'archive':str(out),'purpose':'Standalone execution; source maintenance uses the current canonical package.'}

def run_tests(root=ROOT):
 # Default acceptance is the one test route (RULES C40/K15);
 # the legacy unified-workflow file was deleted simplify
 # round 3, so delegate to run.py test with the report under
 # .build (never historical QUALITY evidence).
 import datetime
 report='.build/test-results/'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.json'
 return subprocess.call([sys.executable,'-B',str(root/'run.py'),'test','--out',str(safe(root,report))],cwd=root)

