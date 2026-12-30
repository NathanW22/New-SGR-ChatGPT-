"""Engine-owned reputation and host isolation at real campaign checkpoints."""
import json
import subprocess
import unittest
from pathlib import Path
import test_social_life as fixtures
from campaign_save import commit, load
from consequences import project, draft, cues, RULES
from decision import choose
from local_host import command
from social import seed, validate
from social_life import inspect

PC, A, B = fixtures.PC, fixtures.RIN, fixtures.ORA


def breach(*seen):
    return dict(id='breach',op='betrayal',target=A,text='The pilot sold the route.',witnesses=list(seen))


class Reputation(unittest.TestCase):
    setUp=fixtures.ActorTests.setUp
    stage=fixtures.ActorTests.stage
    turn=fixtures.ActorTests.turn
    contacts=fixtures.ActorTests.contacts

    def web(self,dispute=False):
        r=load(self.save)['records']
        people=r['npcs']['records']
        people[1]['public_contact'].update(connections=[A,'c'],metrics={'trust':60})
        for who,peers in [('c',[B,'d']),('d',['c'])]:
            people.append(dict(id=who,name=who,public_name=who,
                public_contact=dict(channel='local',connections=peers)))
        r['social']=seed(r)
        if dispute:
            r['social']['actors'][B]['reliability'][A]=-1
        self.stage(r)

    def test_chain_fades_and_stops_across_midnight(self):
        self.web()
        start=self.turn(breach(A),at='00:01')
        self.assertEqual(inspect(start)['actors'][A]['ties'][PC]['scores']['trust'],86)
        self.assertEqual(self.contacts()['scores']['Trust'],86)
        self.assertFalse(cues(start['records']['social'],B))
        first=self.turn(at='00:06')
        s=first['records']['social']
        self.assertEqual(cues(s,B)[0]['basis'],'reported')
        self.assertEqual(inspect(first)['actors'][B]['ties'][PC]['scores']['trust'],57)
        self.assertFalse(cues(s,'c'))
        later=self.turn(at='00:30')
        state=later['records']['social']
        self.assertTrue(cues(state,'c'))
        self.assertFalse(cues(state,'d'))
        self.assertEqual(len(state['reports']),2)
        self.assertEqual(len([e for e in state['events'].values() if 'incident' in e]),3)
        subprocess.check_output(command('campaign_check')+[str(self.save)])
        self.contacts()
        self.assertNotIn('HEARD_',json.dumps(project(self.save,later,choose(later,7,'Listen.'))))

    def test_silent_act_and_duplicate_impact(self):
        self.web()
        s=self.turn(breach())['records']['social']
        self.assertFalse(s['reports'])
        self.assertFalse(cues(s,A))
        with self.assertRaises(ValueError):
            self.turn(dict(breach(A),id='new'),dict(breach(B),id='again'))

    def test_witness_overlap_is_charged_once_and_no_forged_delivery(self):
        self.web()
        state=self.turn(breach(A,B))['records']['social']
        self.assertEqual(len(state['reports']),1)
        self.assertEqual(cues(state,B)[0]['basis'],'witnessed')
        key=next(iter(state['reports']))
        with self.assertRaises(ValueError):
            self.turn(dict(id='fake',op='receipt',report=key,status='delivered'))
        e=next(e for e in state['events'].values() if 'incident' in e)
        e['effects']['trust']=100
        with self.assertRaises(ValueError):
            validate(state,100)

    def test_long_jump_and_unreliable_source(self):
        self.web(dispute=True)
        self.turn(breach(A),at='00:01')
        snapshot=self.turn(at='00:25')
        state=snapshot['records']['social']
        self.assertEqual(inspect(snapshot)['actors'][B]['ties'][PC]['scores']['trust'],60)
        self.assertFalse(cues(state,'c'))
        self.assertIn('Distrusts',cues(state,B)[0]['stance'])

    def test_channel_change_blocks_delivery(self):
        self.web()
        self.turn(breach(A),at='00:01')
        r=load(self.save)['records']
        r['npcs']['records'][1]['available']=False
        self.stage(r)
        state=self.turn(at='00:25')['records']['social']
        self.assertFalse(cues(state,B))
        self.assertEqual(next(iter(state['reports'].values()))['status'],'failed')

    def test_draft_first_then_prose_then_exact_commit(self):
        self.web()
        snap=load(self.save)
        proposal=draft(snap,choose(snap,7,'Sell the route to the rival.'),A,'The pilot sold the route.',[A])
        before=project(self.save,snap,proposal,A)
        self.assertFalse(project(self.save,snap,proposal,B)['actorPerspective'])
        self.assertEqual(load(self.save),snap)
        proposal['outcome']['scene']=dict(prose='The lift shudders.',objective='Decide.',
                                          choices=['Option '+str(i) for i in range(6)])
        after=commit(self.save,proposal)
        self.assertEqual(before['actorPerspective'],cues(after['records']['social'],A))
        self.assertEqual(commit(self.save,proposal),after)
        with self.assertRaises(ValueError):
            project(self.save,after,proposal,A)

    def test_subject_rule_matches_design(self):
        path=Path(__file__).resolve().parents[1]/'test/fixtures/state_engine.json'
        data=json.loads(path.read_text())['disposition']
        row=next(r for rows in data.values() if isinstance(rows,list) for r in rows
                 if isinstance(r,dict) and r.get('code')=='PC_BETRAYED_ME')
        self.assertEqual(RULES[row['code']],(row['deltas'],row['reliability']))
