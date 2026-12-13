"""Local bookkeeping and stage dispatch. Not an authorization or AV certification test."""
import csv,io,json,os,sys,tempfile,unittest,subprocess,shutil,zipfile
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'tests'),str(R/'SYSTEM/scripts/python')]
import offline_authoring as A,project_workflow as W,owner_state as O
from SYSTEM import manager as M
from test_research_bridge import fixture
class OfflineAuthoring(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
  with patch.dict(os.environ,{'LEDGER_OWNER_STATE':'synthetic-unread'}),patch.object(O,'session_state',return_value={'head_sha256':'0'*64,'cumulative_api_calls':0}):f=fixture(include_youtube=False)
  self.record=f['record'];self.record['run_key']=None;self.record['claim_ledger']='claims.csv';self.record['sources'][0]['evidence_file']='evidence.md'
  c=f['claims'][0];c['run_key']='';buf=io.StringIO();w=csv.DictWriter(buf,fieldnames=list(c));w.writeheader();w.writerow(c)
  (self.root/'claims.csv').write_text(buf.getvalue());(self.root/'evidence.md').write_text(f['source_text']);(self.root/'outline.md').write_text('Synthetic outline, not owner acceptance.');self.write_record()
 def tearDown(self):self.tmp.cleanup()
 def write_record(self):(self.root/'brief.md').write_text('## RESEARCH TO STORY\n```json\n'+json.dumps(self.record)+'\n```\n')
 def prepare(self):return A.prepare(self.root,'brief.md','outline.md')
 def config(self):return json.loads((self.root/A.CONFIG).read_text())
 def mutate(self,k,v):d=self.config();d[k]=v;(self.root/A.CONFIG).write_text(json.dumps(d))
 def rejected(self):
  with self.assertRaises((ValueError,KeyError,TypeError)):A.check(self.root)
 def draft(self,n='OFFLINE_DRAFTS/v1.md'):
  p=self.root/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_text('# PROVISIONAL OFFLINE DRAFT\n\nSynthetic text only.');return n
 def test_no_account_dependency(self):
  with patch.object(O,'session_state',side_effect=AssertionError('No account request')):self.prepare();W.status(self.root)
 def test_no_authority_in_local_result(self):
  d=self.prepare();self.assertFalse(d['production_authorized']);self.assertIsNone(d['run_key']);self.assertTrue(all(v is False for v in d['permissions'].values()));self.assertEqual(d['authorization'],'NOT_ASSESSED_BY_LOCAL_BOOKKEEPING')
 def test_idempotent_prepare_no_workspace_copy(self):
  self.prepare();raw=(self.root/A.CONFIG).read_bytes();self.prepare();self.assertEqual(raw,(self.root/A.CONFIG).read_bytes())
 def test_no_new_offline_consent_system(self):
  self.prepare();A.record_draft(self.root,self.draft());self.assertNotIn('commission',self.config());self.assertFalse((self.root/'commission.json').exists());self.assertFalse(A.check(self.root)['production_authorized'])
 def test_valid_source_revision_reports_change_not_global_stop(self):
  self.prepare();(self.root/'outline.md').write_text('Revised synthetic outline');d=A.check(self.root);self.assertIn('outline.md',d['input_changes']);self.assertFalse(d['production_authorized'])
 def test_prior_draft_not_silently_rebound_to_changed_inputs(self):
  self.prepare();n=self.draft();A.record_draft(self.root,n);(self.root/'outline.md').write_text('Revision');d=A.check(self.root);self.assertEqual(d['drafts'][0]['state'],'STALE_INPUTS_REVIEW_REQUIRED')
  with self.assertRaises(ValueError):A.record_draft(self.root,n)
 def test_revisions_share_folder_and_preserve_versions(self):
  self.prepare();A.record_draft(self.root,self.draft());(self.root/'outline.md').write_text('Revision');A.record_draft(self.root,self.draft('OFFLINE_DRAFTS/v2.md'));d=A.check(self.root);self.assertEqual(len(d['drafts']),2);self.assertEqual({x['state'] for x in d['drafts']},{'CURRENT_INPUTS','STALE_INPUTS_REVIEW_REQUIRED'})
 def test_changed_registered_text_is_not_accepted(self):
  self.prepare();n=self.draft();A.record_draft(self.root,n);(self.root/n).write_text('Changed');self.rejected()
 def test_idempotent_record(self):
  self.prepare();n=self.draft();A.record_draft(self.root,n);raw=(self.root/A.CONFIG).read_bytes();A.record_draft(self.root,n);self.assertEqual(raw,(self.root/A.CONFIG).read_bytes())
 def test_missing_source_rejected(self):
  self.prepare();(self.root/'evidence.md').unlink();self.rejected()
 def test_changed_source_hash_rejected(self):
  self.prepare();(self.root/'evidence.md').write_text('Changed evidence');self.rejected()
 def test_unresolved_claim_cannot_gain_packaging_promise(self):
  p=self.root/'claims.csv';p.write_text(p.read_text().replace('SUPPORTED','UNRESOLVED'))
  with self.assertRaises(ValueError):self.prepare()
 def test_invented_excerpt_rejected(self):
  self.record['sources'][0]['excerpt']='Absent phrase';self.write_record()
  with self.assertRaises(ValueError):self.prepare()
 def test_distinct_files_required(self):
  with self.assertRaises(ValueError):A.prepare(self.root,'brief.md','brief.md')
 def test_formal_runkey_not_demoted(self):
  self.record['run_key']='formal';self.write_record()
  with self.assertRaises(ValueError):self.prepare()
 def test_malformed_production_not_local_fallback(self):
  self.prepare();(self.root/'PROJECT.json').write_text('{}')
  with self.assertRaises(ValueError):W.status(self.root)
  self.rejected()
 def test_legacy_offline_not_silently_migrated(self):
  self.prepare();self.mutate('schema','ledger.offline-authoring.v1');self.rejected()
 def test_no_account_reset_flag(self):
  self.prepare();self.mutate('accounting','RESET_TO_ZERO');self.rejected()
 def test_true_permissions_rejected(self):
  self.prepare()
  for k in A.DENIED:self.mutate('permissions',{x:x==k for x in A.DENIED});self.rejected()
 def test_numeric_false_rejected(self):
  self.prepare();self.mutate('permissions',{k:0 for k in A.DENIED});self.rejected()
 def test_unknown_permission_field_rejected(self):
  self.prepare();self.mutate('production_authorized',True);self.rejected()
 def test_duplicate_json_rejected(self):
  self.prepare();p=self.root/A.CONFIG;p.write_text(p.read_text().replace('"run_key": null','"run_key": null,"run_key": null'));self.rejected()
 def test_private_paths_rejected(self):
  for n in ('PRIVATE.env','.netrc','.git-credentials','secrets/note.md','.aws/config'):
   p=self.root/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_text('synthetic')
   with self.subTest(n=n),self.assertRaises(ValueError):A.prepare(self.root,'brief.md',n)
 def test_credential_fields_rejected(self):
  (self.root/'outline.json').write_text('{"Authorization":"SYNTHETIC"}')
  with self.assertRaises(ValueError):A.prepare(self.root,'brief.md','outline.json')
 def test_symlink_rejected(self):
  (self.root/'linked.md').symlink_to(self.root/'outline.md')
  with self.assertRaises(ValueError):A.prepare(self.root,'brief.md','linked.md')
 def test_traversal_rejected(self):
  with self.assertRaises(ValueError):A.prepare(self.root,'brief.md','../outside.md')
 def test_size_bounds(self):
  with patch.object(A,'MAX_BYTES',2),self.assertRaises(ValueError):self.prepare()
  with patch.object(A.B,'MAX_PACK',2),self.assertRaises(ValueError):self.prepare()
 def test_unsafe_draft_location(self):
  self.prepare()
  for n in ('01_SCRIPT.md','OFFLINE_DRAFTS/v1.txt'):
   p=self.root/n;p.parent.mkdir(exist_ok=True);p.write_text('# PROVISIONAL OFFLINE DRAFT\ntext')
   with self.assertRaises(ValueError):A.record_draft(self.root,n)
 def test_draft_marker_required(self):
  self.prepare();p=self.root/'OFFLINE_DRAFTS/no.md';p.parent.mkdir();p.write_text('unmarked')
  with self.assertRaises(ValueError):A.record_draft(self.root,'OFFLINE_DRAFTS/no.md')
 def test_empty_status_does_not_create_or_demand_ledger(self):
  d=W.status(self.root);self.assertEqual(d['stage'],'NOT_INITIALIZED');self.assertFalse(d['final_render_approved']);self.assertFalse((self.root/'PROJECT.json').exists())
 def test_local_status_no_guard_no_writes(self):
  self.prepare()
  with patch.object(W,'checks',side_effect=AssertionError('No production guard')):d=W.status(self.root)
  self.assertEqual(d['stage'],'LOCAL_PROVISIONAL');self.assertFalse(d['publish_ready']);self.assertFalse((self.root/'.ledger/STATUS.json').exists())
 def test_production_consumers_still_require_project(self):
  self.prepare()
  with self.assertRaises(ValueError):W.load_project(self.root)
  with self.assertRaises(ValueError):W.packet(self.root,self.root.parent/'not-created.zip')
  with self.assertRaises(ValueError):W.delivery(self.root,'fake.mp4','fake.json')
 def test_formal_episodepack_still_rejects_local(self):
  self.prepare()
  with self.assertRaises((ValueError,KeyError)):A.B.inspect_payload({A.CONFIG:(self.root/A.CONFIG).read_bytes()})
 def test_official_state_not_reconstructed(self):
  self.prepare()
  with patch.dict(os.environ,{'LEDGER_OWNER_STATE':'','LEDGER_OWNER_STATE_HEAD':''}),self.assertRaises(ValueError):O.session_state()
 def test_role_consumers(self):
  out=M.render(R)
  with tempfile.TemporaryDirectory() as td:
   t=Path(td)
   for role in ('AI1_Research_Agent','AI2_Pipeline_Agent'):
    for n,b in out.items():
     if n.startswith(role+'/') and n.endswith('.py'):p=t/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
    project=t/(role+'-project');shutil.copytree(self.root,project)
    for args in (['prepare-offline',str(project),'--brief','brief.md','--outline','outline.md'],['status',str(project)]):
     p=subprocess.run([sys.executable,'-B',str(t/role/'project_workflow.py'),*args],capture_output=True,text=True);self.assertEqual(p.returncode,0,p.stderr)
    local=t/(role+'-local-cycle');shutil.copytree(self.root,local)
    (local/'OFFLINE_DRAFTS').mkdir()
    for name in ('script.md','treatment.md'):(local/'OFFLINE_DRAFTS'/name).write_text('# PROVISIONAL OFFLINE DRAFT\n\nSynthetic text, not production acceptance.')
    for args in (['init-local',str(local),'--brief','brief.md','--outline','outline.md','--script','OFFLINE_DRAFTS/script.md','--visual-treatment','OFFLINE_DRAFTS/treatment.md'],['resume-local',str(local)]):
     p=subprocess.run([sys.executable,'-B',str(t/role/'project_workflow.py'),*args],capture_output=True,text=True);self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(json.loads(p.stdout)['status'],'LOCAL_PROJECT_READY')
    W.init(project,'host','storyboard.md','TEST-ONLY-EXPORTED-LOCAL-CONNECTION',[])
    p=subprocess.run([sys.executable,'-B',str(t/role/'project_workflow.py'),'attach-research',str(project),'--local-brief','brief.md','--local-outline','outline.md'],capture_output=True,text=True)
    self.assertEqual(p.returncode,0,p.stderr);self.assertFalse(json.loads(p.stdout)['production_authorized']);self.assertIn('local_research',W.load_project(project))
 def test_main_status_has_no_build_dependency_for_local(self):
  self.prepare();p=subprocess.run([sys.executable,'-B',str(R/'run.py'),'project','status',str(self.root)],capture_output=True,text=True);self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(json.loads(p.stdout)['stage'],'LOCAL_PROVISIONAL')
 def test_scope_wiring(self):self.assertTrue(M.validate_offline_authoring(M.render(R),R))
 def test_missing_pointer_fails(self):
  d=M.render(R);n='AI2_Pipeline_Agent/START_PROMPT.md';d[n]=d[n].replace(b'`OFFLINE_AUTHORING.md`',b'`REMOVED.md`')
  with self.assertRaises(ValueError):M.validate_offline_authoring(d,R)
 def local_project(self):
  # Synthetic project identity only. Never creates a real episode or owner proof.
  return W.init(self.root,'host','storyboard.md','TEST-ONLY-LOCAL-REGISTRATION',[])
 def attach_local(self):
  return W.attach_research(self.root,local_brief='brief.md',local_outline='outline.md')
 def test_local_binding_reaches_existing_project_without_account(self):
  self.local_project()
  before={p.name:p.read_bytes() for p in self.root.iterdir() if p.name!='PROJECT.json'}
  with patch.dict(os.environ,{'LEDGER_OWNER_STATE':'','LEDGER_OWNER_STATE_HEAD':''}),patch.object(O,'session_state',side_effect=AssertionError('No state access')):
   d=self.attach_local();c=W.load_project(self.root)
  self.assertEqual(d['local_research']['historical_usage'],'UNKNOWN')
  self.assertEqual(d['local_research']['observed_external_requests'],0)
  self.assertFalse(d['production_authorized']);self.assertEqual(d['approval'],'NOT_GRANTED')
  self.assertNotIn('research_pack',c);self.assertNotIn('cumulative_api_calls',d['local_research'])
  self.assertTrue(all(v is False for v in c['local_research']['permissions'].values()))
  self.assertTrue(set(c['local_research']['inputs']).issubset(c['inputs']))
  self.assertEqual(before,{p.name:p.read_bytes() for p in self.root.iterdir() if p.name!='PROJECT.json'})
 def test_local_binding_idempotent(self):
  self.local_project();self.attach_local();raw=(self.root/'PROJECT.json').read_bytes();self.attach_local();self.assertEqual(raw,(self.root/'PROJECT.json').read_bytes())
 def test_local_binding_missing_project_not_created(self):
  with self.assertRaises((ValueError,OSError)):self.attach_local()
  self.assertFalse((self.root/'PROJECT.json').exists())
 def test_local_binding_never_demotes_offline_manifest(self):
  self.prepare();self.local_project();self.attach_local()
  with self.assertRaises(ValueError):A.check(self.root)
 def test_local_binding_rejects_source_change(self):
  self.local_project();self.attach_local();(self.root/'evidence.md').write_text('Altered')
  with self.assertRaises(ValueError):W.load_project(self.root)
 def test_local_binding_rejects_outline_change_without_rebind(self):
  self.local_project();self.attach_local();(self.root/'outline.md').write_text('Altered')
  with self.assertRaises(ValueError):W.load_project(self.root)
  with self.assertRaises(ValueError):self.attach_local()
 def test_local_binding_rejects_metadata_elevation(self):
  self.local_project();self.attach_local();p=self.root/'PROJECT.json';raw=p.read_bytes()
  for key,value in [('historical_usage',0),('production_authorized',True),('observed_external_requests',False),('independent_review','PASS')]:
   d=json.loads(raw);d['local_research'][key]=value;p.write_text(json.dumps(d))
   with self.subTest(key=key),self.assertRaises(ValueError):W.load_project(self.root)
  p.write_bytes(raw)
 def test_local_binding_cannot_add_external_permission(self):
  self.local_project();self.attach_local();p=self.root/'PROJECT.json';d=json.loads(p.read_text());d['local_research']['permissions']['api']=True;p.write_text(json.dumps(d))
  with self.assertRaises(ValueError):W.load_project(self.root)
 def test_local_binding_cannot_remove_declared_inputs(self):
  self.local_project();self.attach_local();p=self.root/'PROJECT.json';d=json.loads(p.read_text());d['inputs'].remove('brief.md');p.write_text(json.dumps(d))
  with self.assertRaises(ValueError):W.load_project(self.root)
 def test_local_binding_rejects_partial_or_mixed_request(self):
  self.local_project();raw=(self.root/'PROJECT.json').read_bytes()
  for kw in ({'local_brief':'brief.md'},{'local_outline':'outline.md'},{'rel':'fake.zip','local_brief':'brief.md','local_outline':'outline.md'}):
   with self.assertRaises(ValueError):W.attach_research(self.root,**kw)
   self.assertEqual(raw,(self.root/'PROJECT.json').read_bytes())
 def test_local_binding_rejects_unsupported_claim_before_commit(self):
  self.local_project();raw=(self.root/'PROJECT.json').read_bytes();p=self.root/'claims.csv';p.write_text(p.read_text().replace('SUPPORTED','UNRESOLVED'))
  with self.assertRaises(ValueError):self.attach_local()
  self.assertEqual(raw,(self.root/'PROJECT.json').read_bytes())
 def test_local_binding_rejects_paths_and_nonlocal_identity(self):
  self.local_project()
  for brief in ('../brief.md','/tmp/brief.md'):
   with self.assertRaises(ValueError):W.attach_research(self.root,local_brief=brief,local_outline='outline.md')
  self.record['run_key']='OTHER-FORMAL-RUN';self.write_record()
  with self.assertRaises(ValueError):self.attach_local()
 def test_local_binding_rejects_legacy_or_weakened_project(self):
  self.local_project();p=self.root/'PROJECT.json';raw=p.read_bytes()
  for key in ('research_contract','execution_contract','channel_contract'):
   d=json.loads(raw);d.pop(key);p.write_text(json.dumps(d))
   with self.assertRaises(ValueError):self.attach_local()
  p.write_bytes(raw)
 def test_local_binding_preserves_original_pack_binding(self):
  self.local_project();p=self.root/'PROJECT.json';d=json.loads(p.read_text());d['research_pack']={'file':'original.zip','sha256':'a'*64};p.write_text(json.dumps(d));self.attach_local()
  self.assertEqual(W.load_project(self.root)['research_pack'],d['research_pack'])
 def test_local_binding_not_promoted_by_default_attach(self):
  self.local_project();self.attach_local();raw=(self.root/'PROJECT.json').read_bytes()
  with self.assertRaises(ValueError):W.attach_research(self.root)
  self.assertEqual(raw,(self.root/'PROJECT.json').read_bytes())
 def test_local_binding_not_accepted_as_formal_pack(self):
  self.local_project();self.attach_local();d=W.load_project(self.root)['local_research']
  with self.assertRaises((ValueError,KeyError)):A.B.inspect_payload({'PROJECT.json':W.js(d)})
  with self.assertRaises((ValueError,OSError,zipfile.BadZipFile)):W.attach_research(self.root,'PROJECT.json')
 def test_local_binding_does_not_change_numeric_decision_gate(self):
  self.local_project();self.attach_local()
  with patch.dict(os.environ,{'LEDGER_OWNER_STATE':'synthetic-unread'}),patch.object(O,'session_state',return_value={'head_sha256':'0'*64,'cumulative_api_calls':17}):d=fixture()['decision']
  d['cumulative_api_calls']=None
  with self.assertRaises(ValueError):A.B.validate_decision(d)
 def test_local_binding_production_phases_still_need_original_pack(self):
  self.local_project();self.attach_local();p=self.root/'CHANNEL_BRIEF.json';b=json.loads(p.read_text())
  b['visuals']['treatment']={k:'Synthetic visual treatment only.' for k in b['visuals']['treatment']}
  b['visuals']['silent_story']={'silent_thesis':'Synthetic collection step.','vocabulary':[{'concept':'payment','form':'An identifiable document.','distinction':'Not ownership.'}]};p.write_text(json.dumps(b))
  import commercial_motion as _CM, channel_contract as _C
  _b=_C.template('SYNTHETIC',commercial_motion=True);_d=_b['visuals']['commercial_treatment'];_note='A concrete object changes custody to explain this narrative relationship.';_d['art_direction']={k:_note for k in _CM.DIMENSIONS};_d['beats']=[{'id':'deal',**{k:_note for k in ['narrative_question','before','visible_action','after','illustration','continuity']}}]
  b['visuals']['commercial_treatment']=_d;p.write_text(json.dumps(b))
  c=W.channel_module()
  for phase in c.PHASES:
   d=c.inspect(self.root,phase)
   self.assertTrue(any('research EpisodePack' in e for e in d['errors']),d)
   self.assertFalse(d['render_authorized']);self.assertFalse(d['publish_ready'])
 def test_local_binding_cannot_drop_production_contract_after_attachment(self):
  self.local_project();self.attach_local();p=self.root/'PROJECT.json';raw=p.read_bytes()
  for key in ('research_contract','execution_contract','channel_contract'):
   d=json.loads(raw);d.pop(key);p.write_text(json.dumps(d))
   with self.assertRaises(ValueError):W.load_project(self.root)
  p.write_bytes(raw)
 def test_local_binding_cli_explicit_only(self):
  import contextlib
  self.local_project()
  with contextlib.redirect_stdout(io.StringIO()):rc=W.main(['attach-research',str(self.root),'--local-brief','brief.md','--local-outline','outline.md'])
  self.assertEqual(rc,0);self.assertIn('local_research',W.load_project(self.root))
 def local_cycle(self):
  self.draft('OFFLINE_DRAFTS/script-v1.md');self.draft('OFFLINE_DRAFTS/treatment-v1.md')
  return A.init_local(self.root,'brief.md','outline.md','OFFLINE_DRAFTS/script-v1.md','OFFLINE_DRAFTS/treatment-v1.md')
 def test_cycle_fresh_local_creation_without_official_project(self):
  with patch.object(O,'session_state',side_effect=AssertionError('No current state')):d=self.local_cycle()
  self.assertEqual(d['status'],'LOCAL_PROJECT_READY');self.assertIsNone(d['run_key'])
  self.assertFalse((self.root/'PROJECT.json').exists());self.assertFalse(d['production_authorized'])
  self.assertEqual(self.config()['schema'],A.LOCAL_SCHEMA)
 def test_cycle_explicit_upgrade_preserves_exact_previous_index(self):
  self.prepare();self.draft('OFFLINE_DRAFTS/older.md');A.record_draft(self.root,'OFFLINE_DRAFTS/older.md');before=(self.root/A.CONFIG).read_bytes()
  self.local_cycle();d=self.config();self.assertEqual((self.root/d['previous_index']['file']).read_bytes(),before)
  self.assertEqual(d['drafts']['OFFLINE_DRAFTS/older.md'],json.loads(before)['drafts']['OFFLINE_DRAFTS/older.md'])
 def test_cycle_resume_is_read_only_and_remembers_exact_roles(self):
  first=self.local_cycle();before={str(p.relative_to(self.root)):p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
  again=A.resume_local(self.root);self.assertEqual(first,again)
  self.assertEqual(before,{str(p.relative_to(self.root)):p.read_bytes() for p in self.root.rglob('*') if p.is_file()})
  self.assertEqual(again['local_artifacts']['script']['file'],'OFFLINE_DRAFTS/script-v1.md')
  self.assertEqual(again['local_artifacts']['visual_treatment']['file'],'OFFLINE_DRAFTS/treatment-v1.md')
 def test_cycle_v2_resume_never_guesses_roles_or_silently_upgrades(self):
  self.prepare();raw=(self.root/A.CONFIG).read_bytes()
  with self.assertRaises(ValueError):A.resume_local(self.root)
  self.assertEqual(raw,(self.root/A.CONFIG).read_bytes())
 def test_cycle_repeated_init_does_not_add_versions_or_backups(self):
  self.prepare();self.local_cycle();before={str(p.relative_to(self.root)):p.read_bytes() for p in self.root.rglob('*') if p.is_file()};self.local_cycle()
  self.assertEqual(before,{str(p.relative_to(self.root)):p.read_bytes() for p in self.root.rglob('*') if p.is_file()})
 def test_cycle_unknown_and_external_history_unchanged(self):
  hist=self.root/'historical.jsonl';hist.write_text('SYNTHETIC history UNKNOWN, never a current state');self.local_cycle()
  self.assertEqual(hist.read_text(),'SYNTHETIC history UNKNOWN, never a current state');self.assertEqual(self.config()['accounting'],'UNKNOWN_NOT_RESET_EXTERNAL_AUTHORITY_REQUIRED')
  self.assertTrue(all(v is False for v in A.resume_local(self.root)['permissions'].values()))
 def test_cycle_missing_treatment_does_not_commit_partial_fresh_state(self):
  self.draft('OFFLINE_DRAFTS/script-v1.md')
  with self.assertRaises((ValueError,OSError)):A.init_local(self.root,'brief.md','outline.md','OFFLINE_DRAFTS/script-v1.md','OFFLINE_DRAFTS/absent.md')
  self.assertFalse((self.root/A.CONFIG).exists())
 def test_cycle_missing_artifact_preserves_existing_v2(self):
  self.prepare();before=(self.root/A.CONFIG).read_bytes()
  with self.assertRaises((ValueError,OSError)):A.init_local(self.root,'brief.md','outline.md','OFFLINE_DRAFTS/absent.md','OFFLINE_DRAFTS/also-absent.md')
  self.assertEqual(before,(self.root/A.CONFIG).read_bytes());self.assertFalse((self.root/'.ledger').exists())
 def test_cycle_changed_registered_draft_fails_without_overwriting_index(self):
  self.local_cycle();before=(self.root/A.CONFIG).read_bytes();(self.root/'OFFLINE_DRAFTS/script-v1.md').write_text('Changed')
  with self.assertRaises(ValueError):A.resume_local(self.root)
  self.assertEqual(before,(self.root/A.CONFIG).read_bytes())
 def test_cycle_changed_source_hash_fails_on_resume(self):
  self.local_cycle();(self.root/'evidence.md').write_text('Changed')
  with self.assertRaises(ValueError):A.resume_local(self.root)
 def test_cycle_valid_source_revision_is_stale_not_reapproved(self):
  self.local_cycle();(self.root/'outline.md').write_text('Valid new outline');d=A.resume_local(self.root)
  self.assertEqual(d['status'],'LOCAL_SOURCE_REVIEW_REQUIRED');self.assertFalse(d['local_project_ready']);self.assertFalse(d['production_authorized'])
  with self.assertRaises(ValueError):self.local_cycle()
 def test_cycle_new_versions_selected_explicitly_preserve_old_associations(self):
  self.local_cycle();old=self.config()['drafts'].copy();(self.root/'outline.md').write_text('New outline')
  self.draft('OFFLINE_DRAFTS/script-v2.md');self.draft('OFFLINE_DRAFTS/treatment-v2.md')
  d=A.init_local(self.root,'brief.md','outline.md','OFFLINE_DRAFTS/script-v2.md','OFFLINE_DRAFTS/treatment-v2.md')
  self.assertTrue(d['local_project_ready']);self.assertEqual(self.config()['drafts']['OFFLINE_DRAFTS/script-v1.md'],old['OFFLINE_DRAFTS/script-v1.md'])
 def test_cycle_role_metadata_cannot_grant_or_invent_artifacts(self):
  self.local_cycle();p=self.root/A.CONFIG;raw=p.read_bytes()
  for mutation in ('permission','schema','role','unregistered','extra'):
   d=json.loads(raw)
   if mutation=='permission':d['permissions']['production']=True
   elif mutation=='schema':d['schema']='unknown'
   elif mutation=='role':d['local_artifacts']['script']=d['local_artifacts']['visual_treatment']
   elif mutation=='unregistered':d['local_artifacts']['script']='OFFLINE_DRAFTS/not-registered.md'
   else:d['production_authorized']=True
   p.write_text(json.dumps(d))
   with self.subTest(mutation=mutation),self.assertRaises(ValueError):A.resume_local(self.root)
  p.write_bytes(raw)
 def test_cycle_previous_index_tamper_rejected(self):
  self.prepare();self.local_cycle();backup=self.root/self.config()['previous_index']['file'];backup.write_bytes(backup.read_bytes()+b' ')
  with self.assertRaises(ValueError):A.resume_local(self.root)
 def test_cycle_interrupted_upgrade_preserves_old_index_and_retries(self):
  self.prepare();before=(self.root/A.CONFIG).read_bytes()
  with patch.object(W,'atomic',side_effect=OSError('SYNTHETIC interruption before commit')):
   with self.assertRaises(OSError):self.local_cycle()
  self.assertEqual(before,(self.root/A.CONFIG).read_bytes())
  self.assertEqual(len(list((self.root/'.ledger/local-authoring').glob('*.json'))),1)
  self.assertEqual(self.local_cycle()['status'],'LOCAL_PROJECT_READY')
 def test_cycle_deleted_upgraded_index_not_reset(self):
  self.prepare();self.local_cycle();(self.root/A.CONFIG).unlink()
  with self.assertRaises(ValueError):self.local_cycle()
 def test_cycle_invalid_official_identity_never_falls_back(self):
  self.local_cycle();(self.root/'PROJECT.json').write_text('{}')
  with self.assertRaises(ValueError):A.resume_local(self.root)
  with self.assertRaises(ValueError):self.local_cycle()
  with self.assertRaises(ValueError):W.status(self.root)
 def test_cycle_local_state_cannot_satisfy_production_consumers(self):
  self.local_cycle()
  with self.assertRaises((ValueError,OSError)):W.load_project(self.root)
  with self.assertRaises((ValueError,OSError)):W.packet(self.root,self.root.parent/'never-created.zip')
  self.assertEqual(A.resume_local(self.root)['independent_review'],'NOT_RUN')
 def test_cycle_status_resumes_same_registered_artifacts(self):
  self.local_cycle();d=W.status(self.root)
  self.assertEqual(d['stage'],'LOCAL_PROVISIONAL');self.assertEqual(d['local_artifacts'],A.resume_local(self.root)['local_artifacts'])
 def test_cycle_workflow_start_validates_sources_not_just_marker(self):
  import kit as K
  self.local_cycle()
  with patch.object(K,'verify',return_value={'errors':[]}):
   d=K.inspect_project(self.root);self.assertEqual(d['mode'],'LOCAL_PROJECT_VALIDATED');self.assertEqual(d['local_project']['status'],'LOCAL_PROJECT_READY')
   (self.root/'evidence.md').write_text('Broken');d=K.inspect_project(self.root)
  self.assertEqual(d['status'],'BLOCKED_INVALID_RECORD');self.assertIsNone(d['local_project'])
 def test_cycle_init_and_resume_cli(self):
  import contextlib
  self.draft('OFFLINE_DRAFTS/script-v1.md');self.draft('OFFLINE_DRAFTS/treatment-v1.md')
  with contextlib.redirect_stdout(io.StringIO()):
   self.assertEqual(W.main(['init-local',str(self.root),'--brief','brief.md','--outline','outline.md','--script','OFFLINE_DRAFTS/script-v1.md','--visual-treatment','OFFLINE_DRAFTS/treatment-v1.md']),0)
   self.assertEqual(W.main(['resume-local',str(self.root)]),0)
 def test_registered(self):self.assertIn('test_offline_authoring.py',M.CANONICAL_TEST_SUITES)
if __name__=='__main__':unittest.main(verbosity=2)
