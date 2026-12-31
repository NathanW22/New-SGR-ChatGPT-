"""Release acceptance on synthetic saves and mutated in-memory content."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

import cross_reference as cr
from campaign_handoff import export
from campaign_save import commit,load
from demo_campaign import create
from narrator_flags import STORE_NAME,read_store
from ninth_berth import proposal

ROOT=Path(__file__).resolve().parents[1]


class Coordination(unittest.TestCase):
    def test_separate_local_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/'game'
            create(root)
            p=proposal(load(root),'review','Look around.')
            flag=dict(cat='other',sev='med',engine='result',expect='different',why='private marker')
            p['flags']=[{'cat':[]},flag,flag]
            preview=commit(root,p,preview=True)
            self.assertFalse((root/STORE_NAME).exists())
            saved=commit(root,p)
            self.assertEqual(preview,saved)
            self.assertNotIn('private marker',json.dumps(saved))
            del p['flags']
            self.assertEqual(commit(root,p),saved)
            rows,errors=read_store(root/STORE_NAME)
            self.assertEqual((len(rows),errors),(1,0))
            self.assertEqual(rows[0]['revision'],saved['revision'])
            out=Path(tmp)/'copy.zip'
            export(root,out)
            with ZipFile(out) as z:
                self.assertFalse(any(n.endswith(STORE_NAME) for n in z.namelist()))

    def test_mutations_fail(self):
        read=cr._read
        def mutated(root,path):
            content=read(root,path)
            if path=='assets/seed.json':
                doc=json.loads(content)
                doc['npcs'][0]['dialogue_voice']=doc['npcs'][1]['dialogue_voice']
                return json.dumps(doc)
            if path=='test/fixtures/shipped_tables.json':
                doc=json.loads(content)
                doc['meta']['counts']['intel_cases']=0
                return json.dumps(doc)
            return content
        with patch.object(cr,'_read',mutated):
            failures={x[0] for x in cr.check(ROOT).errors}
        self.assertTrue({'seed.voice','shipped_fixture.counts'}<=failures)

    def test_recipes(self):
        for script in ('roster_1161','investigation_bank_1161'):
            subprocess.run([sys.executable,'-B',f'skills/{script}.py','--verify'],cwd=ROOT,check=True)
        subprocess.run([sys.executable,'-B','tools/gear_import.py','--check'],cwd=ROOT,check=True)
