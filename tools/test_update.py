import json
import sqlite3
import shutil
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from update_game import update, rollback, files, read, write, CORE, RESUME, VERSION
from package_release import build, bump, ROOT


class UpdateTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Freeze one release for the suite. Each test mutates an independent copy.
        temp=tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.baseline=Path(temp.name)/'baseline.zip'
        build(cls.baseline)

    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.save=self.root/"campaign"
        self.save.mkdir()
        self.package=self.root/"release.zip"
        shutil.copyfile(self.baseline,self.package)
        (self.save/"story.txt").write_text("Do not disturb.")
    def folder(self):
        write(self.save/"clock_state.json",{"day":112,"turn":719})
        write(self.save/"context_pack.json",{"day":112,"turn":719,"loc":"Far ledge"})
        (self.save/"clock.csv").write_text("turn,day\n717,112\n")
        write(self.save/"gate_run.json",{"id":"C500_B","active":True,"current_room":3,"rooms_total":5})
    def sql(self):
        db=sqlite3.connect(self.save/"universe.sqlite")
        db.executescript("""
          PRAGMA user_version=1;
          CREATE TABLE world(id INTEGER PRIMARY KEY,day INTEGER,turn INTEGER,active TEXT,order66 INTEGER);
          INSERT INTO world VALUES (1,16,84,'pc',0);
          CREATE TABLE characters(id TEXT PRIMARY KEY,alive INTEGER,profile TEXT);
          INSERT INTO characters VALUES ('pc',1,'{"credits":0,"inventory":[]}');
          CREATE TABLE events(id INTEGER PRIMARY KEY,kind TEXT,payload TEXT,day INTEGER,turn INTEGER,action_id TEXT UNIQUE);
        """)
        db.execute("INSERT INTO events VALUES(1,'scene',?,16,84,'story')",
                   (json.dumps({"character":"pc","scene":{"locationId":"LOC005","objective":"Wait","choices":list("abcdef")}}),))
        db.commit()
        return db
    def apply(self):
        return update(self.package,self.save)
    def test_versions(self):
        self.assertEqual([bump('1.0.0',k) for k in ('small','feature','major')],['1.0.1','1.1.0','2.0.0'])
        self.assertEqual(bump('1.7.9','major'),'2.0.0')
    def test_preview_update_repeat_rollback(self):
        self.folder()
        before=files(self.save)
        self.assertTrue(update(self.package,self.save,True)["fixes"])
        self.assertEqual(before,files(self.save))
        result=self.apply()
        self.assertEqual(result["version"],VERSION)
        self.assertEqual(result["checkpoint"]["openGates"][0]["room"],3)
        self.assertEqual(len(files(self.save/CORE)),result["files"])
        self.assertEqual(self.apply()["status"],"already current")
        (self.save/"later.txt").write_text("New story")
        saved=rollback(self.save)
        self.assertEqual(files(self.save),before)
        self.assertTrue((self.root/saved["laterCopy"]/"later.txt").exists())
    def test_conflict_and_pending_writes(self):
        self.folder()
        for filename,value in [("pending_save_flush.json",[1]),("context_pack.json",{"turn":718,"day":112})]:
            write(self.save/filename,value)
            before=files(self.save)
            with self.assertRaises(ValueError):self.apply()
            self.assertEqual(before,files(self.save))
            (self.save/filename).unlink()
    def test_bad_archive(self):
        self.folder()
        with zipfile.ZipFile(self.package,"a") as z:z.writestr("unlisted.txt","damaged")
        before=files(self.save)
        with self.assertRaises(ValueError):self.apply()
        self.assertEqual(before,files(self.save))
    def test_failed_switch(self):
        self.folder()
        before=files(self.save)
        original=Path.rename
        def rename(p,target):
            if p.parent.name.startswith(".sgr-stage-"):raise OSError("Simulated disk failure")
            return original(p,target)
        with patch.object(Path,"rename",rename),self.assertRaises(OSError):self.apply()
        self.assertEqual(before,files(self.save))
    def test_old_sqlite(self):
        db=self.sql()
        db.close()
        result=self.apply()
        self.assertEqual(result["checkpoint"]["turn"],84)
        db=sqlite3.connect(self.save/"universe.sqlite")
        self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0],3)
        self.assertEqual(db.execute("SELECT count(*) FROM events").fetchone()[0],1)
        self.assertEqual(json.loads(db.execute("SELECT profile FROM characters").fetchone()[0])["inventory"],[])
        db.close()
    def test_gate_repair_and_replay(self):
        db=self.sql()
        db.executescript("""
          CREATE TABLE generated_gates(id TEXT PRIMARY KEY,location_id TEXT NOT NULL,profile TEXT NOT NULL);
          CREATE TABLE dispatch(id INTEGER PRIMARY KEY,data TEXT NOT NULL);
          INSERT INTO dispatch VALUES(1,'{"version":1,"events":["go:5","start","solo"]}');
        """)
        gate=json.loads(subprocess.check_output(["dart","tools/generate.dart","--engine"],cwd=ROOT,
                           input=(ROOT/"examples/dathomir.json").read_bytes()))["gate"]
        gate["status"]="inside"
        enemy=gate["rooms"][0]["inhabitants"][0]
        enemy["state"]["hp"]=1
        enemy["dossier"]["Inventory"]=[]
        del enemy["dossier"]["Encounter"]["abilities"]
        db.execute("INSERT INTO generated_gates VALUES(?,?,?)",(gate["id"],gate["locationId"],json.dumps(gate)))
        db.commit()
        db.close()
        result=self.apply()
        self.assertEqual(result["checkpoint"]["dispatch"]["page"],"inside")
        db=sqlite3.connect(self.save/"universe.sqlite")
        restored=json.loads(db.execute("SELECT profile FROM generated_gates").fetchone()[0])
        db.close()
        npc=restored["rooms"][0]["inhabitants"][0]
        self.assertEqual(npc["state"]["hp"],1)
        self.assertEqual(npc["dossier"]["Inventory"],[])
        self.assertTrue(npc["dossier"]["Encounter"]["abilities"])
    def test_downgrade_blocked(self):
        self.folder()
        self.apply()
        stamp=read(self.save/RESUME)
        stamp["version"]="99.0.0"
        write(self.save/RESUME,stamp)
        with self.assertRaises(ValueError):self.apply()


if __name__=="__main__":
    unittest.main()

