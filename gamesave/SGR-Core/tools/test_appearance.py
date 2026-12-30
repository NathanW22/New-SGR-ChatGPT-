import unittest, tempfile, shutil, copy
from pathlib import Path
from campaign_save import load,commit,digest
from appearance import resolve,public,request
class AppearanceTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name); src=__import__('os').environ.get('SGR_TEST_SAVE')
  if src:
   for p in Path(src).glob('*.json'): shutil.copy(p,self.root/p.name)
  else:
   from demo_campaign import create
   self.root=self.root/'gamesave'
   create(self.root)
  self.old=load(self.root); self.r=self.old['records']; self.state=resolve(self.r,self.r.get('appearance')); self.pc=self.r['character']['id']; self.contact=self.r['npcs']['records'][0]['id']
 def tearDown(self): self.tmp.cleanup()
 def test_stable(self): self.assertEqual(self.state,resolve(self.r,self.state))
 def test_hidden(self):
  s=resolve(self.r,self.state,'a',{self.contact:{'visual':{'corruption':2}}}); self.assertEqual(public(s,self.contact),public(self.state,self.contact)); s=resolve(self.r,s,'b',{self.contact:{'observed':True}}); self.assertEqual(public(s,self.contact)['appearance']['visual']['corruption'],2)
 def test_provenance(self):
  with self.assertRaises(ValueError): resolve(self.r,self.state,'a',{self.pc:{'visual':{'injuries':[{'id':'scar','location':'cheek','origin_action':'wrong'}]}}})
 def test_commit(self):
  changes={k:copy.deepcopy(self.r[k]) for k in ('clock_state','context_pack','history','inventory')}; changes['clock_state']['turn']+=1; changes['context_pack']['turn']+=1; changes['history']['events'].append({'action_id':'test'}); changes['inventory']['equipped']={'body':'armor'}
  p={'action_id':'test','expected_revision':self.old['revision'],'records':changes,'appearance_updates':{self.pc:{'visual':{'injuries':[{'id':'scar','location':'cheek','origin_action':'test'}]}}}}
  result=commit(self.root,p); self.assertEqual(result,load(self.root)); self.assertEqual(result,commit(self.root,p)); self.assertEqual(request(self.root,self.pc)['appearance']['visual']['equipment'],{'body':'armor'})
if __name__=='__main__': unittest.main()
