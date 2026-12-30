import 'dart:io';
import 'dart:convert';
import 'core/generation.dart';
import 'core/gate_actions.dart';
import 'core/repair.dart';
import 'core/gate.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';
import 'package:path/path.dart' as p;
import 'package:path_provider/path_provider.dart';
import 'universe.dart';
import 'core/action_resolution.dart';
import 'core/narrative_context.dart';

class Store {
  final Database db;
  Store(this.db);
  static Future<void> installGeneration(DatabaseExecutor db) async {
    await db.execute(
        'CREATE TABLE IF NOT EXISTS generated_npcs(id TEXT PRIMARY KEY, location_id TEXT NOT NULL, profile TEXT NOT NULL)');
    await db.execute(
        'CREATE TABLE IF NOT EXISTS generated_gates(id TEXT PRIMARY KEY, location_id TEXT NOT NULL, profile TEXT NOT NULL)');
    await db.execute(
        'CREATE INDEX IF NOT EXISTS gate_sites ON generated_gates(location_id)');
  }

  static Future<Store> open() async {
    if (Platform.isWindows || Platform.isLinux || Platform.isMacOS) {
      sqfliteFfiInit();
      databaseFactory = databaseFactoryFfi;
    }
    final dir = await getApplicationSupportDirectory();
    await dir.create(recursive: true);
    final db = await openDatabase(p.join(dir.path, 'universe.sqlite'),
        version: 3,
        onUpgrade: (d, old, v) => installGeneration(d),
        onCreate: (d, v) async {
          await d.execute(
              'CREATE TABLE world(id INTEGER PRIMARY KEY CHECK(id=1), day INTEGER NOT NULL, turn INTEGER NOT NULL, active TEXT, order66 INTEGER NOT NULL)');
          await d.execute(
              'CREATE TABLE characters(id TEXT PRIMARY KEY, profile TEXT NOT NULL, alive INTEGER NOT NULL)');
          await d.execute(
              'CREATE TABLE events(id INTEGER PRIMARY KEY AUTOINCREMENT, action_id TEXT UNIQUE NOT NULL, day INTEGER NOT NULL, turn INTEGER NOT NULL, kind TEXT NOT NULL, payload TEXT NOT NULL)');
          await installGeneration(d);
          await d.insert('world', {'id': 1, 'day': 1, 'turn': 0, 'order66': 0});
        });
    return Store(db);
  }

  Future<Universe> read([DatabaseExecutor? executor]) async {
    final r = (await (executor ?? db).query('world')).single;
    return Universe(
        day: r['day'] as int,
        turn: r['turn'] as int,
        activeCharacter: r['active'] as String?,
        order66: r['order66'] == 1);
  }

  Future<Universe> apply(String actionId, String kind,
          {int days = 0, Map<String, dynamic>? profile}) async =>
      db.transaction((t) async {
        final old = await read(t);
        if ((await t
                .query('events', where: 'action_id=?', whereArgs: [actionId]))
            .isNotEmpty) return old;
        late Universe next;
        switch (kind) {
          case 'enter':
            if (profile == null) throw ArgumentError('Profile required');
            final id = actionId;
            next = old.enter(id);
            await t.insert('characters',
                {'id': id, 'profile': jsonEncode(profile), 'alive': 1});
            break;
          case 'advance':
            next = old.advance(days);
            break;
          case 'death':
            next = old.die();
            await t.update('characters', {'alive': 0},
                where: 'id=?', whereArgs: [old.activeCharacter]);
            break;
          default:
            throw ArgumentError('Unknown action');
        }
        if (!old.order66 && next.order66)
          await t.insert('events', {
            'action_id': 'anchor:order66',
            'day': 100,
            'turn': next.turn,
            'kind': 'order66',
            'payload': '{}'
          });
        await t.insert('events', {
          'action_id': actionId,
          'day': next.day,
          'turn': next.turn,
          'kind': kind,
          'payload': jsonEncode({
            'days': days,
            'character': next.activeCharacter ?? old.activeCharacter
          })
        });
        await t.update(
            'world',
            {
              'day': next.day,
              'turn': next.turn,
              'active': next.activeCharacter,
              'order66': next.order66
            },
            where: 'id=1');
        return next;
      });
  Future<Map<String, dynamic>> profile(String id) async =>
      jsonDecode((await db.query('characters', where: 'id=?', whereArgs: [id]))
          .single['profile'] as String) as Map<String, dynamic>;
  Future<Map<String, dynamic>?> latestScene() async {
    final u = await read();
    if (u.activeCharacter == null) return null;
    final rows = await db.query('events',
        where: 'kind=?', whereArgs: ['scene'], orderBy: 'id DESC');
    for (final row in rows) {
      final p = jsonDecode(row['payload'] as String);
      if (p['character'] == u.activeCharacter)
        return Map<String, dynamic>.from(p['scene']);
    }
    return null;
  }

  Future<List<Map<String, dynamic>>> narrativeHistory(String? character) async {
    if (character == null) return [];
    final rows = await db.query('events',
        where: 'kind=?', whereArgs: ['scene'], orderBy: 'id DESC');
    final entries = <Map<String, dynamic>>[];
    for (final row in rows) {
      final p = jsonDecode(row['payload'] as String);
      if (p['character'] != character) continue;
      entries.add({
        'day': row['day'],
        'turn': row['turn'],
        'action': p['action'],
        'scene': p['scene']
      });
      if (entries.length >= 24) break;
    }
    return recentNarrativeHistory(entries);
  }

  Future<void> commitCheck(
          {required Universe expected,
          required String domain,
          required String difficulty}) async =>
      db.transaction((t) async {
        final old = await read(t);
        if (old.turn != expected.turn ||
            old.activeCharacter != expected.activeCharacter ||
            old.day != expected.day) throw StateError('Universe changed');
        final id = old.activeCharacter;
        if (id == null) throw StateError('No active character');
        final row = (await t.query('characters',
                where: 'id=? AND alive=1', whereArgs: [id]))
            .single;
        final profile =
            jsonDecode(row['profile'] as String) as Map<String, dynamic>;
        final next = ActionResolution.resolve(profile, domain, difficulty);
        final turn = old.turn + 1;
        await t.update('characters', {'profile': jsonEncode(next)},
            where: 'id=?', whereArgs: [id]);
        await t.insert('events', {
          'action_id': 'check:$turn',
          'day': old.day,
          'turn': turn,
          'kind': 'check',
          'payload': jsonEncode(
              {'character': id, 'result': next['runtime']['lastCheck']})
        });
        await t.update('world', {'turn': turn}, where: 'id=1');
      });
  Future<List<RecordMap>> residents() async => [
        for (final row in await db.query('generated_npcs'))
          <String, dynamic>{
            ...jsonDecode(row['profile'] as String) as RecordMap,
            'id': row['id'],
            'locationId': row['location_id']
          }
      ];
  Future<List<RecordMap>> gateViews(String? location) async {
    final rows = await db.query('generated_gates',
        where: location == null ? null : 'location_id=?',
        whereArgs: location == null ? null : [location],
        orderBy: 'rowid DESC');
    final result = <RecordMap>[];
    final closed = <String>{};
    for (final row in rows) {
      final g = jsonDecode(row['profile'] as String) as RecordMap;
      if (g['status'] == 'inside') SheetRepair.checkRoom(g);
      if (g['status'] == 'cleared' && !closed.add(g['locationId'])) continue;
      result.add(publicGate(g));
    }
    return result;
  }

  Future<void> gateAction(
          Universe expected, String gateId, String command) async =>
      db.transaction((t) async {
        final old = await read(t);
        final id = old.activeCharacter;
        if (id == null ||
            id != expected.activeCharacter ||
            old.day != expected.day ||
            old.turn != expected.turn) throw StateError('Stale Gate command');
        final row = (await t
                .query('generated_gates', where: 'id=?', whereArgs: [gateId]))
            .single;
        final gate = jsonDecode(row['profile'] as String) as RecordMap;
        final history = await t.query('events',
            where: 'kind=?', whereArgs: ['scene'], orderBy: 'id DESC');
        final latest = history
            .map((r) => jsonDecode(r['payload'] as String))
            .firstWhere((e) => e['character'] == id);
        if (latest['scene']['locationId'] != gate['locationId'])
          throw StateError('Gate is elsewhere');
        final pc = (await t.query('characters',
                where: 'id=? AND alive=1', whereArgs: [id]))
            .single;
        final profile = jsonDecode(pc['profile'] as String) as RecordMap;
        final repairs = SheetRepair.checkRoom(gate);
        final previousRoom = gate['currentRoom'];
        resolveGate(gate, profile, id, command);
        if (gate['currentRoom'] != previousRoom)
          repairs.addAll(SheetRepair.checkRoom(gate));
        final turn = old.turn + 1;
        await t.update('characters', {'profile': jsonEncode(profile)},
            where: 'id=?', whereArgs: [id]);
        await t.update('generated_gates', {'profile': jsonEncode(gate)},
            where: 'id=?', whereArgs: [gateId]);
        await t.insert('events', {
          'action_id': 'gate:$turn',
          'day': old.day,
          'turn': turn,
          'kind': 'gate',
          'payload': jsonEncode({
            'character': id,
            'gateId': gateId,
            'command': command,
            'repairs': repairs,
            'result': gate['lastResult']
          })
        });
        await t.update('world', {'turn': turn}, where: 'id=1');
      });
  Future<void> commitScene(
          {required Universe expected,
          required Map<String, dynamic> profile,
          required Map<String, dynamic> scene,
          String? action,
          GenerationBatch batch = const GenerationBatch()}) async =>
      db.transaction((t) async {
        final old = await read(t);
        if (old.turn != expected.turn ||
            old.day != expected.day ||
            old.activeCharacter != expected.activeCharacter)
          throw StateError('Universe changed during generation');
        for (final repair in batch.repairs) {
          if (repair.after['locationId'] != scene['locationId'])
            throw StateError('Repair location changed');
          final current = (await t.query('generated_npcs',
                  where: 'id=?', whereArgs: [repair.id]))
              .single;
          final stored = <String, dynamic>{
            ...jsonDecode(current['profile'] as String) as RecordMap,
            'id': current['id'],
            'locationId': current['location_id']
          };
          if (jsonEncode(stored) != jsonEncode(repair.before))
            throw StateError('Stale sheet repair');
          await t.update(
              'generated_npcs', {'profile': jsonEncode(repair.after)},
              where: 'id=?', whereArgs: [repair.id]);
        }
        for (final n in [...batch.npcs, if (batch.gate != null) batch.gate!]) {
          if (n['locationId'] != scene['locationId'])
            throw StateError('Location mismatch');
          await t.insert(
              identical(n, batch.gate) ? 'generated_gates' : 'generated_npcs', {
            'id': n['id'],
            'location_id': n['locationId'],
            'profile': jsonEncode(n)
          });
        }
        final id = old.activeCharacter ??
            'pc:${DateTime.now().microsecondsSinceEpoch}';
        if (old.activeCharacter == null)
          await t.insert('characters',
              {'id': id, 'profile': jsonEncode(profile), 'alive': 1});
        final turn = old.turn + 1;
        await t.insert('events', {
          'action_id': 'scene:$turn',
          'day': old.day,
          'turn': turn,
          'kind': 'scene',
          'payload': jsonEncode({
            'character': id,
            'scene': scene,
            'action': action,
            'repairs': [
              for (final r in batch.repairs)
                {'id': r.id, 'reason': r.reason, 'added': r.added, 'turn': turn}
            ],
            'spawned': [
              for (final npc in batch.npcs) npc['id'],
              if (batch.gate != null) batch.gate!['id']
            ]
          })
        });
        await t.update('world', {'active': id, 'turn': turn}, where: 'id=1');
      });
}
