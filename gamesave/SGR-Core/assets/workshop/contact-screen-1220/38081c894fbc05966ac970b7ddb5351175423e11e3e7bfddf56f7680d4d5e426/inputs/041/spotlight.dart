import 'contact_book.dart';
import 'campaign_folder.dart';

/// Build a small, public view from existing contact cards. Match names only
/// to retrieve context. A mention never establishes attendance or knowledge.
List<Map<String, dynamic>> spotlight(JsonMap snap, String action, String prose,
    {List<String> arrivals = const []}) {
  final ctx = snap['records']['context_pack'];
  final confirmed = <String>{
    if (ctx['cast_turn'] == ctx['turn'])
      ...List<String>.from(ctx['scene_cast'] ?? [])
  };
  final cards =
      contactBook(snap, withArt: false, internal: true)['contacts'] as List;
  final first = <String, int>{};
  for (final c in cards) {
    final name = c['name'].toString().toLowerCase().split(' ').first;
    first[name] = (first[name] ?? 0) + 1;
  }
  final selected = <int, int>{};
  final witnesses = <dynamic>{
    for (final e in (snap['records']['social']?['events'] as Map? ?? {}).values)
      if (e['kind'] == 'observe' &&
          e['shared'] == true &&
          e['turn'] == ctx['turn'])
        ...e['witnesses']
  };
  final scene = '$prose ${ctx['objective'] ?? ''}';
  bool match(String text, String name) =>
      name.length >= 3 &&
      RegExp('(?:^|[^a-z0-9])${RegExp.escape(name)}(?=[^a-z0-9]|\$)',
              caseSensitive: false)
          .hasMatch(text);
  for (final (i, c) in cards.indexed) {
    final id = c['contact_id'];
    final name = c['name'].toString();
    final short = name.split(' ').first;
    bool mentions(String text) =>
        match(text, name) ||
        (c['identified'] == true &&
            short.length >= 4 &&
            first[short.toLowerCase()] == 1 &&
            match(text, short));
    if (arrivals.contains(id)) {
      selected[i] = 0;
    } else if (confirmed.contains(id)) {
      selected[i] = 1;
    } else if (mentions(action)) {
      selected[i] = 2;
    } else if (mentions(scene)) {
      selected[i] = 3;
    } else if (witnesses.contains(id)) {
      selected[i] = 4;
    }
  }
  final ids = selected.keys.toList()
    ..sort((a, b) {
      final order = selected[a]!.compareTo(selected[b]!);
      return order != 0 ? order : a.compareTo(b);
    });
  final active = ids.take(6).toList();
  final result = <Map<String, dynamic>>[];
  for (final index in active) {
    final card = cards[index];
    final links = <String>[];
    final present = confirmed.contains(card['contact_id']);
    final entering = arrivals.contains(card['contact_id']);
    if ((present || entering) && card['identified'] == true) {
      for (final j in active) {
        final other = cards[j];
        if (j == index ||
            other['identified'] != true ||
            !(confirmed.contains(other['contact_id']) ||
                arrivals.contains(other['contact_id']))) continue;
        if ((card['connections'] ?? []).contains(j) ||
            (other['connections'] ?? []).contains(index)) {
          links.add(other['name']);
        }
      }
    }
    final facts = <Map>[
      ...card['operations'],
      ...card['history'],
      ...card['leads']
    ];
    List<Map> brief(Iterable<Map> rows, int count) => [
          for (final row in rows
              .where((x) =>
                  x['value'] is String && (x['value'] as String).length <= 280)
              .take(count))
            {'label': row['label'], 'value': row['value']}
        ];
    result.add({
      for (final key in [
        'name',
        'role',
        'identified',
        'suspected',
        'channel',
        'blocked',
        'circle'
      ])
        if (card[key] != null) key: card[key],
      'basis': present
          ? 'present'
          : entering
              ? 'possible entry'
              : 'reference only',
      if (links.isNotEmpty) 'knownLinks': links,
      'anchors': brief(
          card['facts'].cast<Map>().where((f) =>
              card['identified'] == true ||
              ['Last seen', 'Evidence custody', 'Recorded labels']
                  .contains(f['label'])),
          3),
      if (card['identified'] == true)
        'sharedEvidence': brief(facts.where((e) {
          final label = e['label'] as String;
          return label.startsWith('You promised') ||
              label.startsWith('Promised to you') ||
              label.startsWith('Relay ·') ||
              [
                'Shared observation',
                'Reported to you',
                'Reported finding',
                'Betrayed by you',
                'Witnessed betrayal',
                'Witnessed betrayal of an ally',
                'Stated boundary'
              ].contains(label);
        }), 4),
    });
  }
  return result;
}

bool allowsReunion(String journey, bool confirmed, bool used) =>
    confirmed &&
    !used &&
    const {'local', 'on_time', 'delayed'}.contains(journey);

/// Private, first-turn projection only. The engine verifies all travel receipts.
/// Never place this in the contact book or in a player's action options.
Map<String, dynamic> reunionLeads(Map r) {
  final ctx = r['context_pack'];
  final world = r['world_sim'];
  final turn = r['clock_state']?['turn'];
  final out = <String, dynamic>{};
  if (turn == null || ctx?['cast_turn'] != turn || world?['pursuits'] == null) {
    return out;
  }
  final people = {for (final n in r['npcs']?['records'] ?? []) n['id']: n};
  for (final id in (ctx['scene_cast'] as List? ?? []).take(6)) {
    final row = world['pursuits'][id];
    final receipt = row?['reunion'];
    final npc = people[id];
    final card = npc?['public_contact'];
    if (receipt == null ||
        npc == null ||
        npc['identity_known'] == false ||
        card?['identified'] == false ||
        (npc['name'] ?? npc['public_name'] ?? card?['name'] ?? '') == '')
      continue;
    final entry = world['encounters']?[id]?['entry'];
    final confirmed = row['state'] == 'met' &&
        row['place'] == ctx['loc'] &&
        entry?['action'] == row['action'] &&
        entry?['turn'] == turn;
    final journey = receipt['journey'] ?? 'local';
    if (!allowsReunion(journey, confirmed, receipt['turn'] != turn)) continue;
    out[id] = {
      'status': 'met',
      'approach': receipt['approach'],
      if (journey != 'local')
        'journey': journey == 'delayed'
            ? 'delayed en route'
            : 'travelled to check the lead',
    };
  }
  return out;
}
