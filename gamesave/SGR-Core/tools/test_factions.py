import copy
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from campaign_save import commit, load, atomic, envelope
from demo_campaign import create
from factions import NAMES, seed, desk_view, validate, tier
from faction_gear import SIGNATURES
from ninth_berth import proposal, branch, ROUTES
from progression import effects
from update_game import files
from backfill import migrate


class FactionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)/'save'
        create(self.root)
        self.r = load(self.root)['records']
        self.r['context_pack']['faction_offices'] = ['WAYF']
        self.terms = dict(sponsor='WAYF',opponent='MERG',fee=2000,risk='sensitive')
        self.r['missions']['records'][0].update(kind='faction', faction_contract=self.terms)
        self.stage()

    def stage(self):
        atomic(self.root/'campaign_state.json',envelope(self.r,0,{}))

    def plan(self):
        p = proposal(load(self.root), 'deliver','The key turns.')
        p['records']['missions'] = copy.deepcopy(self.r['missions'])
        p['records']['missions']['records'][0]['status'] = 'completed'
        p['progression_updates'] = [dict(op='mission',id='lift')]
        return p

    def exchange(self, op='favor', **args):
        p = proposal(load(self.root),'desk','The clerk nods.')
        p['faction_exchange'] = dict(op=op,faction='WAYF',**args)
        return p

    def test_legacy_accord_issue(self):
        from progression import equipment
        from factions import settle, STOCK
        for suffix in ['riot vest','cadet baton']:
            old, new = 'Concord '+suffix, 'Accord '+suffix
            self.assertNotIn(old, STOCK)
            self.assertIn(new, STOCK)
            self.assertEqual(equipment(self.r['progression'], old), equipment(self.r['progression'], new))
            self.assertIsNotNone(equipment(self.r['progression'], old))
            account = {'AEGI':dict(rep=30,ip=20)}
            receipt = dict(kind='favor', faction='AEGI', item=old)
            self.assertEqual(settle(copy.deepcopy(account),receipt),
                             settle(copy.deepcopy(account),dict(receipt,item=new)))
            self.assertEqual(receipt['item'], old)
            self.r['context_pack']['faction_offices'] = ['AEGI']
            self.r['factions']['balances'] = account
            self.assertIn(new,[o['item'] for o in desk_view(self.r)['desks'][0]['offers']])
            self.r['inventory']['items'].append(old)
            self.assertNotIn(new,[o['item'] for o in desk_view(self.r)['desks'][0]['offers']])

    def test_seed_and_repeat(self):
        self.r.pop('factions')
        self.r['character']['faction_standing'] = {'REPU':16}
        saved, changes = migrate(envelope(self.r,0,{}))
        self.assertTrue(changes)
        self.assertEqual(migrate(saved), (saved,[]))
        self.assertEqual(saved['records']['factions']['balances'],{'REPU':dict(rep=16,ip=0)})
        self.assertEqual(saved['records']['character']['credits'],140)

    def test_carry_preview_replay_and_native(self):
        before = files(self.root)
        p = self.plan()
        preview = commit(self.root,p,preview=True)
        self.assertEqual(files(self.root),before)
        self.assertEqual(preview,commit(self.root,p))
        self.assertEqual(preview,commit(self.root,p))
        r = preview['records']
        self.assertEqual(r['character']['credits'],2140)
        self.assertEqual(r['factions']['balances'],{'WAYF':dict(rep=10,ip=20),'MERG':dict(rep=-2,ip=0)})
        self.assertEqual(r['progression']['xp_history'][0]['xp'],1500)
        self.assertEqual(json.loads((self.root/'factions.json').read_text()),r['factions'])
        native = json.loads(subprocess.check_output(['dart','tools/campaign_check.dart',str(self.root)]))
        self.assertEqual(native['sha256'],preview['sha256'])

    def test_terms_and_privacy(self):
        for key, val in [('fee',3000),('sponsor','SITH'),('opponent','WAYF')]:
            p = self.plan()
            p['records']['missions']['records'][0]['faction_contract'][key] = val
            with self.assertRaises(ValueError): commit(self.root,p)
        p = self.plan()
        p['records']['missions']['records'][0]['hidden'] = True
        with self.assertRaises(ValueError): commit(self.root,p)
        p = self.plan()
        p['records']['character'] = dict(self.r['character'],credits=9999)
        with self.assertRaises(ValueError): commit(self.root,p)
        p = self.plan()
        p.pop('progression_updates')
        with self.assertRaises(ValueError): commit(self.root,p)
        self.assertEqual(load(self.root)['revision'],0)

    def test_gate(self):
        gate = dict(id='breach',active=True,current_room=3,rooms_total=3,rank='A',faction_contract=self.terms)
        self.r['context_pack']['gate'] = self.r['gate_run'] = gate
        self.stage()
        p = proposal(load(self.root),'seal','A flash.')
        p['records']['gate_run'] = p['records']['context_pack']['gate'] = dict(gate,status='cleared',active=False)
        p['progression_updates'] = [dict(op='gate')]
        self.assertEqual(commit(self.root,p)['records']['factions']['balances']['WAYF'],dict(rep=4,ip=8))

    def test_betrayal(self):
        p = self.plan()
        p.pop('progression_updates')
        p['records']['missions']['records'][0]['status'] = 'betrayed'
        r = commit(self.root,p)['records']
        self.assertEqual(r['character']['credits'],140)
        self.assertEqual(r['factions']['balances']['WAYF']['rep'],-30)
        self.assertEqual(r['factions']['balances']['MERG']['rep'],3)

    def test_buy_and_influence(self):
        current = commit(self.root,self.plan())
        quotes = desk_view(current['records'])
        self.assertEqual(quotes['desks'][0]['offers'][1]['credits'],300)
        r = commit(self.root,self.exchange(item='Secure communicator'))['records']
        self.assertEqual(r['character']['credits'],1840)
        self.assertEqual(r['factions']['balances']['WAYF']['ip'],0)
        self.assertIn('Secure communicator',r['inventory']['items'])
        self.assertNotIn('social',effects(r['progression'],r['inventory']))
        p = self.exchange('audience')
        p['action_id'] = p['records']['history']['events'][-1]['action_id'] = 'again'
        with self.assertRaises(ValueError): commit(self.root,p)

    def test_reject_missing_desk_and_overspend(self):
        self.r['character']['faction_standing'] = {'WAYF':40}
        self.r['factions'] = seed(self.r)
        self.stage()
        for op in ['buy','favor']:
            with self.assertRaises(ValueError):
                commit(self.root,self.exchange(op,item='Secure communicator'))
        self.r['context_pack']['faction_offices'] = []
        self.stage()
        commit(self.root,self.plan())
        with self.assertRaises(ValueError): commit(self.root,self.exchange('audience'))

    def test_signatures_and_price(self):
        self.assertEqual(set(NAMES),set(SIGNATURES))
        self.assertEqual(len(NAMES),24)
        names = json.loads(subprocess.check_output(['dart','tools/preview/political_index.dart']))
        self.assertEqual(NAMES,names)
        self.r['character']['faction_standing'] = {'WAYF':30}
        self.r['factions'] = seed(self.r)
        self.stage()
        r = commit(self.root,self.plan())['records']
        self.assertEqual(r['character']['credits'],2540)
        with self.assertRaises(ValueError): commit(self.root,self.exchange('buy',item='Meditation band'))
        s = commit(self.root,self.exchange('buy',item='Routefinder mantle'))
        self.assertEqual(s['records']['character']['credits'],940)
        p = dict(action_id='dress',expected_revision=2,management=[dict(op='equip',slot='back',item='Routefinder mantle')])
        r = commit(self.root,p)['records']
        self.assertEqual(effects(r['progression'],r['inventory'])['social'],7)
        self.assertEqual(r['clock_state']['turn'],2)

    def test_audience_and_tampering(self):
        commit(self.root,self.plan())
        r = commit(self.root,self.exchange('audience'))['records']
        self.assertEqual(r['missions']['records'][-1]['status'],'active')
        self.assertEqual(r['factions']['balances']['WAYF']['ip'],10)
        for attack in ('balance','payout','replay'):
            ledger = copy.deepcopy(r['factions'])
            if attack=='balance': ledger['balances']['WAYF']['ip'] += 1
            if attack=='payout': ledger['receipts'][0]['result']['credits'] += 99
            if attack=='replay': ledger['receipts'].append(ledger['receipts'][0])
            with self.assertRaises(ValueError): validate(ledger,r['character'])

    def test_branches_and_tiers(self):
        for route in ROUTES:
            data = branch(self.root.parent/route[0],route)
            self.assertEqual(len(data['moves']),6)
            self.assertEqual(data['credits'],450+route[2])
        self.assertEqual(tier(80),('Master',30))
        self.assertEqual(tier(-10),('Rival',-10))

