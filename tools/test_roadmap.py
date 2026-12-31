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

    def test_ready_and_pending(self):
        from roadmap import report
        work=check()
        self.assertEqual([w['id'] for w in report(work,ready=True)['work']],['SGR-DEVICE-TRANSFER'])
        work['SGR-DEVICE-TRANSFER']['state']='blocked'
        self.assertEqual(report(work,ready=True)['work'],[])
        work['SGR-DEVICE-TRANSFER']['state']='planned'
        self.assertEqual([w['id'] for w in report(work,ready=True)['work']],['SGR-DEVICE-TRANSFER'])
        with self.assertRaises(ValueError):
            report(work,task='SGR-MISSING')

    def test_shared_interface_and_installed_path(self):
        from roadmap import report, summary
        prs=[{'number':n,'isDraft':n==2,'files':[{'path':p}]} for n,p in enumerate(
            ['tools/flight.py','gamesave/SGR-Core/tools/flight.py','lib/core/flight.dart','assets/seed.json'],1)]
        result=report(check(),['tools/flight.py'],prs,exclude=1)
        self.assertEqual([i['number'] for i in result['overlaps']],[2,3])
        self.assertTrue(result['overlaps'][0]['draft'])
        self.assertFalse(result['overlaps'][1]['files'])
        self.assertIn('SGR-FLIGHT',result['overlaps'][1]['work'])
        self.assertIn('Via SGR-RESOLVE',summary(result))
        self.assertEqual(report(check(),[],prs)['work'],[])

    def test_missing_snapshot_partial_results_and_unknown_paths(self):
        from roadmap import report, summary
        paths=['unindexed.md']
        self.assertIn('unavailable',summary(report(check(),paths)))
        self.assertIn('No direct overlap',summary(report(check(),paths,[])))
        sample=[{'number':3,'changedFiles':2,'files':[{'path':paths[0]}]}]
        result=report(check(),paths,sample)
        self.assertEqual(result['unindexed'],paths)
        self.assertEqual(result['partial'],[3])
        self.assertIn('partial',summary(result))
        self.assertNotIn(paths[0],summary(result))
        self.assertEqual(result['overlaps'][0]['files'],paths)
