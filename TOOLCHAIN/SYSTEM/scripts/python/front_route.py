"""Read-only, evidence-limited view of the documented episode route.

The view does not authorize operations. Unknown external/manual evidence stays
unknown, and out-of-order reports are observations rather than new gates.
"""
from pathlib import Path
import contextlib, io, json, re, shlex
from front_common import load, project, safe

KIT = Path(__file__).resolve().parents[3]
REPO = KIT.parent
# Ordered runbook sections and their native implementation targets. Manual
# Studio stages deliberately do not pretend to inspect another project.
STEPS = (
 ('research_scope','Research scope and quota','1. **Research scope', ('front_research.py','front_safety.py')),
 ('topic_comments','Topic-check and comment evidence','Topic-check and comment evidence', ('front_research.py','front_comments.py')),
 ('topic_sources','Topic choice and sources','2. **Topic and sources', ('research_stage.py','project_workflow.py','front_quantities.py','research_bridge.py','evidence_tools.py','front_research.py','front_text.py')),
 ('visual_coverage','Visual-coverage check','Pre-Text Lock: asset availability', ()),
 ('script_review','Script review (شورا)','3. **Script review', ('front_text.py',)),
 ('text_lock','Text Lock','3. **Script review', ('front_text.py',)),
 ('narration','Narration and audio','4. **Narration and listening', ('front_audio.py','audioflow/owner_audio.py')),
 ('listening','Listening check and timing','4. **Narration and listening', ('front_audio.py','audioflow/owner_audio.py')),
 ('directing','Directing inputs','5. **Directing and export', ('front_handoff_v31_export.py',)),
 ('handoff','Private handoff export','Exact v3.1 export and release', ('front_handoff_v31_export.py','front_handoff_verify.py')),
 ('storyboard','Storyboard review before render','Studio', ()),
 ('render','Studio render','Studio', ()),
 ('video_review','Owner final viewing','Video review (every render)', ()),
 ('publication','Publication package','Studio', ()),
)


def sections(text):
 """Extract section bodies from the legacy runbook archive, not a frozen command copy."""
 headings=list(re.finditer(r'^#{2,3} (.+)$',text,re.M)); result={}
 for i,m in enumerate(headings): result[m.group(1)]=text[m.end():headings[i+1].start() if i+1<len(headings) else len(text)]
 return result


def documented(section):
 """Return runnable documented script lines (comments and inline snippets excluded)."""
 return [x.strip() for x in section.splitlines() if re.match(r'^\s*python3\s+(?:-B\s+)?(?:TOOLCHAIN/run\.py|TOOLCHAIN/SYSTEM/scripts/python/[^\s]+\.py)\b',x)]


def resolve_command(line, kit=KIT):
 """Resolve script and dispatch target, never execute the documented command."""
 args=shlex.split(line,comments=True); i=1
 if i<len(args) and args[i]=='-B':i+=1
 if i>=len(args):return ['invalid command']
 script=args[i]; missing=[]; repo=kit.parent
 if not (repo/script).is_file():missing.append(script)
 if script!='TOOLCHAIN/run.py':return missing
 rest=args[i+1:]
 if not rest:return missing
 first=rest[0]
 targets={'front':'front_cli.py','research':'research_stage.py','project':'project_workflow.py'}
 if first=='publish':
  if not (kit/'.work/AI2_Pipeline_Agent/publishing.py').is_file():missing.append('TOOLCHAIN/.work/AI2_Pipeline_Agent/publishing.py')
 elif first in targets:
  f=kit/'SYSTEM/scripts/python'/targets[first]
  if not f.is_file():missing.append(str(f.relative_to(repo)))
  if first=='front' and len(rest)>1:
   # The same parser used by L232 rejects removed subcommands and bad syntax.
   from front_cli import parser
   parsed=['1' if arg.startswith('$') else arg for arg in rest[1:]]
   try:
    with contextlib.redirect_stderr(io.StringIO()):parser().parse_args(parsed)
   except SystemExit:missing.append('invalid front command: '+rest[1])
   action=rest[1]
   targets2={'research':'front_research.py','comments':'front_comments.py','consent':'front_safety.py','ledger':'front_quantities.py','draft':'front_text.py','prepare-review':'front_text.py','review':'front_text.py','text-lock':'front_text.py','audio':'front_audio.py','handoff-v31':'front_handoff_v31_export.py','doctor':'front_safety.py','v31-topic':'v31_topic.py','v31-shots':'v31_gate_receipts.py','v31-listening':'v31_listening.py','v31-consent-packet':{'topic':'v31_topic.py','audio':'v31_content_audio.py','handoff':'v31_listening.py'}.get(parsed[parsed.index('--scope')+1]) if '--scope' in parsed and parsed.index('--scope')+1<len(parsed) else None}
   name=targets2.get(action)
   if name and not (kit/'SYSTEM/scripts/python'/name).is_file():missing.append('TOOLCHAIN/SYSTEM/scripts/python/'+name)
 else:missing.append('unrecognized run.py command: '+first)
 return missing


def evidence(root, doctor):
 """Build a diagnostic route from existing checks and existing files only."""
 root=Path(root)
 passed={x['check'] for x in doctor.get('checks',[]) if x.get('status')=='PASS'}
 try:c=project(root)
 except (OSError,ValueError,KeyError,TypeError):c={}
 def present(name):
  try:return safe(root,name,False).is_file()
  except (OSError,ValueError,TypeError):return False
 # Completion of research artifacts is not evidence of current consent or a
 # separately authenticated editorial decision. No authorization is inferred.
 research='original_research' in passed
 try:
  rounds=load(root/'FRONT/RESEARCH_ROUNDS.json'); research_done=any(x.get('completed') is True and x.get('exit_code')==0 for x in rounds.get('rounds',[]))
 except (OSError,ValueError,KeyError,TypeError):research_done=False
 try:
  attempts=load(root/'FRONT/COMMENT_ATTEMPTS.json'); comments_done=any(x.get('status')=='COMPLETE' and x.get('request_count',0)>0 for x in attempts.get('attempts',[]))
 except (OSError,ValueError,KeyError,TypeError):comments_done=False
 try:
  events=[json.loads(line) for line in safe(root,'runlog.jsonl').read_text().splitlines()]
  handed_off=any(x.get('stage')=='front handoff' and x.get('accepted_rejected')=='accepted' and x.get('detail',{}).get('exit_code')==0 for x in events)
 except (OSError,ValueError,KeyError,TypeError):handed_off=False
 # Legacy project state can record candidate artifacts, but cannot establish
 # a Studio storyboard approval. Validate state paths before its hash check.
 candidate=False; delivered=False; packaged=False; phase=None
 try:
  import workflow_state as W
  state=load(safe(root,'STATE.json'))
  for rel in (state.get('evidence') or {}):safe(root,rel)
  checked=W.verify(root)
  if checked.get('consistent'):
   phase=checked.get('state')
   candidates=[rel for rel in state.get('evidence',{}) if Path(rel).suffix.lower() in ('.mp4','.mov','.webm','.mkv')]
   if candidates and phase in ('CANDIDATE_RENDERED','CANDIDATE_COMMITTED','DELIVERY_PACKAGED'):candidate=True
   if '.ledger/DELIVERY.json' in state.get('evidence',{}):
    receipt=load(safe(root,'.ledger/DELIVERY.json'));media=safe(root,receipt['media_file'])
    if W.sha_file(media)==receipt.get('media_sha256'):
     candidate=True;delivered=phase in ('CANDIDATE_COMMITTED','DELIVERY_PACKAGED')
   packaged=phase=='DELIVERY_PACKAGED' and bool(state.get('evidence'))
 except (OSError,ValueError,KeyError,TypeError,AttributeError):pass
 candidate_done=candidate and phase in ('CANDIDATE_RENDERED','CANDIDATE_COMMITTED','DELIVERY_PACKAGED')
 # Studio-side steps are visible only through the sealed, run-key-bound
 # STUDIO_STATUS.json record written when a step completes (audit 01, F7).
 import studio_status as SS
 studio={step:False for step in SS.STEPS}
 try:
  record=load(safe(root,'STUDIO_STATUS.json'))
  script=(c.get('authoritative') or {}).get('script')
  if isinstance(script,dict):draft_sha=script.get('sha256')
  elif script:
   import hashlib as _hashlib
   draft_sha=_hashlib.sha256(safe(root,script).read_bytes()).hexdigest()
  else:draft_sha=None
  studio=SS.verify_record(record,c.get('run_key'),draft_sha)
 except (OSError,ValueError,KeyError,TypeError,AttributeError):pass
 timing='accepted_timing' in passed
 draft='draft_mechanical' in passed
 lock='Text_Lock' in passed
 signals={
  'research_scope':research_done,
  'topic_comments':comments_done,
  'topic_sources':research and 'structured_claims' in passed and draft,
  'visual_coverage':studio['visual_coverage'], # sealed Studio status record, bound to run_key and current draft
  'script_review':'owner_text_review' in passed,
  'text_lock':lock and 'handoff_claim_mapping' in passed,
  'narration':lock and present('AUDIO_HANDOFF/NARRATION_EXPORT.json'),
  'listening':timing,
  'directing':handed_off, # both supported front handoffs include directing inputs
  'handoff':handed_off, # recorded export, not independent release verification
  'storyboard':studio['storyboard'], 'render':candidate_done or studio['render'], 'video_review':studio['video_review'], 'publication':studio['publication'], # sealed Studio status record (F7)
 }
 observations={
  'research_scope':present('FRONT/RESEARCH_PLAN.json'),
  'topic_comments':present('FRONT/COMMENTS_PLAN.json'),
  'topic_sources':bool(c.get('front_draft') or c.get('front_research') or c.get('front_ledger')),
  'visual_coverage':any(present('research/'+p.name) for p in (root/'research').glob('asset-*.json')) if (root/'research').is_dir() and not (root/'research').is_symlink() else False,
  'script_review':bool(c.get('front_review')),
  'text_lock':bool(c.get('authoritative',{}).get('script')),
  'narration':present('AUDIO_HANDOFF/NARRATION_EXPORT.json'),
  'listening':timing or present(str(c.get('host','04_REMOTION_EPISODE'))+'/out/owner-listening/RECORD.json'),
  'directing':present('DIRECTING_INPUTS.json') or handed_off,
  'handoff':handed_off,
  'storyboard':studio['storyboard'],'render':candidate or present('.ledger/DELIVERY.json') or studio['render'],'video_review':delivered or studio['video_review'],'publication':packaged or studio['publication'],
 }
 details={
  'research_scope':'Completed recorded research round; fresh consent is separately checked by doctor.',
  'topic_comments':'A completed recorded comment attempt; coverage and current consent are not inferred.',
  'topic_sources':'Bound research, claims and draft; topic-choice approval is not inferred.',
  'visual_coverage':'Sealed Studio status record (STUDIO_STATUS.json), bound to the run_key and the current locked draft; absent or stale records stay invisible here.',
  'directing':'A recorded front handoff includes directing inputs; verify the external archive.',
  'handoff':'Recorded export only; independently verify the private archive and release.',
  'storyboard':'Sealed Studio status record (STUDIO_STATUS.json) in the project; written when storyboard review completes.',
  'render':'Hash-checked legacy candidate state, or the sealed Studio status record (STUDIO_STATUS.json) written at delivery.',
  'video_review':'Sealed Studio status record (STUDIO_STATUS.json); the record is status evidence, not the owner acceptance itself (DECISIONS.md holds verdicts).',
  'publication':'Sealed Studio status record (STUDIO_STATUS.json), or legacy packaging state as an observation; neither is publication approval — the owner publishes.',
 }
 return signals,observations,details


def route(root, doctor, kit=KIT, repo=REPO):
 """Build a diagnostic route from existing checks and existing files only."""
 root=Path(root);kit=Path(kit);repo=Path(repo)
 # Front route sections live in the current RUNBOOK only
 # (simplify round 3, 2026-12-12); the legacy v3.1 body
 # is archived at archive/closed-packets-2026-12-11.
 current=(repo/'docs/RUNBOOK.md').read_text(encoding='utf-8')
 sec=sections(current)
 signals,observations,details=evidence(root,doctor)
 try:v31=project(root).get('front_gate_model')=='v31' or (root/'FRONT/v31-topic-reviews').exists() or (root/'FRONT/v31-topic-receipts').exists()
 except (OSError,ValueError,KeyError,TypeError):v31=False
 rows=[]; first_pending=False
 for key,label,heading,targets in STEPS:
  matches=[body for h,body in sec.items() if h.startswith(heading)]
  missing=[];commands=[]
  if len(matches)!=1:missing.append('RUNBOOK section missing or ambiguous: '+heading)
  else:
   commands=documented(matches[0])
   if v31 and key in ('research_scope','topic_comments'):
    gate=sec.get('Legacy v3.1 owner-message formats (witnessed legacy projects only)')
    if gate is None:missing.append('RUNBOOK section missing: Legacy v3.1 owner-message formats');commands=[]
    else:
     prefixes=('front v31-topic ', 'front consent ', 'front research ') if key=='research_scope' else ('front comments ',)
     commands=[cmd for cmd in documented(gate) if any(('TOOLCHAIN/run.py '+prefix) in cmd for prefix in prefixes)]
     if not commands:missing.append('v3.1 documented commands missing: '+key)
   if v31 and key=='topic_sources':
    commands=[cmd for cmd in commands if 'editorial-test-route' not in cmd]
    details[key]=details.get(key,'Topic choice and sources.')+' EDITORIAL_TEST permission applies only if that route is actually needed.'
   if v31 and key in ('script_review','text_lock'):
    commands=[cmd for cmd in commands if any(('TOOLCHAIN/run.py front '+action+' ') in cmd for action in ('prepare-review','review','text-lock'))]
    details[key]='Run front v31-shots before review and Text Lock; follow docs/RUNBOOK.md front route sections. An owner reply is never inferred.'
   if v31 and key in ('narration','listening'):
    commands=[]
    details[key]='Use front audio v31-plan and v31-run after the scoped Text Lock reply; use front v31-listening prepare and confirm with the actual listening reply. Follow docs/RUNBOOK.md front route sections.'
   if v31 and key=='directing':
    commands=[]
    details[key]='Prepare directing inputs via the v3.1 handoff after the actual listening receipt; follow docs/RUNBOOK.md front route sections.'
   if v31 and key=='handoff':
    commands=[cmd for cmd in commands if 'front_handoff_verify.py verify' in cmd]
    details[key]='Use front handoff-v31 --listening-receipt with the actual listening receipt; follow docs/RUNBOOK.md front route sections and verify the private archive.'
   for cmd in commands:missing.extend(resolve_command(cmd,kit))
   # Include scripts in inline examples and shell command substitutions.
   for script in re.findall(r'python3\s+(?:-B\s+)?(TOOLCHAIN/[A-Za-z0-9_./-]+\.py)',matches[0]):
    if not (repo/script).is_file():missing.append(script)
   if 'python3 -B -m yt_outlier' in matches[0]:
    from front_research import TOOL
    name='SYSTEM/scripts/python/research/'+TOOL+'src/yt_outlier/__main__.py'
    if not (kit/name).is_file():missing.append('TOOLCHAIN/'+name)
  for name in targets:
   if not (kit/'SYSTEM/scripts/python'/name).is_file():missing.append('TOOLCHAIN/SYSTEM/scripts/python/'+name)
  if key=='visual_coverage' and not (repo.parent/'studio/scripts/asset_availability.py').is_file():missing.append('studio/scripts/asset_availability.py')
  if key=='publication' and not (repo/'scripts/publication_step.py').is_file():missing.append('scripts/publication_step.py')
  status='MISSING-TOOL' if missing else 'DONE' if signals[key] else 'NEXT' if not first_pending else 'BLOCKED'
  if status!='DONE':first_pending=True
  rows.append({'step':label,'status':status,'detail':details.get(key,'Verified by existing project evidence.' if signals[key] else 'No verified completion evidence in this project.'),'missing_tools':sorted(set(missing)),'documented_commands':commands,'observed':observations[key]})
 # Surface newly inserted RUNBOOK headings instead of silently omitting them.
 keys=list(sec);start=next((i for i,h in enumerate(keys) if h.startswith('1. **Research scope')),len(keys))
 end=next((i for i,h in enumerate(keys) if h.startswith('Front-route runbook')),len(keys))
 for i,h in reversed(list(enumerate(keys[start:end],start))):
  if any(h.startswith(step[2]) for step in STEPS):continue
  if h.startswith('Legacy v3.1 owner-message formats'):continue
  next_index=next((n for n,step in enumerate(STEPS) if any(k.startswith(step[2]) for k in keys[i+1:end])),len(rows))
  rows.insert(next_index,{'step':'Unmapped RUNBOOK section: '+h,'status':'MISSING-TOOL','detail':'Route mapping is missing; inspect the documented section.','missing_tools':['route mapping'],'documented_commands':documented(sec[h]),'observed':False})
 pending=False
 for row in rows:
  if row['status'] not in ('DONE','MISSING-TOOL'):row['status']='BLOCKED' if pending else 'NEXT'
  if row['status']!='DONE':pending=True
 warnings=[]
 for i,row in enumerate(rows):
  if row['status']!='DONE':
   later=next((x for x in rows[i+1:] if x['observed'] or x['status']=='DONE'),None)
   if later:warnings.append('OUT-OF-ORDER: '+later['step']+' evidence exists while '+row['step']+' is not verified done; investigate, not an approval or gate.')
 return {'scope':'Read-only diagnostic; unverified is not proof of non-completion or approval. No new gates.','steps':rows,'warnings':warnings}
