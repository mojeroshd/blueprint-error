"""Offline comment-route fixture. No network or real consent/provider data.
Run: python3 -B TOOLCHAIN/tests/probe/comment_collection_discovery.py
"""
import atexit, os, shutil, socket, sys, tempfile, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
def deny(*args, **kwargs): raise RuntimeError('Fixture forbids networking')
socket.socket.connect = socket.socket.connect_ex = socket.create_connection = socket.getaddrinfo = deny
sys.path.insert(0, str(ROOT / 'SYSTEM/scripts/python'))
from front_research import tool
source, _ = tool()
os.environ['YOUTUBE_API_KEY'] = 'fixture-only'

class Response:
 def __init__(self, status=200, data=None):
  self.status_code=status; self.content=b'{}'; self.text='fixture error'; self.headers={}
  self.data=data if data is not None else {'items':[]}
 def json(self): return self.data
class Session:
 def __init__(self, responses): self.responses=list(responses); self.calls=[]
 def get(self,*args,**kwargs):
  self.calls.append((args,kwargs)); return self.responses.pop(0)

class CommentsFixture(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.temp=tempfile.TemporaryDirectory(prefix='comments-fixture-');atexit.register(cls.temp.cleanup);cls.scratch=Path(cls.temp.name)/'tool';shutil.copytree(source,cls.scratch)
  sys.path.insert(0,str(cls.scratch/'src'))
  from yt_outlier.api import YouTubeAPI, YouTubeAPIError, QuotaBudgetExceeded
  from yt_outlier.db import Database
  from yt_outlier.quota import SAFE_QUOTA_COSTS
  cls.API=YouTubeAPI;cls.Error=YouTubeAPIError;cls.Quota=QuotaBudgetExceeded;cls.Database=Database;cls.costs=SAFE_QUOTA_COSTS
 @classmethod
 def tearDownClass(cls): pass
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(prefix='comment-db-');self.addCleanup(self.tmp.cleanup)
  self.db=self.Database(self.tmp.name+'/q.db');self.db.init()
  self.cfg={'api_profile':'fixture','quota':{'search_daily_limit':100,'search_safety_reserve':5,'general_daily_limit':10000,'general_daily_budget':1,'general_safety_reserve':1000,'costs':{k:v for k,v in self.costs.items() if k!='commentThreads.list'}},'cache':{'search_ttl_hours':1,'metadata_ttl_hours':1,'channel_ttl_hours':1,'playlist_ttl_hours':1,'captions_ttl_hours':1},'runtime':{'max_retries':0,'backoff_base_seconds':0,'request_timeout_seconds':1}}
 def statuses(self):
  with self.db.connect() as con:return [tuple(row) for row in con.execute('SELECT endpoint,http_status FROM provider_http_status ORDER BY id')]
 def test_comment_success_accounted_status_and_budget_stop(self):
  sess=Session([Response()]);api=self.API(self.db,self.cfg,sess)
  params={'part':'snippet','videoId':'fixture0001','maxResults':100,'order':'relevance'}
  self.assertEqual(api.request('commentThreads',params,use_cache=False),{'items':[]})
  with self.assertRaises(self.Quota):api.request('commentThreads',params,use_cache=False)
  self.assertEqual(len(sess.calls),1); self.assertEqual(self.statuses(),[('commentThreads.list',200)])
  self.assertFalse(sess.calls[0][1]['allow_redirects']);self.assertIn('User-Agent',sess.calls[0][1]['headers'])
  with self.db.connect() as con:self.assertEqual(tuple(con.execute("SELECT actual_units,request_count FROM quota_usage WHERE endpoint='commentThreads.list'").fetchone()),(1,1))
 def test_comment_server_quota_status_and_message(self):
  msg='Fixture daily quota exceeded';sess=Session([Response(403,{'error':{'message':msg,'errors':[{'reason':'quotaExceeded'}]}})])
  api=self.API(self.db,self.cfg,sess)
  with self.assertRaisesRegex(self.Quota,msg):api.request('commentThreads',{'part':'snippet','videoId':'fixture0001'},use_cache=False)
  with self.assertRaises(self.Quota):api.request('commentThreads',{'part':'snippet','videoId':'fixture0001'},use_cache=False)
  self.assertEqual(len(sess.calls),1);self.assertEqual(self.statuses(),[('commentThreads.list',403)])
 def test_rate_limit_and_redirect_stop_with_exact_status(self):
  for i,status in enumerate((429,302)):
   db=self.Database(self.tmp.name+'/other'+str(i)+'.db');db.init()
   sess=Session([Response(status,{'error':{'message':'fixture stopped'}})]);api=self.API(db,self.cfg,sess)
   with self.assertRaises(self.Error):api.request('commentThreads',{'part':'snippet','videoId':'fixture0001'},use_cache=False)
   self.assertEqual(len(sess.calls),1)
   with db.connect() as con:self.assertEqual(con.execute('SELECT http_status FROM provider_http_status').fetchone()[0],status)
 def test_other_endpoint_failure_status_is_also_recorded(self):
  sess=Session([Response(400,{'error':{'message':'fixture bad request fixture-only'}})]);api=self.API(self.db,self.cfg,sess)
  with self.assertRaises(self.Error) as error:api.request('videos',{'part':'snippet','id':'fixture0001'},use_cache=False)
  self.assertNotIn('fixture-only',str(error.exception));self.assertIn('[REDACTED]',str(error.exception))
  self.assertEqual(self.statuses(),[('videos.list',400)])
 def test_item_level_video_403_stops_without_batch_split(self):
  error={'error':{'message':'fixture forbidden','errors':[{'reason':'forbidden'}]}}
  self.cfg['quota']['general_daily_budget']=100
  sess=Session([Response(403,error),Response(),Response()]);api=self.API(self.db,self.cfg,sess)
  with self.assertRaises(self.Error) as caught:api.videos(['fixture-a','fixture-b'])
  self.assertEqual(caught.exception.status_code,403);self.assertEqual(len(sess.calls),1)
  self.assertEqual(self.statuses(),[('videos.list',403)])
  with self.db.connect() as con:self.assertEqual(tuple(con.execute("SELECT actual_units,request_count FROM quota_usage WHERE endpoint='videos.list'").fetchone()),(1,1))
 def test_rate_limit_403_stops_even_when_retry_configured(self):
  from unittest.mock import patch
  error={'error':{'message':'fixture limited','errors':[{'reason':'rateLimitExceeded'}]}}
  self.cfg['quota']['general_daily_budget']=100;self.cfg['runtime']['max_retries']=2
  sess=Session([Response(403,error),Response()]);api=self.API(self.db,self.cfg,sess)
  with patch('yt_outlier.api.time.sleep') as sleep:
   with self.assertRaises(self.Error) as caught:api.channels(['fixture-channel'])
  self.assertEqual(caught.exception.status_code,403);self.assertEqual(len(sess.calls),1);sleep.assert_not_called()
  self.assertEqual(self.statuses(),[('channels.list',403)])
  with self.db.connect() as con:self.assertEqual(tuple(con.execute("SELECT actual_units,request_count FROM quota_usage WHERE endpoint='channels.list'").fetchone()),(1,1))
 def test_caption_403_propagates_without_next_caption_call(self):
  from unittest.mock import patch
  from yt_outlier.pipeline import Pipeline
  error={'error':{'message':'fixture forbidden','errors':[{'reason':'forbidden'}]}}
  self.cfg['quota']['general_daily_budget']=200;self.cfg['language']={'enable_caption_language':True,'title_description_min_chars':30}
  sess=Session([Response(403,error),Response()])
  with patch.dict(os.environ,{'YOUTUBE_OAUTH_TOKEN':'fixture-oauth'}):api=self.API(self.db,self.cfg,sess)
  run=self.db.create_run(self.cfg);p=Pipeline(self.db,api,self.cfg,run)
  items=[{'id':'fixture-a','snippet':{'title':'a'}},{'id':'fixture-b','snippet':{'title':'b'}}]
  with self.assertRaises(self.Error) as caught:p._upsert_videos(items)
  self.assertEqual(caught.exception.status_code,403);self.assertEqual(len(sess.calls),1)
  self.assertEqual(self.statuses(),[('captions.list',403)])

class RouteFixture(unittest.TestCase):
 def setUp(self):
  import json, yaml
  import front_common as C, front_safety as S, front_comments as CC
  self.C,self.S,self.CC=C,S,CC
  self.tmp=tempfile.TemporaryDirectory(prefix='comment-project-');self.addCleanup(self.tmp.cleanup)
  self.root=Path(self.tmp.name)/'project';self.root.mkdir()
  C.atomic(self.root/'PROJECT.json',C.encode({'front_policy':C.POLICY,'run_key':'RUN-SYNTHETIC-e19','authorization_origin':{'project_id':'SYNTHETIC-ONLY'}}))
  from unittest.mock import patch
  env=patch.dict(os.environ,{'LEDGER_FRONT_CHECKPOINT_DIR':self.tmp.name+'/checkpoints','LEDGER_CHANNEL_DIR':self.tmp.name+'/channel','LEDGER_FRONT_FAILURE_LOG':self.tmp.name+'/failures.jsonl'})
  env.start();self.addCleanup(env.stop)
  S.new_epoch(self.root)
  cfg=yaml.safe_load((ROOT/'SYSTEM/config/research/TOOLS/youtube-outlier-research-v1.10.1/config.example.yaml').read_text())
  cfg['api_profile']='fixture';cfg['database_path']='research/quota.db';cfg['export']['directory']='research/exports'
  cfg['runtime']['max_retries']=0;cfg['language']['enable_caption_language']=False;cfg['quota']['general_daily_budget']=1
  self.config=self.root/'research/config.yaml';self.config.parent.mkdir();self.config.write_text(yaml.safe_dump(cfg))
  import front_research as R
  R.plan(self.root,self.config)
  import front_cli as CLI
  args=CLI.parser().parse_args(['comments','plan',str(self.root),'--config',str(self.config),'--video-id','fixture0001'])
  self.plan=CLI.dispatch(args);self.hash=self.plan['consent_sha256']
 def consent(self,message=None):
  self.S.consent(self.root,message or ('TEST ONLY تأیید ۱ درخواست طرح '+self.hash),'TEST-ONLY-NOT-REAL-CONSENT',1)
 def test_plan_and_one_request_evidence_and_retention(self):
  from datetime import datetime,timedelta
  self.assertEqual(self.plan['request_count'],1);self.assertEqual(self.plan['quota_units'],1)
  self.consent();session=Session([Response(200,{'items':[{'id':'synthetic-comment'}],'nextPageToken':'fixture-token'})])
  import front_cli as CLI
  from unittest.mock import patch
  args=CLI.parser().parse_args(['comments','run',str(self.root),'--confirm-plan',self.hash])
  with patch('requests.Session',return_value=session): result=CLI.dispatch(args)
  self.assertEqual(len(session.calls),1);self.assertTrue(Path(result['checkpoint']['zip']).is_file())
  kw=session.calls[0][1];self.assertEqual({k:v for k,v in kw['params'].items() if k!='key'},self.plan['params'])
  m=result['manifest'];self.assertEqual(m['origin'],'native_collection');self.assertEqual(m['http_status'],200)
  self.assertEqual(result['status'],'COLLECTED');self.assertEqual(m['comment_count'],1)
  self.assertTrue(m['next_page_available']);self.assertFalse(m['replies_collected']);self.assertEqual(m['retention_days'],30)
  folder=self.root/result['output'];self.assertEqual(self.C.sha((folder/'comments.json').read_bytes()),m['response_sha256'])
  from yt_outlier.db import Database
  from yt_outlier.retention import plan
  db=Database(str(self.root/self.plan['database']));cutoff=datetime.fromisoformat(m['observed_at'])+timedelta(days=31)
  retention=plan(db,{'export':{'directory':str(self.root/self.plan['export_directory'])}},now=cutoff)
  self.assertIn(str(folder),retention['folders'])
  from yt_outlier.retention import execute
  execute(db,retention);self.assertFalse(folder.exists())
  with self.assertRaisesRegex(ValueError,'already used|Output exists'):self.CC.run(self.root,self.hash,session=Session([]))
 def test_documented_cli_commands_with_socket_blocked(self):
  import json, subprocess
  guard=Path(self.tmp.name)/'guard';guard.mkdir();calls=Path(self.tmp.name)/'fixture-calls.jsonl'
  guard.joinpath('sitecustomize.py').write_text("""import json, os, socket
socket.socket.connect=socket.socket.connect_ex=socket.create_connection=socket.getaddrinfo=lambda *a,**k: (_ for _ in ()).throw(RuntimeError('network forbidden'))
import requests
class Response:
 status_code=200; content=b'{}'; text=''; headers={}
 def json(self): return {'items':[]}
class Session:
 def get(self,url,**kwargs):
  assert url=='https://www.googleapis.com/youtube/v3/commentThreads'
  assert kwargs['allow_redirects'] is False
  with open(os.environ['FIXTURE_CALLS'],'a') as f:f.write(json.dumps({'endpoint':'commentThreads.list'})+'\\n')
  return Response()
requests.Session=Session
""")
  env={**os.environ,'PYTHONPATH':os.pathsep.join([str(guard),str(ROOT.parent/'test-deps')]),'FIXTURE_CALLS':str(calls),'YOUTUBE_API_KEY':'fixture-only','PYTHONDONTWRITEBYTECODE':'1'}
  def command(*args):return subprocess.run([sys.executable,'-B',str(ROOT/'run.py'),'front',*map(str,args)],cwd=ROOT.parent,env=env,capture_output=True,text=True)
  research=command('research','plan',self.root,'--config',self.config);self.assertEqual(research.returncode,0,research.stderr)
  planned=command('comments','plan',self.root,'--config',self.config,'--video-id','fixture0001');self.assertEqual(planned.returncode,0,planned.stderr)
  plan=json.loads(planned.stdout);h=plan['consent_sha256']
  consent=command('consent',self.root,'--message','TEST ONLY تأیید ۱ درخواست طرح '+h,'--intent-ref','TEST-ONLY-NOT-REAL-CONSENT','--quota-units','1');self.assertEqual(consent.returncode,0,consent.stderr)
  done=command('comments','run',self.root,'--confirm-plan',h);self.assertEqual(done.returncode,0,done.stderr)
  output=json.loads(done.stdout);self.assertEqual(output['manifest']['http_status'],200);self.assertEqual(output['status'],'NO_COMMENT_EVIDENCE');self.assertEqual(output['manifest']['comment_count'],0);self.assertEqual(len(calls.read_text().splitlines()),1)
  repeated=command('comments','run',self.root,'--confirm-plan',h);self.assertNotEqual(repeated.returncode,0)
  self.assertEqual(len(calls.read_text().splitlines()),1)
 def test_wrong_scope_or_count_never_reaches_transport(self):
  s=Session([])
  self.consent('TEST ONLY تأیید ۱ درخواست طرح '+'0'*64)
  with self.assertRaisesRegex(ValueError,'approval'):self.CC.run(self.root,self.hash,session=s)
  self.consent('TEST ONLY تأیید طرح '+self.hash)
  with self.assertRaisesRegex(ValueError,'approval'):self.CC.run(self.root,self.hash,session=s)
  self.consent('TEST ONLY تأیید نمی‌کنم ۱ درخواست طرح '+self.hash)
  with self.assertRaisesRegex(ValueError,'approval'):self.CC.run(self.root,self.hash,session=s)
  self.consent()
  with self.assertRaisesRegex(ValueError,'plan hash'):self.CC.run(self.root,'0'*64,session=s)
  self.config.write_text(self.config.read_text()+'\n# changed\n')
  with self.assertRaisesRegex(ValueError,'configuration changed'):self.CC.run(self.root,self.hash,session=s)
  self.assertEqual(s.calls,[])
  with self.assertRaisesRegex(ValueError,'currently planned native research config'):self.CC.plan(self.root,self.config,'fixture0001')
 def paged_plan(self):
  import yaml, front_research as R
  cfg=yaml.safe_load(self.config.read_text())
  cfg['quota']['general_daily_budget']=1000
  self.config.write_text(yaml.safe_dump(cfg))
  R.plan(self.root,self.config)
  plan=self.CC.plan(self.root,self.config,'fixture0001',max_requests=50)
  self.S.consent(self.root,'TEST ONLY تأیید ۵۰ درخواست طرح '+plan['consent_sha256'],'TEST-ONLY-NOT-REAL-CONSENT',50)
  return plan
 def test_paging_stops_at_request_cap(self):
  plan=self.paged_plan()
  responses=[Response(200,{'items':[{'id':f'thread-{i}','snippet':{'totalReplyCount':0,'topLevelComment':{'id':f'comment-{i}'}}}],'nextPageToken':f'page-{i+1}'}) for i in range(50)]
  sess=Session(responses)
  result=self.CC.run(self.root,plan['consent_sha256'],session=sess)
  self.assertEqual(len(sess.calls),50)
  self.assertEqual(result['manifest']['stop_reason'],'request_cap')
  self.assertEqual(result['manifest']['request_count'],50)
  from yt_outlier.db import Database
  with Database(str(self.root/plan['database'])).connect() as con:
   self.assertEqual(tuple(con.execute("SELECT actual_units,request_count FROM quota_usage WHERE endpoint='commentThreads.list'").fetchone()),(50,50))
 def test_paging_stops_on_last_page(self):
  plan=self.paged_plan()
  item={'id':'thread-a','snippet':{'totalReplyCount':0,'topLevelComment':{'id':'comment-a'}}}
  sess=Session([Response(200,{'items':[item],'nextPageToken':'next'}),Response(200,{'items':[item]})])
  result=self.CC.run(self.root,plan['consent_sha256'],session=sess)
  self.assertEqual(len(sess.calls),2)
  self.assertEqual(sess.calls[1][1]['params']['pageToken'],'next')
  self.assertEqual(result['manifest']['stop_reason'],'last_page')
 def test_paging_stops_on_first_error_and_preserves_partial(self):
  plan=self.paged_plan()
  item={'id':'thread-a','snippet':{'totalReplyCount':0,'topLevelComment':{'id':'comment-a'}}}
  sess=Session([Response(200,{'items':[item],'nextPageToken':'next'}),Response(403,{'error':{'message':'fixture forbidden','errors':[{'reason':'forbidden'}]}}),Response()])
  from yt_outlier.api import YouTubeAPIError
  with self.assertRaises(YouTubeAPIError): self.CC.run(self.root,plan['consent_sha256'],session=sess)
  self.assertEqual(len(sess.calls),2)
  result=self.C.load(self.root/plan['output']/'manifest.json')
  self.assertEqual(result['stop_reason'],'error')
  self.assertEqual(result['http_statuses'],[200,403])
  self.assertEqual(len(self.C.load(self.root/plan['output']/'comments.json')['pages']),1)
 def test_reply_pages_are_counted_in_same_cap(self):
  plan=self.paged_plan()
  item={'id':'thread-a','snippet':{'totalReplyCount':2,'topLevelComment':{'id':'parent-a'}}}
  sess=Session([Response(200,{'items':[item]}),Response(200,{'items':[{'id':'reply-a'}],'nextPageToken':'reply-next'}),Response(200,{'items':[{'id':'reply-b'}]})])
  result=self.CC.run(self.root,plan['consent_sha256'],session=sess)
  self.assertEqual(len(sess.calls),3)
  self.assertTrue(sess.calls[1][0][0].endswith('/comments'))
  self.assertEqual(sess.calls[1][1]['params']['parentId'],'parent-a')
  self.assertEqual(sess.calls[2][1]['params']['pageToken'],'reply-next')
  self.assertEqual(result['manifest']['request_count'],3)
  from yt_outlier.db import Database
  with Database(str(self.root/plan['database'])).connect() as con:
   self.assertEqual([tuple(r) for r in con.execute("SELECT endpoint,actual_units,request_count FROM quota_usage ORDER BY endpoint")],[('commentThreads.list',1,1),('comments.list',2,2)])
 def test_reply_page_consumes_last_slot_of_shared_cap(self):
  plan=self.paged_plan()
  responses=[Response(200,{'items':[{'id':f'thread-{i}','snippet':{'totalReplyCount':0,'topLevelComment':{'id':f'comment-{i}'}}}],'nextPageToken':f'page-{i+1}'}) for i in range(48)]
  responses.append(Response(200,{'items':[{'id':'thread-replies','snippet':{'totalReplyCount':5,'topLevelComment':{'id':'parent'}}}],'nextPageToken':'more-threads'}))
  responses.append(Response(200,{'items':[{'id':'reply'}],'nextPageToken':'more-replies'}))
  sess=Session(responses)
  result=self.CC.run(self.root,plan['consent_sha256'],session=sess)
  self.assertEqual(len(sess.calls),50)
  self.assertTrue(sess.calls[-1][0][0].endswith('/comments'))
  self.assertEqual(result['manifest']['stop_reason'],'request_cap')
  from yt_outlier.db import Database
  with Database(str(self.root/plan['database'])).connect() as con:
   self.assertEqual([tuple(r) for r in con.execute("SELECT endpoint,actual_units,request_count FROM quota_usage ORDER BY endpoint")],[('commentThreads.list',49,49),('comments.list',1,1)])
 def test_reply_403_stops_before_next_thread(self):
  plan=self.paged_plan()
  item={'id':'thread-a','snippet':{'totalReplyCount':1,'topLevelComment':{'id':'parent-a'}}}
  sess=Session([Response(200,{'items':[item],'nextPageToken':'more-threads'}),Response(403,{'error':{'message':'fixture forbidden','errors':[{'reason':'forbidden'}]}}),Response()])
  from yt_outlier.api import YouTubeAPIError
  with self.assertRaises(YouTubeAPIError):self.CC.run(self.root,plan['consent_sha256'],session=sess)
  self.assertEqual(len(sess.calls),2)
  self.assertTrue(sess.calls[1][0][0].endswith('/comments'))
  manifest=self.C.load(self.root/plan['output']/'manifest.json')
  self.assertEqual(manifest['http_statuses'],[200,403])
  self.assertEqual(manifest['stop_reason'],'error')
 def test_paged_scope_requires_explicit_cap_and_unchanged_plan(self):
  plan=self.paged_plan()
  self.S.consent(self.root,'TEST ONLY تأیید ۱ درخواست طرح '+plan['consent_sha256'],'TEST-ONLY-NOT-REAL-CONSENT',50)
  sess=Session([])
  with self.assertRaisesRegex(ValueError,'request cap'):self.CC.run(self.root,plan['consent_sha256'],session=sess)
  self.assertEqual(len(sess.calls),0)
  self.S.consent(self.root,'TEST ONLY تأیید ۵۰ درخواست طرح '+plan['consent_sha256'],'TEST-ONLY-NOT-REAL-CONSENT',50)
  doc=self.C.load(self.root/'FRONT/COMMENTS_PLAN.json');doc['request_cap']=51
  self.C.atomic(self.root/'FRONT/COMMENTS_PLAN.json',self.C.encode(doc))
  with self.assertRaisesRegex(ValueError,'plan hash'):self.CC.run(self.root,plan['consent_sha256'],session=sess)
  self.assertEqual(len(sess.calls),0)
 def manifest_fixture(self,total=150):
  import front_research as R, yaml
  cfg=yaml.safe_load(self.config.read_text());cfg['quota']['general_daily_budget']=1000
  self.config.write_text(yaml.safe_dump(cfg));R.plan(self.root,self.config)
  entries=[];plans=[]
  for video in ('fixture0001','fixture0002','fixture0003'):
   plan=self.CC.plan(self.root,self.config,video,max_requests=50)
   raw=(self.root/'FRONT/COMMENTS_PLAN.json').read_bytes();rel='research/manifest-fixture/'+video+'.json'
   self.C.atomic(self.root/rel,raw);entries.append({'path':rel,'plan_file_sha256':self.C.sha(raw),'video_id':video,'plan_hash':plan['consent_sha256']});plans.append(plan)
  index=self.root/'research/manifest-fixture/index.json';self.C.atomic(index,self.C.encode(entries))
  manifest=self.CC.manifest(self.root,index,total)
  h=manifest['manifest_sha256'];self.S.consent(self.root,'TEST ONLY تأیید فهرست '+h,'TEST-ONLY-NOT-REAL-CONSENT',total)
  return plans,entries,manifest
 def activate_manifest_plan(self,entry):
  self.C.atomic(self.root/'FRONT/COMMENTS_PLAN.json',(self.root/entry['path']).read_bytes())
 def test_manifest_only_listed_plans_and_one_approval(self):
  plans,entries,manifest=self.manifest_fixture();h=manifest['manifest_sha256']
  for entry,plan in zip(entries[:2],plans[:2]):
   self.activate_manifest_plan(entry);s=Session([Response()]);result=self.CC.run(self.root,plan['consent_sha256'],session=s,manifest_hash=h)
   self.assertEqual(len(s.calls),1);self.assertEqual(result['manifest']['request_count'],1)
  outsider=self.CC.plan(self.root,self.config,'fixture0004',max_requests=50);s=Session([])
  with self.assertRaisesRegex(ValueError,'manifest.*plan|listed'):self.CC.run(self.root,outsider['consent_sha256'],session=s,manifest_hash=h)
  self.assertEqual(len(s.calls),0)
 def test_manifest_modified_entry_and_plan_snapshot_refused(self):
  plans,entries,manifest=self.manifest_fixture();h=manifest['manifest_sha256'];self.activate_manifest_plan(entries[0]);s=Session([])
  path=self.root/'FRONT/COMMENTS_MANIFEST.json';original=path.read_bytes();doc=self.C.load(path);doc['plans'][0]['request_cap']=49;self.C.atomic(path,self.C.encode(doc))
  with self.assertRaisesRegex(ValueError,'manifest hash'):self.CC.run(self.root,plans[0]['consent_sha256'],session=s,manifest_hash=h)
  self.C.atomic(path,original);snapshot=self.root/entries[1]['path'];snapshot.write_bytes(snapshot.read_bytes()+b' ')
  with self.assertRaisesRegex(ValueError,'manifest.*snapshot|snapshot.*changed'):self.CC.run(self.root,plans[0]['consent_sha256'],session=s,manifest_hash=h)
  self.assertEqual(len(s.calls),0)
 def test_manifest_per_video_and_total_caps(self):
  plans,entries,manifest=self.manifest_fixture(total=51);h=manifest['manifest_sha256']
  response=lambda i:Response(200,{'items':[{'id':f'thread-{i}','snippet':{'totalReplyCount':0,'topLevelComment':{'id':f'comment-{i}'}}}],'nextPageToken':f'next-{i}'})
  self.activate_manifest_plan(entries[0]);first=Session([response(i) for i in range(50)])
  result=self.CC.run(self.root,plans[0]['consent_sha256'],session=first,manifest_hash=h)
  self.assertEqual(len(first.calls),50);self.assertEqual(result['manifest']['stop_reason'],'request_cap')
  self.activate_manifest_plan(entries[1]);second=Session([response(51),response(52)])
  result=self.CC.run(self.root,plans[1]['consent_sha256'],session=second,manifest_hash=h)
  self.assertEqual(len(second.calls),1);self.assertEqual(result['manifest']['stop_reason'],'manifest_cap')
  self.activate_manifest_plan(entries[2]);third=Session([])
  with self.assertRaisesRegex(ValueError,'(?i)manifest.*cap'):self.CC.run(self.root,plans[2]['consent_sha256'],session=third,manifest_hash=h)
  self.assertEqual(len(third.calls),0)
  from yt_outlier.db import Database
  with Database(str(self.root/plans[0]['database'])).connect() as con:
   self.assertEqual(tuple(con.execute("SELECT actual_units,request_count FROM quota_usage WHERE endpoint='commentThreads.list'").fetchone()),(51,51))
 def test_manifest_first_error_blocks_next_plan(self):
  plans,entries,manifest=self.manifest_fixture();h=manifest['manifest_sha256'];self.activate_manifest_plan(entries[0])
  s=Session([Response(403,{'error':{'message':'fixture forbidden','errors':[{'reason':'forbidden'}]}})])
  from yt_outlier.api import YouTubeAPIError
  with self.assertRaises(YouTubeAPIError):self.CC.run(self.root,plans[0]['consent_sha256'],session=s,manifest_hash=h)
  self.activate_manifest_plan(entries[1]);next_session=Session([])
  with self.assertRaisesRegex(ValueError,'(?i)manifest.*failed|manifest.*incomplete'):self.CC.run(self.root,plans[1]['consent_sha256'],session=next_session,manifest_hash=h)
  self.assertEqual(len(next_session.calls),0)
 def test_manifest_rejects_route_drift(self):
  plans,entries,manifest=self.manifest_fixture();self.activate_manifest_plan(entries[0]);path=self.root/'FRONT/COMMENTS_MANIFEST.json'
  doc=self.C.load(path);doc['route_sha256']='0'*64;raw=self.C.encode(doc);self.C.atomic(path,raw);h=self.C.sha(raw)
  self.S.consent(self.root,'TEST ONLY تأیید فهرست '+h,'TEST-ONLY-NOT-REAL-CONSENT',150);s=Session([])
  with self.assertRaisesRegex(ValueError,'(?i)manifest.*route'):self.CC.run(self.root,plans[0]['consent_sha256'],session=s,manifest_hash=h)
  self.assertEqual(len(s.calls),0)
 def test_manifest_documented_cli_with_socket_blocked(self):
  import front_cli as CLI
  from unittest.mock import patch
  plans,entries,manifest=self.manifest_fixture();h=manifest['manifest_sha256']
  args=CLI.parser().parse_args(['comments','manifest',str(self.root),'--plans-index',str(self.root/'research/manifest-fixture/index.json'),'--total-requests','150'])
  created=CLI.dispatch(args);self.assertEqual(created['manifest_sha256'],h)
  self.activate_manifest_plan(entries[0]);session=Session([Response()])
  args=CLI.parser().parse_args(['comments','run',str(self.root),'--confirm-plan',plans[0]['consent_sha256'],'--manifest-hash',h])
  with patch('requests.Session',return_value=session):result=CLI.dispatch(args)
  self.assertEqual(len(session.calls),1);self.assertEqual(result['manifest']['consent_manifest_sha256'],h)
  self.assertTrue(Path(result['checkpoint']['zip']).is_file())
 def test_manifest_stale_epoch_and_wrong_approval_refused(self):
  plans,entries,manifest=self.manifest_fixture();h=manifest['manifest_sha256'];self.activate_manifest_plan(entries[0]);s=Session([])
  self.S.consent(self.root,'TEST ONLY تأیید فهرست '+'0'*64,'TEST-ONLY-NOT-REAL-CONSENT',150)
  with self.assertRaisesRegex(ValueError,'manifest.*approval'):self.CC.run(self.root,plans[0]['consent_sha256'],session=s,manifest_hash=h)
  self.S.new_epoch(self.root);self.S.consent(self.root,'TEST ONLY تأیید فهرست '+h,'TEST-ONLY-NOT-REAL-CONSENT',150)
  with self.assertRaisesRegex(ValueError,'(?i)manifest.*epoch'):self.CC.run(self.root,plans[0]['consent_sha256'],session=s,manifest_hash=h)
  self.assertEqual(len(s.calls),0)
 def test_quota_failure_is_recorded_and_plan_cannot_retry(self):
  self.consent();msg='Fixture quota exhausted';s=Session([Response(403,{'error':{'message':msg,'errors':[{'reason':'quotaExceeded'}]}})])
  from yt_outlier.api import QuotaBudgetExceeded
  with self.assertRaisesRegex(QuotaBudgetExceeded,msg):self.CC.run(self.root,self.hash,session=s)
  with self.assertRaisesRegex(ValueError,'already used'):self.CC.run(self.root,self.hash,session=s)
  self.assertEqual(len(s.calls),1)
  from yt_outlier.db import Database
  db=Database(str(self.root/self.plan['database']))
  with db.connect() as con:
   self.assertEqual(tuple(con.execute('SELECT endpoint,http_status FROM provider_http_status').fetchone()),('commentThreads.list',403))
   self.assertEqual(con.execute('SELECT message FROM server_quota_exhaustions').fetchone()[0],msg)
if __name__=='__main__':unittest.main(verbosity=2)
