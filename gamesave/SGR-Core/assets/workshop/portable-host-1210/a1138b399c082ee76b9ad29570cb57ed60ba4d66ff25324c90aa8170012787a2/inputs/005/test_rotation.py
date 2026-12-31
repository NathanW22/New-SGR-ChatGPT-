"""Replay the board's preconditions against the real scheduler and offer path."""
import copy
import json
import tempfile
import unittest
from pathlib import Path

from campaign_save import commit, load
from decision import elapse
from ninth_berth import proposal
from public_events import TABLE, boundaries, draft, rotation, schedule, view
from pursuits import advance, exercise, opportunities
from world_sim import minute


def cases(name):
    return json.loads((Path(__file__).resolve().parents[1] /
                       f'test/fixtures/{name}.v1.json').read_bytes())['rows']


class RotationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp=tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.base=exercise(Path(tmp.name)/'test')['records']

    def test_all_sites_without_repeat_and_replay(self):
        seen=set()
        for site in sorted({t['site'] for t in TABLE.values()}):
            r=copy.deepcopy(self.base)
            world=r['world_sim']
            for i in range(8):
                old=copy.deepcopy(r)
                seed=dict(site=site,rotation=True)
                key=schedule(r,seed,'arrive')
                self.assertEqual(key,schedule(old,seed,'arrive'))
                self.assertEqual(old,r)
                e=world['incidents'][key]
                t=e['template']
                self.assertNotIn(t['id'],seen)
                seen.add(t['id'])
                e['phase']='active'
                world['cursor']=boundaries(e)[1][1]
                r['inventory']['items']=[]
                self.assertEqual('handle' in view(r)[0], t['item'] is None)
                if t['item']:
                    r['inventory']['items']=[t['item']]
                self.assertEqual(view(r)[0]['handle'],key)
                e['phase']='closed'
                world['cursor']+=1440
            self.assertNotEqual(rotation(world['incidents'],site,'next',True)['id'],t['id'])
        self.assertEqual(seen,set(TABLE))
        for bad in [dict(site='market',rotation=1),dict(site='freight',rotation=True,id='PE005'),'unknown']:
            with self.assertRaises(ValueError):
                schedule(copy.deepcopy(self.base),bad,'arrive')

    def test_committed_rotation_and_help(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/'test'
            s=exercise(root)
            def step(request):
                before=load(root)
                preview=commit(root,request,preview=True)
                self.assertEqual(load(root),before)
                self.assertEqual(commit(root,request),preview)
                self.assertEqual(commit(root,request),preview)
                return load(root)
            p=proposal(s,'station','The lift arrives.')
            p['world_updates']=dict(incidents=[dict(site='transit',rotation=True)])
            s=step(p)
            e,=s['records']['world_sim']['incidents'].values()
            wait=boundaries(e)[1][1]-minute(s['records']['clock_state'])
            p=proposal(s,'wait','The lift opens.')
            for k in ('context_pack','clock_state'):
                elapse(p['records'][k],wait)
            s=step(p)
            offer,=view(s['records'])
            after=step(draft(s,offer['handle']))
            self.assertEqual(view(after['records'])[0],dict(cue=e['template']['result']))
            self.assertEqual(minute(after['records']['clock_state'])-
                             minute(s['records']['clock_state']),offer['minutes'])

    def test_cost_cases(self):
        for row in cases('intervention_time'):
            with self.subTest(case=row['id']):
                r=copy.deepcopy(self.base)
                checks,awards=[],[]
                for domain in ['engineering','social']:
                    for i in range(row[domain]):
                        goal=domain+str(i)
                        checks.append(dict(domain=domain,success=True,action=goal,objective=goal))
                        awards.append(dict(action=goal,xp=1,key='check:'+goal,source=domain.title()+' victory'))
                r['progression']=dict(checks=checks,xp_history=awards)
                w=r['world_sim']
                w['incidents']={}
                t=TABLE[row['template']]
                r['inventory']['items']=[t['item']] if t['item'] else []
                for i in range(row['interventions']):
                    k=str(i)
                    w['events'].append(dict(kind='incident',id=k,action=k,result='result'))
                    w['incidents'][k]=dict(phase='closed',location='old',helped=k,created=i,template=TABLE['PE004' if t['id']!='PE004' else 'PE001'])
                target=schedule(r,t['site'],'arrive')
                e=w['incidents'][target]
                self.assertEqual(e['template'],t)
                w['cursor']=boundaries(e)[2][1]-row['remaining']
                e['phase']='active' if row['remaining'] else 'aftermath'
                offer,=view(r)
                self.assertEqual(offer.get('minutes'),row['expectedMinutes'])
                if row['id']=='IT002':
                    self.assertEqual(offer['savedMinutes'],1)
                if row['id']=='IT003':
                    self.assertNotIn('handle',offer)

    def test_lead_cases(self):
        for case in cases('local_leads'):
            with self.subTest(case=case['id']):
                self.assertEqual(self.resolve(case,20),case['expected'])
                if case['id']=='LL010':
                    self.assertEqual(self.resolve(case,21),'window')

    def resolve(self,case,duty_end):
        who='dispatcher'
        r=copy.deepcopy(self.base)
        w=r['world_sim']
        w.pop('pursuits',None)
        actor=r['social']['actors'][who]
        actor.update(goal=case['goal'],objective=None)
        belief=r['social']['impressions'][who]
        belief.pop('contrast',None)
        correction=case['basis'] in ('withdrawn','challenged','distrusted')
        belief['evidence']['basis']='witnessed' if correction else case['basis']
        n=r['npcs']['records'][0]
        if case['site']!='same':
            n.pop('location',None)
            n['locationId']=None if case['site']=='unknown' else 'next dock'
        r['clock_state']['local_time']='12:00'
        w['cursor']=minute(r['clock_state'])
        start=w['cursor']
        end=start%1440+duty_end if case['id']=='LL010' else 1440
        n['world_schedule']=[dict(start=0,end=end,activity=case['duty'])]
        advance(r,copy.deepcopy(r),'start',set())
        def tick(at,enter=False,correct=False):
            old=copy.deepcopy(r)
            elapse(r['clock_state'],start+at-w['cursor'])
            w['cursor']=start+at
            if enter:
                r['context_pack'].update(scene_cast=[who],cast_turn=r['clock_state']['turn'])
            if correct:
                belief['evidence']['basis']=case['basis']
            advance(r,old,'at'+str(at),set())
        if case['id']=='LL008':
            r['context_pack']['loc']='away'
        if case['id'] in ('LL008','LL009','LL011','LL012','LL013'):
            tick(20)
            self.assertEqual(w['pursuits'][who]['state'],'window')
            if case['id']=='LL008':
                self.assertFalse(opportunities(r))
        if correction:
            tick(case['minutes']-1)
            self.assertIn(w['pursuits'][who]['state'],('searching','window'))
        tick(case['minutes'],case['id'] in ('LL009','LL011','LL012','LL013'),correction)
        return w.get('pursuits',{}).get(who,{}).get('state','quiet')

