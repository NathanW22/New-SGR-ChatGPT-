"""End-to-end evidence, warrant and continuity regression tests."""
import copy
import json
from pathlib import Path
import tempfile
import unittest

from campaign_save import commit, load, validate
from casebook import render, exercise
from decision import choose, plan
from demo_campaign import create
from intel import cases, draft, generate, themes, view


class Investigations(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)/'test'
        create(self.root)
        self.snap=load(self.root)

    def settle(self, proposal):
        before=load(self.root)
        preview=commit(self.root,proposal,preview=True)
        self.assertEqual(before,load(self.root))
        self.snap=commit(self.root,proposal)
        self.assertEqual(preview,self.snap)
        self.assertEqual(self.snap,commit(self.root,proposal))
        self.assertEqual(self.snap,load(self.root))
        self.assertEqual(len(plan(self.snap)['choices']),6)
        return self.file()

    def file(self):
        return view(self.snap['records'])['cases'][0]

    def select(self, label, custom=False):
        options=plan(self.snap)['choices']
        index=next(i for i,x in enumerate(options) if x.startswith(label))
        if custom:
            return choose(self.snap,7,options[index])
        return choose(self.snap,index+1)

    def step(self,label):
        return self.settle(self.select(label))

    def start(self,seed='six'):
        return self.settle(draft(self.snap,seed,'warrant'))

    def test_independent_sources_and_original(self):
        self.start()
        self.settle(self.select('Obtain',True))
        f=self.step('Seal a duplicate')
        self.assertEqual(f['evidence']['copy']['parent'],'recording')
        self.assertNotIn('original',f['evidence'])
        f=self.step('Read the independent')
        self.assertTrue(f['disputes'])
        self.assertFalse(any(x.startswith('Reconcile') for x in plan(self.snap)['choices']))
        self.step('Take a statement')
        f=self.step('Reconcile')
        self.assertTrue(all(d['resolved_by']=='review' for d in f['disputes']))
        f=self.step('Submit')
        self.assertEqual(f['status'],'completed')
        self.assertEqual(f['warrant'],[])
        self.assertNotIn('original',f['evidence'])
        self.assertEqual(len(self.snap['records']['progression']['xp_history']),1)
        with self.assertRaises(ValueError):
            draft(self.snap,'another','warrant')

    def test_warrant_stages_through_remand(self):
        self.start()
        self.step('Sign out')
        self.step('Read the independent')
        self.step('Reconcile')
        f=self.step('Refer the')
        self.assertEqual([s['holder'] for s in f['evidence']['original']['custody']],['Player','Accord registry'])
        for stage in ['evaluated','warranted','tracked','cornered','taken','remanded','closed']:
            self.assertEqual(self.settle(choose(self.snap,1))['stage'],stage)
        self.assertEqual(len(self.file()['warrant']),8)
        r=self.snap['records']
        self.assertEqual(len(r['progression']['xp_history']),1)
        self.assertEqual(r['character']['credits'],140)
        self.assertEqual(r['missions']['records'][0]['status'],'active')

    def test_false_claim_and_return_receipt(self):
        seed=next(str(i) for i in range(100) if generate(self.snap['records'],str(i),'warrant')['finding']=='clock')
        self.start(seed)
        self.step('Sign out')
        self.step('Return the original')
        self.step('Read the independent')
        self.step('Reconcile')
        self.step('Refer')
        self.step('Attend')
        self.assertFalse(any('live-capture' in x for x in plan(self.snap)['choices']))
        f=self.step('Have the evaluator')
        self.assertEqual(f['stage'],'cleared')
        self.assertEqual(f['evidence']['original']['holder'],'Registrar')

    def test_stale_choice_tamper_pause_and_return(self):
        self.start()
        p=self.select('Sign out')
        forged=copy.deepcopy(p)
        forged['outcome']['investigation']['op']='review'
        with self.assertRaises(ValueError):
            commit(self.root,forged)
        f=self.step('Set the case')
        with self.assertRaises(ValueError):
            commit(self.root,p)
        self.settle(draft(self.snap,f['id']))
        self.step('Sign out')
        r=copy.deepcopy(self.snap['records'])
        cases(r)[f['id']]['public']['evidence']['original']['holder']='Stranger'
        with self.assertRaises(ValueError):
            validate(r)
        r=copy.deepcopy(self.snap['records'])
        r['intelligence'].pop('investigations')
        r['missions']['records'].pop()
        with self.assertRaises(ValueError):
            validate(r)

    def test_legacy_action_cannot_erase_case(self):
        self.start()
        r=copy.deepcopy(self.snap['records'])
        r['intelligence'].pop('investigations')
        r['missions']['records'].pop()
        with self.assertRaisesRegex(ValueError,'Investigation records'):
            commit(self.root,dict(expected_revision=self.snap['revision'], action_id='skip',
                                  records=dict(intelligence=r['intelligence'],missions=r['missions'])))

    def test_render_and_location_locks(self):
        r=self.snap['records']
        self.assertNotIn('lease',themes(r))
        with self.assertRaises(ValueError):
            draft(self.snap,'X','intake')
        for place,theme in [('Kaelor','intake'),('Corellia · Coronet','pylon')]:
            rr=copy.deepcopy(r)
            rr['context_pack']['loc']=place
            self.assertIn(theme,themes(rr))
            self.assertEqual(generate(rr,'x',theme),generate(rr,'x',theme))
        first=self.start()
        self.assertNotIn('finding',json.dumps(first))
        self.assertNotIn('hunter',json.dumps(first))
        self.assertNotIn('seed',json.dumps(first))
        self.assertNotIn('</script><img',render(dict(name='</script><img src=x>')))
        self.assertEqual(len(exercise()['steps']),2)
        self.assertEqual((Path(__file__).resolve().parents[1]/'docs/SGR-Casebook.html').read_text(),
                         render(dict(exercise=exercise())))


class ZoneCoverage(unittest.TestCase):
    def test_every_zone_and_location_id(self):
        from intel import BANK, PLACES
        self.assertEqual(len(BANK['cases']),33)
        for theme, job in BANK['cases'].items():
            if job['zone']=='any':
                continue
            for place in PLACES[job['zone']]:
                r=dict(context_pack=dict(loc=place),intelligence={})
                self.assertEqual(generate(r,'arrival',theme)['title'],job['title'])
                r['context_pack']['loc']='A distant relay'
                self.assertNotIn(theme,themes(r))
