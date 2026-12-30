import json
from pathlib import Path
import tempfile
import unittest
import zipfile
import subprocess

from asset_skills import record, audit, path_for, compose, preserve, pair
from asset_bridge import BASE,plan_source
from appearance import attach,request
from campaign_handoff import export
from campaign_save import load,commit
from demo_campaign import create
from package_release import ROOT


class SkillTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.v=self.root/'vault'
        self.spec=dict(name='test',kind='symbol',tool='python',method='Print a mark',
            roles={'layout':'One star'},settings={},provenance='source',uses=[])
        self.data=('a.txt',b'*')
        self.script=('a.py',b"print('*')")

    def test_exact_and_annotated(self):
        pin=record(self.v,self.spec,self.data,self.script)
        self.assertEqual(pin,record(self.v,self.spec,self.data,self.script))
        base=path_for(self.v,pin)
        self.assertEqual((base/'source/a.py').read_bytes(),self.script[1])
        self.assertIn(pin,(base/'annotated/a.py').read_text())
        (base/'source/a.py').write_bytes(b'changed')
        with self.assertRaises(ValueError): audit(self.v)

    def test_ambiguous_version_and_role(self):
        a=record(self.v,self.spec,self.data,self.script)
        record(self.v,self.spec,('b.txt',b'changed'),self.script)
        use={'skill':'test','role':'layout','how':'Align'}
        plan=dict(subject='A',uses=[use])
        with self.assertRaises(ValueError): compose([self.v],plan)
        use.update(skill=a)
        self.assertEqual(compose([self.v],plan)['uses'],[use])
        plan['uses'].append(use)
        with self.assertRaises(ValueError): compose([self.v],plan)

    def test_compose_pinned_and_retain(self):
        brief=json.loads((ROOT/'examples/workshop.json').read_text())
        plan=compose([BASE],brief)
        self.assertEqual(set(plan['prompts']),{'pilot','evidence'})
        preserve(self.v,[BASE],plan['uses'])
        self.assertEqual(compose([self.v],brief),plan)
        self.assertEqual(len(audit(self.v)),3)

    def test_portable_portrait(self):
        save=self.root/'gamesave'
        create(save)
        before=load(save)
        plan=request(save,'pilot')
        call=self.root/'call.js'
        call.write_text(plan_source(plan['generation']))
        png=ROOT/'android/app/src/main/res/mipmap-hdpi/ic_launcher.png'
        result=attach(save,'pilot',png,plan['appearance']['fingerprint'],code=call)
        pin=result['asset_skill']
        self.assertEqual(load(save),before)
        archive=self.root/'s.zip'
        export(save,archive)
        with zipfile.ZipFile(archive) as z:z.extractall(self.root/'other')
        vault=self.root/'other/gamesave/asset-skills'
        self.assertEqual(audit(vault)[pin]['spec']['provenance'],'source')
        self.assertEqual((path_for(vault,pin)/'source/call.js').read_bytes(),call.read_bytes())
        self.assertIn('portrait-study@',(path_for(vault,pin)/'annotated/call.js').read_text())
        (path_for(save/'asset-skills',pin)/'annotated/call.js').write_text('bad')
        with self.assertRaises(ValueError): export(save,self.root/'bad.zip')

    def test_story_host_and_clock_preview(self):
        save=self.root/'gamesave'
        create(save)
        snap=load(save)
        out=json.loads(subprocess.check_output(['dart','tools/story_forge.dart','--save',str(save),'--host'],
                       input=b'{"seed":"trial"}',cwd=ROOT))
        self.assertEqual(out['basis']['checkpoint'],snap['sha256'])
        r=load(save)['records']
        for k in ('context_pack','clock_state'):r[k]['turn']+=1
        r['history']['events'].append({'action_id':'demo','event':'Review'})
        proposal=dict(action_id='demo',expected_revision=0,records={k:r[k] for k in ('clock_state','context_pack','history')},
                      world_updates=out['bridges']['world_updates'])
        self.assertIn(out['id'],commit(save,proposal,preview=True)['records']['world_sim']['threads'])
        self.assertEqual(load(save),snap)
