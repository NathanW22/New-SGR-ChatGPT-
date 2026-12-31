"""Regression cases for PR 1 against the existing faction equipment."""
import json
import tempfile
import unittest
from pathlib import Path

from campaign_save import atomic, commit, envelope, load
from demo_campaign import create
from loadout import model
from progression import GEAR, REGISTRY, SLOTS, compatible, effects, equipment, two_handed
from faction_gear import SIGNATURES


class RegistryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)/'test'
        create(self.root)
        r = load(self.root)['records']
        r['inventory']['items'] += ['Surplus Scout Rifle', 'Grapple Launcher', 'Beskar Dagger']
        atomic(self.root/'campaign_state.json', envelope(r, 0, {}))

    def wear(self, slot, name):
        rev = load(self.root)['revision']
        return commit(self.root,dict(action_id=f'wear-{rev}',expected_revision=rev,
                      management=[dict(op='equip',slot=slot,item=name)]))['records']

    def test_registry_and_legacy(self):
        self.assertEqual(len(REGISTRY),396)
        self.assertFalse(set(GEAR) & set(REGISTRY))
        self.assertEqual(len(SIGNATURES),24)
        for name, rule in GEAR.items():
            self.assertEqual(equipment({'gear':{}},name),rule)
        for name, entry in REGISTRY.items():
            slot,effect,bonus = equipment({'gear':{}},name)
            self.assertTrue(any(compatible(s,slot) for s in SLOTS))
            self.assertIn(effect,('force','social','engineering','duel','blaster','saber','aim','armor'))
            self.assertTrue(0 < bonus <= 15)
            if entry.get('off_eligible'):
                self.assertTrue(compatible('main',slot) and compatible('off',slot))
                self.assertFalse(two_handed(name))
            if two_handed(name):
                self.assertEqual(slot,'main')

    def test_pool_integrity(self):
        tables = json.loads((Path(__file__).resolve().parents[1]/'assets/gate_loot_pools.json').read_text())
        pools,meta = tables['pools'],tables['meta']
        self.assertEqual(set(pools),{'E','D','C','B','A','S','EX'})
        total = 0
        for rank, roles in pools.items():
            self.assertEqual(set(roles),{'Anchor','Hunter','Control','Elite','Guardian'})
            for pool in roles.values():
                self.assertTrue(pool)
                total += len(pool)
                for option in pool:
                    self.assertGreater(option['weight'],0)
                    item = REGISTRY[option['name']]
                    self.assertFalse(item['named'])
                    self.assertIn(item['tier'],meta['tier_bands'][rank])
        self.assertEqual(total,1429)
        placements={(rank,role):opt['weight'] for rank,roles in pools.items()
                    for role,items in roles.items() for opt in items if opt['name']=='Echani Duelist Silks'}
        self.assertEqual(placements,{('B','Elite'):30,('A','Elite'):15,('S','Elite'):6,('EX','Elite'):6})

    def test_both_hands(self):
        self.wear('off','Grapple Launcher')
        prior = load(self.root)
        with self.assertRaises(ValueError):
            self.wear('main','Surplus Scout Rifle')
        self.assertEqual(load(self.root),prior)
        r = self.wear('main','Beskar Dagger')
        self.assertEqual(effects(r['progression'],r['inventory'])['duel'],2)
        self.assertIn('blaster',effects(r['progression'],r['inventory']))
        self.assertEqual(r['clock_state']['turn'],0)

    def test_sniper_and_planner(self):
        r = self.wear('main','Surplus Scout Rifle')
        self.assertTrue(model(self.root)['allowed']['Surplus Scout Rifle']['two_handed'])
        modifiers = effects(r['progression'],r['inventory'])
        self.assertEqual(modifiers['aim'],2)
        self.assertEqual(modifiers['blaster'],0)
        with self.assertRaises(ValueError):
            self.wear('off','Beskar Dagger')

