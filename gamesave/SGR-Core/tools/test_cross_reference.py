import unittest
from pathlib import Path

from cross_reference import PLACE_KINDS, PLACE_LABELS, SPECIES_REVIEW, WAIVERS, check

ROOT = Path(__file__).resolve().parent.parent


class CrossReferenceTests(unittest.TestCase):
    def test_shipped_data_cross_references(self):
        report = check(ROOT)
        self.assertEqual(
            report.errors, [],
            'unwaived cross-reference errors:\n' + '\n'.join(
                f'[{c}] {m}' for c, _, m in report.errors))

    def test_waivers_are_explicit_and_current(self):
        report = check(ROOT)
        used = {(c, k) for c, k, _, _ in report.waived}
        self.assertEqual(
            used, set(WAIVERS),
            'waiver list drifted; remove fixed waivers, review new ones')
        for reason in WAIVERS.values():
            self.assertTrue(reason.strip(), 'waiver without a reason')

    def test_atlas_waivers_are_only_the_unresolved_calls(self):
        # ARC trio species (deliberately unstated) + Corellia (LOC call
        # still open). Outer Rim / Forgotten moon / Gate perimeter closed
        # as reviewed PLACE_LABELS records, not waivers.
        self.assertEqual(
            set(WAIVERS),
            {('seed.species', 'ARC-SV'), ('seed.species', 'ARC-ZV'),
             ('seed.species', 'ARC-DV'), ('story.place', 'Corellia')})
        for label, (kind, reason) in PLACE_LABELS.items():
            self.assertIn(kind, PLACE_KINDS)
            self.assertTrue(reason.strip())
        for classification, reason in SPECIES_REVIEW.values():
            self.assertTrue(classification.strip())
            self.assertTrue(reason.strip())


if __name__ == '__main__':
    unittest.main()
