import copy
import json
import unittest
from pathlib import Path

import cross_reference
import trigger_automation

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = ROOT / 'test/fixtures'


def load(name):
    return json.loads((FIXTURES / name).read_text(encoding='utf-8'))


class TriggerAutomationTests(unittest.TestCase):
    """A-036: trigger automation suite beside the generators."""

    def setUp(self):
        self.fixture = load('trigger_automation.v1.json')

    def test_registry_complete(self):
        ids = [row['id'] for row in self.fixture['registry']]
        self.assertEqual(sorted(ids),
                         sorted(trigger_automation.AUTOMATIONS))
        self.assertEqual(len(ids), 10)

    def test_goldens_exact(self):
        self.assertEqual(len(self.fixture['golden_cases']), 20)
        for case in self.fixture['golden_cases']:
            self.assertEqual(
                trigger_automation.run(case['automation'],
                                       case['input']),
                case['expected'], case['id'])

    def test_idempotent_and_never_raises(self):
        for case in self.fixture['golden_cases']:
            first = trigger_automation.run(case['automation'],
                                           case['input'])
            second = trigger_automation.run(case['automation'],
                                            case['input'])
            self.assertEqual(first, second, case['id'])
        for junk in (None, [], {'heat': 'hot'}, {'equipped': [None]}):
            result = trigger_automation.run('heat_tick', junk)
            self.assertIn('flags', result)
        unknown = trigger_automation.run('nope', {})
        self.assertEqual(unknown['flags'][0]['kind'],
                         'unknown_automation')

    def test_unique_draw_retry_is_free(self):
        state = {'pool': ['A', 'B'], 'drawn_ids': ['A'],
                 'seed': 's', 'draw_id': 'd1',
                 'completed_draws': ['d1'], 'previous_item_id': 'A'}
        result = trigger_automation.run('unique_loot_draw', state)
        self.assertTrue(result['already_drawn'])
        self.assertEqual(result['item_id'], 'A')

    def test_validator_clean(self):
        self.assertEqual(
            cross_reference.trigger_automation_errors(self.fixture), [])

    def test_mutations_bite(self):
        mutations = []

        def mutate(fn):
            fixture = copy.deepcopy(self.fixture)
            fn(fixture)
            mutations.append(fixture)

        mutate(lambda f: f['registry'].pop())
        mutate(lambda f: f['registry'][0].update(mode='sometimes'))
        mutate(lambda f: f['registry'][0].update(
            failure_policy='block_gameplay'))
        mutate(lambda f: f['registry'][0].update(idempotent=False))
        mutate(lambda f: f['rejected'].clear())
        mutate(lambda f: f['golden_cases'].pop())
        mutate(lambda f: [c['expected'].update(heat=99)
                          for c in f['golden_cases']
                          if c['automation'] == 'heat_tick'])
        mutate(lambda f: [c['expected'].update(stage='touched')
                          for c in f['golden_cases']
                          if c['automation'] == 'corruption_tick'])
        mutate(lambda f: [c['expected'].update(tokens_saved=0)
                          for c in f['golden_cases']
                          if c['automation'] == 'context_assemble'])
        mutate(lambda f: [c['expected'].update(drawn_ids=[])
                          for c in f['golden_cases']
                          if c['automation'] == 'unique_loot_draw'
                          and c['expected']['item_id']])
        self.assertEqual(len(mutations), 10)
        for fixture in mutations:
            self.assertTrue(
                cross_reference.trigger_automation_errors(fixture))


if __name__ == '__main__':
    unittest.main()
