import 'dart:convert';
import 'dart:io';
import 'package:flutter_test/flutter_test.dart';
import 'package:star_gate_runner/core/story_focus.dart';
import 'package:star_gate_runner/core/generation.dart';
import 'package:star_gate_runner/core/sandbox_context.dart';
import 'generation_test.dart' show Scripted, scene, input, request;

void main() {
  test(
      'A named callback can reach beyond the usual history and bridge two scenes',
      () {
    final rows = [
      {'event': 'Nera left a copper thimble.', 'time': 'Day 1'},
      {'event': 'The thimble belonged to a pilot.', 'time': 'Day 2'},
      for (var i = 0; i < 80; i++) {'event': 'The shift ended on day $i.'},
    ];
    final before = jsonEncode(rows);
    final result = storyMemories('Ask NERA', rows);
    expect(result.map((r) => r['at']), ['Day 1', 'Day 2']);
    expect(jsonEncode(rows), before);
    expect(storyMemories('Ask NERA', rows), result);
  });
  test('Room for stillness and for the unexpected', () {
    final rows = [
      {'event': 'Veyra received payment at the refinery.'}
    ];
    for (final action in [
      '',
      'Listen',
      'I wait.',
      'Play a tune on the empty bottle.'
    ]) {
      expect(storyMemories(action, rows), isEmpty);
    }
  });
  test(
      'Never infer from intentions, unrevealed details or a secret second link',
      () {
    final links = storyMemories('Ask Nera', [
      {'action': 'Ask Nera about SECRET', 'event': 'Nera repaired a turbine.'},
      {'event': 'The turbine is SECRET.', 'visibility': 'host'},
      {'event': 'Nera SECRET', 'hidden': true},
      {'event': 'Nera SECRET', 'known': false},
      {'event': 'Nera SECRET', 'private': true},
      {
        'scene': {'private': true, 'prose': 'Nera SECRET'}
      },
    ]);
    expect(links, [
      {'excerpt': 'Nera repaired a turbine.'}
    ]);
  });
  test('Only two short, distinct excerpts, even from long prose', () {
    final rows = [
      for (var i = 0; i < 10; i++) {'event': 'Nera rang bell $i.'},
      {'event': 'Nera rang bell 9.'},
      {'event': 'Nera ${'x' * 480}'},
    ];
    expect(storyMemories('Nera', rows).map((e) => e['excerpt']),
        ['Nera rang bell 9.', 'Nera rang bell 8.']);
  });
  test(
      'The compiled follow-up can remember an earlier scene without sending the ledger',
      () async {
    final seed = jsonDecode(File('assets/seed.json').readAsStringSync());
    final sandbox = SandboxContext(seed, 2, 22);
    final bot = Scripted([request, scene]);
    final ctx = input()
      ..['playerAction'] = 'Revisit the lighthouse'
      ..['committedHistory'] = [
        {
          'turn': 1,
          'scene': {...scene, 'prose': 'The lighthouse was dark.'}
        },
        for (var i = 2; i <= 26; i++) {'turn': i, 'scene': scene},
      ]
      ..['profile'] = {'faction': 'RUNR'};
    await generateScene(bot, ctx, sandbox.allowed('LOC005'), [],
        sandbox: sandbox);
    for (final call in bot.calls) {
      expect(call['optionalMemories'], [
        {'at': 'Turn 1', 'excerpt': 'The lighthouse was dark.'}
      ]);
    }
    expect(bot.calls.last.containsKey('committedHistory'), false);
  });
}
