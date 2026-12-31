"""Private knowledge and attribution across live turn operations and folder restores."""
import copy
from itertools import product
import json
import subprocess
import unittest

from campaign_handoff import export, restore
from campaign_save import commit, load
from impressions import demo, view
from local_host import command
from seamless_contacts import project
from social import advance, perspective, validate
from spotlight import notes
import test_social as scenarios
from test_social import A, B, report, receipt


def claim(key='obs', actor=A, identity='recognized', case='bridge', deed='brutality', share=False):
    return dict(op='account', id=key, witness=actor, case=case, deed=deed,
                identity=identity, share=share)


def correction(actor=A, share=False):
    return dict(op='retract', id='withdraw', origin='obs', witness=actor, share=share)


class Evidence(unittest.TestCase):
    setUp = scenarios.SocialTests.setUp
    proposal = scenarios.SocialTests.proposal
    turn = scenarios.SocialTests.turn

    def test_long_return(self):
        series = [s['impression'] for s in demo()['steps']]
        self.assertEqual([s['stance'] for s in series],
                         ['reassured','reassured','wary','wary','afraid','afraid','wary'])
        self.assertIn('contrast', series[4])
        self.assertEqual(series[4]['evidence']['learned'], 4001)

    def test_matrix(self):
        # D-011 uses real operators for all 24 combinations. No invented receipts.
        from pathlib import Path
        fixture = Path(__file__).resolve().parents[1]/'test/fixtures/impression_sources.json'
        rows = json.loads(fixture.read_bytes())['rows']
        cases = {(r['channel'],r['identity'],r['correction']=='corrected'):r for r in rows}
        self.assertEqual(len(cases),24)
        for channel, identity, corrected in product(
                ('witness', 'independent', 'echo', 'failed'),
                ('recognized','suspected','masked'), (False,True)):
            with self.subTest(channel=channel, identity=identity, corrected=corrected):
                fixture_row = cases[channel,identity,corrected]
                self.assertEqual(fixture_row['receipt'], {'failed':'none','witness':'witnessed'}.get(channel,'delivered'))
                r = copy.deepcopy(self.r)
                r['npcs']['records'].append(dict(id='peer',name='Peer'))
                state = None

                def step(*ops):
                    nonlocal state
                    r['clock_state']['turn'] += 1
                    state = advance(r, state, 'trial'+str(r['clock_state']['turn']), list(ops))

                direct = channel == 'witness'
                start = [claim(identity=identity)]
                if not direct:
                    start.append(report())
                if channel == 'independent':
                    start += [claim('other', 'peer', identity), report('peer', B, 'alt', 'other')]
                elif channel == 'echo':
                    start.append(report(A, 'peer','via'))
                step(*start)
                if not direct:
                    self.assertFalse(view(state,B))
                    ops = [receipt('failed' if channel=='failed' else 'delivered')]
                    if channel == 'independent':
                        ops.append(receipt(ref='alt'))
                    elif channel == 'echo':
                        ops += [receipt(ref='via'),report('peer',B,'copy','via-receipt')]
                    step(*ops)
                    if channel == 'echo':
                        first = view(state,B)
                        step(receipt(ref='copy'))
                        self.assertEqual(view(state,B), first)
                who = A if direct else B
                prior = view(state, who)
                if corrected:
                    step(correction(),report(A,B,'fix','withdraw'))
                    if not direct:
                        self.assertEqual(view(state,B),prior)
                    step(receipt(ref='fix'))
                now = view(state, who)
                if identity == 'masked' or channel=='failed':
                    self.assertEqual(now,{})
                else:
                    expected = ('withdrawn' if corrected and channel!='independent' else
                                'suspected' if identity=='suspected' else
                                'witnessed' if direct else
                                'corroborated' if channel=='independent' and not corrected else 'reported')
                    self.assertEqual(now['evidence']['basis'],expected)

    def test_disputed_identification_and_credible_power(self):
        s = self.turn(claim(), claim('contrary', B, 'excluded'), report())
        self.assertEqual(view(s,B)['evidence']['basis'],'challenged')
        s = self.turn(receipt())
        self.assertEqual(view(s,B)['evidence']['basis'],'conflicting')
        self.assertNotIn('risk',view(s,B))
        s = self.turn(claim('skill',A,case='arena',deed='prowess'))
        self.assertIn('risk',view(s,A))

    def test_saved_preview_restoration_and_secrecy(self):
        p = self.proposal(claim(),report())
        before = load(self.save)
        simulated = commit(self.save,p,preview=True)
        self.assertEqual(load(self.save),before)
        self.assertEqual(simulated,commit(self.save,p))
        self.assertEqual(simulated,commit(self.save,p))
        self.turn(receipt())
        export(self.save,self.base/'move.zip')
        self.save=self.base/'restored'
        restore(self.base/'move.zip',self.save)
        r=load(self.save)['records']
        self.assertEqual(view(r['social'],B)['stance'],'wary')
        self.assertEqual(notes(r,[B])['actors'][B]['impression']['stance'],'wary')
        self.assertNotIn('brutality', json.dumps(project(self.save,False)))
        self.assertNotIn('brutality', json.dumps(perspective(r['social'],B)))
        subprocess.check_output(command('campaign_check')+[str(self.save)])
        s=self.turn(correction(),report(A,B,'fix','withdraw'))
        self.assertEqual(view(s,B)['stance'],'wary')
        s=self.turn(receipt('failed','fix'))
        self.assertEqual(view(s,B)['stance'],'wary')
        self.assertEqual(view(s,A)['stance'],'withhold judgment')

    def test_distrust_and_failed_automatic_route(self):
        r=copy.deepcopy(self.r)
        r['npcs']['records'][0]['public_contact']['connections']=[B]
        r['npcs']['records'][1]['public_contact']={'channel':'route'}
        r['social']['actors'][B]['reliability'][A]=-1
        r['clock_state'].update(turn=5,day=2,local_time='09:00')
        s=advance(r,r['social'],'send',[claim(share=True)])
        r['clock_state'].update(turn=6,local_time='09:05')
        after=advance(r,s,'arrive',[])
        self.assertEqual(view(after,B)['evidence']['basis'],'distrusted')
        r['npcs']['records'][1]['available']=False
        failed=advance(r,s,'fail',[])
        self.assertFalse(view(failed,B))
        self.assertEqual(next(iter(failed['reports'].values()))['status'],'failed')

    def test_withdrawal_in_flight_and_long_jump(self):
        r=copy.deepcopy(self.r)
        r['npcs']['records'][0]['public_contact']['connections']=[B]
        r['npcs']['records'][1]['public_contact']={'channel':'route','connections':['peer']}
        r['npcs']['records'].append(dict(id='peer', public_contact={'channel':'relay'}))
        def run(state, turn, t, updates):
            r['clock_state'].update(turn=turn,day=2,local_time=t)
            return advance(r,state,str(turn),updates)
        original=run(r['social'],3,'07:00',[claim(share=True)])
        pending=run(original,4,'07:01',[correction(share=True)])
        end=run(pending,5,'07:30',[])
        for who in (B,'peer'):
            self.assertEqual(view(end,who)['evidence']['basis'],'withdrawn')
        prior = run(pending,5,'07:05',[])
        self.assertEqual(view(prior,B)['stance'],'wary')
        self.assertEqual(view(run(prior,6,'07:30',[]),'peer')['stance'],'withhold judgment')

    def test_original_rescue_and_misidentification(self):
        s=self.turn(scenarios.observe('rescue',A,'PC_SAVED_ME'))
        self.assertNotIn('impressions',s)
        s=self.turn(claim())
        self.assertIn('contrast',view(s,A))
        s=self.turn(correction())
        self.assertNotIn('contrast',view(s,A))
        self.assertEqual(view(s,A)['stance'],'withhold judgment')

    def test_mutations_and_laundering(self):
        s=self.turn(claim(),report())
        for bad in (correction(B),claim('duplicate'),claim('x',B,deed='mercy'),
                    dict(claim('inject',B),stance='afraid')):
            with self.assertRaises(ValueError):
                self.turn(bad)
        s=self.turn(receipt())
        for path, value in [(('events','report-receipt','sender'),B),
                            (('reports','report','status'),'failed'),
                            (('events','obs','identity'),'masked'),
                            (('impressions',B,'stance'),'afraid')]:
            bad=copy.deepcopy(s)
            bad[path[0]][path[1]][path[2]]=value
            with self.assertRaises(ValueError):
                validate(bad,999)

