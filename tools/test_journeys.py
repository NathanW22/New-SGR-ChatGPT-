import copy
import json
import tempfile
import unittest
from pathlib import Path

from campaign_save import load,commit,atomic,envelope,validate
from decision import choose
from ninth_berth import proposal
from population_trial import populate,jump,trial
from spotlight import focus
from world_sim import advance


class JourneyTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)/'a'
        self.before=populate(self.root,6)

    def test_partition_replay_and_earned_progress(self):
        r=jump(self.root,13)['records']
        second=self.root.parent/'b'
        populate(second,6)
        for day in range(2,14):
            jump(second,day,'08:12')
            split=jump(second,day)
        self.assertEqual(split['records']['world_sim']['journeys'],r['world_sim']['journeys'])
        j=r['world_sim']['journeys']['contact-0']
        self.assertEqual((j['level'],j['xp'],j['earned_ap'],j['completed_projects']),(2,0,3,4))
        self.assertEqual(r['progression'],self.before['records']['progression'])
        self.assertEqual(r['npcs']['records'][1]['dossier']['Progression']['level'],2)
        j['xp']=100
        with self.assertRaises(ValueError):
            validate(r)

    def test_off_duty_or_unavailable_get_nothing(self):
        r=self.before['records']
        group=r['npcs']['records'][1:]
        group[0]['available']=False
        group[1]['canon']=True
        group[2]['alive']=False
        group[3]['world_schedule'][0]['activity']='rest'
        group[4]['gateId']='hidden'
        atomic(self.root/'campaign_state.json',envelope(r,0,{}))
        current=jump(self.root,6)['records']['world_sim']['journeys']
        self.assertEqual(list(current),['contact-5'])
        self.assertEqual(current['contact-5']['practice'],5)

    def test_scene_entry_links_and_privacy(self):
        r=self.before['records']
        r['npcs']['records'][1]['locationId']=r['context_pack']['loc']
        atomic(self.root/'campaign_state.json',envelope(r,0,{}))
        snap=jump(self.root,4)
        p=choose(snap,7,'Look around.')
        p['outcome']=dict(scene=dict(prose='The doors open.',objective='Decide.',
            choices=list('abcdef'),scene_cast=['contact-0']),
            social_updates=[dict(op='observe',id='rare',text='They remember the silver bell.',
                witnesses=['contact-0','contact-1'],code='BELL')])
        original=load(self.root)
        self.assertEqual(commit(self.root,p,preview=True),commit(self.root,p))
        snap=load(self.root)
        shot=focus(self.root,snap,['--host','Pause','contact-1'])
        self.assertEqual(set(shot['hostOnly']['actors']),{'contact-0','contact-1'})
        self.assertEqual(shot['hostOnly']['sharedMoments'][0]['knownToPlayer'],False)
        self.assertEqual(shot['contacts'][0]['knownLinks'],['Worker 0'])
        self.assertIn('pursuit',shot['hostOnly']['actors']['contact-1'])
        safe=focus(self.root,snap,['Pause','contact-1'])
        for word in ('silver bell','apprentice','pursuit','Worker 2','Worker 3','xp','hostOnly'):
            self.assertNotIn(word,json.dumps(safe['contacts']))
        self.assertNotIn('silver bell',json.dumps(safe))
        self.assertEqual(snap,load(self.root))
        self.assertNotEqual(original,snap)
        with self.assertRaises(ValueError):
            focus(self.root,snap,['--host','Pause','invented'])

    def test_employer_rejected_and_paid_only_once(self):
        r=self.before['records']
        payer='contact-0'
        a,b='contact-1','contact-2'
        for who in [1,2]:
            n=r['npcs']['records'][1+who]
            n['locationId']='Yard 0'
            n['world_schedule']=[dict(start=0,end=300,activity='training')]
        r['social']['actors'][a]['reliability'][payer]=-3
        atomic(self.root/'campaign_state.json',envelope(r,0,{}))
        p=proposal(load(self.root),'notice','A job is posted.')
        job=dict(id='invoice',kind='job',location='Yard 0',payer=payer,activity='training',
                 interval=30,pay=10,trait='Patient',outcome='A signal light works again.')
        p['world_updates']=dict(register=[job])
        commit(self.root,p)
        done=jump(self.root,2)
        ledger=done['records']['world_sim']
        self.assertEqual(ledger['threads']['invoice']['worker'],b)
        self.assertEqual(ledger['journeys'][b]['earned_xp'],500)
        self.assertEqual(ledger['journeys'][b]['practice'],0)
        self.assertEqual(ledger['journeys'][a]['practice'],1)
        next_day=jump(self.root,3)
        self.assertEqual(next_day['records']['world_sim']['journeys'][b]['jobs'],['invoice'])
        self.assertTrue(any(l['basis']=='completed work' for l in
            focus(self.root,next_day,['--host','Wait',payer,b])['hostOnly']['links']))

    def test_crowd_does_not_expand_the_scene(self):
        small,big=trial(20),trial(500)
        self.assertEqual(small['bytes'],big['bytes'])
        self.assertEqual((big['levelled'],big['contacts']),(500,2))
