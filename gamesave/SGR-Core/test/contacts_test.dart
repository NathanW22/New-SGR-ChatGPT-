import 'dart:convert';
import 'dart:io';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:star_gate_runner/contacts.dart';
import 'package:star_gate_runner/core/contact_book.dart';
import 'package:star_gate_runner/core/campaign_folder.dart';
import 'package:star_gate_runner/core/generation.dart';
import 'package:star_gate_runner/core/npc_compiler.dart';
import 'package:star_gate_runner/core/relay.dart';

void main() {
  test(
      'Every automatic circle occupation resolves through its eligible faction',
      () {
    for (final pool in ContactWeb.pools.values) {
      expect(pool.toSet(), hasLength(8));
      for (final role in pool) {
        final locks = ContactWeb.occupationLocks(role);
        final person = NpcCompiler.generate('circle:$role',
            locks: locks, location: 'Port', reason: 'Workshop');
        expect(person['dossier']['Progression']['class'], role);
        if ((catalog['NONE']!['classes'] as List).contains(role))
          expect(locks['faction'], 'NONE');
      }
    }
  });

  RecordMap roll(int age, {int? count, String? story}) =>
      NpcCompiler.generate('sample',
          locks: {
            'faction': 'NONE',
            'age': age,
            if (count != null) 'knownContacts': count
          },
          location: 'Port',
          reason: 'Freight work',
          backstory: story);
  test('Age scale, zero, stable old fields, inventory last and no disclosure',
      () {
    final n = roll(29),
        newer = roll(29, count: 7, story: 'Former freight pilot.');
    expect(roll(21)['dossier'][ContactWeb.key]['target'],
        lessThan(roll(62)['dossier'][ContactWeb.key]['target']));
    expect(roll(29, count: 0)['dossier'][ContactWeb.key]['target'], 0);
    expect(newer['dossier'].keys.last, 'Inventory');
    expect(jsonEncode(publicNpc(newer)), isNot(contains('Known contacts')));
    for (final m in [n, newer]) {
      m['dossier'].remove(ContactWeb.key);
    }
    expect(n, newer);
  });
  test(
      'Reuse stable identity, lock new details, preserve all links, no runaway tree',
      () {
    final n = roll(34, count: 8);
    final web = ContactWeb.realize(n, 'A port mechanic trained by Hara Kett.',
        registry: [
          {'id': 'mentor', 'name': 'Hara Kett'}
        ],
        ties: [
          {
            'basis': 'Worked the quay',
            'locks': {'name': 'Dan Mar', 'class': 'Pilot', 'age': 41}
          }
        ]);
    expect(web['links'].toSet().length, 8);
    expect(web['links'], contains('mentor'));
    expect(web['people'], hasLength(7));
    expect(web['people'][0]['dossier']['Identity']['age'], 41);
    expect(web['people'][0]['dossier']['Progression']['class'], 'Pilot');
    expect(web['edges'].length, greaterThan(8));
    for (final p in web['people']) {
      expect(p['dossier'][ContactWeb.key]['links'], contains(n['id']));
      expect(p['dossier'][ContactWeb.key]['people'], null);
      expect(p['dossier']['Inventory'], isNotEmpty);
    }
    expect(
        () => ContactWeb.realize(n, 'One person', registry: [
              {'id': 'm', 'name': 'Kim', 'age': 40}
            ], ties: [
              {
                'id': 'm',
                'locks': {'age': 32}
              }
            ]),
        throwsFormatException);
  });
  JsonMap demo() => {
        'records': {
          'character': {'alive': true},
          'inventory': {
            'items': ['Comlink']
          },
          'clock_state': {'day': 2, 'local_time': '00:39', 'turn': 5},
          'npcs': {
            'records': [
              {
                'id': 'mace_windu',
                'order': 'Return to Coruscant within 72 hours of Day 1 23:48'
              },
              {
                'id': 'a',
                'name': 'SPOILER',
                'public_contact': {
                  'name': 'Rin',
                  'role': 'Dispatcher',
                  'channel': 'Dispatch',
                  'connections': ['secret'],
                  'facts': [
                    {
                      'label': 'Job',
                      'text': 'Possibly in hiding',
                      'confirmed': false
                    },
                    {'private': true, 'text': 'SPOILER'}
                  ]
                }
              },
              {
                'id': 'masked',
                'name': 'SPOILER',
                'identity_known': false,
                'public_name': 'SPOILER',
                'public_contact': {'alias': 'Traveler'}
              },
              {'id': 'secret', 'private': true, 'public_name': 'SPOILER'}
            ]
          },
          'history': {
            'events': [
              {'event': 'SPOILER', 'agent': 'a', 'hidden': true}
            ]
          }
        }
      };
  test('Hide secrets, preserve rumors, compute due dates and check equipment',
      () {
    final d = demo();
    final b = contactBook(d);
    expect(jsonEncode(b), isNot(contains('SPOILER')));
    expect(b['contacts'][1]['leads'], hasLength(1));
    expect(b['contacts'][1]['connections'], null);
    expect(b['contacts'][0]['deadline'], contains('71h 09m'));
    d['records']['inventory']['items'] = <String>[];
    expect(contactBook(d)['contacts'][1]['blocked'], isNotNull);
  });
  testWidgets('Mobile popup and cancel leave the filter and roster intact',
      (tester) async {
    tester.view.physicalSize = const Size(355, 740);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    await tester.pumpWidget(
        MaterialApp(home: ContactScreen(book: contactBook(demo()))));
    await tester.enterText(find.byType(TextField), 'dispatch');
    await tester.pumpAndSettle();
    await tester.tap(find.text('Rin'));
    await tester.pumpAndSettle();
    expect(find.text('Possibly in hiding'), findsOneWidget);
    await tester.tap(find.text('Attempt comm relay'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Cancel'));
    await tester.pumpAndSettle();
    await tester.tap(find.byTooltip('Close overview'));
    await tester.pumpAndSettle();
    expect(find.text('dispatch'), findsOneWidget);
    expect(find.text('Traveler'), findsNothing);
  });
  test('Review, confirm, stale request and unchanged campaign before commit',
      () {
    final root = Directory.systemTemp.createTempSync('relay-');
    addTearDown(() => root.deleteSync(recursive: true));
    final folder = FolderCampaign(Directory('${root.path}/gamesave'));
    expect(
        Process.runSync(
                'python3', ['tools/demo_campaign.py', folder.directory.path])
            .exitCode,
        0);
    final d = folder.load()..remove('sha256');
    d['records']['npcs']['records'][0]
        ['public_contact'] = {'channel': 'Dispatch'};
    d['sha256'] = campaignDigest(d);
    folder.file('campaign_state.json').writeAsStringSync(jsonEncode(d));
    final req = requestRelay(
        contactBook(folder.load()), 0, relayModes[1], 'Can you hear me?');
    attemptRelay(folder, req, commit: false);
    expect(folder.load(), d);
    expect(
        () =>
            attemptRelay(folder, {...req, 'recipient': 'Other'}, commit: true),
        throwsFormatException);
    attemptRelay(folder, req, commit: true);
    expect(folder.load()['revision'], 1);
    expect(() => attemptRelay(folder, req, commit: true), throwsStateError);
    expect(contactBook(folder.load())['contacts'][0]['history'], isNotEmpty);
  });
}
