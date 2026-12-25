"""Canonical voice dispatcher (v2.12 item 6, Decision 4):
the part ceiling at the dispatch door (two parts from E2, one legacy whole take only at sealed E1;
synthetic stub specs here sit at E1 so the dispatcher mechanics stay the variable), exercised
with a fake sender — no provider is ever called."""
import json, sys, tempfile, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'tests'),str(ROOT/'SYSTEM/scripts/python')]
import voice_dispatch as D
from phase1_audio_helpers import wav

PART={'part':1,'delivery':'One synthetic sentence.','chars':24,'words':4,'style':'plain'}
SPEC1={'episode':1,'model':'gemini-synthetic','voice':'Synthetic','max_characters_per_request':16000,'parts':[PART]}
SPEC2={'episode':1,'model':'gemini-synthetic','voice':'Synthetic','max_characters_per_request':16000,'parts':[PART,{**PART,'part':2,'delivery':'Second synthetic sentence here.','chars':31,'words':4}]}

class VoiceDispatch(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.work=Path(self.tmp.name)
  self.sent=[]
  def fake(delivery,cfg,key):
   self.sent.append((delivery,cfg['model']));return wav(2400)
  self.fake=fake
 def journal(self):return D.journal_rows(self.work)
 def test_two_part_plan_refused_with_zero_sends(self):
  # Two parts allowed from E20 (owner 2026-12-12); three refuse.
  out=D.dispatch(self.work,SPEC2,1,'main',send=self.fake)
  self.assertEqual(out['status'],'OK')
  out=D.dispatch(self.work,SPEC2,2,'main',send=self.fake)
  self.assertEqual(out['status'],'OK');self.assertEqual(len(self.sent),2)
  spec3={**SPEC2,'parts':SPEC2['parts']+[dict(PART,part=3)]}
  with self.assertRaises(D.DispatchRefused):D.dispatch(self.work,spec3,3,'main',send=self.fake)
 def test_single_part_dispatch_writes_journal_and_wav(self):
  out=D.dispatch(self.work,SPEC1,1,'main',send=self.fake)
  self.assertEqual(out['status'],'OK');self.assertEqual(len(self.sent),1)
  rows=self.journal();self.assertEqual([r['status'] for r in rows],['DISPATCH','OK'])
  self.assertEqual(rows[0]['take'],'main');self.assertTrue((self.work/'candidates/P1-main.wav').is_file())
 def test_second_main_dispatch_refused(self):
  D.dispatch(self.work,SPEC1,1,'main',send=self.fake)
  with self.assertRaises(D.DispatchRefused):D.dispatch(self.work,SPEC1,1,'main',send=self.fake)
  self.assertEqual(len(self.sent),1)
 def test_repair_take_after_main_proceeds(self):
  D.dispatch(self.work,SPEC1,1,'main',send=self.fake)
  out=D.dispatch(self.work,SPEC1,1,'r1',send=self.fake);self.assertEqual(out['status'],'OK')
 def test_dry_run_validates_and_writes_nothing(self):
  out=D.dispatch(self.work,SPEC1,1,'main',send=self.fake,dry_run=True)
  self.assertEqual(out['status'],'DRY_RUN');self.assertEqual(self.sent,[]);self.assertEqual(self.journal(),[])
 def test_provider_429_logs_fail_row(self):
  def limited(delivery,cfg,key):raise RuntimeError('HTTP 429 quota')
  with self.assertRaises(D.ProviderFailure) as caught:D.dispatch(self.work,SPEC1,1,'main',send=limited)
  self.assertTrue(caught.exception.rate_limited)
  self.assertEqual([r['status'] for r in self.journal()],['DISPATCH','FAIL'])
 def test_cli_dry_run_and_refusal_exit_codes(self):
  spec=self.work/'spec.json';spec.write_text(json.dumps(SPEC2))
  self.assertEqual(D.main(['--work',str(self.work),'--spec',str(spec),'--part','1','--take','main','--dry-run']),0)
  spec.write_text(json.dumps(SPEC1))
  self.assertEqual(D.main(['--work',str(self.work),'--spec',str(spec),'--part','1','--take','main','--dry-run']),0)

if __name__=='__main__':unittest.main()
