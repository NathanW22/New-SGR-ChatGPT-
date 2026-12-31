"""Career tests use disposable snapshots. No live pilot or NPC is edited."""
import copy
import json
from pathlib import Path
import tempfile
import unittest

import ambitions as a
from campaign_save import atomic,commit,envelope,load,validate
from ninth_berth import proposal
from population_trial import populate,jump
from spotlight import focus

A,B,C,D=['contact-'+str(i) for i in range(4)]


class Careers(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)/'game'
        self.r=populate(self.root,4)['records']
        self.group=self.r['npcs']['records'][1:]
        for i,n in enumerate(self.group):
            n['locationId']='Workshop'
            n['attributes']=dict(AGI=10,SEN=11,STM=12,FRC=1,CRP=0)
            n['world_schedule']=[dict(start=480,end=720,activity='office' if i in (1,2) else 'training')]
            n['dossier']['History']['objective']='Pay off a debt'

    def save(self):
        atomic(self.root/'campaign_state.json',envelope(self.r,0,{}))
        return load(self.root)

    def job(self,key='a',payer=B,pay=15,delay=543,trait='Patient'):
        req=dict(id=key,payer=payer,pay=pay,interval=delay,activity='training',trait=trait,
                 outcome='A calibration passed.')
        return a.offer(self.r,req)['world_updates']['register'][0]

    def post(self,jobs,ops=None):
        before=self.save()
        p=proposal(before,'trial','Two vacant posts.')
        p['world_updates']=dict(register=jobs)
        p['social_updates']=ops or []
        expected=commit(self.root,p,preview=True)
        self.assertEqual(before,load(self.root))
        self.assertEqual(expected,commit(self.root,p))
        self.assertEqual(expected,commit(self.root,p))
        return expected

    def test_demo_and_repeated_choice(self):
        view=a.demo()
        self.assertEqual(view['totalCredits'],400)
        self.assertEqual(view['assignments'],dict(a=C,b=C,c=C,d=D))
        self.assertEqual(view['afterTwoLosses']['status'],'seeking another employer')
        self.assertEqual([i['basis'] for i in view['ties']],['professional rivalry','repeat partnership'])

    def test_all_compiler_ambitions_locked(self):
        source=(Path(__file__).resolve().parents[1]/'lib/core/npc_compiler.dart').read_text()
        names=source.split('final goal = text(')[1].split("'")[3].split('|')
        self.assertEqual(set(names),set(a.PATHS))
        self.assertEqual(len(set(sum(a.PATHS.values(),()))),36)
        for aim in names+['Find an old teacher']:
            self.group[0]['dossier']['History']['objective']=aim
            v=a.inspect(self.r,A)
            self.assertEqual(v['plan']['aim'],aim)
            self.assertFalse(v['saved'])
        self.assertNotIn('journeys',self.r['world_sim'])

    def test_new_points_and_caps(self):
        self.group[0]['attributes'].update(AGI=100,SEN=99,STM=99)
        self.group[-1].pop('attributes')
        self.save()
        r=jump(self.root,13)['records']
        j=a.inspect(r,A)
        self.assertEqual(j['points'],dict(invested={'SEN':1,'STM':1},banked=1))
        self.assertEqual(j['plan']['finished'],4)
        self.assertEqual(j['plan']['portfolios'],1)
        self.assertEqual(a.inspect(r,D)['points']['banked'],3)
        self.assertEqual(r['progression'],self.r['progression'])
        self.assertEqual(r['npcs']['records'][1]['attributes'],dict(AGI=100,SEN=100,STM=100,FRC=1,CRP=0))
        r['world_sim']['journeys'][A]['allocation']['banked']=3
        with self.assertRaises(ValueError):
            validate(r)

    def test_older_career_preserves_ap(self):
        self.group[0].pop('attributes')
        self.save()
        r=jump(self.root,13)['records']
        j=r['world_sim']['journeys'][A]
        del j['foundation'],j['allocation']
        r['npcs']['records'][1]['attributes']={'AGI':18}
        validate(r)
        self.r=r
        self.save()
        newer=jump(self.root,14)['records']
        self.assertEqual(a.inspect(newer,A)['points'],dict(invested={},banked=3))
        self.assertEqual(a.inspect(newer,A)['plan']['finished'],0)

    def test_locked_offer_and_no_location_guess(self):
        self.assertEqual(self.job()['location'],'Workshop')
        for args in (dict(pay=101),dict(pay=-1),dict(delay=0),dict(payer='invented')):
            with self.assertRaises(ValueError):
                self.job(**args)
        self.group[1].pop('locationId')
        self.group[1]['dossier']['History']['location']='Workshop'
        with self.assertRaises(ValueError):
            self.job()

    def test_money_or_fit_and_fallback(self):
        self.group[3]['dossier']['History']['objective']='Master a discipline'
        # A prefers pay. D chooses the match before comparing pay.
        self.post([self.job('a',B,5),self.job('z',C,70,trait='Loyal')])
        w=jump(self.root,2)['records']['world_sim']
        self.assertEqual((w['threads']['a']['worker'],w['threads']['z']['worker']),(D,A))
        self.assertNotIn('runner_up',w['threads']['z'])

    def test_no_double_spend_or_ghost_loser(self):
        self.post([self.job('a',B,60),self.job('b',B,60),self.job('c',C,20)])
        r=jump(self.root,2)['records']
        t=r['world_sim']['threads']
        self.assertEqual(t['b']['status'],'unfunded')
        self.assertEqual(t['c']['worker'],D)
        self.assertNotIn('runner_up',t['a'])
        self.assertEqual(sum(n['dossier']['Economy']['credits'] for n in r['npcs']['records'][1:]),400)

    def test_prior_contact_boundary_prevents_a_bid(self):
        ops=[dict(id='bar',op='observe',code='BAR',witnesses=[A,B],text='A boundary was set.'),
             dict(id='limit',op='interaction',actor=B,other=A,because='bar',response='SET_LIMIT',
                  shared=False,scope='CONTACT')]
        self.post([self.job()],ops)
        t=jump(self.root,2)['records']['world_sim']['threads']['a']
        self.assertEqual(t['worker'],D)
        self.assertNotIn('runner_up',t)

    def test_rival_takes_alternative_and_private_only(self):
        self.post([self.job(),self.job('b',B,15,1983),self.job('c',B,40,3423),self.job('d',C,5,3423)])
        before=jump(self.root,3)
        seen=focus(self.root,before,['--host','Wait',D,A])
        self.assertEqual(seen['hostOnly']['links'][0]['basis'],'professional rivalry')
        self.assertNotIn('rivalry',json.dumps(focus(self.root,before,['Wait',D,A])))
        self.assertNotIn('Pay off a debt',json.dumps(focus(self.root,before,['Wait',D,A])))
        # Remove the usual winner, so the lower-paying alternative proves a voluntary change.
        p=proposal(before,'close','A shift ends.')
        p['records']['npcs']=copy.deepcopy(before['records']['npcs'])
        p['records']['npcs']['records'][1]['available']=False
        commit(self.root,p)
        t=jump(self.root,4)['records']['world_sim']['threads']
        self.assertEqual(t['d']['worker'],D)
        self.assertEqual(t['c']['status'],'unfilled')

    def test_equivalent_time_partitions(self):
        start=self.post([self.job(),self.job('b',B,15,1983),self.job('c',B,40,3423),self.job('d',C,5,3423)])
        second=self.root.parent/'other'
        populate(second,4)
        atomic(second/'campaign_state.json',start)
        full=jump(self.root,20)['records']
        for day in range(2,21):
            jump(second,day,'09:00')
            split=jump(second,day)['records']
        for field in ('threads','journeys','trust'):
            self.assertEqual(full['world_sim'][field],split['world_sim'][field])
        self.assertEqual(full['npcs'],split['npcs'])

    def test_replacement_keeps_progress(self):
        self.save()
        before=jump(self.root,4)
        p=proposal(before,'change','A new aim.')
        p['records']['npcs']=copy.deepcopy(before['records']['npcs'])
        p['records']['npcs']['records'][1]['dossier']['History']['objective']='Explore distant worlds'
        r=commit(self.root,p)['records']
        plan=a.inspect(r,A)['plan']
        self.assertEqual((plan['replaced'],plan['finished']),('Pay off a debt',0))
        self.assertEqual(a.inspect(r,A)['xp'],250)
        self.assertEqual(r['world_sim']['journeys'][A]['foundation']['exercise'],'EX009')
        self.assertEqual(plan['next'],'Prepare a sample manifest')

    def test_mutual_backing_and_service_eligibility(self):
        for n in self.group:
            n['faction']='VAGA'
            n['dossier']['Faction']=dict(stage='Full member',affiliation='Guild',publicAllegiance='Guild')
        ops=[dict(id='mutual',op='observe',code='HELP',witnesses=[B,D],text='They defended each other.')]
        for x,y in [(B,D),(D,B)]:
            ops.append(dict(id='aid-'+x,op='interaction',actor=x,other=y,because='mutual',
                            response='BACKED_UP',shared=False))
        self.post([self.job(str(i),B,10,543+i*1440) for i in range(3)],ops)
        snap=jump(self.root,4)
        r=snap['records']
        self.assertEqual(a.inspect(r,D)['plan']['review'],'Eligible for a faction service review')
        self.assertEqual(r['npcs']['records'][-1]['dossier']['Faction'],self.group[-1]['dossier']['Faction'])
        links=focus(self.root,snap,['--host','Wait',B,D])['hostOnly']['links']
        self.assertEqual(links[0]['basis'],'working alliance')
        self.assertNotIn('working alliance',json.dumps(focus(self.root,snap,['Wait',B,D])))
        self.assertNotIn('review',a.inspect(r,A)['plan'])
