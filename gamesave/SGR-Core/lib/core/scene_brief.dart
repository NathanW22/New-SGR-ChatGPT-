/// One read-only projection for linked Play, the portable host and Story Forge.
/// No calendar, generator calls, writes or player decisions belong here.
typedef Brief = Map<String, dynamic>;

bool sceneVisible(Map value) =>
    value['known'] != false &&
    value['private'] != true &&
    value['hidden'] != true &&
    ['public', 'player', 'observed'].contains(value['visibility'] ?? 'public');

List<String> _texts(dynamic entries) => entries is List
    ? entries.whereType<String>().where((s) => s.trim().isNotEmpty).toList()
    : [];

int? sceneMinute(dynamic day, dynamic time) {
  if (day is! int ||
      day < 1 ||
      time is! String ||
      !RegExp(r'^(?:[01]\d|2[0-3]):[0-5]\d$').hasMatch(time)) return null;
  return day * 1440 +
      int.parse(time.substring(0, 2)) * 60 +
      int.parse(time.substring(3));
}

int? sceneMeeting(String label) {
  final match =
      RegExp(r'^Day\s+([1-9]\d*)\s+(\d\d:\d\d)$', caseSensitive: false)
          .firstMatch(label.trim());
  return match == null ? null : sceneMinute(int.tryParse(match[1]!), match[2]);
}

String? _item(dynamic value) {
  if (value is String) return value;
  if (value is! Map ||
      !sceneVisible(value) ||
      value['available'] == false ||
      value['consumed'] == true ||
      value['broken'] == true ||
      value['accessible'] == false ||
      ['spent', 'lost', 'destroyed', 'stored', 'consumed']
          .contains(value['status'])) return null;
  final qty = value['quantity'] ?? value['count'] ?? 1;
  if (qty is! num || qty <= 0 || value['name'] is! String) return null;
  return value['name'];
}

const _trackers = {
  'tracker',
  'tracking device',
  'tracking beacon',
  'homing beacon',
  'tracking tag',
  'tracking puck'
};

/// Flag only recognized requirements. Unchecked actions never imply authorization.
List<Brief> gearChecks(Map scene, List<String> gear) {
  final names = gear.map((s) => s.toLowerCase().trim()).toSet();
  final checks = <Brief>[];
  final seen = <String>{};
  for (final action in _texts(scene['choices'])) {
    if (!seen.add(action.trim().toLowerCase())) continue;
    if (seen.length > 6) break;
    final needs = <String>{};
    final requirements = scene['action_requirements'];
    if (requirements is Map) {
      for (final item in _texts(requirements[action])) {
        needs.add(item.trim().toLowerCase());
      }
    }
    if (RegExp(r'\b(deploy|plant|use|place|attach|activate|hide|stick)\b.*\b(tracking device|tracker|tracking beacon|homing beacon|tracking tag|tracking puck)\b',
                caseSensitive: false)
            .hasMatch(action) &&
        !needs.any(_trackers.contains)) needs.add('tracking device');
    for (final need in needs) {
      final present = _trackers.contains(need)
          ? names.any(_trackers.contains)
          : names.contains(need);
      checks.add({
        'choice': seen.length,
        'requires': need,
        'inventory': present ? 'listed' : 'unconfirmed'
      });
    }
  }
  return checks;
}

/// Only discovered evidence crosses the narrator boundary. Never expose the job or seed.
List<String> caseLines(Map intelligence) {
  final books = intelligence['investigations'];
  if (books is! Map) return [];
  final lines = <String>[];
  for (final book in books.values.whereType<Map>()) {
    if (!sceneVisible(book)) continue;
    final v = book['public'];
    if (v is! Map || !sceneVisible(v)) continue;
    lines.add("${v['title']} · ${v['location']} · ${v['stage']}");
    final evidence = v['evidence'];
    if (evidence is Map) {
      for (final clue in evidence.values.whereType<Map>()) {
        if (sceneVisible(clue)) {
          lines.add(
              "${clue['form']} · ${clue['source']} · ${clue['reliability']} · held by ${clue['holder']} · ${clue['claim']}");
        }
      }
    }
    for (final item in v['disputes'] ?? []) {
      if (item is Map && sceneVisible(item) && item['resolved_by'] == null) {
        lines.add(
            "Disputed · ${item['issue']} · ${item['sources'].join(' / ')}");
      }
    }
  }
  return lines;
}

Brief decisionBrief(Map snapshot) {
  final r = snapshot['records'] as Map;
  final scene = r['context_pack'] as Map, clock = r['clock_state'] as Map;
  final now = sceneMinute(clock['day'], clock['local_time']);
  final missions = <Brief>[], obligations = <Brief>[];
  for (final m in (r['missions']?['records'] ?? const [])) {
    if (m is! Map || !sceneVisible(m) || m['status'] != 'active') continue;
    final meeting = m['meeting'];
    final when = meeting is String ? sceneMeeting(meeting) : null;
    final estimate = m['departure_window_seconds_estimate'];
    final row = <String, dynamic>{
      for (final k in ['title', 'objective', 'location', 'meeting'])
        if (m[k] is String && (m[k] as String).trim().isNotEmpty) k: m[k],
      if (when != null && now != null) 'minutesUntilMeeting': when - now,
      if (when != null && now != null && now > when) 'window': 'elapsed',
      if (estimate is int && estimate > 0 && m['briefcase_secured'] != true)
        'reportedDepartureEstimateSeconds': estimate,
    };
    if (row.isNotEmpty) missions.add(row);
  }
  final pc = r['character']['id'];
  final promises = r['social']?['promises'];
  if (promises is Map) {
    for (final p in promises.values) {
      if (p is! Map ||
          !sceneVisible(p) ||
          p['status'] != 'OPEN' ||
          pc == null ||
          (p['by'] != pc && p['to'] != pc)) continue;
      obligations.add({
        'direction': p['by'] == pc ? 'given' : 'received',
        if (p['terms'] is String) 'terms': p['terms'],
        if (p['due_turn'] is int) 'dueTurn': p['due_turn'],
        if (p['due_minute'] is int && now != null)
          'minutesUntilDue': p['due_minute'] - now
      });
    }
  }
  final intelligence = r['intelligence'] ?? const {};
  final items = availableItems(r);
  final pending = scene['pending_action'];
  final blocks = <String>[
    if (r['character']['alive'] == false) 'character inactive',
    if (pending == 'flight-intercept')
      'flight interception'
    else if (pending != null)
      'pending decision',
    if (r['progression']?['combat'] != null) 'combat',
    if (r['gate_run']?['active'] == true) 'active Gate',
  ];
  return {
    'location': scene['loc'],
    'day': clock['day'],
    'turn': clock['turn'],
    if (clock['local_time'] is String) 'time': clock['local_time'],
    if (scene['objective'] is String) 'objective': scene['objective'],
    'resolveFirst': blocks,
    'missionNotes': missions,
    if (blocks.isEmpty &&
        r['world_sim']?['localEvents']?['site'] == scene['loc'] &&
        r['world_sim']?['localEvents']?['minute'] == now)
      'nearby':
          _texts(r['world_sim']?['localEvents']?['cues']).take(2).toList(),
    'openPromises': obligations,
    if (intelligence['investigations'] is Map)
      'caseNotes': caseLines(intelligence),
    'observations': _texts(intelligence['observed']),
    'openQuestions': _texts(intelligence['unresolved']),
    if (intelligence['evidence_custody'] is String)
      'custody': intelligence['evidence_custody'],
    'gearChecks': gearChecks(scene, items),
  };
}

/// Never put this record in a provider prompt, player response or UI.
Brief localBrief(Map snapshot) {
  final r = snapshot['records'] as Map;
  final threads = r['world_sim']?['threads'] ?? const {};
  return {
    'checkpoint': snapshot['sha256'],
    'revision': snapshot['revision'],
    'player': decisionBrief(snapshot),
    'hostOnly': {
      'activeMissionIds': [
        for (final m in r['missions']?['records'] ?? const [])
          if (m is Map && m['status'] == 'active' && m['id'] is String) m['id']
      ],
      'activeThreadIds': [
        for (final e in (threads as Map).entries)
          if (['active', 'critical'].contains(e.value['status'])) e.key
      ],
      'pending': r['context_pack']['pending_action'] != null,
      'review': [
        'Check active mission times against established world threads. A timing note alone never creates a thread.',
        'Validate unresolved equipment and proposed workarounds before spending a turn.',
        'Use only witnessed facts or received reports for each actor. Check the original NPC sheet before generating anyone.'
      ]
    }
  };
}

String briefText(Brief view) {
  final lines = <String>[
    "${view['location']} · Day ${view['day']} · ${view['time'] ?? 'time unknown'}",
    if (view['objective'] != null) view['objective'],
    for (final cue in view['nearby'] ?? const []) 'Nearby · $cue',
    for (final block in view['resolveFirst']) 'Resolve first · $block',
    for (final m in view['missionNotes']) ...[
      if (m['title'] != null || m['objective'] != null)
        m['title'] ?? m['objective'],
      if (m['reportedDepartureEstimateSeconds'] != null)
        "Reported departure window · about ${m['reportedDepartureEstimateSeconds']} seconds when observed",
      if (m['meeting'] != null)
        "${m['location'] ?? 'Meeting'} · ${m['meeting']}${_relative(m['minutesUntilMeeting'])}",
    ],
    for (final p in view['openPromises'])
      "Promise ${p['direction']} · ${p['terms'] ?? 'Review commitment'}${p['dueTurn'] == null ? '' : ' · turn ${p['dueTurn']}'}${_relative(p['minutesUntilDue'])}",
    for (final check in view['gearChecks'])
      "Choice ${check['choice']} · ${check['requires']} ${check['inventory']} in inventory",
    if (view['custody'] != null) "Custody · ${view['custody']}",
    for (final s in view['caseNotes'] ?? []) 'Case · $s',
    for (final s in view['observations']) 'Observed · $s',
    for (final s in view['openQuestions']) 'Unresolved · $s',
  ];
  return lines.join('\n');
}

String _relative(dynamic delta) {
  if (delta is! int) return '';
  if (delta == 0) return ' · now';
  final minutes = delta.abs();
  final span =
      minutes >= 60 ? '${minutes ~/ 60}h ${minutes % 60}m' : '${minutes}m';
  return delta > 0 ? ' · in $span' : ' · $span past the stated time';
}

List<String> availableItems(Map r) => <String>[
      for (final v in r['inventory']?['items'] ?? const [])
        if (_item(v) case final String name) name
    ];
