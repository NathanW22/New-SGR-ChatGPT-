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
                             reunion_knowledge_errors,
                             reunion_knowledge_fixture,
                             SOURCING_CANON_COUNTS, SOURCING_FIXTURES,
                             sourcing_errors,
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
    """D-006/D-008/D-010 additions pass; each mutation must bite."""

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

        # Orphan / legendary vendor pool entries fail.
        self.assertTrue(mutated(lambda f: f['vendor_stock.v1']
                        ['profiles'][0]['pool']['weapons']
                        .append('WPN-9999')))
        self.assertTrue(mutated(lambda f: f['vendor_stock.v1']
                        ['profiles'][0]['pool']['weapons']
                        .append('WPN-1019')))
        # Named item pooled and a cell under the 20 floor fail.
        self.assertTrue(mutated(lambda f: f['gate_loot_pools.idkeyed.v1']
                        ['pools']['A']['Elite'].append(
                            {'name': 'Amphistaff', 'id': 'WPN-2041',
                             'weight': 10})))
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


if __name__ == '__main__':
    unittest.main()
