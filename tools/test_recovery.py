"""Boundary tests use disposable saves. Small in-memory releases exercise the real publisher."""
import itertools
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import update_game as updater
from backfill import migrate
from campaign_save import SNAPSHOT,atomic,commit,load,project
from campaign_handoff import export,restore,views
from continuity_trial import trial
from demo_campaign import create
from flight_deck import setup,submit
from intel import draft,view
from decision import choose,plan
from recovery import inspect,recover


class Recovery(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)

    def new(self,name):
        source=self.root/name
        create(source)
        current,_=migrate(load(source))
        atomic(source/SNAPSHOT,current)
        project(source,current)
        return source

    def test_year_across_hosts(self):
        report=trial(seed=118,count=16,days=365)
        self.assertEqual(report['projects'],16*121)
        self.assertEqual(report['exchanges'],3)

    def test_12_publisher_boundaries(self):
        faults=['missing_projection','stale_projection','writer_busy','corrupt_snapshot']
        points=['preflight','staging','before_publish']
        def inject(root,fault):
            if fault=='missing_projection':
                (root/'character.json').unlink()
            elif fault=='stale_projection':
                atomic(root/'character.json',{'credits':-1})
            elif fault=='writer_busy':
                (root/'.campaign-write.lock').mkdir()
            elif fault=='corrupt_snapshot':
                atomic(root/SNAPSHOT,dict(load(root),revision=9000))

        for i,(fault,point) in enumerate(itertools.product(faults,points),1):
            name=f'RF{i:03d}'
            with self.subTest(case=name):
                source=self.new(name)
                prior=load(source)
                if point=='preflight':
                    inject(source,fault)
                before=updater.files(source)
                rebuild=updater.rebuild
                verify=updater.verify_candidate
                fired=[]
                def stage(root,data):
                    if point=='staging' and not fired:
                        inject(root,fault)
                        fired.append(point)
                    return rebuild(root,data)
                def final(root,report):
                    if point=='before_publish' and not fired:
                        inject(root,fault)
                        fired.append(point)
                    verify(root,report)
                with patch.object(updater,'release',return_value={updater.MANIFEST:b'{}'}), \
                     patch.object(updater,'rebuild',stage),patch.object(updater,'verify_candidate',final):
                    def publish():
                        return updater.update(self.root/'release.zip',source)
                    if fault.endswith('projection') and point!='before_publish':
                        result=publish()
                        self.assertEqual(updater.files(self.root/result['backup']),before)
                        self.assertEqual(inspect(source)['status'],'healthy')
                        self.assertEqual(load(source),prior)
                        self.assertEqual(updater.files(source)['ui/ui_state.json'],before['ui/ui_state.json'])
                    else:
                        with self.assertRaises(ValueError):
                            publish()
                        self.assertEqual(updater.files(source),before)
                    self.assertEqual(fired,[] if point=='preflight' else [point])

    def test_recover_crash_on_either_side_of_rename(self):
        for phase in ('old','gap','published'):
            with self.subTest(phase=phase):
                source=self.new(phase)
                backup=source.with_name(source.name+'.before-SGR-1.18.0-abc123def4')
                candidate=self.new(phase+'-new')
                (candidate/'changed').write_text('release')
                old,new=map(updater.files,(source,candidate))
                marker=updater.begin_switch(source,backup,old,new)
                if phase!='old':
                    source.rename(backup)
                if phase=='published':
                    candidate.rename(source)
                updater.recover_switch(source,True)
                self.assertEqual(source.exists(),phase!='gap')
                self.assertTrue(marker.exists())
                updater.recover_switch(source)
                self.assertFalse(marker.exists())
                self.assertEqual(updater.files(source),new if phase=='published' else old)
                with self.assertRaises(ValueError):
                    updater.recover_switch(source)

    def test_missing_snapshot_is_not_a_legacy_folder(self):
        source=self.new('lost')
        (source/SNAPSHOT).unlink()
        before=updater.files(source)
        with self.assertRaises(ValueError):
            updater.rebuild_folder(source,[])
        self.assertEqual(updater.files(source),before)

    def test_corrupt_backup_blocks_resume(self):
        source=self.new('demo')
        backup=self.root/'demo.before-SGR-1.18.0-abc123def4'
        updater.begin_switch(source,backup,updater.files(source),{})
        source.rename(backup)
        (backup/'npcs.json').write_text('damaged')
        with self.assertRaises(ValueError):
            updater.recover_switch(source)
        self.assertFalse(source.exists())
        self.assertTrue(backup.exists())

    def test_doctor_handles_projection_loss_without_advancing(self):
        source=self.new('ship')
        (source/'missions.json').unlink()
        (source/'npcs.json').write_text('[')
        atomic(source/'gate_run.json',{'active':0})
        before=updater.files(source)
        report=inspect(source)
        self.assertEqual(report['projections'],dict(missions='missing',npcs='unreadable',gate_run='stale'))
        self.assertEqual(updater.files(source),before)
        with patch('portable.package') as save:
            save.return_value={'sha256':report['checkpoint']}
            recover(source,self.root/'verified.zip')
            save.assert_called_once_with(source,self.root/'verified.zip',expected_checkpoint=report['checkpoint'])
        for hidden in ('pending_save_flush.json','.campaign-write.lock'):
            atomic(source/hidden,[1])
            with self.assertRaises(ValueError):
                inspect(source)
            (source/hidden).unlink()
        atomic(source/SNAPSHOT,dict(load(source),revision=600))
        with self.assertRaises(ValueError):
            recover(source,self.root/'bad.zip')
        self.assertFalse((self.root/'bad.zip').exists())

    def test_interrupted_crew_payment_and_investigation(self):
        source=self.root/'ship'
        setup(source)
        trip=submit(source,dict(op='depart',to='Kamino',lane='standard'))
        self.assertTrue(trip['records']['flight']['ship']['pending'])
        exchange=self.root/'interception.zip'
        target=self.root/'new'
        export(source,exchange)
        restore(exchange,target)
        self.assertEqual(load(target),trip)
        self.assertEqual(submit(source,dict(op='respond',choice='wait')),
                         submit(target,dict(op='respond',choice='wait')))
        self.assertEqual(views(source),views(target))
        # A separate seeded inquiry checks evidence custody and locked options.
        start=self.new('inquiry')
        action=draft(load(start),'six','warrant')
        first=commit(start,action)
        slot=next(i for i,v in enumerate(plan(first)['choices'],1) if v.startswith('Sign out'))
        claim=choose(first,slot)
        claimed=commit(start,claim)
        exchange=self.root/'case.zip'
        export(start,exchange)
        copy=self.root/'case'
        restore(exchange,copy)
        self.assertEqual(commit(copy,claim),claimed)
        self.assertEqual(view(load(copy)['records'])['cases'][0]['evidence']['original']['holder'],'Player')
        self.assertEqual(plan(load(copy)),plan(claimed))
