"""Project-neutral, offline AudioFlow contracts. Fake audio/transport, no live providers."""
import base64, copy, io, json, os, socket, subprocess, sys, tempfile, unittest, wave
from pathlib import Path
from unittest.mock import patch, Mock
ROOT=Path(__file__).resolve().parents[1]
sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT/'SYSTEM/scripts/python'));sys.path.insert(0,str(ROOT))
from audioflow import core as c, providers as p, workflow as w, cli
from phase1_audio_helpers import AudioFlow as AudioFlowFixture, wav, fixture_tts_audio

class AudioFlow(AudioFlowFixture):
 def test_generic_nonfinance(self):self.assertEqual(self.run_import()['status'],'REVIEW_PROPOSAL_ONLY')
 def test_pause_preserved(self):
  t=c.read_json(self.proposal()/'timing.proposed.json');self.assertEqual(t['spans'][0]['start_seconds'],.8);self.assertEqual(t['spans'][0]['end_seconds'],3.1);self.assertEqual(t['audio']['duration_seconds'],10)
 def test_decimal_not_stripped(self):
  cu=c.read_json(self.proposal()/'cues.proposed.json')['cues'];self.assertEqual(cu[0]['display'],'1.5');self.assertEqual(cu[0]['start_frame'],60)
  for literal in ['$2.5M','12.5kg','46.7%','1946–1955']:
   _,items=c.align_exact([{'shot_id':'x','narration':literal}],[{'word':literal,'start':1,'end':2}],3,{},30);self.assertEqual(items[0]['display'],literal)
 def test_all_outputs_unverified(self):
  folder=self.proposal();a=c.read_json(folder/'result.json');self.assertFalse(a['production_ready']);self.assertFalse(a['publish_ready']);self.assertEqual(a['alignment_status'],'UNVERIFIED');self.assertTrue(c.read_json(folder/'timing.proposed.json')['estimated'])
 def test_byte_identical_master(self):self.run_import();self.assertEqual((self.root/'.audioflow/master.wav').read_bytes(),self.audio.read_bytes())
 def test_fps_24(self):self.cfg['fps']=24;self.assertEqual(c.read_json(self.proposal()/'cues.proposed.json')['cues'][0]['start_frame'],48)
 def test_persian(self):
  rows=[{'shot_id':'الف','narration':'گیاه آب می‌خواهد.'}];words=[{'word':'گیاه','start':1,'end':2},{'word':'آب','start':2.1,'end':3},{'word':'می‌خواهد.','start':3.2,'end':4}]
  self.assertEqual(c.align_exact(rows,words,6,{},25)[0][0]['start_frame'],25)
 def test_cjk(self):
  rows=[{'shot_id':'a','narration':'植物需要水。'}];words=[{'word':'植物','start':1,'end':2},{'word':'需要','start':2,'end':3},{'word':'水','start':3,'end':4}]
  self.assertEqual(c.align_exact(rows,words,6,{},60)[0][0]['end_frame'],240)
 def test_numeric_alias_explicit(self):
  words=copy.deepcopy(self.words);words[2]['word']='one point five';a,b=c.align_exact(self.rows,words,10,{'1.5':'one point five'},30);self.assertEqual(b[0]['display'],'1.5');self.assertEqual(a[0]['narration'],self.rows[0]['narration'])
 def test_speech_numeric_mismatch_blocks(self):
  self.words[2]['word']='fifteen';self.bind()
  with self.assertRaisesRegex(c.Blocked,'differ'):self.run_import()
 def test_missing_word_blocks(self):
  self.words.pop();self.bind()
  with self.assertRaisesRegex(c.Blocked,'differ'):self.run_import()
 def test_qualitative_cue(self):
  self.cfg['cues']=[{'id':'water','shot_id':'seed','quote':'Plants need','display':'Water requirement'}];self.assertEqual(len(c.read_json(self.proposal()/'cues.proposed.json')['cues']),2)
 def test_explicit_cue_replaces_auto(self):
  self.cfg['cues']=[{'id':'volume','shot_id':'seed','quote':'1.5 liters','display':'1.5 L'}];self.assertEqual(len(c.read_json(self.proposal()/'cues.proposed.json')['cues']),1)
 def test_no_zero_length_words(self):
  self.words[0]['end']=.8
  with self.assertRaises(c.Blocked):c.validate_words(self.words,10)
 def test_no_overlapping_words(self):
  self.words[1]['start']=1
  with self.assertRaises(c.Blocked):c.validate_words(self.words,10)
 def test_no_nan_words(self):
  self.words[0]['start']=float('nan')
  with self.assertRaises(c.Blocked):c.validate_words(self.words,10)
 def test_words_inside_actual_duration(self):
  with self.assertRaises(c.Blocked):c.validate_words(self.words,2)
 def test_cross_span_word_blocks(self):
  with self.assertRaisesRegex(c.Blocked,'crosses'):c.align_exact([{'shot_id':'a','narration':'sun'},{'shot_id':'b','narration':'light'}],[{'word':'sunlight','start':1,'end':2}],4,{},30)
 def test_no_duplicate_ids(self):
  self.rows*=2
  with self.assertRaises(c.Blocked):self.project()
 def test_no_inline_key(self):
  self.cfg['api_key']='FAKE'
  with self.assertRaises(c.Blocked):self.project()
 def test_path_escape(self):
  self.cfg['spans_file']='../other.json'
  with self.assertRaises(c.Blocked):self.project()
 def test_symlink_input(self):
  link=self.root/'link.wav';link.symlink_to(self.audio)
  with self.assertRaises(c.Blocked):w.make_plan(self.project(),link)
 def test_symlink_source(self):
  (self.root/'link.json').symlink_to(self.root/'spans.json');self.cfg['spans_file']='link.json'
  with self.assertRaises(c.Blocked):self.project()
 def test_workspace_must_not_contain_source(self):
  self.cfg['workspace']='.'
  with self.assertRaises(c.Blocked):self.project()
 def test_language_injection_rejected(self):
  self.cfg['language']='en\r\ninject'
  with self.assertRaises(c.Blocked):self.project()
 def test_stitch_invalid_before_paid_call(self):
  self.cfg['stitch']['gap_ms']=-1
  with self.assertRaises(c.Blocked):self.project()
 def test_consent_required(self):
  pr,env,calls,send,plan,a=self.cloud()
  with self.assertRaisesRegex(c.Blocked,'consent'):w.run(pr,a,env,None,send)
  self.assertEqual(calls,[])
 def test_source_change_invalidates_plan(self):
  pr=self.project();plan=w.make_plan(pr,self.audio);self.rows[0]['narration']='New source.';pr=self.project()
  with self.assertRaisesRegex(c.Blocked,'consent'):w.run(pr,self.audio,confirm=plan['consent_sha256'])
 def test_words_change_invalidates_plan(self):
  pr=self.project();plan=w.make_plan(pr,self.audio);self.words[0]['start']=.9;self.bind()
  with self.assertRaisesRegex(c.Blocked,'consent'):w.run(pr,self.audio,confirm=plan['consent_sha256'])
 def test_changed_word_input_not_stale_cache(self):
  self.run_import();self.words[2]['word']='15';self.bind()
  with self.assertRaisesRegex(c.Blocked,'differ'):self.run_import()
 def test_import_requires_exact_audio_hash(self):
  c.atomic_json(self.root/'words.bound.json',{'audio_sha256':'bad','words':self.words})
  with self.assertRaisesRegex(c.Blocked,'exact master'):self.run_import()
 def test_missing_key_no_call(self):
  pr,env,calls,send,plan,a=self.cloud();env.write_text('')
  with self.assertRaisesRegex(c.Blocked,'credential'):w.run(pr,a,env,plan['consent_sha256'],send)
  self.assertEqual(calls,[])
 def test_env_cannot_be_artifact(self):
  pr,env,calls,send,plan,a=self.cloud();bad=pr['workspace']/'private.env';bad.parent.mkdir();bad.write_text(env.read_text())
  with self.assertRaisesRegex(c.Blocked,'outside'):w.run(pr,a,bad,plan['consent_sha256'],send)
 def test_env_no_shell(self):
  env=self.root/'PRIVATE.env';env.write_text('TOKEN=$(echo bad)')
  with self.assertRaisesRegex(c.Blocked,'shell'):c.read_private_env(env,{'TOKEN'})
 def test_env_no_eval(self):
  env=self.root/'PRIVATE.env';env.write_text('export TOKEN=bad')
  with self.assertRaises(c.Blocked):c.read_private_env(env,{'TOKEN'})
 def test_env_duplicate_blocks(self):
  env=self.root/'PRIVATE.env';env.write_text('TOKEN=a\nTOKEN=b')
  with self.assertRaises(c.Blocked):c.read_private_env(env,{'TOKEN'})
 def test_no_env_read_for_local_import(self):
  pr=self.project();plan=w.make_plan(pr,self.audio)
  self.assertEqual(w.run(pr,self.audio,self.root/'nonexistent',plan['consent_sha256'])['status'],'REVIEW_PROPOSAL_ONLY')
 def test_plan_no_key_values(self):
  pr,env,calls,send,plan,a=self.cloud();self.assertNotIn('FAKE_TEST_ONLY',json.dumps(plan))
 def test_asr_transport_request(self):
  pr,env,calls,send,plan,a=self.cloud();w.run(pr,a,env,plan['consent_sha256'],send)
  self.assertEqual(len(calls),1);self.assertIn(b'verbose_json',calls[0][2]);self.assertIn(b'timestamp_granularities[]',calls[0][2]);self.assertIn(b'whisper-1',calls[0][2]);self.assertNotIn(self.audio.read_bytes(),calls[0][2]);self.assertIn(b'fLaC',calls[0][2])
 def test_artifacts_never_contain_fake_key(self):
  pr,env,calls,send,plan,a=self.cloud();w.run(pr,a,env,plan['consent_sha256'],send)
  for f in pr['workspace'].rglob('*'):
   if f.is_file():self.assertNotIn(b'FAKE_TEST_ONLY',f.read_bytes())
 def test_asr_cache_no_repeat_charge(self):
  pr,env,calls,send,plan,a=self.cloud();w.run(pr,a,env,plan['consent_sha256'],send);w.run(pr,a,env,plan['consent_sha256'],send);self.assertEqual(len(calls),1)
 def test_provider_failure_no_fallback(self):
  pr,env,calls,send,plan,a=self.cloud()
  def fail(*args):raise c.Blocked('Provider failure')
  with self.assertRaises(c.Blocked):w.run(pr,a,env,plan['consent_sha256'],fail)
  self.assertFalse((pr['workspace']/'latest.json').exists());self.assertFalse((pr['workspace']/'run.lock').exists())
 def test_tts_request_verbatim(self):
  pr,env,calls,send,plan,a=self.cloud(True);w.run(pr,a,env,plan['consent_sha256'],send)
  # Phase 2 section 5: the request carries the SPOKEN form of the locked text (audioflow.spoken); the locked row keeps its digits.
  body=json.loads(calls[0][2]);self.assertEqual(self.rows[0]['narration'],'Plants need 1.5 liters.');self.assertEqual(body['input'][0]['content'][0]['text'],'Plants need one point five liters.');self.assertEqual(body['input'][0]['content'][0]['annotations'][0]['style'],'Calm');self.assertEqual(len(calls),1)
 def test_tts_cache_no_repeat_charge(self):
  pr,env,calls,send,plan,a=self.cloud(True);w.run(pr,a,env,plan['consent_sha256'],send);w.run(pr,a,env,plan['consent_sha256'],send);self.assertEqual(len(calls),1);self.assertEqual(p.local_words.call_count,1)
 def test_tts_default_coherent_turn(self):
  self.rows.append({'shot_id':'next','narration':'Roots absorb water.'});self.assertEqual(len(c.tts_turns(self.project())),1)
 def test_tts_group_order_blocks(self):
  self.cfg['tts']['turn_groups']=[['missing']]
  with self.assertRaises(c.Blocked):w.make_plan(self.project())
 def test_tts_oversize_no_call(self):
  self.cfg['tts']['max_characters_per_request']=1
  with self.assertRaises(c.Blocked):w.make_plan(self.project())
 def test_tts_missing_model_no_call(self):
  self.cfg['tts']['model']=''
  with self.assertRaises(c.Blocked):w.make_plan(self.project())
 def test_tts_invalid_pcm_response(self):
  with self.assertRaisesRegex(c.Blocked,'valid PCM'):p.gemini_tts('text',self.cfg['tts'],'FAKE',lambda *args:b'{"steps":[]}')
 def test_tts_no_pcm_guess(self):
  body=c.canonical({'steps':[{'type':'model_output','content':[{'type':'audio','data':base64.b64encode(b'raw pcm without header').decode()}]}]})
  with self.assertRaises(c.Blocked):p.gemini_tts('text',self.cfg['tts'],'FAKE',lambda *args:body)
 def test_stitch_records_explicit_gap(self):
  self.rows.append({'shot_id':'second','narration':'Water.'});self.cfg['tts']['turn_groups']=[['seed'],['second']];self.cfg['stitch']['gap_ms']=125;pr=self.project()
  with patch.object(p,'gemini_tts',side_effect=fixture_tts_audio(wav(1))):
   raw,record=w.synthesize(pr,{'GEMINI_API_KEY':'FAKE'},Mock())
  self.assertEqual(record['chunks'][1]['start_sample'],9000);self.assertEqual(record['crossfade_ms'],0);self.assertFalse(record['speed_change'])
 def test_mismatched_pcm_blocks(self):
  self.rows.append({'shot_id':'second','narration':'Water.'});self.cfg['tts']['turn_groups']=[['seed'],['second']];pr=self.project()
  with patch.object(p,'gemini_tts',side_effect=fixture_tts_audio([wav(1),wav(1,16000)])),self.assertRaisesRegex(c.Blocked,'resampling'):w.synthesize(pr,{'GEMINI_API_KEY':'FAKE'},Mock())
 def test_frozen_master_changed_blocks(self):
  self.run_import();self.audio.write_bytes(wav(12));self.bind()
  with self.assertRaisesRegex(c.Blocked,'Frozen master'):self.run_import()
 def test_stale_lock_blocks(self):
  pr=self.project();pr['workspace'].mkdir();(pr['workspace']/'run.lock').write_text('')
  with self.assertRaisesRegex(c.Blocked,'lock'):self.run_import()
 def test_local_model_no_download(self):
  self.cfg['alignment']={'provider':'faster_whisper_local','model_path':'unavailable'}
  with self.assertRaisesRegex(c.Blocked,'no automatic download'):w.make_plan(self.project(),self.audio)
 def test_cloud_other_model_blocks(self):
  self.cfg['alignment']={'provider':'openai_whisper','model':'other-model'}
  with self.assertRaisesRegex(c.Blocked,'whisper-1'):self.project()
 def test_cloud_no_word_response_blocks(self):
  with self.assertRaisesRegex(c.Blocked,'no valid word'):p.openai_words(self.audio,{'model':'whisper-1'},'auto','FAKE',lambda *a:b'{"text":"hello"}')
 def test_redirect_prohibited(self):
  with self.assertRaises(c.Blocked):p.NoRedirect().redirect_request(None,None,None,None,None,None)
 def test_install_diagnostic(self):
  from audioflow import remotion as r
  self.run_import();host=self.host();result=r.install_diagnostic(self.project(),host);self.assertFalse(result['publish_ready']);self.assertEqual(result['status'],'DIAGNOSTIC_DATA_INSTALLED_NOT_RENDERED')
  data=c.read_json(host/'src/data/timing.json');self.assertTrue(data['estimated']);self.assertEqual(data,c.read_json(host/'src/data/timing.estimated.json'));self.assertEqual(c.file_sha(host/'public'/data['audio']['file']),c.file_sha(self.audio))
  plan=c.read_json(host/'src/data/motion-plan.json');self.assertEqual(plan['windows']['Plants']['quantity_cues'][0]['first_frame'],60);self.assertEqual(plan['windows']['Plants']['attention'],[{'unchanged':True}])
 def test_install_protects_final_timing(self):
  from audioflow import remotion as r
  self.run_import();host=self.host();c.atomic_json(host/'src/data/timing.json',{'estimated':False})
  with self.assertRaisesRegex(c.Blocked,'overwrite timing'):r.install_diagnostic(self.project(),host,True)
 def test_install_needs_explicit_replace(self):
  from audioflow import remotion as r
  self.run_import();host=self.host();c.atomic_json(host/'src/data/timing.json',{'estimated':True})
  with self.assertRaises(c.Blocked):r.install_diagnostic(self.project(),host)
  self.assertEqual(r.install_diagnostic(self.project(),host,True)['alignment_status'],'UNVERIFIED')
 def test_install_does_not_silently_scale(self):
  from audioflow import remotion as r
  self.run_import();host=self.host();path=host/'src/data/motion-plan.json';plan=c.read_json(path);plan['windows']['Plants']['local_duration_frames']=500;c.atomic_json(path,plan)
  with self.assertRaisesRegex(c.Blocked,'replan'):r.install_diagnostic(self.project(),host)
  self.assertEqual(c.read_json(path),plan);self.assertFalse((host/'src/data/timing.json').exists())
 def test_install_preserves_review_owner(self):
  from audioflow import remotion as r
  self.run_import();host=self.host();path=host/'src/data/motion-plan.json';plan=c.read_json(path);plan['sample_approval']={'status':'APPROVED'};c.atomic_json(path,plan)
  with self.assertRaisesRegex(c.Blocked,'approval'):r.install_diagnostic(self.project(),host)
 def test_install_stale_proposal(self):
  from audioflow import remotion as r
  self.run_import();host=self.host();self.cfg['language']='fa'
  with self.assertRaisesRegex(c.Blocked,'stale'):r.install_diagnostic(self.project(),host)
 def test_install_rejects_edited_timings(self):
  from audioflow import remotion as r
  folder=self.proposal();path=folder/'timing.proposed.json';t=c.read_json(path);t['spans'][0]['start_seconds']=0;c.atomic_json(path,t)
  with self.assertRaisesRegex(c.Blocked,'identity'):r.install_diagnostic(self.project(),self.host())
 def test_install_fps_mismatch(self):
  from audioflow import remotion as r
  self.run_import();host=self.host();path=host/'src/data/meta.json';m=c.read_json(path);m['fps']=25;c.atomic_json(path,m)
  with self.assertRaisesRegex(c.Blocked,'FPS'):r.install_diagnostic(self.project(),host)
 def test_install_other_transitions_block(self):
  from audioflow import remotion as r
  self.run_import();host=self.host();c.atomic_json(host/'src/data/cinema.json',{'windows':{'Plants':{'transition_in':'dissolve','transition_frames':6}}})
  with self.assertRaisesRegex(c.Blocked,'cut/match-cut'):r.install_diagnostic(self.project(),host)
 def test_initialize_templates_not_secrets(self):
  root=self.root/'new';cli.initialize(root);self.assertFalse((root/'PRIVATE.env').exists());self.assertTrue((root/'PRIVATE.env.example').exists());self.assertEqual(c.read_json(root/'audio.project.json')['tts']['model'],'')
 def test_initialize_no_overwrite(self):
  with self.assertRaises(c.Blocked):cli.initialize(self.root)
 def test_js_rounding_half_up(self):self.assertEqual(c.jsround(2.5),3)
 def test_frozen_tts_stitch_change_blocks(self):
  pr,env,calls,send,plan,a=self.cloud(True);w.run(pr,a,env,plan['consent_sha256'],send);self.cfg['stitch']['gap_ms']=100;pr=self.project()
  with self.assertRaisesRegex(c.Blocked,'stitch settings'):w.make_plan(pr)
  self.assertEqual(len(calls),1)
 def test_local_backend_no_download_language_forwarded(self):
  import types
  model=self.root/'model';model.mkdir();seen={}
  class FakeModel:
   def __init__(self,path,**kw):seen.update(kw)
   def transcribe(self,audio,**kw):
    seen.update(kw);word=types.SimpleNamespace(word='گیاه',start=1,end=2)
    return [types.SimpleNamespace(words=[word])],None
  fake=types.ModuleType('faster_whisper');fake.WhisperModel=FakeModel
  with patch.dict(sys.modules,{'faster_whisper':fake}):result=p.local_words(self.audio,{'model_path':'model'},self.root,'fa')
  self.assertTrue(seen['local_files_only']);self.assertEqual(seen['language'],'fa');self.assertTrue(seen['word_timestamps']);self.assertEqual(result[0]['start'],1)
 def test_cloud_size_blocks_before_request(self):
  big=self.root/'big.wav'
  with big.open('wb') as f:f.truncate(25_000_001)
  send=Mock()
  with self.assertRaisesRegex(c.Blocked,'25 MB'):p.openai_words(big,{'model':'whisper-1'},'en','FAKE',send)
  send.assert_not_called()
 def test_manager_rejects_registered_private_source(self):
  from SYSTEM import manager
  root=self.root/'fake';(root/'SYSTEM').mkdir(parents=True);(root/'SYSTEM/.env').write_text('TOKEN=FAKE')
  c.atomic_json(root/'SYSTEM/modules.json',{'format':2,'managed_roots':['AI1_Research_Agent','AI2_Pipeline_Agent'],'files':[{'source':'SYSTEM/.env','targets':['AI2_Pipeline_Agent/keys.txt']}]})
  with self.assertRaisesRegex(ValueError,'Private'):manager.render(root)
 def test_manager_rejects_private_export_target(self):
  from SYSTEM import manager
  root=self.root/'fake';(root/'SYSTEM').mkdir(parents=True);(root/'SYSTEM/plain.txt').write_text('FAKE')
  c.atomic_json(root/'SYSTEM/modules.json',{'format':2,'managed_roots':['AI1_Research_Agent','AI2_Pipeline_Agent'],'files':[{'source':'SYSTEM/plain.txt','targets':['AI2_Pipeline_Agent/PRIVATE.env']}]})
  with self.assertRaisesRegex(ValueError,'Private'):manager.render(root)
 def test_invalid_cue_blocks_before_plan(self):
  self.cfg['cues']=[{'id':'bad','shot_id':'seed','quote':'invented','display':'99'}]
  with self.assertRaisesRegex(c.Blocked,'literal'):self.project()
 def test_install_rolls_back_failed_write(self):
  from audioflow import remotion as r
  self.run_import();host=self.host();planpath=host/'src/data/motion-plan.json';original=planpath.read_bytes();write=r.atomic_json
  def fail(path,value,*args,**kwargs):
   if Path(path)==planpath:raise OSError('Synthetic write failure')
   return write(path,value,*args,**kwargs)
  with patch.object(r,'atomic_json',side_effect=fail),self.assertRaises(OSError):r.install_diagnostic(self.project(),host)
  self.assertEqual(planpath.read_bytes(),original);self.assertFalse((host/'src/data/timing.json').exists());self.assertFalse(list((host/'public/audio').glob('*')))
 def test_install_diagnostic_audio_not_silently_wired(self):
  from audioflow import remotion as r
  self.run_import();host=self.host();result=r.install_diagnostic(self.project(),host)
  self.assertIn('No automatic host source rewrite',result['draft_audio']);self.assertFalse((host/'src/Episode.tsx').exists())
  text=(host/'src/AudioFlowDiagnosticNarration.tsx').read_text();self.assertIn("if (final) throw",text);self.assertIn("t.estimated !== true",text);self.assertNotIn('playbackRate',text)
 def test_cli_sanitizes_unexpected_provider_error(self):
  pr,env,calls,send,plan,a=self.cloud();err=io.StringIO()
  with patch.object(cli,'run',side_effect=RuntimeError('FAKE_PRIVATE_VALUE')),patch('sys.stderr',err):
   code=cli.main(['run','--project',str(pr['path']),'--audio',str(a),'--env-file',str(env),'--confirm-plan',plan['consent_sha256']])
  self.assertEqual(code,1);self.assertNotIn('FAKE_PRIVATE_VALUE',err.getvalue());self.assertIn('BLOCKED',err.getvalue())
 # v13.26: bounded regression controls for four independently reproduced audit findings.
 def local_model_fixture(self):
  folder=self.root/'model';folder.mkdir();(folder/'model.bin').write_bytes(b'Synthetic model identity A; not executable')
  self.cfg['alignment']={'provider':'faster_whisper_local','model_path':'model'}
  return folder
 def test_truncated_pcm_import_rejected_without_rewriting(self):
  raw=wav(10)[:44+16000];self.audio.write_bytes(raw);self.bind()
  with self.assertRaisesRegex(c.Blocked,'incomplete'):self.run_import()
  self.assertEqual(self.audio.read_bytes(),raw);self.assertFalse((self.root/'.audioflow/audio-lock.json').exists());self.assertFalse((self.root/'.audioflow/latest.json').exists())
 def test_legacy_locked_truncated_master_revalidated(self):
  pr=self.project();pr['workspace'].mkdir();raw=wav(10)[:44+16000];self.audio.write_bytes(raw);self.bind();(pr['workspace']/'master.wav').write_bytes(raw)
  c.atomic_json(pr['workspace']/'audio-lock.json',{'file':'master.wav','audio_sha256':c.sha(raw),'source_sha256':pr['source_sha256'],'origin':'imported','duration_seconds':10,'sample_rate':8000,'channels':1,'sample_width':2})
  with self.assertRaisesRegex(c.Blocked,'incomplete'):self.run_import()
  self.assertEqual((pr['workspace']/'master.wav').read_bytes(),raw);self.assertFalse((pr['workspace']/'latest.json').exists())
 def test_truncated_pcm_tts_response_rejected(self):
  raw=wav(10)[:44+16000];payload={'steps':[{'type':'model_output','content':[{'type':'audio','data':base64.b64encode(raw).decode()}]}]}
  with self.assertRaisesRegex(c.Blocked,'valid PCM'):p.gemini_tts('Synthetic text',self.cfg['tts'],'FAKE_ONLY',lambda *a:c.canonical(payload))
 def test_pcm_frame_count_checked_even_with_correct_outer_riff_size(self):
  raw=bytearray(wav(10)[:44+16000]);raw[4:8]=(len(raw)-8).to_bytes(4,'little');self.audio.write_bytes(raw)
  with self.assertRaisesRegex(c.Blocked,'sample frames are incomplete'):c.probe_audio(self.audio)
  self.assertEqual(self.audio.read_bytes(),raw)
 def test_incomplete_multichannel_pcm_frame_rejected(self):
  raw=bytearray(wav(1,channels=2)[:44+5]);raw[4:8]=(len(raw)-8).to_bytes(4,'little');raw[40:44]=(5).to_bytes(4,'little')
  with self.assertRaisesRegex(c.Blocked,'trailing sample frame'):c.pcm_wav_info(bytes(raw))
 def test_corrupted_tts_cache_pcm_is_revalidated(self):
  pr=self.project()
  with patch.object(p,'gemini_tts',side_effect=fixture_tts_audio(wav(10))):w.synthesize(pr,{'GEMINI_API_KEY':'FAKE_ONLY'},lambda *a:b'')
  cached=next(pr['workspace'].glob('tts-cache/*/*.wav'));raw=cached.read_bytes()[:44+16000];cached.write_bytes(raw)
  meta=c.read_json(cached.with_suffix('.json'));meta['audio_sha256']=c.sha(raw);c.atomic_json(cached.with_suffix('.json'),meta)
  with patch.object(p,'gemini_tts') as paid,self.assertRaisesRegex(c.Blocked,'incomplete'):w.synthesize(pr,{'GEMINI_API_KEY':'FAKE_ONLY'},lambda *a:b'')
  paid.assert_not_called()
 def test_unsigned_8bit_silence_is_128_and_turn_samples_unchanged(self):
  self.rows.append({'shot_id':'next','narration':'Water.'});self.cfg['tts']['turn_groups']=[['seed'],['next']];self.cfg['stitch']['gap_ms']=125
  for channels in [1,2]:
   with self.subTest(channels=channels):
    blob=io.BytesIO()
    with wave.open(blob,'wb') as a:a.setnchannels(channels);a.setsampwidth(1);a.setframerate(8000);a.writeframes(b'\x81'*8000*channels)
    self.cfg['workspace']='.audioflow-8bit-'+str(channels)
    with patch.object(p,'gemini_tts',side_effect=fixture_tts_audio(blob.getvalue())):out,record=w.synthesize(self.project(),{'GEMINI_API_KEY':'FAKE_ONLY'},lambda *a:b'')
    with wave.open(io.BytesIO(out),'rb') as a:pcm=a.readframes(a.getnframes());self.assertEqual(a.getnframes(),17000)
    self.assertEqual(pcm[:8000*channels],b'\x81'*8000*channels);self.assertEqual(pcm[8000*channels:9000*channels],b'\x80'*1000*channels);self.assertEqual(pcm[9000*channels:],b'\x81'*8000*channels)
    self.assertEqual(record['chunks'][1]['start_sample'],9000)
 def test_signed_pcm_silence_is_zero_without_conversion(self):
  self.rows.append({'shot_id':'next','narration':'Water.'});self.cfg['tts']['turn_groups']=[['seed'],['next']];self.cfg['stitch']['gap_ms']=125
  for width in [2,3,4]:
   with self.subTest(width=width):
    blob=io.BytesIO()
    with wave.open(blob,'wb') as a:a.setnchannels(2);a.setsampwidth(width);a.setframerate(8000);a.writeframes(b'\x01'*(8000*2*width))
    self.cfg['workspace']='.audioflow-width-'+str(width)
    with patch.object(p,'gemini_tts',side_effect=fixture_tts_audio(blob.getvalue())):out,_=w.synthesize(self.project(),{'GEMINI_API_KEY':'FAKE_ONLY'},lambda *a:b'')
    with wave.open(io.BytesIO(out),'rb') as a:pcm=a.readframes(a.getnframes());self.assertEqual(a.getsampwidth(),width)
    self.assertEqual(pcm[8000*2*width:9000*2*width],b'\x00'*(1000*2*width));self.assertEqual(pcm[:8000*2*width],b'\x01'*(8000*2*width))
 def test_import_file_identity_explicit_in_result(self):
  folder=self.proposal();record=c.read_json(folder/'result.json');self.assertEqual(record['alignment_inputs']['imported_words_sha256'],c.file_sha(self.root/'words.bound.json'));self.assertIsNone(record['alignment_inputs']['local_model_sha256'])
 def test_failed_new_import_cannot_install_old_latest(self):
  from audioflow import remotion as r
  self.run_import();self.words[2].update(word='15',start=2.2);self.bind();pr=self.project();plan=w.make_plan(pr,self.audio)
  with self.assertRaisesRegex(c.Blocked,'differ'):w.run(pr,self.audio,confirm=plan['consent_sha256'])
  host=self.host();before={p.relative_to(host):p.read_bytes() for p in host.rglob('*') if p.is_file()}
  with self.assertRaisesRegex(c.Blocked,'provenance is stale'):r.install_diagnostic(pr,host)
  self.assertEqual(before,{p.relative_to(host):p.read_bytes() for p in host.rglob('*') if p.is_file()});self.assertFalse((host/'.audioflow-backups').exists())
 def test_changed_import_without_rerun_blocks_install(self):
  from audioflow import remotion as r
  self.run_import();self.words[2]['start']=2.2;self.bind()
  with self.assertRaisesRegex(c.Blocked,'provenance is stale'):r.install_diagnostic(self.project(),self.host())
 def test_missing_current_import_blocks_install(self):
  from audioflow import remotion as r
  self.run_import();(self.root/'words.bound.json').unlink()
  with self.assertRaisesRegex(c.Blocked,'Cannot verify'):r.install_diagnostic(self.project(),self.host())
 def test_local_model_change_invalidates_consent_before_adapter(self):
  folder=self.local_model_fixture();pr=self.project();plan=w.make_plan(pr,self.audio);(folder/'model.bin').write_bytes(b'Synthetic B')
  with patch.object(p,'local_words') as adapter,self.assertRaisesRegex(c.Blocked,'consent'):w.run(pr,self.audio,confirm=plan['consent_sha256'])
  adapter.assert_not_called()
 def test_local_model_changed_content_invalidates_cache_and_result(self):
  folder=self.local_model_fixture();pr=self.project();plan=w.make_plan(pr,self.audio)
  with patch.object(p,'local_words',return_value=self.words) as adapter:
   first=w.run(pr,self.audio,confirm=plan['consent_sha256']);(folder/'model.bin').write_bytes(b'Synthetic B');plan2=w.make_plan(pr,self.audio);second=w.run(pr,self.audio,confirm=plan2['consent_sha256'])
  self.assertNotEqual(plan['consent_sha256'],plan2['consent_sha256']);self.assertEqual(adapter.call_count,2);self.assertNotEqual(first['proposal'],second['proposal']);self.assertNotEqual(first['alignment_inputs']['local_model_sha256'],second['alignment_inputs']['local_model_sha256'])
 def test_current_model_content_rechecked_at_install(self):
  from audioflow import remotion as r
  folder=self.local_model_fixture();pr=self.project();plan=w.make_plan(pr,self.audio)
  with patch.object(p,'local_words',return_value=self.words):w.run(pr,self.audio,confirm=plan['consent_sha256'])
  (folder/'model.bin').write_bytes(b'Synthetic B')
  with self.assertRaisesRegex(c.Blocked,'provenance is stale'):r.install_diagnostic(pr,self.host())
 def test_model_mutation_during_asr_rejects_cache_and_proposal(self):
  folder=self.local_model_fixture();pr=self.project();plan=w.make_plan(pr,self.audio)
  def mutate(*a):(folder/'model.bin').write_bytes(b'Synthetic B');return self.words
  with patch.object(p,'local_words',side_effect=mutate),self.assertRaisesRegex(c.Blocked,'during acquisition'):w.run(pr,self.audio,confirm=plan['consent_sha256'])
  self.assertFalse(list(pr['workspace'].glob('asr-cache/*.json')));self.assertFalse((pr['workspace']/'latest.json').exists())
 def test_unchanged_model_reuses_content_bound_cache(self):
  self.local_model_fixture();pr=self.project();plan=w.make_plan(pr,self.audio)
  with patch.object(p,'local_words',return_value=self.words) as adapter:
   first=w.run(pr,self.audio,confirm=plan['consent_sha256']);second=w.run(pr,self.audio,confirm=plan['consent_sha256'])
  self.assertEqual(adapter.call_count,1);self.assertEqual(first['proposal'],second['proposal'])
 def test_nested_model_files_bind_plan(self):
  folder=self.local_model_fixture();(folder/'tokenizer').mkdir();f=folder/'tokenizer/vocab.json';f.write_text('A');pr=self.project();first=w.make_plan(pr,self.audio);f.write_text('B');second=w.make_plan(pr,self.audio)
  self.assertNotEqual(first['local_model_sha256'],second['local_model_sha256'])
 def test_model_tree_symlink_rejected(self):
  folder=self.local_model_fixture();(folder/'alias.bin').symlink_to(folder/'model.bin')
  with self.assertRaisesRegex(c.Blocked,'symlinks'):w.make_plan(self.project(),self.audio)
 def test_empty_prepared_model_rejected(self):
  (self.root/'model').mkdir();self.cfg['alignment']={'provider':'faster_whisper_local','model_path':'model'}
  with self.assertRaisesRegex(c.Blocked,'actual local files'):w.make_plan(self.project(),self.audio)
 def test_old_proposal_without_current_input_provenance_rejected(self):
  from audioflow import remotion as r
  folder=self.proposal();record=c.read_json(folder/'result.json');record.pop('alignment_inputs');c.atomic_json(folder/'result.json',record)
  latest=c.read_json(self.root/'.audioflow/latest.json');latest['result_sha256']=c.file_sha(folder/'result.json');c.atomic_json(self.root/'.audioflow/latest.json',latest)
  with self.assertRaisesRegex(c.Blocked,'provenance is stale'):r.install_diagnostic(self.project(),self.host())
 def test_scope_has_no_episode_constants(self):
  files=list((ROOT/'SYSTEM/scripts/python/audioflow').glob('*.py'))
  for f in files:
   for forbidden in ['750M','Sadaltager','Pennsylvania','Highway Trust Fund','E1_'] :self.assertNotIn(forbidden,f.read_text())

if __name__=='__main__':unittest.main(verbosity=2)
