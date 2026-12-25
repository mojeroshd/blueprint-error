"""Synthetic front-only tests. No real owner PASS, research request, TTS or render.
Real Kreuger sources are read-only in the legacy review tests.
"""
from pathlib import Path
import copy,json,os,sys,tempfile,unittest,zipfile,sqlite3,subprocess,contextlib
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests'),str(ROOT/'SYSTEM/scripts/python')]
from SYSTEM.tests.regression_fixtures import test_state
test_state()
import front_common as C,front_cli as CLI,front_quantities as Q,front_text as T,front_safety as S,front_research as R

def claim():
 return {'claim_id':'C1','text':'The authority collected 50 payments.','source':{'refs':['S1'],'urls':['https://example.org/source'],'locator':'page 1; exact quote: The authority collected 50 payments.'},'limitations':'Synthetic only, not evidence of a real payment.','evidence_status':'SUPPORTED','quantities':[{'type':'count','value':'50','unit':'payments','currency':None,'date':None,'semantic_limitation':'Only the explicitly recorded sample; no population inference.','source_literal':'50'}]}
def draft_spec():
 text='The authority collected public payments through its documented office while local households bore costs.'
 rows=[{'sentence_id':'S'+str(i+1),'text':text,'kind':'factual','claim_ids':['C1'],'logic':{0:'hook',1:'but',2:'therefore',11:'rehook',13:'payoff'}.get(i,'context'),'visual_words':[0,7],'attribution':False} for i in range(14)]
 return {'revision':'r1','title':'Synthetic payment mechanism','producer_id':'TEST_PRODUCER','beats':[{'title':'The payment path','chunks':[rows[:7]]},{'title':'The cost','chunks':[rows[7:]]}],'editorial':{'strongest_hook_claim_id':'C1','promise_sentence':'S5','loops':[{'open':'S1','close':'S14'}],'spine':{k:{'sentence_id':'S1','limitation':'Synthetic only'} for k in ('who_paid','who_profited','who_bore_cost')}},'speech_metadata':{'voice':'Charon','style':'Investigative, conversational','delivery_notes':'TEST ONLY; no TTS call.'}}
class FrontM2(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.base=Path(self.tmp.name);self.root=self.base/'project';self.env=patch.dict(os.environ,{'LEDGER_CHANNEL_DIR':str(self.base/'channel'),'LEDGER_FRONT_CHECKPOINT_DIR':str(self.base/'checkpoints'),'LEDGER_FRONT_FAILURE_LOG':str(self.base/'failures.jsonl')});self.env.start();self.addCleanup(self.env.stop);CLI.init(self.root,'road-funding',1,front_gate_model=None)  # Pre-v3.1 compatibility fixture (sealed E1 floor: catalogue identity and packaging-before-research bind from E2).
  # v2.12 item 2 (acceptance fixtures): since the 2026-11-22
  # fail-closed stage gate (audit finding 2), a record-less
  # project must declare itself through the gate's own legacy
  # path — a legacy-no-record.json marker naming the episode
  # and the reason no record exists. This fixture is exactly
  # that case: a synthetic front project with no episode-state
  # record by design.
  (self.root/'legacy-no-record.json').write_text(json.dumps({'episode':'road-funding','reason':'Synthetic front-route test fixture; no episode-state record exists by design.'}))
  # The same declaration at the fixture base: checkpoint
  # restores and their verification sandboxes live beside
  # the project (under this base), within the gate's
  # ancestor walk of the project itself.
  (self.base/'legacy-no-record.json').write_text(json.dumps({'episode':'road-funding','reason':'Synthetic front-route test fixture; no episode-state record exists by design.'}))
 def file(self,name,data):
  p=self.base/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(C.encode(data));return p
 def ledger(self,c=None):return Q.create_ledger(self.root,self.file('claims.json',{'schema':'timeledger.claim-ledger.v2','claims':[c or claim()]}))
 def draft(self,spec=None):self.ledger();return T.draft(self.root,self.file('draft.json',spec or draft_spec()))
 def answer(self,result='PASS'):
  c=C.project(self.root);p=self.root/c['front_draft']['directory']/'OWNER_REVIEW_PACKET.json';return self.file('answer.json',{'mode':'owner-attested','packet_sha256':C.sha(p.read_bytes()),'reviewer_id':'TEST_OWNER','owner_message':'TEST ONLY synthetic answer, not a production review.','intent_ref':'TEST-ONLY:synthetic','answers':{k:{'result':result,'reason':'TEST ONLY fixture.'} for k in T.HUMAN}})
 def reviewed(self):self.draft();T.record_review(self.root,self.answer())
 def inventory(self):return {str(p.relative_to(self.root)):C.sha(p.read_bytes()) for p in self.root.rglob('*') if p.is_file()}
 def test_legacy_comment_packets_print_accepted_approval(self):
  import front_comments as CC
  cfg=self.research_config();CLI.dispatch(CLI.parser().parse_args(['research','plan',str(self.root),'--config',str(cfg)]))
  for count in (1,2,50):
   packet=CLI.dispatch(CLI.parser().parse_args(['comments','plan',str(self.root),'--config',str(cfg),'--video-id','abcdefghijk','--max-requests',str(count)]))
   self.assertTrue(CC.accepts_legacy_approval(packet['accepted_sentence'],packet['consent_sha256'],count))
   self.assertFalse(CC.accepts_legacy_approval('I approve plan '+packet['consent_sha256'],packet['consent_sha256'],count))
   self.assertTrue(CC.accepts_legacy_approval(packet['accepted_sentence']+' please',packet['consent_sha256'],count))
   self.assertFalse(CC.accepts_legacy_approval(packet['accepted_sentence']+' no',packet['consent_sha256'],count))
  digest='a'*64
  with patch.object(CC,'manifest',return_value={'manifest_sha256':digest}):
   manifest=CLI.dispatch(CLI.parser().parse_args(['comments','manifest',str(self.root),'--plans-index','unused','--total-requests','1']))
  self.assertTrue(CC.accepts_legacy_approval(manifest['accepted_sentence'],digest,None))
  self.assertFalse(CC.accepts_legacy_approval('I deny '+digest,digest,None))
 def test_legacy_research_packet_prints_exact_plan_consent(self):
  cfg=self.research_config();args=CLI.parser().parse_args(['research','plan',str(self.root),'--config',str(cfg)])
  packet=CLI.dispatch(args);digest=C.sha((self.root/'FRONT/RESEARCH_PLAN.json').read_bytes())
  self.assertEqual(packet['accepted_sentence'],'تأیید طرح '+digest)
  S.consent(self.root,packet['accepted_sentence']+' please','TEST-ONLY:variant',0)
  with self.assertRaisesRegex(ValueError,'Actual owner approval'):S.require_legacy_plan(self.root,digest)
  S.consent(self.root,packet['accepted_sentence'],'TEST-ONLY:exact',0)
  S.require_legacy_plan(self.root,digest)
 def test_init_only_identity_empty_project(self):
  c=C.project(self.root);self.assertTrue(c['run_key'].endswith('-road-funding-e1'));before=self.inventory()
  with self.assertRaises(ValueError):CLI.init(self.root,'changed',2)
  self.assertEqual(before,self.inventory());self.assertNotIn('render_policy',c)
 def test_json_duplicate_overflow_nonfinite(self):
  for raw in [b'{"a":1,"a":2}',b'{"x":1e999}',b'{"x":NaN}']:
   with self.subTest(raw=raw),self.assertRaises(ValueError):C.decode(raw)
 def test_quantity_create_and_csv_projection(self):
  r=self.ledger();c=C.project(self.root);self.assertEqual(T.ledger(self.root,c)['claims'][0]['quantities'][0]['value'],'50');self.assertIn('quantities_v2_json',(self.root/c['front_ledger']['csv']).read_text());self.assertTrue(Path(r['checkpoint']['zip']).is_file())
 def test_quantities_missing_rejected_before_write(self):
  c=claim();del c['quantities'];before=self.inventory()
  with self.assertRaises(ValueError):self.ledger(c)
  self.assertEqual(before,self.inventory())
 def test_supported_claim_without_source_refs_rejected_at_ledger_creation(self):
  c=claim();c['source']['refs']=[];before=self.inventory()
  with self.assertRaisesRegex(ValueError,'SUPPORTED claim requires source refs: C1'):self.ledger(c)
  self.assertEqual(before,self.inventory())
 def test_supported_claim_requires_nonempty_exact_quote_before_write(self):
  for locator in ('page 1','page 1 “quoted”','page 1 exact quote:','page 1 exact quote:   ','page 1 Exact quote: synthetic'):
   with self.subTest(locator=locator):
    c=claim();c['source']['locator']=locator;before=self.inventory()
    with self.assertRaisesRegex(ValueError,'SUPPORTED claim requires nonempty exact quote: C1'):self.ledger(c)
    self.assertEqual(before,self.inventory())
 def test_cli_ledger_refuses_missing_exact_quote_before_write(self):
  c=claim();c['source']['locator']='page 1';spec=self.file('claims.json',{'schema':'timeledger.claim-ledger.v2','claims':[c]});before=self.inventory()
  args=CLI.parser().parse_args(['ledger','create',str(self.root),'--spec',str(spec)])
  with self.assertRaisesRegex(ValueError,'SUPPORTED claim requires nonempty exact quote: C1'):CLI.dispatch(args)
  self.assertEqual(before,self.inventory())
 def test_supported_batch_quote_rejection_is_atomic(self):
  a=claim();a['source']['locator']='page 1; exact quote: Synthetic quote.';b=copy.deepcopy(a);b['claim_id']='C2';b['source']['locator']='page 2';spec=self.file('claims.json',{'schema':'timeledger.claim-ledger.v2','claims':[a,b]});before=self.inventory()
  with self.assertRaisesRegex(ValueError,'SUPPORTED claim requires nonempty exact quote: C2'):Q.create_ledger(self.root,spec)
  self.assertEqual(before,self.inventory())
 def test_supported_quote_marker_projects_verbatim(self):
  from handoff_v31_evidence import MARKER,project
  locator='page 1; exact quote: A synthetic quote.';c=claim();c['source']['locator']=locator;self.ledger(c)
  saved=T.ledger(self.root,C.project(self.root))['claims'][0];self.assertEqual(saved['source']['locator'],locator);self.assertEqual(MARKER,'exact quote: ')
  saved['original_fields']={'source_locator':locator};saved['shot_ids']=['S1'];rows,gaps=project({'claims':[saved]},['S1'])
  self.assertEqual(rows[0]['quote'],'A synthetic quote.');self.assertEqual(gaps,[])
 def test_other_evidence_statuses_do_not_require_quote(self):
  for status in ('UNVERIFIED','CONTRADICTED'):
   with self.subTest(status=status):
    c=claim();c['evidence_status']=status;c['source']['locator']='page 1';self.ledger(c)
    self.assertEqual(T.ledger(self.root,C.project(self.root))['claims'][0]['evidence_status'],status)
 def test_cli_draft_cannot_reach_review_without_eligible_bound_research(self):
  self.ledger();spec=self.file('draft.json',draft_spec());args=CLI.parser().parse_args(['draft',str(self.root),'--spec',str(spec)])
  with self.assertRaisesRegex(ValueError,'Bind a verified EpisodePack with eligible claim sources before draft/review'):CLI.dispatch(args)
  self.assertFalse((self.root/'FRONT/draft-r1/OWNER_REVIEW_PACKET.json').exists())
 def test_ineligible_fixture_pack_cannot_open_cli_review(self):
  from test_research_bridge import fixture
  f=fixture();f['record']['sources'][0]['kind']='viewer';f['claims'][0].update(source_urls='https://example.org/synthetic',source_locator='Synthetic page 1; exact quote: Synthetic source excerpt.')
  pack=self.base/'ineligible.zip';self.current_pack(f,pack);old=f['claims'][0]
  c={'claim_id':'C1','text':old['claim'],'source':{'refs':['S1'],'urls':['https://example.org/synthetic'],'locator':'Synthetic page 1; exact quote: Synthetic source excerpt.'},'limitations':old['limitations'],'evidence_status':'SUPPORTED','quantities':[]};self.ledger(c)
  with self.assertRaisesRegex(ValueError,'Supported claim requires accessed non-competitor/non-viewer evidence'):R.bind(self.root,pack)
  spec=self.file('draft.json',draft_spec());args=CLI.parser().parse_args(['draft',str(self.root),'--spec',str(spec)])
  with self.assertRaisesRegex(ValueError,'Bind a verified EpisodePack with eligible claim sources before draft/review'):CLI.dispatch(args)
  self.assertFalse((self.root/'FRONT/draft-r1/OWNER_REVIEW_PACKET.json').exists())
 def source_rebind_fixture(self,change_text=False):
  from test_research_bridge import fixture
  f=fixture();f['claims'][0].update(source_urls='https://example.org/synthetic',source_locator='Synthetic page 1; exact quote: Synthetic source excerpt.');old=f['claims'][0]
  c={'claim_id':'C1','text':old['claim'],'source':{'refs':['S1'],'urls':['https://example.org/synthetic'],'locator':'Synthetic page 1; exact quote: Synthetic source excerpt.'},'limitations':old['limitations'],'evidence_status':'SUPPORTED','quantities':[]}
  f2=copy.deepcopy(f);self.ledger(c);pack=self.base/'old.zip';self.current_pack(f,pack);R.bind(self.root,pack);spec=self.file('draft.json',draft_spec());T.draft(self.root,spec);T.record_review(self.root,self.answer());f=f2
  oldstate=C.project(self.root);oldledger=oldstate['front_ledger']['file'];oldfolder=oldstate['front_draft']['directory'];oldfiles={str(p.relative_to(self.root)):p.read_bytes() for p in (self.root/oldfolder).rglob('*') if p.is_file()};oldreview=(self.root/oldstate['front_review']['file']).read_bytes()
  c['source']['refs']=['S2'];f['record']['sources'][0]['id']='S2';f['claims'][0]['source_refs']='S2'
  if change_text:c['text']+=' changed';f['claims'][0]['claim']=c['text']
  self.ledger(c);pack=self.base/'new.zip';self.current_pack(f,pack);R.bind(self.root,pack)
  args=CLI.parser().parse_args(['draft',str(self.root),'--spec',str(spec),'--source-rebind-from',oldledger]);return args,oldstate,oldfiles,oldreview
 def test_source_rebind_preserves_script_and_old_review_without_carry(self):
  args,oldstate,oldfiles,oldreview=self.source_rebind_fixture();r=CLI.dispatch(args);self.assertTrue(r['owner_review_ready']);now=C.project(self.root);self.assertNotEqual(now['front_draft']['directory'],oldstate['front_draft']['directory']);self.assertEqual(now['front_draft']['script_sha256'],oldstate['front_draft']['script_sha256']);self.assertEqual(now['front_draft']['spec_sha256'],oldstate['front_draft']['spec_sha256']);self.assertEqual(now['front_draft']['ledger_sha256'],now['front_ledger']['sha256'])
  for name,raw in oldfiles.items():self.assertEqual((self.root/name).read_bytes(),raw)
  self.assertEqual((self.root/oldstate['front_review']['file']).read_bytes(),oldreview);packet=C.load(self.root/now['front_draft']['directory']/'OWNER_REVIEW_PACKET.json');self.assertNotIn('delta',packet);self.assertTrue(all(q['result'] is None for q in packet['questions'].values()))
  with self.assertRaises(ValueError):T.verify_review(self.root,now)
  T.current(self.root)
 def test_source_rebind_requires_bound_research(self):
  args,oldstate,oldfiles,oldreview=self.source_rebind_fixture();c=C.project(self.root);c.pop('front_research');C.atomic(self.root/'PROJECT.json',C.encode(c))
  with self.assertRaisesRegex(ValueError,'Bind a verified EpisodePack'):CLI.dispatch(args)
  self.assertEqual(C.project(self.root)['front_draft'],oldstate['front_draft'])
 def test_source_rebind_rejects_tampered_original_script(self):
  args,oldstate,oldfiles,oldreview=self.source_rebind_fixture();p=self.root/oldstate['front_draft']['directory']/'script.md';p.write_bytes(p.read_bytes()+b' ')
  with self.assertRaisesRegex(ValueError,'Draft script changed'):CLI.dispatch(args)
  self.assertEqual(C.project(self.root)['front_draft'],oldstate['front_draft'])
 def test_source_rebind_requires_new_full_review(self):
  args,oldstate,oldfiles,oldreview=self.source_rebind_fixture();CLI.dispatch(args);answer=self.answer();reviewargs=CLI.parser().parse_args(['review',str(self.root),'--answer',str(answer)]);result=CLI.dispatch(reviewargs)
  self.assertEqual(result['result'],'PASS');new=C.project(self.root);self.assertNotEqual(new['front_review']['sha256'],oldstate['front_review']['sha256']);self.assertEqual(T.verify_review(self.root,new)['bindings']['ledger_sha256'],new['front_ledger']['sha256'])
 def test_source_rebind_rejects_non_source_claim_changes(self):
  args,oldstate,oldfiles,oldreview=self.source_rebind_fixture(change_text=True)
  with self.assertRaisesRegex(ValueError,'Only claim source fields may change'):CLI.dispatch(args)
  self.assertEqual(C.project(self.root)['front_draft'],oldstate['front_draft'])
 def test_unmapped_numeric_claim_rejected(self):
  c=claim();c['quantities']=[]
  with self.assertRaisesRegex(ValueError,'Unmapped'):self.ledger(c)
 def test_exact_value_not_float_or_false_value(self):
  for value in [50,'51','5e1']:
   c=claim();c['quantities'][0]['value']=value
   with self.subTest(value=value),self.assertRaises(ValueError):self.ledger(c)
 def test_quantity_semantic_limitation_required(self):
  c=claim();c['quantities'][0]['semantic_limitation']=''
  with self.assertRaises(ValueError):self.ledger(c)
 def test_quantity_source_and_limitations_required(self):
  for key in ['source','limitations']:
   c=claim();c[key]={} if key=='source' else ''
   with self.subTest(key=key),self.assertRaises(ValueError):self.ledger(c)
 def test_nonquantitative_explicit_empty_list(self):
  c=claim();c['text']='The authority collected public payments.';c['quantities']=[];self.ledger(c)
 def test_currency_must_match_explicit_literal(self):
  c=claim();c['text']='It cost US$50.';q=c['quantities'][0];q.update(type='amount',source_literal='US$50',currency='EUR')
  with self.assertRaises(ValueError):self.ledger(c)
 def test_bare_dollar_does_not_invent_currency(self):self.assertIsNone(Q.candidates('$50')[0]['currency'])
 def test_iso_date_precision_validated(self):
  c=claim();c['text']='It happened in 1929-10.';c['quantities'][0].update(type='date',source_literal='1929-10',value='1929-10',date='1929-10',unit=None);self.ledger(c)
 def test_invalid_iso_date_rejected(self):
  c=claim();c['text']='It happened in 1929-19.';c['quantities'][0].update(type='date',source_literal='1929-19',value='1929-19',date='1929-19',unit=None)
  with self.assertRaises(ValueError):self.ledger(c)
 def month_date_report(self,text):
  c=claim();c['text']='The peak was 1929-08.';c['quantities'][0].update(type='date',source_literal='1929-08',value='1929-08',date='1929-08',unit=None)
  self.ledger(c);s=draft_spec();s['beats'][0]['chunks'][0][0]['text']='The peak was '+text+'.';s['beats'][0]['chunks'][0][0]['visual_words']=[0]
  config=C.project(self.root);raw,rows,_=T.render(s,config['run_key']);return T.assess(self.root,config,s,raw,rows)
 def test_month_name_matches_month_precision(self):
  for text in ('August 1929','August 1929 (1929Q3)','1929-08'):
   with self.subTest(text=text):
    report=self.month_date_report(text);self.assertFalse(report['errors'],report['errors'])
 def test_month_mapping_rejects_lost_or_wrong_precision(self):
  for text in ('1929','September 1929','August 1930','August 1929 (1929Q4)','August 1929 (1930Q3)'):
   with self.subTest(text=text):
    report=self.month_date_report(text);self.assertTrue(any('numeric claim not mapped' in e for e in report['errors']),report)
 def test_month_name_source_literal_extraction(self):
  for text in ('August 1929','August 1929 (1929Q3)'):
   with self.subTest(text=text):
    rows=Q.candidates(text);self.assertEqual([(r['literal'],r['value'],r['type'],r['date']) for r in rows],[(text,'1929-08','date','1929-08')])
 def test_month_source_literal_quarter_conflict_rejected(self):
  c=claim();c['text']='The peak was August 1929 (1929Q4).';c['quantities'][0].update(type='date',source_literal='August 1929 (1929Q4)',value='1929-08',date='1929-08',unit=None)
  with self.assertRaises(ValueError):self.ledger(c)
 def test_percentage_unit_required(self):
  c=claim();c['text']='It reached 50%.';c['quantities'][0].update(type='percentage',source_literal='50%',unit='dollars')
  with self.assertRaises(ValueError):self.ledger(c)
 def test_year_and_ordinal_review_only(self):
  a=Q.candidates('nineteen eighty-two, twenty-sixth',True);self.assertEqual([q['value'] for q in a],['1982','26'])
 def test_draft_report_packet_and_checkpoint(self):
  r=self.draft();self.assertTrue(r['owner_review_ready']);self.assertEqual(r['report']['average_words'],14);self.assertTrue((self.root/r['directory']/'OWNER_REVIEW_PACKET.json').is_file());self.assertTrue(Path(r['checkpoint']['zip']).exists())
 def test_digits_gate_before_owner_review(self):
  s=draft_spec();s['beats'][0]['chunks'][0][0]['text']='The authority collected fifty public payments through its office while local households bore costs.';r=self.draft(s);self.assertTrue(r['owner_review_ready']);self.assertTrue(any('number words' in e for e in r['report']['warnings']));self.assertTrue((self.root/r['directory']/'OWNER_REVIEW_PACKET.json').exists())
 def test_quote_tags_strip_without_changing_contractions(self):self.assertEqual(T.clean('“It” <softly>doesn\'t [pause] mean “proof”.'),"It doesn't mean proof.")
 def test_claim_mapping_required(self):
  s=draft_spec();s['beats'][0]['chunks'][0][0]['claim_ids']=[];r=self.draft(s);self.assertTrue(any('must map' in e for e in r['report']['errors']))
 def test_numeric_must_be_ledger_backed(self):
  s=draft_spec();s['beats'][0]['chunks'][0][0]['text']='The authority collected 51 public payments through its documented office while households bore costs.';r=self.draft(s);self.assertTrue(any('numeric claim' in e for e in r['report']['errors']))
 def test_limits_and_pacing_fail_not_silently_skipped(self):
  s=draft_spec();s['beats'][0]['chunks'][0][0]['text']='Maybe '+('word '*30);r=self.draft(s);self.assertTrue(r['owner_review_ready']);self.assertTrue(any('25 words' in e for e in r['report']['warnings']));self.assertTrue(any('hedging' in e for e in r['report']['warnings']))
 def test_visual_intent_gap_checked(self):
  s=draft_spec();s['beats'][0]['chunks'][0][0]['visual_words']=[];r=self.draft(s);self.assertTrue(r['owner_review_ready']);self.assertTrue(any('visual' in e.lower() for e in r['report']['warnings']))
 def test_loop_promise_and_ending_checked(self):
  s=draft_spec();s['editorial']['loops']=[];s['editorial']['promise_sentence']='S1';s['beats'][1]['chunks'][0][-1]['logic']='context';r=self.draft(s);self.assertTrue(r['owner_review_ready']);self.assertGreaterEqual(len(r['report']['warnings']),3)
 def test_owner_fail_is_recordable_and_blocks_lock(self):
  self.draft();r=T.record_review(self.root,self.answer('FAIL'));self.assertEqual(r['result'],'FAIL')
  with self.assertRaises(ValueError):T.verify_review(self.root,C.project(self.root))
 def test_producer_cannot_review_self(self):
  self.draft();p=self.answer();d=C.load(p);d['reviewer_id']='TEST_PRODUCER';p.write_bytes(C.encode(d))
  with self.assertRaises(ValueError):T.record_review(self.root,p)
 def test_stale_packet_rejected(self):
  self.draft();p=self.answer();d=C.load(p);d['packet_sha256']='0'*64;p.write_bytes(C.encode(d))
  with self.assertRaises(ValueError):T.record_review(self.root,p)
 def test_native_lock_cannot_bypass_front_gate(self):
  self.draft();import script_locks as L
  c=C.project(self.root);p=self.root/c['front_draft']['directory']/'script.md'
  with self.assertRaises((ValueError,KeyError)):L.text_lock(p,'fake',audit='fake.json')
 def test_original_research_required_before_any_lock_write(self):
  self.reviewed();before=self.inventory()
  with self.assertRaises((ValueError,KeyError)):T.lock(self.root)
  self.assertEqual(before,self.inventory())
 def test_lock_spans_and_digits_export_real_producers(self):
  spec=draft_spec();spec['beats'][0]['chunks'][0][0]['text']='The authority collected 50 public payments through its documented office while local households bore costs.';self.draft(spec);T.record_review(self.root,self.answer())
  with patch.object(R,'require_research',return_value={'TEST_ONLY':True}):
   r=T.lock(self.root);self.assertEqual(r['spans'],14)
   from audioflow import owner_audio as O
   spans=self.root/'AUDIO_HANDOFF/spans.json';expected=spans.read_bytes();spans.unlink()
   result=O.export(self.root);self.assertEqual(result['status'],'PASS');self.assertEqual(spans.read_bytes(),expected);short=C.load(self.root/'AUDIO_HANDOFF/WEB_APP/spans.json')['spans'];self.assertEqual(len(short),14);self.assertEqual([x['shot_id'] for x in short],['B1_C'+str(i) for i in range(1,8)]+['B2_C'+str(i) for i in range(1,8)]);self.assertEqual(' '.join(x['narration'] for x in short),' '.join(x['narration'] for x in C.load(spans)['spans']));self.assertEqual(set(C.load(spans)),{'spans'});self.assertTrue(all(set(x)=={'shot_id','narration'} for x in C.load(spans)['spans']));self.assertIn('50',(self.root/'AUDIO_HANDOFF/NARRATION_SCRIPT.txt').read_text());self.assertNotIn('fifty',(self.root/'AUDIO_HANDOFF/NARRATION_SCRIPT.txt').read_text());self.assertTrue((self.root/'AUDIO_HANDOFF/speech_metadata.json').exists())
 def test_sentence_span_shot_contract_and_thirty_second_limit(self):
  from front_audio import validate_span_shots
  from front_handoff_v2 import assert_clock
  spans=[{'shot_id':'B1_C1','narration':'A sentence.'},{'shot_id':'B1_C2','narration':'Another sentence.'}]
  shots=[{'shot_id':s['shot_id'],'text':s['narration']} for s in spans]
  timed=[{'shot_id':'B1_C1','narration':'A sentence.','start_seconds':0,'end_seconds':30,'start_frame':0,'end_frame':900},{'shot_id':'B1_C2','narration':'Another sentence.','start_seconds':30,'end_seconds':31,'start_frame':900,'end_frame':930}]
  validate_span_shots(spans,shots,timed)
  longer=copy.deepcopy(timed);longer[0]['end_seconds']=30.001
  with self.assertRaisesRegex(ValueError,'exceeds 30'):validate_span_shots(spans,shots,longer)
  with self.assertRaisesRegex(ValueError,'count mismatch'):validate_span_shots(spans,shots[:1],timed)
  for bad in ([shots[1],shots[0]],[{**shots[0],'text':'Wrong.'},shots[1]]):
   with self.assertRaisesRegex(ValueError,'differ'):validate_span_shots(spans,bad,timed)
  mismatch=copy.deepcopy(timed);mismatch[0]['shot_id']='B1_C9'
  with self.assertRaisesRegex(ValueError,'differ'):validate_span_shots(spans,shots,mismatch)
  too_long=[{'shot_id':'B1_C1','narration':'A sentence.','start_seconds':0,'end_seconds':30.1,'start_frame':0,'end_frame':903}]
  with self.assertRaisesRegex(ValueError,'exceeds 30'):
   assert_clock({'fps':30,'spans':too_long},{'fps':30,'shots':too_long},{'words':[{'word':'x'}]},{'spans':spans[:1]},b'',{})
 def test_multiple_sentences_in_one_span_are_rejected(self):
  spec=draft_spec();spec['beats'][0]['chunks'][0][0]['text']='The authority collected public payments through its documented office. Local households bore costs in this synthetic test.'
  self.draft(spec);c=C.project(self.root)
  with self.assertRaisesRegex(ValueError,'exactly one sentence'):T.short_spans(self.root,self.root/c['front_draft']['directory']/'script.md')
 def test_mechanical_carry_diff_only(self):
  self.reviewed();c=C.project(self.root);old=self.root/c['front_review']['file'];s=draft_spec();s['revision']='r2';s['beats'][0]['chunks'][0][0]['text']='“'+s['beats'][0]['chunks'][0][0]['text']+'”';T.draft(self.root,self.file('draft2.json',s));r=T.mechanical_carry(self.root,old);self.assertEqual(r['result'],'CARRIED_WITH_DIFF');T.verify_review(self.root,C.project(self.root))
 def test_carry_semantic_change_rejected(self):
  self.reviewed();old=self.root/C.project(self.root)['front_review']['file'];s=draft_spec();s['revision']='r2';s['speech_metadata']['delivery_notes']='Changed';T.draft(self.root,self.file('draft2.json',s))
  with self.assertRaises(ValueError):T.mechanical_carry(self.root,old)
 def test_carry_outside_project_rejected(self):
  self.reviewed();p=self.root/C.project(self.root)['front_review']['file'];outside=self.base/'forged.json';outside.write_bytes(p.read_bytes())
  with self.assertRaises(ValueError):T.mechanical_carry(self.root,outside)
 def test_tts_one_request(self):self.assertEqual(T.tts_parts([('B1_C1','test')])['requests'],1)
 def test_tts_two_only_at_beat_boundary_byte_exact(self):
  rows=[('B1_C1','x'*20),('B2_C1','y'*20)]
  plan=T.tts_parts(rows,25)
  self.assertEqual(plan['requests'],2)  # over-cap splits in two
  long_rows=[('B1_C1','x'*4000),('B2_C1','y'*4000)]
  plan=T.tts_parts(long_rows,16000)
  self.assertEqual(plan['requests'],2)
  self.assertEqual(plan['boundary_before'],'B2_C1')
 def test_tts_no_third_request_or_chunk_split(self):
  rows=[('B1_C1','x'*30),('B1_C2','y'*30),('B1_C3','z'*30)]
  with self.assertRaises(ValueError):T.tts_parts(rows,25,max_requests=2)
 def test_fresh_consent_after_restore(self):
  S.consent(self.root,'TEST ONLY zero network','TEST-ONLY:1',0);S.require_consent(self.root);S.new_epoch(self.root);S.require_consent(self.root)
  grant_path=self.root/'.front-runtime/CONSENT.json';grant=C.load(grant_path);bad={**grant,'project_id':'wrong'};C.atomic(grant_path,C.encode(bad))
  with self.assertRaises(ValueError):S.require_consent(self.root)
  C.atomic(grant_path,C.encode(grant))
  S.restore_check_consent(self.root,'TEST ONLY','TEST-ONLY:restore');S.new_epoch(self.root)
  with self.assertRaisesRegex(ValueError,'Restore-check-only'):S.require_consent(self.root)
  C.atomic(grant_path,C.encode(grant))
  import current_consent as CC,shutil,time
  c=C.project(self.root);expected={'schema':'ledger.owner-authorization.v1','run_key':c['run_key'],'scope':'final-render-consent','artifact_sha256':'a'*64,'record_sha256':'b'*64,'source_inventory_sha256':'c'*64}
  when=max(int(time.time()),c['authorization_origin']['created_at'])
  with patch.object(CC.time,'time',return_value=when):proof=CC.make(expected,self.root,'current-chat:SYNTHETIC TEST ONLY')
  moved=self.base/'relocated';shutil.copytree(self.root,moved)
  with patch.object(CC.time,'time',return_value=when+3600):
   self.assertTrue(CC.verify(proof,expected,moved,'dispatch'));proof['project_root']='.';self.assertTrue(CC.verify(proof,expected,moved,'dispatch'))
   with self.assertRaises(ValueError):CC.verify(proof,{**expected,'artifact_sha256':'d'*64},moved,'dispatch')
   with self.assertRaises(ValueError):CC.verify({**proof,'project_id':'wrong'},expected,moved,'dispatch')
  # F12: the recorded 24-hour window is enforced for dispatch; the same record
  # remains verifiable as historical evidence.
  with patch.object(CC.time,'time',return_value=when+86401):
   with self.assertRaises(ValueError):CC.verify(proof,expected,moved,'dispatch')
   self.assertTrue(CC.verify(proof,expected,moved,'evidence'))
  r=S.create(self.root,'manual');retained=S.restore(r['zip'],self.root,overwrite=True);self.assertIn('RETAINED',retained['fresh_consent']);S.require_consent(self.root);target=self.base/'restored';result=S.restore(r['zip'],target);self.assertIn('RETAINED',result['fresh_consent']);self.assertTrue(result['consent_transfer'])
  # F2: the checkpoint carries the epoch and the recorded grant, so a fresh
  # restore reinstates both exactly instead of forcing a new epoch and grant.
  self.assertEqual((target/'.front-runtime/EPOCH.json').read_bytes(),(self.root/'.front-runtime/EPOCH.json').read_bytes());self.assertEqual(S.require_consent(target),grant)
  # Real synthetic synthesis caches survive the active front checkpoint and are reused without transport.
  from audioflow import core as AC,workflow as AW,providers as AP
  from phase1_audio_helpers import wav,fixture_tts_audio
  from unittest.mock import Mock
  rows=[{'shot_id':'first','narration':'Synthetic first sentence.'},{'shot_id':'second','narration':'Synthetic second sentence.'}]
  cfg={'tts':{'provider':'gemini_interactions_tts','model':'SYNTHETIC','voice':'SYNTHETIC','style':'SYNTHETIC','api_key_env':'TEST_KEY','max_characters_per_request':1000,'turn_groups':[['first'],['second']]},'alignment':{'provider':'openai_whisper'},'stitch':{'gap_ms':0}}
  work=self.root/'FRONT/auto-work';audio_project={'root':self.root,'workspace':work,'config':cfg,'spans':rows,'source_sha256':AC.fingerprint(rows)};sent=Mock(return_value=b'SYNTHETIC')
  with patch.object(AP,'gemini_tts',side_effect=fixture_tts_audio([wav(1),wav(1)])):original_audio,_=AW.synthesize(audio_project,{'TEST_KEY':'SYNTHETIC'},sent)
  self.assertEqual(sent.call_count,2);cache_snapshot=S.create(self.root,'audio');cache_restore=self.base/'cache-restored';S.restore(cache_snapshot['zip'],cache_restore)
  resumed={**audio_project,'root':cache_restore,'workspace':cache_restore/'FRONT/auto-work'};no_send=Mock()
  with patch.object(AP,'gemini_tts',side_effect=AssertionError('No new request')):reused,_=AW.synthesize(resumed,{},no_send)
  self.assertEqual(reused,original_audio);no_send.assert_not_called()
  # A foreign in-flight audio lock is evidence, not a live lock on a restored host.
  work.mkdir(parents=True,exist_ok=True);(work/'run.lock').write_text('SYNTHETIC FOREIGN PROCESS')
  from audioflow import core as AC,workflow as AW
  binding='synthetic-ambiguous';journal=work/'request-attempts'/(AC.fingerprint({'binding':binding,'operation':'synthesis'})+'.json');journal.parent.mkdir(exist_ok=True);journal.write_bytes(AC.canonical({'schema':'audioflow.attempt.v1','binding':binding,'operation':'synthesis','status':'RECONCILIATION_REQUIRED','attempts':[]}))
  snapshot=S.create(self.root,'manual');restored=self.base/'running-restored';S.restore(snapshot['zip'],restored);restwork=restored/'FRONT/auto-work'
  self.assertFalse((restwork/'run.lock').exists());marker=restwork/'resume-required.json';self.assertTrue(marker.is_file())
  from unittest.mock import Mock
  send=Mock()
  with self.assertRaisesRegex(AC.Blocked,'RESTORE_RECONCILIATION'):AW.guarded_transport(restwork,binding,'synthesis',send)
  AW.restore_clearance({'workspace':restwork},AC.file_sha(marker),'SYNTHETIC quiescence only')
  with self.assertRaisesRegex(AC.Blocked,'RECONCILIATION_REQUIRED'):AW.guarded_transport(restwork,binding,'synthesis',send)
  send.assert_not_called()
  self.assertEqual((work/'run.lock').read_text(),'SYNTHETIC FOREIGN PROCESS')
  asr=self.root/'FRONT/asr-work';asr.mkdir();(asr/'run.lock').write_text('SYNTHETIC ASR LOCK')
  original=AC.canonical({'schema':'audioflow.restore-required.v1','note':'SYNTHETIC existing marker'});(asr/'resume-required.json').write_bytes(original)
  cached=work/'tts-cache/synthetic/000000.wav';cached.parent.mkdir(parents=True);cached.write_bytes(b'SYNTHETIC CACHE')
  snapshot=S.create(self.root,'manual');restored=self.base/'both-restored';S.restore(snapshot['zip'],restored)
  self.assertFalse((restored/'FRONT/asr-work/run.lock').exists());self.assertEqual((restored/'FRONT/asr-work/resume-required.json').read_bytes(),original)
  self.assertEqual((restored/'FRONT/auto-work/tts-cache/synthetic/000000.wav').read_bytes(),b'SYNTHETIC CACHE')
  self.assertTrue((restored/'FRONT/auto-work/request-attempts'/journal.name).is_file())
 def test_consent_and_epoch_survive_fresh_restore_f2(self):
  # (1) Consent recorded -> checkpoint -> fresh restore: consent verifies, the
  # epoch is unchanged, and an epoch-bound packet check still passes.
  S.consent(self.root,'TEST ONLY f2 grant','TEST-ONLY:f2',3)
  packet_epoch=C.sha((self.root/'.front-runtime/EPOCH.json').read_bytes())
  r=S.create(self.root,'manual')
  with zipfile.ZipFile(r['zip']) as z:manifest=json.loads(z.read('CHECKPOINT_MANIFEST.json'))
  self.assertTrue(manifest['consent_transfer']);self.assertTrue(manifest['runtime_transfer']['consent'])
  target=self.base/'f2-restored';result=S.restore(r['zip'],target)
  self.assertIn('RETAINED',result['fresh_consent']);self.assertTrue(result['epoch_transfer'] and result['consent_transfer'])
  self.assertEqual(C.sha((target/'.front-runtime/EPOCH.json').read_bytes()),packet_epoch)
  self.assertEqual(S.require_consent(target)['intent_ref'],'TEST-ONLY:f2')
  # (2) A checkpoint whose consent belongs to a different project is rejected
  # before any restore write, even with manifest hashes recomputed.
  other=self.base/'other-project';CLI.init(other,'foreign',1);S.consent(other,'TEST ONLY foreign','TEST-ONLY:foreign',0)
  foreign=S.create(other,'manual')
  with zipfile.ZipFile(foreign['zip']) as z:foreign_consent=z.read('PROJECT/.front-runtime/CONSENT.json')
  files={}
  with zipfile.ZipFile(r['zip']) as z:
   for n in z.namelist():files[n]=z.read(n)
  files['PROJECT/.front-runtime/CONSENT.json']=foreign_consent;tampered=json.loads(files['CHECKPOINT_MANIFEST.json']);tampered['files']['PROJECT/.front-runtime/CONSENT.json']=C.sha(foreign_consent);tampered['runtime_transfer']['consent_sha256']=C.sha(foreign_consent);files['CHECKPOINT_MANIFEST.json']=C.encode(tampered)
  bad=self.base/'foreign-consent.zip'
  with zipfile.ZipFile(bad,'w') as z:
   for n,b in files.items():z.writestr(n,b)
  refused=self.base/'f2-refused'
  with self.assertRaisesRegex(ValueError,'not bound to this project'):S.restore(str(bad),refused)
  self.assertFalse(refused.exists())
  # (3) An old-format checkpoint without carried consent still restores via
  # the new_epoch path and then accepts a newly recorded grant.
  legacy={}
  with zipfile.ZipFile(r['zip']) as z:
   for n in z.namelist():
    if '.front-runtime' not in n:legacy[n]=z.read(n)
  old_manifest=json.loads(legacy['CHECKPOINT_MANIFEST.json'])
  for key in [k for k in old_manifest['files'] if '.front-runtime' in k]:del old_manifest['files'][key]
  old_manifest['consent_transfer']=False;old_manifest.pop('runtime_transfer',None);legacy['CHECKPOINT_MANIFEST.json']=C.encode(old_manifest)
  old_zip=self.base/'old-format.zip'
  with zipfile.ZipFile(old_zip,'w') as z:
   for n,b in legacy.items():z.writestr(n,b)
  old_target=self.base/'f2-old-restored';old_result=S.restore(str(old_zip),old_target)
  self.assertIn('REQUIRED',old_result['fresh_consent']);self.assertFalse(old_result['consent_transfer'])
  self.assertNotEqual(C.sha((old_target/'.front-runtime/EPOCH.json').read_bytes()),packet_epoch)
  with self.assertRaises(ValueError):S.require_consent(old_target)
  S.consent(old_target,'TEST ONLY new grant','TEST-ONLY:f2-old',0);S.require_consent(old_target)
 def test_checkpoint_secrets_excluded_and_runtime_minimal(self):
  (self.root/'.env').write_text('YOUTUBE_API_KEY=SECRET');private=self.root/'FRONT/auto-work/tts-cache/synthetic/.env';private.parent.mkdir(parents=True);private.write_text('SYNTHETIC PRIVATE')
  S.consent(self.root,'TEST','TEST-ONLY',0);(self.root/'.front-runtime/OTHER.json').write_text('{}');r=S.create(self.root,'manual')
  # Secrets stay excluded; of the runtime state only the epoch and the recorded
  # consent are carried (F2), never any other .front-runtime file.
  with zipfile.ZipFile(r['zip']) as z:names=z.namelist();self.assertFalse(any('.env' in n for n in names));self.assertEqual({n for n in names if '.front-runtime' in n},{'PROJECT/.front-runtime/EPOCH.json','PROJECT/.front-runtime/CONSENT.json'})
  # A frozen master referenced by the active audio workspace cannot be silently lost.
  work=self.root/'FRONT/auto-work';lock=work/'audio-lock.json';C.atomic(lock,C.encode({'file':'master.wav','audio_sha256':'0'*64}))
  with self.assertRaisesRegex(ValueError,'Frozen master missing'):S.create(self.root,'manual')
  master=work/'master.wav';master.write_bytes(b'SYNTHETIC MASTER')
  with self.assertRaisesRegex(ValueError,'Frozen master changed'):S.create(self.root,'manual')
  C.atomic(lock,C.encode({'file':'master.wav','audio_sha256':C.sha(master.read_bytes())}));S.create(self.root,'manual')
  lock.unlink();master.unlink()
  # Active front checkpoints must reject credential fields even in operational JSON.
  attempt=self.root/'.audioflow/request-attempts/bad.json';attempt.parent.mkdir(parents=True);attempt.write_text('{"access_token":"SYNTHETIC_ONLY"}')
  with self.assertRaisesRegex(ValueError,'Credential field'):S.create(self.root,'manual')
 def test_checkpoint_consent_carry_bindings(self):
  # A consent bound to another project is refused at checkpoint creation.
  S.consent(self.root,'TEST','TEST-ONLY',0);grant_path=self.root/'.front-runtime/CONSENT.json';grant=C.load(grant_path)
  C.atomic(grant_path,C.encode({**grant,'project_id':'wrong'}))
  with self.assertRaisesRegex(ValueError,'not bound to this project'):S.create(self.root,'manual')
  C.atomic(grant_path,C.encode(grant))
  # Consent without its epoch cannot be carried.
  epoch_path=self.root/'.front-runtime/EPOCH.json';epoch_bytes=epoch_path.read_bytes();epoch_path.unlink()
  with self.assertRaisesRegex(ValueError,'without an epoch'):S.create(self.root,'manual')
  epoch_path.write_bytes(epoch_bytes)
  # An epoch-only checkpoint restores the epoch byte-exact and still requires consent.
  grant_path.unlink();r=S.create(self.root,'manual')
  with zipfile.ZipFile(r['zip']) as z:self.assertFalse(json.loads(z.read('CHECKPOINT_MANIFEST.json'))['consent_transfer'])
  target=self.base/'epoch-only';result=S.restore(r['zip'],target);self.assertIn('REQUIRED',result['fresh_consent']);self.assertFalse(result['consent_transfer'])
  self.assertEqual((target/'.front-runtime/EPOCH.json').read_bytes(),epoch_bytes)
  with self.assertRaises(ValueError):S.require_consent(target)
  # An internally consistent archive whose carried consent is bound to a
  # foreign project is refused before any write.
  S.consent(self.root,'TEST','TEST-ONLY',0);good=S.create(self.root,'manual')
  with zipfile.ZipFile(good['zip']) as z:members={n:z.read(n) for n in z.namelist()}
  manifest=json.loads(members['CHECKPOINT_MANIFEST.json']);forged={**grant,'project_id':'foreign-project'}
  members['PROJECT/.front-runtime/CONSENT.json']=C.encode(forged)
  manifest['files']['PROJECT/.front-runtime/CONSENT.json']=C.sha(members['PROJECT/.front-runtime/CONSENT.json'])
  manifest['runtime_transfer']['consent_sha256']=C.sha(members['PROJECT/.front-runtime/CONSENT.json'])
  members['CHECKPOINT_MANIFEST.json']=C.encode(manifest)
  forged_zip=self.base/'forged.zip'
  with zipfile.ZipFile(forged_zip,'w') as z:
   for n,b in members.items():z.writestr(n,b)
  victim=self.base/'victim'
  with self.assertRaisesRegex(ValueError,'not bound to this project'):S.restore(str(forged_zip),victim)
  self.assertFalse(victim.exists() and any(victim.rglob('*')))
 def test_checkpoint_oversize_is_created_not_rejected(self):
  with patch.object(S,'cap',return_value=1):r=S.create(self.root,'manual')
  self.assertEqual(r['status'],'CREATED_OVERSIZE');self.assertTrue(Path(r['zip']).exists());self.assertIn('one attempt',r['attachment_policy'])
 def test_checkpoint_same_state_deterministic(self):
  a=S.create(self.root,'manual');b=S.create(self.root,'manual');self.assertEqual(a['sha256'],b['sha256'])
  import checkpoint as K
  legacy=K.create(self.root,'manual');self.assertIn('GitHub',legacy['line']);self.assertNotIn('Notion',legacy['line']);self.assertNotIn('Notion',K.RESUME)
  master=self.root/'audio/owner/narration_master.wav';master.parent.mkdir(parents=True,exist_ok=True);master.write_bytes(b'SYNTHETIC VERIFIED MASTER')
  (self.root/'FRONT').mkdir(exist_ok=True)
  general=K.create(self.root,'manual');
  with zipfile.ZipFile(general['zip']) as z:self.assertTrue(json.loads(z.read('CHECKPOINT_MANIFEST.json'))['front_policy']);self.assertIn('PROJECT/audio/owner/narration_master.wav',z.namelist())
  self.assertIn('embedded master audio verified',K.restore(general['zip'],self.base/'general-restored')['line'])
  supplied=self.base/'supplied.zip'
  with zipfile.ZipFile(general['zip']) as src,zipfile.ZipFile(supplied,'w') as dst:
   for item in src.infolist():
    raw=src.read(item.filename)
    if item.filename=='CHECKPOINT_MANIFEST.json':
     manifest=json.loads(raw);manifest['master_audio']={'sha256':C.sha(master.read_bytes()),'restore_to':['audio/owner/narration_master.wav']};raw=C.encode(manifest)
    dst.writestr(item,raw)
  self.assertIn('master audio verified',K.restore(supplied,self.base/'supplied-restored',audio=master)['line'])
  conflict=self.base/'conflict.zip'
  with zipfile.ZipFile(supplied) as src,zipfile.ZipFile(conflict,'w') as dst:
   for item in src.infolist():
    raw=src.read(item.filename)
    if item.filename=='CHECKPOINT_MANIFEST.json':
     manifest=json.loads(raw);manifest['master_audio']['sha256']='0'*64;raw=C.encode(manifest)
    dst.writestr(item,raw)
  self.assertIn('embedded master audio unverified',K.restore(conflict,self.base/'conflict-restored')['line'])
  other=self.base/'wrong.wav';other.write_bytes(b'wrong');dest=self.base/'bad-supplied'
  with self.assertRaises(ValueError):K.restore(supplied,dest,audio=other)
  self.assertFalse(dest.exists())
  embedded=S.create(self.root,'manual');result=S.restore(embedded['zip'],self.base/'embedded-restored');self.assertIn('embedded master audio verified',result['line']);self.assertNotIn('master audio NOT supplied',result['line'])
  self.assertEqual((self.base/'embedded-restored/audio/owner/narration_master.wav').read_bytes(),master.read_bytes())
  # A contradictory embedded binding must never be described as verified.
  bad=self.base/'bad-embedded.zip'
  with zipfile.ZipFile(embedded['zip']) as source,zipfile.ZipFile(bad,'w') as dest:
   for item in source.infolist():
    raw=source.read(item.filename)
    if item.filename=='CHECKPOINT_MANIFEST.json':
     manifest=json.loads(raw);manifest['embedded_master']['sha256']='0'*64;raw=C.encode(manifest)
    dest.writestr(item,raw)
  self.assertIn('embedded master audio unverified',S.restore(bad,self.base/'bad-restored')['line'])
  # Older front archives can contain the automatic master without embedded_master metadata.
  master.unlink();auto=self.root/'FRONT/AUTO_AUDIO/narration_master.wav';auto.parent.mkdir(parents=True);auto.write_bytes(b'SYNTHETIC AUTO MASTER')
  automatic=S.create(self.root,'manual');self.assertIn('embedded master audio verified',S.restore(automatic['zip'],self.base/'auto-restored')['line'])
  self.assertIn('master audio NOT supplied',S.restore(a['zip'],self.base/'no-master-restored')['line'])
 def test_db_archive_hash_bound_restore(self):
  db=self.root/'research.db'
  with contextlib.closing(sqlite3.connect(db)) as c:c.execute('CREATE TABLE example(x)')
  r=S.create(self.root,'manual');ref=r['research_archive'];self.assertIsNotNone(ref);target=self.base/'restored';archive=Path(r['zip']).parent/ref['filename'];S.restore(r['zip'],target,research_db=archive);self.assertEqual(C.sha(db.read_bytes()),C.sha((target/'research.db').read_bytes()))
 def test_missing_db_archive_restore_zero_writes(self):
  (self.root/'research.db').write_bytes(b'test');r=S.create(self.root,'manual');target=self.base/'restored'
  with self.assertRaises(ValueError):S.restore(r['zip'],target)
  self.assertFalse(target.exists())
 def test_restore_epoch_symlink_preflight(self):
  r=S.create(self.root,'manual');target=self.base/'restored';target.mkdir();(target/'.front-runtime').symlink_to(self.base/'elsewhere');before=list(target.iterdir())
  with self.assertRaises(ValueError):S.restore(r['zip'],target,True)
  self.assertEqual(before,list(target.iterdir()))
  # Source workspace links must also be rejected before archiving anything.
  inside=self.root/'synthetic-cache';inside.mkdir();(inside/'data.bin').write_bytes(b'SYNTHETIC')
  cache=self.root/'FRONT/auto-work/tts-cache';cache.parent.mkdir(parents=True);cache.symlink_to(inside,target_is_directory=True)
  with self.assertRaisesRegex(ValueError,'Symlink refused in checkpoint'):S.create(self.root,'manual')
 def test_restore_appends_existing_runlog(self):
  import runlog
  r=S.create(self.root,'manual');runlog.append_step(self.root,'newer setup','accepted',detail={'exit_code':0});old=runlog.rows(self.root);S.restore(r['zip'],self.root,True);after=runlog.rows(self.root);self.assertTrue({q['step_id'] for q in old}<={q['step_id'] for q in after})
 def test_error_text_exit_and_secret_redaction(self):
  with patch.dict(os.environ,{'PRIVATE_API_KEY':'SENSITIVE123'}):d=CLI.failure(type('A',(),{'cmd':'draft','project':str(self.root)})(),ValueError('failed SENSITIVE123'),2)
  self.assertEqual(d['exit_code'],2);self.assertIn('failed',d['error_text']);self.assertNotIn('SENSITIVE123',(self.root/'runlog.jsonl').read_text())
 def test_restore_failure_logged_outside_target(self):
  before=self.inventory();d=CLI.failure(type('A',(),{'cmd':'restore','project':str(self.root)})(),ValueError('conflict'),2);self.assertEqual(before,self.inventory());self.assertTrue((self.base/'failures.jsonl').is_file())
 def test_doctor_reports_all_missing_read_only(self):
  before=self.inventory();d=S.doctor(self.root);self.assertGreater(len(d['missing']),3);self.assertEqual(before,self.inventory())
 def test_python_dependencies_are_actually_imported_no_skip(self):
  d=R.dependencies();self.assertEqual(d['status'],'PASS');self.assertEqual(d['skipped'],0);self.assertEqual(len(d['packages']),5)
 def test_setup_missing_without_fetch_fails_no_install(self):
  with patch.object(R,'dependencies',return_value={'status':'MISSING'}),patch.object(R.subprocess,'run',side_effect=AssertionError('no install')):
   with self.assertRaises(ValueError):R.setup(False)
 def test_two_empty_rounds_stop_automatically(self):
  C.atomic(self.root/'FRONT/RESEARCH_ROUNDS.json',C.encode({'rounds':[{'completed':True,'qualified':0},{'completed':True,'qualified':0}]}))
  self.assertIn('EDITORIAL_TEST',R.round_state(self.root)['warning'])
 def test_nonempty_round_breaks_empty_sequence(self):
  C.atomic(self.root/'FRONT/RESEARCH_ROUNDS.json',C.encode({'rounds':[{'completed':True,'qualified':0},{'completed':True,'qualified':1},{'completed':True,'qualified':0}]}));self.assertEqual(len(R.round_state(self.root)['rounds']),3)
 def test_unfinished_research_blocks_automatic_retry(self):
  C.atomic(self.root/'FRONT/RESEARCH_ROUNDS.json',C.encode({'rounds':[{'status':'IN_PROGRESS'}]}))
  with self.assertRaisesRegex(ValueError,'Unfinished'):R.round_state(self.root)
 def test_missing_research_plan_never_calls_network(self):
  S.consent(self.root,'TEST ONLY','TEST-ONLY:1',0)
  with patch.object(R.subprocess,'run',side_effect=AssertionError('no execution')):
   with self.assertRaises(ValueError):R.run(self.root)
 def test_full_native_research_binding_then_text_lock(self):
  from test_research_bridge import fixture,payload,archive
  f=fixture();f['claims'][0].update(source_urls='https://example.org/synthetic',source_locator='Synthetic page 1; exact quote: Synthetic source excerpt.');pack=self.base/'EpisodePack.zip';self.current_pack(f,pack);old=f['claims'][0]
  c={'claim_id':'C1','text':old['claim'],'source':{'refs':['S1'],'urls':['https://example.org/synthetic'],'locator':'Synthetic page 1; exact quote: Synthetic source excerpt.'},'limitations':old['limitations'],'evidence_status':'SUPPORTED','quantities':[]};self.ledger(c);result=R.bind(self.root,pack);self.assertEqual(result['status'],'VERIFIED_NATIVE_RESEARCH');self.assertEqual(R.require_research(self.root)['run_key'],C.project(self.root)['run_key']);args=CLI.parser().parse_args(['draft',str(self.root),'--spec',str(self.file('draft.json',draft_spec()))]);CLI.dispatch(args);T.record_review(self.root,self.answer());T.lock(self.root)
 def test_cli_failure_nonzero_and_logged(self):
  r=subprocess.run([sys.executable,'-B',str(ROOT/'run.py'),'front','text-lock',str(self.root)],capture_output=True,text=True);self.assertEqual(r.returncode,2);self.assertIn('error_text',r.stderr);self.assertIn('exit_code',(self.root/'runlog.jsonl').read_text())

 def research_config(self):
  tool,_=R.tool();import yaml
  cfg=yaml.safe_load((tool/'config.ledger.example.yaml').read_text());cfg['database_path']=str(self.root/'research.db');cfg['export']['directory']=str(self.root/'exports');cfg['api_key_env']='TEST_ONLY_YOUTUBE_KEY';p=self.root/'research.yaml';p.write_text(yaml.safe_dump(cfg));return p
 def test_native_research_plan_offline_real_unit_estimator(self):
  p=self.research_config()
  with patch.object(R.subprocess,'run',side_effect=AssertionError('No research execution')):d=R.plan(self.root,p)
  self.assertEqual(d['network_calls'],0);self.assertEqual(d['key_env'],'TEST_ONLY_YOUTUBE_KEY');self.assertGreater(d['reservation_units'],0);self.assertIn('estimated_search_quota_units',d['estimate'])
 def test_insufficient_quota_and_missing_key_stop_before_execution(self):
  p=self.research_config();d=R.plan(self.root,p);S.consent(self.root,'TEST ONLY','TEST-ONLY:1',0)
  with patch.object(R.subprocess,'run',side_effect=AssertionError('No execution')):
   with self.assertRaisesRegex(ValueError,'quota-unit'):R.run(self.root)
   S.consent(self.root,'تأیید طرح '+C.sha((self.root/'FRONT/RESEARCH_PLAN.json').read_bytes()),'TEST-ONLY:2',d['reservation_units'])
   with self.assertRaisesRegex(ValueError,'Missing TEST_ONLY_YOUTUBE_KEY'):R.run(self.root)
 def test_native_round_records_actual_qualification_and_spent_grant(self):
  p=self.research_config();d=R.plan(self.root,p);S.consent(self.root,'تأیید طرح '+C.sha((self.root/'FRONT/RESEARCH_PLAN.json').read_bytes()),'TEST-ONLY:1',d['reservation_units'])
  def fake(*args,**kwargs):
   with contextlib.closing(sqlite3.connect(self.root/'research.db')) as con:
    con.execute("INSERT INTO runs(created_at,updated_at,status,stage,config_json) VALUES('test','test','completed','done','{}')");con.commit()
   return subprocess.CompletedProcess(args,0,'TEST ONLY','')
  with patch.dict(os.environ,{'TEST_ONLY_YOUTUBE_KEY':'NOT_A_REAL_KEY'}),patch.object(R.subprocess,'run',side_effect=fake):
   r=R.run(self.root);self.assertEqual(r['qualified'],0)
   with self.assertRaisesRegex(ValueError,'reserved'):R.run(self.root)
 def test_two_empty_completed_rounds_ignore_intervening_failure(self):
  C.atomic(self.root/'FRONT/RESEARCH_ROUNDS.json',C.encode({'rounds':[{'completed':True,'qualified':0},{'completed':False,'status':'failed'},{'completed':True,'qualified':0}]}))
  self.assertIn('EDITORIAL_TEST',R.round_state(self.root)['warning'])
 def test_checkpoint_refuses_live_uncheckpointed_sqlite_wal(self):
  (self.root/'research.db').write_bytes(b'db');(self.root/'research.db-wal').write_bytes(b'active WAL')
  with self.assertRaisesRegex(ValueError,'Active SQLite WAL'):S.create(self.root,'manual')
 def test_changed_original_research_blocks_native_lock_after_review(self):
  self.reviewed();before=self.inventory()
  with self.assertRaises((ValueError,KeyError)):T.lock(self.root)
  self.assertEqual(before,self.inventory())
 def test_active_workflow_start_never_probes_render(self):
  import kit
  with patch.object(kit,'health',side_effect=AssertionError('No render/environment work')):d=kit.inspect_project(self.root)
  self.assertEqual(d['scope'],'Front only; render and publication are retired. No approval inferred.')

 def complete_owner_timing(self):
  from test_research_bridge import fixture,payload,archive
  from audioflow import owner_audio as O
  import front_audio as A,wave
  f=fixture();f['claims'][0].update(source_urls='https://example.org/synthetic',source_locator='Synthetic page 1; exact quote: Synthetic source excerpt.');pack=self.base/'EpisodePack.zip';self.current_pack(f,pack);old=f['claims'][0];c={'claim_id':'C1','text':old['claim'],'source':{'refs':['S1'],'urls':['https://example.org/synthetic'],'locator':'Synthetic page 1; exact quote: Synthetic source excerpt.'},'limitations':old['limitations'],'evidence_status':'SUPPORTED','quantities':[]};self.ledger(c);R.bind(self.root,pack);spec=draft_spec();sentences=[q for b in spec['beats'] for chunk in b['chunks'] for q in chunk];nouns=['authority','agency','council','office','assembly','department','commission','administration','bureau','board','ministry','treasury','municipality','government']
  for sentence,noun in zip(sentences,nouns):sentence['text']=sentence['text'].replace('authority',noun)
  T.draft(self.root,self.file('draft.json',spec));T.record_review(self.root,self.answer());T.lock(self.root);O.export(self.root)
  (self.root/'DRAFT_SCRIPT_v2.md').write_text('# SYNTHETIC TEST ONLY\n\n'+'\n\n'.join(q['text']+' [cause_chain]' for q in sentences)+'\n')
  shots=C.load(self.root/'AUDIO_HANDOFF/NARRATION_SHOTS.json')['shots'];pkg=self.root/'OWNER_AUDIO';pkg.mkdir()
  with wave.open(str(pkg/'narration_master.wav'),'wb') as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(8000);w.writeframes(b'\0\0'*(8000*84))
  master=C.sha((pkg/'narration_master.wav').read_bytes());timing={'fps':30,'duration_seconds':84,'total_frames':2520,'audio_sha256':master,'timing_source':'groq_whisper_word_timestamps','asr_model':'whisper-large-v3','listening_review_required':True,'rounding_rule':'nearest','generated_at':'SYNTHETIC TEST ONLY, no ASR','shots':[{'shot_id':q['shot_id'],'narration':q['text'],'start_seconds':i*6,'end_seconds':(i+1)*6,'start_frame':i*180,'end_frame':(i+1)*180} for i,q in enumerate(shots)]};C.atomic(pkg/'timing.json',C.encode(timing));words=[{'word':word,'start':i*6+j*.4,'end':i*6+j*.4+.3} for i,q in enumerate(shots) for j,word in enumerate(q['text'].split())];C.atomic(pkg/'words.json',C.encode({'words':words}));self.assertEqual(A.intake(self.root,'OWNER_AUDIO')['status'],'PASS');self.assertNotEqual(O.align(self.root)['status'],'FAIL');self.assertEqual(A.confirm(self.root,message='TEST ONLY synthetic full checkpoint answer, NOT production approval.',all_pass=True)['status'],'CONFIRMED');S.consent(self.root,'TEST ONLY no external calls','TEST-ONLY:grant',0)
 def test_new_episode_native_path_to_frozen_handoff(self):
  self.complete_owner_timing();d=S.doctor(self.root);self.assertEqual(d['status'],'READY_FOR_HANDOFF');from front_handoff_v2 import export,verify_bundle
  from test_directing_inputs import install_synthetic_directing
  install_synthetic_directing(self.root,C.project(self.root)['front_handoff_ledger']['file'])
  result=export(self.root,self.base/'handoff',C.project(self.root)['front_handoff_ledger']['file']);self.assertEqual(result['shots'],14);self.assertTrue(verify_bundle(result['archive'])['status'].startswith('EXPORTED'));
  with zipfile.ZipFile(result['archive']) as z:
   claims=json.loads(z.read('claims/ledger.json'))['claims'];self.assertEqual(len(json.loads(claims[0]['original_fields']['narration_mappings_json'])),14)
 def test_new_episode_reset_restore_timing_and_fresh_consent(self):
  self.complete_owner_timing();before={n:C.sha((self.root/n).read_bytes()) for n in ['audio/owner/narration_master.wav','04_REMOTION_EPISODE/src/data/timing.json','04_REMOTION_EPISODE/src/data/words.json']};r=S.create(self.root,'timing');target=self.base/'reset';S.restore(r['zip'],target);self.assertEqual(before,{n:C.sha((target/n).read_bytes()) for n in before});d=S.doctor(target);self.assertEqual([q['check'] for q in d['missing']],[]);self.assertEqual(d['status'],'READY_FOR_HANDOFF')
 def test_structured_ledger_schema_and_semantic_validator_agree(self):
  import handoff_contract as H
  d={'schema':'timeledger.claim-ledger.v2','claims':[claim()]};schema=C.load(ROOT/'SYSTEM/contracts/front-ledger-v2.schema.json');H.validate(d,schema);Q.validate_claims(d)
 def test_both_quota_models_share_native_cost_functions(self):
  p=self.research_config();import yaml
  d=R.plan(self.root,p);self.assertEqual(d['quota_reservation']['model'],'bucketed');cfg=yaml.safe_load(p.read_text());cfg['quota']['model']='shared_pool';cfg['quota']['costs']['search.list']=100;p.write_text(yaml.safe_dump(cfg));shared=R.plan(self.root,p);self.assertEqual(shared['quota_reservation']['model'],'shared_pool');self.assertEqual(shared['reservation_units'],shared['quota_reservation']['caps']['general_pool_units'])

 def current_pack(self,f,path):
  from test_research_bridge import payload,archive
  import research_bridge as B,current_consent as CC,owner_state as OS
  files=payload(f);d=f['decision'];d['current_project_reference']=CC.accounting_reference(self.root);d['cumulative_api_calls']=None;d['cumulative_budget_reference']=None;name=f['names']['decision'];files[name]=(f"Run Key: {f['key']}\n\n## TOPIC DECISION\n```json\n"+json.dumps(d)+'\n```\n').encode();files['REGISTRY_ROW.json']=C.encode(OS.registry_row(f['key'],d,B.digest(files[f['names']['brief']]),B.digest(files[name]),project_root=self.root));header=f"Run Key: {f['key']}\nTranscript coverage: 1/1\nTranscript gate: COMPLETE\nResearch bridge: {B.SCHEMA}\nSelection policy: {B.SELECTION_POLICY}\n| file | role (table #) | required_at | sha256 |\n|---|---|---|---|\n";files['HANDOFF_README.md']=(header+''.join('| '+n+' | test | pack | '+('self' if n=='HANDOFF_README.md' else B.digest(b))+' |\n' for n,b in files.items())).encode();archive(path,files)
 def test_current_project_research_binding_needs_no_external_owner_state(self):
  self.complete_owner_timing()
  with patch.dict(os.environ,{'LEDGER_OWNER_STATE':'','LEDGER_OWNER_STATE_HEAD':''}):self.assertEqual(R.require_research(self.root)['run_key'],C.project(self.root)['run_key'])

 def test_handoff_projection_tamper_rejected(self):
  self.reviewed()
  with patch.object(R,'require_research',return_value={'TEST_ONLY':True}):T.lock(self.root)
  c=C.project(self.root);p=self.root/c['front_handoff_ledger']['file'];p.write_bytes(p.read_bytes()+b' ')
  with self.assertRaises(ValueError):T.verify_projection(self.root)
 def test_long_exact_quantities_do_not_round(self):
  value='123456789012345678901234567890';q=Q.candidates(value+' million')[0];self.assertEqual(q['value'],value+'000000')

 def test_native_duration_gate_before_owner_review_and_plan_binding(self):
  r=self.draft();self.assertEqual(r['report']['native_text_lock_preflight']['status'],'PASS');c=C.project(self.root);plan=self.root/c['front_draft']['directory']/'script.duration-plan.json';d=C.load(plan);d['audience_promise']='Changed after packet';plan.write_bytes(C.encode(d))
  with self.assertRaisesRegex(ValueError,'duration'):T.record_review(self.root,self.answer())
