import 'dart:convert';
import 'dart:io';
import 'package:star_gate_runner/core/narrator_flags.dart' show selectFlags;
import 'package:flutter/material.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';
import 'package:star_gate_runner/play.dart';
import 'package:star_gate_runner/store.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:star_gate_runner/core/campaign_folder.dart';
import 'package:star_gate_runner/core/campaign_play.dart';
import 'package:star_gate_runner/narrator.dart';

const choices = ['Inspect', 'Radio', 'Knock', 'Hide', 'Listen', 'Record'];

class Reply extends Narrator {
  final JsonMap data;
  int calls = 0;
  Reply(this.data)
      : super(
            endpoint: Uri.parse('https://example.invalid'),
            model: 'fixture',
            key: '',
            provider: 'fixture');
  @override
  Future<String> generate(String system, JsonMap context) async {
    calls++;
    return jsonEncode(data);
  }
}

void main() {
  late FolderCampaign folder;
  late JsonMap checkpoint;
  late JsonMap reply;
  setUp(() {
    final root = Directory.systemTemp.createTempSync('sgr-');
    addTearDown(() => root.deleteSync(recursive: true));
    final folderPath = '${root.path}/gamesave';
    final r =
        Process.runSync('python3', ['tools/demo_campaign.py', folderPath]);
    expect(r.exitCode, 0, reason: r.stderr.toString());
    folder = FolderCampaign(Directory(folderPath));
    checkpoint = folder.load();
    reply = {
      'prose': 'The dispatcher breathes out. “I hear it too.”',
      'objective': 'Identify the signal',
      'choices': choices,
      'locationId': savedScene(checkpoint)['locationId']
    };
  });
  test('private flags match every fixture and never become scene state',
      () async {
    final fixture = jsonDecode(
        File('test/fixtures/narrator_flags.json').readAsStringSync());
    for (final item in fixture['examples']) {
      final flag = selectFlags([item['flag']]).single;
      expect(flag['fp'], item['expect_fp']);
      expect(flag['id'], item['expect_id']);
    }
    for (final item in fixture['emission_cases']) {
      expect(selectFlags(item['input']).length, item['expect_kept'],
          reason: item['name']);
    }
    final flag = fixture['examples'][0]['flag'];
    final data = {
      ...reply,
      'flags': [{}, flag, flag]
    };
    final next =
        await continueCampaign(folder, Reply(data), checkpoint, 'Listen');
    final file = folder.file('narrator_flags.jsonl');
    final line = jsonDecode(file.readAsLinesSync().single);
    expect(line['revision'], next['revision']);
    expect(line['turn'], next['records']['clock_state']['turn']);
    expect(jsonEncode(next), isNot(contains(flag['why'])));
    expect(jsonEncode(narratorContext(next, 'Wait')),
        isNot(contains(flag['why'])));
    await expectLater(
        continueCampaign(folder, Reply(data), checkpoint, 'Listen'),
        throwsStateError);
    expect(file.readAsLinesSync(), hasLength(1));
  });
  test('unwritable review log does not undo a scene', () async {
    Directory(folder.file('narrator_flags.jsonl').path).createSync();
    final next = await continueCampaign(
        folder,
        Reply({
          ...reply,
          'flags': [
            {
              'cat': 'tone',
              'sev': 'med',
              'engine': 'a',
              'expect': 'b',
              'why': 'c'
            }
          ]
        }),
        checkpoint,
        'Listen');
    expect(folder.load(), next);
  });
  test('Linked brief and narrator share a read-only public decision', () {
    final before = jsonEncode(checkpoint);
    final data = narratorContext(checkpoint, 'listen')['decisionBrief'];
    expect(data['location'], savedScene(checkpoint)['locationId']);
    expect(data.containsKey('hostOnly'), isFalse);
    expect(campaignMenu(folder, '/brief'), contains(data['location']));
    expect(jsonEncode(checkpoint), before);
    expect(folder.load(), checkpoint);
  });
  test('Python start, Dart commit, Python verify, retry and late conflict',
      () async {
    final next = await continueCampaign(
        folder, Reply(reply), checkpoint, 'Ask Rin about the sound');
    final result = Process.runSync('python3', [
      'tools/campaign_handoff.py',
      '--save',
      folder.directory.path,
      'resume'
    ]);
    expect(result.exitCode, 0, reason: result.stderr.toString());
    expect(jsonDecode(result.stdout)['checkpoint'], next['sha256']);
    expect(next['revision'], 1);
    expect(next['records']['clock_state']['turn'], 1);
    expect(next['records']['appearance'], checkpoint['records']['appearance']);
    expect(next['records']['inventory'], checkpoint['records']['inventory']);
    expect(jsonDecode(folder.file('campaign_previous.json').readAsStringSync()),
        checkpoint);
    expect(
        folder.commitScene(
            expected: checkpoint,
            action: 'Ask Rin about the sound',
            prose: reply['prose'],
            objective: reply['objective'],
            choices: choices),
        next);
    final stale = Reply(reply);
    await expectLater(continueCampaign(folder, stale, checkpoint, 'Listen'),
        throwsStateError);
    expect(stale.calls, 0);
    expect(folder.load(), next);
  });
  test('read-only menu and maintenance do not call the narrator', () async {
    final fake = Reply(reply);
    for (final cmd in [
      'update game',
      '/editui change spacing',
      '/menu',
      '/brief',
      '/save'
    ]) {
      await expectLater(continueCampaign(folder, fake, checkpoint, cmd),
          throwsFormatException);
    }
    expect(fake.calls, 0);
    expect(folder.load(), checkpoint);
  });
  test(
      'do not accept travel, state overrides, duplicate choices, or mechanic requests',
      () async {
    for (final patch in [
      {'locationId': 'another planet'},
      {'credits': 99},
      {
        'choices': ['a', 'b', 'c', 'd', 'e', ' A ']
      },
      {'requiresResolution': true}
    ]) {
      await expectLater(
          continueCampaign(
              folder, Reply({...reply, ...patch}), checkpoint, 'Listen'),
          throwsA(anything));
      expect(folder.load(), checkpoint);
    }
  });
  test('writer lock and corrupt checksum block save reuse', () async {
    Directory(folder.file('.campaign-write.lock').path).createSync();
    await expectLater(
        continueCampaign(folder, Reply(reply), checkpoint, 'Observe'),
        throwsA(anything));
    expect(folder.load(), checkpoint);
    folder
        .file('campaign_state.json')
        .writeAsStringSync(jsonEncode({...checkpoint, 'revision': 99}));
    expect(folder.load, throwsFormatException);
  });
  test('hide private history and allow only six visible suggestions', () {
    final r = checkpoint['records'];
    r['context_pack'].remove('prose');
    r['context_pack']['choices'] = [...choices, 'seventh'];
    r['history']['events']
        .add({'event': 'Secret 491', 'visibility': 'private'});
    r['npcs']['records'][0]['secret'] = 'Secret 491';
    final context = narratorContext(checkpoint, 'Listen');
    expect(jsonEncode(context), isNot(contains('Secret 491')));
    expect(context['scene']['choices'], choices);
    expect(r['context_pack']['choices'], hasLength(7));
  });

  test(
      'separate private observations and motives from the visible contact brief',
      () {
    final r = checkpoint['records'];
    final s = r['social'];
    final a = s['actors']['dispatcher'];
    a['goal'] = 'SECRET_GOAL';
    a['memory'] = [
      {'code': 'PRIVATE', 'ref': 'hidden'},
      {'code': 'BELL', 'ref': 'bell'}
    ];
    s['events']['hidden'] = {
      'code': 'PRIVATE',
      'kind': 'observe',
      'turn': 0,
      'witnesses': ['dispatcher', 'pilot'],
      'text': 'SECRET_CARGO',
      'shared': false
    };
    s['events']['bell'] = {
      'code': 'BELL',
      'kind': 'observe',
      'turn': 0,
      'witnesses': ['dispatcher', 'pilot'],
      'text': 'Second bell',
      'shared': true
    };
    s['motifs'].add('MOT_SECRET');
    r['history']['events'].add({'hidden': true, 'event': 'SECRET_SHIP'});
    final view = jsonEncode(narratorContext(checkpoint, 'Listen'));
    expect(view, contains('Second bell'));
    expect(view, isNot(contains('SECRET')));
    expect(campaignMenu(folder, '/history'), isNot(contains('SECRET')));
    a['memory'].add({'code': 'FALSE', 'ref': 'bell'});
    expect(() => validateCampaign(checkpoint), throwsFormatException);
  });

  test('advancement menu is read only and active duels stop ordinary play',
      () async {
    final before = folder.load();
    expect(campaignMenu(folder, '/character'), contains('0/1000 XP'));
    expect(campaignMenu(folder, '/inventory'), contains('Flight jacket'));
    expect(folder.load(), before);
    final r = before['records'];
    final p = r['progression'];
    p['combat'] = {'foe': 'dispatcher'};
    p['encounters']['dispatcher'] = {'hp': 20};
    before.remove('sha256');
    before['sha256'] = campaignDigest(before);
    folder.file('campaign_state.json').writeAsStringSync(jsonEncode(before));
    final narrator = Reply(reply);
    await expectLater(
        continueCampaign(folder, narrator, before, 'Listen'), throwsStateError);
    expect(narrator.calls, 0);
    expect(folder.load(), before);
    p['ap_pool'] = 99;
    expect(() => validateCampaign(before), throwsFormatException);
  });

  testWidgets(
      'Play links the adjacent gamesave and reopens the exact decision on a phone',
      (tester) async {
    tester.view.physicalSize = const Size(390, 844);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    sqfliteFfiInit();
    final db = await tester.runAsync(() => databaseFactoryFfi
        .openDatabase('${folder.directory.parent.path}/universe.sqlite'));
    final bot = Reply(reply);
    Future<void> open() async {
      await tester.pumpWidget(
          MaterialApp(home: Play(store: Store(db!), narrator: bot)));
      await tester.pumpAndSettle();
    }

    await open();
    expect(find.textContaining('Turn 0'), findsOneWidget);
    final first = find.textContaining('1. Ask who sealed');
    await tester.scrollUntilVisible(first, 180);
    await tester.pumpAndSettle();
    await tester.tap(first);
    await tester.pumpAndSettle();
    expect(folder.load()['revision'], 1);
    await tester.pumpWidget(const SizedBox());
    await open();
    expect(find.textContaining('Turn 1'), findsOneWidget);
    expect(find.text(reply['prose']), findsOneWidget);
    expect(bot.calls, 1);
    await tester.runAsync(db!.close);
  });
}
