import 'civic.dart';
import 'routes.dart';

const hiddenSites = {'LOC027', 'LOC028', 'LOC032', 'LOC033'};

/// Keep the full seed inside the engine. A caller never serializes this object.
class SandboxContext {
  SandboxContext(this.seed, this.day, this.hour);
  final Map seed;
  final int day, hour;
  final timeline = Timeline();

  late final places = {
    for (final row in seed['locations'])
      row['location_id'] as String: row as Map
  };

  Map<String, String> allowed(String? current) => {
        for (final e in places.entries)
          if (!hiddenSites.contains(e.key) || e.key == current)
            e.key: e.value['name'] as String
      };

  String? _position(Map npc, Map routine) {
    final where = routine['where'];
    if (where == null) return npc['loc_id'];
    if (where is! String) return null;
    for (final entry in places.entries) {
      final name = entry.value['name'];
      if (where == name ||
          where.startsWith('$name · ') ||
          where.startsWith('$name — ')) {
        return entry.key;
      }
    }
    return null;
  }

  Map<String, dynamic> select(String? current, List history) {
    final names = history.reversed
        .take(3)
        .map((h) => h['scene']?['prose'] ?? '')
        .join('\n');
    final directory = <dynamic>[], mentioned = <Map>[];
    for (final row in seed['npcs']) {
      final routine = timeline.brief(row, day, hour);
      if (routine['alive'] == false) continue;
      final at = _position(row, routine);
      if (at == null || (hiddenSites.contains(at) && at != current)) continue;
      if (current == null) {
        directory.add([row['npc_id'], row['name'], at, row['faction_id']]);
        continue;
      }
      if (at != current &&
          (mentioned.length >= 6 || !names.contains(row['name']))) continue;
      final view = {
        for (final k in [
          'npc_id',
          'name',
          'species',
          'role',
          'faction_id',
          'dialogue_voice',
          'key_traits'
        ])
          k: row[k],
        if (at == current)
          'routine': {
            for (final k in ['where', 'activity', 'onDuty'])
              if (routine.containsKey(k)) k: routine[k]
          }
      };
      if (at == current) {
        directory.add(view);
      } else {
        mentioned.add(view);
      }
    }
    final city = current == null
        ? null
        : civic[int.tryParse(current.replaceFirst('LOC', ''))];
    return {
      'npcDirectory': directory,
      if (mentioned.isNotEmpty) 'mentionedElsewhere': mentioned,
      'locations': [
        for (final e in places.entries)
          if (!hiddenSites.contains(e.key))
            {
              for (final k in ['location_id', 'name', 'type']) k: e.value[k]
            }
      ],
      if (current != null) 'currentLocation': places[current],
      if (city != null)
        'publicInstitutions': {
          current: {
            'authority': city.authority(day),
            'market': city.market,
            'council': city.chamber,
            'school': city.college,
            'outpost': city.post,
            'issue': city.issue
          }
        }
    };
  }
}

/// Clip a display string by Unicode code points without splitting a surrogate pair.
String clipScene(String s, int n, {bool tail = false}) {
  final chars = s.runes.toList();
  if (chars.length <= n) return s;
  return String.fromCharCodes(
      tail ? chars.skip(chars.length - n) : chars.take(n));
}

List<dynamic> lightweightHistory(List rows) {
  final latest = rows.reversed.take(24).toList().reversed.toList();
  return [
    for (final (i, h) in latest.indexed)
      if (i >= latest.length - 3)
        h
      else
        clipScene(
            [
              h['day'],
              h['turn'],
              h['action'],
              h['scene']?['objective'],
              h['scene']?['prose']
            ].whereType<Object>().join(' · ').replaceAll(RegExp(r'\s+'), ' '),
            160)
  ];
}
