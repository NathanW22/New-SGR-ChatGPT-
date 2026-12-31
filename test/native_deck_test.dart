import 'dart:convert';
import 'dart:io';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:star_gate_runner/campaign_deck.dart';
import 'package:star_gate_runner/ai_center.dart';
import 'package:star_gate_runner/narrator.dart';
import 'package:star_gate_runner/play.dart';
import 'package:star_gate_runner/store.dart';
import 'package:star_gate_runner/core/campaign_folder.dart';
import 'package:star_gate_runner/core/campaign_play.dart';

class _NoDb implements Store {
  @override
  dynamic noSuchMethod(Invocation invocation) =>
      throw StateError('No sandbox access');
}

class _Probe extends Narrator {
  final String reply;
  _Probe(this.reply)
      : super(
            provider: 'fixture',
            endpoint: Uri.parse('https://example.invalid'),
            model: 'm',
            key: '');
  @override
  Future<String> generate(String system, JsonMap context) async {
    expect(context, {'operation': 'test'});
    return reply;
  }
}

void main() {
  late Directory root;
  late FolderCampaign save;
  setUp(() {
    root = Directory.systemTemp.createTempSync('deck-');
    addTearDown(() => root.deleteSync(recursive: true));
    final dir = Directory('${root.path}/gamesave');
    expect(
        Process.runSync('python3', ['tools/demo_campaign.py', dir.path])
            .exitCode,
        0);
    save = FolderCampaign(dir);
  });

  testWidgets('phone, split screen, Tab, DeX and Windows reflow without a turn',
      (t) async {
    t.view.devicePixelRatio = 1;
    addTearDown(t.view.reset);
    final original = save.load(), before = jsonEncode(original);
    final data = original['records'];
    data['character']
        .addAll({'credits': 184975, 'force': 84, 'max_force': 100});
    final unchanged = jsonEncode(original);
    for (final (w, h, s) in [
      for (final row in jsonDecode(File('test/fixtures/native_layout.v1.json')
          .readAsStringSync())['rows'])
        (
          row['width'] as int,
          row['height'] as int,
          (row['text_scale'] as num).toDouble()
        ),
      (320, 700, 1.0),
      (360, 800, 1.0),
      (412, 915, 1.0),
      (320, 640, 2.0),
      (600, 960, 1.5),
      (800, 1280, 1.0),
      (1280, 800, 1.0),
      (1024, 650, 2.0),
      (1536, 864, 1.5),
      (720, 560, 1.0)
    ]) {
      t.view.physicalSize = Size(w.toDouble(), h.toDouble());
      await t.pumpWidget(MaterialApp(
          home: MediaQuery(
              data: MediaQueryData(
                  size: t.view.physicalSize, textScaler: TextScaler.linear(s)),
              child: Scaffold(
                  body: CampaignDeck(
                      snapshot: original,
                      story: const Text('Current decision'))))));
      await t.pumpAndSettle();
      expect(t.takeException(), isNull, reason: '$w × $h @ $s');
      expect(find.byKey(const ValueKey('two panes')),
          w >= 960 && h >= 420 ? findsOneWidget : findsNothing);
      for (final name in menuIcons.keys.take(8)) {
        final button = find.byKey(ValueKey('menu-$name'));
        expect(t.getSize(button).height, greaterThanOrEqualTo(48));
        expect(t.widget<Text>(find.text(name)).softWrap, false);
      }
      expect(find.text('184,975'), findsOneWidget);
      expect(find.text('84/100'), findsOneWidget);
    }
    expect(jsonEncode(original), unchanged);
    expect(jsonEncode(save.load()), before);
  });

  testWidgets('offline reader opens every public view and never calls a writer',
      (t) async {
    t.view.devicePixelRatio = 1;
    addTearDown(t.view.reset);
    final snapshot = save.load(), ui = save.ui(), scene = savedScene(snapshot);
    for (final size in [const Size(390, 844), const Size(1280, 720)]) {
      t.view.physicalSize = size;
      await t.pumpWidget(MaterialApp(
          theme: ThemeData.dark(),
          home: Play(
              store: _NoDb(),
              campaignDirectory: save.directory,
              narrator: null)));
      await t.pumpAndSettle();
      expect(find.text('Campaign review'), findsOneWidget);
      for (final name in menuIcons.keys.take(8)) {
        final tile = find.byKey(ValueKey('menu-$name'));
        await t.ensureVisible(tile);
        await t.pumpAndSettle();
        await t.tap(tile);
        await t.pumpAndSettle();
        if (name != 'Contacts') {
          expect(
              find.descendant(
                  of: find.byType(SelectionArea),
                  matching: find.text(snapshotMenu(
                      snapshot, ui?['layout'], '/${name.toLowerCase()}'))),
              findsOneWidget);
        } else {
          expect(find.text('Attempt comm relay'), findsNothing);
        }
        await t.binding.handlePopRoute();
        await t.pumpAndSettle();
        expect(t.takeException(), isNull);
      }
      expect(find.text('Submit action'), findsNothing);
      expect(find.text('1. ${scene["choices"][0]}'), findsOneWidget);
    }
    expect(save.load(), equals(snapshot));
    expect(save.ui(), equals(ui));
  });

  testWidgets('a resize keeps the unsubmitted decision local', (t) async {
    t.view.devicePixelRatio = 1;
    addTearDown(t.view.reset);
    final before = save.load();
    t.view.physicalSize = const Size(412, 915);
    await t.pumpWidget(MaterialApp(
        home: Play(
            store: _NoDb(),
            campaignDirectory: save.directory,
            narrator: _Probe('unused'))));
    await t.pumpAndSettle();
    final field = find.byType(TextField);
    await t.ensureVisible(field);
    await t.enterText(field, 'Wait for the signal');
    for (final size in [
      const Size(1280, 800),
      const Size(360, 640),
      const Size(1024, 768)
    ]) {
      t.view.physicalSize = size;
      await t.pumpAndSettle();
      expect(
          t.widget<TextField>(field).controller!.text, 'Wait for the signal');
      expect(t.takeException(), isNull);
      expect(save.load(), before);
    }
  });

  testWidgets('hidden meters, image, menus stay hidden', (t) async {
    await t.pumpWidget(MaterialApp(
        home: Scaffold(
            body: CampaignDeck(
                snapshot: save.load(),
                story: const Text('Scene'),
                layout: const {
          'menus': {
            'items': ['History']
          },
          'imagery': {'cinematic': false},
          'status': {
            'fields': ['credits']
          }
        }))));
    expect(find.text('History'), findsOneWidget);
    expect(find.text('Character'), findsNothing);
    expect(find.byIcon(Icons.person_outline), findsNothing);
    expect(find.byType(LinearProgressIndicator), findsNothing);
  });

  testWidgets('editing the destination clears the previous key', (t) async {
    await t.pumpWidget(const MaterialApp(home: AiCenter()));
    final boxes = find.byType(TextField);
    await t.enterText(boxes.last, 'dummy');
    await t.enterText(boxes.first, 'https://local.invalid/messages');
    expect(t.widget<TextField>(boxes.last).controller!.text, isEmpty);
    await t.tap(find.text('OpenAI'));
    await t.pumpAndSettle();
    await t.tap(find.text('Anthropic').last);
    await t.pumpAndSettle();
    expect(t.widget<TextField>(boxes.first).controller!.text,
        endsWith('/messages'));
  });
  test('probe is independent of saves and accepts only a valid reply',
      () async {
    await _Probe('SGR_READY').probe();
    await expectLater(_Probe('wrong').probe(), throwsFormatException);
    for (final e in endpoints.entries) {
      if (e.value.isEmpty) continue;
      final endpoint = Uri.parse(e.value);
      expect(
          Narrator(
                  endpoint: endpoint,
                  model: 'fixture',
                  provider: e.key,
                  key: '')
              .endpoint,
          endpoint);
    }
    expect(
        () => Narrator(
            endpoint: Uri.parse('http://example.org/v1'),
            model: 'm',
            key: '',
            provider: 'Custom endpoint'),
        throwsArgumentError);
  });
}
