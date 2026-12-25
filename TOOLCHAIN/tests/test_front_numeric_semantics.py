"""Owner decision 2026-11-19 (DECISIONS, option B): declared faithful
roundings and derivation quantities in the claim ledger, assessor numeric
semantics, and the review parser's cardinal grammar. Synthetic fixtures only:
no real owner PASS, research request, TTS or render.
"""
from pathlib import Path
import os,sys,tempfile,unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests'),str(ROOT/'SYSTEM/scripts/python')]
from SYSTEM.tests.regression_fixtures import test_state
test_state()
import front_common as C,front_cli as CLI,front_quantities as Q,front_text as T

def qty(type,value,literal,unit=None,currency=None,date=None,declared=None):
 q={'type':type,'value':value,'unit':unit,'currency':currency,'date':date,'semantic_limitation':'Synthetic only; no real-world inference.','source_literal':literal}
 if declared is not None:q['declared_spoken_values']=declared
 return q
def claim(quantities,text,cid='C1'):
 return {'claim_id':cid,'text':text,'source':{'refs':['S1'],'urls':['https://example.org/source'],'locator':'page 1; exact quote: '+text},'limitations':'Synthetic only, not evidence.','evidence_status':'SUPPORTED','quantities':quantities}
def spec(first_text):
 filler='The authority collected public payments through its documented office while local households bore costs.'
 rows=[{'sentence_id':'S'+str(i+1),'text':first_text if i==0 else filler,'kind':'factual','claim_ids':['C1'],'logic':{0:'hook',1:'but',2:'therefore',11:'rehook',13:'payoff'}.get(i,'context'),'visual_words':[0],'attribution':False} for i in range(14)]
 return {'revision':'r1','title':'Synthetic numeric semantics','producer_id':'TEST_PRODUCER','beats':[{'title':'One','chunks':[rows[:7]]},{'title':'Two','chunks':[rows[7:]]}],'editorial':{'strongest_hook_claim_id':'C1','promise_sentence':'S5','loops':[{'open':'S1','close':'S14'}],'spine':{k:{'sentence_id':'S1','limitation':'Synthetic only'} for k in ('who_paid','who_profited','who_bore_cost')}},'speech_metadata':{'voice':'Charon','style':'Investigative, conversational','delivery_notes':'TEST ONLY; no TTS call.'}}

class FrontNumericSemantics(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.base=Path(self.tmp.name);self.root=self.base/'project'
  self.env=patch.dict(os.environ,{'LEDGER_CHANNEL_DIR':str(self.base/'channel'),'LEDGER_FRONT_CHECKPOINT_DIR':str(self.base/'checkpoints'),'LEDGER_FRONT_FAILURE_LOG':str(self.base/'failures.jsonl')});self.env.start();self.addCleanup(self.env.stop)
  CLI.init(self.root,'numeric-semantics',1,front_gate_model=None)
 def file(self,name,data):
  p=self.base/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(C.encode(data));return p
 def report(self,claims,sentence):
  Q.create_ledger(self.root,self.file('claims.json',{'schema':'timeledger.claim-ledger.v2','claims':claims}))
  c=C.project(self.root);s=spec(sentence);raw,rows,_=T.render(s,c['run_key']);return T.assess(self.root,c,s,raw,rows)
 def numeric_errors(self,report):return [e for e in report['errors'] if 'numeric claim not mapped' in e]
 def treasury(self,declared):
  return [claim([qty('amount','37600000.0','$37.6 million',currency='USD',declared=declared)],'The Treasury placed $37.6 million in New York banks.')]

 def test_faithful_rounding_passes_when_declared(self):
  r=self.report(self.treasury(['38000000']),'Within days, nearly thirty-eight million had been placed in those banks.')
  self.assertEqual(self.numeric_errors(r),[],r['errors'])
 def test_same_rounding_fails_when_undeclared(self):
  r=self.report(self.treasury(None),'Within days, nearly thirty-eight million had been placed in those banks.')
  self.assertTrue(self.numeric_errors(r),r)
 def test_fabricated_number_still_fails_with_declaration_present(self):
  r=self.report(self.treasury(['38000000']),'Within days, nearly forty-one million had been placed in those banks.')
  self.assertTrue(self.numeric_errors(r),r)
 def test_wrong_rounding_fails_against_declared_value(self):
  r=self.report(self.treasury(['38000000']),'Within days, nearly thirty-nine million had been placed in those banks.')
  self.assertTrue(self.numeric_errors(r),r)
 def test_wrong_or_restated_rounding_rejected_at_ledger_validation(self):
  for declared in (['39000000'],['37600000']):
   with self.subTest(declared=declared),self.assertRaises(ValueError):
    Q.validate_claims({'schema':'timeledger.claim-ledger.v2','claims':self.treasury(declared)})
 def test_faithful_rounding_function(self):
  self.assertTrue(Q.faithful_rounding('37600000.0','38000000'))
  self.assertTrue(Q.faithful_rounding('22245000000','22000000000'))
  self.assertFalse(Q.faithful_rounding('37600000.0','39000000'))
  self.assertFalse(Q.faithful_rounding('37600000.0','37600000'))
 def test_declared_date_prefix_passes_and_undeclared_fails(self):
  text='In February 1895, the syndicate delivered gold to the Treasury.'
  q=qty('date','1895-02','February 1895',date='1895-02',declared=['1895'])
  r=self.report([claim([q],text)],'In 1895, the syndicate acted.')
  self.assertEqual(self.numeric_errors(r),[],r['errors'])
  q2=qty('date','1895-02','February 1895',date='1895-02')
  r2=self.report([claim([q2],text)],'In 1895, the syndicate acted.')
  self.assertTrue(self.numeric_errors(r2),r2)
 def test_and_a_half_idiom_matches_exact_quantity(self):
  rows=Q.candidates('nine and a half percent',word_review=True)
  self.assertEqual([(r['literal'],r['value']) for r in rows],[('nine and a half','9.5')])
  c=[claim([qty('percentage','9.5','9.5 percent',unit='percent')],'The call rate jumped from 9.5 percent that day.')]
  r=self.report(c,'The price of overnight money went vertical: nine and a half percent.')
  self.assertEqual(self.numeric_errors(r),[],r['errors'])
 def test_cardinal_grammar_never_normalizes_ungrammatical_sequence(self):
  self.assertIsNone(Q.candidates('one seventy-year-old man',word_review=True)[0]['value'])
  self.assertEqual(Q.candidates('seventy-one years',word_review=True)[0]['value'],'71')
  self.assertEqual(Q.candidates('one hundred twelve corporations',word_review=True)[0]['value'],'112')
 def test_ambiguous_word_reference_warns_instead_of_failing(self):
  c=[claim([qty('count','70','70',unit='years')],'Morgan was 70 years old during the panic.')]
  r=self.report(c,'A republic cannot schedule its survival around the health of one seventy-year-old man.')
  self.assertEqual(self.numeric_errors(r),[],r['errors'])
  self.assertTrue(any('ambiguous word reference' in w for w in r['warnings']),r['warnings'])
 def test_grammatical_one_is_not_a_quantity_but_one_percent_is(self):
  c=[claim([],'The nation depended on the banker.')]
  r=self.report(c,'The country came to depend on one man.')
  self.assertEqual(self.numeric_errors(r),[],r['errors'])
  r2=self.report(c,'The fee reached one percent of the fund.')
  self.assertTrue(self.numeric_errors(r2),r2)
 def test_first_name_compound_and_enumeration_first_are_not_quantities(self):
  c=[claim([],'The nation had leaned on the banker in an earlier crisis.')]
  r=self.report(c,'The bankers hid away under first names only, supposedly on a duck hunt.')
  self.assertEqual(self.numeric_errors(r),[],r['errors'])
  r2=self.report(c,'First, the homework: the commission studied the problem for years.')
  self.assertEqual(self.numeric_errors(r2),[],r2['errors'])
 def test_first_time_idiom_is_not_a_quantity(self):
  c=[claim([],'The nation had leaned on the banker in an earlier crisis.')]
  r=self.report(c,'It was not the first time the country had leaned on him.')
  self.assertEqual(self.numeric_errors(r),[],r['errors'])
 def test_declared_spoken_values_agree_with_json_schema(self):
  import handoff_contract as H
  d={'schema':'timeledger.claim-ledger.v2','claims':self.treasury(['38000000'])}
  H.validate(d,C.load(ROOT/'SYSTEM/contracts/front-ledger-v2.schema.json'));Q.validate_claims(d)

if __name__=='__main__':unittest.main()
