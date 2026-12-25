"""Synthetic offline fixtures: consistency/negative CLI cases, not source truth or real review."""
import copy
import csv
import hashlib
import importlib.util
import io
import os
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT));sys.path.insert(0, str(ROOT/'SYSTEM/scripts/python'))
import research_bridge as B
import evidence_tools as E
import project_workflow as W
import channel_contract as C
import owner_state as O
from SYSTEM.tests.regression_fixtures import test_state


def fixture(slug='road-funding', episode=1, include_youtube=True):  # sealed E1 floor: front init binds catalogue identity from E2
    if not os.environ.get('LEDGER_OWNER_STATE'):test_state()
    state=O.session_state()
    key = 'RUN-' + datetime.now(timezone.utc).strftime('%Y%m%d') + '-' + slug + '-e' + str(episode)
    ending = slug + '_E' + str(episode)
    names = {k: p + '_' + ending + ext for k, p, ext in [
        ('validation','Episode_Validation','.md'),('brief','Episode_Research_Brief','.md'),
        ('ledger','Episode_Claim_Ledger','.csv'),('decision','Episode_Decision_Log','.md'),
        ('research','Episode_Research','.md')]}
    review = {'status':'UNTESTED','method':'NOT_REVIEWED','reviewer_id':None,'limitations':'Synthetic fixture, no real review.'}
    source_text = 'Run Key: '+key+'\nTranscript coverage: 1/1\nTranscript gate: COMPLETE\nSynthetic research excerpt: the public authority collected a dedicated charge.\n'
    sources = [{'id':'S1','kind':'primary','reference':'https://example.org/synthetic','locator':'Synthetic page 1','accessed':'excerpt','excerpt':'the public authority collected a dedicated charge.','evidence_file':names['research'],'sha256':B.digest(source_text.encode()),'limitations':'Fictional test source, not research.'}]
    q = {'id':'Q1','question':'Who collected the charge?','origin':{'kind':'creator_hypothesis','reference':'Existing research note: synthetic audience question.'},'proposed_answer':'A named public authority.','claim_refs':['C1'],'payoff':'Trace the collection step.','placement':'planned section funding-path','limitations':'Synthetic only.','review':review}
    concepts=[]
    for n, angle in enumerate(('The payer path','The collection authority','The earmarking boundary'),1):
        concepts.append({'id':'P'+str(n),'title':['Who Collected the Charge?','The Authority Behind the Bill','What the Payment Did Not Prove'][n-1],'thumbnail_text':['FOLLOW THE BILL','WHO COLLECTS?','ONE STEP ONLY'][n-1],'visual_concept':['A named payment trail','Authority document with collection route','Boundary between collection and use'][n-1],'angle':angle,'curiosity_gap':'Which institution performs this step?','audience_promise':'Understand a documented collection step.','claim_refs':['C1'],'question_refs':['Q1'],'payoff_placement':'planned section funding-path','risk':'Synthetic support does not establish a real claim.','review':review})
    record={'schema':B.SCHEMA,'run_key':key,'claim_ledger':names['ledger'],'sources':sources,'questions':[q],'concepts':concepts,'comments':[],'review':review}
    decision={'schema':B.DECISION_SCHEMA,'decision':'SELECT','eligibility':{k:{'state':'PASS','basis':'Synthetic eligibility declaration, not approval.'} for k in ('channel_fit','evidence','permissions','production_feasibility')},'comparison':{k:{'state':'UNKNOWN','note':'No real measurement.','reference':None,'value':None} for k in ('demand','evidence_quality','differentiation','production_cost')},'unknowns':['Synthetic demand unknown.'],'next_material_action':'None in fixture; real agent must assess actual evidence.','cumulative_budget_reference':state['head_sha256'],'cumulative_api_calls':state['cumulative_api_calls']}
    decision['selection']={'policy':B.SELECTION_POLICY,'route':'MARKET_LED','audience':'Synthetic viewers interested in public funding history.','viewing_context':'BROWSE','reason_to_choose':'Follow a documented collection step with a visible proof boundary.','proof_claim_refs':['C1'],
        'market_basis':{'confidence':'SUPPORTED','reference':'Synthetic existing demand card D1; not actual market evidence.','relevance':'TRANSFERABLE_MECHANISM','basis':'Synthetic funding-story lead, exact-angle response unknown.','source_relationship':'SHARED','audience_overlap':'UNKNOWN','overlap_reference':None},
        'test_plan':{'resource_boundary':'Existing synthetic limit reference; no calls or production commissioned.','falsifier':'Observed viewers consistently fail to receive the promised mechanism; inspect scope and sample before inference.','post_publication_observation':'Only if actually published with approval and supplied analytics; manual, versioned, context/window explicit.','stop_condition':'Existing cumulative limit or unsupported essential payoff; no automatic expansion.'}}
    selection = decision['selection']
    topic_files = {'evidence/topic_check/topic_check.csv': b'topic,verdict\nSynthetic promise family,OPEN\n', 'evidence/topic_check/manifest.json': b'{"observed_at":"2026-01-01T00:00:00Z","note":"SYNTHETIC TEST ONLY"}', 'evidence/topic_check/topic_check_videos.csv': ('topic,video_id,channel_id,views\n'+''.join('Synthetic promise family,'+vid+',SYNTHETIC-channel-'+str(i)+',120000\n' for i,vid in enumerate(('abcdefghijk','lmnopqrstuv','0123456789_')))).encode()}
    selection['topic_check_topic'] = 'Synthetic promise family'
    selection['topic_check_evidence'] = {n:B.digest(raw) for n,raw in topic_files.items()}
    selection['market_basis']['witness_videos'] = [{'video_id':vid, 'channel_id':'SYNTHETIC-channel-'+str(i), 'views':120000, 'subscribers':5000, 'published_at':'2026-01-01', 'transferability_basis':'Synthetic mechanism/promise match, not creator fame or real demand.'} for i,vid in enumerate(('abcdefghijk','lmnopqrstuv','0123456789_'))]
    selection['market_basis']['counter_examples'] = 'Synthetic same-topic underperformance: unclear collection payoff; proposal makes the payment path explicit. Not real research.'
    claim={'claim_id':'C1','run_key':key,'claim':'A public authority collected a charge (synthetic).','source_refs':'S1','evidence_status':'SUPPORTED','scope_basis':'Synthetic USD nominal, test period, one collection step; no actual amount.','limitations':'No real facts verified.','contradictions':'None in fixture, not a real search result.'}
    youtube_files={}
    if include_youtube:
        from test_owner_subtitle_stop_v16 import OwnerSubtitleStop
        import research_stage as RS
        helper=OwnerSubtitleStop('runTest');helper.setUp()
        try:
            helper.ready();_,brief=RS.read_brief(helper.root,'brief.md')
            record['youtube_audit']=copy.deepcopy(brief['youtube_audit'])
            youtube_files={n:(helper.root/n).read_bytes() for n in RS.refs(record['youtube_audit'])}
        finally:helper.doCleanups()
    return {'key':key,'names':names,'record':record,'decision':decision,'claims':[claim],'source_text':source_text,'topic_files':topic_files,'youtube_files':youtube_files}


def payload(f):
    n=f['names']; raw=io.StringIO(); w=csv.DictWriter(raw,fieldnames=list(f['claims'][0]));w.writeheader();w.writerows(f['claims'])
    gate='Transcript coverage: 1/1\nTranscript gate: COMPLETE\n'
    files={n['research']:f['source_text'].encode(),n['ledger']:raw.getvalue().encode(),
        n['validation']:(f"Run Key: {f['key']}\nSafe for production: yes\nProduction gate: OPEN\nAdvice gate: PASS\nRisk tier: LOW\nAudited competitor videos: 1\n"+gate+'Research bridge: '+B.SCHEMA+'\nSelection policy: '+B.SELECTION_POLICY+'\n').encode(),
        n['brief']:(f"Run Key: {f['key']}\n"+gate+'\n## RESEARCH TO STORY\n```json\n'+json.dumps(f['record'])+'\n```\n').encode(),
        n['decision']:(f"Run Key: {f['key']}\n\n## TOPIC DECISION\n```json\n"+json.dumps(f['decision'])+'\n```\n').encode()}
    native={'schema_version':'synthetic-test-v1','extractor_version':'synthetic-not-a-live-run','run_id':'SYNTHETIC_NATIVE_RUN','created_at':'2026-01-01T00:00:00Z','updated_at':'2026-01-01T00:00:00Z','total_videos':1,'covered':1,'needs_review':[],'missing':[],'gate':'COMPLETE','waiver':None,'per_video':[{'video_id':'abcdefghijk','title':'Fictional fixture','url':'https://example.org/fixture','transcript_status':'imported','error':None,'covered':True}]}
    files['native/transcript_gate.json']=json.dumps(native).encode()
    files['native/TRANSCRIPT_PROVENANCE.json']=json.dumps({'schema':'ledger.native-transcript-transfer.v1','run_key':f['key'],'native_run_id':native['run_id'],'gate_sha256':B.digest(files['native/transcript_gate.json']),'source_reference':'Synthetic offline fixture only','observed_at':'2026-01-01T00:00:00Z','privacy_review':'Synthetic contains no real private data','limitations':'NOT real collector execution or review'}).encode()
    files.update(f['topic_files']);files.update(f.get('youtube_files',{}))
    files['REGISTRY_ROW.json']=json.dumps(O.registry_row(f['key'],f['decision'],B.digest(files[n['brief']]),B.digest(files[n['decision']]))).encode()
    manifest='| file | role (table #) | required_at | sha256 |\n|---|---|---|---|\n'
    for name,raw in files.items():manifest+='| '+name+' | test | pack | '+B.digest(raw)+' |\n'
    manifest+='| HANDOFF_README.md | 9 | pack | self |\n'
    files['HANDOFF_README.md']=(f"Run Key: {f['key']}\n"+gate+'Research bridge: '+B.SCHEMA+'\nSelection policy: '+B.SELECTION_POLICY+'\n'+manifest).encode()
    return files


def archive(path, files):
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
        for n,b in files.items():z.writestr(n,b)


def current_visual_fixture(brief):
    # Synthetic declarations only, so the old channel preflight reaches the
    # research/hash assertions. No real visual review or render is asserted.
    import commercial_motion as CM
    d=CM.blank();d['art_direction']={k:'SYNTHETIC fixture declaration, not actual visual approval.' for k in CM.DIMENSIONS}
    d['beats']=[{'id':'SYNTHETIC-BEAT',**{k:'SYNTHETIC fixture consequence; no real commercial claim.' for k in ('narrative_question','before','visible_action','after','illustration','continuity')}}]
    brief['visuals']['commercial_treatment']=d
    brief['visuals']['commercial_motion_policy']=CM.POLICY

class ResearchBridgeTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.f=fixture()
    def tearDown(self):self.tmp.cleanup()
    def result(self):return B.inspect_payload(payload(self.f))
    def blocked(self):
        with self.assertRaises((ValueError,KeyError,TypeError)):self.result()
    def comment(self):
        return {'id':'comment-1','excerpt':'Could this mean a loss?','source_reference':'https://example.org/video#comment-1','observed_at':None,'video_timestamp':None,'public_engagement':None,'sampling_method':'Owner-supplied selected excerpt.','truncation_limits':'One selected comment, not a population sample.','labels':['alleged_correction','ambiguous'],'verification':'UNTESTED','verification_source_refs':[],'audience_prevalence':None,'review':copy.deepcopy(self.f['record']['review'])}
    def project(self):
        root=self.root/'project';W.init(root,'host','02_STORYBOARD.md',self.f['key'],[])
        # Satisfy the new image-first treatment so these tests reach research identity gates.
        p=root/'CHANNEL_BRIEF.json';b=json.loads(p.read_text());b['visuals']['treatment']={k:'Synthetic visual treatment; not actual scene approval.' for k in b['visuals']['treatment']};b['visuals']['silent_story']={'silent_thesis':'Synthetic visible collection story.','vocabulary':[{'concept':'payment','form':'One identifiable payment document.','distinction':'Not a loan or company ownership.'}]};current_visual_fixture(b);p.write_text(json.dumps(b))
        p=root/'research/episode.zip';p.parent.mkdir();archive(p,payload(self.f));return root
    def test_valid_not_truth_or_approval(self):
        d=self.result();self.assertFalse(d['production_authorized']);self.assertEqual(d['factual_correctness'],'NOT_PROVEN');self.assertEqual(d['semantic_diversity'],'NOT_PROVEN')
    def test_reusable_two_unrelated_topics_and_episode_ids(self):
        for slug,ep in [('road-funding',7),('patent-licensing',23)]:
            f=fixture(slug,ep);self.assertEqual(B.inspect_payload(payload(f))['run_key'],f['key'])
    def test_exactly_three_concepts(self):self.f['record']['concepts'].pop();self.blocked()
    def test_four_concepts_rejected(self):
        c=copy.deepcopy(self.f['record']['concepts'][0]);c['id']='P4';self.f['record']['concepts'].append(c);self.blocked()
    def test_duplicate_concept_id(self):self.f['record']['concepts'][1]['id']='P1';self.blocked()
    def test_duplicate_declared_angle(self):self.f['record']['concepts'][1]['angle']=self.f['record']['concepts'][0]['angle'];self.blocked()
    def test_repeated_title_not_distinct(self):self.f['record']['concepts'][1]['title']=self.f['record']['concepts'][0]['title'];self.blocked()
    def test_thumbnail_text_not_title(self):self.f['record']['concepts'][0]['thumbnail_text']=self.f['record']['concepts'][0]['title'];self.blocked()
    def test_missing_concept_support(self):self.f['record']['concepts'][0]['claim_refs']=[];self.blocked()
    def test_unknown_claim_reference(self):self.f['record']['concepts'][0]['claim_refs']=['C404'];self.blocked()
    def test_unresolved_cannot_support_promise(self):self.f['claims'][0]['evidence_status']='UNRESOLVED';self.blocked()
    def test_unverified_unresolved_alias_and_still_blocked_from_promises(self):
        from unittest.mock import patch
        import front_research as F
        self.f['claims'].append({**self.f['claims'][0], 'claim_id':'U1', 'evidence_status':'UNVERIFIED'})
        self.result()
        self.f['claims'][0]['evidence_status']='UNVERIFIED';self.blocked()
        self.assertEqual(B.evidence_status('UNVERIFIED'),B.evidence_status('UNRESOLVED'))
        self.assertNotEqual(B.evidence_status('UNVERIFIED'),B.evidence_status('SUPPORTED'))
        pack=self.root/'alias.zip'
        with zipfile.ZipFile(pack,'w') as z:
            z.writestr('Episode_Claim_Ledger_test_E1.csv','claim_id,claim,evidence_status,limitations,source_refs,source_urls,source_locator\nU1,Unverified,UNRESOLVED,Unknown,S1,https://example.org,loc\n')
        q={'claim_id':'U1','text':'Unverified','evidence_status':'UNVERIFIED','limitations':'Unknown','source':{'refs':['S1'],'urls':['https://example.org'],'locator':'loc'}}
        with patch.object(B,'inspect_pack',return_value={}), patch('front_text.ledger',return_value={'claims':[q]}), patch.object(F,'project',return_value={'run_key':'RUN-x','front_ledger':{'sha256':'0'*64}}), patch.object(F,'publish_dir'), patch.object(F,'atomic'), patch('front_safety.finish_stage',side_effect=lambda root,stage,value:value):
            self.assertEqual(F.bind(self.root,pack)['status'],'VERIFIED_NATIVE_RESEARCH')
            q['evidence_status']='SUPPORTED'
            with self.assertRaisesRegex(ValueError,'wording/status/limitation mismatch'):F.bind(self.root,pack)
    def test_contradicted_cannot_support_promise(self):self.f['claims'][0]['evidence_status']='CONTRADICTED';self.blocked()
    def test_competitor_not_automatic_authority(self):self.f['record']['sources'][0]['kind']='competitor';self.blocked()
    def test_viewer_not_automatic_authority(self):self.f['record']['sources'][0]['kind']='viewer';self.blocked()
    def test_metadata_not_read(self):
        s=self.f['record']['sources'][0];s['accessed']='metadata';s['excerpt']=None;self.blocked()
    def test_abstract_not_full_source(self):
        s=self.f['record']['sources'][0];s['accessed']='abstract';s['excerpt']=None;self.blocked()
    def test_changed_source_hash(self):self.f['record']['sources'][0]['sha256']='0'*64;self.blocked()
    def test_excerpt_must_be_in_captured_file(self):self.f['record']['sources'][0]['excerpt']='Invented phrase';self.blocked()
    def test_duplicate_source_id(self):self.f['record']['sources'].append(copy.deepcopy(self.f['record']['sources'][0]));self.blocked()
    def test_claim_scope_required(self):self.f['claims'][0]['scope_basis']='';self.blocked()
    def test_contradictions_not_silently_missing(self):self.f['claims'][0]['contradictions']='';self.blocked()
    def test_duplicate_claim_id(self):self.f['claims'].append(dict(self.f['claims'][0]));self.blocked()
    def test_wrong_claim_run_key(self):self.f['claims'][0]['run_key']='RUN-wrong';self.blocked()
    def test_question_origin_documented(self):self.f['record']['questions'][0]['origin']['reference']='';self.blocked()
    def test_unknown_comment_origin(self):self.f['record']['questions'][0]['origin']={'kind':'comment','reference':'absent'};self.blocked()
    def test_payoff_location_required(self):self.f['record']['questions'][0]['placement']='';self.blocked()
    def test_no_comments_valid(self):self.assertEqual(self.result()['comments'],0)
    def test_multilabel_ambiguous_comment(self):self.f['record']['comments']=[self.comment()];self.assertEqual(self.result()['comments'],1)
    def test_alleged_correction_stays_unverified(self):
        c=self.comment();self.f['record']['comments']=[c];self.result();self.assertEqual(c['verification'],'UNTESTED')
    def test_correction_cannot_claim_unlinked_check(self):
        c=self.comment();c['verification']='CHECKED_AGAINST_SOURCES';self.f['record']['comments']=[c];self.blocked()
    def test_correction_has_declared_source_check_not_truth_badge(self):
        c=self.comment();c['verification']='CHECKED_AGAINST_SOURCES';c['verification_source_refs']=['S1'];self.f['record']['comments']=[c];self.assertEqual(self.result()['factual_correctness'],'NOT_PROVEN')
    def test_comment_sample_not_audience_prevalence(self):
        c=self.comment();c['audience_prevalence']=0.8;self.f['record']['comments']=[c];self.blocked()
    def test_comment_sampling_limits_required(self):
        c=self.comment();c['truncation_limits']='';self.f['record']['comments']=[c];self.blocked()
    def test_unknown_engagement_stays_null(self):
        c=self.comment();self.f['record']['comments']=[c];self.result();self.assertIsNone(c['public_engagement'])
    def test_review_provenance_cannot_be_synthetic_human_pass(self):
        self.f['record']['concepts'][0]['review']={'status':'REVIEWED','method':'HUMAN','reviewer_id':None,'limitations':'not authenticated'};self.blocked()
    def test_reviewed_declared_agent_not_authenticated_human(self):
        self.f['record']['review']={'status':'REVIEWED','method':'AGENT','reviewer_id':'fixture','limitations':'Agent declaration only.'};self.assertEqual(self.result()['reviewer_authenticity'],'NOT_AUTHENTICATED')
    def test_high_demand_cannot_rescue_missing_evidence(self):
        self.f['decision']['eligibility']['evidence']['state']='UNKNOWN';self.f['decision']['comparison']['demand']={'state':'OBSERVED','value':100000000,'note':'Synthetic high demand','reference':'fixture only'};self.blocked()
    def test_unknown_comparison_not_zero(self):self.f['decision']['comparison']['demand']['value']=0;self.blocked()
    def test_defer_not_handoff(self):self.f['decision']['decision']='DEFER';self.blocked()
    def test_budget_reference_required(self):self.f['decision']['cumulative_budget_reference']='';self.blocked()
    def test_handoff_manifest_hash_drift(self):
        p=payload(self.f);p[self.f['names']['research']]+=b' changed';
        with self.assertRaises(ValueError):B.inspect_payload(p)
    def test_transcript_blocked_never_pass(self):
        p=payload(self.f);p[self.f['names']['validation']]=p[self.f['names']['validation']].replace(b'Transcript gate: COMPLETE',b'Transcript gate: BLOCKED')
        with self.assertRaises(ValueError):B.inspect_payload(p)
    def test_missing_waiver_record_rejected(self):
        p=payload(self.f);p[self.f['names']['validation']]=p[self.f['names']['validation']].replace(b'COMPLETE',b'WAIVED (w1, 2026-01-01, abcdefghijk)')
        with self.assertRaises(ValueError):B.inspect_payload(p)
    def test_draft_final_thumbnail_folder_rejected(self):
        p=payload(self.f);p['thumbnails/concepts.json']=b'{}'
        with self.assertRaises(ValueError):B.inspect_payload(p)
    def test_duplicate_json_key_refused(self):
        with self.assertRaises(ValueError):B.strict_json('{"a":1,"a":2}')
    def test_nonfinite_json_refused(self):
        with self.assertRaises(ValueError):B.strict_json('{"a":NaN}')
    def test_numeric_overflow_json_refused(self):
        with self.assertRaises(ValueError):B.strict_json('{"value":1e999}')
    def test_source_manager_rejects_missing_active_integration(self):
        sys.path.insert(0,str(ROOT));from SYSTEM import manager as M
        out=M.render(ROOT)
        for role in ('AI1_Research_Agent','AI2_Pipeline_Agent'):
            for name in ('RESEARCH_STORY.md','TOOLS/research_bridge.py'):
                changed=dict(out);del changed[role+'/'+name]
                with self.assertRaises(ValueError):M.validate_research_bridge(changed)
            changed=dict(out);key=role+'/WORKFLOW.md';changed[key]=changed[key].replace(b'`RESEARCH_STORY.md`',b'`MISSING.md`')
            with self.assertRaises(ValueError):M.validate_research_bridge(changed)
    def test_draft_does_not_mint_run_key(self):
        f=self.f;f['record']['run_key']=None;f['claims'][0]['run_key']='';p=payload(f)
        self.assertEqual(B.validate_story(f['record'],p[f['names']['ledger']],p,draft=True)['concepts'],3)
        with self.assertRaises(ValueError):B.validate_story(f['record'],p[f['names']['ledger']],p)
    def test_zip_and_existing_cli_execute(self):
        p=self.root/'pack.zip';archive(p,payload(self.f));cmd=[sys.executable,'-B',str(ROOT/'SYSTEM/scripts/python/evidence_tools.py'),'episode-check',str(p)]
        # Real CLI cannot inherit in-process test bootstrap: no OS trust is provisioned.
        result=subprocess.run(cmd,capture_output=True,text=True);self.assertNotEqual(result.returncode,0);self.assertTrue(any(x in result.stderr+result.stdout for x in ('trust','Trust','OWNER_STATE_HEAD')),result.stderr+result.stdout)
        self.assertFalse(B.inspect_pack(p)['production_authorized'])
    def test_real_cli_rejects_reserved_member(self):
        p=self.root/'pack.zip';d=payload(self.f);d['CONOUT$.json']=b'{}';archive(p,d)
        result=subprocess.run([sys.executable,'-B',str(ROOT/'SYSTEM/scripts/python/evidence_tools.py'),'episode-check',str(p)],capture_output=True,text=True);self.assertNotEqual(result.returncode,0);self.assertIn('nonportable',result.stderr)
    def test_zip_symlink_rejected(self):
        p=self.root/'pack.zip'
        with zipfile.ZipFile(p,'w') as z:
            info=zipfile.ZipInfo('link');info.create_system=3;info.external_attr=0o120777<<16;z.writestr(info,'target')
        with self.assertRaises(ValueError):B.inspect_pack(p)
    def test_new_project_requires_bound_original_packet(self):
        root=self.project();self.assertEqual(W.load_project(root)['research_contract'],B.SCHEMA)
        self.assertTrue(any('research EpisodePack' in x for x in C.inspect(root)['errors']))
    def test_attach_updates_existing_project_inputs(self):
        root=self.project();d=W.attach_research(root,'research/episode.zip');c=W.load_project(root)
        self.assertIn('research/episode.zip',c['inputs']);self.assertEqual(c['research_pack']['sha256'],d['research_pack']['sha256']);self.assertEqual(d['approval'],'NOT_GRANTED')
    def test_attach_no_silent_replacement(self):
        root=self.project();W.attach_research(root,'research/episode.zip');p=root/'research/other.zip';archive(p,payload(self.f))
        with self.assertRaises(ValueError):W.attach_research(root,'research/other.zip')
    def test_project_run_key_mismatch(self):
        root=self.project();f=fixture('patent-licensing',23);archive(root/'research/episode.zip',payload(f))
        with self.assertRaises(ValueError):W.attach_research(root,'research/episode.zip')
    def test_research_input_hash_in_inventory(self):
        root=self.project();W.attach_research(root,'research/episode.zip');before=W.snapshot(root,W.load_project(root));self.assertIn('research/episode.zip',before['files'])
    def test_changed_original_packet_blocks_channel_phase(self):
        root=self.project();W.attach_research(root,'research/episode.zip');p=root/'research/episode.zip';p.write_bytes(p.read_bytes()+b'changed');self.assertTrue(any('EpisodePack changed' in x for x in C.inspect(root)['errors']))
    def test_legacy_without_marker_not_migrated(self):
        root=self.root/'legacy';W.init(root,'host','story.md','old-key',[],channel_contract=False);self.assertNotIn('research_pack',W.load_project(root))
        with self.assertRaises(ValueError):W.attach_research(root,'pack.zip')
    def test_project_attach_cli_route(self):
        root=self.project();result=subprocess.run([sys.executable,'-B',str(ROOT/'run.py'),'project','attach-research',str(root),'--pack','research/episode.zip'],capture_output=True,text=True)
        # A separate agent process has no synthetic trust bootstrap: fail closed.
        self.assertNotEqual(result.returncode,0);self.assertRegex(result.stderr+result.stdout,r'OWNER_STATE_HEAD|trust|public')
        self.assertNotIn('research_pack',W.load_project(root))
        W.attach_research(root,'research/episode.zip')
        self.assertIn('research_pack',W.load_project(root))
    def test_both_role_actual_exports_have_modules_routes_and_state(self):
        sys.path.insert(0,str(ROOT));from SYSTEM import manager as M
        out=M.render(ROOT)
        for role in ('AI1_Research_Agent','AI2_Pipeline_Agent'):
            self.assertIn(role+'/TOOLS/research_bridge.py',out)
            for entry in ('START_PROMPT.md','WORKFLOW.md'):self.assertIn(b'`RESEARCH_STORY.md`',out[role+'/'+entry])
            self.assertIn(b'research_pack_check',out[role+'/channel_contract.py'])
        self.assertEqual(out['AI1_Research_Agent/RESEARCH_STORY.md'],out['AI2_Pipeline_Agent/RESEARCH_STORY.md'])
    def test_script_review_requires_original_research_archive(self):
        # Exercise the actual channel phase with real hash-consistent synthetic receipt files.
        root=self.project();W.attach_research(root,'research/episode.zip')
        brief=C.template(self.f['key']);brief['visuals']['silent_story']={'silent_thesis':'Synthetic visible collection story.','vocabulary':[{'concept':'payment','form':'One identifiable payment document.','distinction':'Not a loan or company ownership.'}]};brief['visuals']['treatment']={k:'Synthetic visual treatment; not actual scene approval.' for k in brief['visuals']['treatment']};brief['topic']={'title':'Synthetic US case','us_connection':'A US collection authority','viewer_stakes':'Who collected the charge?'}
        current_visual_fixture(brief)
        brief['story']={'opening_hook':'Who collects?','central_promise':'Trace the collection.','ending_payoff':'Name the authority.','question_payoff_chain':[{'question':'Who?','payoff':'Authority','placement':'ending'}]}
        (root/'01_SCRIPT.md').write_text('Synthetic script; not production.')
        project=W.load_project(root);project['inputs'].append('01_SCRIPT.md');project['authoritative']={'script':{'file':'01_SCRIPT.md','sha256':C.sha(root/'01_SCRIPT.md')}};(root/'PROJECT.json').write_text(json.dumps(project))
        for name,scope,files in [('script_source_review','script-source-review',['01_SCRIPT.md']),('engineering_preflight','final-route-feasibility',['PROJECT.json'])]:
            d={'scope':scope,'result':'PASS','limitations':'Synthetic fixture, no actual review.','publication_authorized':False,'producer_id':'p','reviewer_id':'r','inputs':[{'file':f,'sha256':C.sha(root/f)} for f in files]}
            p=root/(name+'.json');p.write_text(json.dumps(d));brief['evidence'][name]={'file':p.name,'sha256':C.sha(p)}
        (root/'CHANNEL_BRIEF.json').write_text(json.dumps(brief));self.assertTrue(any('original research EpisodePack' in x for x in C.inspect(root,'before-audio')['errors']))
        p=root/'script_source_review.json';d=json.loads(p.read_text());d['inputs'].append({'file':'research/episode.zip','sha256':C.sha(root/'research/episode.zip')});p.write_text(json.dumps(d));brief['evidence']['script_source_review']['sha256']=C.sha(p);(root/'CHANNEL_BRIEF.json').write_text(json.dumps(brief));self.assertFalse(C.inspect(root,'before-audio')['errors'])

    def selection(self):return self.f['decision']['selection']
    def test_limited_exact_angle_market_requires_defer_or_specific_permission(self):
        self.selection()['market_basis']['confidence']='LIMITED';self.blocked()
    def test_supported_transfer_declaration_valid(self):
        self.assertEqual(self.result()['selection_policy'],B.SELECTION_POLICY)
    def test_market_led_requires_supported_market_declaration(self):
        self.selection()['market_basis']['confidence']='UNKNOWN';self.blocked()
    def test_market_led_supported_declaration_not_prediction(self):
        v=self.selection();v['route']='MARKET_LED';v['market_basis']['confidence']='SUPPORTED';self.assertEqual(self.result()['outcome_guarantee'],'NOT_PROVEN')
    def test_shared_factual_origin_does_not_erase_market_response(self):
        self.selection()['market_basis']['source_relationship']='SHARED';self.result()
    def test_distinct_factual_sources_not_independent_audience_proof(self):
        v=self.selection()['market_basis'];v['source_relationship']='DISTINCT';self.result();self.assertEqual(v['audience_overlap'],'UNKNOWN')
    def test_missing_selection_blocks_current_handoff(self):
        del self.f['decision']['selection'];self.blocked()
    def test_historical_decision_still_readable_not_current_handoff(self):
        del self.f['decision']['selection'];B.validate_decision(self.f['decision']);self.blocked()
    def test_wrong_selection_policy_blocked(self):
        self.selection()['policy']='old';self.blocked()
    def test_unsupported_route_blocked(self):
        self.selection()['route']='GUARANTEED_VIRAL';self.blocked()
    def test_missing_viewer_blocked(self):
        self.selection()['audience']='';self.blocked()
    def test_missing_reason_to_choose_blocked(self):
        self.selection()['reason_to_choose']='';self.blocked()
    def test_unknown_viewing_context_is_not_fake_observation(self):
        self.selection()['viewing_context']='UNKNOWN';self.result()
    def test_invalid_viewing_context_blocked(self):
        self.selection()['viewing_context']='ALGORITHM';self.blocked()
    def test_irrelevant_lead_cannot_be_editorial_escape(self):
        self.selection()['market_basis']['relevance']='IRRELEVANT';self.blocked()
    def test_unknown_relevance_cannot_be_editorial_escape(self):
        self.selection()['market_basis']['relevance']='UNKNOWN';self.blocked()
    def test_missing_demand_reference_blocked(self):
        self.selection()['market_basis']['reference']='';self.blocked()
    def test_missing_transfer_reason_blocked(self):
        self.selection()['market_basis']['basis']='';self.blocked()
    def test_unknown_overlap_not_zero_or_independence(self):
        self.selection()['market_basis']['audience_overlap']=0;self.blocked()
    def test_observed_overlap_needs_reference(self):
        self.selection()['market_basis']['audience_overlap']='OBSERVED';self.blocked()
    def test_unknown_overlap_cannot_have_synthetic_reference(self):
        self.selection()['market_basis']['overlap_reference']='invented independent';self.blocked()
    def test_observed_overlap_declaration_remains_not_proven(self):
        v=self.selection()['market_basis'];v['audience_overlap']='OBSERVED';v['overlap_reference']='Synthetic overlap evidence only';self.assertEqual(self.result()['outcome_guarantee'],'NOT_PROVEN')
    def test_proof_claim_must_exist(self):
        self.selection()['proof_claim_refs']=['C404'];self.blocked()
    def test_proof_claim_refs_cannot_be_empty(self):
        self.selection()['proof_claim_refs']=[];self.blocked()
    def test_duplicate_proof_claim_refused(self):
        self.selection()['proof_claim_refs']=['C1','C1'];self.blocked()
    def test_high_demand_cannot_rescue_unresolved_selection_payoff(self):
        c=dict(self.f['claims'][0]);c['claim_id']='C2';c['evidence_status']='UNRESOLVED';self.f['claims'].append(c);self.selection()['proof_claim_refs']=['C2'];self.selection()['market_basis']['confidence']='SUPPORTED';self.blocked()
    def test_supported_selection_proof_must_reach_payoff(self):
        c=dict(self.f['claims'][0]);c['claim_id']='C2';self.f['claims'].append(c);self.selection()['proof_claim_refs']=['C2'];self.blocked()
    def test_resource_falsifier_observation_stop_required(self):
        for key in ('resource_boundary','falsifier','post_publication_observation','stop_condition'):
            with self.subTest(key=key):
                before=self.selection()['test_plan'][key];self.selection()['test_plan'][key]='';self.blocked();self.selection()['test_plan'][key]=before
    def test_missing_policy_footer_blocked_even_with_valid_manifest(self):
        files=payload(self.f);n=self.f['names']['validation'];old=files[n];files[n]=old.replace(('Selection policy: '+B.SELECTION_POLICY+'\n').encode(),b'');files['HANDOFF_README.md']=files['HANDOFF_README.md'].replace(B.digest(old).encode(),B.digest(files[n]).encode())
        with self.assertRaisesRegex(ValueError,'Selection policy'):B.inspect_payload(files)
    def test_bad_selection_actual_episode_check_cli(self):
        del self.f['decision']['selection'];p=self.root/'pack.zip';archive(p,payload(self.f));r=subprocess.run([sys.executable,'-B',str(ROOT/'SYSTEM/scripts/python/evidence_tools.py'),'episode-check',str(p)],capture_output=True,text=True)
        self.assertNotEqual(r.returncode,0);self.assertIn('selection policy',r.stderr)
    def test_bad_selection_actual_project_attach_no_mutation(self):
        del self.f['decision']['selection'];root=self.project();before=(root/'PROJECT.json').read_bytes()
        r=subprocess.run([sys.executable,'-B',str(ROOT/'run.py'),'project','attach-research',str(root),'--pack','research/episode.zip'],capture_output=True,text=True)
        self.assertNotEqual(r.returncode,0);self.assertEqual(before,(root/'PROJECT.json').read_bytes())
    def test_selection_manager_routing_and_identical_policy(self):
        from SYSTEM import manager as M
        out=M.render(ROOT);self.assertTrue(M.validate_audience_selection(out))
        self.assertEqual(out['AI1_Research_Agent/AUDIENCE_SELECTION.md'],out['AI2_Pipeline_Agent/AUDIENCE_SELECTION.md'])
    def test_selection_manager_negative_policy_entry_controller(self):
        from SYSTEM import manager as M
        out=M.render(ROOT)
        for role in ('AI1_Research_Agent','AI2_Pipeline_Agent'):
            for name in ('AUDIENCE_SELECTION.md','START_PROMPT.md','WORKFLOW.md'):
                bad=dict(out);key=role+'/'+name;bad[key]=b'' if name=='AUDIENCE_SELECTION.md' else bad[key].replace(b'`AUDIENCE_SELECTION.md`',b'`MISSING.md`')
                with self.assertRaises(ValueError):M.validate_audience_selection(bad)
        for name in M.AUTONOMY_CONTROLLERS:
            bad=dict(out);key='AI1_Research_Agent/TOOLS/Universal_System-v1.3.2/'+name;bad[key]=bad[key].replace(b'`../../AUDIENCE_SELECTION.md`',b'`../../MISSING.md`')
            with self.assertRaises(ValueError):M.validate_audience_selection(bad)
    def test_selection_policy_divergence_refused(self):
        from SYSTEM import manager as M
        out=M.render(ROOT);out['AI2_Pipeline_Agent/AUDIENCE_SELECTION.md']+=b' altered'
        with self.assertRaises(ValueError):M.validate_audience_selection(out)
    def test_scoring_formula_and_table_bytes_retained(self):
        # Fixed anchor from the supplied CURRENT checkpoint, verified against its ZIP.
        # The older pre-V30.3 anchor was already stale before this milestone.
        text=(ROOT/'../docs/archive/TOOLCHAIN-RULES/reference/research/Deep_Research.md').read_text()
        table=text[text.index('| Criterion | Weight |'):text.index('RULES\n',text.index('| Criterion | Weight |'))]
        self.assertEqual(hashlib.sha256(table.encode()).hexdigest(),'c9b8699ef4c4d59014315a827a0867f0f344a8633d2bc93432c351bf8546d4ce')

if __name__=='__main__':unittest.main(verbosity=2)
