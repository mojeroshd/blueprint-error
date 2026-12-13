"""Producer offline routing/invariant checks, NOT a simulation of LLM compliance."""
import copy, importlib.util, json, unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1]
s=importlib.util.spec_from_file_location('m_bounded',R/'SYSTEM/manager.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class BoundedExecution(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.out=m.render(R)
 def test_current_exports_validate(self):self.assertTrue(m.validate_bounded_execution(self.out,R))
 def test_same_policy_both_roles(self):
  for role in ('AI1_Research_Agent','AI2_Pipeline_Agent'):self.assertEqual(self.out[role+'/BOUNDED_EXECUTION.md'],(R/'../docs/archive/TOOLCHAIN-RULES/bounded-execution.md').read_bytes())
 def test_missing_policy_fails(self):
  for role in ('AI1_Research_Agent','AI2_Pipeline_Agent'):
   x=copy.deepcopy(self.out);del x[role+'/BOUNDED_EXECUTION.md']
   with self.assertRaises(ValueError):m.validate_bounded_execution(x,R)
 def test_divergent_policy_fails(self):
  x=copy.deepcopy(self.out);x['AI2_Pipeline_Agent/BOUNDED_EXECUTION.md']+=b'changed'
  with self.assertRaises(ValueError):m.validate_bounded_execution(x,R)
 def test_first_topic_entry_removal_fails(self):
  for role in ('AI1_Research_Agent','AI2_Pipeline_Agent'):
   for name in ('START_PROMPT.md','WORKFLOW.md'):
    x=copy.deepcopy(self.out);k=role+'/'+name;x[k]=x[k].replace(b'Before the FIRST topic suggestion',b'After selection')
    with self.assertRaises(ValueError):m.validate_bounded_execution(x,R)
 def test_scope_profile_mutation_fails(self):
  x=copy.deepcopy(self.out);k='AI1_Research_Agent/CHANNEL_PROFILE.json';d=json.loads(x[k]);d['audience']['require_us_connection']=False;x[k]=json.dumps(d).encode()
  with self.assertRaises(ValueError):m.validate_bounded_execution(x,R)
 def test_concept_scope_loss_fails(self):
  x=copy.deepcopy(self.out);k='AI2_Pipeline_Agent/CHANNEL_CONCEPT_EN.txt';x[k]=x[k].replace(b'US-connected history',b'world history')
  with self.assertRaises(ValueError):m.validate_bounded_execution(x,R)
 def test_root_concept_same_bytes(self):
  p=R.parent/'docs/archive/CHANNEL_CONCEPT_EN.txt'
  if not p.exists():p=R.parent/'CHANNEL_CONCEPT_EN.txt'
  if not p.exists():self.skipTest('Standalone toolchain has no kit root')
  self.assertEqual(p.read_bytes(),(R/'../docs/archive/TOOLCHAIN-RULES/channel-concept-en.txt').read_bytes())
 def test_owner_relay_disabled(self):
  for role in ('AI1_Research_Agent','AI2_Pipeline_Agent'):
   d=json.loads(self.out[role+'/OWNER_PREFERENCES.json'])['single_chat_operator'];self.assertFalse(d['decision_economy']['owner_is_routine_message_relay']);self.assertFalse(d['editorial_scope']['invalid_list_selection_waives_scope'])
 def test_caps_not_silently_widened(self):
  for role in ('AI1_Research_Agent','AI2_Pipeline_Agent'):
   d=json.loads(self.out[role+'/OWNER_PREFERENCES.json'])['single_chat_operator'];self.assertFalse(d['decision_economy']['explicit_cap_can_be_silently_expanded'])
 def test_partial_branch_does_not_block_other_work(self):
  d=json.loads(self.out['AI1_Research_Agent/OWNER_PREFERENCES.json'])['single_chat_operator'];self.assertFalse(d['decision_economy']['blocked_branch_blocks_unrelated_authorized_work'])
 def test_autonomy_cannot_replan_approved_caps(self):
  s=self.out['AI1_Research_Agent/AI1_AUTONOMY.md'];self.assertIn(b'once the owner approves a ceiling',s);self.assertNotIn(b'allowance may be re-planned transparently',s)
if __name__=='__main__':unittest.main(verbosity=2)
