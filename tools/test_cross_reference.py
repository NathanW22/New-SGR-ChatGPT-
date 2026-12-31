import re
import json
import unittest
from pathlib import Path

from cross_reference import (gate_site_errors, staged_gate_source, NAMED_TIER_CLASSES, NAMED_TIER_REVIEW, POOL_EXCLUSION_REVIEW, CAREER_EXISTING_PATHS, CAREER_GENERAL,
                             CAREER_INCOME, PLACE_KINDS, PLACE_LABELS,
                             SPECIES_REVIEW, WAIVERS, check,
                             career_exercise_errors,
                             FORCE_VOCAB_SHIPPED,
                             artifact_corruption_errors,
                             artifact_provenance_errors,
                             force_abilities_errors,
                             force_vocabulary_errors,
                             impression_sources_errors,
                             impression_sources_fixture,
                             intel_coverage_errors,
                             reunion_knowledge_errors,
                             reunion_knowledge_fixture,
                             public_event_errors,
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

    def test_public_event_addition_and_mutations(self):
        import copy
        templates = self._load('public_event.templates.v1.json')
        entry = self._load('public_event.entry.v1.json')
        ambush = self._load('public_event.ambush.v1.json')
        settlement = self._load('public_event.settlement.v1.json')
        live = json.loads(
            (ROOT / 'assets/public_events.json')
            .read_text(encoding='utf-8'))['rows']
        gear = {'Repair kit', 'Engineering toolkit', 'Comlink',
                'Secure communicator', 'Encrypted datapad'}
        gear |= {row['name'] for row in
                 self._load('consumables.json')['consumables']}
        gear |= set(json.loads(
            (ROOT / 'assets/gear_registry.json')
            .read_text(encoding='utf-8')).get('gear', {}))

        def errors(t=templates, e=entry, a=ambush, s=settlement,
                   rows=live, names=gear):
            return public_event_errors(t, e, a, s, rows, names)

        self.assertEqual(errors(), [])
        self.assertEqual(len(live) + len(templates['rows']), 32)
        self.assertEqual(
            [len(f['rows']) for f in (entry, ambush, settlement)],
            [24, 18, 16])
        # Canonical bytes regenerate twice, identical to shipped.
        for fixture, filename in (
                (templates, 'public_event.templates.v1.json'),
                (entry, 'public_event.entry.v1.json'),
                (ambush, 'public_event.ambush.v1.json'),
                (settlement, 'public_event.settlement.v1.json')):
            shipped = (ROOT / 'test/fixtures' / filename) \
                .read_text(encoding='utf-8')
            for _ in range(2):
                self.assertEqual(
                    json.dumps(fixture, indent=2) + '\n', shipped)
        # Omitted provisional cause fails the 32-cause count.
        mutated = copy.deepcopy(templates)
        mutated['rows'] = mutated['rows'][:-1]
        self.assertIn('public_event.templates',
                      self._checks(errors(t=mutated)))
        # A copied cause cannot inflate the distinct count.
        mutated = copy.deepcopy(templates)
        mutated['rows'][1]['active'] = mutated['rows'][0]['active']
        self.assertIn('public_event.templates',
                      self._checks(errors(t=mutated)))
        # A new site type stays out of the shipped vocabulary.
        mutated = copy.deepcopy(templates)
        mutated['rows'][0]['site'] = 'cantina'
        self.assertIn('public_event.templates',
                      self._checks(errors(t=mutated)))
        # Timing: zero warning and minutes beyond duration fail.
        mutated = copy.deepcopy(templates)
        mutated['rows'][0]['warning'] = 0
        mutated['rows'][1]['minutes'] = \
            mutated['rows'][1]['duration'] + 1
        self.assertIn('public_event.templates',
                      self._checks(errors(t=mutated)))
        # Unknown item and canon-breaking wording fail.
        mutated = copy.deepcopy(templates)
        mutated['rows'][0]['item'] = 'Imaginary gadget'
        mutated['rows'][1]['result'] = 'A magic fix settles it.'
        self.assertIn('public_event.templates',
                      self._checks(errors(t=mutated)))
        # Live PE001-PE004 drift fails; provisional rows never
        # rewrite the shipped catalogue.
        mutated_live = copy.deepcopy(live)
        mutated_live[0]['site'] = 'market'
        self.assertIn('public_event.templates',
                      self._checks(errors(rows=mutated_live)))
        # Entry privacy: never present and obstructed reveal
        # nothing, and a leaked marker fails.
        mutated = copy.deepcopy(entry)
        never = next(r for r in mutated['rows']
                     if r['timing'] == 'never')
        never['visible'] = 'active_cue'
        self.assertIn('public_event.entry',
                      self._checks(errors(e=mutated)))
        mutated = copy.deepcopy(entry)
        mutated['rows'][0]['visible'] = 'PRIVATE_EE001'
        self.assertIn('public_event.entry',
                      self._checks(errors(e=mutated)))
        # Entry matrix: a missing combination fails.
        mutated = copy.deepcopy(entry)
        mutated['rows'] = mutated['rows'][:-1]
        self.assertIn('public_event.entry',
                      self._checks(errors(e=mutated)))
        # Ambush: deliberate pursuit without verified identity and
        # route knowledge fails; undetected reveals no hostile cue.
        mutated = copy.deepcopy(ambush)
        deliberate = next(r for r in mutated['rows']
                          if r['kind'] == 'deliberate')
        deliberate['prerequisite'] = 'observable_opportunity'
        self.assertIn('public_event.ambush',
                      self._checks(errors(a=mutated)))
        mutated = copy.deepcopy(ambush)
        mutated['rows'][0]['visible'] = 'hostile_cue'
        self.assertIn('public_event.ambush',
                      self._checks(errors(a=mutated)))
        # Settlement: a second settlement, a duplicate payout on
        # retry, and unseen reputation all fail.
        mutated = copy.deepcopy(settlement)
        mutated['rows'][0]['settlements'] = 2
        self.assertIn('public_event.settlement',
                      self._checks(errors(s=mutated)))
        mutated = copy.deepcopy(settlement)
        retry = next(r for r in mutated['rows']
                     if r['commit'] == 'retry')
        retry['expected'] = 'second_receipt|duplicate_payout'
        self.assertIn('public_event.settlement',
                      self._checks(errors(s=mutated)))
        mutated = copy.deepcopy(settlement)
        unseen = next(r for r in mutated['rows']
                      if r['participation'] == 'intervene'
                      and r['witnessed'] == 'unseen')
        unseen['reputation'] = 'attributed_contribution'
        self.assertIn('public_event.settlement',
                      self._checks(errors(s=mutated)))
        # Passing by pays nothing.
        mutated = copy.deepcopy(settlement)
        passing = next(r for r in mutated['rows']
                       if r['participation'] == 'pass')
        passing['reward_basis'] = 'contribution_once'
        self.assertIn('public_event.settlement',
                      self._checks(errors(s=mutated)))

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


    def test_artifact_provenance_addition_and_mutations(self):
        import copy
        fixture = self._load('artifact_provenance.v2.json')
        self.assertEqual(artifact_provenance_errors(fixture), [])
        self.assertEqual(len(fixture['rows']), 75)
        for field in fixture['rows'][0]:
            mutated = copy.deepcopy(fixture)
            mutated['rows'][0][field] = []
            self.assertIn('artifact.provenance',
                          self._checks(artifact_provenance_errors(mutated)))
        # Omitted row fails (count + order pins).
        mutated = copy.deepcopy(fixture)
        mutated['rows'] = mutated['rows'][:-1]
        self.assertIn('artifact.provenance',
                      self._checks(artifact_provenance_errors(mutated)))
        # Flat CRP corruption value fails (template stat ban).
        mutated = copy.deepcopy(fixture)
        mutated['rows'][0]['corruption_rule'] = 'crp:3'
        self.assertIn('artifact.provenance',
                      self._checks(artifact_provenance_errors(mutated)))
        # aff_CRP static tag fails.
        mutated = copy.deepcopy(fixture)
        mutated['rows'][0]['tags'] += '|aff_CRP'
        self.assertIn('artifact.provenance',
                      self._checks(artifact_provenance_errors(mutated)))
        # Broken custody chain fails (provenance completeness).
        mutated = copy.deepcopy(fixture)
        mutated['rows'][0]['custody_chain'] = 'maker>current_bearer'
        self.assertIn('artifact.provenance',
                      self._checks(artifact_provenance_errors(mutated)))
        mutated = copy.deepcopy(fixture)
        mutated['rows'][0]['custody_chain'] = (
            'maker>holder>holder>current_bearer')
        self.assertIn('artifact.provenance',
                      self._checks(artifact_provenance_errors(mutated)))
        # Conditional drift stripped of witnessed tag fails.
        mutated = copy.deepcopy(fixture)
        cond = next(r for r in mutated['rows']
                    if r['corruption_rule'] != 'none')
        cond['tags'] = '|'.join(
            t for t in cond['tags'].split('|') if t != 'witnessed')
        self.assertIn('artifact.provenance',
                      self._checks(artifact_provenance_errors(mutated)))
        # Benign row given a drift tag fails (template corruption).
        mutated = copy.deepcopy(fixture)
        benign = next(r for r in mutated['rows']
                      if r['corruption_rule'] == 'none')
        benign['tags'] += '|drift_dark'
        self.assertIn('artifact.provenance',
                      self._checks(artifact_provenance_errors(mutated)))
        # Flat Sith <form> naming fails.
        mutated = copy.deepcopy(fixture)
        sith = next(r for r in mutated['rows']
                    if r['provenance_type'] == 'sith')
        sith['name'] = 'Sith Mask'
        self.assertIn('artifact.provenance',
                      self._checks(artifact_provenance_errors(mutated)))
        # Dangling learn reference fails.
        mutated = copy.deepcopy(fixture)
        mutated['rows'][0]['learn_ref'] = 'FRC-9999'
        self.assertIn('artifact.provenance',
                      self._checks(artifact_provenance_errors(mutated)))
        # Sample pin drift fails (renaming ART-0002 back).
        mutated = copy.deepcopy(fixture)
        sample = next(r for r in mutated['rows'] if r['id'] == 'ART-0002')
        sample['name'] = 'Mask of the Overseer'
        self.assertIn('artifact.provenance',
                      self._checks(artifact_provenance_errors(mutated)))
        # A third buff fails Nathan's 1-2 buff cap.
        mutated = copy.deepcopy(fixture)
        mutated['rows'][0]['buffs'] += '|resist:fear:3'
        self.assertIn('artifact.provenance',
                      self._checks(artifact_provenance_errors(mutated)))
        # A benign row carrying a corruption rate fails.
        mutated = copy.deepcopy(fixture)
        benign = next(r for r in mutated['rows']
                      if r['corruption_rule'] == 'none')
        benign['corruption_rate'] = 'steady'
        self.assertIn('artifact.provenance',
                      self._checks(artifact_provenance_errors(mutated)))
        # Making every sith row conditional fails the provenance proof.
        mutated = copy.deepcopy(fixture)
        for row in mutated['rows']:
            if (row['provenance_type'] == 'sith'
                    and row['corruption_rule'] == 'none'):
                row['corruption_rule'] = 'drift_if_wielded_in_anger'
                row['tags'] += '|drift_dark|witnessed'
        self.assertIn('artifact.provenance',
                      self._checks(artifact_provenance_errors(mutated)))


    def test_artifact_corruption_addition_and_mutations(self):
        import copy
        artifacts = self._load('artifact_provenance.v2.json')
        fixture = self._load('artifact_corruption.v1.json')
        self.assertEqual(
            artifact_corruption_errors(fixture, artifacts), [])
        self.assertEqual(len(fixture['artifact_profiles']), 75)
        self.assertEqual(
            len(fixture['reaction_matrix']['cells']), 120)
        self.assertEqual(
            fixture['reaction_matrix']
            ['resolved_combination_count'], 1440)
        # Benign artifact given gain fails.
        mutated = copy.deepcopy(fixture)
        benign = next(r for r in mutated['artifact_profiles']
                      if r['corruption_rule'] == 'none')
        benign['trigger_gain'] = 1
        self.assertIn('artifact.corruption', self._checks(
            artifact_corruption_errors(mutated, artifacts)))
        # Conditional artifact stripped of witnessed requirement fails.
        mutated = copy.deepcopy(fixture)
        cond = next(r for r in mutated['artifact_profiles']
                    if r['corruption_rule'] != 'none')
        cond['requires_witnessed_condition'] = False
        self.assertIn('artifact.corruption', self._checks(
            artifact_corruption_errors(mutated, artifacts)))
        # Sealed proximity gain fails.
        mutated = copy.deepcopy(fixture)
        mutated['artifact_profiles'][0][
            'sealed_proximity_gain_per_week'] = 1
        self.assertIn('artifact.corruption', self._checks(
            artifact_corruption_errors(mutated, artifacts)))
        # Buff count drift fails.
        mutated = copy.deepcopy(fixture)
        mutated['artifact_profiles'][0]['buff_count'] = 3
        self.assertIn('artifact.corruption', self._checks(
            artifact_corruption_errors(mutated, artifacts)))
        # Threshold gap fails.
        mutated = copy.deepcopy(fixture)
        mutated['thresholds'][2]['min'] = 26
        self.assertIn('artifact.corruption', self._checks(
            artifact_corruption_errors(mutated, artifacts)))
        # Missing portrait channel fails.
        mutated = copy.deepcopy(fixture)
        del mutated['thresholds'][5]['portrait']['shadow']
        self.assertIn('artifact.corruption', self._checks(
            artifact_corruption_errors(mutated, artifacts)))
        # Removing the 100% whisper token fails.
        mutated = copy.deepcopy(fixture)
        mutated['thresholds'][5]['engine_tokens'].remove(
            'aura:sith_whispers')
        self.assertIn('artifact.corruption', self._checks(
            artifact_corruption_errors(mutated, artifacts)))
        # Reaction cell omission fails.
        mutated = copy.deepcopy(fixture)
        mutated['reaction_matrix']['cells'] = (
            mutated['reaction_matrix']['cells'][:-1])
        self.assertIn('artifact.corruption', self._checks(
            artifact_corruption_errors(mutated, artifacts)))
        # Stage 5 reaction not reporting to the Accord fails.
        mutated = copy.deepcopy(fixture)
        cell = next(c for c in mutated['reaction_matrix']['cells']
                    if c['stage'] == 5)
        cell['report'] = 'none'
        self.assertIn('artifact.corruption', self._checks(
            artifact_corruption_errors(mutated, artifacts)))
        # Aura radius drift fails.
        mutated = copy.deepcopy(fixture)
        mutated['aura_100']['radius_bands'][1]['max_m'] = 10
        self.assertIn('artifact.corruption', self._checks(
            artifact_corruption_errors(mutated, artifacts)))
        # Accord custody floor drift fails.
        mutated = copy.deepcopy(fixture)
        mutated['aura_100']['aegis_accord']['custody_floor'] = 'Besh'
        self.assertIn('artifact.corruption', self._checks(
            artifact_corruption_errors(mutated, artifacts)))
        # Golden-case stage drift fails.
        mutated = copy.deepcopy(fixture)
        mutated['golden_cases'][8]['expected_stage'] = 4
        self.assertIn('artifact.corruption', self._checks(
            artifact_corruption_errors(mutated, artifacts)))
        # Source-title lint fails anywhere in the fixture.
        mutated = copy.deepcopy(fixture)
        mutated['narrator_cards'][0]['voice'] += ' one ring'
        self.assertIn('artifact.corruption', self._checks(
            artifact_corruption_errors(mutated, artifacts)))

    def test_gate_sites_addition_and_mutations(self):
        # A-020: LOC023/026/031 sibling rows; every public location
        # hosts Gate/civic/market scenes, hidden sites stay site-less.
        def read(rel):
            return staged_gate_source(ROOT, rel)
        seed = json.loads(read('assets/seed.json'))
        loc_ids = [r['location_id'] for r in seed['locations']]
        catalog = set(re.findall(r'^  "([A-Z]{4})":',
                           read('lib/core/npc_catalog.dart'), re.M))
        doctrine = set(re.findall(r"^  '([A-Z]{4})':",
                           read('lib/core/factions.dart'), re.M))
        base = dict(
            sites_src=read('lib/core/sites.dart'),
            civic_src=read('lib/core/civic.dart'),
            commerce_src=read('lib/core/network.dart'),
            inhabitants_src=read('lib/core/inhabitants.dart'),
            seed_loc_ids=loc_ids, catalog=catalog, doctrine=doctrine)
        self.assertEqual(gate_site_errors(**base), [])
        for lid in ('LOC023', 'LOC026', 'LOC031'):
            self.assertIn(f'loc({int(lid[3:])}): Site(', base['sites_src'])
        mutations = [
            ('sites_src', 'Docking bay apron/Cantina back room', '/Cantina back room'),
            ('commerce_src', "31: ('fuel additives', 7),", "31: ('fuel additives', 7),\n  31: ('fuel additives', 7),"),
            # Dropped Mos Eisley site row.
            ('sites_src', "loc(23): Site(", "loc(23): SiteX("),
            # Hidden Low Choir gains a public site.
            ('sites_src', "loc(34): Site(", "loc(32): Site("),
            # Five rooms at the prison.
            ('sites_src', 'Quiet Tier corridor/Sealed Row',
             'Quiet Tier corridor'),
            # Unlisted foe family would crash Gate generation.
            ('sites_src', 'escaped void prisoners/corrupted Aegis guards',
             'invented prison horrors/corrupted Aegis guards'),
            # Hazard loses its counter.
            ('sites_src', 'Stand on your painted mark',
             'Stand on your painted mark|extra'),
            # Boss repeats across sites.
            ('sites_src', "'The Due Collector'", "'The Last Fixer'"),
            # Civic partner with no doctrine row.
            ('civic_src', "'FORB VAGA',\n      'CRIM AEGI'",
             "'FORB XXXX',\n      'CRIM AEGI'"),
            # Commerce polity supplies itself.
            ('commerce_src', "26: ('inhibitor collars', 9)",
             "26: ('inhibitor collars', 26)"),
            # Commerce good repeats.
            ('commerce_src', "31: ('fuel additives', 7)",
             "31: ('docking seals', 7)"),
        ]
        for field, old, new in mutations:
            mutated = dict(base)
            self.assertIn(old, mutated[field], field)
            mutated[field] = mutated[field].replace(old, new, 1)
            self.assertIn('gate_sites',
                          self._checks(gate_site_errors(**mutated)),
                          f'{field}: {old}')



class IntelCoverageTests(unittest.TestCase):
    """A-021: 33 cases / 26 zones pass; each mutation must bite."""

    def _bank_and_places(self):
        import ast
        bank = json.loads(
            (ROOT / 'assets/intel_cases.json').read_text(
                encoding='utf-8'))
        tree = ast.parse((ROOT / 'tools/intel.py').read_text(
            encoding='utf-8'))
        places = next(ast.literal_eval(node.value)
                      for node in tree.body
                      if isinstance(node, ast.Assign)
                      and getattr(node.targets[0], 'id', '') == 'PLACES')
        return bank['cases'], places

    def test_intel_coverage_addition_and_mutations(self):
        import copy
        cases, places = self._bank_and_places()
        self.assertEqual(len(cases), 33)
        self.assertEqual(len(places), 26)
        self.assertEqual(intel_coverage_errors(cases, places), [])
        # Dropping the only Hoth case leaves the zone empty.
        mutated = {k: v for k, v in cases.items()
                   if v['zone'] != 'Hoth'}
        self.assertTrue(any(key == 'Hoth' for _, key, _ in
                            intel_coverage_errors(mutated, places)))
        # Shrinking PLACES below the floor fails.
        shrunk = dict(list(places.items())[:-1])
        self.assertTrue(any('floor' in msg for _, _, msg in
                            intel_coverage_errors(cases, shrunk)))
        # A hidden site as a zone fails.
        mutated = copy.deepcopy(cases)
        mutated['beacon_log']['zone'] = 'The Low Choir'
        self.assertTrue(any('hidden' in msg for _, _, msg in
                            intel_coverage_errors(mutated, places)))


if __name__ == '__main__':
    unittest.main()
