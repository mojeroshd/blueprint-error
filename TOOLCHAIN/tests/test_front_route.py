"""Offline route diagnostics. All owner-related fixtures are synthetic only."""
import contextlib, hashlib, io, json, os, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'tests'),str(ROOT/'SYSTEM/scripts/python')]
import front_route as R, front_safety as S

class RouteView(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
  self.repo=Path(self.tmp.name)/'kit-builder';self.kit=self.repo/'TOOLCHAIN'
  (self.repo/'docs').mkdir(parents=True);shutil.copy(ROOT.parent/'docs/RUNBOOK.md',self.repo/'docs/RUNBOOK.md')
  def put(p):p.parent.mkdir(parents=True,exist_ok=True);p.write_text('# fixture only\n')
  put(self.kit/'run.py');put(self.kit/'SYSTEM/scripts/python/front_cli.py')
  for _,_,_,names in R.STEPS:
   for name in names:put(self.kit/'SYSTEM/scripts/python'/name)
  from front_research import TOOL
  put(self.kit/('SYSTEM/scripts/python/research/'+TOOL+'src/yt_outlier/__main__.py'))
  put(self.repo.parent/'studio/scripts/asset_availability.py')
  put(self.kit/'.work/AI2_Pipeline_Agent/publishing.py');put(self.repo/'scripts/publication_step.py')
  self.project=Path(self.tmp.name)/'project';self.project.mkdir()
  # Explicit hypothetical status fixture tests presentation logic, never an owner approval.
  self.signals={row[0]:True for row in R.STEPS};self.observed=dict(self.signals)
 def view(self):
  with patch.object(R,'evidence',return_value=(self.signals,self.observed,{})):
   return R.route(self.project,{'checks':[]},self.kit,self.repo)
 def test_complete_synthetic_route_is_ordered(self):
  out=self.view();self.assertEqual([x['step'] for x in out['steps']],[x[1] for x in R.STEPS]);self.assertTrue(all(x['status']=='DONE' for x in out['steps']));self.assertEqual(out['warnings'],[])
  self.assertLess([x[0] for x in R.STEPS].index('visual_coverage'),[x[0] for x in R.STEPS].index('text_lock'))
  self.assertLess([x[0] for x in R.STEPS].index('storyboard'),[x[0] for x in R.STEPS].index('render'))
 def test_v31_route_uses_bound_research_and_comment_commands(self):
  with patch.object(R,'project',return_value={'front_gate_model':'v31'}):out=self.view()
  rows={r['step']:r for r in out['steps']}
  research=rows['Research scope and quota']['documented_commands']
  comments=rows['Topic-check and comment evidence']['documented_commands']
  self.assertTrue(any('front v31-topic prepare' in c for c in research))
  self.assertTrue(any('front research v31-plan' in c and '--topic-receipt' in c for c in research))
  self.assertTrue(any('front comments v31-plan' in c and '--topic-receipt' in c for c in comments))
  self.assertFalse(any('front research plan ' in c or 'front comments plan ' in c for c in research+comments))
  self.assertFalse(any('editorial-test-route' in c for c in rows['Topic choice and sources']['documented_commands']))
  self.assertIn('v31-shots',rows['Script review (شورا)']['detail'])
  self.assertIn('v31-plan',rows['Narration and audio']['detail'])
  self.assertIn('v31-listening',rows['Listening check and timing']['detail'])
  self.assertIn('--listening-receipt',rows['Private handoff export']['detail'])
  later=sum((rows[name]['documented_commands'] for name in ('Script review (شورا)','Text Lock','Narration and audio','Listening check and timing','Directing inputs','Private handoff export')),[])
  self.assertFalse(any(' auto-plan ' in c or ' auto-run ' in c or 'front_handoff_v31_export.py consent' in c or ('front handoff-v31 ' in c and '--listening-receipt' not in c) for c in later))
 def test_missing_dispatched_script_is_not_masked_by_run_py(self):
  (self.kit/'SYSTEM/scripts/python/front_text.py').unlink();out=self.view()
  bad=[x for x in out['steps'] if x['status']=='MISSING-TOOL']
  self.assertTrue(any(x['step']=='Script review (شورا)' and any('front_text.py' in y for y in x['missing_tools']) for x in bad))
 def test_missing_publication_target(self):
  (self.repo/'scripts/publication_step.py').unlink();out=self.view()
  self.assertEqual(out['steps'][-1]['status'],'MISSING-TOOL')
 def test_current_private_publication_tool_not_confused_with_old_publisher(self):
  (self.kit/'.work/AI2_Pipeline_Agent/publishing.py').unlink()
  self.signals['publication']=False
  row=self.view()['steps'][-1]
  self.assertEqual(row['status'],'NEXT');self.assertEqual(row['missing_tools'],[])
 def test_out_of_order_existing_later_artifact(self):
  self.signals['text_lock']=False;self.observed['text_lock']=False
  out=self.view();self.assertEqual(next(x['status'] for x in out['steps'] if x['step']=='Text Lock'),'NEXT')
  self.assertTrue(any('OUT-OF-ORDER' in w and 'Narration' in w and 'Text Lock' in w for w in out['warnings']))
 def test_missing_runbook_section_is_visible(self):
  p=self.repo/'docs/RUNBOOK.md';p.write_text(p.read_text().replace('### Pre-Text Lock: asset availability','### Removed section'))
  self.assertEqual(next(x['status'] for x in self.view()['steps'] if x['step']=='Visual-coverage check'),'MISSING-TOOL')
 def test_failure_log_default_lives_outside_any_checkout(self):
  import front_cli
  state=Path(self.tmp.name)/'state'
  env={k:v for k,v in os.environ.items() if k!='LEDGER_FRONT_FAILURE_LOG'}
  env['XDG_STATE_HOME']=str(state)
  args=type('A',(),{'cmd':'parse','project':''})()
  with patch.dict(os.environ,env,clear=True):
   front_cli.failure(args,ValueError('fixture'),2)
  dest=state/'kit-builder'/'FRONT_FAILURES.jsonl'
  self.assertTrue(dest.is_file());self.assertIn('fixture',dest.read_text())
  self.assertFalse((ROOT.parent/'FRONT_FAILURES.jsonl').exists() and 'fixture' in (ROOT.parent/'FRONT_FAILURES.jsonl').read_text())
 def test_invalid_route_arguments_do_not_write_failure_log(self):
  import front_cli
  p=Path(self.tmp.name)/'failure.jsonl'
  with patch.dict(os.environ,{'LEDGER_FRONT_FAILURE_LOG':str(p)}),contextlib.redirect_stderr(io.StringIO()):
   self.assertEqual(front_cli.main(['doctor','--route']),2)
  self.assertFalse(p.exists())
 def test_documented_command_resolves_actual_dispatch_target(self):
  cmd='python3 -B TOOLCHAIN/run.py front research plan "$PROJECT" --config "$CONFIG"'
  self.assertEqual(R.resolve_command(cmd,self.kit),[])
  for name in ('v31_topic.py','v31_gate_receipts.py','v31_listening.py','v31_content_audio.py'):(self.kit/'SYSTEM/scripts/python'/name).write_text('# fixture\n')
  for command in ('v31-topic prepare "$PROJECT" --topic "$TOPIC" --brief "$BRIEF" --limitations "$LIMITATIONS"', 'v31-shots "$PROJECT"', 'v31-listening prepare "$PROJECT"', 'v31-consent-packet "$PROJECT" --scope topic --receipt "$RECEIPT"', 'audio "$PROJECT" v31-plan --asr-max-requests "$ARBITRARY"'):
   self.assertEqual(R.resolve_command('python3 -B TOOLCHAIN/run.py front '+command,self.kit),[],command)
  with patch('front_cli.parser') as fake:
   R.resolve_command('python3 -B TOOLCHAIN/run.py front doctor \"$ANY_VARIABLE\"',self.kit)
   self.assertEqual(fake.return_value.parse_args.call_args.args[0],['doctor','1'])
  (self.kit/'SYSTEM/scripts/python/v31_listening.py').unlink()
  self.assertTrue(any('v31_listening.py' in x for x in R.resolve_command('python3 -B TOOLCHAIN/run.py front v31-listening prepare "$PROJECT"',self.kit)))
  (self.kit/'SYSTEM/scripts/python/front_research.py').unlink()
  self.assertTrue(any('front_research.py' in x for x in R.resolve_command(cmd,self.kit)))
 def test_embedded_documented_script_is_checked(self):
  p=self.repo/'docs/RUNBOOK.md';text=p.read_text().replace('### Exact v3.1 export and release','### Exact v3.1 export and release\n\nVALUE=$(python3 -B TOOLCHAIN/SYSTEM/scripts/python/missing_example.py inspect)')
  p.write_text(text);step=next(x for x in self.view()['steps'] if x['step']=='Private handoff export')
  self.assertEqual(step['status'],'MISSING-TOOL');self.assertTrue(any('missing_example.py' in x for x in step['missing_tools']))
 def test_exception_route_does_not_write_and_keeps_error_exit(self):
  import front_cli
  log=Path(self.tmp.name)/'failure.jsonl';out=io.StringIO()
  with patch.dict(os.environ,{'LEDGER_FRONT_FAILURE_LOG':str(log)}),patch.object(S,'doctor',side_effect=ValueError('fixture error')),contextlib.redirect_stderr(out):
   code=front_cli.main(['doctor',str(self.project),'--route'])
  self.assertEqual(code,2);self.assertEqual(json.loads(out.getvalue())['error_text'],'fixture error');self.assertFalse(log.exists())
 def test_success_route_preserves_exit_and_doctor_fields(self):
  import front_cli, front_route
  out=io.StringIO();doctor={'status':'READY_FOR_HANDOFF','checks':[],'missing':[]}
  with patch.object(S,'doctor',return_value=dict(doctor)),patch.object(front_route,'route',return_value={'steps':[]}),contextlib.redirect_stdout(out):
   code=front_cli.main(['doctor',str(self.project),'--route'])
  result=json.loads(out.getvalue());result.pop('route');self.assertEqual(result,doctor);self.assertEqual(code,0)
 def test_route_failure_is_reported_without_changing_doctor_exit(self):
  import front_cli,front_route
  out=io.StringIO();log=Path(self.tmp.name)/'failure.jsonl';doctor={'status':'READY_FOR_HANDOFF','checks':[],'missing':[]}
  with patch.dict(os.environ,{'LEDGER_FRONT_FAILURE_LOG':str(log)}),patch.object(S,'doctor',return_value=dict(doctor)),patch.object(front_route,'route',side_effect=ValueError('bad fixture evidence')),contextlib.redirect_stdout(out):
   code=front_cli.main(['doctor',str(self.project),'--route'])
  result=json.loads(out.getvalue());self.assertEqual(code,0);self.assertEqual(result['status'],'READY_FOR_HANDOFF')
  self.assertEqual(result['route']['status'],'FAIL');self.assertEqual(result['route']['error_text'],'bad fixture evidence');self.assertFalse(log.exists())
 def test_real_sealed_candidate_artifact_flags_missing_storyboard(self):
  import workflow_state as W
  video=self.project/'candidate.mp4';video.write_bytes(b'synthetic non-media fixture')
  state={'schema':W.SCHEMA,'state':'CANDIDATE_RENDERED','evidence':{'candidate.mp4':W.sha_file(video)}}
  state['seal']=W._seal(state);(self.project/'STATE.json').write_text(json.dumps(state))
  with patch.object(R,'project',return_value={}):out=R.route(self.project,{'checks':[]},self.kit,self.repo)
  self.assertEqual(next(x['status'] for x in out['steps'] if x['step']=='Studio render'),'DONE')
  self.assertTrue(any('Studio render' in w and 'Storyboard' in w for w in out['warnings']))
 def test_unverified_delivery_artifact_still_warns_out_of_order(self):
  folder=self.project/'.ledger';folder.mkdir();(folder/'DELIVERY.json').write_text('{}')
  with patch.object(R,'project',return_value={}):out=R.route(self.project,{'checks':[]},self.kit,self.repo)
  self.assertNotEqual(next(x['status'] for x in out['steps'] if x['step']=='Studio render'),'DONE')
  self.assertTrue(any('Studio render' in w and 'Storyboard' in w for w in out['warnings']))
 def test_changed_sealed_candidate_is_not_treated_as_render(self):
  import workflow_state as W
  video=self.project/'candidate.mp4';video.write_bytes(b'original synthetic')
  state={'schema':W.SCHEMA,'state':'CANDIDATE_RENDERED','evidence':{'candidate.mp4':W.sha_file(video)}}
  state['seal']=W._seal(state);(self.project/'STATE.json').write_text(json.dumps(state));video.write_bytes(b'changed')
  with patch.object(R,'project',return_value={}):signals,observed,_=R.evidence(self.project,{'checks':[]})
  self.assertFalse(signals['render']);self.assertFalse(observed['render'])
 def test_unknown_front_subcommand_is_a_missing_tool(self):
  cmd='python3 -B TOOLCHAIN/run.py front nonexistent "$PROJECT"'
  self.assertTrue(any('invalid front command' in x for x in R.resolve_command(cmd,self.kit)))
 def test_new_runbook_section_cannot_disappear_from_route(self):
  p=self.repo/'docs/RUNBOOK.md';p.write_text(p.read_text().replace('### 3. **Script review','### New unrecognized stage\n\nManual work.\n\n### 3. **Script review'))
  rows=self.view()['steps'];i=next(i for i,x in enumerate(rows) if x['step']=='Unmapped RUNBOOK section: New unrecognized stage')
  self.assertEqual(rows[i]['status'],'MISSING-TOOL');self.assertEqual(rows[i+1]['step'],'Script review (شورا)')
 def test_escaping_project_host_is_not_followed(self):
  with patch.object(R,'project',return_value={'host':'../../outside'}):
   signals,observed,_=R.evidence(self.project,{'checks':[]})
  self.assertFalse(signals['listening']);self.assertFalse(observed['listening'])
 def test_legacy_packaging_state_does_not_prove_a_package(self):
  import workflow_state as W
  file=self.project/'unrelated.txt';file.write_text('synthetic evidence')
  state={'schema':W.SCHEMA,'state':'DELIVERY_PACKAGED','evidence':{'unrelated.txt':W.sha_file(file)}}
  state['seal']=W._seal(state);(self.project/'STATE.json').write_text(json.dumps(state))
  with patch.object(R,'project',return_value={}):signals,observed,_=R.evidence(self.project,{'checks':[]})
  self.assertFalse(signals['publication']);self.assertTrue(observed['publication'])
 def test_unverifiable_manual_steps_do_not_infer_approval(self):
  s,o,d=R.evidence(self.project,{'checks':[]})
  for key in ('visual_coverage','storyboard','render','video_review','publication'):self.assertFalse(s[key])

if __name__=='__main__':unittest.main()
