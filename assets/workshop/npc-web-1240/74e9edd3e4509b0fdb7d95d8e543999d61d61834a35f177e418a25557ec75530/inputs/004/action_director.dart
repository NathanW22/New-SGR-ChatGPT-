/// Checkpoint-local choices shared by Play, the narrator and the portable host.
import 'scene_brief.dart';
import 'spotlight.dart' show reunionLeads;
import 'contact_book.dart';
import 'faction_ledger.dart';

String _key(String text) => text
    .trim()
    .toLowerCase()
    .replaceAll(RegExp(r'\s+'), ' ')
    .replaceFirst(RegExp(r'[.!?]+$'), '');

bool _active(Map? n) {
  const gone = {
    'dead',
    'retired',
    'defeated',
    'incapacitated',
    'missing',
    'captured'
  };
  return n != null &&
      n['alive'] != false &&
      n['available'] != false &&
      !gone.contains(n['status']) &&
      !gone.contains(n['state']?['status']);
}

// Quotes only. The flight ledger independently settles and verifies the trip.
Brief? _flight(Map r, Map rule, bool intercept) {
  final scene = r['context_pack'], f = r['flight'], s = f?['ship'];
  if (s == null || (s['pending'] != null) != intercept) return null;
  int skill(String role) {
    final id = s['crew'][role];
    return id == null ? 0 : 1 + (f['careers'][id]['skills'][role] as int);
  }

  if (intercept) {
    final shield = 3 * s['upgrades']['shields'] + 2 * s['upgrades']['plating'];
    final entries = {
      'evade': ('Fly through the gap', 10, 4, 0, 9 - skill('pilot')),
      'detour': ('Take the long way around', 90, 6, 0, 0),
      'escort': ('Pay for a harbor escort', 20, 0, 450, 0),
      'brace': ('Hold course behind the shields', 5, 0, 0, 16),
      'wait': ('Go dark and wait for a clear track', 180, 0, 0, 0),
      'scan': (
        'Map a passage on passive sensors',
        45 - skill('navigator'),
        2,
        0,
        3
      )
    };
    final code = rule['choice'], x = entries[code];
    if (x == null) return null;
    final damage = (x.$5 - shield).clamp(0, 100);
    if (damage >= s['hull']) return null;
    return {
      'label': x.$1,
      'minutes': s['pending']['remaining'] + x.$2,
      'fuel': x.$3,
      'credits': x.$4,
      'hullDamage': damage,
      'flight': {'op': 'respond', 'choice': code}
    };
  }
  final board = scene['flight_board'],
      port = scene['loc'],
      to = rule['to'],
      lane = rule['lane'];
  if (board is! Map ||
      board['routes'] is! Map ||
      board['port'] != port ||
      board['ship'] != s['name'] ||
      (s['berth'] != null && s['berth'] != port) ||
      s['hull'] < 30 ||
      to is! String ||
      to.trim().isEmpty ||
      to == port) return null;
  final band = const {
    'system': (180, 6, 60),
    'region': (2880, 22, 280),
    'galaxy': (20160, 55, 850)
  }[board['routes'][to]];
  final rate = const {
    'standard': (100, 100, 100, 20),
    'express': (200, 145, 50, 12),
    'smuggler': (40, 90, 50, 40)
  }[lane];
  if (band == null || rate == null) return null;
  int wages = 0;
  for (final id in s['crew'].values) {
    final crew = (r['npcs']['records'] as List)
        .whereType<Map>()
        .where((n) => n['id'] == id)
        .firstOrNull;
    if (!_active(crew) ||
        (crew!['locationId'] ?? crew['location']) != port ||
        f['careers'][id]['loyalty'] < 30) return null;
    wages += f['careers'][id]['pay'] as int;
  }
  return {
    'minutes':
        (band.$1 * s['drive'] * rate.$3 * (100 - skill('navigator')) + 29999) ~/
            30000,
    'fuel': (band.$2 * rate.$2 * (100 - skill('engineer')) + 9999) ~/ 10000,
    'credits': band.$3 * rate.$1 ~/ 100 + wages,
    'riskPercent': (rate.$4 - skill('pilot') ~/ 2).clamp(1, 100),
    'flight': {'op': 'depart', 'to': to, 'lane': lane}
  };
}

/// No writes or random draws. Private references never enter the public view.
Brief actionPlan(Brief snapshot, {bool host = false, String? writeIn}) {
  final r = snapshot['records'],
      scene = r['context_pack'],
      pc = r['character'],
      clock = r['clock_state'];
  final brief = decisionBrief(snapshot);
  final now = sceneMinute(clock['day'], clock['local_time']);
  final blocks = brief['resolveFirst'] as List;
  final mode = pc['alive'] == false
      ? 'inactive'
      : scene['pending_action'] == 'flight-intercept'
          ? 'flight'
          : blocks.contains('combat')
              ? 'combat'
              : blocks.contains('active Gate')
                  ? 'gate'
                  : blocks.isNotEmpty
                      ? 'pending'
                      : 'story';
  final priorities = <Brief>[], refs = <Brief>[], rejected = <Brief>[];
  void add(String kind, Map detail, [dynamic id]) {
    refs.add({'kind': kind, if (id != null) 'source': id});
    priorities.add({'kind': kind, ...detail});
  }

  for (final block in blocks) {
    add('interrupt', {'label': block}, scene['pending_action']);
  }
  final missions = <String, Map>{}, promises = <String, Map>{};
  for (final m in r['missions']?['records'] ?? []) {
    if (m is Map &&
        sceneVisible(m) &&
        m['status'] == 'active' &&
        m['id'] is String) missions[m['id']] = m;
  }
  int? until(Map m) {
    final at = m['meeting'] is String ? sceneMeeting(m['meeting']) : null;
    return now == null || at == null ? null : at - now;
  }

  final deadlines = missions.entries
      .where((e) => until(e.value) != null && until(e.value)! >= 0)
      .toList()
    ..sort((a, b) => until(a.value)!.compareTo(until(b.value)!) != 0
        ? until(a.value)!.compareTo(until(b.value)!)
        : a.key.compareTo(b.key));
  for (final e in missions.entries) {
    final n = e.value['departure_window_seconds_estimate'];
    if (n is int && n > 0 && e.value['briefcase_secured'] != true)
      add('estimate', {'reportedSeconds': n}, e.key);
  }
  for (final e in deadlines) {
    add(
        'deadline',
        {
          'minutes': until(e.value),
          'meeting': e.value['meeting'],
          if (e.value['location'] is String) 'location': e.value['location']
        },
        e.key);
  }
  for (final e in (r['social']?['promises'] as Map? ?? {}).entries) {
    final p = e.value;
    if (p is Map &&
        sceneVisible(p) &&
        p['status'] == 'OPEN' &&
        [p['by'], p['to']].contains(pc['id'])) promises[e.key] = p;
  }
  for (final p in (brief['openPromises'] as List).indexed) {
    add('promise', p.$2, promises.keys.elementAt(p.$1));
  }
  for (final f in publicFactions(r)) {
    add('faction', f);
  }
  add('local', {
    'location': scene['loc'],
    if (scene['objective'] is String) 'objective': scene['objective']
  });
  final labels = <String>[
    for (final x in scene['choices'] ?? [])
      if (x is String && x.trim().isNotEmpty) x
  ];
  final rules = scene['action_rules'] ?? {},
      needs = scene['action_requirements'] ?? {};
  final gear = availableItems(r);
  List? contacts;
  Brief? check(String label,
      {bool custom = false, String? response, bool fallback = false}) {
    Brief? deny(String reason) {
      rejected.add({'label': label, 'reason': reason});
      return null;
    }

    if (mode == 'inactive') return deny('inactive');
    if (rules is! Map || needs is! Map)
      return deny('invalid scene restrictions');
    final raw = rules.containsKey(label) ? rules[label] : const {};
    const keys = {
      'actor_id',
      'location',
      'expires',
      'credits',
      'minutes',
      'mission_id',
      'promise_id',
      'faction',
      'resolver',
      'to',
      'lane',
      'event_id',
      'risk',
      'private',
      'hidden',
      'visibility',
      'known'
    };
    if (raw is! Map ||
        !sceneVisible(raw) ||
        raw.keys.any((k) => !keys.contains(k)))
      return deny('invalid or private rule');
    final rule = raw;
    for (final k in [
      'actor_id',
      'location',
      'mission_id',
      'promise_id',
      'event_id',
      'risk',
      'faction',
      'resolver',
      'to',
      'lane',
      'expires'
    ]) {
      if (rule.containsKey(k) && (rule[k] is! String || rule[k].trim().isEmpty))
        return deny('invalid rule field');
    }
    if ((rule.containsKey('minutes') && rule['minutes'] == null) ||
        (rule.containsKey('credits') && rule['credits'] == null) ||
        (needs.containsKey(label) && needs[label] == null))
      return deny('missing rule value');
    final requires = needs[label] ?? [];
    if (requires is! List ||
        requires.any((x) => x is! String || x.trim().isEmpty) ||
        gearChecks({
          ...scene,
          'choices': [label]
        }, gear)
            .any((c) => c['inventory'] != 'listed'))
      return deny('missing gear');
    if (rule.containsKey('location') && rule['location'] != scene['loc'])
      return deny('wrong location');
    final mission = rule['mission_id'], promise = rule['promise_id'];
    if (mission != null &&
        (!missions.containsKey(mission) ||
            (until(missions[mission]!) ?? 0) < 0))
      return deny('inactive or past meeting');
    if (promise != null && !promises.containsKey(promise))
      return deny('closed promise');
    if (rule['faction'] != null &&
        !publicFactions(r).any((e) => e['name'] == rule['faction']))
      return deny('unconfirmed faction');
    final match =
        RegExp(r'^(?:contact|call|hail|comm)\s+(.+)$', caseSensitive: false)
            .firstMatch(label.trim());
    final resolver = mode != 'story'
        ? mode
        : rule['resolver'] ?? (match != null ? 'relay' : 'story');
    if (!{
      'story',
      'relay',
      'flight',
      'combat',
      'gate',
      'pending',
      'check',
      'faction',
      'investigate',
      'region',
      'social'
    }.contains(resolver)) return deny('unknown resolver');
    if (mode == 'story' && ['gate', 'pending', 'combat'].contains(resolver))
      return deny('no active encounter');
    if (resolver != 'flight' &&
        (rule.containsKey('to') ||
            rule.containsKey('lane') ||
            RegExp(r'^(take off|launch the ship|depart for|fly to|jump to|set course for)\b',
                    caseSensitive: false)
                .hasMatch(label.trim()))) return deny('route required');
    final actor = rule['actor_id'],
        people = (r['npcs']?['records'] as List? ?? []).whereType<Map>();
    Map? person(dynamic id) => people.where((n) => n['id'] == id).firstOrNull;
    final n = person(actor);
    if (actor != null &&
        (!_active(n) ||
            !sceneVisible(n!) ||
            n['identity_known'] == false ||
            (resolver != 'relay' &&
                (n['locationId'] ?? n['location']) != scene['loc'])))
      return deny('actor unavailable');
    final extra = <String, dynamic>{};
    if (resolver == 'relay') {
      contacts ??=
          contactBook(snapshot, withArt: false, internal: true)['contacts'];
      final target = _key(match?[1] ?? '');
      final hits = contacts!.indexed.where((e) {
        final c = e.$2;
        final name = _key(c['name']);
        return c['identified'] == true &&
            (actor != null
                ? c['contact_id'] == actor
                : name == target || name.split(' ').first == target);
      }).toList();
      if (hits.length != 1 ||
          hits.single.$2['blocked'] != null ||
          !_active(person(hits.single.$2['contact_id'])) ||
          !gear.any((g) => ['secure communicator', 'comlink', 'communicator']
              .contains(_key(g)))) return deny('relay unavailable');
      final c = hits.single.$2;
      extra['relay'] = {
        'type': 'sgr-relay-1',
        'index': hits.single.$1,
        'checkpoint': snapshot['sha256'],
        'recipient': c['name'],
        'channel': c['channel'],
        'mode': 'Request a callback',
        'message': ''
      };
    }
    if (resolver == 'flight') {
      if (mode == 'flight' && response == null)
        return deny('select an interception response');
      final q = _flight(
          r, response == null ? rule : {'choice': response}, mode == 'flight');
      if (q == null || q['fuel'] > r['flight']['ship']['fuel'])
        return deny('no valid flight');
      extra.addAll(q);
    }
    final credits = rule['credits'] ?? 0, minutes = rule['minutes'] ?? 0;
    if (credits is! int ||
        credits < 0 ||
        minutes is! int ||
        minutes < 0 ||
        (['relay', 'flight', 'faction'].contains(resolver) &&
            (credits != 0 || minutes != 0)) ||
        (['combat', 'check'].contains(resolver) && credits != 0))
      return deny('invalid cost');
    final cost = extra['credits'] ?? credits,
        duration = extra['minutes'] ?? minutes;
    if (cost > (pc['credits'] ?? 0) || (duration > 0 && now == null))
      return deny('insufficient credits or clock');
    final end = now == null ? null : now + (duration as int);
    final limit = clock['o66'];
    if (end != null &&
        limit is int &&
        limit > 0 &&
        (end + (extra['riskPercent'] != null ? 180 : 0)) ~/ 1440 >=
            clock['day'] + limit) return deny('campaign deadline');
    if (rule.containsKey('expires')) {
      final stop = sceneMeeting(rule['expires']);
      if (stop == null || end == null || end > stop) return deny('expired');
    }
    if (mission != null && (until(missions[mission]!) ?? duration) < duration)
      return deny('late arrival');
    return {
      'label': label,
      'resolver': resolver,
      'credits': credits,
      'minutes': minutes,
      ...extra,
      if (rule['risk'] != null) 'risk': rule['risk'],
      if (custom) 'review': true,
      '_rank': fallback
          ? 6
          : mission != null
              ? 0
              : rule['expires'] != null
                  ? 1
                  : promise != null
                      ? 2
                      : rule['faction'] != null
                          ? 3
                          : 4,
      '_due': mission != null
          ? until(missions[mission]!) ?? 0
          : rule.containsKey('expires')
              ? sceneMeeting(rule['expires'])! - now!
              : 0
    };
  }

  final seen = <String>{}, slots = List<Brief?>.filled(6, null, growable: true);
  void place(Brief? item, int index) {
    if (item == null || !seen.add(_key(item['label']))) return;
    final i = index < 6 ? index : slots.indexOf(null);
    if (i >= 0) {
      slots[i] = item;
    } else {
      slots.add(item);
    }
  }

  if (mode == 'flight') {
    for (final e
        in ['evade', 'detour', 'escort', 'brace', 'wait', 'scan'].indexed) {
      place(check(labels.elementAtOrNull(e.$1) ?? e.$2, response: e.$2), e.$1);
    }
  } else if (mode == 'story') {
    for (final e in labels.indexed) {
      place(check(e.$2), e.$1);
    }
  }
  if (mode == 'combat') {
    final tactics = [
      ('Close in and strike', 'strike', 'close', 'aim'),
      ('Guard your position', 'guard', 'hold', 'evade'),
      if ((pc['force'] ?? 0) >= 10)
        ('Channel the Force from cover', 'force', 'cover', 'aim')
      else
        ('Close in behind a guard', 'guard', 'close', 'evade'),
      ('Take cover and defend', 'guard', 'cover', 'evade'),
      ('Back away under guard', 'guard', 'withdraw', 'evade'),
      ('Break contact and escape', 'escape', 'withdraw', 'evade')
    ];
    for (final x in tactics) {
      place({
        'label': x.$1,
        'resolver': 'combat',
        'credits': 0,
        'minutes': 0,
        'maneuver': {
          'action': x.$2,
          'move': x.$3,
          'bonus': x.$4,
          'reaction': 'dodge'
        },
        '_rank': 0,
        '_due': 0
      }, 6);
    }
  }
  final backup = switch (mode) {
    'combat' => <String>[],
    'gate' => [
        'Survey this room',
        'Inspect the threshold',
        'Listen for movement',
        'Check the path back',
        'Look for a safer route',
        'Review the Gate objective'
      ],
    'story' => [
        'Look for a second way out',
        'Listen for footsteps before moving',
        'Check who can see you from here',
        'Look for fresh signs of passage',
        'Move toward the nearest cover',
        'Check for anything left behind',
        'Watch for a change in the surroundings',
        'Retrace your last few steps'
      ],
    _ => [
        'Review the immediate danger',
        'Check remaining reserves',
        'Compare available responses',
        'Review the current deadline',
        'Inspect the current position',
        'Review the last confirmed event'
      ]
  };
  if (mode != 'inactive') {
    for (final b in backup) {
      if (!slots.contains(null)) break;
      if (mode == 'story') {
        place(check(b, fallback: true), 6);
      } else {
        place({
          'label': b,
          'resolver': mode == 'flight' ? 'inspect' : mode,
          'credits': 0,
          'minutes': 0,
          '_rank': 6,
          '_due': 0
        }, 6);
      }
    }
  }
  final ordered = slots.whereType<Brief>().indexed.toList()
    ..sort((a, b) {
      for (final k in ['_rank', '_due']) {
        final c = (a.$2[k] as int).compareTo(b.$2[k]);
        if (c != 0) return c;
      }
      return a.$1.compareTo(b.$1);
    });
  final options = [
    for (final e in ordered.take(6))
      e.$2
        ..remove('_rank')
        ..remove('_due')
  ];
  Brief? free;
  if (writeIn != null && writeIn.trim().isNotEmpty) {
    final key = _key(writeIn);
    free = options.where((x) => _key(x['label']) == key).firstOrNull;
    if (free == null && mode == 'story') {
      final canonical = [
        ...labels,
        if (rules is Map) ...rules.keys.whereType<String>(),
        if (needs is Map) ...needs.keys.whereType<String>()
      ].where((s) => _key(s) == key).firstOrNull;
      free = check(canonical ?? writeIn, custom: true)
        ?..remove('_rank')
        ..remove('_due');
    }
    if (free == null && mode != 'story' && mode != 'inactive')
      free = {'resolver': 'review', 'label': writeIn, 'review': true};
  }
  return {
    'checkpoint': snapshot['sha256'],
    'revision': snapshot['revision'],
    'mode': mode,
    'priorities': priorities,
    'choices': [for (final x in options) x['label']],
    'options': options,
    'custom_input': mode != 'inactive',
    if (free != null) 'writeIn': {...free, 'label': writeIn},
    if (host)
      'hostOnly': {
        if (reunionLeads(r) case final leads when leads.isNotEmpty)
          'reunions': leads,
        'sources': refs,
        'rejected': rejected,
        'eventIds': [
          for (final event in r['history']?['events'] ?? [])
            if (event is Map && event['action_id'] is String)
              event['action_id'],
          if (rules is Map)
            for (final rule in rules.values)
              if (rule is Map && rule['event_id'] is String) rule['event_id']
        ]
      }
  };
}

Brief presentedBrief(Brief snapshot, {bool host = false}) {
  final plan = actionPlan(snapshot, host: host);
  final record = host ? localBrief(snapshot) : <String, dynamic>{};
  final player = host ? record['player'] as Brief : decisionBrief(snapshot);
  player['gearChecks'] = gearChecks(
      {...snapshot['records']['context_pack'], 'choices': plan['choices']},
      availableItems(snapshot['records']));
  if (!host) return player;
  record['hostOnly']['director'] = plan['hostOnly'];
  return record;
}
