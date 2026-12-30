import copy
import json
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path
from appearance import attach, request, resolve, public
from campaign_save import atomic, load, commit, read
from campaign_handoff import resume, export
from demo_campaign import create
from package_release import build, ROOT
from update_game import files, update
from ui_edit import run


class HandoffTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.root = self.base/'gamesave'
        create(self.root)
        self.snap = load(self.root)

    def proposal(self):
        changes = {k:copy.deepcopy(self.snap['records'][k]) for k in ('clock_state','context_pack','history')}
        for k in ('clock_state','context_pack'):
            changes[k]['turn'] += 1
        changes['history']['events'].append({'action_id':'test','event':'Three more knocks.'})
        return {'action_id':'test','expected_revision':self.snap['revision'],'records':changes}

    def test_menu_and_portrait_are_read_only(self):
        before = files(self.root)
        self.assertEqual(len(resume(self.root)['choices']),6)
        self.assertEqual(request(self.root,'pilot')['status'],'pending')
        self.assertEqual(files(self.root),before)

    def test_migrates_projections_and_existing_facts(self):
        source = self.base/'update.zip'
        build(source)
        (self.root/'clock_state.json').unlink()
        (self.root/'appearance.json').write_text('bad')
        result = update(source,self.root)
        self.assertTrue(result['fixes'])
        from backfill import verify_preserved
        migrated = load(self.root)
        verify_preserved(self.snap['records'], migrated['records'])
        self.assertEqual(migrated['actions'], self.snap['actions'])
        self.assertEqual(migrated['records']['npcs']['records'][0]['dossier']['Identity'], {'name':'Rin','age':37})
        self.assertEqual(read(self.root/'appearance.json'),self.snap['records']['appearance'])
        self.assertEqual(read(self.root/'clock_state.json')['turn'],0)

    def test_stage_blocks_turn_until_cancel(self):
        run(self.root/'ui','stage',{'imagery.portrait_size':'large'})
        self.assertTrue(resume(self.root)['edit_pending'])
        with self.assertRaises(ValueError):
            commit(self.root,self.proposal())
        self.assertEqual(load(self.root),self.snap)
        run(self.root/'ui','cancel')
        proposal=self.proposal()
        a=commit(self.root,proposal)
        self.assertEqual(commit(self.root,proposal),a)
        self.assertEqual(resume(self.root)['prose'],'Three more knocks.')

    def test_artwork_for_older_appearance_is_rejected(self):
        old=request(self.root,'pilot')['appearance']['fingerprint']
        proposal=self.proposal()
        proposal['appearance_updates']={'pilot':{'visual':{'condition':'Exhausted'}}}
        commit(self.root,proposal)
        with self.assertRaisesRegex(ValueError,'pending'):
            attach(self.root,'pilot',self.base/'not-opened.png',old)

    def test_unseen_changes_and_unseen_new_subject(self):
        r=self.snap['records']
        r['npcs']['records'].append({'id':'hidden','hidden':True})
        state=resolve(r,r['appearance'],'x')
        self.assertIsNone(public(state,'hidden')['appearance'])
        previous=public(state,'dispatcher')
        for turn,age in [(1,38),(2,37)]:
            r['clock_state']['turn']=turn
            r['npcs']['records'][0]['age']=age
            state=resolve(r,state,str(turn))
        self.assertEqual(public(state,'dispatcher'),previous)

    def test_export_native_reopen_and_private_exclusions(self):
        (self.root/'unrelated.txt').write_text('Excluded')
        proposal=self.proposal()
        proposal['records']['history']['events'][-1]['extra']={'🛸':1e-6,'Å':1.0,'\ue000':1e16}
        commit(self.root,proposal)
        before=files(self.root)
        archive=self.base/'saved.zip'
        export(self.root,archive)
        self.assertEqual(before,files(self.root))
        with zipfile.ZipFile(archive) as z:
            self.assertNotIn('gamesave/unrelated.txt',z.namelist())
            z.extractall(self.base/'import')
        restored=self.base/'import/gamesave'
        self.assertEqual(resume(restored),resume(self.root))
        result=json.loads(subprocess.check_output(['dart','tools/campaign_check.dart',str(restored)],cwd=ROOT))
        self.assertEqual(result['sha256'],load(self.root)['sha256'])
        self.assertEqual(result['scene']['prose'],'Three more knocks.')
        with self.assertRaises(ValueError):
            export(self.root,archive)

if __name__=='__main__':
    unittest.main()
