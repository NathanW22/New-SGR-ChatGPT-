import unittest
from world_sim import advance
class WorldTests(unittest.TestCase):
 def setUp(self):
  self.r={'clock_state':{'day':1,'local_time':'08:00'},'npcs':{'records':[{'id':'a','world_schedule':[{'start':480,'end':720,'activity':'work'}]}]}}
 def test_stable(self):
  s=advance(self.r); self.assertEqual(s,advance(self.r,s))
 def test_death(self):
  s=advance(self.r); self.r['npcs']['records'][0]['alive']=False; self.assertEqual(advance(self.r,s)['activities'],{})
 def test_backwards(self):
  with self.assertRaises(ValueError): advance(self.r,before={'day':2,'local_time':'08:00'})
 def test_overlap(self):
  self.r['npcs']['records'][0]['world_schedule']*=2
  with self.assertRaises(ValueError): advance(self.r)
 def test_gap(self):
  s=advance(self.r); self.r['clock_state']['local_time']='09:00'; self.assertEqual(advance(self.r,s)['events'][-1]['kind'],'coverage_gap')
