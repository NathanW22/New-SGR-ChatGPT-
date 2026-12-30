import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from campaign_save import atomic, load, envelope
from demo_campaign import create
from seamless_contacts import ROOT, project, export
from update_game import files


class ContactsTest(unittest.TestCase):
    def parity(self, save):
        expected = json.loads(subprocess.check_output(
            ['dart', 'tools/contacts.dart', '--save', str(save.resolve())], cwd=ROOT))
        self.assertEqual(project(save, False), expected)
        return expected['contacts']

    def test_public_view(self):
        with tempfile.TemporaryDirectory() as d:
            save = Path(d)/'demo'
            create(save)
            self.assertEqual(self.parity(save)[0]['name'], 'Rin')
            s = load(save)
            r = s['records']
            who = r['npcs']['records'][0]
            who['public_contact'] = {'connections':['hidden','second','second','dispatcher'],
                'channel':'Cargo desk', 'facts':[{'confirmed':False,'text':'Possible lead'}]}
            r['npcs']['records'].extend([
                {'id':'second','public_name':'Tori'},
                {'id':'hidden','public_name':'PRIVATE','private':True},
                {'id':'mask','public_name':'PRIVATE','identity_known':False,
                 'public_contact':{'alias':'Masked visitor'}}])
            r['history']['events'].extend([
                {'contact_id':'dispatcher','event':'PRIVATE','known':False},
                {'contact_id':'mask','event':'PRIVATE'},
                {'participants':['dispatcher'],'event':'The lift rang twice','source':'Intercom'},
                {'contact_ids':['dispatcher'],'event':'A rumor','confirmed':False}])
            atomic(save/'campaign_state.json', envelope(r,s['revision'],s['actions']))
            before = files(save)
            cards = self.parity(save)
            self.assertEqual(cards[0]['connections'],[1])
            self.assertEqual(cards[0]['history'][0]['source'],'Intercom')
            self.assertEqual(len(cards[0]['leads']),2)
            self.assertNotIn('PRIVATE',json.dumps(cards))
            self.assertEqual(before,files(save))

    @unittest.skipUnless(os.getenv('SGR_TEST_SAVE'), 'Supply the expanded campaign for mobile QA')
    def test_browser(self):
        from playwright.sync_api import sync_playwright
        save = Path(os.environ['SGR_TEST_SAVE'])
        before = files(save)
        self.assertEqual(len(self.parity(save)),24)
        with tempfile.TemporaryDirectory() as d, sync_playwright() as p:
            out = Path(d)/'contacts.html'
            export(save,out)
            browser = p.chromium.launch(executable_path=os.getenv('SGR_CHROME'),args=['--no-sandbox'])
            page = browser.new_page(viewport={'width':375,'height':812})
            errors = []
            page.on('pageerror',lambda e:errors.append(str(e)))
            page.goto(out.as_uri())
            self.assertEqual(page.locator('.person').count(),24)
            self.assertEqual(page.locator('.person img').count(),24)
            self.assertTrue(page.locator('.person img').evaluate_all('(xs)=>xs.every(x=>x.complete&&x.naturalWidth>0)'))
            for i in range(24):
                page.locator('.person').nth(i).click()
                self.assertEqual(page.locator('.detail').count(),1)
                for t in ['Relations','History','Appearance','Overview']:
                    page.get_by_role('tab',name=t,exact=True).click()
                    self.assertEqual(page.get_by_role('tabpanel').count(),1)
                page.get_by_text('Collapse dossier',exact=True).click()
            page.locator('.person').nth(4).click()
            page.get_by_role('tab',name='Relations').click()
            page.locator('.link').first.click()
            page.get_by_text('‹ Back to',exact=False).click()
            page.locator('#search').fill('Veyra')
            self.assertEqual(page.locator('.person').count(),1)
            page.locator('.person').first.click()
            page.get_by_text('Prepare comm relay').click()
            page.locator('#prepare').click()
            req = Path(d)/'draft.json'
            req.write_text(page.locator('#payload').input_value())
            preview = json.loads(subprocess.check_output(['dart','tools/relay.dart','--save',
                str(save.resolve()),'--request',str(req)], cwd=ROOT))
            self.assertEqual(preview['recipient'],'Veyra Senn')
            self.assertEqual(preview['turns'],1)
            self.assertFalse(errors)
            browser.close()
        self.assertEqual(before,files(save))


if __name__ == '__main__':
    unittest.main()
