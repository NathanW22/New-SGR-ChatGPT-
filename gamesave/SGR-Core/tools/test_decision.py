"""Run the bundled director against real transactional saves."""
import copy
import tempfile
import unittest
from pathlib import Path
from campaign_save import atomic, commit, envelope, load
from decision import plan, choose
from demo_campaign import create
from flight_deck import ARRIVAL, setup
from flight import quote, responses


class DecisionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)/'save'

    def stage(self, snap, rules):
        r = snap['records']
        c = r['context_pack']
        c['action_rules'] = dict(zip(c['choices'],rules))
        atomic(self.root/'campaign_state.json',envelope(r,snap['revision'],snap['actions']))
        return load(self.root)

    def proposal(self, snap, slot, text=None, **ops):
        p = choose(snap,slot,text)
        p['outcome'] = dict(scene=dict(prose='A light blinks.',objective='Check the signal.',choices=ARRIVAL),**ops)
        return p

    def settle(self, p):
        before = load(self.root)
        actual = commit(self.root,p,preview=True)
        self.assertEqual(load(self.root),before)
        self.assertEqual(commit(self.root,p),actual)
        self.assertEqual(commit(self.root,p),actual)
        return actual

    def test_cost_time_rollover_and_stale_selection(self):
        create(self.root)
        snap = self.stage(load(self.root),[dict(credits=10,minutes=4)])
        p = self.proposal(snap,1)
        stale = self.proposal(snap,2)
        edited = copy.deepcopy(p)
        edited['decision']['credits'] = 0
        for x in (edited,dict(p,records={}),dict(p,checkpoint='other')):
            with self.assertRaises(ValueError):
                commit(self.root,x,preview=True)
        end = self.settle(p)['records']
        self.assertEqual(end['clock_state'],dict(day=2,turn=1,local_time='00:01',o66=99))
        self.assertEqual(end['character']['credits'],130)
        self.assertNotIn('action_rules',end['context_pack'])
        with self.assertRaises(ValueError):
            commit(self.root,stale)

    def test_write_in_and_award(self):
        create(self.root)
        snap = load(self.root)
        with self.assertRaises(ValueError):
            choose(snap,7,'Deploy a tracking device')
        label = '  Feel for movement beneath the floor.  '
        op = dict(op='check',domain='force',difficulty='routine',objective='trace-motion')
        p = self.proposal(snap,7,label,progression_updates=[op])
        r = self.settle(p)['records']
        self.assertEqual(r['history']['events'][-1]['action'],label)
        self.assertEqual(r['progression']['xp'],250)
        self.assertEqual(r['character']['force'],2)

    def test_voyage_interruption_and_quotes(self):
        start = setup(self.root)
        rules = [dict(resolver='flight',to=t,lane=l) for t in ('Kamino','Kashyyyk')
                 for l in ('standard','smuggler','express')]
        snap = self.stage(start,rules)
        for rule,option in zip(rules,plan(snap)['options'],strict=True):
            receipt = quote(snap['records'],rule['to'],rule['lane'])
            for k in ['fuel','minutes']:
                self.assertEqual(receipt[k],option[k])
            self.assertEqual(receipt['paid'],option['credits'])
            self.assertEqual(receipt['risk'],option['riskPercent'])
        wait = self.settle(self.proposal(snap,1))
        self.assertEqual(wait['records']['character']['credits'],5400)
        f = wait['records']['flight']
        self.assertEqual(plan(wait)['mode'],'flight')
        for x in plan(wait)['options']:
            v = responses(f)[x['flight']['choice']]
            self.assertEqual(x['minutes'],f['ship']['pending']['remaining']+v['minutes'])
            self.assertEqual((x['fuel'],x['credits'],x['hullDamage']),(v['fuel'],v['paid'],v['damage']))
        with self.assertRaises(ValueError):
            commit(self.root,self.proposal(wait,7,'Ignore the interception'))
        end = self.settle(self.proposal(wait,5))['records']
        self.assertEqual(end['context_pack']['loc'],'Kamino')
        self.assertEqual(end['character']['credits'],5400)
        self.assertEqual(end['flight']['ship']['pending'],None)

    def test_depleted_reserves_and_unavailable_crew(self):
        snap = self.stage(setup(self.root),[dict(resolver='flight',to='Kamino',lane='standard')])
        r = snap['records']
        label = r['context_pack']['choices'][0]
        for obj,k,v in [(r['character'],'credits',0),(r['flight']['ship'],'fuel',0),
                        (r['flight']['ship'],'berth','Another dock'),(r['npcs']['records'][-1],'alive',False)]:
            before = obj.get(k)
            obj[k] = v
            self.assertNotIn(label,plan(snap)['choices'])
            obj[k] = before

