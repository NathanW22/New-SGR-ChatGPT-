import subprocess
import sys
import copy
import json
from pathlib import Path
import unittest
from cross_reference import check_client_fixture

ROOT = Path(__file__).resolve().parents[1]


class FixtureTests(unittest.TestCase):
    def test_verified_pair(self):
        subprocess.run([sys.executable,'skills/gear_contract_123.py','--verify'], cwd=ROOT,check=True)

    def test_mutations(self):
        for name, bad in [('native_layout', dict(width=1.5, height=True, text_scale=3,
                                                 panes=2, device='x', scenario='resize')),
                          ('generator_compat', dict(class_id='CLS-99', faction='x', legacy_name='x',
                                                    scenario='conflict', result='reject'))]:
            data = json.loads((ROOT / f'test/fixtures/{name}.v1.json').read_bytes())
            check_client_fixture(ROOT, name, data)
            for key, val in dict(bad, id='wrong', hidden='no').items():
                with self.subTest(name=name, key=key), self.assertRaises(ValueError):
                    broken = copy.deepcopy(data)
                    broken['rows'][0][key] = val
                    check_client_fixture(ROOT, name, broken)
            data['rows'][1] = dict(data['rows'][0], id=data['rows'][1]['id'])
            with self.assertRaises(ValueError):
                check_client_fixture(ROOT, name, data)

