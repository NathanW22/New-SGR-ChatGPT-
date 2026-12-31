/// Linked campaign rules shared with tools/social.py. A native turn is at the
/// current instant. The campaign host adjudicates receipt and elapsed time.
import 'dart:convert';

typedef SocialMap = Map<String, dynamic>;

void _require(bool ok, String why) {
  if (!ok) throw FormatException(why);
}

void validateSocial(Map s, int turn) {
  _require(
      s['schema'] == 1 &&
          s['actors'] is Map &&
          s['events'] is Map &&
          s['promises'] is Map &&
          s['reports'] is Map &&
          s['motifs'] is List,
      'Invalid social ledger');
  final actors = s['actors'] as Map, events = s['events'] as Map;
  for (final e in events.values) {
    if (e['kind'] == 'interaction') {
      final source = events[e['because']];
      final origin = events[e['incident']];
      final hearsay = e.containsKey('incident') && source?['kind'] == 'receipt';
      if (e.containsKey('incident')) {
        _require(
            origin?['offender'] == e['other'] &&
                e['shared'] == !hearsay &&
                (hearsay
                    ? source['root'] == e['incident'] &&
                        source['status'] == 'delivered' &&
                        (events[source['report']]?['recipient']) == e['actor']
                    : e['because'] == e['incident']),
            'Invalid reputation source');
      }
      _require(
          source != null &&
              (hearsay || ['observe', 'resolve'].contains(source['kind'])) &&
              source['turn'] == e['turn'] &&
              source['action'] == e['action'] &&
              e['actor'] != e['other'] &&
              actors.containsKey(e['actor']) &&
              actors.containsKey(e['other']) &&
              source['witnesses'].contains(e['actor']) &&
              (hearsay || source['witnesses'].contains(e['other'])) &&
              e['effects'] is Map &&
              e['sequence'] is int &&
              e['shared'] is bool &&
              (e['shared'] == false ||
                  source['shared'] == true ||
                  source['kind'] == 'resolve'),
          'Invalid interaction');
    }
    if (e['kind'] == 'plan') {
      _require(
          actors.containsKey(e['actor']) &&
              e['due'] is int &&
              events[e['because']]?['witnesses']?.contains(e['actor']) == true,
          'Invalid NPC plan');
    }
    if (e['kind'] == 'decision') {
      final origin = events[e['plan']];
      _require(
          origin?['kind'] == 'plan' &&
              origin['actor'] == e['actor'] &&
              origin['due'] == e['minute'],
          'Invalid NPC decision');
    }

    _require(e['turn'] is int && e['turn'] >= 0 && e['turn'] <= turn,
        'Invalid social event');
  }
  for (final entry in actors.entries) {
    final a = entry.value;
    final seen = <String>{};
    _require(
        a['goal'] is String &&
            a['memory'] is List &&
            a['memory'].length <= 32 &&
            a['reliability'] is Map,
        'Invalid actor');
    for (final m in a['memory']) {
      final e = events[m['ref']];
      _require(
          e != null &&
              e['code'] == m['code'] &&
              seen.add(m['code']) &&
              e['witnesses'].contains(entry.key),
          'Invalid memory source');
    }
  }
  for (final p in (s['promises'] as Map).entries) {
    final v = p.value;
    _require(
        events[p.key]?['kind'] == 'promise' &&
            actors.containsKey(v['by']) &&
            actors.containsKey(v['to']) &&
            v['by'] != v['to'] &&
            ['OPEN', 'KEPT', 'BROKEN', 'EXPIRED', 'VOIDED']
                .contains(v['status']) &&
            (v['status'] != 'OPEN' || v['due_turn'] > turn),
        'Invalid promise');
  }
  for (final e in (s['reports'] as Map).entries) {
    final msg = e.value;
    _require(
        ['report', 'relay'].contains(events[e.key]?['kind']) &&
            actors.containsKey(msg['sender']) &&
            actors.containsKey(msg['recipient']) &&
            msg['sender'] != msg['recipient'] &&
            ['queued', 'ringing', 'busy', 'failed', 'unanswered', 'delivered']
                .contains(msg['status']),
        'Invalid report');
  }
}

bool _active(Map? n) =>
    n != null &&
    n['alive'] != false &&
    !['dead', 'retired', 'defeated', 'incapacitated', 'missing', 'captured']
        .any((value) => n['status'] == value || n['state']?['status'] == value);

/// One explicit attempt. A pending call or message cannot act as a receipt.
class RelayOutcome {
  final String recipient, route, status, text;
  const RelayOutcome(this.recipient, this.route, this.status, this.text);
}

SocialMap nativeSocial(Map r, String action, int turn, RelayOutcome? relay) {
  final s = jsonDecode(jsonEncode(r['social'])) as SocialMap;
  final pc = r['character']['id'], actors = s['actors'], events = s['events'];
  final people = {for (final n in r['npcs']['records'] ?? []) n['id']: n};
  final promises = s['promises'] as Map;
  for (final ref in promises.keys.toList()..sort()) {
    final p = promises[ref];
    if (p['status'] != 'OPEN' || p['due_turn'] > turn) continue;
    final key = 'expiry:$ref',
        giver = p['by'],
        who = p['to'],
        actor = actors[who];
    final react =
        giver == pc && _active(people[who]) ? 'SEEK_ALTERNATIVE' : null;
    const code = 'PROMISE_EXPIRED';
    _require(events[key] == null, 'Duplicate expiry');
    p['status'] = 'EXPIRED';
    p['resolution'] = key;
    events[key] = {
      'kind': 'resolve',
      'action': action,
      'turn': turn,
      'promise': ref,
      'status': 'EXPIRED',
      'text': 'The agreed window closed without a recorded resolution.',
      'code': code,
      'witnesses': [who, giver],
      'reaction': react
    };
    for (final subject in [who, giver]) {
      final m = actors[subject]['memory'] as List;
      m.removeWhere((item) => item['code'] == code);
      m.add({'code': code, 'ref': key});
      if (m.length > 32) m.removeAt(0);
    }
    if (react != null && actor['goal'] != react) {
      events[key]['previous_goal'] = actor['goal'];
      actor['goal'] = react;
      actor['cause'] = key;
    }
    final trust = actor['reliability'];
    trust[giver] = ((trust[giver] ?? 0) - 1).clamp(-5, 5);
  }
  if (relay != null) {
    final key = 'relay:$action';
    _require(
        events[key] == null &&
            actors[relay.recipient] != null &&
            ['queued', 'ringing', 'failed', 'busy', 'unanswered']
                .contains(relay.status),
        'Unknown channel outcome or recipient');
    events[key] = {
      'kind': 'relay',
      'turn': turn,
      'action': action,
      'recipient': relay.recipient,
      'sender': pc,
      'initial': relay.status
    };
    s['reports'][key] = {
      'sender': pc,
      'recipient': relay.recipient,
      'route': relay.route,
      'status': relay.status,
      'code': 'RELAY',
      'root': key,
      'text': relay.text
    };
  }
  return s;
}

String _title(String s) => s[0] + s.substring(1).toLowerCase();
String _two(int n) => n.toString().padLeft(2, '0');

List<Map> reactions(Map r, String who, {bool shared = true}) {
  final pc = r['character']['id'];
  final rows = (r['social']?['events'] as Map? ?? {})
      .values
      .whereType<Map>()
      .where((e) =>
          e['kind'] == 'interaction' &&
          e['actor'] == who &&
          (!shared || e['shared'] == true && e['other'] == pc))
      .toList();
  rows.sort((a, b) {
    final turns = (a['turn'] as int).compareTo(b['turn']);
    return turns != 0 ? turns : (a['sequence'] as int).compareTo(b['sequence']);
  });
  return rows;
}

Set<String> statedLimits(Map r, String who, {bool shared = true}) {
  final limits = <String>{};
  for (final e in reactions(r, who, shared: shared)) {
    if (e['other'] != r['character']['id']) continue;
    if (e['response'] == 'SET_LIMIT') limits.add(e['scope']);
    if (e['response'] == 'LIFT_LIMIT') limits.remove(e['scope']);
  }
  return limits;
}

bool contactActive(Map n) => _active(n) && n['available'] != false;

int displayedScore(Map r, String who, String key, int base) {
  var value = base;
  for (final e in reactions(r, who)) {
    final delta = e['effects'][key];
    if (delta is int) value = (value + delta).clamp(0, 100);
  }
  return value;
}

/// A contact is already identified and visible before these rows are requested.
Iterable<(String, String, String, String)> socialRows(Map r, String who) sync* {
  final s = r['social'];
  if (s == null) return;
  final pc = r['character']['id'];
  for (final e in reactions(r, who)) {
    final fields = (e['effects'] as Map)
        .entries
        .map((v) => "${_title(v.key)} ${v.value > 0 ? '+' : ''}${v.value}")
        .join(', ');
    yield (
      'history',
      switch (e['response']) {
        'PC_BETRAYED_ME' => 'Betrayed by you',
        'SAW_BETRAYAL' => 'Witnessed betrayal',
        'SAW_ALLY_BETRAYED' => 'Witnessed betrayal of an ally',
        _ => _title(e['response'].replaceAll('_', ' ')),
      },
      fields.isEmpty
          ? (e['scope'] as String).split('_').map(_title).join(' ')
          : fields,
      "Turn ${e['turn']}"
    );
  }
  for (final scope in statedLimits(r, who).toList()..sort()) {
    yield (
      'operations',
      'Stated boundary',
      scope.split('_').map(_title).join(' '),
      'Direct interaction'
    );
  }
  final promises = s['promises'] as Map;
  for (final key in promises.keys.toList()..sort()) {
    final p = promises[key];
    if (!((pc == p['by'] && who == p['to']) ||
        (pc == p['to'] && who == p['by']))) continue;
    var deadline = "Turn ${p['due_turn']}";
    final int? d = p['due_minute'];
    if (d != null)
      deadline +=
          ' or Day ${d ~/ 1440} · ${_two(d % 1440 ~/ 60)}:${_two(d % 60)}';
    final label = p['by'] == pc ? 'You promised' : 'Promised to you';
    yield (
      'operations',
      "$label · ${_title(p['status'])}",
      p['terms'] as String,
      deadline
    );
  }
  final messages = s['reports'] as Map;
  for (final key in messages.keys.toList()..sort()) {
    final m = messages[key];
    if (m['recipient'] == pc &&
        m['sender'] == who &&
        m['status'] == 'delivered') {
      yield (
        'leads',
        'Reported to you',
        m['text'] as String,
        m['route'] as String
      );
    }
    if (m['sender'] == pc &&
        m['recipient'] == who &&
        m['receipt'] != null &&
        m['acknowledged'] == true) {
      yield (
        'history',
        "Relay · ${_title(m['status'])}",
        m['text'] as String,
        m['route'] as String
      );
    }
  }
  for (final m in s['actors'][who]?['memory'] ?? []) {
    final e = s['events'][m['ref']];
    if (e['kind'] == 'observe' &&
        e['shared'] == true &&
        e['witnesses'].contains(pc)) {
      yield (
        'history',
        'Shared observation',
        e['text'] as String,
        "Turn ${e['turn']}"
      );
    }
  }
}

/// Host-only. Never place this data or private actor IDs in a provider request.
SocialMap actorBrief(Map r, String who) {
  final s = r['social'], a = s?['actors']?[who];
  if (a == null) return {'goal': 'NO_AGENDA', 'memories': []};
  final events = s['events'];
  return {
    'goal': a['goal'],
    if (s['impressions']?[who] != null) 'impression': s['impressions'][who],
    if (r['world_sim']?['activities']?[who] != null)
      'activity': r['world_sim']['activities'][who],
    'responses': reactions(r, who, shared: false).reversed.take(8).toList(),
    'limits': statedLimits(r, who, shared: false).toList()..sort(),
    'plans': [
      for (final entry in (events as Map).entries)
        if (entry.value['kind'] == 'plan' &&
            entry.value['actor'] == who &&
            !events.containsKey('plan:${entry.key}'))
          entry.value
    ],
    'decisions': [
      for (final e in events.values)
        if (e['kind'] == 'decision' && e['actor'] == who) e
    ],
    if (a['goal'] == 'PURSUE_OBJECTIVE') 'objective': a['objective'],
    'reliability': a['reliability'],
    'memories': [
      for (final m in (a['memory'] as List).reversed)
        if (!const {'account', 'retract'}
            .contains(events[events[m['ref']]['root'] ?? m['ref']]?['kind']))
          {
            ...m as Map,
            'text': events[m['ref']]['text'],
            'basis': switch (events[m['ref']]['kind']) {
              'receipt' => 'reported',
              'prior' => 'prior knowledge',
              _ => 'firsthand'
            },
            if (events[m['ref']]['sender'] != null)
              'source': events[m['ref']]['sender']
          }
    ],
    'open': [
      for (final p in (s['promises'] as Map).values)
        if (p['status'] == 'OPEN' && (p['by'] == who || p['to'] == who)) p
    ]
  };
}

/// Private behavior guidance. A proposal cannot itself settle a promise.
String conversationDirection(Map r, String who) {
  final brief = actorBrief(r, who);
  final obligations = (brief['open'] as List? ?? []).toList()
    ..sort((a, b) => (a['due_turn'] as int).compareTo(b['due_turn']));
  final pc = r['character']['id'];
  final score = brief['reliability']?[pc] ?? 0;
  final memory = brief['memories'] as List;
  final goal = switch (brief['goal']) {
    'RETURN_FAVOR' =>
      'Offer one concrete favor within your reach. Leave the choice to the player.',
    'SEEK_ALTERNATIVE' =>
      'Seek a fallback before relying on the same person again.',
    'DEMAND_ASSURANCE' =>
      'Ask for collateral or a verifiable first step before extending credit.',
    'PROTECT_PC' =>
      'Point out one danger you can actually see and offer cover.',
    'VERIFY_CLAIMS' =>
      'Check an independent source before acting on the claim.',
    'PURSUE_OBJECTIVE' =>
      'Pursue the recorded objective within current constraints.',
    'NO_AGENDA' =>
      'React to the immediate situation without inventing a prior motive.',
    _ =>
      'Follow the current goal while respecting the established role and available resources.'
  };
  return [
    if (obligations.isNotEmpty)
      "Bring up the nearest commitment if relevant — ${obligations.first['terms']} (turn ${obligations.first['due_turn']}).",
    goal,
    if (brief['impression'] case final Map impression)
      "Private reaction · ${impression['stance']} about ${impression['evidence']['deed']} "
          "(${impression['evidence']['basis']}). Preserve uncertainty and prior boundaries.",
    if (brief['activity'] != null)
      "Respect the current shift · ${brief['activity']}.",
    if ((brief['limits'] as List? ?? []).isNotEmpty)
      "Honor stated limits · ${brief['limits'].join(', ')}.",
    if ((brief['responses'] as List? ?? []).isNotEmpty)
      'Let the latest relevant interaction influence the response. Keep each relationship directional.',
    if (score < 0) 'Ask for evidence before accepting the player’s word.',
    if (score > 0) 'Acknowledge prior follow-through if relevant.',
    if (memory.isNotEmpty && memory.first['basis'] == 'reported')
      'Attribute the report to its source. Do not act as an eyewitness.'
  ].join(' ');
}
