import copy
import itertools
import json
import tempfile
import unittest
from pathlib import Path

from campaign_save import commit, load, validate
from campaign_handoff import resume
from pursuits import exercise, opportunities
from spotlight import focus
from trait_lab import read
from transit import graph, path, price, reserve, intervals
from transit_demo import demo, passage, scene, setup


class TransitTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)/'sim'

    def step(self,minutes=0,**kwargs):
        before=load(self.root)
        p=scene(before,minutes,**kwargs)
        projected=commit(self.root,p,preview=True)
        self.assertEqual(before,load(self.root))
        self.assertEqual(projected,commit(self.root,p))
        self.assertEqual(projected,commit(self.root,p))
        self.assertEqual(projected,load(self.root))
        return projected['records']

    def test_demo(self):
        meet,hold,fix,miss=demo()['branches']
        self.assertEqual([x['lead'] for x in (meet,hold,fix,miss)],
                         ['met','waiting','abandoned','missed'])
        self.assertEqual(meet['cue']['approach'],'oppose')
        self.assertTrue(meet['cue']['journey'])
        self.assertFalse(fix['openings'] or hold['openings'] or miss['cue'])

    def test_matrix_all_24(self):
        for i,(goal,access,duty,correct) in enumerate(itertools.product(
                ('VERIFY_CLAIMS','PROTECT_PC','OPPOSE_PC'),(True,False),(True,False),(True,False))):
            with self.subTest(goal=goal,access=access,duty=duty,correct=correct):
                root=self.root/str(i)
                s,back=setup(root,goal)
                p=scene(s,changes=dict(passages=[dict(back,open=access)]))
                if not duty:
                    p['records']['npcs']=copy.deepcopy(s['records']['npcs'])
                    p['records']['npcs']['records'][0]['world_schedule'][0]['activity']='training'
                s=commit(root,p)
                s=commit(root,scene(s,1,correction=correct))
                w=s['records']['world_sim']
                self.assertEqual('dispatcher' in w['transit']['legs'],access and duty and not correct)
                self.assertEqual(w['pursuits']['dispatcher']['state'],'abandoned' if correct else 'waiting')
                self.assertFalse(opportunities(s['records']))

    def test_resume_after_closure_and_reopening(self):
        _,back=setup(self.root)
        first=self.step(12)['world_sim']['transit']['legs']['dispatcher']
        for changes in (dict(passages=[dict(back,open=False)]),None,dict(passages=[back])):
            w=self.step(15,changes=changes)['world_sim']
            self.assertEqual(w['transit']['legs']['dispatcher'],first)
        w=self.step(18)['world_sim']
        self.assertEqual(w['transit']['legs'],{})
        self.assertEqual(w['pursuits']['dispatcher']['spent'],0)
        self.assertFalse(opportunities(self.step(19)))
        self.assertEqual(len(opportunities(self.step(1))),1)

    def test_skip_to_deadline_settles_stops_but_never_meets(self):
        s,back=setup(self.root)
        r=self.step(1440)
        self.assertEqual(r['npcs']['records'][0]['locationId'],back['to'])
        self.assertFalse(r['world_sim']['transit']['legs'])
        self.assertEqual(r['world_sim']['pursuits']['dispatcher']['state'],'expired')
        self.assertFalse(opportunities(r))

    def test_age_of_access_and_replay_preserve_price(self):
        s,back=setup(self.root)
        r=self.step(1)
        original=r['world_sim']['transit']['legs']['dispatcher']
        from unittest.mock import patch
        with patch('transit.price',side_effect=AssertionError('Repriced after departure')):
            w=self.step(29)['world_sim']
        self.assertEqual(w['events'][-1]['leg']['pin'],original['pin'])
        with self.assertRaises(ValueError):
            self.step(changes=dict(passages=[dict(back,mode='tram')]))

    def test_same_elapsed_same_arrival(self):
        for steps in ((50,), (1,18,11,10,10)):
            root=self.root/str(len(steps))
            s,_=setup(root)
            start=s['records']['world_sim']['cursor']
            for m in steps:
                s=commit(root,scene(s,m))
            w=s['records']['world_sim']
            self.assertEqual([e['minute'] for e in w['events'] if e['kind']=='arrival'][-1],start+30)
            self.assertEqual(w['pursuits']['dispatcher']['changed'],start+50)
            self.assertEqual(len(opportunities(s['records'])),1)

    def test_no_teleport_or_cost_override(self):
        setup(self.root)
        self.step(4)
        snap=load(self.root)
        forged=scene(snap,5)
        forged['records']['npcs']=copy.deepcopy(snap['records']['npcs'])
        forged['records']['npcs']['records'][0]['locationId']='Elsewhere'
        for p in (forged,scene(snap,1,cast=True),scene(snap,changes=dict(passages=[
                dict(passage('outbound','Mail depot','Elsewhere'),minutes=1)]))):
            with self.assertRaises(ValueError):
                commit(self.root,p)
            self.assertEqual(load(self.root),snap)
        for field,value in [('minutes',1),('spent',True),('bank','fake'),('delay',5),
                            ('edge','outbound'),('purpose','night-run')]:
            r=copy.deepcopy(snap['records'])
            r['world_sim']['transit']['legs']['dispatcher'][field]=value
            with self.assertRaises(ValueError):
                validate(r)

    def test_offscreen_privacy_and_competing_work(self):
        s,_=setup(self.root)
        q=scene(s,20)
        candidate=dict(s['records'],**q['records'])
        self.assertIn('dispatcher',reserve(s['records'],candidate))
        s=commit(self.root,q)
        for output in (resume(self.root),focus(self.root,s,['Watch.']),
                       focus(self.root,s,['--host','Watch.'])):
            text=json.dumps(output)
            self.assertNotIn('Mail depot',text)
            self.assertNotIn('night-run',text)
        r=self.step(30)
        self.assertTrue(opportunities(r))
        p=scene(load(self.root),1)
        p['records']['context_pack']['loc']='Private address'
        s=commit(self.root,p)
        self.assertFalse(opportunities(s['records']))
        self.assertNotEqual(s['records']['npcs']['records'][0]['locationId'],'Private address')

    def test_independent_trip_multileg_no_retroactive_credit(self):
        s=exercise(self.root,goal='NO_AGENDA')
        here=s['records']['context_pack']['loc']
        a=passage('first',here,'Exchange')
        b=passage('second','Exchange','Market')
        c=passage('slow',here,'Market','shuttle')
        trip=dict(id='shop',actor='dispatcher',to='Market',purpose='appointment')
        r=self.step(100,changes=dict(passages=[c,b,a],trips=[trip]))
        self.assertEqual(r['npcs']['records'][0]['locationId'],here)
        self.assertFalse(r['world_sim']['transit']['legs'])
        r=self.step(37)
        self.assertEqual(r['npcs']['records'][0]['locationId'],'Exchange')
        self.assertEqual(r['world_sim']['transit']['legs']['dispatcher']['spent'],7)
        r=self.step(23)
        self.assertEqual(r['npcs']['records'][0]['locationId'],'Market')
        self.assertEqual(r['world_sim']['transit']['plans']['shop']['state'],'arrived')
        self.assertFalse(opportunities(r))
        self.assertFalse(path(graph({'a':a,'b':b}),'dispatcher','Market',here))

    def test_cancel_at_last_stop_and_invalid_input(self):
        s=exercise(self.root,goal='NO_AGENDA')
        here=s['records']['context_pack']['loc']
        a=passage('ride',here,'Market')
        trip=dict(id='shop',actor='dispatcher',to='Market',purpose='return')
        for bad in (dict(a,open=1),dict(a,riders=['ghost']),dict(a,to=here),
                    dict(a,mode='instant'),dict(a,origin=''),dict(a,riders=[])):
            with self.assertRaises(ValueError):
                self.step(changes=dict(passages=[bad]))
        self.step(changes=dict(trips=[trip],passages=[a]))
        self.step(10)
        r=self.step(20,changes=dict(cancel=['shop']))
        self.assertEqual(r['npcs']['records'][0]['locationId'],here)
        self.assertFalse(r['world_sim']['transit']['legs'])
        self.assertEqual(r['world_sim']['transit']['plans']['shop']['state'],'cancelled')

    def test_flight_training_and_contract_synergy(self):
        bank=read()
        edge=passage('lane','A','B','shuttle')
        for counts,saved in [({},0),({'flight':3},18),({'flight':7},27),
                             ({'flight':7,'contracts':3},45)]:
            q=price(bank,counts,'pilot','report',edge)
            self.assertEqual(q['minutes'],180-saved+q['delay'])
            self.assertEqual(q,price(bank,counts,'pilot','report',edge))
        self.assertEqual({price(bank,{},str(i),'report',edge)['delay'] for i in range(100)},{0,30})

    def test_duty_intersection_and_unknown_location(self):
        old=dict(world_schedule=[dict(start=0,end=30,activity='patrol')])
        new=dict(world_schedule=[dict(start=10,end=90,activity='free')])
        self.assertEqual(list(intervals(old,new,0,1456)),[(10,30,30),(1450,1456,1470)])
        s,_=setup(self.root)
        p=scene(s,31)
        p['records']['npcs']=copy.deepcopy(s['records']['npcs'])
        p['records']['npcs']['records'][0].pop('locationId')
        s=commit(self.root,p)
        self.assertFalse(s['records']['world_sim']['transit']['legs'])
        self.assertFalse(opportunities(s['records']))

