import copy
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from campaign_save import atomic,commit,envelope,load,validate
from decision import choose,plan
from demo_campaign import create
from factions import seed
from local_host import command
from ninth_berth import proposal
from regions import bulletin,draft,view


class RegionTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.save=Path(temp.name)/'game'
        create(self.save)
        self.r=load(self.save)['records']
        self.r['context_pack']['faction_offices']=['WAYF','MERG']
        self.r['character']['credits']=2500
        self.reset()

    def reset(self):
        self.r['factions']=seed(self.r)
        atomic(self.save/'campaign_state.json',envelope(self.r,0,{}))

    def run_turn(self,p):
        original=load(self.save)
        trial=commit(self.save,p,preview=True)
        self.assertEqual(load(self.save),original)
        self.assertEqual(trial,commit(self.save,p))
        self.assertEqual(trial,commit(self.save,p))
        return trial['records']

    def step(self,method,lane='freight'):
        return self.run_turn(draft(load(self.save),method,lane,'WAYF' if method=='post' else None))

    def buy(self,item='Utility Belt',op='buy'):
        p=proposal(load(self.save),'shop','An invoice prints.')
        p['faction_exchange']=dict(op=op,item=item,faction='WAYF')
        return self.run_turn(p)

    def quote(self,r,item='Utility Belt'):
        return next(q['credits'] for q in view(r)['desks'][0]['offers'] if q['item']==item and q['op']=='buy')

    def test_receipt_survives_restoration(self):
        a=self.step('post')
        self.assertEqual(self.quote(a),250)
        b=self.step('wait')
        self.assertEqual((b['clock_state']['day'],self.quote(b)),(2,312))
        self.assertEqual(self.quote(b,'Padded Work Vest'),300)
        c=self.buy()
        self.assertEqual(c['character']['credits'],2500-self.quote(b))
        self.assertEqual(c['factions']['receipts'][0]['source']['market']['markup'],25)
        d=self.step('express')
        self.assertEqual(bulletin(d)[0]['stage'],'resolved')
        self.assertEqual(d['character']['credits'],2500-312+150)
        self.assertEqual(len(d['factions']['receipts']),2)
        subprocess.check_output(command('campaign_check')+[str(self.save)])
        d['factions']['receipts'][0]['source']['market']['minute']+=80
        with self.assertRaises(ValueError):
            validate(d)

    def test_numbered_choice_and_replay(self):
        self.step('post')
        s=load(self.save)
        card=plan(s)
        self.assertEqual(len(card['choices']),6)
        self.assertTrue(card['custom_input'])
        slot=next(i+1 for i,c in enumerate(card['choices']) if c.startswith('Join the relief crew'))
        p=choose(s,slot)
        self.assertEqual(p['decision']['minutes'],12)
        broken=copy.deepcopy(p)
        broken['outcome']['region']['method']='express'
        with self.assertRaises(ValueError):
            commit(self.save,broken)
        r=self.run_turn(p)
        self.assertEqual(r['character']['credits'],2620)
        self.assertEqual(r['factions']['balances']['WAYF'],{'rep':3,'ip':5})
        self.assertEqual(r['clock_state']['local_time'],'00:09')
        with self.assertRaises(ValueError):
            self.step('post')
        with self.assertRaises(ValueError):
            self.step('crew')

    def test_autonomous_and_scoped(self):
        self.step('post')
        critical=self.step('wait')
        self.assertEqual(bulletin(critical)[0]['stage'],'shortage')
        stale=draft(load(self.save),'crew','freight')
        r=self.step('wait')
        self.assertEqual(self.quote(r),375)
        elsewhere=copy.deepcopy(r)
        elsewhere['context_pack']['loc']='Another quay'
        self.assertEqual(self.quote(elsewhere),250)
        self.assertFalse(bulletin(elsewhere))
        after=self.step('wait')
        self.assertEqual(self.quote(after),250)
        self.assertEqual(bulletin(after)[0]['stage'],'restored')
        self.assertFalse(after['factions']['receipts'])
        with self.assertRaises(ValueError):
            commit(self.save,stale)

    def test_missing_desk_tool_and_injection(self):
        with self.assertRaises(ValueError):
            draft(load(self.save),'post','safety','JEDI')
        self.step('post','safety')
        with self.assertRaises(ValueError):
            self.step('express','safety')
        direct=proposal(load(self.save),'fake','No.')
        direct['supply']=dict(method='crew',lane='safety')
        with self.assertRaises(ValueError):
            commit(self.save,direct)
        r=self.step('wait','safety')
        self.assertEqual(self.quote(r,'Padded Work Vest'),375)
        self.assertEqual(self.quote(r),250)

    def test_discount_and_earned_offer_match(self):
        self.r['character']['faction_standing']={'WAYF':30}
        self.reset()
        self.step('post','signal')
        r=self.step('wait','signal')
        self.assertEqual(self.quote(r,'Secure communicator'),600)
        bid=bulletin(r)[0]['offers'][0]
        self.assertEqual(bid['credits'],240)
        paid=self.step('crew','signal')
        self.assertEqual(paid['character']['credits'],2500+bid['credits'])

    def test_clock_jump_and_combat_guard(self):
        self.step('post')
        p=proposal(load(self.save),'rest','Shift change.')
        for k in ('clock_state','context_pack'):
            p['records'][k].update(day=2,local_time='12:00')
        r=self.run_turn(p)
        self.assertEqual(bulletin(r)[0]['stage'],'restored')
        self.assertFalse(bulletin(r)[0]['offers'])
        s=load(self.save)
        s['records']['gate_run']['active']=True
        with self.assertRaises(ValueError):
            draft(s,'post','signal','WAYF')

