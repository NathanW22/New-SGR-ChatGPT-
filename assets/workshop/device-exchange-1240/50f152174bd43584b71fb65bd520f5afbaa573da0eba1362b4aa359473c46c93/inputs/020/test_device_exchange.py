from pathlib import Path
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from campaign_save import load
from cross_reference import check_client_fixture
from demo_campaign import create
from device_exchange import exchange, host
from ui_edit import run

ROOT = Path(__file__).resolve().parents[1]


class DeviceExchangeTests(unittest.TestCase):
    def setUp(self):
        sandbox = tempfile.TemporaryDirectory()
        self.addCleanup(sandbox.cleanup)
        self.base = Path(sandbox.name)
        self.save = self.base/'demo'
        create(self.save)
        self.original = load(self.save)

    def test_cases(self):
        subprocess.run([sys.executable, 'skills/exchange_cases_124.py','--verify'],cwd=ROOT,check=True)
        table = json.loads((ROOT/'test/fixtures/device_exchange.v1.json').read_bytes())
        check_client_fixture(ROOT, 'device_exchange', table)
        for key, value in dict(id='DX002', direction='out', scenario='stale',
                               result='hold', personal='not permitted').items():
            broken = copy.deepcopy(table)
            broken['rows'][0][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                check_client_fixture(ROOT, 'device_exchange', broken)

    def test_exchange_is_reversible_and_read_only(self):
        source, result = self.base/'copy.sgrsave', self.base/'game.zip'
        (self.save/'provider.env').write_text('CREDENTIAL_SENTINEL')
        exchange(self.save,'send',source)
        self.assertNotIn(b'CREDENTIAL_SENTINEL', source.read_bytes())
        with self.assertRaises(ValueError):
            exchange(self.save,'send',source)
        self.assertEqual(exchange(self.save,'receive',source,result)['status'],'unchanged')
        self.assertFalse(result.exists())
        phone = self.base/'phone'
        phone.mkdir()
        host('compare',self.save,source,phone)
        for i in range(2):
            subprocess.run(['dart',str(ROOT/'test/fixtures/linked_turn.dart'),str(phone)],check=True)
        output = self.base/'return.sgrsave'
        exchange(phone,'send',output)
        self.assertEqual(exchange(self.save,'compare',output)['status'],'accept')
        self.assertEqual(exchange(phone,'compare',source)['status'],'hold')
        with patch('portable.package', side_effect=OSError('Interrupted')), self.assertRaises(OSError):
            exchange(self.save,'receive',output,result)
        self.assertFalse(result.exists())
        self.assertEqual(load(self.save),self.original)
        self.assertEqual(load(phone)['revision'],2)

    def test_truncation_lock_and_pending_layout(self):
        transfer = self.base/'incoming.sgrsave'
        exchange(self.save,'send',transfer)
        transfer.write_bytes(transfer.read_bytes()[:-1])
        with self.assertRaises(ValueError):
            exchange(self.save,'compare',transfer)
        lock = self.save/'.campaign-write.lock'
        lock.mkdir()
        output = self.base/'new.sgrsave'
        with self.assertRaises(ValueError):
            exchange(self.save,'send',output)
        lock.rmdir()
        run(self.save/'ui','stage',{'imagery.portrait_size':'large'})
        with self.assertRaises(ValueError):
            exchange(self.save,'send',output)
        self.assertFalse(output.exists())
        self.assertEqual(load(self.save),self.original)
