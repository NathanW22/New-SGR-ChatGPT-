import copy
import json
import unittest
from pathlib import Path
from unittest.mock import patch

import trait_lab as lab

ROOT = Path(__file__).resolve().parents[1]


def ev(n, kind, day=None):
    return dict(id='receipt'+str(n),actor='pilot',turn=n,day=day or n,
                event=kind,objective='site'+str(n))


def successes(count):
    checks, awards = [], []
    for n in range(count):
        slug = 'repair-'+str(n)
        checks.append(dict(action=slug,domain='engineering',objective=slug,success=True))
        awards.append(dict(action=slug,key='check:'+slug,source='Engineering victory',xp=50))
    return dict(progression=dict(checks=checks,xp_history=awards))


class TraitTests(unittest.TestCase):
    def setUp(self):
        self.bank = lab.read()
        self.actor = self.bank.build('pilot','npc')
        self.pc = self.bank.build('pilot','pc')

    def test_input_and_fixture_agree(self):
        source = json.loads((ROOT/'skills/trait_cards_121.json').read_bytes(),
                            object_pairs_hook=lab.unique)
        self.assertEqual(lab.BANK.read_text(),json.dumps(source,indent=2,sort_keys=True,
                                                         ensure_ascii=False)+'\n')
        from public_events import TABLE
        from journeys import PROJECTS
        self.assertEqual(set(TABLE),set(self.bank.incidents))
        self.assertEqual(tuple(x[2] for x in PROJECTS), ('Route specialist','Triage specialist',
                         'Source analyst','Workshop specialist','Watch leader','Skilled practitioner'))

    def test_every_row_can_activate(self):
        for key, row in self.bank.traits.items():
            with self.subTest(key=key):
                selected, job, events, measures, role = [], None, [], None, 'npc'
                if row['learn']:
                    rule = row['learn']
                    events = [ev(i+1,rule['event']) for i in range(rule['days'])]
                elif row['milestone']:
                    role = row['milestone']['role']
                    measures = row['milestone']['needs']
                elif row['source']=='background':
                    job = next(k for k,j in self.bank.jobs.items() if key in j['grants'])
                else:
                    selected.append(key)
                build = self.bank.build('pilot',role,job,selected)
                for e in row['effects']:
                    out = self.bank.preview(build,events,e['when'],[e['action']],measures=measures)
                    self.assertIn(key,out['audit']['active'])
                    self.assertEqual(self.bank.preview(build,events,'',[],measures=measures)
                                     ['hostOnly']['cues'],[])

    def test_reject_invalid_content(self):
        data = json.loads(lab.BANK.read_bytes())
        for table, index, change in [
                ('traits',0,dict(cost=True)), ('traits',0,dict(id='TR0002')),
                ('traits',1,dict(effects=[])), ('traits',5,dict(tags='field|field')),
                ('traits',8,dict(cost=2)), ('backgrounds',0,dict(grants=['TR9999'])),
                ('traits',17,dict(milestone=dict(role='pc',path='systems',stage=2,needs={'engineering':2}))),
                ('efficiencies',0,dict(requires=['TR0009'])), ('efficiencies',1,dict(percent=21)),
                ('efficiencies',2,dict(requires=['TR0017','TR0018'])),
                ('efficiencies',3,dict(requires=['TR9999'])), ('incidents',0,dict(action='attack'))]:
            bad = copy.deepcopy(data)
            bad[table][index].update(change)
            with self.subTest(change=change),self.assertRaises(ValueError):
                lab.Bank(bad)
        with self.assertRaises(ValueError):
            json.loads('{"traits":[],"traits":[]}',object_pairs_hook=lab.unique)

    def test_choices_never_touch_attributes(self):
        with self.assertRaises(ValueError):
            self.bank.build('p','pc',chosen=['TR0005','TR0010'])
        for chosen in [['TR0016'],['TR0018'],['TR0001'],['TR0005','TR0005']]:
            with self.assertRaises(ValueError):
                self.bank.build('p','pc',chosen=chosen)
        self.bank.build('p','pc',chosen=['TR0005','TR0006'])
        with self.assertRaises(ValueError):
            self.bank.build('p','pc',chosen=['TR0005','TR0006'],mode='balanced')
        self.bank.build('p','pc',chosen=['TR0005','TR0006','TR0009'],mode='balanced')

    def test_seed_and_locks(self):
        args = ('pilot','seed','BG0001',['TR0009'],3)
        first = self.bank.suggest(*args)
        self.assertEqual(first,self.bank.suggest(*args))
        self.assertIn('TR0009',first['chosen'])
        with self.assertRaises(ValueError):
            self.bank.suggest('pilot','seed',locked=['TR0010','TR0005'])
        with self.assertRaises(ValueError):
            self.bank.suggest('pilot','seed',count=9)
        self.assertEqual(len(self.bank.suggest('pilot','seed',count=8)['chosen']),8)

    def test_replay_is_idempotent_and_blocks_farming(self):
        stream = [ev(i,'protected',1) for i in range(1,6)]
        stream += [dict(ev(6,'protected'),objective='site1'),ev(7,'protected')]
        self.assertEqual(self.bank.replay(self.actor,stream)['changes'],[])
        stream.append(ev(8,'protected'))
        self.assertEqual(self.bank.replay(self.actor,stream+stream),self.bank.replay(self.actor,stream))
        self.assertEqual(self.bank.replay(self.actor,stream)['active'],['TR0015'])
        stream.extend(ev(i,'abandoned') for i in range(9,12))
        result = self.bank.replay(self.actor,stream)
        self.assertEqual([x['op'] for x in result['changes']],['learned','retired'])
        self.assertEqual(result['active'],[])
        for v in [dict(stream[0],actor='other'),dict(stream[0],event='debriefed'),
                  dict(ev(12,'protected'),day=2)]:
            with self.assertRaises(ValueError):
                self.bank.replay(self.actor,stream+[v])
        with self.assertRaises(ValueError):
            self.bank.replay(dict(self.actor,pin='wrong'),stream)

    def test_vulnerability_and_remediation(self):
        locked = self.bank.build('pilot','npc',chosen=['TR0009'])
        stream = [ev(i,'trained') for i in range(1,5)]
        self.assertEqual(self.bank.replay(locked,stream)['active'],['TR0009'])
        self.assertEqual(self.bank.preview(locked,stream,'confined|partner',['repair'])
                         ['audit']['adjustments']['repair'],0)
        stream.extend(ev(i,'recovered') for i in range(5,9))
        self.assertEqual(self.bank.replay(locked,stream)['active'],[])
        self.assertEqual(self.bank.replay(locked,stream+[ev(9,'trained')])['active'],['TR0014'])

    def test_receipts_and_tiers(self):
        r = successes(3)
        r['progression']['checks'][2]['success']=False
        self.assertFalse(self.bank.progress(r)['earned'])
        r = successes(3)
        r['progression']['xp_history'][0]['action']='wrong'
        self.assertFalse(self.bank.progress(r)['earned'])
        r = successes(3)
        r['progression']['checks'] *= 12
        self.assertEqual([t['id'] for t in self.bank.progress(r)['earned']],['TR0017'])
        self.assertEqual([t['id'] for t in self.bank.progress(successes(8))['earned']],['TR0018'])
        self.assertFalse(self.bank.progress({})['earned'])
        self.assertNotIn('TR0020',[t['id'] for t in self.bank.milestones('pc',dict(social=5))['earned']])

    def test_efficiency_costs_floor_and_no_stacking(self):
        def paid(measures,base=20,floor=1,tags='deadline|fault'):
            return self.bank.quote(self.pc,[],tags,'repair','minutes',base,floor,measures=measures)
        counts = dict(engineering=8,social=3)
        self.assertEqual(paid({})['proposed'],20)
        self.assertEqual(paid(dict(engineering=8))['proposed'],16)
        self.assertEqual(paid(counts)['proposed'],15)
        for engineer in (8,15):
            for social in (3,6,8):
                self.assertEqual(paid(dict(engineering=engineer,social=social))['proposed'],15)
        self.assertEqual(paid(counts,tags='fault')['proposed'],16)
        self.assertEqual(paid(counts,20,19)['proposed'],19)
        self.assertEqual(paid(counts,1)['proposed'],1)
        self.assertEqual(paid(counts,3)['saved'],0)
        with self.assertRaises(ValueError):
            paid(counts,1,2)
        for base in range(1,200):
            self.assertLessEqual(paid(counts,base)['saved']*4,base)

    def test_all_methods_reachable_and_bounded(self):
        for key,rule in self.bank.efficiencies.items():
            role,background,events,measures='pc',None,[],{}
            grants, selected=set(),[]
            for trait in rule['requires']:
                row=self.bank.traits[trait]
                if row['milestone']:
                    role=row['milestone']['role']
                    for k,v in row['milestone']['needs'].items():
                        measures[k]=max(measures.get(k,0),v)
                if row['learn']:
                    events.extend(ev(i,row['learn']['event']) for i in range(1,row['learn']['days']+1))
                if row['source']=='background':
                    grants.add(trait)
                if row['source'] in ('aptitude','burden'):
                    selected.append(trait)
            if grants:
                background=next(k for k,j in self.bank.jobs.items() if grants<=set(j['grants']))
            b=self.bank.build('pilot',role,background,selected)
            def quote(context,base=100,floor=1):
                return self.bank.quote(b,events,context,rule['action'],rule['unit'],base,floor,measures=measures)
            self.assertIn(key,{x['id'] for x in quote(rule['when'])['sources']})
            for token in rule['when'].split('|'):
                context='|'.join(v for v in rule['when'].split('|') if v!=token)
                self.assertNotIn(key,{x['id'] for x in quote(context)['sources']})
            for base in range(1,101):
                for floor in {1,base,max(1,base-1)}:
                    q=quote(rule['when'],base,floor)
                    self.assertTrue(floor<=q['proposed']<=base and q['saved']*4<=base)
                    self.assertEqual(q['proposed']+q['saved'],base)

    def test_materials_and_effort(self):
        for key,kind,tags,action,unit in [('BG0004','repaired','isolated|fault','repair','materials'),
                                         ('BG0002','protected','danger|partner','protect','effort')]:
            actor = self.bank.build('pilot','npc',key)
            stream = [ev(i,kind) for i in range(1,4)]
            result = self.bank.quote(actor,stream,tags,action,unit,20)
            self.assertEqual(result['saved'],5)
            self.assertEqual(len(result['sources']),2)

    def test_reunion_only_ranks_eligible_choices(self):
        scout = self.bank.build('pilot','npc','BG0003')
        for strength,route,motive,expected in [('reported',True,True,False),
                 ('withdrawn',True,True,False),('corroborated',False,True,False),
                 ('corroborated',True,False,False),('witnessed',True,True,True)]:
            out = self.bank.reunion(scout,[],dict(stance='afraid',evidence=dict(basis=strength)),
                                    motive,route,'crowd',['withdraw','pursue'])
            self.assertEqual('pursue' in out['audit']['ranked'],expected)
            self.assertNotIn('active',out['hostOnly'])
            self.assertLessEqual(len(out['hostOnly']['cues']),2)
        self.assertEqual(self.bank.preview(self.pc,[],'danger',['protect'],
                                          measures=dict(interventions=3))['hostOnly']['cues'],[])
        sample=lab.demo(self.bank)['scenes']
        self.assertEqual([r['stance'] for r in sample],['wary','afraid','afraid','wary'])
        self.assertEqual([r['cues'][0]['option'] for r in sample[1]['outlooks']],
                         ['verify','protect','pursue'])

    def test_career_hook_is_cast_only(self):
        career = dict(origin=dict(track=2),practice=9,completed_projects=3,jobs=[])
        r = dict(npcs=dict(records=[dict(id='a')]),clock_state=dict(turn=2),
                 context_pack=dict(scene_cast=['a'],cast_turn=2),world_sim=dict(journeys={'a':career}))
        old = copy.deepcopy(r)
        cue = self.bank.spotlight(r,'a',dict(stance='wary'))
        self.assertEqual(cue['option'],'verify')
        self.assertEqual(r,old)
        r['clock_state']['turn']=3
        self.assertIsNone(self.bank.spotlight(r,'a',dict(stance='wary')))
        career['jobs']=['unknown']
        with self.assertRaises(ValueError):
            self.bank.progress(r,'a')

    def test_public_quotes_only_for_available_interventions(self):
        r = successes(8)
        for i, row in enumerate(successes(3)['progression']['checks']):
            a = 'talk'+str(i)
            r['progression']['checks'].append(dict(row,action=a,objective=a,domain='social'))
            r['progression']['xp_history'].append(dict(action=a,key='check:'+a,xp=10,source='Social victory'))
        r['world_sim'] = dict(incidents=dict(site=dict(template=dict(id='PE001'))))
        before = copy.deepcopy(r)
        with patch('public_events.view',return_value=[]):
            self.assertEqual(self.bank.incident_quotes(r),[])
        with patch('public_events.view',return_value=[dict(response='Repair',minutes=4,handle='site')]):
            self.assertEqual(self.bank.incident_quotes(r)[0]['proposed'],3)
        self.assertEqual(before,r)

