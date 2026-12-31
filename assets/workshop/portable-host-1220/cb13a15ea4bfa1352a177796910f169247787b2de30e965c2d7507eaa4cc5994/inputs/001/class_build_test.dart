import 'dart:convert';
import 'package:flutter_test/flutter_test.dart';
import 'package:star_gate_runner/core/generation.dart';
import 'package:star_gate_runner/core/gate.dart';
import 'package:star_gate_runner/core/repair.dart';
import 'package:star_gate_runner/core/class_options.dart';

RecordMap person(RecordMap locks) => NpcCompiler.generate('stable',
    location: 'Pier', reason: 'Waiting for clearance', locks: locks);

void main() {
  test('all 165 combinations generate two compatible locked specialties', () {
    for (final cls in classNames.keys) {
      for (final path in pathNames.keys) {
        final signature = 'PRK-SIG-$cls-$path';
        final npc = person(
            {'perkId': signature, 'secondPerkId': perkPools[path]!.first});
        final section = npc['dossier']['Progression'];
        expect(section['classId'], cls);
        expect(section['pathId'], path);
        expect(section['secondaryPathId'], isNot(path));
        expect(section['perkId'], signature);
        expect(section['specialties'].toSet(), hasLength(2));
        expect(classRoles[cls], contains(section['class']));
        expect(jsonEncode(publicNpc(npc)), isNot(contains('PRK-')));
        expect(npc['dossier'].keys.last, 'Inventory');
      }
    }
    expect(() => person({'classId': 'CLS-15', 'faction': 'JEDI'}),
        throwsFormatException);
    expect(() => person({'classId': 'CLS-12', 'sex': 'Male'}),
        throwsFormatException);
    expect(() => person({'classId': 'CLS-15', 'perkId': 'PRK-CLS-01-1'}),
        throwsFormatException);
    expect(() => person({'pathId': 'PTH-02', 'secondaryPathId': 'PTH-02'}),
        throwsFormatException);
    expect(() => person({'faction': 'PREC', 'pathId': 'PTH-02'}),
        throwsFormatException);
  });
  test('role links are exhaustive and do not add jobs to faction pools', () {
    final known = {'Desert Raider', 'Fugitive'};
    for (final f in catalog.keys) {
      if (f == 'PREC') continue;
      for (final job in occupations(f, {})) {
        known.add(job);
        final row = person({'faction': f, 'class': job});
        final p = row['dossier']['Progression'];
        expect(p['class'], job);
        expect(classRoles[p['classId']], contains(job));
        if (f == 'JEDI')
          expect(['CLS-05', 'CLS-13', 'CLS-15'], isNot(contains(p['classId'])));
      }
    }
    expect(classRoles.values.expand((r) => r).toSet(), known);
  });
  test('gate sentients use the same build and nonpeople stay separate', () {
    for (final family in familyBodies.keys) {
      final spec = EncounterSpec(
          gateId: 'trial',
          rank: 'B',
          family: family,
          role: 'Guardian',
          room: 'Bridge',
          hazard: 'Smoke',
          counter: 'Filter',
          material: 'Scrap',
          law: gateLaws.keys.first,
          boss: 'The Watcher',
          slot: 1,
          roomIndex: 1,
          night: false,
          bleeding: false,
          black: false);
      final npc = spec.spawn('Pier');
      final p = npc['dossier']['Progression'];
      expect(p.containsKey('classId'), spec.sentient, reason: family);
      expect(spec.spawn('Pier'), npc);
    }
  });
  test('repair preserves picks and custom player input', () {
    final n = person({
      'classId': 'CLS-15',
      'pathId': 'PTH-02',
      'secondaryPathId': 'PTH-03',
      'perkId': perkPools['PTH-02']!.last
    })
      ..['locationId'] = 'LOC005';
    final progression = n['dossier']['Progression'];
    final expected = progression.remove('specialties');
    final result = SheetRepair.propose(n,
        location: 'LOC005', locationName: 'Pier', reason: 'Return');
    expect(result.after['dossier']['Progression']['specialties'], expected);
    final pc = {
      'name': 'Pilot',
      'class': 'Grey Jedi',
      'age': 29,
      'paths': ['Balance', 'My way'],
      'perks': ['Custom']
    };
    final filled = completePlayer(pc, 'pc');
    expect(filled['backgroundDetails']['classId'], 'CLS-13');
    expect(filled['backgroundDetails']['pathId'], 'PTH-09');
    for (final k in pc.keys) {
      expect(filled[k], pc[k]);
    }
  });
}
