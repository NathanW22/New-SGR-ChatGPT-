import copy
import json
import unittest
from pathlib import Path

import gear_browser_export

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = ROOT / 'test/fixtures'


def load(name):
    return json.loads((FIXTURES / name).read_text(encoding='utf-8'))


class GearBrowserExportTests(unittest.TestCase):
    """A-024: the gear generator beside the NPC/Gate generator.

    Pin-agnostic: counts, revision and sha256 are read from the stamp,
    so a re-pin plus regeneration keeps this suite green unchanged.
    """

    def setUp(self):
        self.fixture = load('gear_browser.v1.json')
        self.stamp = load('sheet_export.stamp.json')
        self.sheets = gear_browser_export.load_sheets()

    def test_meta_and_counts_match_stamp(self):
        meta = self.fixture['meta']
        self.assertEqual(self.fixture['schema'], 'gear.browser.v1')
        self.assertEqual(meta['generator'],
                         'tools/gear_browser_export.py')
        self.assertEqual(meta['generator_version'], 1)
        self.assertEqual(meta['status'], 'fixture')
        self.assertEqual(meta['input']['revision'],
                         self.stamp['revision'])
        self.assertEqual(meta['input']['sha256'], self.stamp['sha256'])
        self.assertEqual(meta['input']['sheets'], self.stamp['sheets'])
        self.assertEqual(self.fixture['counts']['sheets'],
                         self.stamp['sheets'])
        self.assertEqual(self.fixture['counts']['total_rows'],
                         sum(self.stamp['sheets'].values()))

    def test_dataset_is_verbatim_and_ids_unique(self):
        self.assertEqual(self.fixture['sheets'], self.sheets)
        for sheet, rows in self.fixture['sheets'].items():
            ids = [gear_browser_export.row_id(sheet, row)
                   for row in rows]
            self.assertEqual(len(ids), len(set(ids)), sheet)
            self.assertEqual(len(rows), self.stamp['sheets'][sheet])

    def test_check_reports_no_drift(self):
        self.assertEqual(gear_browser_export.main(['--check']), 0)
        rebuilt = gear_browser_export.build(self.sheets, self.stamp)
        self.assertEqual(
            gear_browser_export.render(rebuilt),
            (FIXTURES / 'gear_browser.v1.json').read_text(
                encoding='utf-8'))

    def test_named_and_crafting_excluded_from_pools(self):
        pools = self.fixture['loot_roll']['pools']
        named = {(sheet, gear_browser_export.row_id(sheet, row))
                 for sheet, rows in self.sheets.items()
                 for row in rows
                 if gear_browser_export.is_named(row)
                 and gear_browser_export.is_loot_sheet(sheet)}
        self.assertEqual(self.fixture['counts']['named_excluded'],
                         len(named))
        pooled = {(e['sheet'], e['id']) for e in pools['default']}
        self.assertEqual(pooled & named, set())
        self.assertFalse(any('crafting' in sheet.lower()
                             for sheet, _id in pooled))
        for tier, entries in pools['by_tier'].items():
            for entry in entries:
                row = next(r for r in self.sheets[entry['sheet']]
                           if gear_browser_export.row_id(
                               entry['sheet'], r) == entry['id'])
                self.assertEqual(
                    gear_browser_export.row_tier(row), tier)
                self.assertFalse(gear_browser_export.is_named(row))
        self.assertEqual(
            sum(len(entries) for entries in pools['by_tier'].values()),
            len(pools['default']))
        self.assertEqual(
            sum(len(entries)
                for entries in pools['by_sheet'].values()),
            len(pools['default']))

    def test_roll_is_seeded_and_reproducible(self):
        first = gear_browser_export.roll(
            self.fixture, 'a024-example', tier='C', count=3)
        second = gear_browser_export.roll(
            copy.deepcopy(self.fixture), 'a024-example', tier='C',
            count=3)
        self.assertEqual(first, second)
        self.assertEqual(first['pool_size'],
                         self.fixture['counts']['pools']
                         ['by_tier']['C'])
        for draw in first['draws']:
            self.assertEqual(draw['tier'], 'C')
            self.assertFalse(
                gear_browser_export.is_named(draw['row']))
        by_sheet = gear_browser_export.roll(
            self.fixture, 'a024-example', pool='weapons')
        self.assertEqual(by_sheet['pool'], 'SGR_Weapons')
        self.assertEqual(by_sheet['draws'][0]['sheet'], 'SGR_Weapons')
        with self.assertRaises(ValueError):
            gear_browser_export.roll(self.fixture, 'seed', tier='Z')
        with self.assertRaises(ValueError):
            gear_browser_export.roll(self.fixture, 'seed',
                                     pool='no-such-sheet')

    def test_options_lists_sheets_tiers_and_pools(self):
        options = gear_browser_export.options(self.fixture)
        self.assertEqual(options['sheets'], self.stamp['sheets'])
        self.assertEqual(options['tiers'],
                         ['E', 'D', 'C', 'B', 'A', 'S'])
        self.assertEqual(options['pools']['default'],
                         self.fixture['counts']['loot_eligible'])



    def test_search_and_protected_reference_rows(self):
        for pool in ('abilities', 'sith_artifacts', 'crafting'):
            result = gear_browser_export.search(self.fixture, '', pool, count=1)
            self.assertFalse(result['results'][0]['rollEligible'])
            with self.assertRaises(ValueError):
                gear_browser_export.roll(self.fixture, 'seed', pool)
        self.assertEqual(gear_browser_export.search(
            self.fixture, 'wPn-2019', 'weapons')['results'][0]['id'], 'WPN-2019')
        for count in (0, -1, 51):
            with self.assertRaises(ValueError):
                gear_browser_export.roll(self.fixture, 'seed', count=count)

    def test_preview_never_regenerates_or_accepts_misspelled_arguments(self):
        from unittest.mock import patch
        from contextlib import redirect_stderr, redirect_stdout
        import io
        with patch.object(Path, 'write_text', side_effect=AssertionError), \
                redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(gear_browser_export.main(['--preview']), 0)
            for args in (['--rol', 'x'], ['--tier', 'E'], ['--roll', 'x', '--count', '51']):
                with self.assertRaises(SystemExit) as error:
                    gear_browser_export.main(['--preview', *args])
                self.assertEqual(error.exception.code, 2)

    def test_protected_future_identity_not_disclosed(self):
        self.assertEqual(gear_browser_export.search(
            self.fixture, "WPN-1019")["matches"], 0)
        self.assertEqual(gear_browser_export.search(
            self.fixture, "Vader")["matches"], 0)

if __name__ == '__main__':
    unittest.main()
