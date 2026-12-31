import json
import unittest
from pathlib import Path

from cross_reference import (NAMED_TIER_CLASSES, NAMED_TIER_REVIEW, POOL_EXCLUSION_REVIEW, CAREER_EXISTING_PATHS, CAREER_GENERAL,
                             CAREER_INCOME, PLACE_KINDS, PLACE_LABELS,
                             SPECIES_REVIEW, WAIVERS, check,
                             career_exercise_errors,
                             FORCE_VOCAB_SHIPPED,
                             force_abilities_errors,
                             force_vocabulary_errors,
                             impression_sources_errors,
                             impression_sources_fixture,
                             reunion_knowledge_errors,
                             reunion_knowledge_fixture,
                             transfer_parity_errors)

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

    def test_reviewed_atlas(self):
        self.assertFalse(WAIVERS)
        data = json.loads((ROOT/'assets/seed.json').read_bytes())
        rows = {r['npc_id']:r for r in data['npcs']}
        for key, species in [('ARC-SV','Human'),('ARC-ZV','Precursor-human hybrid'),
                             ('ARC-DV','Sith Pureblood')]:
            self.assertEqual(rows[key]['species'], species)
        self.assertEqual([r['location_id'] for r in data['locations']
                          if r['name']=='Corellia'], ['LOC034'])
        self.assertEqual(sum(r['loc_id']=='LOC034' for r in rows.values()), 6)
        for label, (kind, reason) in PLACE_LABELS.items():
            self.assertIn(kind, PLACE_KINDS)
            self.assertTrue(reason.strip())
        for classification, reason in SPECIES_REVIEW.values():
            self.assertTrue(classification.strip())
            self.assertTrue(reason.strip())

    def test_named_tier_review_records(self):
        # 5 legendary-generic A rows + 11 unnamed S rare rows, each
        # classified with a reason; no reviewed pool exclusions (the
        # Echani fix pooled the last unreachable generic). The
        # validator itself fails on stale/unrecorded rows.
        classes = [cls for _name, cls, _reason
                   in NAMED_TIER_REVIEW.values()]
        self.assertEqual(classes.count('legendary-generic'), 5)
        self.assertEqual(classes.count('unnamed-s-rare'), 11)
        for name, cls, reason in NAMED_TIER_REVIEW.values():
            self.assertTrue(name.strip())
            self.assertIn(cls, NAMED_TIER_CLASSES)
            self.assertTrue(reason.strip())
        self.assertEqual(POOL_EXCLUSION_REVIEW, {})


class PrefillFixtureTests(unittest.TestCase):
    """D-006/D-008/D-010/D-011 additions pass; mutations must bite."""

    def _load(self, name):
        return json.loads(
            (ROOT / 'test/fixtures' / name).read_text(encoding='utf-8'))

    def _checks(self, errors):
        return {check for check, _, _ in errors}

    def test_career_exercises_addition_and_mutations(self):
        import copy
        fixture = self._load('career_exercises.json')
        args = (CAREER_EXISTING_PATHS, CAREER_GENERAL, CAREER_INCOME)
        self.assertEqual(career_exercise_errors(fixture, *args), [])
        self.assertEqual(len(fixture['rows']), 12)
        self.assertEqual(
            sum(len(r['steps']) for r in fixture['rows']), 36)
        # Omitted aim fails.
        mutated = copy.deepcopy(fixture)
        mutated['rows'] = mutated['rows'][:-1]
        self.assertIn('career.exercises',
                      self._checks(career_exercise_errors(mutated, *args)))
        # Reordered stage (verification before rehearsal) fails.
        mutated = copy.deepcopy(fixture)
        steps = mutated['rows'][0]['steps']
        steps[1], steps[2] = steps[2], steps[1]
        self.assertIn('career.exercises',
                      self._checks(career_exercise_errors(mutated, *args)))
        # Repeated existing step text fails.
        mutated = copy.deepcopy(fixture)
        mutated['rows'][0]['steps'][0] = 'Cost a pilot order'
        self.assertIn('career.exercises',
                      self._checks(career_exercise_errors(mutated, *args)))
        # Unknown aim and wrong tags fail.
        mutated = copy.deepcopy(fixture)
        mutated['rows'][0]['aim'] = 'Get rich quick'
        mutated['rows'][1]['tags'] = 'practice'
        self.assertIn('career.exercises',
                      self._checks(career_exercise_errors(mutated, *args)))

    def test_transfer_parity_addition_and_mutations(self):
        import copy
        fixture = self._load('transfer_parity.json')
        self.assertEqual(transfer_parity_errors(fixture), [])
        self.assertEqual(len(fixture['rows']), 10)
        # Duplicate combination fails.
        mutated = copy.deepcopy(fixture)
        mutated['rows'][1]['view'] = mutated['rows'][0]['view']
        self.assertIn('transfer.parity',
                      self._checks(transfer_parity_errors(mutated)))
        # Unknown view fails.
        mutated = copy.deepcopy(fixture)
        mutated['rows'][0]['view'] = 'Comms'
        self.assertIn('transfer.parity',
                      self._checks(transfer_parity_errors(mutated)))
        # Reordered preserve tags fail.
        mutated = copy.deepcopy(fixture)
        mutated['rows'][0]['preserve'] = (
            'resources|clock|actors|knowledge|choices|ui')
        self.assertIn('transfer.parity',
                      self._checks(transfer_parity_errors(mutated)))
        # Empty forbidden list fails.
        mutated = copy.deepcopy(fixture)
        mutated['rows'][0]['forbidden'] = []
        self.assertIn('transfer.parity',
                      self._checks(transfer_parity_errors(mutated)))

    def test_reunion_knowledge_addition_and_mutations(self):
        import copy
        fixture = self._load('reunion_knowledge.json')
        self.assertEqual(reunion_knowledge_errors(fixture), [])
        self.assertEqual(len(fixture['rows']), 12)
        combos = {(r['evidence'], r['deadline'], r['witness'])
                  for r in fixture['rows']}
        self.assertEqual(len(combos), 12)
        # Exact regeneration: twice, byte-identical to the fixture.
        shipped = (ROOT / 'test/fixtures/reunion_knowledge.json') \
            .read_text(encoding='utf-8')
        for _ in range(2):
            regenerated = json.dumps(
                reunion_knowledge_fixture(fixture['revision']),
                indent=2) + '\n'
            self.assertEqual(regenerated, shipped)
        # Missing cell fails.
        mutated = copy.deepcopy(fixture)
        mutated['rows'] = mutated['rows'][:-1]
        self.assertIn('reunion.knowledge',
                      self._checks(reunion_knowledge_errors(mutated)))
        # Leaked knowledge: an uninformed subject cannot know.
        mutated = copy.deepcopy(fixture)
        mutated['rows'][1]['knowledge'] = 'witnessed'
        self.assertIn('reunion.knowledge',
                      self._checks(reunion_knowledge_errors(mutated)))
        # Deadline grants nothing: elapsed + uninformed stays unknown.
        mutated = copy.deepcopy(fixture)
        mutated['rows'][3]['knowledge'] = 'witnessed'
        self.assertIn('reunion.knowledge',
                      self._checks(reunion_knowledge_errors(mutated)))
        # Invalid ID fails.
        mutated = copy.deepcopy(fixture)
        mutated['rows'][0]['id'] = 'RK013'
        self.assertIn('reunion.knowledge',
                      self._checks(reunion_knowledge_errors(mutated)))
        # Duplicate combination fails.
        mutated = copy.deepcopy(fixture)
        mutated['rows'][1]['witness'] = 'present'
        mutated['rows'][1]['knowledge'] = 'witnessed'
        self.assertIn('reunion.knowledge',
                      self._checks(reunion_knowledge_errors(mutated)))
        # Forbidden marker leaked into the public row fails.
        mutated = copy.deepcopy(fixture)
        mutated['rows'][0]['subject'] = 'PRIVATE_RK001'
        self.assertIn('reunion.knowledge',
                      self._checks(reunion_knowledge_errors(mutated)))
        self.assertTrue(any('leaked into the public row' in msg
                            for _,_,msg in reunion_knowledge_errors(mutated)))
        for key in ('id','subject','deadline','evidence','witness','knowledge'):
            malformed=copy.deepcopy(fixture)
            malformed['rows'][0][key]=[]
            self.assertTrue(any('must be strings' in msg for _,_,msg in
                                reunion_knowledge_errors(malformed)))
        # Repeated subject and empty forbidden list fail.
        mutated = copy.deepcopy(fixture)
        mutated['rows'][1]['subject'] = mutated['rows'][0]['subject']
        mutated['rows'][2]['forbidden'] = []
        self.assertIn('reunion.knowledge',
                      self._checks(reunion_knowledge_errors(mutated)))



    def test_impression_sources_addition_and_mutations(self):
        import copy
        fixture = self._load('impression_sources.json')
        self.assertEqual(impression_sources_errors(fixture), [])
        self.assertEqual(len(fixture['rows']), 24)
        combos = {(r['channel'], r['identity'], r['correction'])
                  for r in fixture['rows']}
        self.assertEqual(len(combos), 24)
        for channel in ('witness', 'independent', 'echo',
                        'failed'):
            self.assertEqual(
                sum(r['channel'] == channel
                    for r in fixture['rows']), 6)
        for identity in ('recognized', 'suspected', 'masked'):
            self.assertEqual(
                sum(r['identity'] == identity
                    for r in fixture['rows']), 8)
        for correction in ('unchanged', 'corrected'):
            self.assertEqual(
                sum(r['correction'] == correction
                    for r in fixture['rows']), 12)
        # Exact regeneration: twice, byte-identical to the fixture.
        shipped = (ROOT / 'test/fixtures/impression_sources.json') \
            .read_text(encoding='utf-8')
        for _ in range(2):
            regenerated = json.dumps(
                impression_sources_fixture(fixture['revision']),
                indent=2) + '\n'
            self.assertEqual(regenerated, shipped)

        def mutated_errors(mutate):
            mutated = copy.deepcopy(fixture)
            mutate(mutated)
            return impression_sources_errors(mutated)

        def by_id(mutated, row_id):
            return next(r for r in mutated['rows']
                        if r['id'] == row_id)

        # Missing cell fails.
        errors = mutated_errors(
            lambda m: m.update(rows=m['rows'][:-1]))
        self.assertIn('impression.sources', self._checks(errors))
        # Leaked masked identity fails.
        errors = mutated_errors(lambda m: by_id(m, 'IS017')
                                ['allowed'].append(
                                    'CONFIRMED_IDENTITY_05'))
        self.assertTrue(any('leaked' in msg
                            for _, _, msg in errors))
        # Suspected identity confirmed by fiat fails.
        errors = mutated_errors(lambda m: by_id(m, 'IS003')
                                ['allowed'].append(
                                    'CONFIRMED_IDENTITY_03'))
        self.assertIn('impression.sources', self._checks(errors))
        # Echo re-origined to the echoer fails (repeated claim
        # must keep the witness origin).
        errors = mutated_errors(lambda m: by_id(m, 'IS013')
                                .update(
                                    origin='synthetic-origin-'
                                           'independent-01'))
        self.assertTrue(any('keep the witness origin' in msg
                            for _, _, msg in errors))
        # Echo counted as independent corroboration fails.
        errors = mutated_errors(lambda m: by_id(m, 'IS013')
                                ['allowed'].append(
                                    'INDEPENDENT_CORROBORATION_01'))
        self.assertTrue(any('corroboration' in msg
                            for _, _, msg in errors))
        # Independent source sharing the witness origin fails.
        errors = mutated_errors(lambda m: by_id(m, 'IS007')
                                .update(
                                    origin='synthetic-origin-'
                                           'witness-01'))
        self.assertIn('impression.sources', self._checks(errors))
        # False receipt on a failed report fails.
        errors = mutated_errors(lambda m: by_id(m, 'IS019')
                                .update(receipt='delivered'))
        self.assertTrue(any('false receipts' in msg
                            for _, _, msg in errors))
        # Failed report supplying knowledge fails.
        errors = mutated_errors(lambda m: by_id(m, 'IS019')
                                ['allowed'].append(
                                    'CLAIM_FAILED_01'))
        self.assertTrue(any('supplies no knowledge' in msg
                            for _, _, msg in errors))
        # Correction accepted without delivery evidence fails.
        errors = mutated_errors(lambda m: by_id(m, 'IS020')
                                ['allowed'].append(
                                    'CORRECTED_CLAIM_02'))
        self.assertTrue(any('evidence of delivery' in msg
                            or 'supplies no knowledge' in msg
                            for _, _, msg in errors))
        # Delivered correction dropped fails; unchanged case
        # gaining a correction fails.
        errors = mutated_errors(lambda m: by_id(m, 'IS002')
                                ['allowed'].remove(
                                    'CORRECTED_CLAIM_02'))
        self.assertIn('impression.sources', self._checks(errors))
        errors = mutated_errors(lambda m: by_id(m, 'IS001')
                                ['allowed'].append(
                                    'CORRECTED_CLAIM_01'))
        self.assertIn('impression.sources', self._checks(errors))
        # Contradiction resolved by the recipient fails.
        errors = mutated_errors(lambda m: by_id(m, 'IS007')
                                ['allowed'].append(
                                    'RESOLVED_CONTRADICTION_01'))
        self.assertTrue(any('resolve' in msg
                            for _, _, msg in errors))
        # Invalid ID, duplicate combination and malformed
        # scalar fields fail.
        errors = mutated_errors(lambda m: by_id(m, 'IS001')
                                .update(id='IS025'))
        self.assertIn('impression.sources', self._checks(errors))
        errors = mutated_errors(lambda m: by_id(m, 'IS002')
                                .update(correction='unchanged'))
        self.assertIn('impression.sources', self._checks(errors))
        for key in ('id', 'channel', 'identity', 'correction',
                    'origin', 'recipient', 'receipt'):
            errors = mutated_errors(
                lambda m, k=key: by_id(m, 'IS001').update({k: []}))
            self.assertTrue(any('must be strings' in msg
                                for _, _, msg in errors))
        # Allowed/forbidden overlap and empty forbidden fail.
        errors = mutated_errors(lambda m: by_id(m, 'IS001')
                                ['forbidden'].append(
                                    'CLAIM_WITNESS_01'))
        self.assertIn('impression.sources', self._checks(errors))
        errors = mutated_errors(lambda m: by_id(m, 'IS001')
                                .update(forbidden=[]))
        self.assertIn('impression.sources', self._checks(errors))

    def test_force_abilities_addition_and_mutations(self):
        import copy
        fixture = self._load('force_abilities.v1.json')
        self.assertEqual(force_abilities_errors(fixture), [])
        self.assertEqual(len(fixture['rows']), 95)
        for field in fixture['rows'][0]:
            mutated = copy.deepcopy(fixture)
            mutated['rows'][0][field] = []
            self.assertIn('force.abilities',
                          self._checks(force_abilities_errors(mutated)))
        mutated = copy.deepcopy(fixture)
        plot = next(r for r in mutated['rows'] if not r['learnable'])
        plot.update(learnable=True, learn_source='story',
                    tags='|'.join(t for t in plot['tags'].split('|')
                                  if t != 'not_learnable'))
        self.assertIn('locked', [e[1] for e in force_abilities_errors(mutated)])
        # Omitted row fails (count + order pins).
        mutated = copy.deepcopy(fixture)
        mutated['rows'] = mutated['rows'][:-1]
        self.assertIn('force.abilities',
                      self._checks(force_abilities_errors(mutated)))
        # Dangling counter fails (the old FRC-0006 defect class).
        mutated = copy.deepcopy(fixture)
        mutated['rows'][0]['counters'] = 'FRC-9999'
        self.assertIn('force.abilities',
                      self._checks(force_abilities_errors(mutated)))
        # Off-ladder cost fails.
        mutated = copy.deepcopy(fixture)
        mutated['rows'][0]['cost'] = 99
        self.assertIn('force.abilities',
                      self._checks(force_abilities_errors(mutated)))
        # Free-text effect fails the token grammar.
        mutated = copy.deepcopy(fixture)
        mutated['rows'][0]['effect'] = 'knockback 2d6'
        self.assertIn('force.abilities',
                      self._checks(force_abilities_errors(mutated)))
        # Canon lint: magic wording fails.
        mutated = copy.deepcopy(fixture)
        mutated['rows'][0]['description'] = (
            'A magic shove that hurls foes aside with great force '
            'and leaves the user standing calm in the aftermath.')
        self.assertIn('force.abilities',
                      self._checks(force_abilities_errors(mutated)))
        # Dark row stripped of drift/witness tokens fails.
        mutated = copy.deepcopy(fixture)
        dark = next(r for r in mutated['rows']
                    if r['alignment'] == 'Dark')
        dark['tags'] = '|'.join(
            t for t in dark['tags'].split('|')
            if t not in ('drift_dark', 'witnessed'))
        self.assertIn('force.abilities',
                      self._checks(force_abilities_errors(mutated)))
        # Sample pin drift fails (renaming FRC-0001).
        mutated = copy.deepcopy(fixture)
        sample = next(r for r in mutated['rows']
                      if r['id'] == 'FRC-0001')
        sample['name'] = 'Force Shove'
        self.assertIn('force.abilities',
                      self._checks(force_abilities_errors(mutated)))
    def test_force_vocabulary_addition_and_mutations(self):
        import copy
        fixture = self._load('force_vocabulary.json')
        shipped = copy.deepcopy(FORCE_VOCAB_SHIPPED)
        self.assertEqual(
            force_vocabulary_errors(fixture, shipped), [])
        self.assertEqual(len(fixture['rows']), 4)
        self.assertEqual(len(fixture['alias_cases']), 11)
        # Omitted rename row fails.
        mutated = copy.deepcopy(fixture)
        mutated['rows'] = mutated['rows'][:-1]
        self.assertIn('force.vocabulary', self._checks(
            force_vocabulary_errors(mutated, shipped)))
        # Changed replacement wording fails.
        mutated = copy.deepcopy(fixture)
        mutated['rows'][1]['new'] = 'Sith Adept'
        self.assertIn('force.vocabulary', self._checks(
            force_vocabulary_errors(mutated, shipped)))
        # Alias case resolving to the old term fails.
        mutated = copy.deepcopy(fixture)
        mutated['alias_cases'][0]['resolved'] = 'Sorcerer'
        self.assertIn('force.vocabulary', self._checks(
            force_vocabulary_errors(mutated, shipped)))
        # A new shipped occurrence fails.
        grown = copy.deepcopy(shipped)
        grown['lib/core/sites.dart']['magick'] += 1
        self.assertIn('force.vocabulary', self._checks(
            force_vocabulary_errors(fixture, grown)))
        # A landed rename makes the record stale and fails.
        shrunk = copy.deepcopy(shipped)
        shrunk['lib/core/npc_catalog.dart']['sorcerer'] -= 1
        self.assertIn('force.vocabulary', self._checks(
            force_vocabulary_errors(fixture, shrunk)))


if __name__ == '__main__':
    unittest.main()
