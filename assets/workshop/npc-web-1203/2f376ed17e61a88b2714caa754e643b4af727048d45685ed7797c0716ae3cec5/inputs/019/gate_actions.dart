import 'gate.dart';
import 'character_mechanics.dart';

/// Resolve an explicit player command on a private snapshot inside Store's
/// transaction. Never accept a narrator-supplied state delta.
void resolveGate(RecordMap g, RecordMap profile, String player, String action) {
  final rooms = g['rooms'] as List;
  final index = g['currentRoom'] as int;
  if (g['status'] == 'open' && action == 'enter' && g['reserved'] != true) {
    g['status'] = 'inside';
    g['lastResult'] = 'Entered the breach.';
    if (g['nemesis'] != null) {
      g['nemesis']['targetId'] = player;
      g['nemesis']['meetings'] = 1;
    }
    return;
  }
  if (g['status'] != 'inside' ||
      !['duel', 'engineering', 'force'].contains(action))
    throw StateError('Gate action unavailable');
  final room = rooms[index], roster = room['inhabitants'] as List;
  final boss = index == rooms.length - 1;
  final stats = profile['mechanics'] as RecordMap;
  final runtime = profile['runtime'] ??= <String, dynamic>{};
  final power = CharacterMechanics.score(stats, action);
  if (action == 'force') {
    final force = runtime['force'] ?? stats['maxForce'];
    if (force < 10) throw StateError('Insufficient Force reserves');
    runtime['force'] = force - 10;
  }
  final pressure = roster
      .map((n) => n['dossier']['Encounter']['pressure'] as int)
      .reduce((a, b) => a > b ? a : b);
  final focus = roster.first['dossier']['Encounter'];
  final advantage = switch (focus['type']) {
    'Mechanical construct' || 'Hybrid entity' => 'engineering',
    'Spiritual entity' ||
    'Anomalous entity' ||
    'Force-altered entity' =>
      'force',
    _ => 'duel'
  };
  final clock = g['clock'];
  if (clock != null) clock['elapsed']++;
  final phaseTwo = boss && roster.single['state']['phase'] == 2;
  final target = 32 +
      6 * ranksOfPower.indexOf(g['rank']) +
      pressure * 3 +
      (boss ? 6 : 0) +
      (phaseTwo ? 5 : 0) +
      (clock != null && clock['elapsed'] > clock['limit'] ? 5 : 0);
  final score =
      power + (action == advantage ? 10 : 0) + ((room['insight'] ?? 0) as int);
  if (score < target) {
    room['insight'] = (room['insight'] ?? 0) + 8;
    g['lastResult'] =
        '$action held at ${room['room']} ($score/$target). You read the pattern. Next attempt +${room['insight']}.';
    return;
  }
  if (boss && !phaseTwo) {
    final state = roster.single['state'];
    state['phase'] = 2;
    state['hp'] = state['maxHp'] ~/ 2;
    room['insight'] = 0;
    g['lastResult'] =
        '${roster.single['name']} enters phase two. ${focus['phaseTwo']}.';
    return;
  }
  for (final npc in roster) {
    npc['state']['status'] = 'defeated';
    npc['state']['hp'] = 0;
  }
  g['lastResult'] = '${room['room']} cleared by $action.';
  if (!boss) {
    g['currentRoom'] = index + 1;
    return;
  }
  g['status'] = 'cleared';
  final item = (roster.single['dossier']['Inventory'] as List)
      .where((i) =>
          i['recoverable'] == true &&
          i['name'] == g['material'] &&
          i['possessorId'] == roster.single['id'])
      .lastOrNull;
  if (item == null) {
    g['lastResult'] = 'Guardian defeated. No unclaimed material remains.';
    return;
  }
  item['possessorId'] = player;
  item['possessor'] = profile['name'];
  item['storage'] = 'Recovered';
  item['recoverable'] = false;
  final bag = profile['recovered'] ??= [];
  if (bag.any((i) => i['id'] == item['id']))
    throw StateError('Duplicate salvage');
  bag.add(RecordMap.from(item));
  g['lastResult'] = 'Guardian defeated. Recovered ${item['name']}.';
}
