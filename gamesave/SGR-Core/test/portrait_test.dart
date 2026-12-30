import 'dart:convert';
import 'package:flutter_test/flutter_test.dart';
import 'package:star_gate_runner/core/gate.dart';
import 'package:star_gate_runner/core/generation.dart';
import 'package:star_gate_runner/core/repair.dart';
import 'package:star_gate_runner/core/campaign_play.dart';

RecordMap generate(RecordMap locks) => NpcCompiler.generate('stable',
    location: 'Quay', reason: 'Tracking a missing cargo pod', locks: locks);

void main() {
  test(
      'every reference can supply each slot without appearing in public output',
      () {
    expect(portraitPalette.map((e) => e.first).toSet().length, 88);
    for (final row in portraitPalette) {
      for (final k in portraitKeys) {
        final n = generate({'species': 'Human', k: row.first});
        final d = n['dossier'];
        expect(d['Portrait sources'][k], row.first);
        expect((d['Portrait sources'] as Map).values.toSet().length, 3);
        expect(jsonEncode(publicNpc(n)), isNot(contains(row.first)));
        expect(
            d['Appearance'][{
              'frameRef': 'physique',
              'faceRef': 'face',
              'accentRef': 'hair'
            }[k]],
            row[portraitKeys.indexOf(k) + 1]);
      }
    }
  });
  test('role takes precedence over glamour and inventory matches', () {
    for (final pair in {
      'Ritualist': 'oxblood',
      'Shadow Huntress': 'articulated',
      'Herbalist': 'apron'
    }.entries) {
      final n = generate({
        'faction': 'NIGH',
        'class': pair.key,
        'stage': 'Full member',
        'demeanor': 'Seductive'
      });
      final d = n['dossier'];
      expect(d['Appearance']['presentation'], contains(pair.value));
      expect(d['Inventory'].first['name'], d['Appearance']['presentation']);
      expect(d['Inventory'].first['storage'], 'Equipped');
      expect(
          d['Appearance'],
          generate({
            'faction': 'NIGH',
            'class': pair.key,
            'stage': 'Full member',
            'demeanor': 'Seductive'
          })['dossier']['Appearance']);
    }
  });
  test('nonhuman anatomy and conflicting locks', () {
    final name = portraitPalette.first.first;
    expect(
        generate({'species': 'Twi’lek', 'accentRef': name})['dossier']
            ['Appearance']['hair'],
        contains('Species-specific'));
    expect(() => generate({'frameRef': name, 'faceRef': name}),
        throwsFormatException);
    expect(() => generate({'sex': 'Male', 'faceRef': name}),
        throwsFormatException);
    expect(() => generate({'faceRef': 'Unlisted'}), throwsFormatException);
  });
  test('repair respects locked sources and established features', () {
    final n = generate({
      'faction': 'NONE',
      'species': 'Human',
      'faceRef': 'Shakira',
      'demeanor': 'Playful'
    });
    n['locationId'] = 'q';
    n['dossier']['Appearance']['hair'] = 'Ash braid';
    n['dossier']['Appearance'].remove('face');
    final result = SheetRepair.propose(n,
        location: 'q', locationName: 'Quay', reason: 'Missing face');
    expect(result.after['dossier']['Appearance']['hair'], 'Ash braid');
    expect(
        result.after['dossier']['Appearance']['face'], portraitPalette.last[2]);
  });
  test('only dated public reports pass through', () {
    final reports = worldReports({
      'world_sim': {
        'threads': {'private': 'hidden'},
        'reports': [
          {'id': 'x', 'message': 'Unverified · A second lift', 'minute': 2881}
        ]
      }
    });
    expect(reports, ['Day 2 · 00:01 · Unverified · A second lift']);
  });
}
