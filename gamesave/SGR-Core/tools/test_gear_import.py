import json
import unittest
from pathlib import Path

import gear_import

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = ROOT / 'test/fixtures'


def load(name):
    return json.loads((FIXTURES / name).read_text(encoding='utf-8'))


class GearImportTests(unittest.TestCase):
    def test_effect_token_normalization(self):
        cases = {
            'heal 2d6': ['heal:2d6'],
            'stamina+1': ['stamina+1'],
            'cure minor poison': ['cure:poison_minor'],
            'cure poison|disease': ['cure:poison', 'cure:disease'],
            'cure all toxins|venoms|overdose':
                ['cure:all_toxins', 'cure:venoms', 'cure:overdose'],
            'sateity 4 hrs': ['satiety:4h'],
            'repair 2d6 (droids)': ['repair:2d6:droids'],
            '3d6 explosive': ['damage:3d6:explosive'],
            '6d6 ion (droids|shields)':
                ['damage:6d6:ion', 'target:droids', 'target:shields'],
            'restore 1d6 shields': ['restore_shields:1d6'],
            'stamina+2|addiction risk|health-1d6':
                ['stamina+2', 'addiction_risk', 'health-1d6'],
        }
        for raw, want in cases.items():
            self.assertEqual(gear_import.normalize_effect(raw), want, raw)
        with self.assertRaises(ValueError):
            gear_import.normalize_effect('waves hands mysteriously')

    def test_duration_normalization(self):
        self.assertEqual(gear_import.normalize_duration('instant'),
                         ('instant', None))
        self.assertEqual(gear_import.normalize_duration('thrown'),
                         ('thrown', None))
        self.assertEqual(gear_import.normalize_duration('5 min'),
                         ('5m', 5))
        self.assertEqual(gear_import.normalize_duration('1 hr'),
                         ('1h', 60))
        self.assertEqual(gear_import.normalize_duration('48 hrs'),
                         ('48h', 2880))
        with self.assertRaises(ValueError):
            gear_import.normalize_duration('a while')

    def test_fixture_counts_and_status(self):
        consumables = load('consumables.json')
        crafting = load('crafting.json')
        materials = load('materials_loc_join.json')
        relics = load('relic_traits.json')
        for doc in (consumables, crafting, materials, relics):
            self.assertEqual(doc['meta']['status'], 'fixture')
        self.assertEqual(len(consumables['consumables']), 67)
        self.assertEqual(len(crafting['recipes']), 467)
        self.assertEqual(crafting['counts']['gear_subset'], 334)
        self.assertEqual(len(materials['materials']), 33)
        self.assertEqual(len(materials['site_materials']), 27)
        self.assertEqual(len(relics['relics']), 27)

    def test_relic_fixture_excludes_label_and_corruption(self):
        for row in load('relic_traits.json')['relics']:
            for key in row:
                self.assertNotRegex(key, r'(?i)crp|corrupt|label')

    def test_every_unnamed_item_is_pooled(self):
        # CLO-6033 Echani Duelist Silks (the only duel-effect
        # accessory) matched no pool role and was unreachable; the
        # Elite role now admits duel accessories. Guard the whole
        # class, not just that row: no unnamed generic may be
        # orphaned by a role/band rule again.
        registry = json.loads(
            (ROOT / 'assets/gear_registry.json').read_text(
                encoding='utf-8'))['gear']
        pools = json.loads(
            (ROOT / 'assets/gate_loot_pools.json').read_text(
                encoding='utf-8'))['pools']
        pooled = {entry['name'] for by_role in pools.values()
                  for entries in by_role.values() for entry in entries}
        self.assertEqual(
            sorted(name for name, row in registry.items()
                   if not row['named'] and name not in pooled), [])
        self.assertEqual(
            sorted(rank for rank, by_role in pools.items()
                   if any(e['name'] == 'Echani Duelist Silks'
                          for e in by_role['Elite'])),
            ['A', 'B', 'EX', 'S'])
        self.assertEqual(
            sorted(name for name in pooled if registry[name]['named']),
            [])

    def test_registry_provenance_and_dropped_duplicates(self):
        registry = json.loads(
            (ROOT / 'assets/gear_registry.json').read_text(
                encoding='utf-8'))
        meta = registry['meta']
        self.assertEqual(len(registry['gear']), 396)
        self.assertEqual(meta['generator'], 'tools/gear_import.py')
        self.assertEqual(
            {d['id'] for d in meta['dropped_duplicates']},
            {'WPN-2001', 'WPN-3001', 'WPN-3002'})


if __name__ == '__main__':
    unittest.main()
