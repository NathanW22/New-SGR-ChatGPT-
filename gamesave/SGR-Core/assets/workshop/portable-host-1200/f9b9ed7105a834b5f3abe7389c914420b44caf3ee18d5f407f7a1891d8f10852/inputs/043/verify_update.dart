import 'dart:convert';
import 'dart:io';
import '../lib/core/front.dart';
import '../lib/core/repair.dart';

void require(bool ok) {
  if (!ok) throw const FormatException('Conflicting save data');
}

Future<void> main() async {
  final request = jsonDecode(await stdin.transform(utf8.decoder).join());
  final updates = <RecordMap>[],
      changes = <String>[],
      ids = <String>{},
      items = <String>{},
      open = <String>{};
  final result = <String, dynamic>{'repaired': updates, 'changes': changes};
  for (final g in request['gates']) {
    final rooms = g['rooms'] as List;
    final index = g['currentRoom'] as int;
    final status = g['status'];
    require(g['schema'] == 1 &&
        sites.containsKey(g['locationId']) &&
        ranksOfPower.contains(g['rank']) &&
        gateLaws.containsKey(g['classification']) &&
        index >= 0 &&
        index < rooms.length &&
        ['open', 'inside', 'cleared'].contains(status));
    require(status == 'cleared' || open.add(g['locationId']));
    require(status != 'cleared' || index == rooms.length - 1);
    require(status != 'open' || index == 0);
    final repairs = SheetRepair.checkRoom(g);
    if (repairs.isNotEmpty) updates.add(g);
    for (final r in repairs) {
      changes.add("${r['id']} restored ${r['added'].length} absent fields");
    }
    for (var i = 0; i < rooms.length; i++) {
      final room = rooms[i];
      final people = room['inhabitants'] as List;
      require(people.isNotEmpty && people.length == room['bindings'].length);
      for (var j = 0; j < people.length; j++) {
        final n = people[j],
            binding = room['bindings'][j],
            e = n['dossier']['Encounter'];
        final defeated = i < index || status == 'cleared';
        require(ids.add(n['id']) &&
            n['id'] == binding['id'] &&
            n['gateId'] == g['id'] &&
            e['family'] == binding['family'] &&
            e['role'] == binding['role'] &&
            e['roomIndex'] == i &&
            e['rank'] == g['rank'] &&
            sites[g['locationId']]!.foes.contains(e['family']) &&
            (n['id'] == g['bossId']) == (i == rooms.length - 1) &&
            n['state']['status'] == (defeated ? 'defeated' : 'active') &&
            (defeated ? n['state']['hp'] == 0 : n['state']['hp'] > 0) &&
            [1, 2].contains(n['state']['phase']));
        for (final item in n['dossier']['Inventory']) {
          require(items.add(item['id']) &&
              (item['possessorId'] == n['id'] || item['recoverable'] == false));
        }
      }
    }
  }
  if (request['dispatch'] != null) {
    final f = Front.restore(jsonEncode(request['dispatch']));
    require(jsonEncode(jsonDecode(f.save)['events']) ==
        jsonEncode(request['dispatch']['events']));
    f.view();
    result['dispatch'] = {
      'day': f.day,
      'page': f.page,
      'commands': f.events.length,
      'health': f.health,
      'xp': f.xp
    };
  }
  stdout.write(jsonEncode(result));
}
