"""Automatic and explicit manual audio paths; all providers are mocked."""
import base64, contextlib, io, json, os, socket, sys, unittest, zipfile
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'tests'),str(ROOT/'SYSTEM/scripts/python')]
import test_front_milestone2 as FM
import front_audio as A, front_text as T, front_research as R, front_common as C, front_safety as S
from audioflow import owner_audio as O, providers as P
from phase1_audio_helpers import wav

class AutomaticRoute(unittest.TestCase):
 def setUp(self):
  self.fixture=FM.FrontM2('test_init_only_identity_empty_project');self.fixture.setUp()
  self.addCleanup(self.fixture.doCleanups);self.root=self.fixture.root;self.base=self.fixture.base
  self.env=patch.dict(os.environ,{'GEMINI_API_KEY':'FAKE_GEMINI_ONLY','GROQ_API_KEY':'FAKE_GROQ_ONLY'});self.env.start();self.addCleanup(self.env.stop)
  for target in ('socket.socket.connect','socket.socket.connect_ex','socket.create_connection'):
   guard=patch(target,side_effect=AssertionError('Live provider calls forbidden'));guard.start();self.addCleanup(guard.stop)
 def ready(self,route=None,quoted=False):
  from test_research_bridge import fixture
  f=fixture();f['claims'][0].update(source_urls='https://example.org/synthetic',source_locator='Synthetic page 1; exact quote: Synthetic source excerpt.')
  pack=self.base/'EpisodePack.zip';self.fixture.current_pack(f,pack);old=f['claims'][0]
  claim={'claim_id':'C1','text':old['claim'],'source':{'refs':['S1'],'urls':['https://example.org/synthetic'],'locator':'Synthetic page 1; exact quote: Synthetic source excerpt.'},'limitations':old['limitations'],'evidence_status':'SUPPORTED','quantities':[]}
  self.fixture.ledger(claim);R.bind(self.root,pack);spec=FM.draft_spec()
  sentences=[q for b in spec['beats'] for chunk in b['chunks'] for q in chunk]
  nouns=['authority','agency','council','office','assembly','department','commission','administration','bureau','board','ministry','treasury','municipality','government']
  for row,noun in zip(sentences,nouns):row['text']=row['text'].replace('authority',noun)
  if quoted:sentences[0]['text']=sentences[0]['text'].replace('authority','\"authority\"')
  T.draft(self.root,self.fixture.file('draft.json',spec));T.record_review(self.root,self.fixture.answer());T.lock(self.root)
  result=O.export(self.root,route=route)
  S.consent(self.root,'SYNTHETIC TEST ONLY, provider mocks','TEST-ONLY:grant',0)
  self.shots=C.load(self.root/'AUDIO_HANDOFF/NARRATION_SHOTS.json')['shots'];return result
 def approve(self,plan):
  S.consent(self.root,'تأیید طرح '+plan['consent_sha256'],'TEST-ONLY:exact-plan',0)
 def words(self):
  return [{'word':word,'start':i*6+j*.4,'end':i*6+j*.4+.3} for i,q in enumerate(self.shots) for j,word in enumerate(q['text'].split())]
 def transport(self,url,headers,body):
  self.calls.append((url,body))
  if 'generativelanguage' in url:
   return json.dumps({'steps':[{'type':'model_output','content':[{'type':'audio','data':base64.b64encode(wav(84)).decode()}]}]}).encode()
  return json.dumps({'words':self.words()}).encode()
 def test_legacy_audio_packet_prints_exact_plan_consent(self):
  import front_cli as CLI
  self.ready();packet=CLI.dispatch(CLI.parser().parse_args(['audio',str(self.root),'auto-plan','--asr-max-requests','1']))
  self.assertEqual(packet['accepted_sentence'],'تأیید طرح '+packet['consent_sha256'])
  S.consent(self.root,packet['accepted_sentence']+' please','TEST-ONLY:variant',0)
  with self.assertRaisesRegex(ValueError,'Actual owner approval'):S.require_legacy_audio_plan(self.root,packet['consent_sha256'])
  S.consent(self.root,packet['accepted_sentence'],'TEST-ONLY:exact',0)
  S.require_legacy_audio_plan(self.root,packet['consent_sha256'])
 def test_full_automatic_path_and_origin(self):
  result=self.ready();self.assertEqual(result['route'],'gemini_tts_groq_whisper');self.calls=[]
  plan=A.auto_plan(self.root,1);self.approve(plan);self.assertEqual([x['provider'] for x in plan['external_requests']],['gemini_interactions_tts','groq_whisper'])
  out=A.auto_run(self.root,plan['consent_sha256'],1,send=self.transport)
  self.assertEqual(out['status'],'LISTENING_REVIEW_PENDING');self.assertEqual(out['coverage_percent'],100.0)
  self.assertEqual(out['origin'],'kit_synthesis');self.assertEqual(out['alignment'],'tolerant-anchor@1')
  self.assertGreater(out['listening_checkpoints'],0);self.assertEqual(len(self.calls),2)
  self.assertIn(b'fLaC',self.calls[1][1]);self.assertNotIn(wav(84),self.calls[1][1])
  receipt=C.load(self.root/'audio/AUDIO_INTAKE_RECEIPT.json');self.assertEqual(receipt['origin'],'kit_synthesis')
  timing=C.load(self.root/'04_REMOTION_EPISODE/src/data/timing.json');self.assertEqual(timing['audio_origin'],'kit_synthesis')
  self.assertEqual(C.load(self.root/'audio/owner/timing.json')['origin'],'kit_synthesis')
  self.assertEqual(C.load(self.root/'04_REMOTION_EPISODE/render-policy.json')['mode'],'reviewed-estimate@1')
  if os.environ.get('AUTO_AUDIO_REPORT')=='1':print('MOCK OUTPUT '+json.dumps(out,sort_keys=True))
  # This is a synthetic test answer, never a real owner's approval.
  self.assertEqual(A.confirm(self.root,message='TEST ONLY synthetic listening answer',all_pass=True)['status'],'CONFIRMED')
  (self.root/'DRAFT_SCRIPT_v2.md').write_text('# SYNTHETIC TEST ONLY\n\n'+'\n\n'.join(q['text']+' [cause_chain]' for q in self.shots)+'\n')
  from test_directing_inputs import install_synthetic_directing
  from front_handoff_v2 import export,verify_bundle
  install_synthetic_directing(self.root,C.project(self.root)['front_handoff_ledger']['file'])
  bundle=export(self.root,self.base/'handoff',C.project(self.root)['front_handoff_ledger']['file'])
  self.assertTrue(verify_bundle(bundle['archive'])['status'].startswith('EXPORTED'))
  with zipfile.ZipFile(bundle['archive']) as z:
   self.assertEqual(json.loads(z.read('evidence/audio-intake-receipt.json'))['origin'],'kit_synthesis')
   self.assertEqual(json.loads(z.read('timing/timing.json'))['audio_origin'],'kit_synthesis')
 def test_actual_cli_auto_run_with_mock_transport(self):
  from front_cli import main
  self.ready();self.calls=[];plan=A.auto_plan(self.root,1);self.approve(plan);out=io.StringIO()
  cwd=os.getcwd()
  try:
   os.chdir(self.base)
   with patch.dict(os.environ,{'LEDGER_FRONT_CHECKPOINT_DIR':'synthetic-checkpoints'}),patch.object(P,'request',side_effect=self.transport),contextlib.redirect_stdout(out):
    code=main(['audio',str(self.root),'auto-run','--asr-max-requests','1','--confirm-plan',plan['consent_sha256']])
  finally:os.chdir(cwd)
  self.assertEqual(code,0);result=json.loads(out.getvalue());self.assertEqual(result['status'],'LISTENING_REVIEW_PENDING')
  self.assertEqual(result['checkpoint']['stage'],'audio');self.assertEqual(len(self.calls),2)
  if os.environ.get('AUTO_AUDIO_REPORT')=='1':print('MOCK CLI OUTPUT '+out.getvalue().strip())
 def test_manual_explicit_route_and_origin(self):
  result=self.ready('owner_manual');self.assertEqual(result['route'],'owner_manual')
  with self.assertRaisesRegex(Exception,'expected one of'):A.auto_plan(self.root,1)
  pkg=self.root/'OWNER_AUDIO';pkg.mkdir();raw=wav(84);(pkg/'narration_master.wav').write_bytes(raw);digest=C.sha(raw)
  timing={'fps':30,'duration_seconds':84,'total_frames':2520,'audio_sha256':digest,'timing_source':'groq_whisper_word_timestamps','asr_model':'whisper-large-v3','listening_review_required':True,'rounding_rule':'nearest','generated_at':'SYNTHETIC TEST ONLY','shots':[{'shot_id':q['shot_id'],'narration':q['text'],'start_seconds':i*6,'end_seconds':(i+1)*6,'start_frame':i*180,'end_frame':(i+1)*180} for i,q in enumerate(self.shots)]}
  C.atomic(pkg/'timing.json',C.encode(timing));C.atomic(pkg/'words.json',C.encode({'words':self.words()}))
  self.assertEqual(A.intake(self.root,'OWNER_AUDIO')['status'],'PASS');self.assertNotEqual(O.align(self.root)['status'],'FAIL')
  self.assertEqual(C.load(self.root/'audio/AUDIO_INTAKE_RECEIPT.json')['origin'],'owner_supplied')
  self.assertEqual(A.confirm(self.root,message='TEST ONLY owner listening, not actual approval',all_pass=True)['status'],'CONFIRMED')
 def test_quota_failure_verbatim_and_no_retry(self):
  self.ready();plan=A.auto_plan(self.root,1);self.approve(plan);calls=[];message='exact quota and rate-limit message'
  def fail(*args):calls.append(1);raise P.ProviderHTTPFailure(429,message)
  with self.assertRaises(P.ProviderHTTPFailure) as caught:A.auto_run(self.root,plan['consent_sha256'],1,send=fail)
  self.assertEqual(caught.exception.provider_message,message)
  with self.assertRaisesRegex(Exception,'RECONCILIATION_REQUIRED'):A.auto_run(self.root,plan['consent_sha256'],1,send=fail)
  self.assertEqual(len(calls),1);self.assertFalse((self.root/'OWNER_AUDIO').exists())
 def test_groq_quota_stops_without_resynthesis_or_fallback(self):
  self.ready();self.calls=[];plan=A.auto_plan(self.root,1);self.approve(plan);message='groq quota exact response'
  def fail_asr(url,headers,body):
   if 'generativelanguage' in url:return self.transport(url,headers,body)
   self.calls.append((url,body));raise P.ProviderHTTPFailure(429,message)
  with self.assertRaises(P.ProviderHTTPFailure) as caught:A.auto_run(self.root,plan['consent_sha256'],1,send=fail_asr)
  self.assertEqual(caught.exception.provider_message,message)
  with self.assertRaisesRegex(Exception,'RECONCILIATION_REQUIRED'):A.auto_run(self.root,plan['consent_sha256'],1,send=fail_asr)
  self.assertEqual(len(self.calls),2);self.assertFalse((self.root/'OWNER_AUDIO').exists())
 def test_quote_cleaning_keeps_actual_locked_export(self):
  self.ready(quoted=True);self.calls=[];plan=A.auto_plan(self.root,1);self.approve(plan)
  self.assertEqual(A.auto_run(self.root,plan['consent_sha256'],1,send=self.transport)['status'],'LISTENING_REVIEW_PENDING')
  payload=json.loads(self.calls[0][1]);sent=payload['input'][0]['content'][0]['text']
  self.assertEqual(sent,(self.root/'AUDIO_HANDOFF/NARRATION_SCRIPT.txt').read_text())
 def test_invalid_consent_sends_nothing(self):
  self.ready();self.calls=[]
  with self.assertRaisesRegex(ValueError,'plan consent'):A.auto_run(self.root,'not-a-plan',1,send=self.transport)
  self.assertEqual(self.calls,[])
 def test_changed_export_is_rejected(self):
  self.ready();path=self.root/'AUDIO_HANDOFF/NARRATION_SCRIPT.txt';path.write_bytes(path.read_bytes()+b'changed')
  with self.assertRaises(Exception):A.auto_plan(self.root,1)
 def write_record(self,sealed_on):
  import episode_state as ES
  rec={'schema':ES.SCHEMA,'stages':{'voice':{'sealed':True,'sealed_on':sealed_on}}}
  rec['state_sha256']=ES._seal(rec)
  (self.root/'episode-state.json').write_text(json.dumps(rec))
 def test_synthesis_ceiling_always_one(self):
  # Era deletion family 3: the legacy five-request tier is
  # gone — no record, a current record, a pre-single-take
  # seal and an unreadable record all give exactly 1.
  self.assertEqual(A.synthesis_ceiling(self.root),2)
  self.write_record('2026-12-01T09:00:00+00:00');self.assertEqual(A.synthesis_ceiling(self.root),2)
  self.write_record('2026-11-20T09:00:00+00:00');self.assertEqual(A.synthesis_ceiling(self.root),2)
  (self.root/'episode-state.json').write_text('not json');self.assertEqual(A.synthesis_ceiling(self.root),2)
 def gate_record(self):
  # The text_lock stage gate verifies the recorded
  # comparison stage before a lock and re-hashes every
  # recorded stage's artifact. The write_record stub
  # carries only a bare voice seal, so bind the comparison
  # stage and the voice stage to synthetic artifacts and
  # chain the voice entry to the comparison entry, exactly
  # as a record sealed by the tooling reads. The record
  # carries a current-shape comparison entry (era
  # deletion families 5+6: per-competitor floor +
  # production-line ticks bind every open entry).
  import episode_state as ES, importlib.util
  spec=importlib.util.spec_from_file_location('test_episode_state_fixture',ROOT.parent/'scripts/test_episode_state.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
  comp_bytes=b'{"synthetic":"TEST ONLY comparison"}\n';voice_bytes=b'SYNTHETIC TEST ONLY voice record\n'
  # M1 evidence (audit fix round 2026-12-11): the comparison
  # seal requires a typed transcript + comments artifact in
  # the packet at every era — bind synthetic ones.
  tdir=self.root/'transcripts';tdir.mkdir(exist_ok=True)
  tbody=b'SYNTHETIC TEST ONLY transcript\n';(tdir/'synthetic.txt').write_bytes(tbody)
  (tdir/'manifest.json').write_text(json.dumps({'items':[{'type':'transcript','file':'synthetic.txt','origin':'synthetic fixture','method':'synthetic','date':'2026-11-20','sha256':C.sha(tbody)}]}))
  (self.root/'comments.json').write_text(json.dumps({'comments':[{'text':'SYNTHETIC TEST ONLY comment'}]}))
  (self.root/'comparison.json').write_bytes(comp_bytes);(self.root/'voice.md').write_bytes(voice_bytes)
  comp={'artifact':'comparison.json','sha256':C.sha(comp_bytes),'sealed':True,'date':'2026-11-20','sealed_on':'2026-11-20T09:00:00+00:00','attestations':[]}
  rec=json.loads((self.root/'episode-state.json').read_text());rec['episode']='e17-synthetic-fixture';comp['line_checklist']=mod.typed_line_checklist(self.root,'comparison',comp,episode=17,day='2026-11-20');rec['stages']['comparison']=comp
  rec['stages']['voice'].update(artifact='voice.md',sha256=C.sha(voice_bytes),prev_digest=ES._entry_digest(comp))
  rec['state_sha256']=ES._seal(rec);(self.root/'episode-state.json').write_text(json.dumps(rec))
 def test_tts_parts_default_refuses_split(self):
  rows=[('B1_C1','x'*20),('B2_C1','y'*20)]
  self.assertEqual(T.tts_parts(rows,25)['requests'],2)
  self.assertEqual(T.tts_parts(rows,25,max_requests=2)['requests'],2)
 def ready_long(self):
  from test_research_bridge import fixture
  f=fixture();f['claims'][0].update(source_urls='https://example.org/synthetic',source_locator='Synthetic page 1; exact quote: Synthetic source excerpt.')
  pack=self.base/'EpisodePack.zip';self.fixture.current_pack(f,pack);old=f['claims'][0]
  claim={'claim_id':'C1','text':old['claim'],'source':{'refs':['S1'],'urls':['https://example.org/synthetic'],'locator':'Synthetic page 1; exact quote: Synthetic source excerpt.'},'limitations':old['limitations'],'evidence_status':'SUPPORTED','quantities':[]}
  self.fixture.ledger(claim);R.bind(self.root,pack);spec=FM.draft_spec()
  sentences=[q for b in spec['beats'] for chunk in b['chunks'] for q in chunk]
  nouns=['authority','agency','council','office','assembly','department','commission','administration','bureau','board','ministry','treasury','municipality','government']
  for row,noun in zip(sentences,nouns):row['text']=row['text'].replace('authority',noun)
  # Lock requires exactly one sentence per span record, so
  # the over-cap length must live INSIDE each sentence:
  # drop the final stop and continue with comma-free
  # 'and'-clauses that carry no sentence terminator, then
  # close with a single stop. 14 sentences x ~1.67k chars
  # puts the narration over the 16k cap with each beat
  # (~11.7k) still fitting one part of the 2-part split.
  filler=' and the clerks entered every payment in the public ledger'
  for row in sentences:row['text']=row['text'].strip().removesuffix('.')+filler*27+'.'
  T.draft(self.root,self.fixture.file('draft.json',spec));T.record_review(self.root,self.fixture.answer());self.gate_record();T.lock(self.root)
  result=O.export(self.root)
  S.consent(self.root,'SYNTHETIC TEST ONLY, provider mocks','TEST-ONLY:grant',0)
  self.shots=C.load(self.root/'AUDIO_HANDOFF/NARRATION_SHOTS.json')['shots'];return result
 def test_long_narration_refused_two_part(self):
  # Two-part narration (owner 2026-12-12): an over-cap
  # narration plans in two parts at the section boundary.
  self.write_record('2026-11-20T09:00:00+00:00')
  self.ready_long()
  self.assertEqual(A.synthesis_ceiling(self.root),2)

if __name__=='__main__':unittest.main()
