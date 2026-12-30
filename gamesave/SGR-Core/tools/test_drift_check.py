import unittest
from pathlib import Path

from drift_check import WAIVERS, check

ROOT = Path(__file__).resolve().parent.parent


class DriftCheckTests(unittest.TestCase):
    def test_tree_drift_invariants(self):
        report = check(ROOT)
        self.assertEqual(
            report.errors, [],
            'unwaived drift errors:\n' + '\n'.join(
                f'[{c}] {m}' for c, _, m in report.errors))

    def test_waivers_are_explicit_and_current(self):
        report = check(ROOT)
        used = {(c, k) for c, k, _, _ in report.waived}
        self.assertEqual(
            used, set(WAIVERS),
            'waiver list drifted; remove fixed waivers, review new ones')


if __name__ == '__main__':
    unittest.main()
