import copy
import itertools
import tempfile
import unittest
from pathlib import Path

from campaign_save import commit, load, validate
from decision import elapse
from ninth_berth import proposal
from pursuits import decision, exercise, demo, opportunities, hook
from public_events import view, draft, boundaries
from spotlight import focus
from world_sim import minute


class Play(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)/'save'

    def step(self, elapsed=0, change=None):
        s=load(self.root)
        p=proposal(s,'step-'+str(s['revision']),'The shift changes.')
        for key in ('context_pack','clock_state'):
            elapse(p['records'][key],elapsed)
        if change:
            change(p)
        preview=commit(self.root,p,preview=True)
        self.assertEqual(s,load(self.root))
        self.assertEqual(commit(self.root,p),preview)
        self.assertEqual(commit(self.root,p),preview)
        return preview

    def test_motive_evidence_and_access_matrix(self):
        for m,e,access in itertools.product(('verify','oppose','protect'),
                                            ('suspected','corroborated','withdrawn'),(True,False)):
            expected='abandon' if e=='withdrawn' else 'verify' if e=='suspected' else m if access else 'wait'
            self.assertEqual(decision(m,e,access),expected)
        self.assertEqual(decision(None,'corroborated',True),'abandon')
        self.assertEqual(decision('oppose','conflicting',True),'verify')

    def test_branch_demo(self):
        branches=demo()['branches']
        self.assertEqual([x['status'] for x in branches],
                         ['met','missed','abandoned','window','waiting'])
        self.assertEqual(branches[3]['opening'][0]['approach'],'verify')
        self.assertEqual(branches[0]['cue']['status'],'met')

    def test_no_motive_or_anonymous_lead(self):
        for name,identity,goal in [('quiet','recognized','NO_AGENDA'),('anon','masked','OPPOSE_PC')]:
            s=exercise(self.root.parent/name,identity,goal)
            self.assertNotIn('pursuits',s['records']['world_sim'])

    def test_partial_duty_hidden_until_confirmed_local_opening(self):
        exercise(self.root,goal='OPPOSE_PC')
        self.assertFalse(opportunities(self.step(15)['records']))
        s=self.step(5)
        self.assertNotIn('hostOnly',focus(self.root,s,['Look around.']))
        out=focus(self.root,s,['--host','Look around.'])
        self.assertEqual(out['hostOnly']['openings'],[dict(actor='dispatcher',status='possible',approach='oppose')])
        self.assertNotIn('dispatcher',out['hostOnly']['actors'])
        def enter(p):
            ctx=p['records']['context_pack']
            ctx.update(scene_cast=['dispatcher'],cast_turn=ctx['turn'])
        s=self.step(2,enter)
        self.assertFalse(opportunities(s['records']))
        host=focus(self.root,s,['--host','Listen.'])['hostOnly']['actors']['dispatcher']
        self.assertEqual(host['reunionLead']['approach'],'oppose')
        self.assertNotIn('pursuits',s['records']['context_pack'])
        self.assertIsNone(hook(self.step(1)['records'],'dispatcher'))

    def test_confirmed_correction_cancels_window(self):
        exercise(self.root)
        self.assertTrue(opportunities(self.step(20)['records']))
        s=self.step(1,lambda p:p.update(social_updates=[dict(op='retract',id='correction',
                                     witness='dispatcher',origin='watch',share=False)]))
        self.assertFalse(opportunities(s['records']))
        self.assertEqual(s['records']['world_sim']['pursuits']['dispatcher']['state'],'abandoned')

    def test_window_cannot_follow_player(self):
        s=exercise(self.root)
        s=self.step(20,lambda p:p['records']['context_pack'].update(loc='Elsewhere'))
        self.assertFalse(opportunities(s['records']))
        row=s['records']['world_sim']['pursuits']['dispatcher']
        self.assertNotEqual(row['place'],'Elsewhere')
        row['place']='Elsewhere'
        with self.assertRaises(ValueError):
            validate(s['records'])
        self.assertEqual(self.step(40)['records']['world_sim']['pursuits']['dispatcher']['state'],'missed')

    def test_old_evidence_does_not_repeat(self):
        exercise(self.root)
        for span in (1600,1,1):
            s=self.step(span)
            self.assertEqual(s['records']['world_sim']['pursuits']['dispatcher']['state'],'expired')

    def test_unavailable_cannot_open(self):
        s=exercise(self.root)
        people=copy.deepcopy(s['records']['npcs'])
        people['records'][0]['available']=False
        s=self.step(22,lambda p:p['records'].update(npcs=people))
        self.assertFalse(opportunities(s['records']))
        self.assertEqual(s['records']['world_sim']['pursuits']['dispatcher']['state'],'abandoned')

    def test_no_remote_window_and_no_retroactive_search(self):
        s=exercise(self.root)
        people=copy.deepcopy(s['records']['npcs'])
        people['records'][0]['locationId']='Another dock'
        s=self.step(20,lambda p:p['records'].update(npcs=people))
        self.assertFalse(opportunities(s['records']))
        people['records'][0]['locationId']=s['records']['context_pack']['loc']
        s=self.step(20,lambda p:p['records'].update(npcs=people))
        self.assertEqual(s['records']['world_sim']['pursuits']['dispatcher']['spent'],0)
        self.assertTrue(opportunities(self.step(20)['records']))
        people['records'][0]['world_schedule'][0]['activity']='training'
        self.assertFalse(opportunities(self.step(0,lambda p:p['records'].update(npcs=people))['records']))

    def test_live_discount_and_last_safe_minute(self):
        from demo_campaign import create
        from trait_lab import read
        create(self.root)
        for i in range(11):
            domain='engineering' if i<8 else 'social'
            self.step(1,lambda p:p.update(progression_updates=[dict(op='check',domain=domain,
                                             objective=f'task{i}',difficulty='routine')]))
        s=self.step(1,lambda p:p.update(world_updates={'incidents':['freight']}))
        r=s['records']
        e,=r['world_sim']['incidents'].values()
        s=self.step(boundaries(e)[2][1]-3-minute(r['clock_state']))
        offer,=view(s['records'])
        self.assertEqual((offer['baseMinutes'],offer['minutes'],offer['savedMinutes']),(4,3,1))
        self.assertEqual(read().incident_quotes(s['records'])[0]['proposed'],3)
        cmd=draft(s,offer['handle'])
        for bad in [dict(cmd,pricing='unknown'),dict(cmd,quote=dict(offer,minutes=1))]:
            with self.assertRaises(ValueError):
                commit(self.root,bad)
        preview=commit(self.root,cmd,preview=True)
        self.assertEqual(load(self.root),s)
        self.assertEqual(commit(self.root,cmd),preview)
        self.assertEqual(commit(self.root,cmd),preview)
        r=preview['records']
        self.assertEqual(minute(r['clock_state'])-minute(s['records']['clock_state']),3)
        e=r['world_sim']['incidents'][cmd['intervene']]
        self.assertEqual(e['efficiency']['rules'],['EF0002','EF0003'])
        e['efficiency']['saved']=2
        with self.assertRaises(ValueError):
            validate(r)
        self.assertFalse(any('handle' in v for v in view(self.step(1)['records'])))

