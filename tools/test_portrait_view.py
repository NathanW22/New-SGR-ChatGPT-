import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from appearance import attach,request
from campaign_save import commit,load
from demo_campaign import create
from ninth_berth import proposal
from portrait_view import inspect,details
from seamless_contacts import project,ROOT


class Continuity(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.save=Path(folder.name)/'save'
        create(self.save)

    def observe(self,visual,observed=True,who='dispatcher'):
        s=load(self.save)
        p=proposal(s,'visit-'+str(s['revision']),'A visit.')
        p['appearance_updates']={who:dict(observed=observed,visual=visual)}
        return commit(self.save,p)

    def projection(self):
        book=project(self.save,False)
        native=json.loads(subprocess.check_output(['dart','tools/contacts.dart','--save',str(self.save)],cwd=ROOT))
        self.assertEqual(book,native)
        return book['contacts'][0]['appearance']

    def test_delayed_observation_and_recovery(self):
        start=project(self.save,False)['contacts'][0]['appearance']
        mark=dict(id='cut',origin_action='visit-0',location='left hand',visible_description='bandaged')
        self.observe(dict(injuries=[mark]),False)
        self.observe(dict(condition='Rain-soaked'),False)
        self.assertEqual(start,project(self.save,False)['contacts'][0]['appearance'])
        self.observe({})
        rows=self.projection()
        self.assertIn(dict(label='Last observed turn',value='3'),rows)
        self.assertIn(dict(label='Appearance revision',value='2'),rows)
        self.assertIn(dict(label='Injury',value='left hand · bandaged'),rows)
        self.assertNotIn('visit-',json.dumps(rows))
        self.observe(dict(injuries=[dict(mark,status='healed')]))
        self.assertNotIn('bandaged',json.dumps(self.projection()))
        self.assertNotIn('bandaged',request(self.save,'dispatcher')['brief'])
        self.assertEqual(load(self.save)['records']['appearance']['characters']['dispatcher']
                         ['current']['visual']['injuries'][0]['origin_action'],'visit-0')

    def test_disguise_and_private_items(self):
        self.observe(dict(equipment=['Coat',dict(name='Cipher',private=True)],
                          cybernetics=[dict(id='arm',location='elbow',visible_description='chrome',
                                            origin_action='visit-0')]))
        view=self.projection()
        self.assertIn(dict(label='Equipped',value='Coat'),view)
        self.assertIn(dict(label='Cybernetic',value='elbow · chrome'),view)
        self.assertNotIn('Cipher',request(self.save,'dispatcher')['brief'])
        self.observe(dict(disguise={'visible_description':'sealed helmet'}))
        result=inspect(self.save,load(self.save),['--host','dispatcher'])
        public=inspect(self.save,load(self.save),['dispatcher'])
        self.assertNotIn('hostOnly',json.dumps(public))
        text=json.dumps([self.projection(),result])
        for word in ('chrome','Coat','Cipher'):
            self.assertNotIn(word,text)
        self.assertIn('sealed helmet',text)

    def test_inventory_source_and_turn_preservation(self):
        before=load(self.save)
        with self.assertRaises(ValueError):
            self.observe(dict(equipment=['Fictional cannon']),who='pilot')
        self.assertEqual(before,load(self.save))
        self.assertTrue(inspect(self.save,before,[])['portraits'][0]['details'])
        self.assertEqual(before,load(self.save))
        with self.assertRaises(ValueError):
            inspect(self.save,before,['mystery'])

    def test_no_replacement_when_unseen_or_unchanged(self):
        before=inspect(self.save,load(self.save),['dispatcher'])['portraits'][0]
        self.observe(dict(condition='Sleepless'),False)
        self.assertEqual(before,inspect(self.save,load(self.save),['dispatcher'])['portraits'][0])
        snap=self.observe({})
        later=self.observe({})
        self.assertEqual(len(snap['records']['appearance']['characters']['dispatcher']['history']),
                         len(later['records']['appearance']['characters']['dispatcher']['history']))
        self.assertEqual(inspect(self.save,later,['dispatcher'])['portraits'][0]['observedTurn'],3)

    def test_visible_details(self):
        self.assertEqual(list(details(dict(equipment={'hand':{'name':'Lamp'},'back':{'name':'Secret','visible':False}},
                                           injuries=[dict(location='ear',visible=False)]))),[('Equipped','Lamp')])
        self.assertEqual(list(details(dict(disguise=True,condition='Unknown'))),[('Disguise','Concealing attire')])

class ObservationMatrix(unittest.TestCase):
    def test_observation_contract(self):
        from local_host import command
        for row in json.loads((ROOT/'test/fixtures/portrait_observations.json').read_bytes())['rows']:
            with self.subTest(row=row['id']),tempfile.TemporaryDirectory() as tmp:
                self.save=Path(tmp)/'sample'
                create(self.save)
                origins={}
                for i,patch in enumerate((row['before'],row['after'])):
                    for kind in ('injuries','cybernetics'):
                        for item in patch.get(kind,[]):
                            item.update(id=kind,origin_action=origins.setdefault(kind,'visit-'+str(i)))
                    if i:
                        for k in ('disguise','condition'):
                            if k in row['before']:
                                patch.setdefault(k,None)
                    snap=Continuity.observe(self,patch,i==0 or row['event']!='unseen')
                    fp=snap['records']['appearance']['characters']['dispatcher']['known']
                    if not i:
                        initial=fp
                self.assertEqual(fp==initial,row['revision']=='keep')
                book=project(self.save,False)
                native=json.loads(subprocess.check_output(command('contacts')+['--save',str(self.save)]))
                self.assertEqual(book,native)
                shown=book['contacts'][0]['appearance']
                labels={'Equipped','Injury','Cybernetic','Condition','Disguise'}
                self.assertEqual([[x['label'],x['value']] for x in shown if x['label'] in labels],row['expected'])
                briefing=request(self.save,'dispatcher')['brief']
                for marker in row['forbidden']:
                    self.assertNotIn(marker,json.dumps([shown,briefing]))
