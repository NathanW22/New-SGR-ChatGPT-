/// Public flight controls remain read-only. The linked host settles costs.
void validateFlight(Map records) {
  final f = records['flight'];
  if (f == null) return;
  void check(bool ok) {
    if (!ok) throw const FormatException('Invalid flight ledger');
  }

  check(f is Map &&
      f['schema'] == 1 &&
      f['owner'] == records['character']['id'] &&
      f['careers'] is Map &&
      f['log'] is List);
  final s = f['ship'];
  final waiting =
      records['context_pack']['pending_action'] == 'flight-intercept';
  if (s == null) {
    check(!waiting && f['log'].isEmpty && f['careers'].isEmpty);
    return;
  }
  check(s is Map &&
      s['upgrades'] is Map &&
      s['crew'] is Map &&
      records['inventory']['assets'].contains(s['name']) &&
      s['hull'] is int &&
      s['hull'] >= 1 &&
      s['hull'] <= 100 &&
      (s['pending'] != null) == waiting);
  for (final part
      in {'drive': 3, 'tank': 2, 'shields': 2, 'plating': 2}.entries) {
    final value = s['upgrades'][part.key];
    check(value is int && value >= 0 && value <= part.value);
  }
  check(s['drive'] == 4 - s['upgrades']['drive'] &&
      s['fuel'] is int &&
      s['fuel'] >= 0 &&
      s['fuel'] <= 100 + 25 * s['upgrades']['tank']);
  final ids = <String>{};
  for (final station in (s['crew'] as Map).entries) {
    check(['pilot', 'engineer', 'navigator'].contains(station.key) &&
        station.value is String &&
        ids.add(station.value) &&
        f['careers'].containsKey(station.value) &&
        (records['npcs']['records'] as List)
            .any((n) => n['id'] == station.value));
  }
  for (final member in (f['careers'] as Map).values) {
    check(member is Map &&
        member['pay'] is int &&
        member['pay'] >= 0 &&
        member['pay'] <= 10000 &&
        member['loyalty'] is int &&
        member['loyalty'] >= 0 &&
        member['loyalty'] <= 100 &&
        member['skills'] is Map);
    for (final role in ['pilot', 'engineer', 'navigator']) {
      final skill = member['skills'][role];
      check(skill is int && skill >= 0 && skill <= 20);
    }
  }
  if (waiting)
    check(s['berth'] == null &&
        s['pending']['position'] == records['context_pack']['loc']);
}

Map<String, dynamic>? publicShip(Map r) {
  final f = r['flight'], s = f?['ship'];
  if (s == null) return null;
  final people = {for (final n in r['npcs']['records']) n['id']: n};
  final crew = <Map<String, dynamic>>[];
  for (final role in (s['crew'] as Map).keys.toList()..sort()) {
    final id = s['crew'][role], c = f['careers'][id];
    crew.add({
      'role': role,
      'name': people[id]?['public_name'] ?? 'Crew member',
      'pay': c['pay'],
      'skill': c['skills'][role],
      'loyalty': c['loyalty']
    });
  }
  return {
    'name': s['name'],
    'hull': s['hull'],
    'fuel': s['fuel'],
    'capacity': 100 + 25 * s['upgrades']['tank'],
    'drive': s['drive'],
    'crew': crew,
    'upgrades': s['upgrades'],
    'berth': s['berth'],
    'incident': s['pending']?['incident'],
    'destination': s['pending']?['to']
  };
}

String flightLines(Map r) {
  final ship = publicShip(r);
  if (ship == null) return 'No registered ship.';
  return [
    ship['name'],
    "Hull ${ship['hull']}% · Fuel ${ship['fuel']}/${ship['capacity']} · Drive ${ship['drive']}",
    for (final part in ['drive', 'tank', 'plating', 'shields'])
      if ((ship['upgrades'][part] ?? 0) > 0)
        "Upgrade · $part +${ship['upgrades'][part]}",
    if (ship['incident'] != null)
      "${ship['incident']} en route to ${ship['destination']}"
    else
      ship['berth'] ?? 'Berth unconfirmed',
    for (final c in ship['crew'])
      "${c['name']} · ${c['role']} +${c['skill']} · ${c['pay']} cr / leg · Loyalty ${c['loyalty']}",
  ].join('\n');
}
