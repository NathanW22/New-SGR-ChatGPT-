import 'dart:convert';
import 'dart:io';
import 'package:flutter_test/flutter_test.dart';
import 'package:star_gate_runner/core/spotlight.dart';
import 'package:star_gate_runner/core/creation_preview.dart';
import 'package:star_gate_runner/core/npc_compiler.dart';

void main() {
  test('D-017 presence and use are independent of disclosure', () {
    final matrix = jsonDecode(
        File('test/fixtures/reunion_evidence.v1.json').readAsStringSync());
    expect(matrix['rows'], hasLength(24));
    for (final row in matrix['rows']) {
      expect(
          allowsReunion(row['journey'], row['presence'] == 'confirmed',
              row['prior_use'] == 'repeated'),
          row['allow_hint'],
          reason: row['id']);
    }
  });
  test('every public pairing offers eight distinct choices without stacking',
      () {
    final catalog = creationPreview({});
    final seen = <String>{};
    for (final cls in catalog['classes'].keys) {
      for (final path in catalog['paths'].keys) {
        final input = <String, dynamic>{'classId': cls, 'pathId': path};
        final perks = creationPreview(input)['perks'] as List;
        final ids = perks.map((p) => p['id'] as String).toList();
        expect(ids.toSet(), hasLength(8));
        expect(ids.first, 'PRK-SIG-$cls-$path');
        seen.addAll(ids);
        expect(
            creationPreview({...input, 'secondaryPathId': 'PTH-02'})['perks'],
            perks);
        expect(
            creationPreview({...input, 'picks': ids.take(2).toList()})['perks']
                .first['selected'],
            true);
        expect(
            () => creationPreview({
                  ...input,
                  'picks': [ids.first, ids.first]
                }),
            throwsFormatException);
      }
    }
    expect(seen, hasLength(258));
    expect(() => creationPreview({'classId': 'CLS-01', 'pathId': 'PTH-99'}),
        throwsFormatException);
  });
  test('stable class locks still obey faction eligibility', () {
    dynamic roll(RecordMap locks) => NpcCompiler.generate('compare',
        location: 'Hall',
        reason: 'Waiting for transport',
        locks: {'faction': 'JEDI', ...locks});
    expect(roll({'classId': 'CLS-02'}), roll({'class': 'Guardian'}));
    expect(() => roll({'classId': 'CLS-05'}), throwsFormatException);
    expect(() => roll({'classId': 'CLS-02', 'class': 'Consular'}),
        throwsFormatException);
    expect(() => roll({'classId': 'CLS-99'}), throwsFormatException);
  });
}
