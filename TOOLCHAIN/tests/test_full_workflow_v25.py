"""Capability regression tests. Synthetic transports only; never provider acceptance."""
import base64, contextlib, hashlib, io, json, os, sys, tempfile, unittest, urllib.error
from pathlib import Path
from unittest.mock import Mock, patch
ROOT=Path(__file__).resolve().parents[1]
sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT),str(ROOT/'tests'),str(ROOT/'SYSTEM/scripts/python')]
from audioflow import providers as p, workflow as w, core as c, cli
from phase1_audio_helpers import wav
import kit
from SYSTEM import manager as M

class FullWorkflow(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
  self.cfg={'provider':'gemini_interactions_tts','model':'gemini-3.8-flash-tts','voice':'Charon','style':'Investigative, conversational','api_key_env':'GEMINI_API_KEY','max_characters_per_request':1000}
 def opener(self,raw):
  op=Mock();op.open.return_value=io.BytesIO(raw);return op
 def test_gemini_default_transport_not_quarantined(self):
  audio=wav(1,24000);raw=json.dumps({'steps':[{'type':'model_output','content':[{'type':'audio','data':base64.b64encode(audio).decode()}]}]}).encode();op=self.opener(raw)
  with patch('urllib.request.build_opener',return_value=op):result=p.gemini_tts('Exact words.',self.cfg,'SYNTHETIC-NOT-A-KEY')
  self.assertEqual(result,audio);self.assertEqual(op.open.call_count,1)
  req=op.open.call_args.args[0];body=json.loads(req.data)
  self.assertEqual(req.full_url,'https://generativelanguage.googleapis.com/v1beta/interactions')
  self.assertEqual(req.get_header('X-goog-api-key'),'SYNTHETIC-NOT-A-KEY')
  self.assertEqual(body['model'],self.cfg['model']);self.assertEqual(body['generation_config']['speech_config'],[{'voice':'Charon'}])
  content=body['input'][0]['content'][0];self.assertEqual(content['text'],'Exact words.')
  self.assertEqual(content['annotations'],[{'type':'speech_metadata','style':self.cfg['style']}])
 def test_gemini_default_transport_no_hidden_retry(self):
  op=Mock();op.open.side_effect=urllib.error.URLError('secret private provider detail')
  with patch('urllib.request.build_opener',return_value=op),self.assertRaises(p.Blocked) as cm:p.gemini_tts('Exact.',self.cfg,'SYNTHETIC')
  self.assertEqual(op.open.call_count,1);self.assertNotIn('private',str(cm.exception))
 def test_transport_http_error_no_hidden_retry(self):
  op=Mock();op.open.side_effect=urllib.error.HTTPError('https://synthetic.invalid',429,'secret',{},None)
  with patch('urllib.request.build_opener',return_value=op),self.assertRaisesRegex(p.Blocked,'429'):p.request('https://synthetic.invalid',{},b'{}')
  self.assertEqual(op.open.call_count,1)
 def test_transport_response_bound(self):
  with patch('urllib.request.build_opener',return_value=self.opener(b'12345')),self.assertRaisesRegex(p.Blocked,'safety limit'):p.request('https://synthetic.invalid',{},b'',max_bytes=4)
 def test_redirect_not_allowed(self):
  with self.assertRaises(p.Blocked):p.NoRedirect().redirect_request(None,None,302,'',{},'https://synthetic.invalid')
 def test_openai_default_adapter_remains_available(self):
  audio=self.root/'a.wav';audio.write_bytes(wav(1));op=self.opener(b'{"words":[{"word":"Hello","start":0,"end":0.5}]}')
  with patch('urllib.request.build_opener',return_value=op):words=p.openai_words(audio,{'model':'whisper-1'},'en','SYNTHETIC')
  req=op.open.call_args.args[0];self.assertEqual(req.full_url,'https://api.openai.com/v1/audio/transcriptions');self.assertIn(b'whisper-1',req.data);self.assertIn(b'timestamp_granularities[]',req.data);self.assertEqual(words[0]['word'],'Hello')
 def test_invalid_gemini_wav_never_fabricated(self):
  op=self.opener(b'{"steps":[{"type":"model_output","content":[{"type":"audio","data":"eA=="}]}]}')
  with patch('urllib.request.build_opener',return_value=op),self.assertRaises(p.Blocked):p.gemini_tts('Exact.',self.cfg,'SYNTHETIC')
 def test_youtube_cache_miss_reaches_original_adapter(self):
  sys.path.insert(0,str(ROOT/'SYSTEM/scripts/python/research/TOOLS/youtube-outlier-research-v1.10.1/src'))
  from yt_outlier.api import YouTubeAPI
  from yt_outlier.db import Database
  from yt_outlier.quota import SAFE_QUOTA_COSTS
  class Response:
   status_code=200;ok=True;content=b'{}';text='error'
   def json(self):return {'items':[]}
  session=Mock();session.get.return_value=Response()
  db=Database(str(self.root/'youtube.db'));db.schema_path=ROOT/'SYSTEM/assets/research/TOOLS/youtube-outlier-research-v1.10.1/schema.sql';db.init()
  cfg={'cache':{k:1 for k in ['search_ttl_hours','metadata_ttl_hours','channel_ttl_hours','playlist_ttl_hours','captions_ttl_hours']},'quota':{'search_daily_limit':100,'search_safety_reserve':5,'general_daily_limit':10000,'general_daily_budget':9000,'general_safety_reserve':1000,'costs':dict(SAFE_QUOTA_COSTS)},'runtime':{'max_retries':0,'backoff_base_seconds':0,'request_timeout_seconds':1}}
  with patch.dict(os.environ,{'YOUTUBE_API_KEY':'SYNTHETIC'}):
   api=YouTubeAPI(db,cfg,session);api.search(part='snippet',q='history',type='video');api.search(part='snippet',q='history',type='video')
  self.assertEqual(session.get.call_count,1)
 def test_provisional_episode_research_still_required(self):
  (self.root/'OFFLINE_AUTHORING.json').write_text('{}')
  with patch.object(w,'channel_project',return_value=None),patch('research_stage.require_project_ready',side_effect=ValueError('RESEARCH REQUIRED')) as research,patch.object(w,'make_plan') as plan,self.assertRaisesRegex(c.Blocked,'RESEARCH REQUIRED'):w.run({'root':self.root})
  research.assert_called_once_with(self.root);plan.assert_not_called()
 def test_adopted_channel_research_still_required(self):
  with patch.object(w,'channel_project',return_value={'channel_contract':True}),patch('research_stage.require_project_ready',side_effect=ValueError('RESEARCH REQUIRED')),patch.object(w,'make_plan') as plan,self.assertRaisesRegex(c.Blocked,'RESEARCH REQUIRED'):w.run({'root':self.root})
  plan.assert_not_called()
 def test_compact_is_projection_not_alternate_preflight(self):
  info={'selected_stage':'inputs','status':'READY','project':str(self.root),'source_integrity':{'status':'PASS','errors':['source warning']},'execution_context':{'status':'MISSING'},'execution_preflight':{'can_continue_local_authoring':True},'local_notices':['local warning']}
  value=kit.compact_report(info);self.assertEqual(value['notices'],['source warning','local warning']);self.assertTrue(value['local_authoring_possible']);self.assertEqual(value['media_acceptance'],'NOT_ASSESSED')
  info['status']='BLOCKED_SOURCE';self.assertFalse(kit.compact_report(info)['local_authoring_possible'])
 def test_compact_cli_preserves_blocked_exit(self):
  info={'selected_stage':'inputs','status':'BLOCKED_SOURCE','project':str(self.root),'source_integrity':{'status':'FAIL','errors':['broken']},'execution_context':{'status':'MISSING'},'execution_preflight':{},'local_notices':[]}
  with patch.object(sys,'argv',['kit','start',str(self.root),'--compact']),patch.object(kit,'inspect_project',return_value=info) as inspect,contextlib.redirect_stdout(io.StringIO()) as out:self.assertEqual(kit.main(),2)
  inspect.assert_called_once();self.assertEqual(json.loads(out.getvalue())['status'],'BLOCKED_SOURCE')
 def test_status_cli_writes_nothing(self):
  import project_workflow as W
  W.init(self.root,'host','story.md','SYNTHETIC',[],channel_contract=False,research_contract=False)
  def snapshot():return {p.relative_to(self.root).as_posix():p.read_bytes() if p.is_file() else None for p in self.root.rglob('*')}
  before=snapshot()
  with contextlib.redirect_stdout(io.StringIO()) as out:self.assertEqual(W.main(['status',str(self.root)]),0)
  result=json.loads(out.getvalue());self.assertTrue(result['read_only']);self.assertEqual(snapshot(),before);self.assertFalse((self.root/'.ledger/STATUS.json').exists())
 def test_current_voice_policy_not_removed(self):
  import client_profile
  self.assertEqual(client_profile.default()['narration']['voice'],'Charon')
 def test_start_preserves_full_workflow(self):
  text=(ROOT.parent/'README.md').read_text()+(ROOT.parent/'KB_PLAYBOOK.md').read_text();self.assertIn('Gemini',text);self.assertIn('candidate',text);self.assertIn('publish',text.lower());self.assertIn('--compact',text)
 def test_no_provider_quarantine_instructions(self):
  text=(ROOT.parent/'README.md').read_text().lower();self.assertNotIn('force an offline-only workflow.',text.replace('do not force an offline-only workflow.',''));self.assertNotIn('disable gemini',text)
 def test_current_preservation_manifest(self):
  release=json.loads((ROOT/'RELEASE.json').read_text());name=release.get('verification',{}).get('preservation','QUALITY/FULL_WORKFLOW_V25/PRESERVATION.json')
  d=json.loads((ROOT/name).read_text())
  removed=json.loads((ROOT/'QUALITY/TEMPLATE_PROFILES_V30_2/REMOVALS.json').read_text())['approved_removed']
  for name,h in d['unchanged'].items():
   if 'TOOLCHAIN/'+name in removed:
    self.assertFalse((ROOT/name).exists());continue
   self.assertEqual(hashlib.sha256(__import__('round2_parent').parent_bytes(name)).hexdigest(),h,name)
  for name,row in d['approved_changes'].items():
   if 'TOOLCHAIN/'+name in removed:
    self.assertFalse((ROOT/name).exists());continue
   self.assertEqual(hashlib.sha256(__import__('round2_parent').parent_bytes(name)).hexdigest(),row['after_sha256'],name)

if __name__=='__main__':unittest.main(verbosity=2)
