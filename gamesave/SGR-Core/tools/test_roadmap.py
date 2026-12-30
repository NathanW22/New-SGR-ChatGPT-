import unittest
from roadmap import ROOT, parse, select, check


class PlanningTests(unittest.TestCase):
    def test_shared_file_and_dependents(self):
        work=check()
        active={item['id']:item for item in select(work,['gamesave/SGR-Core/tools/flight.py'])}
        self.assertEqual(active['SGR-FLIGHT']['matched'],['tools/flight.py'])
        self.assertIn('SGR-RESOLVE',active['SGR-PARITY']['via'])
        self.assertNotIn('SGR-ATLAS',active)
        self.assertEqual(select(work,['unknown']),[])

    def test_invalid_plan(self):
        text=(ROOT/'ROADMAP.md').read_text(encoding='utf-8')
        for a,b in [('SGR-BANK |','SGR-SAVE |'),('tools/portable.py','tools/missing_file.py'),
                    ('SGR-CONTEXT, SGR-FLIGHT','SGR-CHOICES'),('SGR-SAVE, SGR-BANK','SGR-MISSING'),
                    ('2.0.0 | planned','2.0.0 | shipped'),('**SGR-SAVE** —','**lost** —')]:
            with self.subTest(change=a),self.assertRaises(ValueError):
                parse(text.replace(a,b,1))
