import copy
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

from appearance import request
from campaign_handoff import resume,export
from campaign_save import commit,load
from demo_campaign import create
from portrait_brief import brief
from update_game import files
from portrait_brief import recipe
from appearance import attach
import hashlib

class LivingTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)/'gamesave'
        create(self.root)
        self.loc=resume(self.root)['location']

    def turn(self,time='00:00',day=2,**updates):
        snap=load(self.root)
        rev=snap['revision']
        action=f'case-{rev}'
        records={k:snap['records'][k] for k in ('history','clock_state','context_pack','npcs')}
        for k in ('clock_state','context_pack'):
            records[k].update(local_time=time,day=day,turn=rev+1)
        records['history']['events'].append({'action_id':action,'event':'Wait.'})
        return dict(expected_revision=rev,action_id=action,records=records,world_updates=updates)

    def test_midnight_and_privacy(self):
        p=self.turn(observe=['quay'])
        before=files(self.root)
        trial=commit(self.root,p,preview=True)
        self.assertEqual(files(self.root),before)
        self.assertEqual(trial,commit(self.root,p))
        self.assertEqual(trial,commit(self.root,p))
        self.assertEqual(trial['records']['world_sim']['threads']['customs']['step'],1)
        public=json.dumps(resume(self.root))
        self.assertIn('Unverified',public)
        for secret in ['Quay night shift','customs override','MAINTENANCE']:
            self.assertNotIn(secret,public)

    def test_expired_and_remote(self):
        before=files(self.root)
        for day,time in [(1,'23:58'),(2,'00:15')]:
            with self.assertRaises(ValueError):
                commit(self.root,self.turn(time,day,observe=['quay']))
        self.assertEqual(before,files(self.root))
        result=commit(self.root,self.turn('00:15'))
        self.assertEqual(result['records']['world_sim']['threads']['quay']['status'],'expired')

    def test_gate_stop_and_skip(self):
        def gate(k):
            return dict(id=k,kind='gate',rank='EX',location=self.loc,interval=5)
        commit(self.root,self.turn(register=[gate('g'),gate('other')]))
        commit(self.root,self.turn('00:04',stop=['other']))
        s=commit(self.root,self.turn('17:30',day=101,observe=['g']))
        world=s['records']['world_sim']
        self.assertEqual(world['threads']['other']['step'],0)
        self.assertEqual(world['threads']['g']['status'],'critical')
        self.assertEqual(len([e for e in world['events'] if e['id']=='g']),4)
        self.assertIn('Breach imminent',resume(self.root)['reports'][0])
        self.assertFalse(s['records']['gate_run']['active'])

    def test_malformed_no_write(self):
        before=files(self.root)
        for patch in [dict(register=[{}]),dict(stop=['unknown']),dict(observe=['customs','customs']),
                      dict(register=[dict(id='new',kind='gate',location=self.loc,rank='SS',interval=1)])]:
            with self.assertRaises(ValueError):
                commit(self.root,self.turn(**patch))
        self.assertEqual(before,files(self.root))

    def jobs(self,pay=12):
        def job(k):
            return dict(id=k,kind='job',interval=60,payer='boss',pay=pay,location=self.loc,
                        activity='work',trait='Meticulous',outcome='The customs stamp was replaced.')
        p=self.turn('08:00',register=[job('a'),job('b')])
        for cid in ['boss','helper','expert']:
            p['records']['npcs']['records'].append(dict(id=cid,locationId=self.loc,known=False,
                dossier={'Schedule':{'work':'09:00–13:00','rest':'22:00–07:00'},
                         'Psychology':{'traits':['Meticulous'] if cid=='expert' else []},
                         'Economy':{'credits':50 if cid=='boss' else 0}}))
        commit(self.root,p)

    def test_job_conservation_and_export(self):
        self.jobs()
        p=self.turn('09:00',observe=['a'])
        untouched=copy.deepcopy(p)
        result=commit(self.root,p,preview=True)
        self.assertEqual(p,untouched)
        self.assertEqual(commit(self.root,p),result)
        self.assertEqual(commit(self.root,p),result)
        w=result['records']['world_sim']
        self.assertEqual(w['threads']['a']['worker'],'expert')
        self.assertEqual(w['threads']['b']['worker'],'helper')
        self.assertEqual(w['trust']['boss'],{'expert':1,'helper':1})
        self.assertEqual([n['dossier']['Economy']['credits'] for n in
                          result['records']['npcs']['records'][1:]],[26,12,12])
        self.assertNotIn('expert',json.dumps(resume(self.root)))
        target=self.root.parent/'out.zip'
        export(self.root,target)
        with zipfile.ZipFile(target) as z:
            self.assertEqual(json.loads(z.read('gamesave/world_sim.json')),w)

    def test_death_and_budget(self):
        self.jobs(40)
        p=self.turn('09:01')
        p['records']['npcs']['records'][-1]['alive']=False
        w=commit(self.root,p)['records']['world_sim']
        self.assertEqual(w['threads']['a']['worker'],'helper')
        self.assertEqual(w['threads']['b']['status'],'unfunded')
        self.assertNotIn('expert',w['activities'])

    def test_no_retroactive_work(self):
        self.jobs()
        p=self.turn('09:05')
        for npc in p['records']['npcs']['records'][2:]:
            npc['locationId']='elsewhere'
        w=commit(self.root,p)['records']['world_sim']
        self.assertEqual(w['threads']['a']['status'],'unfilled')
        self.assertEqual(w['trust'],{})

    def test_portrait_visibility(self):
        p=self.turn()
        npc={'id':'veil','private':True,'dossier':{'Identity':{'age':31,'species':'Human'},
             'Portrait sources':{'faceRef':'private source'},
             'Appearance':{'face':'angular','hair':'silver','expression':'half-smile','presentation':'gown'},
             'Inventory':[{'storage':'Equipped','name':'cloak'}]}}
        p['records']['npcs']['records'].append(npc)
        commit(self.root,p)
        with self.assertRaises(ValueError): request(self.root,'veil')
        p=self.turn('00:01')
        p['appearance_updates']={'veil':{'observed':True}}
        commit(self.root,p)
        text=request(self.root,'veil')['brief']
        for part in ['angular','silver','half-smile','cloak']: self.assertIn(part,text)
        for part in ['private source','gown']: self.assertNotIn(part,text)
        p=self.turn('00:02')
        p['appearance_updates']={'veil':{'visual':{'disguise':'opaque helmet'}}}
        commit(self.root,p)
        self.assertEqual(text,request(self.root,'veil')['brief'])
        p=self.turn('00:03')
        p['appearance_updates']={'veil':{'observed':True}}
        commit(self.root,p)
        self.assertNotIn('angular',request(self.root,'veil')['brief'])

    def test_neutral_when_age_missing(self):
        for age in (None,16,20):
            self.assertNotIn('half-smile',brief({'age':age,'physical_traits':{'expression':'half-smile'}}))

    def test_original_style_is_exact(self):
        root=Path(__file__).resolve().parents[1]
        style=json.loads((root/'assets/concept/style.json').read_text())['original']
        code=(root/style['script']).read_text()
        self.assertEqual(code.split(chr(96))[1],style['args']['prompt'])
        self.assertIn('transparent_background:false',code)
        self.assertEqual(hashlib.sha256((root/style['image']).read_bytes()).hexdigest(),style['sha256'])
        self.assertIsNone(style['seed'])

    def test_single_plan_and_prior_portrait(self):
        root=Path(__file__).resolve().parents[1]
        plan=request(self.root,'pilot')
        prompt=plan['brief']
        self.assertIn('ONE vertical',prompt)
        self.assertIn('chiaroscuro',prompt)
        self.assertNotIn('cardsharp',prompt)
        self.assertNotIn('LEFT:',prompt)
        self.assertEqual(len(plan['generation']['args']['referenced_image_paths']),1)
        # A fixture PNG exercises the archive path without rendering any art.
        png=root/'android/app/src/main/res/mipmap-hdpi/ic_launcher.png'
        attach(self.root,'pilot',png,plan['appearance']['fingerprint'])
        p=self.turn()
        p['appearance_updates']={'pilot':{'visual':{'condition':'Rain-soaked'}}}
        commit(self.root,p)
        follow=request(self.root,'pilot')
        self.assertEqual(len(follow['generation']['args']['referenced_image_paths']),2)
        self.assertIn('Rain-soaked',follow['brief'])
        self.assertEqual(len(request(self.root,'dispatcher')['generation']['args']['referenced_image_paths']),1)

    def test_disguise_omits_reference(self):
        result=recipe({'disguise':'sealed mask','age':27,'physical_traits':{'hair':'teal'}},'old.png')
        self.assertEqual(len(result['args']['referenced_image_paths']),1)
        self.assertNotIn('teal',result['args']['prompt'])
        self.assertIn('sealed mask',result['args']['prompt'])
