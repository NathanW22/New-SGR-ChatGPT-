import 'dart:convert';
import 'dart:io';
import 'package:flutter_test/flutter_test.dart';
import 'package:star_gate_runner/core/story_forge.dart';
import 'package:star_gate_runner/core/generation.dart';

void main() {
  test(
      'A shared site respects the explicit story and specific places beat generic keywords',
      () {
    for (final key in ['vault', 'archive']) {
      final story = forge({
        'seed': 'overlap',
        'location': 'Lehon (Rakata Prime) · Kwa ruin steps',
        'locks': {'case': key}
      });
      expect(story['fields']['case'], key);
    }
    expect(environment('Mos Eisley cantina booth'), 'cantina');
    expect(environment('transfer dock'), 'prison');
    expect(environment('dock'), 'port');
  });
  test('All sites compile real contacts and keep spoilers private', () {
    for (final site in storyLocks['case']!) {
      final q = {
        'seed': 's',
        'locks': {'case': site}
      };
      final draft = forge(q);
      expect(draft, forge(q));
      final view = draft['preview'], host = draft['private'];
      expect(view['choices'].toSet().length, 6);
      expect(view['custom_input'], true);
      expect(jsonEncode(view), isNot(contains(host['evidence']['hypothesis'])));
      expect(host['resolution'].length, 6);
      final npc = draft['bridges']['npc'];
      if (storyRoster.containsKey(site)) {
        final roster =
            jsonDecode(File('assets/seed.json').readAsStringSync())['npcs']
                as List;
        expect(npc['kind'], 'roster');
        expect(npc['request']['npcRequests'][0]['locks']['name'], npc['actor']);
        expect(roster.where((n) => n['npc_id'] == npc['npc_id']), hasLength(1));
        expect(npc['actor'], host['contact']['role']);
      } else {
        expect(npc['kind'], 'generate');
      }
      final n = GenerationBatch.compile(npc['request'],
          location: view['location'],
          locationName: view['location'],
          day: 1,
          hour: 12,
          turn: 0,
          knownNames: const [],
          hasGate: false);
      expect(n.npcs.single['dossier']['Progression']['class'],
          npc['request']['npcRequests'][0]['locks']['class']);
    }
  });
  test('Rerolls are local and cannot disturb locks', () {
    final a = forge({
      'seed': 'quay',
      'locks': {'voice': 'wry'}
    });
    final b = forge({
      'seed': 'quay',
      'locks': {'voice': 'wry'},
      'reroll': {'voice': 1, 'pace': 1}
    });
    expect(a['fields']['pace'], isNot(b['fields']['pace']));
    expect({...a['fields'] as Map, 'pace': b['fields']['pace']}, b['fields']);
    expect(a['preview'], b['preview']);
    expect(
        () => forge({
              'seed': 'quay',
              'locks': {'typo': true}
            }),
        throwsFormatException);
  });
  test('Campaign places, active Gates and unresolved actions are protected',
      () {
    final snap = {
      'records': {
        'character': {'alive': true},
        'context_pack': {'loc': 'Docks'},
        'gate_run': {'active': false},
        'clock_state': {'day': 1, 'local_time': '09:00', 'turn': 2},
        'npcs': {
          'records': [
            {'name': 'private name'}
          ]
        }
      },
      'revision': 2,
      'sha256': 'sample'
    };
    final result = forge({'seed': 'x'}, snapshot: snap);
    expect(result['fields']['case'], 'port');
    expect(jsonEncode(result['preview']), isNot(contains('private name')));
    expect(
        () => forge({
              'seed': 'x',
              'locks': {'case': 'court'}
            }, snapshot: snap),
        throwsFormatException);
    expect(() => forge({'seed': 'x', 'location': 'Different'}, snapshot: snap),
        throwsFormatException);
    final r = snap['records'] as Map;
    r['gate_run']['active'] = true;
    expect(() => forge({'seed': 'x'}, snapshot: snap), throwsFormatException);
    r['gate_run']['active'] = false;
    r['context_pack']['pending_action'] = 'wait';
    expect(() => forge({'seed': 'x'}, snapshot: snap), throwsFormatException);
  });
}
