import 'dart:convert';
import 'dart:io';
import 'package:flutter_test/flutter_test.dart';
import 'package:star_gate_runner/core/generation.dart';
import 'package:star_gate_runner/core/sandbox_context.dart';
import 'generation_test.dart' show Scripted, scene, input, request;

void main() {
  final seed = jsonDecode(File('assets/seed.json').readAsStringSync());
  final guide =
      jsonDecode(File('test/fixtures/context_diet.json').readAsStringSync());
  final sandbox = SandboxContext(seed, 2, 22);
  test(
      'Current residents retain voice but routine goals and hidden sites stay local',
      () {
    final opening = sandbox.select(null, []);
    expect(opening['locations'], hasLength(30));
    expect(
        hiddenSites,
        unorderedEquals(
            guide['selection']['hidden_location_ids_excluded_from_index']));
    for (final hidden in hiddenSites) {
      expect(jsonEncode(opening), isNot(contains(hidden)));
      expect(sandbox.allowed(null), isNot(contains(hidden)));
    }
    expect(
        opening['npcDirectory'].every((v) => v is List && v.length == 4), true);
    final local = sandbox.select('LOC023', []);
    expect(local.containsKey('publicInstitutions'), isFalse);
    expect(sandbox.select('LOC034', [])['publicInstitutions'].keys.toList(),
        ['LOC034']);
    expect(
        local['npcDirectory']
            .singleWhere((r) => r['npc_id'] == 'CIV003')['name'],
        'Nira Sol');
    for (final field in guide['selection']['routine_private_keys_dropped']) {
      expect(jsonEncode(local), isNot(contains(field)));
    }
    expect(jsonEncode(local).length, lessThan(15000));
  });
  test('Sandbox delta is scoped and the preceding scene appears once',
      () async {
    final bot = Scripted([request, scene]);
    final history = List.generate(
        24, (i) => {'day': 1, 'turn': i, 'scene': scene, 'action': 'Listen'});
    final ctx = input()
      ..['committedHistory'] = history
      ..['profile'] = {'faction': 'RUNR'};
    await generateScene(bot, ctx, sandbox.allowed('LOC005'), [],
        sandbox: sandbox);
    final first = bot.calls.first, last = bot.calls.last;
    expect(first.containsKey('previousScene'), false);
    expect(first['committedHistory'].whereType<Map>().length, 3);
    expect(first['committedHistory'].whereType<String>().length, 21);
    expect(last['locationId'], 'LOC005');
    for (final key in guide['delta_envelope']['forbidden_keys']) {
      expect(last.containsKey(key), false);
    }
    expect(last['newNpcs'], isNotEmpty);
    expect(last['localFullNpcs'], isNotEmpty);
    expect(jsonEncode(last), isNot(contains('privateGoal')));
  });
  test('Rejected opening cannot route into an unlisted site', () async {
    final bot = Scripted([
      {...scene, 'locationId': 'LOC028'}
    ]);
    await expectLater(
        generateScene(
            bot, input()..remove('previousScene'), {'LOC028': 'hidden'}, [],
            sandbox: sandbox),
        throwsFormatException);
  });
}
