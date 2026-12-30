"""The Coronet desk requires an actual berth and replays the original receipt."""
import copy
import json
from pathlib import Path
import tempfile
import unittest

from campaign_save import atomic, commit, envelope, load
from corellia import guide, JOBS, KIT, source
from factions import seed, validate
from flight_deck import setup, submit
from ninth_berth import proposal
from progression import equipment

ROOT = Path(__file__).resolve().parents[1]


class CoronetTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)/'demo'
        self.r = setup(self.root, False)['records']
        self.r['context_pack']['flight_board']['routes']['Corellia'] = 'region'
        self.r['character']['faction_standing'] = {'CORP': 5}
        self.r['factions'] = seed(self.r)
        atomic(self.root/'campaign_state.json', envelope(self.r, 0, {}))

    def test_stamps_and_visibility(self):
        self.assertEqual((ROOT/'lib/core/corellia.dart').read_text(), source())
        rows = json.loads((ROOT/'assets/seed.json').read_bytes())['npcs']
        self.assertEqual({r['name'] for r in rows if r['loc_id']=='LOC034'},
                         {v[1] for v in JOBS.values()})
        before = copy.deepcopy(self.r)
        public = guide(self.r)
        self.assertEqual(len(public['leads']), 6)
        self.assertNotIn('host_only', public)
        self.assertNotIn('desks', public)
        self.assertEqual(guide(self.r, True)['host_only']['scenes'], JOBS)
        self.assertEqual(before, self.r)

    def test_dock_and_requisition(self):
        r = submit(self.root,dict(op='depart',to='Corellia',lane='standard'))['records']
        if r['flight']['ship']['pending']:
            self.assertFalse(guide(r)['present'])
            self.assertNotIn('faction_offices', r['context_pack'])
            r = submit(self.root,dict(op='respond',choice='wait'))['records']
        desks = guide(r)['desks']
        self.assertEqual({d['id'] for d in desks}, {'VAGA','CORP'})
        for name, (desk, slot, effect, bonus, price, _) in KIT.items():
            self.assertEqual(equipment(r['progression'], name), (slot, effect, bonus))
            self.assertEqual([d['id'] for d in desks if any(o['item']==name for o in d['offers'])], [desk])
            p = proposal(load(self.root),'purchase','The clerk initials the slip.')
            p['faction_exchange'] = dict(op='buy',faction=desk,item=name)
            preview = commit(self.root,p,preview=True)['records']
            self.assertEqual(r['character']['credits'] - preview['character']['credits'], price)
            self.assertIn(name, preview['inventory']['items'])
        final = commit(self.root,p)
        self.assertEqual(commit(self.root,p),final)
        ledger = final['records']['factions']
        ledger['receipts'][-1]['source']['port'] = 'Elsewhere'
        with self.assertRaises(ValueError):
            validate(ledger, r['character'])

    def test_wrong_port_and_desk(self):
        for place, desk in [('Corellia','CORP'),('In transit · Corellia','VAGA'),('Jakku','VAGA')]:
            self.r['context_pack'].update(loc=place, faction_offices=[desk])
            atomic(self.root/'campaign_state.json',envelope(self.r,0,{}))
            p = proposal(load(self.root),'purchase','The clerk initials the slip.')
            p['faction_exchange'] = dict(op='buy', faction=desk,item='Nine Pylons visor')
            with self.assertRaises(ValueError):
                commit(self.root,p)
