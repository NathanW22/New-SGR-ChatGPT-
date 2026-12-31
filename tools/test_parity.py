"""Run the same decision and observation contracts at both folder boundaries."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile,BadZipFile

import ambitions
import flight
from campaign_save import atomic,commit,envelope,load,project,SNAPSHOT
from campaign_handoff import resume,views,export,restore
from demo_campaign import create
from ninth_berth import proposal
from local_host import command

FIX=Path(__file__).resolve().parents[1]/'test/fixtures'


class Transfers(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base=Path(tmp.name)
        self.save=self.base/'source'
        create(self.save)

    def test_exchange(self):
        cases=json.loads((FIX/'transfer_parity.json').read_bytes())['rows']
        data=load(self.save)['records']
        data['missions']['records'].extend([
            dict(id='internal_reference',status='active',recording_secured=True,
                 briefcase_secured=False,departure_window_seconds_estimate=75),
            dict(id='meeting',status='active',location='Old docks',meeting='Day 3 08:00',outstanding_payment=80),
            dict(id='report',status='active',findings=['A boarded window',dict(private=True,name='secret_window')])])
        data['inventory']['assets']=['Courier ship']
        data['flight']=flight.seed(data)
        data['flight']['ship']['upgrades']['tank']=1
        for case in cases:
            for marker in case['forbidden']:
                data['history']['events'].append(dict(event=marker,hidden=True))
                data['missions']['records'].append(dict(id=marker,title=marker,visibility='private'))
                data['world_sim']['reports'].append(dict(id=marker,message=marker,minute=1,private=True))
                data['intelligence'].setdefault('private',[]).append(marker)
                data['flight']['ship'].setdefault('private',[]).append(marker)
        initial=envelope(data,0,{})
        atomic(self.save/SNAPSHOT,initial)
        project(self.save,initial)
        for direction in ('portable-to-linked','linked-to-portable'):
            source=self.base/direction
            import shutil
            shutil.copytree(self.save,source)
            if direction.startswith('linked'):
                subprocess.run(['dart',str(FIX/'linked_turn.dart'),str(source)],check=True)
            else:
                p=proposal(load(source),'signal','A knuckle taps the glass.')
                self.assertEqual(commit(source,p),commit(source,p))
            current=load(source)
            self.assertEqual(current['revision'],1)
            before=resume(source)
            self.assertEqual(len(before['choices']),6)
            self.assertTrue(before['custom_input'])
            original=views(source)
            self.assertIn('tank +1',original['views']['ship'])
            self.assertIn('knuckle',original['views']['history'])
            self.assertIn('severed',original['views']['intel'])
            self.assertIn('lifting',original['views']['missions'])
            missions=original['views']['missions']
            for token in ('Recording secured','when observed · 75 seconds','Day 3 08:00','80 cr','A boarded window'):
                self.assertIn(token,missions)
            for token in ('internal_reference','secret_window'):
                self.assertNotIn(token,missions)
            self.assertIn('Customs lift',original['views']['galaxy'])
            for case in cases:
                if case['direction']!=direction:
                    continue
                with self.subTest(row=case['id']):
                    origin=source
                    for step in range(2):
                        target=self.base/(case['id']+str(step))
                        archive=target.with_suffix('.zip')
                        export(origin,archive)
                        if case['scenario']=='interrupted':
                            torn=self.base/'broken.zip'
                            torn.write_bytes(archive.read_bytes()[:-30])
                            with self.assertRaises(BadZipFile):
                                restore(torn,target)
                            self.assertFalse(target.exists())
                        restore(archive,target)
                        if case['scenario']=='retry':
                            with self.assertRaises(FileExistsError):
                                restore(archive,target)
                        self.assertEqual(current,load(target))
                        self.assertEqual(before,resume(target))
                        self.assertEqual((source/'ui/ui_state.json').read_bytes(),
                                         (target/'ui/ui_state.json').read_bytes())
                        # Execute the linked folder reader independently of the portable wrapper.
                        native=json.loads(subprocess.check_output(command('campaign_check')+[str(target),'--views']))
                        self.assertEqual(native['views'],original['views'])
                        self.assertEqual(native['scene']['choices'],before['choices'])
                        panel=views(target,case['view'])['views']
                        self.assertEqual(list(panel),[case['view'].lower()])
                        for marker in case['forbidden']:
                            self.assertNotIn(marker,json.dumps([native,before,panel]))
                        origin=target
                    self.assertEqual(current,load(source))

    def test_unexpected_or_corrupt_entries_leave_no_campaign(self):
        archive=self.base/'good.zip'
        export(self.save,archive)
        for name in ('gamesave/../outside','gamesave/SGR-Core/run.py','gamesave/character.json'):
            with ZipFile(archive) as old,ZipFile(self.base/'bad.zip','w') as out:
                for n in old.namelist():
                    if n!=name:
                        out.writestr(n,old.read(n))
                out.writestr(name,b'{}')
            with self.assertRaises(ValueError):
                restore(self.base/'bad.zip',self.base/'dest')
            self.assertFalse((self.base/'dest').exists())
            self.assertFalse((self.base/'outside').exists())

    def test_career_sequences(self):
        for key,exercise in ambitions.EXERCISES.items():
            base=dict(aim=exercise['aim'],projects=0,contracts=0)
            row=dict(foundation=base,jobs=[],completed_projects=0)
            self.assertEqual(ambitions.agenda(row)['next'],ambitions.PATHS[base['aim']][0])
            picks=set()
            for i in range(64):
                ambitions.pin_exercise(str(i),base)
                picks.add(base.get('exercise'))
            self.assertEqual(picks,{None,key})
            base['exercise']=key
            for step,text in enumerate(exercise['steps']):
                row['completed_projects']=step
                self.assertEqual(ambitions.agenda(row)['next'],text)
            base['aim']='Unrelated goal'
            with self.assertRaises(ValueError):
                ambitions.check({},row)
