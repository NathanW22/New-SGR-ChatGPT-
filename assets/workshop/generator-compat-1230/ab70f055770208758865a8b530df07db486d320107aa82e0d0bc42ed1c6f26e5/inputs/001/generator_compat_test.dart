import '../skills/generator_compat_123.dart' as replay;
import 'dart:convert';
import 'dart:io';
import 'package:flutter_test/flutter_test.dart';
import 'package:star_gate_runner/core/creation_preview.dart';
import 'package:star_gate_runner/core/generation.dart';
import 'package:star_gate_runner/core/generator_contract.dart';
import 'package:star_gate_runner/core/gate.dart';
import 'package:star_gate_runner/core/class_options.dart';
import 'package:star_gate_runner/core/gear_tables.dart';
import 'package:star_gate_runner/core/repair.dart';

GenerationBatch run(RecordMap req) =>
    GenerationBatch.compile({'locationId': 'LOC002', ...req},
        location: 'LOC002',
        locationName: 'Pier',
        day: 3,
        hour: 17,
        turn: 0,
        knownNames: [],
        hasGate: false);
GenerationBatch person(RecordMap locks, {bool legacy = false}) => run({
      if (!legacy) 'generatorVersion': 1,
      'npcRequests': [
        {'reason': 'Permit review', 'locks': locks}
      ]
    });

void main() {
  test('Replay all reference draws from 1.22.1', () async {
    await replay.main(['--verify']);
  });

  test('A conflict in the last binding cancels every repair', () {
    final g =
        Gate.generate(371, 'S', day: 3, hour: 17, location: 'LOC002').toJson();
    final room = g['rooms'][0];
    final people = room['inhabitants'];
    expect(people.length, greaterThan(1));
    people.first['dossier']['Encounter'].remove('abilities');
    room['bindings'].last['id'] = 'wrong';
    final before = jsonEncode(g);
    expect(() => SheetRepair.checkRoom(g), throwsFormatException);
    expect(jsonEncode(g), before);
  });
  test(
      'Versioned names preserve all accepted prior draws and refuse illegal roles',
      () {
    final data = jsonDecode(
        File('test/fixtures/generator_compat.v1.json').readAsStringSync());
    expect(data['rows'], hasLength(30));
    for (final row in data['rows']) {
      final named = {
        'className': row['legacy_name'],
        'faction': row['faction']
      };
      if (row['result'] == 'reject') {
        expect(() => person(named), throwsFormatException, reason: row['id']);
        continue;
      }
      final p = person(named);
      expect(
          p.npcs,
          person({'classId': row['class_id'], 'faction': row['faction']},
                  legacy: true)
              .npcs);
      for (final key in [
        'classId',
        'PRK-',
        'generatorVersion',
        'gearSource',
        'Private preferences'
      ]) {
        expect(jsonEncode(p.publicView), isNot(contains(key)));
      }
      final sheet = p.npcs.single;
      final section = sheet['dossier']['Progression'];
      final saved = jsonDecode(jsonEncode(section));
      for (final key in buildKeys) {
        section.remove(key);
      }
      SheetRepair repair() => SheetRepair.propose(sheet,
          location: 'LOC002', locationName: 'Pier', reason: 'Review');
      expect(repair().after['dossier']['Progression'], saved);
      expect(section['classId'], isNull);
      section['classId'] = row['class_id'] == 'CLS-01' ? 'CLS-02' : 'CLS-01';
      expect(repair, throwsFormatException);
    }
  });
  test(
      'Refuse ambiguous names, future or malformed versions and repeated paths',
      () {
    for (final v in [0, 2, null, false, 1.0, '1']) {
      expect(
          () => run({
                'generatorVersion': v,
                'npcRequests': [
                  {'reason': 'Visit'}
                ]
              }),
          throwsFormatException);
    }
    expect(
        () => exactId({'a': 'One', 'b': 'One'}, 'One'), throwsFormatException);
    expect(() => person({'className': 'Guardian', 'classId': 'CLS-01'}),
        throwsFormatException);
    expect(() => recordedBuild({'buildVersion': 2}), throwsFormatException);
    final input = {
      'generatorVersion': 1,
      'className': 'Guardian',
      'pathName': 'Social'
    };
    expect(() => creationPreview({...input, 'secondaryPathName': 'Social'}),
        throwsFormatException);
    final ids = perkPools['CLS-02']!.take(2).toList();
    expect(
        creationPreview({
          ...input,
          'pickNames': [for (final k in ids) perkNames[k]]
        }),
        creationPreview(
            {'classId': 'CLS-02', 'pathId': 'PTH-02', 'picks': ids}));
  });
  test('Mixed gear assets never enter a versioned Gate', () async {
    final req = {
      'gateRequest': {
        'reason': 'A breach interrupts the survey',
        'locks': {'rank': 'A'}
      }
    };
    final v = {'generatorVersion': 1, ...req};
    await GearTables.load((s) => File(s).readAsString());
    expect(GearTables.loaded, isTrue);
    expect(run(v).gate, run(req).gate);
    for (final item in ['gear_registry', 'gate_loot_pools']) {
      await GearTables.load((s) async =>
          (await File(s).readAsString()) + (s.contains(item) ? ' ' : ''));
      expect(GearTables.loaded, isFalse);
      expect(() => run(v), throwsFormatException);
      expect(run(req).gate, isNotNull);
    }
  });
}
