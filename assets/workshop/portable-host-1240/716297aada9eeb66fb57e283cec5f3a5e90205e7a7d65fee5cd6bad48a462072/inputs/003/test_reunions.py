"""One private approach per verified meeting, across both folder hosts."""
import copy
import json
from pathlib import Path
import tempfile
import unittest

from campaign_save import commit, load, validate
from decision import plan, choose
from flight_deck import ARRIVAL
from pursuits import allows_reunion, hook, reunion_receipt
from spotlight import focus
from transit_demo import scene, setup


class ReunionTests(unittest.TestCase):
    def test_matrix(self):
        rows=json.loads((Path(__file__).parents[1]/'test/fixtures/reunion_evidence.v1.json').read_bytes())['rows']
        self.assertEqual(len(rows),24)
        for row in rows:
            self.assertEqual(allows_reunion(row['journey'],row['presence']=='confirmed',
                                             row['prior_use']=='repeated'),row['allow_hint'],row['id'])

    def test_two_hosts_same_action_and_single_cue(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/'save'
            s,_=setup(root)
            for minutes in (12,38):
                s=commit(root,scene(s,minutes))
            self.assertNotIn('reunions',plan(s,host=True)['hostOnly'])
            s=commit(root,scene(s,1,cast=True))
            who='dispatcher'
            r=s['records']
            cue=hook(r,who)
            self.assertIn('journey',cue)
            private=plan(s,host=True)
            self.assertEqual(private.pop('hostOnly')['reunions'],{who:cue})
            self.assertEqual(private,plan(s))
            self.assertEqual(focus(root,s,['--host','Look.'])['hostOnly']['actors'][who]['reunionLead'],cue)
            for value in ('reunionLead','Mail depot','travelled to check','delayed en route'):
                self.assertNotIn(value,json.dumps([private,focus(root,s,['Look.'])]))
            hidden=copy.deepcopy(s)
            hidden['records']['npcs']['records'][0]['identity_known']=False
            self.assertNotIn('reunions',plan(hidden,host=True)['hostOnly'])
            for field,value in [('arrival','wrong'),('journey','cancelled'),('turn',0),('approach','attack')]:
                tampered=copy.deepcopy(r)
                tampered['world_sim']['pursuits'][who]['reunion'][field]=value
                with self.assertRaises(ValueError):
                    validate(tampered)
            w=copy.deepcopy(r)['world_sim']
            row=w['pursuits'][who]
            final=next(e['leg'] for e in w['events'] if e['kind']=='arrival' and e['leg']['purpose']==row['id'])
            final['purpose']='unrelated'
            self.assertNotIn('journey',reunion_receipt(dict(world_sim=w),who,row))
            final['purpose']=row['id']
            w['transit']['routes'][final['edge']]['to']='Wrong stop'
            self.assertIsNone(reunion_receipt(dict(world_sim=w),who,row))
            p=choose(s,7,'Wait by the turnstile.')
            p['outcome']=dict(scene=dict(prose='The bell falls silent.',objective='Check the platform.',
                                         choices=ARRIVAL,scene_cast=[who]))
            first=commit(root,p,preview=True)
            self.assertEqual(first,commit(root,p,preview=True))
            self.assertEqual(load(root),s)
            self.assertEqual(hook(load(root)['records'],who),cue)
            self.assertEqual(first,commit(root,p))
            self.assertEqual(first,commit(root,p))
            again=load(root)
            self.assertEqual(again,first)
            self.assertNotIn('reunions',plan(again,host=True)['hostOnly'])
            card=focus(root,again,['--host','Look.'])['hostOnly']['actors'][who]
            self.assertNotIn('reunionLead',card)
            self.assertNotIn('earnedApproach',card)
            self.assertIn('beforeEntry',card['encounter'])
            after=commit(root,scene(again,1))
            back=commit(root,scene(after,1,cast=True))
            self.assertIsNone(hook(back['records'],who))

