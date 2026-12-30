import 'dart:convert';
import 'dart:io';
import 'package:flutter_test/flutter_test.dart';
import 'package:star_gate_runner/core/action_director.dart';
import 'package:star_gate_runner/core/story_forge.dart';

/// 1.11 pressure fixtures (docs/parallel-development.md invitation).
/// The JSON pack is the contract: snapshots use only shapes the shipped
/// director and forge already read, and expectations pin ranking,
/// rejection and masking. Add a case there, not a new harness here.
void main() {
  final pack = jsonDecode(
      File('test/fixtures/pressure_cases.json').readAsStringSync()) as Map;
  final cases = (pack['cases'] as List).cast<Map>();

  test('fixture pack covers the invited pressure cases', () {
    expect(pack['schema'], 1);
    final kinds = {for (final c in cases) c['kind']};
    expect(
        kinds,
        containsAll([
          'masked-contact',
          'shared-site',
          'expired-offer',
          'unavailable-actor',
          'tie',
          'no-verified-berth',
        ]));
    expect({for (final c in cases) c['id']}.length, cases.length);
  });

  for (final fixture in cases) {
    test('pressure fixture: ${fixture['id']}', () {
      final expect_ = fixture['expect'] as Map;
      if (fixture['forge_requests'] != null) {
        final got = [
          for (final request in fixture['forge_requests'] as List)
            forge(Map<String, dynamic>.from(request as Map))['fields']
                ['case']
        ];
        expect(got, expect_['forge_cases']);
        return;
      }
      final snapshot =
          jsonDecode(jsonEncode(fixture['snapshot'])) as Map<String, dynamic>;
      final before = jsonEncode(snapshot);
      final plan = actionPlan(snapshot, host: true);
      expect(jsonEncode(snapshot), before,
          reason: 'reading a fixture must not mutate it');
      expect(plan, actionPlan(snapshot, host: true),
          reason: 'ranking must be deterministic across reads');
      expect(plan['mode'], expect_['mode']);
      final choices = (plan['choices'] as List).cast<String>();
      expect(choices.length, 6);
      expect(choices.toSet().length, 6);
      for (final label in (expect_['choices_include'] as List? ?? [])) {
        expect(choices, contains(label));
      }
      for (final label in (expect_['choices_exclude'] as List? ?? [])) {
        expect(choices, isNot(contains(label)));
      }
      final prefix = (expect_['choices_order_prefix'] as List? ?? []);
      expect(choices.take(prefix.length), prefix);
      final reasons = [
        for (final r in plan['hostOnly']['rejected'] as List) r['reason']
      ];
      expect(reasons, expect_['rejected_reasons'] ?? []);
      if (expect_['priorities_kinds'] != null) {
        expect([for (final p in plan['priorities'] as List) p['kind']],
            expect_['priorities_kinds']);
      }
      final publicView = jsonEncode({
        'choices': plan['choices'],
        'options': plan['options'],
        'priorities': plan['priorities'],
      });
      for (final secret in (expect_['private_absent'] as List? ?? [])) {
        expect(publicView, isNot(contains(secret)),
            reason: 'private identity leaked into the public plan');
      }
    });
  }

  test('story pools widened in lockstep, approach stays six', () {
    for (final pool in ['pace', 'voice', 'motive', 'complication']) {
      expect(storyLocks[pool]!.length, greaterThanOrEqualTo(8), reason: pool);
      expect(storyLocks[pool]!.toSet().length, storyLocks[pool]!.length,
          reason: '$pool repeats a value');
    }
    // Approach indexes each case's six actions and six resolution
    // checks; it is a schema width, not a flavour pool.
    expect(storyLocks['approach']!.length, 6);
    for (final motive in storyLocks['motive']!) {
      expect(motives[motive], isNotNull, reason: 'motive $motive has no text');
    }
    for (final voice in storyLocks['voice']!) {
      expect(voices[voice], isNotNull, reason: 'voice $voice has no text');
    }
    for (final cost in storyLocks['complication']!) {
      expect(costs[cost], isNotNull, reason: 'complication $cost has no text');
    }
    // Every pace lock resolves to a stage clock through forge().
    for (final pace in storyLocks['pace']!) {
      final draft = forge({
        'seed': 'pool-check',
        'locks': {'case': 'port', 'pace': pace}
      });
      expect(draft['private']['pressure']['minutesPerStage'], isPositive,
          reason: 'pace $pace has no stage clock');
    }
  });
}
