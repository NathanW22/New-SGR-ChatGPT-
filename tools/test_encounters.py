import copy
import tempfile
import unittest
from pathlib import Path

from campaign_save import atomic, commit, envelope, load, SNAPSHOT
from campaign_handoff import export, restore
from decision import elapse
from encounters import recall
from ninth_berth import proposal
from population_trial import populate
from public_events import boundaries, demo, draft, view, index, TABLE
from spotlight import focus


class Encounters(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)

    def new(self,name):
        root = self.base/name
        r = populate(root,2)['records']
        r['npcs']['records'][1]['locationId']=r['context_pack']['loc']
        r['missions']['records'].append(dict(id='early',meeting='Day 2 00:00',status='active'))
        atomic(root/SNAPSHOT,envelope(r,0,{}))
        return root

    def step(self, root, minutes=0, who=None, spoke=False, site=None, move=None):
        s = load(root)
        p = proposal(s,'clock-'+str(s['revision']),'The lights change.')
        ctx = p['records']['context_pack']
        for k in ('clock_state','context_pack'):
            elapse(p['records'][k],minutes)
        if move:
            ctx['loc']=move
        if who:
            ctx.update(scene_cast=[who],scene_spoke=[who] if spoke else [],cast_turn=ctx['turn'])
        if site:
            p['world_updates']={'incidents':[site]}
        expected=commit(root,p,preview=True)
        self.assertEqual(load(root),s)
        actual=commit(root,p)
        self.assertEqual(actual,expected)
        self.assertEqual(actual,commit(root,p))
        return actual

    def test_restored_return_keeps_last_week(self):
        rows=[]
        for delay in (1,7*1440-3):
            root=self.new(str(delay))
            self.step(root,1440)
            self.step(root,1,'contact-0',True)
            self.step(root,1)
            self.step(root,delay)
            if delay==1:
                export(root,self.base/'trip.zip')
                root=self.base/'restored'
                restore(self.base/'trip.zip',root)
            s=self.step(root,7*1440-2-delay,'contact-0')
            w=s['records']['world_sim']
            self.assertEqual(w['journeys']['contact-0']['practice'],8)
            card=recall(s['records'],'contact-0')
            self.assertEqual((card['lastShared']['day'],card['lastShared']['time']),(9,'23:57'))
            self.assertEqual(card['lastExchange']['turn'],2)
            self.assertEqual(card['beforeEntry']['turn'],2)
            self.assertEqual(card['changesWhileAway'],dict(xp=500,projects=2,jobs=0,accolades=['Route specialist']))
            rows.append(card)
            continuous=self.step(root,0,'contact-0')
            self.assertEqual(recall(continuous['records'],'contact-0')['beforeEntry']['turn'],2)
            self.assertEqual(sum(e['kind']=='scene_entry' for e in continuous['records']['world_sim']['events']),2)
        self.assertEqual(rows[0],rows[1])

    def test_offsite_and_unavailable(self):
        root=self.new('cast')
        with self.assertRaises(ValueError):
            self.step(root,who='contact-1')
        r=load(root)['records']
        r['npcs']['records'][1]['available']=False
        atomic(root/SNAPSHOT,envelope(r,0,{}))
        with self.assertRaises(ValueError):
            self.step(root,who='contact-0')

    def test_calendar(self):
        root=self.new('time')
        self.assertNotIn('appointments',self.step(root,3)['records']['world_sim'])
        self.step(root,1)
        w=self.step(root,1440)['records']['world_sim']
        self.assertEqual(len(w['appointments']),1)
        self.assertEqual(sum(e['kind']=='appointment_elapsed' for e in w['events']),1)

    def test_four_independent_resolutions(self):
        for site in ('freight','transit','market','alley'):
            case=demo(site)
            self.assertNotEqual(case['assisted'],case['unattended'])

    def test_walk_away_and_return(self):
        root=self.new('port')
        s=self.step(root,site='freight')
        r=s['records']
        site=r['context_pack']['loc']
        event,=r['world_sim']['incidents'].values()
        at=boundaries(event)[1][1]
        away=self.step(root,at-event['created'],move='Outer bay')
        self.assertEqual(view(away['records']),[])
        back=self.step(root,1,move=site)
        card,=view(back['records'])
        self.assertIn(card['cue'],focus(root,back,['Look around'])['nearby'])
        from local_host import command
        import json,subprocess
        readout=json.loads(subprocess.check_output(command('brief')+[str(root)]))
        self.assertEqual(readout['player']['nearby'],[card['cue']])
        self.assertNotIn('spoiled packs',str(readout))
        response=draft(back,card['handle'])
        altered=copy.deepcopy(response)
        altered['quote']['minutes']=0
        with self.assertRaises(ValueError):
            commit(root,altered)
        self.assertEqual(commit(root,response,preview=True),commit(root,response))
        self.assertEqual(commit(root,response),load(root))
        with self.assertRaises(ValueError):
            draft(load(root),card['handle'])
        self.assertEqual(view(self.step(root,100)['records']),[])

    def test_broken_catalogue(self):
        row=next(iter(TABLE.values()))
        for rows in ([row,row],[dict(row,minutes=999)],[dict(row,active='')],[]):
            with self.assertRaises(ValueError):
                index(dict(schema='public_event.v1',rows=rows))

