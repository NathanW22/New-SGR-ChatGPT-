import re
import json
import unittest
from pathlib import Path

from cross_reference import (creation_defaults_errors, gate_site_errors, staged_gate_source, NAMED_TIER_CLASSES, NAMED_TIER_REVIEW, POOL_EXCLUSION_REVIEW, CAREER_EXISTING_PATHS, CAREER_GENERAL,
                             CAREER_INCOME, PLACE_KINDS, PLACE_LABELS,
                             SPECIES_REVIEW, WAIVERS, check,
                             career_exercise_errors,
                             FORCE_VOCAB_SHIPPED,
                             artifact_corruption_errors,
                             artifact_provenance_errors,
                             gear_browser_errors,
                             gear_browser_expected,
                             SOURCING_CANON_COUNTS, SOURCING_FIXTURES,
                             sourcing_errors,
                             canon_ownership_errors,
                             accord_heat_errors, old_republic_gate_loot_errors,
                             careers_civilian_errors, careers_combos_errors,
                             careers_force_errors, careers_martial_errors,
                             bounty_hunting_errors,
                             careers_social_errors,
                             trait_evidence_errors, pursuit_decisions_errors,
                             trait_depth_errors,
                             table_manifest_errors,
                             class_tlc_stealth_support_errors,
                             class_unique_tlc_errors,
                             classes_frontline_errors,
                             force_abilities_errors,
                             force_vocabulary_errors,
                             impression_sources_errors,
                             impression_sources_fixture,
                             intel_coverage_errors,
                             reunion_knowledge_errors,
                             reunion_knowledge_fixture,
                             reunion_evidence_errors,
                             reunion_evidence_fixture,
                             public_event_errors,
                             local_leads_errors,
                             intervention_time_errors,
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
        # 4 legendary-generic A rows + 11 unnamed S rare rows, each
        # classified with a reason; no reviewed pool exclusions (the
        # Echani fix pooled the last unreachable generic). The
        # validator itself fails on stale/unrecorded rows.
        classes = [cls for _name, cls, _reason
                   in NAMED_TIER_REVIEW.values()]
        self.assertEqual(classes.count('legendary-generic'), 4)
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



    def test_reunion_evidence_addition_and_mutations(self):
        import copy
        fixture = self._load('reunion_evidence.v1.json')
        self.assertEqual(reunion_evidence_errors(fixture), [])
        self.assertEqual(len(fixture['rows']), 24)
        combos = {(r['journey'], r['presence'], r['knowledge'],
                   r['prior_use']) for r in fixture['rows']}
        self.assertEqual(len(combos), 24)
        # Exactly four rows permit the one private hint: new,
        # confirmed returns from completed trips, either knowledge.
        self.assertEqual(
            [r['id'] for r in fixture['rows'] if r['allow_hint']],
            ['RE005', 'RE007', 'RE013', 'RE015'])
        shipped = (ROOT / 'test/fixtures/reunion_evidence.v1.json') \
            .read_text(encoding='utf-8')
        for _ in range(2):
            regenerated = json.dumps(
                reunion_evidence_fixture(fixture['revision']),
                indent=2) + '\n'
            self.assertEqual(regenerated, shipped)
        # One negative test per row (D-017): flipping allow_hint
        # on any single row must fail validation.
        for index in range(24):
            mutated = copy.deepcopy(fixture)
            mutated['rows'][index]['allow_hint'] = \
                not mutated['rows'][index]['allow_hint']
            self.assertIn(
                'reunion.evidence',
                self._checks(reunion_evidence_errors(mutated)),
                f"row {index + 1} hint flip must fail")
        # Missing cell, duplicate combo, prose field, bad enum,
        # non-Boolean hint and malformed scalars fail.
        mutated = copy.deepcopy(fixture)
        mutated['rows'] = mutated['rows'][:-1]
        self.assertIn('reunion.evidence',
                      self._checks(reunion_evidence_errors(mutated)))
        mutated = copy.deepcopy(fixture)
        mutated['rows'][1]['prior_use'] = 'new'
        self.assertIn('reunion.evidence',
                      self._checks(reunion_evidence_errors(mutated)))
        mutated = copy.deepcopy(fixture)
        mutated['rows'][0]['note'] = 'prose'
        self.assertIn('reunion.evidence',
                      self._checks(reunion_evidence_errors(mutated)))
        mutated = copy.deepcopy(fixture)
        mutated['rows'][0]['journey'] = 'rerouted'
        self.assertIn('reunion.evidence',
                      self._checks(reunion_evidence_errors(mutated)))
        mutated = copy.deepcopy(fixture)
        mutated['rows'][0]['allow_hint'] = 'yes'
        self.assertIn('reunion.evidence',
                      self._checks(reunion_evidence_errors(mutated)))
        for key in ('id', 'journey', 'presence', 'knowledge',
                    'prior_use'):
            malformed = copy.deepcopy(fixture)
            malformed['rows'][0][key] = []
            self.assertTrue(any(
                'must be strings' in msg
                for _, _, msg in reunion_evidence_errors(malformed)))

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
        self.assertEqual(len(live),32)
        self.assertEqual(live[4:],templates['rows'])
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


    def test_canon_ownership_addition_and_mutations(self):
        import copy
        fixture = self._load('canon_ownership.v1.json')
        seed = json.loads((ROOT / 'assets/seed.json').read_text(
            encoding='utf-8'))
        seed_ids = {n['npc_id'] for n in seed['npcs']}
        self.assertEqual(
            canon_ownership_errors(fixture, seed_ids, {}), [])
        self.assertEqual(fixture['counts']['canon_npcs'], 29)
        self.assertEqual(fixture['counts']['items'], 101)
        self.assertTrue(all(len(x['enhancements']) == 3
                            for x in fixture['items']))
        # Prequel iconic re-tier below S fails (Naboo gown rule).
        mutated = copy.deepcopy(fixture)
        gown = next(x for x in mutated['items']
                    if x['item_id'] == 'CLO-6034')
        gown['tier'] = 'A'
        self.assertIn('canon.ownership', self._checks(
            canon_ownership_errors(mutated, seed_ids, {})))
        # Dropping an owner enhancement fails.
        mutated = copy.deepcopy(fixture)
        mutated['items'][0]['enhancements'] = \
            mutated['items'][0]['enhancements'][:2]
        self.assertIn('canon.ownership', self._checks(
            canon_ownership_errors(mutated, seed_ids, {})))
        # Owner set missing an item / attunement fails.
        mutated = copy.deepcopy(fixture)
        mutated['owner_sets'][0]['item_ids'] = \
            mutated['owner_sets'][0]['item_ids'][:1]
        mutated['owner_sets'][0]['set_bonus']['attunement_token'] = ''
        self.assertIn('canon.ownership', self._checks(
            canon_ownership_errors(mutated, seed_ids, {})))
        # Canon item in a banned surface fails.
        self.assertIn('canon.ownership', self._checks(
            canon_ownership_errors(
                fixture, seed_ids,
                {'vendor_stock.v1.json': 'CLO-6034'})))
        # Black-market listing without provenance cannot be valid.
        mutated = copy.deepcopy(fixture)
        mutated['black_market_cases'][1]['valid'] = True
        self.assertIn('canon.ownership', self._checks(
            canon_ownership_errors(mutated, seed_ids, {})))
        # Future item unlocked fails.
        mutated = copy.deepcopy(fixture)
        future = next(x for x in mutated['items']
                      if x['existence_status'] == 'not_yet_created')
        future['acquisition'] = 'owner_bound'
        self.assertIn('canon.ownership', self._checks(
            canon_ownership_errors(mutated, seed_ids, {})))



    def test_old_republic_gate_loot_and_mutations(self):
        # A-027: 44 OR canon items, priceless, A/S/EX unique gate loot.
        import copy
        fixture = self._load('old_republic_gate_loot.v1.json')
        self.assertEqual(old_republic_gate_loot_errors(fixture), [])
        self.assertEqual(len(fixture['items']), 44)
        mutations = [
            lambda f: f['items'][0].update(tier='A'),
            lambda f: f['items'][0].update(price_band='luxury'),
            lambda f: f['items'][0].update(vendor_price=50000),
            lambda f: f['items'][0].update(unique_quantity=2),
            lambda f: f['items'][0]['gate_loot'].update(
                ranks=['B', 'A', 'S']),
            lambda f: f['items'][0]['gate_loot'].update(
                base_weight={'A': 3, 'S': 2, 'EX': 1}),
            lambda f: f['items'][0]['gate_loot'].update(
                unique_draw=False),
            lambda f: f['items'][0].update(
                forbidden_paths=['vendor_stock']),
            lambda f: f['items'][0]['black_market'].update(heat=2),
            lambda f: f.update(items=f['items'][:-1]),
        ]
        for mutate in mutations:
            mutated = copy.deepcopy(fixture)
            mutate(mutated)
            self.assertIn('old_republic.gate_loot', self._checks(
                old_republic_gate_loot_errors(mutated)))
        # OR item leaking into a forbidden surface fails.
        leak = {'vendor_stock': fixture['items'][0]['item_id']}
        self.assertIn('old_republic.gate_loot', self._checks(
            old_republic_gate_loot_errors(fixture, leak)))

    def test_careers_martial_addition_and_mutations(self):
        fixture = self._load('careers_martial.v1.json')
        self.assertEqual(careers_martial_errors(fixture), [])
        self.assertEqual(len(fixture['rows']), 7)
        self.assertEqual(sum(len(r['jobs']) for r in fixture['rows']),
                         84)
        mutations = []
        m = json.loads(json.dumps(fixture)); m['rows'] = m['rows'][:6]
        mutations.append(m)
        m = json.loads(json.dumps(fixture))
        m['rows'][0]['jobs'] = m['rows'][0]['jobs'][:11]
        mutations.append(m)
        m = json.loads(json.dumps(fixture))
        m['rows'][1]['ranks'][4]['standing_gate'] = 81
        mutations.append(m)
        m = json.loads(json.dumps(fixture))
        m['rows'][2]['gear_progression'][0]['tier'] = 'S'
        mutations.append(m)
        m = json.loads(json.dumps(fixture))
        m['rows'][3]['danger']['heat'] = 'heat rises'
        mutations.append(m)
        m = json.loads(json.dumps(fixture))
        m['rows'][4]['jobs'][0]['sponsor_faction'] = 'EMPI'
        mutations.append(m)
        m = json.loads(json.dumps(fixture))
        m['rows'][5]['fantasy'] += ' Edge of the Empire'
        mutations.append(m)
        for mutated in mutations:
            self.assertIn('careers.martial',
                          self._checks(
                              careers_martial_errors(mutated)))


    def test_careers_civilian_combos_addition_and_mutations(self):
        import copy
        civ = json.loads((ROOT / 'test/fixtures/careers_civilian.v1.json')
                         .read_bytes())
        com = json.loads((ROOT / 'test/fixtures/careers_combos.v1.json')
                         .read_bytes())
        self.assertEqual(careers_civilian_errors(civ), [])
        self.assertEqual(careers_combos_errors(com), [])
        self.assertEqual(sum(len(r['jobs']) for r in civ['rows']), 120)
        self.assertEqual(com['pair_counts'],
                         {'paths': 18, 'pairs_total': 153,
                          'signature': 44, 'generic': 109})
        mutations = [
            (civ, careers_civilian_errors,
             lambda m: m['rows'].pop()),
            (civ, careers_civilian_errors,
             lambda m: m['rows'][0]['jobs'].pop()),
            (civ, careers_civilian_errors,
             lambda m: m['rows'][0]['ranks'][0].update(
                 gear_ids=['ART-0001', 'CLO-6036'])),
            (civ, careers_civilian_errors,
             lambda m: m['flagged_additions'].clear()),
            (com, careers_combos_errors,
             lambda m: m['rows'].pop()),
            (com, careers_combos_errors,
             lambda m: m['rows'][0].update(pair=['pilot', 'pilot'])),
            (com, careers_combos_errors,
             lambda m: m.update(pair_counts={
                 'paths': 18, 'pairs_total': 153,
                 'signature': 1, 'generic': 152})),
            (com, careers_combos_errors,
             lambda m: m['rules'].update(force_rule='grants it')),
        ]
        for fixture, fn, mutate in mutations:
            broken = copy.deepcopy(fixture)
            mutate(broken)
            self.assertTrue(fn(broken), 'mutation must bite')


    def test_unowned_duelist_path_cannot_substitute_another_career(self):
        data = self._load('careers_combos.v1.json')
        data['canonical_paths'][12]['target'] = 'mandalorian_warrior'
        self.assertTrue(careers_combos_errors(data))

    def test_gear_browser_addition_and_mutations(self):
        # A-024: gear dataset + loot pools baked in beside the
        # NPC/Gate generator. Pin-agnostic: stamp counts/revision/sha
        # drive every expectation, so a re-pin stays green.
        import copy
        fixture = self._load('gear_browser.v1.json')
        stamp = self._load('sheet_export.stamp.json')
        export = self._load('sheet_export.json')
        sheet_rows = {name: [dict(zip(hdr, row)) for row in rows]
                      for name, _tab, hdr, rows in export['sheets']}
        self.assertEqual(
            gear_browser_errors(fixture, stamp, sheet_rows), [])
        self.assertEqual(fixture['counts']['sheets'],
                         stamp['sheets'])
        canonical = json.dumps(
            gear_browser_expected(stamp, sheet_rows),
            indent=1, ensure_ascii=False) + '\n'
        self.assertEqual(
            canonical,
            (ROOT / 'test/fixtures/gear_browser.v1.json').read_text(
                encoding='utf-8'))
        # A stale pin reference fails.
        mutated = copy.deepcopy(fixture)
        mutated['meta']['input']['sha256'] = '0' * 64
        self.assertIn('gear.browser', self._checks(
            gear_browser_errors(mutated, stamp, sheet_rows)))
        # A dropped dataset row fails the stamp count.
        mutated = copy.deepcopy(fixture)
        mutated['sheets']['SGR_Weapons'].pop()
        self.assertIn('gear.browser', self._checks(
            gear_browser_errors(mutated, stamp, sheet_rows)))
        # A named/legendary row in the default pool fails: unique
        # loot stays hand-placed, as in the gate loot pools.
        named = next(
            {'sheet': sheet, 'id': row['ID']}
            for sheet, rows in sheet_rows.items()
            for row in rows
            if 'legendary' in (row.get('Tags') or '').split('|'))
        mutated = copy.deepcopy(fixture)
        mutated['loot_roll']['pools']['default'].append(named)
        self.assertIn('gear.browser', self._checks(
            gear_browser_errors(mutated, stamp, sheet_rows)))
        # A wrong-tier pool entry fails: tier pools are exact.
        mutated = copy.deepcopy(fixture)
        mutated['loot_roll']['pools']['by_tier']['E'].append(
            mutated['loot_roll']['pools']['by_tier']['S'][0])
        self.assertIn('gear.browser', self._checks(
            gear_browser_errors(mutated, stamp, sheet_rows)))
        # A dangling pool entry fails.
        mutated = copy.deepcopy(fixture)
        mutated['loot_roll']['pools']['default'].append(
            {'sheet': 'SGR_Weapons', 'id': 'WPN-9999'})
        self.assertIn('gear.browser', self._checks(
            gear_browser_errors(mutated, stamp, sheet_rows)))
        # A tampered dataset cell fails verbatim regeneration.
        mutated = copy.deepcopy(fixture)
        mutated['sheets']['SGR_Armor'][0]['Name'] = 'Tampered'
        self.assertIn('gear.browser', self._checks(
            gear_browser_errors(mutated, stamp, sheet_rows)))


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


class SourcingFixtureTests(unittest.TestCase):
    """A-024 additions pass; each mutation must bite.

    Canonical resolution runs when the pinned sheet export carries
    the post-#54 counts (merge order: after #54); before that the
    internal checks run and the mutations below still bite on
    counts, floors, legality and coverage.
    """

    def _fixtures(self):
        return {name: json.loads(
            (ROOT / 'test/fixtures' / (name + '.json'))
            .read_text(encoding='utf-8'))
            for name in SOURCING_FIXTURES}

    def _canon(self):
        export = json.loads(
            (ROOT / 'test/fixtures/sheet_export.json')
            .read_text(encoding='utf-8'))
        sheet_rows = {n: [dict(zip(hdr, row)) for row in rows]
                      for n, _tab, hdr, rows in export['sheets']}
        if not all(len(sheet_rows.get(n, [])) >= count
                   for n, count in SOURCING_CANON_COUNTS.items()):
            return None, None
        canon, recipes = {}, {}
        for sheet, rows in sheet_rows.items():
            if sheet == 'SGR_Crafting':
                recipes = {r['RecipeID']: r['ItemID'] for r in rows}
                continue
            for r in rows:
                if 'ID' in r and 'Name' in r:
                    canon[r['ID']] = {
                        'name': r['Name'], 'tier': r.get('Tier'),
                        'sheet': sheet,
                        'tags': [t for t in r.get('Tags', '').split('|')
                                 if t]}
        registry = json.loads(
            (ROOT / 'assets/gear_registry.json')
            .read_text(encoding='utf-8'))
        for entry in registry.get('gear', {}).values():
            if entry.get('id') in canon:
                canon[entry['id']]['rarity'] = entry.get('rarity')
        if canon is not None:
            # Resolve the proposed placements against the full A-023 roster.
            # The older five sample rows are archival browser input only.
            for key in list(canon):
                if canon[key]['sheet'] == 'SGR_Sith_Artifacts':
                    del canon[key]
            roster = json.loads((ROOT / 'test/fixtures/artifact_provenance.v2.json').read_text(encoding='utf-8'))
            for artifact in roster['rows']:
                canon[artifact['id']] = dict(name=artifact['name'], tier=artifact['tier'],
                                              sheet='SGR_Sith_Artifacts', tags=[])
        return canon, recipes

    def test_sourcing_addition_and_mutations(self):
        import copy
        fx = self._fixtures()
        canon, recipes = self._canon()
        seed = json.loads((ROOT / 'assets/seed.json')
                          .read_text(encoding='utf-8'))
        loc_ids = {row['location_id'] for row in seed['locations']}
        self.assertEqual(
            sourcing_errors(fx, canon, recipes, loc_ids), [])
        pools = fx['gate_loot_pools.idkeyed.v1']['pools']
        self.assertEqual(sum(len(e) for roles in pools.values()
                             for e in roles.values()), 1515)
        self.assertEqual(len(fx['starting_kits.v1']['kits']), 48)
        self.assertEqual(
            len(fx['faction_role_loadouts.v1']['loadouts']), 96)
        self.assertEqual(
            len(fx['enemy_family_drops.v1']['families']), 59)
        self.assertEqual(
            len(fx['artifact_placement.v1']['rows']), 75)
        self.assertEqual(len(fx['mod_acquisition.v1']['rows']), 107)

        def mutated(fn):
            bad = copy.deepcopy(fx)
            fn(bad)
            return sourcing_errors(bad, canon, recipes, loc_ids)

        self.assertIsNotNone(canon)
        def check_issue(change, text):
            failures = mutated(change)
            self.assertTrue(any(text in message for _, _, message in failures), failures[:3])
        for iid, reason in [('WPN-9999', 'orphan ID'), ('WPN-1019', 'named/S-tier')]:
            check_issue(lambda f: f['vendor_stock.v1']['profiles'][0]['pool']['weapons']
                        .__setitem__(0, iid), reason)
        check_issue(lambda f: f['gate_loot_pools.idkeyed.v1']['pools']['A']['Elite']
                    .__setitem__(0, dict(name='Amphistaff', id='WPN-2041', weight=10)),
                    'named/legendary')
        def counterfeit(f):
            row = next(r for r in f['mod_acquisition.v1']['rows'] if r['id']=='WVM-0014')
            row.update(legendary=False, vendor_allowed=True, sources=['vendor_open'])
        check_issue(counterfeit, 'disagrees with canonical tags')
        check_issue(counterfeit, 'is not loot-only')
        def swapped(f):
            a,b = [r for r in f['mod_acquisition.v1']['rows'] if r['recipe_id']][:2]
            a['recipe_id'], b['recipe_id'] = b['recipe_id'], a['recipe_id']
        check_issue(swapped, 'wrong output')
        self.assertTrue(mutated(lambda f: f['gate_loot_pools.idkeyed.v1']
                        ['pools']['E'].__setitem__(
                            'Hunter',
                            f['gate_loot_pools.idkeyed.v1']
                            ['pools']['E']['Hunter'][:19])))
        # Kit legality: orphan hand item, two-handed pair, and a
        # starting kit stripped of consumables fail.
        self.assertTrue(mutated(lambda f: f['starting_kits.v1']
                        ['kits'][0]['hands'][0]
                        .update(item_id='WPN-9999')))
        def two_handed_pair(f):
            kit = f['starting_kits.v1']['kits'][0]
            kit['hands'].append(dict(kit['hands'][0],
                                     item_id='WPN-2014',
                                     equip_slot='two_handed'))
        self.assertTrue(mutated(two_handed_pair))
        self.assertTrue(mutated(lambda f: f['starting_kits.v1']
                        ['kits'][0].update(consumables=[])))
        # Coverage: dropped artifact row and bad placement LOC fail.
        self.assertTrue(mutated(lambda f: f['artifact_placement.v1']
                        ['rows'].pop()))
        self.assertTrue(mutated(lambda f: f['artifact_placement.v1']
                        ['rows'][0].update(loc_id='LOC999')))
        # Legendary mod made vendor stock fails.
        def legendary_mod_vendor(f):
            for row in f['mod_acquisition.v1']['rows']:
                if row['legendary']:
                    row.update(sources=['vendor_open'],
                               vendor_allowed=True)
        self.assertTrue(mutated(legendary_mod_vendor))
        # Family drop weights and quest band tier drift fail.
        self.assertTrue(mutated(lambda f: f['enemy_family_drops.v1']
                        ['families'][0]['drops'][0].update(weight=39)))
        self.assertTrue(mutated(lambda f: f['quest_reward_bands.v1']
                        ['bands'][0]['items'][0].update(tier='S')))





class AccordHeatTests(unittest.TestCase):
    """A-028 mutation tests: each break must bite."""

    def _fixture(self):
        return json.loads((ROOT / 'test/fixtures/accord_heat.v1.json')
                          .read_text())

    def test_fixture_clean(self):
        self.assertEqual(accord_heat_errors(self._fixture()), [])

    def test_priceless_heat_and_provenance(self):
        for field, bad in [('heat', 4), ('heat', 50), ('requires_provenance_event', False),
                           ('aegis_flag', False), ('price_band', 'ordinary')]:
            doc = json.loads((ROOT / 'test/fixtures/old_republic_gate_loot.v1.json').read_bytes())
            doc['items'][0]['black_market'][field] = bad
            self.assertTrue(any('priceless resale' in msg for _, _, msg in
                                old_republic_gate_loot_errors(doc)))

    def test_band_gap_bites(self):
        fixture = self._fixture()
        fixture['bands'][3]['high'] = 43
        self.assertTrue(accord_heat_errors(fixture))

    def test_decay_acceleration_bites(self):
        fixture = self._fixture()
        fixture['bands'][6]['decay_per_hour_los_broken'] = 9
        self.assertTrue(accord_heat_errors(fixture))

    def test_golden_drift_bites(self):
        fixture = self._fixture()
        fixture['golden_cases'][0]['expected_heat'] += 1
        self.assertTrue(accord_heat_errors(fixture))

    def test_unwitnessed_heat_bites(self):
        fixture = self._fixture()
        case = next(c for c in fixture['golden_cases']
                    if c['witness'] is None)
        case['expected_heat'] = 10
        case['expected_band'] = 'inquiry'
        self.assertTrue(accord_heat_errors(fixture))

    def test_floor_removal_bites(self):
        fixture = self._fixture()
        fixture['formula']['floors'] = {}
        self.assertTrue(accord_heat_errors(fixture))

    def test_custody_floor_off_scale_bites(self):
        fixture = self._fixture()
        fixture['offenses'][0]['custody_floor'] = 'maximum'
        self.assertTrue(accord_heat_errors(fixture))

    def test_source_title_bites(self):
        fixture = self._fixture()
        fixture['meta']['purpose'] += ' gta'
        self.assertTrue(accord_heat_errors(fixture))

class BountyHuntingTests(unittest.TestCase):
    def _fixture(self):
        return json.loads((ROOT / 'test/fixtures/bounty_hunting.v1.json')
                          .read_text(encoding='utf-8'))

    def test_fixture_clean(self):
        self.assertEqual(bounty_hunting_errors(self._fixture()), [])

    def test_alive_premium_removal_bites(self):
        fixture = self._fixture()
        fixture['payout_bands'][2]['alive_mult'] = 1.0
        self.assertTrue(bounty_hunting_errors(fixture))

    def test_band_monotonicity_bites(self):
        fixture = self._fixture()
        fixture['payout_bands'][3]['dead_low'] = 100
        self.assertTrue(bounty_hunting_errors(fixture))

    def test_contract_coverage_bites(self):
        fixture = self._fixture()
        fixture['contracts'] = [c for c in fixture['contracts']
                                if c['terms'] != 'retrieval']
        self.assertTrue(bounty_hunting_errors(fixture))

    def test_contract_base_outside_band_bites(self):
        fixture = self._fixture()
        fixture['contracts'][0]['base_credits'] = 99999
        self.assertTrue(bounty_hunting_errors(fixture))

    def test_heat_band_drift_bites(self):
        fixture = self._fixture()
        fixture['heat_reference']['bands'][3] = 'wanted_badly'
        self.assertTrue(bounty_hunting_errors(fixture))

    def test_item_price_outside_anchor_bites(self):
        fixture = self._fixture()
        fixture['item_catalog'][0]['price_credits'] = 99999
        self.assertTrue(bounty_hunting_errors(fixture))

    def test_counter_ref_bites(self):
        fixture = self._fixture()
        fixture['target_generation']['traits_counters'][0]['counter_item'] = 'CLO-0000'
        self.assertTrue(bounty_hunting_errors(fixture))

    def test_golden_drift_bites(self):
        fixture = self._fixture()
        fixture['golden_cases'][0]['expected_net'] += 1
        self.assertTrue(bounty_hunting_errors(fixture))

    def test_exercise_reward_word_bites(self):
        fixture = self._fixture()
        fixture['ambition_steps'][0]['exercise'] += ' for credits'
        self.assertTrue(bounty_hunting_errors(fixture))

    def test_source_title_bites(self):
        fixture = self._fixture()
        fixture['meta']['purpose'] += ' skyrim'
        self.assertTrue(bounty_hunting_errors(fixture))




class CareersForceTests(unittest.TestCase):
    """A-030: 4 Force paths x 5 ranks x 12 jobs; mutations bite."""

    def _fixture(self):
        return json.loads((ROOT / 'test/fixtures/careers_force.v1.json')
                          .read_text(encoding='utf-8'))

    def test_force_careers_clean(self):
        fixture = self._fixture()
        self.assertEqual(careers_force_errors(fixture), [])
        self.assertEqual(fixture['counts']['jobs'], 48)

    def test_mutations_bite(self):
        import copy
        cases = []
        f = self._fixture(); f['paths'] = f['paths'][:3]
        cases.append(('dropped path', f))
        f = self._fixture(); f['paths'][0]['jobs'].pop()
        cases.append(('dropped job', f))
        f = self._fixture()
        f['paths'][0]['jobs'][0]['loc_id'] = 'LOC032'
        cases.append(('hidden site job', f))
        f = self._fixture()
        f['paths'][1]['ability_synergies'][0]['frc'] = 'FRC-0071'
        cases.append(('not-learnable synergy', f))
        f = self._fixture()
        f['paths'][1]['gear_progression'][0]['tier'] = 'S'
        cases.append(('S canon gear in progression', f))
        f = self._fixture()
        f['paths'][2]['corruption_rule'] = 'automatic_for_sith'
        cases.append(('automatic corruption', f))
        f = self._fixture()
        f['paths'][3]['jobs'][0]['payout_token'] = '500 credits'
        cases.append(('invented payout number', f))
        f = self._fixture()
        f['paths'][0]['fantasy'] += ' pure magic'
        cases.append(('canon wording', f))
        f = self._fixture(); f['counts']['jobs'] = 47
        cases.append(('counts drift', f))
        for label, mutated in cases:
            with self.subTest(label=label):
                self.assertTrue(careers_force_errors(
                    copy.deepcopy(mutated)), label)



class CareersSocialTest(unittest.TestCase):
    """A-033 social careers fixture + mutation tests."""

    def _fixture(self):
        return json.loads((ROOT / 'test/fixtures/careers_social.v1.json')
                          .read_bytes())

    def test_fixture_clean_and_counts(self):
        fixture = self._fixture()
        self.assertEqual(careers_social_errors(fixture), [])
        self.assertEqual([r['id'] for r in fixture['rows']],
                         ['entertainer', 'gambler', 'dancer', 'companion'])
        self.assertEqual(sum(len(r['jobs']) for r in fixture['rows']), 48)
        self.assertEqual(sum(len(r['specializations'])
                             for r in fixture['rows']), 20)

    def test_mutations_bite(self):
        import copy
        mutations = [
            lambda m: m['rows'].pop(),
            lambda m: m['rows'][0]['jobs'].pop(),
            lambda m: m['rows'][1]['ranks'][0].update(
                gear_ids=['ART-0001', 'CLO-6110']),
            lambda m: m['rows'][2].update(attributes=['AGI']),
            lambda m: m.update(consent_doctrine={}),
            lambda m: m['consent_doctrine'].update(adults_only=False),
            lambda m: m['combo_extension'].update(added_pairs=86),
            lambda m: m['combo_extension']['signature_pairs'][0].update(
                pair=['gambler', 'absent']),
            lambda m: m.pop('rows'),
            lambda m: m['gambling_system'].update(games=['sabacc']),
            lambda m: m['rows'][3]['economy'].update(
                income_credits_by_rank=[[5, 1]] * 5),
            lambda m: m['rows'][0].update(
                fantasy='magic ' + m['rows'][0]['fantasy']),
        ]
        for mutate in mutations:
            fixture = copy.deepcopy(self._fixture())
            mutate(fixture)
            self.assertTrue(careers_social_errors(fixture))



class TraitEvidencePursuitTests(unittest.TestCase):
    """D-014 evidence scenarios (36) + D-013 pursuit decisions (18)."""

    def _load(self, name):
        path = (Path(__file__).resolve().parents[1]
                / 'test' / 'fixtures' / name)
        return json.loads(path.read_text(encoding='utf-8'))

    def test_fixtures_clean(self):
        self.assertEqual(
            trait_evidence_errors(self._load('trait_evidence.v1.json')), [])
        self.assertEqual(
            pursuit_decisions_errors(self._load('pursuit_decisions.json')),
            [])

    def test_trait_evidence_mutations_bite(self):
        import copy
        mutations = [
            lambda m: m['rows'].pop(),
            lambda m: m['rows'][0].update(**{'class': 'near_miss'}),
            lambda m: m['rows'][1].update(id='TE001'),
            lambda m: m['rows'][0].update(trait_ref='TR9999'),
            lambda m: m['rows'][0].update(expected='no_credit'),
            lambda m: m['rows'][0].update(forbidden=[]),
        ]
        for mutate in mutations:
            fixture = copy.deepcopy(self._load('trait_evidence.v1.json'))
            mutate(fixture)
            self.assertTrue(trait_evidence_errors(fixture))

    def test_pursuit_mutations_bite(self):
        import copy
        mutations = [
            lambda m: m['rows'].pop(),
            lambda m: m['rows'][0]['allowed'].append('pursue'),
            lambda m: m['rows'][2]['allowed'].append('attack'),
            lambda m: m['rows'][3]['forbidden'].remove('teleport'),
            lambda m: m['rows'][1].update(route='open'),
            lambda m: m['rows'][0].update(motive='oppose'),
        ]
        for mutate in mutations:
            fixture = copy.deepcopy(self._load('pursuit_decisions.json'))
            mutate(fixture)
            self.assertTrue(pursuit_decisions_errors(fixture))



class TraitDepthTests(unittest.TestCase):
    """A-035 trait depth fixture (trait.depth.v1)."""

    def _load(self):
        path = (Path(__file__).resolve().parents[1]
                / 'test' / 'fixtures' / 'trait_depth.v1.json')
        return json.loads(path.read_text(encoding='utf-8'))

    def test_fixture_clean(self):
        self.assertEqual(trait_depth_errors(self._load()), [])

    def test_mutations_bite(self):
        import copy
        mutations = [
            lambda m: m['card_depth'].pop(),
            lambda m: m['card_depth'][0].update(reaction_tags='intel|intel'),
            lambda m: m.update(revision='pilot_b'),
            lambda m: m['card_depth'][0].update(paired_cost_or_edge=''),
            lambda m: [r.update(paired_kind='cost')
                       for r in m['card_depth']
                       if r['source'] == 'burden'],
            lambda m: m['card_depth'][4].update(opposite_ref='TR0010'),
            lambda m: m['identity_traits'][0].update(
                chosen_or_earned=False),
            lambda m: m['career_affinities'][0].update(
                affinity_refs=['TR0003', 'TR0003']),
            lambda m: m['flaw_offers'][0].update(
                decline_effect='strain'),
            lambda m: m['burden_depth'][0].update(
                complication_refs=['BC9999', 'BC0002']),
            lambda m: m['synergy_rules'][0].update(left_ref='TR9999'),
            lambda m: m['synergy_rules'][0].update(percent_delta=9),
            lambda m: m['evolution'][2].update(evidence_threshold=1),
            lambda m: m['attunements'][0].update(
                counts_toward_cap=False),
            lambda m: m['force_modifiers'][0].update(
                grants_ability=True),
            lambda m: m['cap_proposal'].update(
                hard_ceiling_percent=35),
            lambda m: m['narrator_cards'][0].update(
                show='Counts 3 seals aloud'),
            lambda m: m['narrator_cards'][0].update(
                react='Magic fills the room'),
            lambda m: m['respec_routes'][0].update(corruption_delta=1),
            lambda m: m['npc_reactions'][0].update(
                archetype='law_accord2'),
            lambda m: m['accord_heat_rules'][0].update(delta=3),
            lambda m: m['background_depth'][0].update(will_not=''),
        ]
        for mutate in mutations:
            fixture = copy.deepcopy(self._load())
            mutate(fixture)
            self.assertTrue(trait_depth_errors(fixture))



class LocalLeadInterventionTests(unittest.TestCase):
    """D-015 local leads + public cost cases and mutation tests."""

    def _load(self, stem):
        return json.loads((ROOT / f'test/fixtures/{stem}.json')
                          .read_bytes())

    def test_fixtures_clean_and_counts(self):
        leads = self._load('local_leads.v1')
        self.assertEqual(local_leads_errors(leads), [])
        self.assertEqual(len(leads['rows']), 24)
        states = {}
        for row in leads['rows']:
            states[row['expected']] = states.get(row['expected'], 0) + 1
        self.assertEqual(states, {'waiting': 4, 'searching': 3,
                                  'window': 3, 'missed': 3, 'met': 3,
                                  'abandoned': 3, 'expired': 3,
                                  'quiet': 2})
        costs = self._load('intervention_time.v1')
        self.assertEqual(intervention_time_errors(costs), [])
        self.assertEqual(len(costs['rows']), 12)
        self.assertEqual({r['template'] for r in costs['rows']},
                         {'PE001', 'PE002', 'PE003', 'PE004'})
        self.assertEqual(sum(r['expectedMinutes'] is None
                             for r in costs['rows']), 4)

    def test_lead_mutations_bite(self):
        import copy
        mutations = [
            lambda m: m['rows'].pop(),
            lambda m: m['rows'][0].update(expected='window'),
            lambda m: m['rows'][7].update(minutes=49),
            lambda m: m['rows'][9].update(expected='window'),
            lambda m: m['rows'][13].update(basis='witnessed'),
            lambda m: m['rows'][16].update(site='same'),
            lambda m: m['rows'][19].update(minutes=1439),
            lambda m: m['rows'][22].update(goal='VERIFY_CLAIMS'),
            lambda m: m['rows'][1].update(duty='training'),
            lambda m: m['rows'][2].update(goal='TELEPORT'),
            lambda m: m['rows'][3].update(minutes=-1),
            lambda m: m.update(schema='local.leads.v2'),
        ]
        for mutate in mutations:
            fixture = copy.deepcopy(self._load('local_leads.v1'))
            mutate(fixture)
            self.assertTrue(local_leads_errors(fixture))

    def test_cost_mutations_bite(self):
        import copy
        mutations = [
            lambda m: m['rows'].pop(),
            lambda m: m['rows'][1].update(expectedMinutes=4),
            lambda m: m['rows'][2].update(expectedMinutes=3),
            lambda m: m['rows'][4].update(expectedMinutes=2),
            lambda m: m['rows'][6].update(template='PE004'),
            lambda m: m['rows'][9].update(expectedMinutes=None),
            lambda m: m['rows'][10].update(social=3),
            lambda m: m['rows'][0].update(remaining=3),
            lambda m: m['rows'][3].update(engineering=-1),
            lambda m: m['rows'][5].update(expectedMinutes=2),
            lambda m: m.update(source='tools/pursuits.py'),
        ]
        for mutate in mutations:
            fixture = copy.deepcopy(self._load('intervention_time.v1'))
            mutate(fixture)
            self.assertTrue(intervention_time_errors(fixture))



    def test_mutate_every_case(self):
        for stem, validator in [('local_leads.v1', local_leads_errors),
                                ('intervention_time.v1', intervention_time_errors)]:
            fixture=self._load(stem)
            for row in fixture['rows']:
                with self.subTest(key=row['id']):
                    row['id'], saved = 'bad', row['id']
                    self.assertTrue(validator(fixture))
                    row['id']=saved



class ClassUniqueTlcTests(unittest.TestCase):
    """A-043 class TLC, unique group (class.unique.tlc.v1)."""

    def _load(self):
        path = (Path(__file__).resolve().parents[1]
                / 'test' / 'fixtures' / 'class_unique_tlc.v1.json')
        return json.loads(path.read_text(encoding='utf-8'))

    def test_fixture_clean_and_counts(self):
        fixture = self._load()
        self.assertEqual(class_unique_tlc_errors(fixture), [])
        self.assertEqual(fixture['counts'], {
            'classes': 3, 'ranks': 18, 'specializations': 12,
            'seed_jobs': 36, 'narrator_cards': 24, 'ambition_steps': 18,
            'path_combos': 33, 'trait_affinities': 24, 'rival_hooks': 18,
            'danger_states': 18, 'gear_tier_rows': 18,
            'frc_synergy_rows': 27})

    def test_mutations_bite(self):
        import copy
        mutations = [
            lambda m: m.update(schema='class.unique.tlc.v0'),
            lambda m: m['invariants'].update(automatic_corruption=True),
            lambda m: m['classes'][0].update(name='Wartime Daughter'),
            lambda m: m['classes'][2].update(
                description_status='nathan_verbatim'),
            lambda m: m['classes'][0]['consent_agency'].update(
                romance_label=True),
            lambda m: m['classes'][0]['consent_agency'].update(
                refusal_final=False),
            lambda m: m['classes'][0]['entry'].update(unlock='default'),
            lambda m: m['classes'][1]['ranks'][3].update(standing_min=49),
            lambda m: m['classes'][1]['specializations'].pop(),
            lambda m: m['classes'][0]['frc_synergies'][0].update(
                learned=True),
            lambda m: m['classes'][1]['frc_synergies'][0].update(
                ability_id='FRC-0071', alignment='Dark'),
            lambda m: [r.update(alignment='Universal')
                       for r in m['classes'][1]['frc_synergies']
                       if r['alignment'] == 'Dark'],
            lambda m: m['classes'][2]['gear_progression'][5].update(
                item_refs=[{'item_id': 'WPN-1004', 'tier': 'S'}]),
            lambda m: m['classes'][2]['gear_progression'][0][
                'item_refs'][0].update(tier='D'),
            lambda m: m['classes'][0]['seed_jobs'][0].update(
                base_credits=99999),
            lambda m: m['classes'][0]['seed_jobs'][0].update(
                location_id='LOC032'),
            lambda m: m['classes'][1]['seed_jobs'][0].update(
                consent_guard='fees_buy_consent'),
            lambda m: m['classes'][1]['narrator_cards'][0].update(
                never=['no_hidden_modifiers']),
            lambda m: m['classes'][2]['ambition_steps'][0].update(
                exercise='Earn credits for the drill'),
            lambda m: m['classes'][2]['path_combos'][0].update(
                signature_perk_ref='PRK-SIG-CLS-15-PTH-02'),
            lambda m: m['classes'][0]['trait_affinities'][0].update(
                trait_id='TR999'),
            lambda m: m['classes'][1]['corruption_attunement'].update(
                automatic_corruption=True),
            lambda m: m['classes'][2]['corruption_attunement'].update(
                provenance_only=False),
            lambda m: m['counts'].update(seed_jobs=35),
            lambda m: m['classes'][1]['identity'].update(
                fantasy='A magic walker between orders'),
        ]
        for mutate in mutations:
            fixture = copy.deepcopy(self._load())
            mutate(fixture)
            self.assertTrue(class_unique_tlc_errors(fixture))


class TableManifestTests(unittest.TestCase):
    """A-038 table manifest (table.manifest.v1)."""

    def _load(self):
        path = (Path(__file__).resolve().parents[1]
                / 'test' / 'fixtures' / 'table_manifest.v1.json')
        return json.loads(path.read_text(encoding='utf-8'))

    def test_fixture_clean(self):
        fixture = self._load()
        from cross_reference import manifest_files
        existing = manifest_files(Path(__file__).resolve().parents[1], fixture)
        self.assertEqual(table_manifest_errors(fixture, existing), [])

    def test_mutations_bite(self):
        import copy
        mutations = [
            lambda m: m.update(schema='table.manifest.v0'),
            lambda m: m['domains'][0].update(tab='  '),
            lambda m: m['domains'][1].update(sheet_id=m['domains'][0]['sheet_id']),
            lambda m: m['domains'][0].update(rows_floor=True),
            lambda m: m['domains'][-1].update(canonical='tools/../AGENTS.md'),
            lambda m: m['domains'].append(dict(m['domains'][0])),
            lambda m: m['domains'][1].update(
                canonical=m['domains'][0]['canonical']),
            lambda m: m['domains'][0].update(kind='spreadsheet'),
            lambda m: m['domains'][0].update(sheet_id=''),
            lambda m: m['domains'][0].update(rows_floor=0),
            lambda m: m['domains'][0].update(csv_id=''),
            lambda m: m['domains'][0].update(sync=''),
            lambda m: [r.update(generator='')
                       for r in m['domains'] if r['kind'] == 'derived'],
            lambda m: [r.update(input='')
                       for r in m['domains'] if r['kind'] == 'derived'],
        ]
        for mutate in mutations:
            fixture = copy.deepcopy(self._load())
            mutate(fixture)
            existing = {row['canonical'] for row in fixture['domains']
                        if '/' in row['canonical']}
            self.assertTrue(table_manifest_errors(fixture, existing))
        fixture = self._load()
        self.assertTrue(table_manifest_errors(fixture, set()))



class CreationDefaultsTests(unittest.TestCase):
    """A-039 creation defaults (creation.defaults.v1)."""

    def _load(self):
        path = (Path(__file__).resolve().parents[1]
                / 'test' / 'fixtures' / 'creation_defaults.v1.json')
        return json.loads(path.read_text(encoding='utf-8'))

    def test_fixture_clean(self):
        self.assertEqual(creation_defaults_errors(self._load()), [])

    def test_mutations_bite(self):
        import copy
        mutations = [
            lambda m: m.update(schema='creation.defaults.v0'),
            lambda m: m['paths'][0]['hidden_modifiers'].update(STR=3),
            lambda m: m['paths'][10]['hidden_modifiers'].update(EMP=0),
            lambda m: m['paths'][0].update(modifiers_visible=True),
            lambda m: m['paths'][0].update(flavour='STR+2 forever'),
            lambda m: m['classes'][0].update(group='stealth'),
            lambda m: m['classes'][0].update(name='Renamed'),
            lambda m: m['classes'][0]['career_mapping'].append('nope'),
            lambda m: m['perks'].pop(),
            lambda m: m['perks'][0].update(name=m['perks'][1]['name']),
            lambda m: [x.update(path_id='PTH-02') for x in m['perks']
                       if x['id'] == 'PRK-SIG-CLS-01-PTH-01'],
            lambda m: m['perks'][0].update(flavour='Gain 5 power'),
            lambda m: m['perks'][0].update(hidden_modifiers={}),
            lambda m: m['perks'][0].update(hidden_modifiers={'STR': 9}),
            lambda m: m['perks'][0].update(hidden_risk='doom'),
            lambda m: m['choice_rules'].update(choose=3),
            lambda m: m['classes'][0].update(perk_pool=[]),
            lambda m: m.update(class_display_order=list(
                reversed(m['class_display_order']))),
            lambda m: m['classes'][-1].update(name='Renamed'),
            lambda m: m['classes'][12].update(description='Drifted.'),
        ]
        for mutate in mutations:
            fixture = copy.deepcopy(self._load())
            mutate(fixture)
            self.assertTrue(creation_defaults_errors(fixture))



class ClassTlcStealthSupportTests(unittest.TestCase):
    """A-042 class TLC stealth + support (class.tlc.stealth_support.v1)."""

    def _load(self):
        path = (Path(__file__).resolve().parents[1]
                / 'test' / 'fixtures' / 'class_tlc_stealth_support.v1.json')
        return json.loads(path.read_text(encoding='utf-8'))

    def test_fixture_clean(self):
        self.assertEqual(
            class_tlc_stealth_support_errors(self._load()), [])

    def test_mutations_bite(self):
        import copy
        mutations = [
            lambda m: m.update(schema='class.tlc.stealth_support.v0'),
            lambda m: m['classes'][0].update(name='Veiled Operative'),
            lambda m: m['classes'][0].update(description='Silent.'),
            lambda m: (m['classes'][1]['ranks'].pop(),
                       m['classes'][1]['ranks'].pop()),
            lambda m: m['classes'][2]['seed_jobs'].pop(),
            lambda m: m['classes'][2]['seed_jobs'][0].update(
                id=m['classes'][0]['seed_jobs'][0]['id']),
            lambda m: m['classes'][3]['path_combos'].pop(),
            lambda m: m['classes'][3]['path_combos'][0].update(path='Social'),
            lambda m: m['classes'][4]['force_synergies'][0].update(
                ability_id='FRC-0009'),
            lambda m: m['classes'][4]['gear_progression'].pop(),
            lambda m: m['classes'][5].update(mastery='Mastery +5 INT'),
            lambda m: m['classes'][5]['narrator_cards'].pop(),
            lambda m: m['classes'][0]['trait_affinities'].pop(),
            lambda m: m.update(counts={}),
            lambda m: m['classes'][1].update(identity='magic scout'),
            lambda m: m['classes'][2]['rivals'].pop(),
            lambda m: m['classes'][3]['core_loop']['verbs'].pop(),
            lambda m: m['classes'][4]['specializations'].pop(),
            lambda m: m['classes'][5]['ambition_steps'].pop(),
            lambda m: m['classes'][0]['entry']['routes'].pop(),
        ]
        for mutate in mutations:
            fixture = copy.deepcopy(self._load())
            mutate(fixture)
            self.assertTrue(class_tlc_stealth_support_errors(fixture))


class ClassesFrontlineTests(unittest.TestCase):
    """A-044: frontline class TLC + bounty gap-fill; mutations bite."""

    def _fixture(self):
        return json.loads((ROOT / 'test/fixtures/classes_frontline.v1.json')
                          .read_text(encoding='utf-8'))

    def test_fixture_clean(self):
        fixture = self._fixture()
        self.assertEqual(classes_frontline_errors(fixture), [])
        self.assertEqual(fixture['counts']['seed_jobs'], 60)
        self.assertEqual(fixture['counts']['ranks'], 30)
        self.assertEqual(fixture['counts']['path_combos'], 66)

    def test_mutations_bite(self):
        import copy
        mutations = [
            lambda f: f['classes'][0].update(name='Warpath Marauder'),
            lambda f: f['classes'][0].update(ranks=f['classes'][0]['ranks'][:4]),
            lambda f: f['classes'][1]['specializations'].pop(),
            lambda f: f['classes'][2]['jobs'].pop(),
            lambda f: [j.update(tier='E') for j in f['classes'][2]['jobs']],
            lambda f: f['classes'][3]['jobs'][0].update(location_id='LOC028'),
            lambda f: f['classes'][4]['narrator_cards'].pop(),
            lambda f: f['classes'][0]['path_combos'].pop(),
            lambda f: f['classes'][0]['path_combos'].reverse(),
            lambda f: f['classes'][1]['trait_affinities'].pop(),
            lambda f: f['classes'][3]['gear_progression'][5].update(
                item_refs=[{'item_id': 'WPN-1004', 'tier': 'S'}]),
            lambda f: f['classes'][0]['gear_progression'][0]['item_refs'][0].update(tier='A'),
            lambda f: f['classes'][0]['identity'].update(fantasy='Hits for 9 damage'),
            lambda f: f['classes'][0]['identity'].update(promise='Pure STR fantasy'),
            lambda f: f['classes'][4]['identity'].update(fantasy='Dark magic rises'),
            lambda f: f['classes'][2]['ambition_steps'][0].update(
                exercise='Drill for credits'),
            lambda f: f['classes'][1]['jobs'][0].update(
                id=f['classes'][0]['jobs'][0]['id']),
            lambda f: f['counts'].update(seed_jobs=59),
            lambda f: f['bounty_hunter_gap_fill'].update(path_combos=[]),
            lambda f: f['classes'][3]['frc_synergies'][0].update(
                ability_id='XXX-1'),
        ]
        for mutate in mutations:
            fixture = copy.deepcopy(self._fixture())
            mutate(fixture)
            self.assertTrue(classes_frontline_errors(fixture))



if __name__ == '__main__':
    unittest.main()
