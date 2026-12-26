"""Active draft -> single owner packet -> Text Lock -> owner audio export.
Mechanical checks are not factual/editorial review. No automatic human PASS.
"""
from pathlib import Path
from decimal import Decimal,InvalidOperation
import json,re,statistics,io
import csv_io
from front_common import *
from front_quantities import WORDS,MONTH,candidates,validate_claims
HUMAN=('strongest_supported_hook','payoff_promise','loop_payoffs','causal_logic','who_paid_profited_cost','claim_wording_limits','factual_mapping','no_false_certainty','retention_and_ending','style_and_visual_intent')
from production.parse import PAUSE_TAG_NAMES
_PAUSES='|'.join(re.escape(n) for n in sorted(PAUSE_TAG_NAMES,key=len,reverse=True))
def clean(text):
 require(isinstance(text,str) and text.strip(),'Nonempty sentence required')
 # Pause tags survive (Phase 2 section 5): the allowlisted
 # <short pause>/<medium pause>/<long pause> (production/parse.py
 # PAUSE_TAG_NAMES) are pacing the TTS reads and the pacing
 # counter times; only other inline tags are stripped. A bracket
 # form naming a pause tag is kept in its canonical angle form.
 text=re.sub(r'[\[<]('+_PAUSES+r')[\]>]',lambda m:'<'+m.group(1).lower()+'>',text,flags=re.I)
 text=re.sub(r'<(?!(?:'+_PAUSES+r')>)[^<>]*>|\[(?:pause|sigh|laugh|breath)[^\]]*\]','',text,flags=re.I)
 text=text.translate(str.maketrans('','','"“”„«»'))
 text=re.sub(r"(?<!\w)['‘]([^'’\n]+)['’](?!\w)",r'\1',text)
 return ' '.join(text.split())
def parser():
 from adaptive_duration import parser as existing
 return existing()
def ledger(root,c):
 ref=c['front_ledger'];p=safe(root,ref['file']);require(sha(p.read_bytes())==ref['sha256'],'Ledger binding changed');return validate_claims(load(p))
def render(spec,run_key):
 require(isinstance(spec,dict) and set(spec)=={'revision','title','producer_id','beats','editorial','speech_metadata'},'Draft spec fields must be revision,title,producer_id,beats,editorial,speech_metadata')
 require(re.fullmatch(r'[A-Za-z0-9_-]+',spec['revision']) and spec['producer_id'] and spec['title'],'Explicit revision/title/producer required')
 parts=['# 01_SCRIPT','Pipeline Version: Pipeline v4.2','Run Key: '+run_key,'Revision: '+spec['revision'],'Status: DRAFT',''];sentences=[];ids=set();changes=[]
 require(isinstance(spec['beats'],list) and spec['beats'],'At least one beat required')
 for bi,b in enumerate(spec['beats'],1):
  require(set(b)=={'title','chunks'} and isinstance(b['title'],str) and b['title'].strip() and '\n' not in b['title'],'Beat title/chunks required')
  parts+=['## BEAT '+str(bi)+' - '+b['title']]
  require(isinstance(b['chunks'],list) and b['chunks'],'Nonempty beat chunks')
  for ci,ch in enumerate(b['chunks'],1):
   require(isinstance(ch,list) and ch,'Chunk contains sentence records');parts+=['### CHUNK '+str(ci),'#### TRANSCRIPT']
   for s in ch:
    require(isinstance(s,dict) and set(s)=={'sentence_id','text','kind','claim_ids','logic','visual_words','attribution'},'Every sentence needs ID,text,kind,claims,logic,visual_words,attribution')
    require(re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]*',s['sentence_id']) and s['sentence_id'] not in ids,'Distinct sentence ID required');ids.add(s['sentence_id'])
    require(s['kind'] in ('factual','question','explanation','consequence','nonfactual') and isinstance(s['claim_ids'],list) and isinstance(s['attribution'],bool),'Sentence kind/claims/attribution invalid')
    text=clean(s['text']);require('\n' not in text and not text.startswith('#'),'Narration cannot inject structural headers')
    if text!=s['text']:changes.append({'sentence_id':s['sentence_id'],'before':s['text'],'after':text,'scope':'quotes/inline delivery tags/whitespace only'})
    sentences.append({**s,'text':text,'shot_id':f'B{bi}_C{ci}','beat':bi});parts.append(text)
   parts.append('')
 return ('\n'.join(parts)+'\n').encode(),sentences,changes

def assess(root,c,spec,script_raw,rows):
 by={q['claim_id']:q for q in ledger(root,c)['claims']};errors=[];warnings=[];ids=[r['sentence_id'] for r in rows];P=parser();counts=[P.count_words(r['text']) for r in rows];average=statistics.mean(counts);cursor=0;starts={};visual=[]
 def fail(test,msg):
  if not test:errors.append(msg)
 def warn(test,msg):
  if not test:warnings.append(msg)
 require(isinstance(spec['editorial'],dict),'editorial object required');e=spec['editorial']
 warn(12<=average<=16,'Average sentence length must be 12-16 words; observed '+str(round(average,2)))
 for s,n in zip(rows,counts):
  sid=s['sentence_id'];t=s['text'];starts[sid]=cursor;cursor+=n/138*60
  warn(n<=25,sid+': sentence exceeds 25 words')
  warn(not WORDS.search(t),sid+': number words forbidden in NEW drafts; write digits, do not expand speech text')
  warn(not MONTH.search(t),sid+': use precision-preserving ISO digits for dates, not month words')
  warn(not re.search(r'\b(?:perhaps|maybe|apparently|it seems|likely|allegedly|in summary|to recap|as we have seen|in conclusion)\b',t,re.I),sid+': hedging/recap wording; narrow to supported evidence, never manufacture certainty')
  warn(not re.search(r"\b(?:let me explain|imagine|picture this|you need to know|let.s take a look)\b",t,re.I),sid+': narrator-instruction phrase')
  if re.search(r'\b(?:complexity|framework|transformation|institutionalization|is defined as|refers to)\b',t,re.I):warnings.append(sid+': abstract/definition wording needs owner review')
  fail(len(s['claim_ids'])==len(set(s['claim_ids'])) and all(k in by for k in s['claim_ids']),sid+': unknown/duplicate claim mapping')
  if s['kind'] in ('factual','consequence','explanation'):fail(bool(s['claim_ids']),sid+': every factual/explanatory sentence must map to a claim before Text Lock')
  for cid in s['claim_ids']:
   if cid not in by:continue
   claim=by[cid];fail(claim['evidence_status']=='SUPPORTED',sid+': unsupported/contradicted claim '+cid)
  # Numeric semantics (owner decision 2026-11-19, DECISIONS "option B"): a
  # spoken number in a factual sentence is backed when it exactly matches a
  # mapped quantity by numeric value, matches a rounding declared for that
  # quantity in the ledger data (declared_spoken_values — mechanically
  # verified faithful at ledger validation, never inferred here), or matches
  # a declared derivation quantity. Dates and years compare as exact strings
  # at their own precision, so a coarser spoken date passes only when the
  # ledger declares that precision prefix. Anything unmapped or unverifiable
  # still fails. Purely grammatical constructions (determiner/pronoun 'one'
  # with no unit after it; the 'first time' idiom beside 'first of all' /
  # 'at first'; the 'first name' compound; a sentence-initial enumeration
  # 'First,') and word references the parser leaves genuinely ambiguous
  # assert no definite quantity and are not quantity claims.
  quantities=[q for cid in s['claim_ids'] if cid in by for q in by[cid]['quantities']]
  exact_dates={q['value'] for q in quantities if q['type'] in ('date','year')}
  declared_dates={v for q in quantities if q['type']=='date' for v in q.get('declared_spoken_values',[])}
  exact_values=set();declared_values=set()
  for q in quantities:
   if q['type'] in ('date','year'):continue
   exact_values.add(Decimal(q['value']));declared_values.update(Decimal(v) for v in q.get('declared_spoken_values',[]))
  for q in candidates(t,word_review=True):
   lit=q['literal'].lower();tail=t[q['end']:].lower();head=t[:q['start']].lower()
   if lit=='one' and re.match(r'\s+another\b',tail):continue
   if lit=='one' and not re.match(r'\s+(?:percent|dollars?|hundred|thousand|million|billion|trillion)\b',tail):continue
   if lit=='first' and (re.match(r'\s+of all\b',tail) or re.search(r'\bat\s+$',head) or re.match(r'\s+time\b',tail) or re.match(r'\s+names?\b',tail) or (not head.strip() and re.match(r'\s*,',tail))):continue
   value=q['value'];parts=re.findall(r'[a-z]+',lit)
   # The review-only parser treats 'twenty one' as a year; here it means 21.
   ones={'one':1,'two':2,'three':3,'four':4,'five':5,'six':6,'seven':7,'eight':8,'nine':9}
   tens={'twenty':20,'thirty':30,'forty':40,'fifty':50,'sixty':60,'seventy':70,'eighty':80,'ninety':90}
   cardinal=False
   if len(parts)==2 and parts[0] in tens and parts[1] in ones:value=str(tens[parts[0]]+ones[parts[1]]);cardinal=True
   msg=sid+': numeric claim not mapped to exact ledger quantity: '+q['literal']
   if value is None:
    if q['type']=='AMBIGUOUS_WORD_REFERENCE':warnings.append(sid+': ambiguous word reference not machine-verified: '+q['literal']);continue
    fail(False,msg);continue
   if q['type'] in ('date','year','YEAR_WORD_CANDIDATE') and not cardinal:
    fail(value in exact_dates or value in declared_dates,msg)
   else:
    try:backed=Decimal(value) in exact_values or Decimal(value) in declared_values
    except InvalidOperation:backed=False
    fail(backed,msg)
  fail(s['logic'] in ('hook','but','therefore','payoff','rehook','context'),sid+': explicit causal/retention role required')
  offsets=s['visual_words'];fail(isinstance(offsets,list) and all(type(v)is int and 0<=v<n for v in offsets) and offsets==sorted(set(offsets)),sid+': visual-word markers must be ordered real words');warn(not isinstance(offsets,list) or bool(offsets),sid+': no visual-word marker')
  if isinstance(offsets,list) and all(type(v)is int for v in offsets):visual.extend(starts[sid]+v/138*60 for v in offsets)
 warn(sum(s['attribution'] or bool(re.search(r'\baccording to\b',s['text'],re.I)) for s in rows)<=2,'Maximum 2 spoken attributions')
 warn(rows[0]['kind']=='factual' and e.get('strongest_hook_claim_id') in rows[0]['claim_ids'],'Cold open must start with the declared strongest ledger-backed fact')
 promise=e.get('promise_sentence');warn(promise in starts and 20<=starts.get(promise,-1)<=30,'Payoff promise must start at estimated 20-30 seconds (138wpm assumption)')
 loops=e.get('loops');warn(isinstance(loops,list) and bool(loops),'Explicit open/close loop plan required')
 if isinstance(loops,list):
  for loop in loops:warn(isinstance(loop,dict) and loop.get('open') in ids and loop.get('close') in ids and ids.index(loop['open'])<ids.index(loop['close']),'Every open loop must close later in this draft')
 hooks=[starts[s['sentence_id']] for s in rows if s['logic'] in ('hook','rehook')]
 for a,b in zip(hooks,hooks[1:]):warn(60<=b-a<=90,'Estimated re-hook interval must be 60-90 seconds')
 warn(bool(hooks) and cursor-hooks[-1]<=90,'Re-hook needed before 90-second stretch')
 warn(any(s['logic']=='but' for s in rows) and any(s['logic']=='therefore' for s in rows),'Use causal but/therefore progression, not a chronology list')
 warn(rows[-1]['logic']=='payoff','Ending must be an explicit payoff, not a recap')
 spine=e.get('spine',{});warn(isinstance(spine,dict) and set(spine)=={'who_paid','who_profited','who_bore_cost'},'Who-paid / profited / bore-cost spine required')
 if isinstance(spine,dict):
  for k,v in spine.items():warn(isinstance(v,dict) and v.get('sentence_id') in ids and isinstance(v.get('limitation'),str) and bool(v['limitation'].strip()),'Spine needs sentence and evidence limitation: '+k)
 if visual:
  for a,b in zip([0]+visual,visual+[cursor]):warn(b-a<=5.01,'Visual-intent gap exceeds 5 seconds; use word markers, not scene code')
 explanation=0
 for row in rows:
  explanation=explanation+1 if row['kind']=='explanation' else 0
  if explanation==3:warnings.append(row['sentence_id']+': explanation-only stretch; owner must assess action/consequence/retention')
 meta=spec['speech_metadata'];fail(isinstance(meta,dict) and set(meta)=={'voice','style','delivery_notes'} and all(isinstance(meta.get(k),str) for k in ('voice','style','delivery_notes')),'Valid speech_metadata fields required')
 if isinstance(meta,dict):warn(meta.get('voice')=='Charon' and meta.get('style')=='Investigative, conversational','Preferred voice/style differ from channel defaults')
 return {'schema':'timeledger.retention-self-check.v1','status':'FAIL' if errors else 'MECHANICAL_PASS_REQUIRES_OWNER_REVIEW','errors':errors,'warnings':warnings,'average_words':average,'max_words':max(counts),'word_count':sum(counts),'estimated_seconds':cursor,'clock_basis':'138wpm planning assumption; NOT actual audio or timing','human_rubric':list(HUMAN),'truth_or_retention_quality':'NOT_PROVEN','sentence_claim_mapping':{s['sentence_id']:s['claim_ids'] for s in rows}}

def duration_preflight(script):
 import adaptive_duration as D
 try:
  d=D.validate(script);return {'status':'PASS','duration_plan_sha256':d['plan_sha256'],'authority':'Native parser/adaptive-duration consistency only; not owner approval or Text Lock receipt'}
 except (ValueError,OSError,KeyError,TypeError) as e:return {'status':'FAIL','error':str(e)}


def revision_delta(oldspec,newspec,oldpath,oldhash):
 old=decode(encode(oldspec));new=decode(encode(newspec));old.pop('revision',None);new.pop('revision',None);changes=[]
 try:
  ob=old['beats'];nb=new['beats']
  if len(ob)!=len(nb):return None
  for b1,b2 in zip(ob,nb):
   if len(b1['chunks'])!=len(b2['chunks']):return None
   for c1,c2 in zip(b1['chunks'],b2['chunks']):
    if len(c1)!=len(c2):return None
    for a,b in zip(c1,c2):
     before=clean(a['text']);after=clean(b['text'])
     if before!=after:changes.append({'sentence_id':a['sentence_id'],'before':before,'after':after})
     a['text']=b['text']='__review_text__'
  if old!=new or not 1<=len(changes)<=3:return None
  return {'old_review_file':oldpath,'old_review_sha256':oldhash,'changed_sentences':changes,'scope':'Only the shown sentence text changed; all other draft fields and the bound ledger are unchanged.'}
 except (KeyError,TypeError,ValueError):return None

def validate_delta(root,spec,delta,reviewer,seen=None):
 require(isinstance(delta,dict) and set(delta)=={'old_review_file','old_review_sha256','changed_sentences','scope'},'Invalid focused review scope')
 previous=safe(root,delta['old_review_file']);require(sha(previous.read_bytes())==delta['old_review_sha256'],'Previous review changed')
 old=receipt(root,previous,seen);oldspec=load(safe(root,old['bindings']['directory']+'/spec.json'))
 require(old['answer']['reviewer_id']==reviewer,'Focused review must be by same owner as prior review')
 actual=revision_delta(oldspec,spec,delta['old_review_file'],delta['old_review_sha256'])
 require(actual is not None and actual==delta,'Focused review diff or unchanged scope is stale');return old

def validate_packet(p,bindings,producer):
 require(isinstance(p,dict) and p.get('schema')=='timeledger.owner-stage-packet.v1' and p.get('stage')=='text' and p.get('producer_id')==producer and p.get('bindings')=={k:v for k,v in bindings.items() if k!='directory'} and isinstance(p.get('questions'),dict) and set(p['questions'])==set(HUMAN),'Owner packet bindings or questions changed')

def prepare_review_answer(root,message_file,reviewer_id,intent_ref,out):
 """Build answer only from a real owner message; never silently approve ambiguity."""
 c,folder,spec,raw,rows=current(root);packet=safe(root,folder+'/OWNER_REVIEW_PACKET.json');p=load(packet);validate_packet(p,c['front_draft'],spec['producer_id'])
 message=safe(root,message_file).read_text(encoding='utf-8').strip();require(message and len(message)<=8000,'Actual nonempty owner answer required')
 require(isinstance(reviewer_id,str) and reviewer_id.strip() and reviewer_id!=spec['producer_id'] and isinstance(intent_ref,str) and intent_ref.strip(),'Actual distinct owner and message reference required')
 if 'delta' in p:validate_delta(root,spec,p['delta'],reviewer_id)
 normalized=message.casefold().strip().rstrip('.!！。').strip()
 approved=normalized in {'approve','approved','تایید','تأیید','تایید میکنم','تأیید می‌کنم','تایید می‌کنم','تأیید میکنم'}
 result='PASS' if approved else 'FAIL'
 reason=('Owner approved the packet scope as a whole: ' if approved else 'Not approved; owner message requesting change or clarification: ')+message
 answer={'mode':'owner-attested','packet_sha256':sha(packet.read_bytes()),'reviewer_id':reviewer_id,'owner_message':message,'intent_ref':intent_ref,'answers':{k:{'result':result,'reason':reason} for k in HUMAN}}
 target=safe(root,out,False);data=encode(answer)
 if target.exists():require(target.read_bytes()==data,'Answer file conflict; use a new output path')
 else:atomic(target,data)
 return {'result':result,'answer_file':out,'packet_sha256':answer['packet_sha256'],'scope':'focused' if 'delta' in p else 'full','authority':'Owner global response, not independent per-question testimony; a non-approval stays FAIL.'}

def draft(root,spec_path):
 from front_safety import finish_stage
 c=project(root);spec=load(spec_path);raw,rows,changes=render(spec,c['run_key']);report=assess(root,c,spec,raw,rows);P=parser();folder='FRONT/draft-'+spec['revision'];target=Path(root)/folder
 # Adaptive duration is the existing single clock-planning producer/validator.
 import tempfile,adaptive_duration as D,script_locks as L
 with tempfile.TemporaryDirectory() as tmp:
  s=Path(tmp)/'script.md';s.write_bytes(raw);parsed=P.read_script(s);require(not parsed.errors,str(parsed.errors))
  plan={'schema':D.SCHEMA,'policy':D.POLICY,'script_content_sha256':L.content_sha(s),'spoken_sha256':P.spoken_fingerprint(parsed),'audience_promise':spec['editorial'].get('promise','Owner must judge the mapped payoff'),'causal_answer':spec['editorial'].get('causal_answer','Owner must judge causal sufficiency'),'evidence_boundary':'Exactly the bound ledger and declared source limitations','runtime_reason':'Story-driven runtime; no padding or forced clock','scope_split_decision':'One owner-reviewed causal spine','limitations':'Estimated text budget; no actual listening, facts or audience retention measured','position':'shorter' if report['estimated_seconds']<540 else 'longer' if report['estimated_seconds']>600 else 'reference','pacing':{'wpm_min':138,'wpm_max':138,'basis':'Planning assumption only','time_stretch':False,'padding':False},'sections':[{'beat_id':b['id'],'spoken_words':sum(P.count_words(ch['text']) for ch in b['chunks']),'question':b['purpose'],'new_understanding':'See mapped claims and causal roles in spec.json','loss_if_removed':'Owner must review necessity in the stage packet','nonoverlap_hold_seconds':0,'hold_purpose':''} for b in parsed.beats],'ending_seconds':0,'ending_purpose':'','editorial_checks':{'compression_loss':'Requires real owner review','redundancy_removed':'See retention report and owner rubric','visual_vs_spoken':'Word-anchored intent only; studio owns rendering'}}
  s.with_suffix('.duration-plan.json').write_bytes(encode(plan));native=duration_preflight(s)
 report['native_text_lock_preflight']=native
 if native['status']!='PASS':report['errors'].append('Native Text Lock duration preflight: '+native['error']);report['status']='FAIL'
 files={'script.md':raw,'spec.json':encode(spec),'RETENTION_REPORT.json':encode(report),'MECHANICAL_DIFF.json':encode({'changes':changes,'approval':'NONE','semantic_edit':False}),'script.duration-plan.json':encode(plan)}
 binding={'duration_plan_sha256':sha(encode(plan)),'script_sha256':sha(raw),'ledger_sha256':c['front_ledger']['sha256'],'spec_sha256':sha(encode(spec)),'report_sha256':sha(encode(report))}
 if not report['errors']:
  packet={'schema':'timeledger.owner-stage-packet.v1','stage':'text','bindings':binding,'producer_id':spec['producer_id'],'questions':{k:{'result':None,'reason':None} for k in HUMAN},'notes':'Judge real source/ledger/script content. No automatic PASS. Warnings require explicit review. Owner is independent of producer agent.'}
  previous=c.get('front_review',{})
  if previous.get('file'):
   try:
    oldpath=safe(root,previous['file']);old=receipt(root,oldpath);oldspec=load(safe(root,old['bindings']['directory']+'/spec.json'))
    if sha(oldpath.read_bytes())==previous.get('sha256'):
     delta=revision_delta(oldspec,spec,previous['file'],previous['sha256'])
     if delta:packet['delta']=delta;packet['notes']='Review ONLY the shown changed sentences against source and ledger; prior owner review remains bound. Global approval is not separately authenticated.'
   except (ValueError,KeyError,OSError,TypeError):pass
  files['OWNER_REVIEW_PACKET.json']=encode(packet)
 files['README.md']=('# Draft stage\n\n'+report['status']+'\n\nRead RETENTION_REPORT.json. '+('Fix mechanical errors before requesting owner review.' if report['errors'] else 'Send the single OWNER_REVIEW_PACKET.json plus script, ledger/source references and this report to the owner. Record a real answer, including FAIL.')+'\n').encode()
 action=publish_dir(target,files);c['title']=spec['title'];c['front_draft']={'directory':folder,**binding};atomic(Path(root)/'PROJECT.json',encode(c))
 return finish_stage(root,'draft',{'action':action,'report':report,'directory':folder,'owner_review_ready':not report['errors']})
def current(root):
 c=project(root);ref=c['front_draft'];folder=ref['directory'];spec=load(safe(root,folder+'/spec.json'));raw,rows,_=render(spec,c['run_key']);require(raw==safe(root,folder+'/script.md').read_bytes() and sha(raw)==ref['script_sha256'] and sha(encode(spec))==ref['spec_sha256'],'Draft identity changed')
 require(c['front_ledger']['sha256']==ref['ledger_sha256'],'Ledger changed after draft')
 require(c.get('title')==spec['title'] and c.get('language')=='en','Episode title/language differs from reviewed draft')
 require(sha(safe(root,folder+'/script.duration-plan.json').read_bytes())==ref['duration_plan_sha256'],'Draft adaptive-duration plan changed since owner packet')
 report=assess(root,c,spec,raw,rows);native=duration_preflight(safe(root,folder+'/script.md'));report['native_text_lock_preflight']=native;require(native['status']=='PASS','Native Text Lock preflight failed: '+str(native));require(not report['errors'],'Text gate failed: '+'; '.join(report['errors']));require(sha(encode(report))==ref['report_sha256'],'Retention report stale');return c,folder,spec,raw,rows

def record_review(root,answer_path):
 from front_safety import finish_stage
 c,folder,spec,raw,rows=current(root);packet=safe(root,folder+'/OWNER_REVIEW_PACKET.json');answer=load(answer_path)
 require(set(answer)=={'mode','packet_sha256','reviewer_id','owner_message','intent_ref','answers'} and answer['mode']=='owner-attested' and answer['packet_sha256']==sha(packet.read_bytes()),'Actual owner-attested answer bound to current packet required')
 require(answer['reviewer_id'] and answer['reviewer_id']!=spec['producer_id'] and answer['owner_message'].strip() and answer['intent_ref'].strip(),'Owner must be distinct from producer; actual message/reference required')
 require(isinstance(answer['answers'],dict) and set(answer['answers'])==set(HUMAN),'Complete bundled owner rubric required')
 for k,v in answer['answers'].items():require(set(v)=={'result','reason'} and v['result'] in ('PASS','FAIL') and isinstance(v['reason'],str) and v['reason'].strip(),'Real PASS/FAIL and reason for every review question')
 p=load(packet);validate_packet(p,c['front_draft'],spec['producer_id']);delta=p.get('delta')
 if delta:validate_delta(root,spec,delta,answer['reviewer_id'])
 result='PASS' if all(v['result']=='PASS' for v in answer['answers'].values()) else 'FAIL';doc={'schema':'timeledger.owner-stage-review.v1','result':result,'bindings':c['front_draft'],'producer_id':spec['producer_id'],'answer':answer,'authority':'owner attestation, not authenticated identity or automatic factual truth'}
 if delta:doc['delta']=delta
 name='FRONT/reviews/'+sha(encode(doc));publish_dir(Path(root)/name,{'review.json':encode(doc)});c['front_review']={'file':name+'/review.json','sha256':sha(encode(doc))};atomic(Path(root)/'PROJECT.json',encode(c));return finish_stage(root,'review',{'result':result,'receipt':c['front_review']})
def semantic(d):
 d=decode(encode(d));d.pop('revision')
 for b in d['beats']:
  for chunk in b['chunks']:
   for sentence in chunk:sentence['text']=clean(sentence['text'])
 return d

def receipt(root,path,seen=None):
 path=Path(path).absolute();require(path.is_relative_to(Path(root).absolute()),'Review must be project-local');path=safe(root,path.relative_to(Path(root).absolute()).as_posix());raw=path.read_bytes();digest=sha(raw)
 require(path.parent.name==digest and path.name=='review.json' and path.parent.parent==Path(root).absolute()/'FRONT/reviews','Review must be an immutable recorded content-addressed receipt')
 seen=set() if seen is None else seen;require(digest not in seen,'Review carry cycle');seen.add(digest);d=load(path);ref=d['bindings'];spec=load(safe(root,ref['directory']+'/spec.json'));script,_,_=render(spec,project(root)['run_key'])
 require(d.get('schema')=='timeledger.owner-stage-review.v1' and d.get('result')=='PASS' and sha(script)==ref['script_sha256'] and sha(safe(root,ref['directory']+'/script.md').read_bytes())==ref['script_sha256'] and sha(encode(spec))==ref['spec_sha256'] and sha(safe(root,ref['directory']+'/RETENTION_REPORT.json').read_bytes())==ref['report_sha256'],'Reviewed artifact changed or review failed')
 require(ref['ledger_sha256']==project(root)['front_ledger']['sha256'],'Review ledger changed')
 require(sha(safe(root,ref['directory']+'/script.duration-plan.json').read_bytes())==ref['duration_plan_sha256'],'Reviewed adaptive-duration plan changed')
 if 'carry' in d:
  previous=safe(root,d['carry']['old_review_file']);old=receipt(root,previous,seen);oldspec=load(safe(root,old['bindings']['directory']+'/spec.json'))
  require(sha(previous.read_bytes())==d['carry']['old_review_sha256'] and semantic(oldspec)==semantic(spec) and d['answer']==old['answer'] and d['producer_id']==old['producer_id'],'Invalid mechanical carry provenance')
 else:
  packet=safe(root,ref['directory']+'/OWNER_REVIEW_PACKET.json');a=d['answer'];require(set(a)=={'mode','packet_sha256','reviewer_id','owner_message','intent_ref','answers'} and a['mode']=='owner-attested' and a['packet_sha256']==sha(packet.read_bytes()) and a['reviewer_id'] and a['reviewer_id']!=spec['producer_id'] and d['producer_id']==spec['producer_id'] and a['owner_message'].strip() and a['intent_ref'].strip(),'Actual current owner answer required')
  require(set(a['answers'])==set(HUMAN) and all(set(v)=={'result','reason'} and v['result']=='PASS' and isinstance(v['reason'],str) and v['reason'].strip() for v in a['answers'].values()),'Complete real owner PASS required')
  packet_data=load(packet);validate_packet(packet_data,ref,spec['producer_id']);delta=packet_data.get('delta');require(d.get('delta')==delta,'Focused packet/review scope mismatch')
  if delta:validate_delta(root,spec,delta,a['reviewer_id'],seen)
 return d

def verify_review(root,c):
 ref=c.get('front_review',{});p=safe(root,ref.get('file'));require(sha(p.read_bytes())==ref['sha256'],'Owner review changed');d=receipt(root,p);require(d['bindings']==c['front_draft'],'Owner review failed/stale');return d

def require_lock(script):
 """Called by native Text Lock for ACTIVE front projects only, on reads and writes."""
 script=Path(script).resolve()
 for root in script.parents:
  if not (root/'PROJECT.json').is_file():continue
  c=load(root/'PROJECT.json')
  if c.get('front_policy')!=POLICY:return None
  from front_research import require_research
  require_research(root)
  c,folder,_,raw,_=current(root);require(script==safe(root,folder+'/script.md'),'Only current registered draft may lock');verify_review(root,c);return c
 return None

def projection(root,c,rows):
 """Lossless CSV projection for frozen v1: actual draft claim mappings are retained.
 V1 can standardize only a uniquely located sentence; multiple mappings remain
 explicit JSON in original_fields plus the exporter's ordinary shot_ids gap.
 """
 source=csv_io.dict_reader(io.StringIO(safe(root,c['front_ledger']['csv']).read_text()));fields=list(source.fieldnames)+['narration_sentence_id','narration_sentence','narration_mappings_json'];buf=io.StringIO();w=csv_io.write_csv(buf,fields)
 for q in source:
  mapped=[{'sentence_id':r['sentence_id'],'shot_id':r['shot_id'],'text':r['text']} for r in rows if q['claim_id'] in r['claim_ids']];q.update(narration_sentence_id=';'.join(r['sentence_id'] for r in mapped),narration_sentence='\n'.join(r['text'] for r in mapped),narration_mappings_json=json.dumps(mapped,ensure_ascii=False,sort_keys=True));w.writerow(q)
 return buf.getvalue().encode()

def verify_projection(root):
 c,folder,spec,raw,rows=current(root);ref=c['front_handoff_ledger'];expected=projection(root,c,rows);actual=safe(root,ref['file']).read_bytes();require(actual==expected and sha(actual)==ref['sha256'],'Handoff ledger projection differs from reviewed sentence/claim mappings');return ref

def lock(root):
 from front_safety import finish_stage
 import adaptive_duration as D,script_locks as L
 from front_research import require_research
 require_research(root)
 c,folder,spec,raw,rows=current(root);review=verify_review(root,c);script=safe(root,folder+'/script.md');P=parser();parsed=P.read_script(script);duration=D.validate(script);spoken=P.spoken_fingerprint(parsed)
 meta={'run_key':c['run_key'],'title':spec['title'],'fps':30}
 metap=Path(root)/c['host']/'src/data/meta.json'
 if metap.exists():require(metap.read_bytes()==encode(meta),'Host data metadata conflict; no scene/runtime scaffolding is installed')
 spans=short_spans(root,script)
 spansp=Path(root)/'AUDIO_HANDOFF/spans.json'
 if spansp.exists():require(spansp.read_bytes()==encode(spans),'Existing locked spans conflict')
 audit={'scope':'checkpoint-B-text-audit','result':'PASS','producer_id':spec['producer_id'],'reviewer_id':review['answer']['reviewer_id'],'limitations':'Owner-attested bundled text review; actual evidence limitations in claims.json; not authenticated identity','publication_authorized':False,'spoken_sha256':spoken,'script_content_sha256':L.content_sha(script),'duration_plan_sha256':duration['plan_sha256'],'owner_stage_review':c['front_review']}
 p=script.with_suffix('.audit.json');expected=encode(audit)
 if p.exists():require(p.read_bytes()==expected,'Existing audit conflict')
 else:atomic(p,expected)
 state=L.text_lock(script,spoken,audit=p.name)
 projected=projection(root,c,rows);projection_dir='FRONT/handoff-ledger-'+sha(projected);publish_dir(Path(root)/projection_dir,{'claims.csv':projected});c['front_handoff_ledger']={'file':projection_dir+'/claims.csv','sha256':sha(projected)}
 atomic(metap,encode(meta));atomic(spansp,encode(spans))
 c['authoritative']={'script':{'file':folder+'/script.md','sha256':sha(raw)}};c['inputs']=sorted(set(c.get('inputs',[])+[folder+'/script.md',folder+'/script.duration-plan.json',c['front_ledger']['file'],c['front_ledger']['csv']]));atomic(Path(root)/'PROJECT.json',encode(c))
 return finish_stage(root,'text-lock',{'state':state,'spans':len(spans['spans']),'script':c['authoritative']['script']})

def short_spans(root,script):
 """One reviewed sentence per span and canonical shot."""
 c,folder,spec,raw,sentences=current(root)
 require(Path(script).resolve()==safe(root,folder+'/script.md').resolve(),'Only current locked draft may supply spans')
 P=parser();parsed=P.read_script(script)
 require(not parsed.errors and parsed.chunks,'Locked script cannot be parsed')
 counters={};spans=[]
 for row in sentences:
  require(len(P.sentences(row['text'])) == 1,'Each span record must contain exactly one sentence: '+row['sentence_id'])
  b=row['beat'];counters[b]=counters.get(b,0)+1
  spans.append({'shot_id':f'B{b}_C{counters[b]}','narration':P.spoken_stream(row['text'])})
 expected=' '.join(P.spoken_stream(ch['text']) for _,_,ch in parsed.chunks)
 actual=' '.join(s['narration'] for s in spans)
 require(actual==expected,'Sentence spans differ from locked narration')
 return {'spans':spans}

def owner_export(root,host,script,lock_state):
 from audioflow.owner_audio import _chunks
 from workflow_state import transition
 c=project(root);require_lock(script);P,rows=_chunks(script);text='\n\n'.join(clean(t) for _,t in rows)+'\n'
 metadata=load(safe(root,c['front_draft']['directory']+'/spec.json'))['speech_metadata']
 from front_audio import synthesis_ceiling
 parts=tts_parts(rows,max_requests=synthesis_ceiling(root))
 short=short_spans(root,script);sentence_rows=[(r['shot_id'],r['narration']) for r in short['spans']]
 files={'NARRATION_SCRIPT.txt':text.encode(),'NARRATION_SHOTS.json':encode({'shots':[{'shot_id':sid,'text':t} for sid,t in sentence_rows]}),'spans.json':encode(short),'speech_metadata.json':encode(metadata),'VOICE_DIRECTION.txt':('Voice: '+metadata['voice']+'\nStyle: '+metadata['style']+'\n').encode(),'TTS_REQUEST_PLAN.json':encode(parts)}
 hand=Path(root)/'AUDIO_HANDOFF'
 files['WEB_APP/spans.json']=encode(short)
 # Sentence spans are the canonical shot identities for this front workflow.
 for n,raw in files.items():
  p=hand/n
  if p.exists():require(p.read_bytes()==raw,'Narration export conflict: '+n)
 for n,raw in files.items():atomic(hand/n,raw)
 rec={'schema':'ledger.narration-export.v1','converter':'verbatim-en@1','text_lock':lock_state,'script_file':str(Path(script).relative_to(root)),'script_sha256':sha(Path(script).read_bytes()),'narration_sha256':sha(files['NARRATION_SCRIPT.txt']),'shots_sha256':sha(files['NARRATION_SHOTS.json']),'voice_direction_sha256':sha(files['VOICE_DIRECTION.txt']),'aliases_sha256':sha(encode({})),'shots':[{'shot_id':sid,'narration':t} for sid,t in sentence_rows],'readings':[],'binding':'Reviewed wording retained verbatim; delivery metadata separate; no ASR/timing edits'}
 atomic(hand/'NARRATION_EXPORT.json',encode(rec));transition(root,'WAITING_OWNER_AUDIO','audio owner-export',['AUDIO_HANDOFF/NARRATION_EXPORT.json','AUDIO_HANDOFF/NARRATION_SCRIPT.txt','AUDIO_HANDOFF/VOICE_DIRECTION.txt']);return {'status':'PASS','line':'EXPORT PASS: reviewed wording preserved; '+str(parts['requests'])+' planned part(s) under the project synthesis ceiling. Owner supplies audio.'}
def tts_parts(rows,max_chars=16000,max_requests=2):
 texts=[t for _,t in rows];joined='\n\n'.join(texts)+'\n'
 # Two-part narration from E20 (owner 2026-12-12): split at
 # the row (section/breath) boundary nearest the middle.
 if max_requests>=2 and len(texts)>=2 and (len(joined)>6000 or len(joined)>max_chars):
  half=len(joined)/2;acc=0;cut=1;best=None
  for i,t in enumerate(texts[:-1],1):
   acc+=len(t)+2
   if best is None or abs(acc-half)<best:best=abs(acc-half);cut=i
  parts=['\n\n'.join(texts[:cut])+'\n','\n\n'.join(texts[cut:])+'\n']
  if all(len(x)<=max_chars for x in parts):
   return {'requests':2,'parts':parts,'boundary_before':rows[cut][0],'basis':'Two-part narration (owner 2026-12-12), split at the section boundary nearest the middle; no calls/retries executed'}
 if len(joined)<=max_chars:return {'requests':1,'parts':[joined],'basis':'Kit planning char cap, not a provider maximum; no calls/retries executed'}
 require(False,'The locked narration is '+str(len(joined))+' characters and a two-part split still exceeds the '+str(max_chars)+'-character per-request cap — shorten it or take the over-length case to the owner as a decision')
def mechanical_carry(root,old_review):
 from front_safety import finish_stage
 c,folder,spec,raw,rows=current(root);old=receipt(root,old_review);oldfolder=old['bindings']['directory'];oldspec=load(safe(root,oldfolder+'/spec.json'));oldraw,oldrows,_=render(oldspec,c['run_key'])
 require(old['bindings']['ledger_sha256']==c['front_ledger']['sha256'] and semantic(oldspec)==semantic(spec),'Not a mechanical-only revision; new owner review required')
 require(sha(safe(root,oldfolder+'/script.md').read_bytes())==old['bindings']['script_sha256'],'Previous reviewed script changed')
 doc={**old,'bindings':c['front_draft'],'carry':{'old_review_file':Path(old_review).absolute().relative_to(Path(root).absolute()).as_posix(),'old_review_sha256':sha(Path(old_review).read_bytes()),'old_script_sha256':sha(oldraw),'new_script_sha256':sha(raw),'classification':'Only quotes/tags/whitespace or revision metadata; all claim mappings, ledger, editorial and speech metadata identical'}}
 name='FRONT/reviews/'+sha(encode(doc));publish_dir(Path(root)/name,{'review.json':encode(doc)});c['front_review']={'file':name+'/review.json','sha256':sha(encode(doc))};atomic(Path(root)/'PROJECT.json',encode(c));return finish_stage(root,'review',{'result':'CARRIED_WITH_DIFF','diff':doc['carry']})
