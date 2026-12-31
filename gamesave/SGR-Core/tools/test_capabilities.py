import copy
import unittest
from capabilities import read,check,inventory,verify,describe,delta


class EngineReviewTests(unittest.TestCase):
    def test_current_review(self):
        review=verify()
        self.assertEqual(describe('impressions')['decision'],'reuse')
        self.assertEqual(describe('transit')['decision'],'reuse')
        self.assertEqual(describe('reunions')['decision'],'reuse')
        self.assertEqual(describe('generation')['decision'],'extend')
        self.assertEqual(describe('native')['decision'],'extend')
        self.assertEqual(describe('pursuits')['decision'],'reuse')
        self.assertIn('story',review['systems'])
        self.assertNotIn('sources',describe())
        with self.assertRaises(ValueError):
            describe('imaginary')

    def test_stale_source_and_wrong_baseline(self):
        reviewed=read()
        actual=inventory()
        previous={'version':reviewed['base'],'files':actual}
        with self.assertRaises(ValueError):
            check(reviewed,actual,previous)
        actual['tools/regions.py']='changed'
        with self.assertRaises(ValueError):
            check(reviewed,actual)

    def test_unowned_change_or_missing_reason(self):
        original=read()
        for field,value in [('changes',[]),('gap','TODO'),('tests',['README.md']),
                            ('owners',['tools/missing.py']),('hosts',['unknown']),
                            ('decision','assume'),('roadmap','SGR-MISSING')]:
            with self.subTest(field=field):
                data=copy.deepcopy(original)
                data['systems']['native'][field]=value
                with self.assertRaises(ValueError):
                    check(data,original['sources'])

    def test_added_modified_removed(self):
        old=dict(files={'lib/a.dart':'a','tools/b.py':'b','tools/test_a.py':'t'})
        self.assertEqual(delta(old,{'tools/b.py':'c','skills/data.py':'d'}),
                         ['lib/a.dart','skills/data.py','tools/b.py'])
