import copy
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile
from campaign_save import load, commit, atomic, envelope
from demo_campaign import create
from campaign_handoff import export, resume
from progression import seed, target, summary, award, validate, options, effects, manage
from update_game import files
from backfill import migrate


class Tests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)/'save'
        create(self.root)
        self.s=load(self.root)
        self.r=self.s['records']
        self.p=self.r['progression']

    def stage(self):
        atomic(self.root/'campaign_state.json',envelope(self.r,0,{}))

    def turn(self,*ops):
        s=load(self.root)
        r=s['records']
        op='turn-'+str(s['revision'])
        change={k:r[k] for k in ('clock_state','context_pack','history')}
        for k in ('context_pack','clock_state'):
            change[k]['turn']+=1
        change['history']['events'].append(dict(action_id=op,event='The lift lurches.'))
        return dict(action_id=op,expected_revision=s['revision'],records=change,progression_updates=list(ops))

    def management(self,*ops):
        rev=load(self.root)['revision']
        return dict(action_id='manage-'+str(rev),expected_revision=rev,management=list(ops))

    def test_migrate_no_free_grants(self):
        self.r.pop('progression')
        old=envelope(self.r,0,{})
        updated,changes=migrate(old)
        self.assertTrue(changes)
        self.assertEqual(migrate(updated)[1],[])
        self.assertEqual(updated['records']['character'],self.r['character'])
        self.assertFalse(updated['records']['progression']['xp_history'])
        self.assertEqual(updated['records']['progression']['ap_pool'],0)

    def test_multi_level_carry_bank_crate_skill(self):
        award(self.r,self.p,'gate-1','gate:x',25000,'Gate cleared')
        self.stage()
        result=summary(self.r)
        self.assertEqual((result['level'],result['ap_pool'],result['unopened']),(10,29,[5,10]))
        self.assertEqual(self.p['xp'],25000-sum(target(i) for i in range(1,10)))
        self.assertTrue(options(self.p)['10'])
        proposal=self.management(dict(op='open',level=5),dict(op='skill',level=10,name='Steady aim'),
                                 dict(op='spend',stat='reflexes',amount=2))
        before=files(self.root)
        preview=commit(self.root,proposal,preview=True)
        self.assertEqual(before,files(self.root))
        current=commit(self.root,proposal)
        self.assertEqual(current,preview)
        self.assertEqual(current,commit(self.root,proposal))
        r=current['records']
        self.assertEqual(r['character']['attributes']['reflexes'],52)
        self.assertEqual(r['clock_state'],self.r['clock_state'])
        self.assertEqual(r['history'],self.r['history'])
        self.assertEqual(r['progression']['ap_pool'],27)
        self.assertEqual(summary(r)['unopened'],[10])
        self.assertEqual(summary(r)['effects']['aim'],6)
        self.assertGreater(len(r['inventory']['items']),3)
        for again in [dict(op='open',level=5),dict(op='skill',level=10,name='Counterstep'),
                      dict(op='spend',stat='agility',amount=28)]:
            with self.assertRaises(ValueError):commit(self.root,self.management(again))
        self.assertEqual(load(self.root),current)
        native=json.loads(subprocess.check_output(['dart','tools/campaign_check.dart',str(self.root)]))
        self.assertEqual(native['sha256'],current['sha256'])

    def test_check_force_and_duplicate_outcome(self):
        op=dict(op='check',domain='force',difficulty='routine',objective='restore-power')
        change=self.turn(op)
        actual=commit(self.root,change)
        self.assertEqual(actual,commit(self.root,change))
        self.assertEqual(actual['records']['character']['force'],2)
        self.assertEqual(actual['records']['progression']['xp'],250)
        with self.assertRaises(ValueError):commit(self.root,self.turn(dict(op,domain='engineering')))
        with self.assertRaises(ValueError):commit(self.root,self.turn(dict(op,objective='again')))
        self.assertEqual(load(self.root),actual)

    def test_mission_and_gate_transitions(self):
        op=dict(op='mission',id='lift')
        with self.assertRaises(ValueError):commit(self.root,self.turn(op))
        change=self.turn(op)
        change['records']['missions']={'records':[dict(id='lift',status='completed')]}
        current=commit(self.root,change)
        self.assertEqual(current['records']['progression']['xp'],750)
        with self.assertRaises(ValueError):commit(self.root,self.turn(op))
        gate=dict(id='e7',rank='C',current_room=2,rooms_total=2,active=True)
        self.r['gate_run']=self.r['context_pack']['gate']=gate
        self.stage()
        change=self.turn(dict(op='gate'))
        change['records']['gate_run']=change['records']['context_pack']['gate']=dict(gate,active=False,status='cleared')
        self.assertEqual(commit(self.root,change)['records']['progression']['xp'],700)

    def test_equipment_and_portrait(self):
        r=load(self.root)['records']
        self.assertEqual(effects(self.p,r['inventory']),{'armor':1})
        key=r['appearance']['characters']['pilot']['known']
        item=dict(op='equip',slot='utility1',item='Repair kit')
        with self.assertRaises(ValueError):
            commit(self.root,self.management(item,dict(item,slot='utility2')))
        self.assertEqual(load(self.root)['records'],r)
        after=commit(self.root,self.management(item))['records']
        self.assertNotEqual(after['appearance']['characters']['pilot']['known'],key)
        self.assertEqual(summary(after)['effects']['engineering'],3)
        result=commit(self.root,self.management(dict(op='stow',slot='utility1')))['records']
        self.assertEqual(summary(result)['effects'],{'armor':1})
        self.assertEqual(result['clock_state'],r['clock_state'])

    def prepare_duel(self,rating=40,hp=10,attack=6):
        self.r['npcs']['records'].append(dict(id='drone',name='Sentry',public_name='Sentry',
            opposition=dict(location=self.r['context_pack']['loc'],rating=rating,vitality=hp,attack=attack,range='near')))
        self.r['inventory']['items'].append('Personal lightsaber')
        self.r['inventory']['equipped']['main']='Personal lightsaber'
        self.stage()
        return dict(op='combat',foe='drone',action='saber',move='hold',bonus='aim',reaction='parry')

    def test_fixed_roll_retreat_and_persistent_defeat(self):
        attack=self.prepare_duel(hp=85)
        first=self.turn(attack)
        a=commit(self.root,first,preview=True)
        b=commit(self.root,dict(first,action_id='other',
                 records={**first['records'],'history':dict(events=self.r['history']['events']+[dict(action_id='other')])}),preview=True)
        self.assertEqual(a['records']['progression']['encounters'],b['records']['progression']['encounters'])
        commit(self.root,first)
        with self.assertRaises(ValueError):commit(self.root,self.turn())
        with self.assertRaises(ValueError):commit(self.root,self.management(dict(op='stow',slot='main')))
        after=commit(self.root,self.turn(dict(attack,move='withdraw',action='escape')))['records']
        self.assertIsNone(after['progression']['combat'])
        self.assertEqual(after['progression']['encounters']['drone']['hp'],
                         a['records']['progression']['encounters']['drone']['hp'])
        for _ in range(10):
            r=commit(self.root,self.turn(attack))['records']
            if not r['progression']['combat']:break
        self.assertEqual(r['npcs']['records'][-1]['status'],'defeated')
        self.assertEqual(len(r['progression']['xp_history']),1)
        with self.assertRaises(ValueError):commit(self.root,self.turn(attack))

    def test_defeat_no_xp(self):
        attack=self.prepare_duel(190,70,100)
        self.r['character']['vitality']=1
        self.stage()
        r=commit(self.root,self.turn(attack))['records']
        self.assertFalse(r['character']['alive'])
        self.assertEqual(r['character']['vitality'],0)
        self.assertEqual(r['progression']['xp'],0)

    def test_invalid_and_tampered(self):
        for op in [dict(op='award',xp=999),dict(op='check',domain='force',difficulty='routine',objective='a',xp=999)]:
            with self.assertRaises(ValueError):commit(self.root,self.turn(op))
        with self.assertRaises(ValueError):commit(self.root,self.management(dict(op='spend',stat='agility',amount=-1)))
        self.p['ap_pool']=500
        with self.assertRaises(ValueError):validate(self.p,self.r['character'])

    def test_fifty_gates_and_export(self):
        for i in range(51):award(self.r,self.p,'action'+str(i),'gate:'+str(i),350,'Gate cleared')
        self.assertEqual(self.p['bonus_ap'],{'gates50':5})
        self.stage()
        out=self.root.parent/'backup.zip'
        export(self.root,out)
        with ZipFile(out) as z:
            self.assertEqual(json.loads(z.read('gamesave/progression.json')),self.p)


    def test_checkpoint_and_loadout_filter(self):
        from loadout import model
        view=model(self.root)
        self.assertNotIn('dispatcher',json.dumps(view))
        self.assertEqual(view['current']['chest'],'Flight jacket')
        proposal=self.management(dict(op='equip',slot='utility1',item='Comlink'))
        with self.assertRaises(ValueError):commit(self.root,dict(proposal,checkpoint='stale'))
        self.assertEqual(load(self.root)['revision'],0)

    def test_training_tree(self):
        from field_trial import branch,initial
        def inspect(node):
            if node.get('options'):
                self.assertEqual(len(node['options']),6)
                for _,_,child in node['options']:
                    yield from inspect(child)
            else:
                yield node['result']['combat']['status']
        armored=list(inspect(branch(initial(True))))
        light=list(inspect(branch(initial(False))))
        self.assertIn('won',light)
        self.assertIn('escaped',armored)
        self.assertLess(armored.count('defeated'),light.count('defeated'))

    def test_cap_and_rounding(self):
        self.assertEqual(target(5),2074)
        pc=self.r['character']
        pc.update(level=49,xp=target(49)-1)
        self.p=self.r['progression']=seed(self.r)
        award(self.r,self.p,'one','gate:EX',25000,'Gate cleared')
        award(self.r,self.p,'two','gate:E',250,'Gate cleared')
        validate(self.p,pc)
        self.assertEqual(self.p['level'],50)
        self.assertEqual(self.p['ap_pool'],14)

if __name__=='__main__':unittest.main()
