import 'gear_tables.dart';

/// Linked campaigns. Read and verify rewards without running combat in a menu.
void validateProgression(Map p, Map pc) {
  void check(bool ok) {
    if (!ok) throw const FormatException('Invalid progression ledger');
  }

  check(p['schema'] == 1 && p['owner'] == pc['id']);
  final start = p['origin'];
  int level = start['level'], xp = start['xp'], ap = start['ap_pool'];
  check(level >= 1 && level <= 50 && xp >= 0 && ap >= 0);
  int threshold = 1000;
  for (int j = 1; j < level; j++) {
    threshold = (threshold * 6 + 2) ~/ 5;
  }
  final seen = <String>{};
  int n = 0;
  final boxes = <String>{}, skills = <String>{};
  for (final award in p['xp_history']) {
    check(seen.add(award['key']) &&
        award['xp'] is int &&
        award['xp'] > 0 &&
        award['xp'] <= 25000);
    xp += award['xp'] as int;
    while (level < 50 && xp >= threshold) {
      xp -= threshold;
      threshold = (threshold * 6 + 2) ~/ 5;
      level++;
      int points = level % 5 == 0 ? 4 : 3;
      final row = p['levels'][n++];
      check(row['level'] == level &&
          row['ap'] == points &&
          row['action'] == award['action']);
      ap += points;
      if (level % 5 == 0) boxes.add('$level');
      if (level % 10 == 0) skills.add('$level');
    }
  }
  check(p['levels'].length == n &&
      p['level'] == level &&
      p['xp'] == xp &&
      p['level_target'] == threshold);
  check(boxes.length == p['lootbox_history'].length &&
      boxes.every((k) => p['lootbox_history'][k] != null));
  check((p['skills_unlocked'] as Map).keys.every((k) => skills.contains(k)));
  for (final e in (p['bonus_ap'] as Map).entries) {
    check((e.key == 'level50' && level == 50 && e.value == 10) ||
        (e.key == 'gates50' &&
            seen.where((s) => s.startsWith('gate:')).length >= 50 &&
            e.value == 5));
    ap += e.value as int;
  }
  int used = 0;
  for (final op in p['ap_spends']) {
    check(op['amount'] is int && op['amount'] >= 1 && op['amount'] <= 100);
    used += op['amount'] as int;
  }
  check(used == p['total_ap_spent'] && ap >= used && p['ap_pool'] == ap - used);
  final active = p['combat'];
  if (active != null)
    check(pc['alive'] &&
        pc['vitality'] > 0 &&
        p['encounters'][active['foe']]['hp'] > 0);
}

List<String> equippedLines(Map r) {
  final slots = r['inventory']['equipped'];
  return [
    if (slots is Map)
      for (final e in slots.entries)
        if (e.value is String) _equippedLine(e.key, e.value)
  ];
}

String _equippedLine(Object? slot, String item) {
  final entry = GearTables.registry[item];
  if (entry is Map)
    return '$slot · $item (${entry['effect']} +${entry['bonus']})';
  return '$slot · $item';
}

Map<String, dynamic> publicProgression(Map r) {
  final p = r['progression'];
  final boxes = p['lootbox_history'] as Map,
      skills = p['skills_unlocked'] as Map;
  return {
    for (final k in ['level', 'xp', 'level_target', 'ap_pool']) k: p[k],
    'equipped': equippedLines(r),
    'skills': skills.values.toList(),
    'crates': [
      for (final e in boxes.entries)
        if (e.value['opened_by'] == null) e.key
    ],
    'choices': [
      for (final l in p['levels'])
        if (l['level'] % 10 == 0 && !skills.containsKey(l['level'].toString()))
          l['level']
    ],
  };
}

String progressionLines(Map r) {
  if (r['progression'] == null) return '';
  final v = publicProgression(r);
  final level = v['level'];
  return '\n' +
      [
        "Level $level · ${v['xp']}${level == 50 ? '' : '/${v['level_target']}'} XP · ${v['ap_pool']} AP",
        if (v['crates'].isNotEmpty)
          "Unopened crates · ${v['crates'].join(', ')}",
        if (v['choices'].isNotEmpty)
          "Skill choices · ${v['choices'].join(', ')}",
        if (v['skills'].isNotEmpty) "Trained · ${v['skills'].join(', ')}",
        if (r['progression']['combat'] != null)
          'Active duel · Resume with the campaign host'
      ].join('\n');
}
