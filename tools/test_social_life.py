"""End-to-end NPC autonomy on isolated, checkpointed campaigns."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from campaign_save import atomic, commit, envelope, load
from decision import plan as choices
from demo_campaign import create
from local_host import command
from seamless_contacts import project
from social import seed
from social_life import inspect, shift, limits

PC, RIN, ORA = 'pilot','dispatcher','runner'


def observation(key, *witnesses, shared=False):
    return dict(id=key,op='observe',code=key.upper(),witnesses=list(witnesses),
                text='Recorded '+key,shared=shared)


def reaction(key, response, *, other=PC, shared=True, **extra):
    return dict(id='reaction-'+key,op='interaction',actor=RIN,other=other,
                because=key,response=response,shared=shared,**extra)


def schedule_move(key, actor, when, **extra):
    return dict(id='move-'+key,op='plan',actor=actor,because=key,at=dict(day=2,local_time=when),
                activity='watch' if actor==RIN else 'dispatch',goal='CHECK_'+key.upper(),**extra)


class ActorTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.save=Path(tmp.name)/'actors'
        create(self.save)
        r=load(self.save)['records']
        r['npcs']['records'][0].update(
            dossier={'Schedule':{'watch':'23:30–00:20','rest':'00:20–06:00'}},
            public_contact=dict(channel='Receiver',connections=[ORA],
                metrics=dict(trust=98,loyalty=47,rivalry=4,attraction=17)))
        r['npcs']['records'].append(dict(id=ORA,public_name='Ora',name='Ora',age=28,
            world_schedule=[dict(start=2,end=15,activity='dispatch')],
            public_contact=dict(channel='Yard desk')))
        r['social']=seed(r)
        r['context_pack']['choices'][0]='Contact Rin'
        self.stage(r)

    def stage(self,r):
        atomic(self.save/'campaign_state.json',envelope(r,0,{}))

    def turn(self,*ops,at=None):
        before=load(self.save)
        r=before['records']
        key='step-'+str(before['revision'])
        for part in ('clock_state','context_pack'):
            r[part]['turn']+=1
            if at:
                r[part].update(day=2,local_time=at)
        r['history']['events'].append(dict(action_id=key,event='The lift shudders.'))
        proposal=dict(action_id=key,expected_revision=before['revision'],social_updates=list(ops),
                      records={k:r[k] for k in ('clock_state','context_pack','history')})
        original=load(self.save)
        preview=commit(self.save,proposal,preview=True)
        self.assertEqual(original,load(self.save))
        self.assertEqual(preview,commit(self.save,proposal))
        self.assertEqual(preview,commit(self.save,proposal))
        return preview

    def contacts(self):
        public=project(self.save,False)
        self.assertEqual(public,json.loads(subprocess.check_output(command('contacts')+['--save',str(self.save)])))
        return public['contacts'][0]

    def test_independent_shifts_midnight_and_failed_hop(self):
        start=self.turn(observation('light',RIN),observation('lift',ORA),
            schedule_move('light',RIN,'00:01',recipient=ORA),schedule_move('lift',ORA,'00:04'))
        self.assertEqual(inspect(start)['actors'][RIN]['shift']['activity'],'watch')
        self.assertEqual(start,load(self.save))
        early=self.turn(at='00:01')
        views=inspect(early)['actors']
        self.assertEqual(views[RIN]['goal'],'CHECK_LIGHT')
        self.assertNotEqual(views[ORA]['goal'],'CHECK_LIFT')
        self.assertNotIn('Recorded light',json.dumps(views[ORA]))
        self.assertEqual(early['records']['social']['reports']['message:move-light']['status'],'queued')
        last=self.turn(dict(id='failure',op='receipt',report='message:move-light',status='failed'),at='00:21')
        self.assertEqual(inspect(last)['actors'][RIN]['intent'],'REST')
        self.assertEqual(inspect(last)['actors'][ORA]['goal'],'CHECK_LIFT')
        self.assertNotIn('Recorded light',json.dumps(inspect(last)['actors'][ORA]))
        self.assertNotIn('Recorded light',json.dumps(self.contacts()))
        with self.assertRaises(ValueError):
            self.turn(dict(op='receipt',id='again',report='message:move-light',status='delivered'))
        self.assertEqual(last,load(self.save))

    def test_delivery_is_hearsay_and_only_once(self):
        self.turn(observation('light',RIN),schedule_move('light',RIN,'00:01',recipient=ORA))
        self.turn(at='00:03')
        final=self.turn(dict(op='receipt',id='heard',report='message:move-light',status='delivered'))
        memories=inspect(final)['actors'][ORA]['memories']
        self.assertEqual(len(memories),1)
        self.assertEqual((memories[0]['basis'],memories[0]['source']),('reported',RIN))

    def test_no_unearned_plan_and_changed_goal_wins(self):
        original=load(self.save)
        for op in (schedule_move('light',ORA,'00:04'),schedule_move('light',RIN,'00:20'),
                   schedule_move('light',RIN,'00:01',recipient=PC)):
            with self.assertRaises(ValueError):
                self.turn(observation('light',RIN),op)
        self.assertEqual(original,load(self.save))
        self.turn(observation('light',RIN),schedule_move('light',RIN,'00:05'))
        self.turn(dict(op='agenda',actor=RIN,id='protect',goal='PROTECT_PC',because='light'))
        current=self.turn(at='00:06')
        rin=inspect(current)['actors'][RIN]
        self.assertEqual(rin['goal'],'PROTECT_PC')
        self.assertEqual(rin['decisions'][0]['result'],'superseded')
        self.assertEqual(shift(current['records']['npcs']['records'][0],2880+20)['activity'],'rest')

    def test_public_scores_private_reaction_and_boundaries(self):
        for key,response in [('rescue','BACKED_UP'),('race','OUTMANEUVERED'),('date','SHOWED_INTEREST')]:
            self.turn(observation(key,RIN,PC,shared=True),reaction(key,response))
        self.turn(observation('secret',RIN,PC),reaction('secret','CONFIDENCE_BROKEN',shared=False))
        card=self.contacts()
        self.assertEqual(card['scores'],dict(Trust=100,Loyalty=50,Rivalry=9,Attraction=20))
        self.assertNotIn('secret',json.dumps(card))
        self.assertEqual(inspect(load(self.save))['actors'][RIN]['ties'][PC]['scores']['trust'],92)
        closed=self.turn(observation('pause',RIN,PC,shared=True),reaction('pause','SET_LIMIT',scope='CONTACT'))
        self.assertEqual(self.contacts()['blocked'],'Contact paused')
        self.assertNotIn('Contact Rin',choices(closed)['choices'])
        with self.assertRaises(ValueError):
            self.turn(observation('later',RIN,PC,shared=True),reaction('later','SHOWED_INTEREST'))
        opened=self.turn(observation('resume',RIN,PC,shared=True),reaction('resume','LIFT_LIMIT',scope='CONTACT'))
        self.assertIn('Contact Rin',choices(opened)['choices'])
        self.assertFalse(limits(opened['records']['social'],RIN,PC))

    def test_separate_pair_no_reciprocity_or_public_disclosure(self):
        result=self.turn(observation('contest',RIN,ORA),reaction('contest','OUTMANEUVERED',other=ORA,shared=False))
        actors=inspect(result)['actors']
        self.assertIn(ORA,actors[RIN]['ties'])
        self.assertNotIn(RIN,actors[ORA]['ties'])
        self.assertNotIn('contest',json.dumps(self.contacts()))

    def test_no_manufactured_or_duplicate_reactions(self):
        for ops in [(observation('lift',RIN),reaction('lift','TRUCE')),
                    (observation('lift',RIN,PC),reaction('lift','TRUCE')),
                    (observation('lift',RIN,PC,shared=True),reaction('lift','TRUCE'),
                     dict(reaction('lift','FAIR_DEAL'),id='more')),
                    (observation('lift',RIN,PC,shared=True),reaction('lift','LIFT_LIMIT',scope='CONTACT'))]:
            with self.assertRaises(ValueError):
                self.turn(*ops)
        self.assertEqual(load(self.save)['revision'],0)

