import os
import copy
import json
import subprocess
import sys
import unittest
from pathlib import Path

from cross_reference import (class_gear_errors, class_unique_tlc_errors,
    class_tlc_stealth_support_errors, classes_frontline_errors, creation_defaults_errors)
from local_host import command

ROOT = Path(__file__).resolve().parents[1]


def fixture(name):
    return json.loads((ROOT/'test/fixtures'/f'{name}.v1.json').read_bytes())


class Menu(unittest.TestCase):
    def test_reproduce_and_public_allowlist(self):
        subprocess.run([sys.executable, str(ROOT/'skills/class_options_122.py'), '--verify'],check=True)
        result=json.loads(subprocess.check_output(command('generate')+['--creation'],
            input=b'{"classId":"CLS-15","pathId":"PTH-08","secondaryPathId":"PTH-02"}'))
        self.assertEqual(set(result),{'primary','secondary','class','perks','preview','custom'})
        self.assertEqual(len(result['perks']),8)
        self.assertTrue(all(set(r)=={'id','name','signature','selected'} for r in result['perks']))

    def test_defaults(self):
        for key,value in [('maps_to','PTH-99'),('hidden_modifier_bound','anything')]:
            base=fixture('creation_defaults')
            base['custom_options']['cases'][0][key]=value
            self.assertTrue(creation_defaults_errors(base))
        base=fixture('creation_defaults')
        base['perks'][-1]['id']=base['perks'][-2]['id']
        self.assertTrue(creation_defaults_errors(base))

    def test_roster_and_tiers(self):
        for bad in ('WPN-9999','ARM-5014','WPN-3082'):
            f=fixture('class_tlc_stealth_support')
            f['classes'][0]['gear_progression'][0]['canonical_item_ids'][0]=bad
            self.assertTrue(class_gear_errors(f))
        f=fixture('class_tlc_stealth_support')
        a,b=f['classes'][:2]
        a['ranks'].append(b['ranks'].pop())
        self.assertTrue(class_tlc_stealth_support_errors(f))
        b['ranks'].append(a['ranks'].pop())
        for key in ('id','name','group','description'):
            a[key]=b[key]
        self.assertTrue(class_tlc_stealth_support_errors(f))

    def test_guards(self):
        for token in ('no_pc_speech','no_hidden_modifiers','no_forced_intimacy'):
            f=fixture('class_unique_tlc')
            f['classes'][0]['narrator_cards'][0]['never'].remove(token)
            self.assertTrue(class_unique_tlc_errors(f))
        f=fixture('class_unique_tlc')
        f['classes'][0]['seed_jobs'][0]['id']=f['classes'][1]['seed_jobs'][0]['id']
        self.assertTrue(class_unique_tlc_errors(f))

    def test_gap_and_declared_totals(self):
        base=fixture('classes_frontline')
        for key in base['counts']:
            f=copy.deepcopy(base)
            f['counts'][key]+=1
            self.assertTrue(classes_frontline_errors(f),key)
        cards=base['bounty_hunter_gap_fill']['narrator_cards']
        cards.remove(next(c for c in cards if c['cue_key']=='surrender_offer'))
        self.assertTrue(classes_frontline_errors(base))
        base['counts']['narrator_cards']-=1
        self.assertTrue(classes_frontline_errors(base))


    @unittest.skipUnless(os.getenv('SGR_CHROME'),'Supply a browser for mobile checks')
    def test_offline_generator(self):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser=p.chromium.launch(executable_path=os.environ['SGR_CHROME'],args=['--no-sandbox'])
            page=browser.new_page(viewport={'width':375,'height':812})
            page.set_default_timeout(2500)
            errors=[]
            page.on('pageerror',lambda err:errors.append(str(err)))
            page.goto((ROOT/'docs/SGR-NPC-Compiler.html').as_uri())
            self.assertFalse(errors)
            self.assertEqual(page.locator('#error').text_content(),'')
            for label,value in [('Class','CLS-15'),('First path','PTH-02'),('Second path','PTH-10'),
                                ('First specialty','PRK-SIG-CLS-15-PTH-02')]:
                page.get_by_role('combobox',name=label,exact=True).select_option(value)
            page.locator('#roll').click()
            self.assertFalse(errors)
            self.assertEqual(page.locator('#error').text_content(),'')
            page.locator('#tab').select_option('Progression')
            for value in ('Dark Jedi','Social','Scholar','PRK-SIG-CLS-15-PTH-02'):
                self.assertIn(value,page.locator('#content').text_content())
            page.locator('#reset').click()
            self.assertFalse(errors)
            self.assertEqual(page.locator('#error').text_content(),'')
            browser.close()

    def test_bad_role_links(self):
        from cross_reference import role_link_errors, _catalog_classes
        jobs=_catalog_classes((ROOT/'lib/core/npc_catalog.dart').read_text())
        spec=json.loads((ROOT/'skills/class_roles_122.json').read_bytes())
        creation=fixture('creation_defaults')
        self.assertFalse(role_link_errors(spec,creation,jobs))
        for column,value in [(0,'CLS-01'),(1,'PTH-01|PTH-02|PTH-99'),
                             (2,'Guardian'),(2,'Unregistered')]:
            mutated=copy.deepcopy(spec)
            mutated['rows'][-1][column]=value
            self.assertTrue(role_link_errors(mutated,creation,jobs))
