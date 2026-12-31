import 'package:star_gate_runner/core/gate_dossier.dart';
import 'dart:convert';
import 'package:flutter_test/flutter_test.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';
import 'package:star_gate_runner/core/character_mechanics.dart';
import 'package:star_gate_runner/core/front.dart';
import 'package:star_gate_runner/core/generation.dart';
import 'package:star_gate_runner/core/repair.dart';
import 'package:star_gate_runner/core/gate_actions.dart';
import 'package:star_gate_runner/store.dart';
import 'package:star_gate_runner/narrator.dart';

RecordMap copy(Map m) => jsonDecode(jsonEncode(m));
RecordMap witness() => {
      'id': 'local-1',
      'locationId': 'LOC005',
      'name': 'Vara',
      'faction': 'RUNR',
      'injuries': ['scar'],
      'alive': true,
      'memory': ['Owes the courier a favor'],
      'dossier': {
        'Identity': {'name': 'Vara', 'age': 35},
        'Economy': {'credits': 0},
        'Inventory': [],
        'Relationships': {'currentRelationship': 'Married'}
      },
      'protectedPaths': ['dossier.Appearance.hair']
    };
SheetRepair repair(RecordMap n) => SheetRepair.propose(n,
    location: 'LOC005',
    locationName: 'Dathomir',
    reason: 'Surveying the breach');
RecordMap pc() => {
      'name': 'N',
      'mechanics': CharacterMechanics.compile(
          {'combat aptitude': 100, 'reflexes': 100}, [])
    };
const request = {
  'locationId': 'LOC005',
  'npcRequests': [
    {
      'reason': 'Keeping watch',
      'locks': {'faction': 'RUNR', 'stage': 'Initiate'}
    }
  ],
  'gateRequest': {
    'reason': 'A seam opens',
    'locks': {
      'rank': 'S',
      'size': 'Large',
      'entityType': 'Force-altered entity',
      'classification': 'Chronos'
    }
  }
};
const scene = {
  'locationId': 'LOC005',
  'prose': 'Vara works as a Gate Engineer.',
  'objective': 'Investigate',
  'choices': ['a', 'b', 'c', 'd', 'e', 'f']
};
RecordMap input() => {
      'previousScene': scene,
      'localGates': [],
      'day': 2,
      'approximateShiftHour': 22,
      'turn': 1
    };

class Scripted extends Narrator {
  final List<RecordMap> replies;
  final calls = <RecordMap>[];
  final policies = <String>[];
  Scripted(this.replies)
      : super(
            endpoint: Uri.parse('https://example.invalid'),
            model: 'stub',
            key: '',
            provider: 'test');
  @override
  Future<String> generate(String system, RecordMap context) async {
    policies.add(system);
    calls.add(copy(context));
    return jsonEncode(replies.removeAt(0));
  }
}

Future<(Opening, GenerationBatch)> play(Scripted n,
        {List<RecordMap> locals = const []}) =>
    generateScene(n, input(), {'LOC005': 'Dathomir'}, [], residents: locals);
void main() {
  test('review notes only travel with the final sandbox reply', () async {
    final flags = [
      {'cat': 'tone', 'sev': 'med', 'engine': 'a', 'expect': 'b', 'why': 'c'}
    ];
    final result = await play(Scripted([
      {...scene, 'flags': flags}
    ]));
    expect(result.$1.flags, flags);
    expect(result.$1.toJson(), scene);
    await expectLater(
        play(Scripted([
          {...request, 'flags': flags},
          scene
        ])),
        throwsFormatException);
  });

  test(
      'An unplaced actor never selects opening cards. The confirmed site selects the final guidance.',
      () async {
    final narrator = Scripted([request, scene]);
    final context = input()..remove('previousScene');
    context['npcDirectory'] = [
      {'faction_id': 'NOCT'},
      {'loc_id': 'LOC005', 'faction_id': 'RUNR'},
      {'loc_id': 'LOC005', 'faction_id': 'RUNR'},
    ];
    await generateScene(narrator, context, {'LOC005': 'Dathomir'}, []);
    expect(narrator.policies.first, isNot(contains('Narrator flavour cards')));
    expect(narrator.policies.last, contains('Location LOC005:'));
    expect('Faction RUNR:'.allMatches(narrator.policies.last), hasLength(1));
    expect(jsonEncode(narrator.calls.last),
        isNot(contains('Narrator flavour cards')));
  });

  test(
      'All domain laws preserve deterministic draws and the three special rules',
      () {
    expect(gateLaws, hasLength(18));
    expect(guardianTraits.toSet(), hasLength(12));
    expect(relicForms.toSet(), hasLength(10));
    for (final law in gateLaws.keys) {
      final g = Gate.generate(73, 'B', classification: law);
      final record = g.toJson();
      expect(record, Gate.generate(73, 'B', classification: law).toJson());
      expect(g.traits.toSet(), hasLength(3));
      expect(record.containsKey('clock'), law == 'Chronos');
      expect(record.containsKey('nemesis'), law == 'Nemesis');
      expect(record.containsKey('links'), law == 'Nexus');
    }
  });
  test(
      'slot repair retains wounds, casualty state, phase, inventory and original identity',
      () {
    final g = copy(Gate.generate(11, 'A',
            location: 'LOC005', entityType: 'Force-altered entity')
        .toJson());
    final profile = pc();
    resolveGate(g, profile, 'id', 'enter');
    final initial = gateDossier(g);
    expect(initial.length, 35);
    expect(initial['Validation'].values.every((v) => v == true), true);
    final residents = g['rooms'][0]['inhabitants'];
    final guardian = g['rooms'].last['inhabitants'].single;
    final id = guardian['id'];
    residents.first['state']['status'] = 'defeated';
    residents.first['dossier'].remove('Appearance');
    expect(SheetRepair.checkRoom(g), isEmpty);
    g['currentRoom'] = g['rooms'].length - 1;
    guardian['state']['phase'] = 2;
    guardian['state']['hp'] = 1;
    guardian['state']['injuries'] = ['Scar'];
    guardian['dossier']['Inventory'] = [];
    guardian['dossier']['Encounter'].remove('abilities');
    expect(SheetRepair.checkRoom(g).single['added'],
        contains('dossier.Encounter.abilities'));
    expect(SheetRepair.checkRoom(g), isEmpty);
    final after = g['rooms'].last['inhabitants'].single;
    expect(after['id'], id);
    expect(after['state'], guardian['state']);
    expect(after['dossier']['Inventory'], isEmpty);
    resolveGate(g, profile, 'id', 'duel');
    expect(profile.containsKey('recovered'), false);
  });
  test(
      'PC autofill respects authored facts and skips inapplicable profile ranges',
      () {
    final p = {
      ...pc(),
      'age': 32,
      'class': 'Scout',
      'backstory': 'A volunteer pilot.'
    };
    final out = completePlayer(p, 'x');
    expect(out['mechanics'], p['mechanics']);
    expect(out['backgroundDetails'].containsKey('formativeEvent'), false);
    expect(completePlayer(out, 'y'), out);
    expect(
        completePlayer({...p, 'age': 18}, 'y').containsKey('backgroundDetails'),
        false);
  });
  test('25 affiliations, stable keys and three original compiler locks', () {
    expect(catalog.length, 25);
    for (final f in catalog.keys) {
      final n = NpcCompiler.generate('$f-1',
          location: 'Dathomir', reason: 'Test', locks: {'faction': f});
      expect(n['faction'], f);
      expect(n['dossier'].keys.last, 'Inventory');
      expect(
          residentView({...n, 'locationId': 'LOC005', 'sceneReason': 'Test'},
              'Dathomir')['needsCompletion'],
          isNull);
    }
    for (final l in [
      {'faction': 'NIGH', 'sex': 'Male'},
      {'faction': 'JEDI', 'CRP': 99},
      {'faction': 'NONE', 'stage': 'Initiate'}
    ]) {
      expect(
          () => NpcCompiler.generate('x',
              location: 'Test', reason: 'Test', locks: l),
          throwsFormatException);
    }
  });
  test('all sites, ranks, 7 forms and inventory custody', () {
    final observed = <String>{}, ids = <String>{};
    for (final e in sites.entries) {
      for (final rank in ranksOfPower) {
        final gate =
            Gate.generate(88, rank, location: e.key, hour: 21, bleeding: true);
        expect(gate.guardian['dossier']['Encounter']['role'], 'Guardian');
        expect(
            gate.layout[gate.layout.length - 2].inhabitants[3]['dossier']
                ['Encounter']['family'],
            gate.guardian['dossier']['Encounter']['family']);
        for (final n in gate.inhabitants) {
          final d = n['dossier'], c = d['Encounter'];
          expect(ids.add(n['id']), true);
          expect(n['gateId'], gate.id);
          expect(d.keys.last, 'Inventory');
          expect(n['attributes'].length, 8);
          expect(c['rank'], rank);
          expect(e.value.foes, contains(c['family']));
          observed.add(c['type']);
          expect(c['abilities'], contains('Night pursuit'));
          if (c['type'] != Body.fighter.label) {
            expect(d.containsKey('Relationships'), false);
            expect(d.containsKey('Economy'), false);
          }
          for (final i in d['Inventory']) {
            expect(ids.add(i['id']), true);
            expect(i['possessorId'], n['id']);
          }
        }
      }
    }
    expect(observed.length, 7);
    expect(
        () => Gate.generate(1, 'E',
            location: 'LOC005', entityType: Body.machine.label),
        throwsFormatException);
  });
  test('offline inspection, second phase, replay and one salvage', () {
    final f = Front()
      ..act('go:5')
      ..act('start')
      ..act('solo')
      ..act('formation');
    expect(Front.restore(f.save).gate.toJson(), f.gate.toJson());
    f.act('exploit');
    while (f.page == 'inside' && !f.second) {
      f.act(f.focus > 0 ? 'counter' : 'push');
    }
    expect(f.gate.guardian['state']['phase'], 2);
    f.act('push');
    f.act('salvage');
    expect(() => f.act('salvage'), throwsStateError);
    expect(Front.restore(f.save).salvage, f.salvage);
  });
  test(
      'sparse legacy sheet keeps all known values, even empty lists, and second pass is empty',
      () {
    final n = witness(), baseline = copy(n);
    final r = repair(n);
    expect(n, baseline);
    expect(r.after['dossier']['Economy']['credits'], 0);
    expect(r.after['dossier']['Inventory'], isEmpty);
    expect(r.after['dossier']['Appearance'].containsKey('hair'), false);
    expect(
        r.after['dossier']['Relationships']['currentRelationship'], 'Married');
    expect(r.after['injuries'], n['injuries']);
    expect(r.after['memory'], n['memory']);
    expect(r.after['dossier']['Identity']['age'], 35);
    expect(repair(r.after).added, isEmpty);
    expect(repair(r.after).after, r.after);
    expect(
        repair({
          'id': 'sparse',
          'locationId': 'LOC005',
          'lostItems': ['blaster']
        }).after['dossier']['Inventory'],
        isEmpty);
  });
  test('incompatible known values and invalid repair targets stop safely', () {
    for (final delta in [
      {'name': 'Someone else'},
      {'canon': true},
      {'alive': false},
      {'locationId': 'LOC001'},
      {'faction': 'JEDI', 'CRP': 77},
      {'gateId': 'foreign'}
    ]) {
      expect(() => repair({...witness(), ...delta}), throwsFormatException);
    }
  });
  test('repair review, rejection and evidence for a story lock', () async {
    final req = {
      'locationId': 'LOC005',
      'npcRepairs': [
        {
          'id': 'local-1',
          'reason': 'Inspect the breach',
          'facts': {'class': 'Gate Engineer'},
          'evidence': scene['prose']
        }
      ]
    };
    for (final approve in [false, true]) {
      final bot = Scripted([
        req,
        {
          ...scene,
          if (approve) 'approvedRepairs': ['local-1']
        }
      ]);
      final (_, b) = await play(bot, locals: [witness()]);
      expect(b.repairs.length, approve ? 1 : 0);
      expect(bot.calls.last['repairCandidates'].single['occupation'],
          'Gate Engineer');
      expect(
          jsonEncode(bot.calls.last), isNot(contains('Private preferences')));
    }
    await expectLater(play(Scripted([req]), locals: []), throwsFormatException);
    final bad = copy(req);
    bad['npcRepairs'][0]['facts']['class'] = 'Sith Warrior';
    await expectLater(
        play(Scripted([bad]), locals: [witness()]), throwsFormatException);
  });
  test('narrator receives no secrets, boss, future rooms or uncommitted loot',
      () async {
    final bot = Scripted([request, scene]);
    final (_, b) = await play(bot);
    final g = b.gate!;
    expect(g['rooms'].length, 6);
    final visible = jsonEncode(bot.calls.last);
    for (final key in [
      'Thorn Widow',
      'Private preferences',
      'dossier',
      'Inventory',
      'bossId',
      'attributes',
      'relic'
    ]) {
      expect(visible, isNot(contains(key)));
    }
    expect(b.npcs.single['dossier']['Faction']['stage'], 'Initiate');
    final p = pc();
    resolveGate(g, p, 'pc', 'enter');
    expect(publicGate(g)['visible'].first['form'], 'Force-altered entity');
    expect(jsonEncode(publicGate(g)), isNot(contains('Thorn Widow')));
    while (g['status'] == 'inside') {
      resolveGate(g, p, 'pc', 'duel');
    }
    expect(g['clock']['elapsed'], 7);
    expect(p['recovered'].length, 1);
    expect(() => resolveGate(g, p, 'pc', 'duel'), throwsStateError);
    await expectLater(
        play(Scripted([request, request])), throwsFormatException);
    await expectLater(
        play(Scripted([
          request,
          {...scene, 'locationId': 'LOC004'}
        ])),
        throwsFormatException);
  });
  test(
      'schema upgrades, same-row repair, rollback, persistence, stale writes and duplicate claims',
      () async {
    sqfliteFfiInit();
    final db = await databaseFactoryFfi.openDatabase(inMemoryDatabasePath);
    addTearDown(db.close);
    await db.execute(
        'CREATE TABLE world (id INTEGER PRIMARY KEY,day INTEGER,turn INTEGER,active TEXT,order66 INTEGER)');
    await db.execute('INSERT INTO world VALUES (1,2,1,NULL,0)');
    await db.execute(
        'CREATE TABLE events (id INTEGER PRIMARY KEY,action_id TEXT UNIQUE,day INTEGER,turn INTEGER,kind TEXT,payload TEXT)');
    await db.execute(
        'CREATE TABLE characters(id TEXT PRIMARY KEY,profile TEXT,alive INTEGER)');
    await Store.installGeneration(db);
    await Store.installGeneration(db);
    final s = Store(db), u = await s.read();
    await db.insert('generated_npcs', {
      'id': 'local-1',
      'location_id': 'LOC005',
      'profile': jsonEncode(witness())
    });
    final r = repair((await s.residents()).single);
    final (_, batch) = await play(Scripted([request, scene]));
    Future<void> save(GenerationBatch b) =>
        s.commitScene(expected: u, profile: pc(), scene: scene, batch: b);
    await expectLater(save(GenerationBatch(repairs: [r], npcs: [witness()])),
        throwsA(anything));
    expect((await s.residents()).single, witness());
    await save(
        GenerationBatch(repairs: [r], gate: batch.gate, npcs: batch.npcs));
    expect((await s.residents()).first, r.after);
    await expectLater(save(batch), throwsStateError);
    final id = batch.gate!['id'];
    final turn = await s.read();
    await s.gateAction(turn, id, 'enter');
    await expectLater(s.gateAction(turn, id, 'duel'), throwsStateError);
    for (var i = 0; i < 7; i++) {
      await Store(db).gateAction(await s.read(), id, 'duel');
    }
    expect((await s.gateViews('LOC005')).single['status'], 'cleared');
    await expectLater(
        s.gateAction(await s.read(), id, 'duel'), throwsStateError);
    expect((await s.profile(turn.activeCharacter!))['recovered'].length, 1);
  });
}
