/// A player-only projection. Never pass a whole NPC, history record or dossier to UI.
import 'dart:convert';
import 'dart:io';
import 'package:crypto/crypto.dart';
import 'campaign_folder.dart';
import 'social.dart';

const _networkArt = {
  '1deb4fa4f71ebaad36d1343673ce8375b521edf504a35b5d0322d994887e9123': 4,
  '79a92873a71215be048cc00ea5cdd3ccca1b17e0dff45554c904600dc540fd80': 5,
  '873ec97b9e63fe62872b1a35323e718ad41b5a981e327620cfe0af330292c22e': 6,
  '06c824069a94e005873016e5a2c4b2ccc039c49754505367f201f463af97b437': 7,
  '810c11885b6dc0393839fd598cf208e5986777910189683a890dd4050f0d8122': 8,
  '6728be948e96ce091d4ac9c11f3f13d1983972143045dfc635ca5eab3a181ccd': 9,
  '16f74cf451dd522eb0880589423078cd53552966ec51f431e1ad708e28c4df17': 10,
  'a9b5c543c65c8bc354dcf324bc71b414cda59a6f8bedbefbe7fb7806254eaaf9': 11,
  '5f0cb4d29b2cf446a237aa7bfcc3ff274d3db5dbd9ec668ae72b14becdbec299': 12,
  '116bb65e17018bde017235f90cfd01426fdde49465f1fe0583208f5bd67f2b28': 13,
  '42dce8f56e33dc79e0e38a55f1f9ed8a642f7ce5abedd9ea6557f1c2a5dac0ab': 14,
  'b2f279655a55c2b094e3ddb5e5141a53a36477753c6cb910764ccf041ea64262': 15,
  '898b6ddd56a4f92aedae3aa5c6e8deb4778bd280b1eb0f74743d8a94082500ea': 16,
  '487288accbe72746fabc517c216019080dd4c104b4674c1929bd08c8cc5380b1': 17,
  '8b9a70f58f80bec82b4ab49cbdb83f8e1176ef7b6208540e2718e2e2f5c5765e': 18,
  'b9d00048ab54bb71b8bd48301fb38b83bc6b66279f88aaa781690f4b7ad8ad2b': 19,
  'ead87c39a326f9087952014e2a62b8fe932b31cc07ef0349451fef2027f27f13': 20,
  'a5818e97880a3c86dd7f2787ac166db29f760bfb2ce2e804944ae6e99ef619ee': 21,
  '7e6bc7d544589fbdf3905e7fa4e8f38a6c244e374b6b260646d018a0e3f22618': 22,
  'f24111be328e0b2a72f2f4c16a01adf7256625149109a256b911cffd469f7bae': 23,
};
const metrics = ['Trust', 'Respect', 'Loyalty', 'Attraction'];
// Only presentation mappings verified in the supplied older Contacts screen.
// Artwork keys are the exact observed appearance revisions from that checkpoint.
const _legacy = {
  'veyra_senn': (
    'Veyra Senn',
    'Intelligence broker',
    0,
    '6406206f9f2ed397bc83d4e66cc72ad4f49870b90d18e5233e6c58bf256bdccf'
  ),
  'mace_windu': (
    'Mace Windu',
    'Former master',
    1,
    '26083414067489743605fd0f14ccd2d5066b3a6b654bf8f68c0cfc1d53e91607'
  ),
  'san_hill': (
    'San Hill',
    'Banking Clan chairman',
    2,
    '0f4858e97575d469cef69488588d9bbc0ab65c131fd0abb2505d572460d8d1b3'
  ),
  'unknown_woman_92': (
    'Unidentified woman',
    'Suspected Sith intermediary',
    3,
    'ed2a6713e8dc8ff8e4f3f2bd80a46093c86db31baba4c526bba30330ef813072'
  )
};
JsonMap contactArtIndex() => {
      'network': _networkArt,
      'legacy': {
        for (final e in _legacy.entries)
          e.key: [e.value.$1, e.value.$2, e.value.$3, e.value.$4]
      }
    };

String? _str(dynamic v) => v is String && v.trim().isNotEmpty ? v.trim() : null;
Map _map(dynamic v) => v is Map ? v : {};
List _list(dynamic v) => v is List ? v : [];
bool _visible(Map v) =>
    v['hidden'] != true &&
    v['private'] != true &&
    v['known'] != false &&
    ['public', 'player', 'observed'].contains(v['visibility'] ?? 'public');
String _number(int v) => v
    .toString()
    .replaceAllMapped(RegExp(r'(\d)(?=(\d{3})+$)'), (m) => '${m[1]},');
String _two(int n) => n.toString().padLeft(2, '0');
String _duration(int m) => m == 0
    ? 'New contact'
    : m == 1
        ? 'Known for 1 month'
        : 'Known for $m months';

String? _due(String order, Map clock) {
  final m = RegExp(r'within (\d+) hours of Day (\d+) (\d\d):(\d\d)',
          caseSensitive: false)
      .firstMatch(order);
  final t = RegExp(r'^(\d\d):(\d\d)$')
      .firstMatch(clock['local_time']?.toString() ?? '');
  if (m == null || t == null || clock['day'] is! int) return null;
  final hour = int.parse(m[3]!), minute = int.parse(m[4]!);
  if (hour > 23 || minute > 59) return null;
  final end =
      int.parse(m[2]!) * 1440 + hour * 60 + minute + int.parse(m[1]!) * 60;
  final left = end -
      (clock['day'] as int) * 1440 -
      int.parse(t[1]!) * 60 -
      int.parse(t[2]!);
  final stamp =
      'Day ${end ~/ 1440} · ${_two(end % 1440 ~/ 60)}:${_two(end % 60)}';
  return left > 0
      ? '$stamp · ${left ~/ 60}h ${_two(left % 60)}m left'
      : '$stamp · Deadline reached';
}

bool _linked(Map e, String id) =>
    e['agent'] == id ||
    e['contact_id'] == id ||
    _list(e['contact_ids']).contains(id) ||
    _list(e['participants']).contains(id);

/// Read only a previously observed, checksummed PNG. A corrupt cache never
/// causes an unobserved portrait or a private identity to replace it.
String? verifiedPortrait(FolderCampaign? save, String fingerprint) {
  if (save == null || !RegExp(r'^[a-f0-9]{64}$').hasMatch(fingerprint))
    return null;
  try {
    for (final dir in ['appearance', 'appearance/assets']) {
      if (FileSystemEntity.typeSync(save.file(dir).path, followLinks: false) !=
          FileSystemEntityType.directory) return null;
    }
    final path = 'appearance/assets/$fingerprint';
    final file = save.file('$path.png'), meta = save.file('$path.json');
    if ([file, meta].any((f) =>
        FileSystemEntity.typeSync(f.path, followLinks: false) !=
        FileSystemEntityType.file)) return null;
    final info = jsonDecode(meta.readAsStringSync());
    final bytes = file.readAsBytesSync();
    if (info['fingerprint'] == fingerprint &&
        sha256.convert(bytes).toString() == info['sha256'] &&
        bytes.length >= 8 &&
        base64Encode(bytes.take(8).toList()) == 'iVBORw0KGgo=')
      return base64Encode(bytes);
  } catch (_) {
    return null;
  }
  return null;
}

JsonMap contactBook(JsonMap snapshot,
    {FolderCampaign? save,
    Map? layout,
    bool withArt = true,
    bool internal = false}) {
  final r = snapshot['records'] as Map, clock = _map(r['clock_state']);
  final cards = <JsonMap>[];
  final positions = <String, int>{};
  final connections = <List>[];
  final items = _list(_map(r['inventory'])['items']);
  final gear = items.any((x) => [
        'secure communicator',
        'comlink',
        'communicator'
      ].contains(_str(x is Map ? x['name'] : x)?.toLowerCase()));
  final canAct = _map(r['character'])['alive'] == true &&
      _map(r['progression'])['combat'] == null &&
      _map(r['gate_run'])['active'] != true &&
      _map(r['context_pack'])['pending_action'] == null;

  final images = withArt && layout?['imagery']?['cinematic'] != false;
  final details = layout?['visuals']?['dossiers'] != false;
  final people = _list(_map(r['npcs'])['records']).whereType<Map>();
  final history = _list(_map(r['history'])['events'])
      .whereType<Map>()
      .where(_visible)
      .toList();
  for (final person in people) {
    final id = _str(person['id']);
    if (id == null || !_visible(person)) continue;
    final c = _map(person['public_contact']);
    if (!_visible(c)) continue;
    final old = _legacy[id];
    if (old == null &&
        c.isEmpty &&
        person['known'] != true &&
        _str(person['public_name']) == null &&
        _str(person['public_role']) == null &&
        _str(person['last_seen']) == null) continue;
    final explicitName = _str(c['name']) ?? _str(person['public_name']);
    final masked =
        c['identified'] == false || person['identity_known'] == false;
    final legacy = masked || (explicitName != null && explicitName != old?.$1)
        ? null
        : old;
    final identified =
        !masked && (explicitName != null || (legacy != null && legacy.$3 != 3));
    final anonymous = _str(c['alias']) ??
        (legacy?.$3 == 3 ? 'Unidentified woman' : 'Unidentified contact');
    final name = identified ? (explicitName ?? legacy!.$1) : anonymous;
    final role = _str(c['role']) ??
        _str(person['public_role']) ??
        (!masked ? legacy?.$2 : null);
    final suspect = c['role_confirmed'] == false ||
        RegExp(r'^(suspected|possible|alleged|rumored)\b', caseSensitive: false)
            .hasMatch(role ?? '');
    final age = c['age'] ?? (legacy?.$3 == 0 ? person['age'] : null);
    final months = c['relationship_months'] ??
        (legacy?.$3 == 0 ? person['relationship_months'] : null);
    final scores = <String, int>{};
    for (final label in [...metrics, 'Rivalry']) {
      if (!identified) break;
      final key = label.toLowerCase();
      final value =
          _map(c['metrics'])[key] ?? (legacy?.$3 == 0 ? person[key] : null);
      if (value is int && value >= 0 && value <= 100)
        scores[label] = displayedScore(r, id, key, value);
    }
    final facts = <JsonMap>[],
        leads = <JsonMap>[],
        events = <JsonMap>[],
        work = <JsonMap>[];
    void add(List<JsonMap> rows, String label, dynamic value,
        {dynamic source}) {
      final v = _str(value);
      if (v == null || rows.any((x) => x['value'] == v && x['label'] == label))
        return;
      rows.add({
        'label': label,
        'value': v,
        if (_str(source) != null) 'source': _str(source)
      });
    }

    for (final field in {
      'affiliation': 'Affiliation',
      'relationship': 'Connection',
      'location': 'Last known location',
      'last_seen': 'Last seen',
      'status': 'Status',
      'equipment': 'Observed equipment',
      'appearance': 'Appearance',
      'shared': 'Shared knowledge'
    }.entries) {
      add(facts, field.value, c[field.key]);
    }
    if (c['last_seen'] == null && !masked)
      add(facts, 'Last seen', person['last_seen']);
    if (legacy?.$3 == 0 && !masked) {
      if (c['location'] == null)
        add(facts, 'Last known location', person['location']);
      final payment = person['payment_received'];
      if (payment is int &&
          payment >= 0 &&
          history.any((e) =>
              _str(e['event'])
                  ?.contains('Veyra received initial bounty payment') ==
              true)) {
        add(facts, 'Initial payment',
            '${_number(payment)} credits received by Veyra',
            source: 'Payment record');
      }
    }
    if (legacy?.$3 == 1 && !masked) {
      final background = _str(_map(r['character'])['backstory']);
      if (background?.contains('trained by Mace Windu') == true)
        add(facts, 'Personal history', 'Trained you in the Jedi Order.',
            source: 'Your recollection');
    }
    if (!identified) add(leads, 'Identity', 'No confirmed name on record.');
    if (suspect) add(leads, 'Possible role', role);
    if (legacy?.$3 == 3 && _visible(_map(r['intelligence']))) {
      final custody = _str(_map(r['intelligence'])['evidence_custody']);
      if (custody?.contains('cylinders held by unknown woman') == true) {
        add(facts, 'Evidence custody',
            'Last recorded with the intelligence cylinders.',
            source: 'Surveillance');
        for (final note
            in _list(_map(r['intelligence'])['observed']).whereType<String>()) {
          if (note.startsWith('Three cylinders:'))
            add(facts, 'Recorded labels', note.substring(16).trim(),
                source: 'Surveillance');
        }
      }
    }
    final order = c.containsKey('order')
        ? _str(c['order'])
        : (legacy?.$3 == 1 && !masked ? _str(person['order']) : null);
    final due = order == null ? null : _due(order, clock);
    if (order != null) {
      add(work, 'Order', order);
      add(work, 'Deadline', due);
    }
    for (final mission
        in _list(_map(r['missions'])['records']).whereType<Map>()) {
      if (masked || !_visible(mission) || !_linked(mission, id)) continue;
      final label = _str(mission['public_title']) ??
          _str(mission['title']) ??
          (mission['id'] == 'refinery'
              ? 'Refinery reconnaissance'
              : 'Linked mission');
      add(
          work,
          label,
          mission['objective'] ??
              (mission['status'] == 'active' ? 'Active' : mission['status']));
      if (mission['agent'] == id &&
          (mission['id'] == 'refinery' || mission['reported'] == true)) {
        for (final finding in _list(mission['findings']))
          add(work, 'Reported finding', finding);
      }
    }
    for (final event in history) {
      final v = _str(event['event']);
      if (v == null) continue;
      if (legacy?.$3 == 0 &&
          v == 'Revealed Jedi identity; learned dossier contents' &&
          _list(person['knowledge']).contains('Rick is a Jedi')) {
        add(events, _str(event['time']) ?? 'Disclosure',
            'You revealed your Jedi identity and learned what was in the dossier.');
      }
      if (!masked && _linked(event, id) ||
          !masked &&
              (legacy?.$3 == 0 &&
                      (RegExp(r'\bVeyra\b').hasMatch(v) ||
                          v.contains('received refinery report')) ||
                  legacy?.$3 == 1 && RegExp(r'\bMace\b').hasMatch(v))) {
        add(
            event['confirmed'] == false ? leads : events,
            _str(event['time']) ?? 'Recorded encounter',
            v
                .split('; ')
                .where((t) => t.isNotEmpty)
                .map((t) => t[0].toUpperCase() + t.substring(1))
                .join('. '),
            source: event['source']);
      }
    }
    for (final e in {
      'facts': facts,
      'leads': leads,
      'events': events,
      'operations': work
    }.entries) {
      for (final item in _list(c[e.key])) {
        if (item is String)
          add(e.value, e.key == 'leads' ? 'Unconfirmed' : 'Recorded', item);
        if (item is Map && _visible(item)) {
          final target = item['confirmed'] == false ? leads : e.value;
          add(target, _str(item['label']) ?? _str(item['time']) ?? 'Recorded',
              item['text'],
              source: item['source']);
        }
      }
    }
    if (identified && details) {
      for (final (group, label, value, source) in socialRows(r, id)) {
        add(
            group == 'leads'
                ? leads
                : group == 'history'
                    ? events
                    : work,
            label,
            value,
            source: source);
      }
    }
    final known = _map(_map(_map(r['appearance'])['characters'])[id]);
    final fp = _str(known['known']);
    final revisions = _list(known['history']).whereType<Map>().toList();
    final revision = revisions.lastWhere(
        (rev) =>
            rev['fingerprint'] == fp &&
            (known['known_turn'] == null || rev['turn'] == known['known_turn']),
        orElse: () => {});
    final observedOK = fp != null && !masked && revision.isNotEmpty;
    final observed = observedOK ? _map(revision['visual']) : {};
    final traits = observed['disguise'] == null || observed['disguise'] == false
        ? _map(observed['physical_traits'])
        : {};
    final species = _str(c['species']) ?? _str(traits['species']);
    final appearance = <JsonMap>[];
    if (observedOK) {
      add(appearance, 'Last observed turn',
          (known['observed_turn'] ?? revision['turn'])?.toString());
      add(appearance, 'Appearance revision',
          (known['observed_count'] ?? 1).toString());
      final mask = observed['disguise'];
      if (mask != null && mask != false) {
        add(
            appearance,
            'Disguise',
            _str(mask) ??
                _str(_map(mask)['visible_description']) ??
                'Concealing attire');
      } else if (identified) {
        final kit = observed['equipment'];
        final pieces =
            kit is Map ? kit.values.toList() : (kit is List ? kit : [kit]);
        for (final piece in pieces) {
          if (piece is Map && (!_visible(piece) || piece['visible'] == false))
            continue;
          add(appearance, 'Equipped', _str(piece) ?? _str(_map(piece)['name']));
        }
        for (final field in ['injuries', 'cybernetics']) {
          for (final mark in _list(observed[field]).whereType<Map>()) {
            if (!_visible(mark) ||
                mark['visible'] == false ||
                ['removed', 'healed'].contains(mark['status'])) continue;
            final line = [
              _str(mark['location']),
              _str(mark['visible_description'])
            ].whereType<String>().join(' · ');
            add(appearance, field == 'injuries' ? 'Injury' : 'Cybernetic',
                line);
          }
        }
        add(appearance, 'Condition', _str(observed['condition']));
        for (final k in [
          'species',
          'physique',
          'heightCm',
          'face',
          'eyes',
          'hair',
          'complexion',
          'distinguishing',
          'movement',
          'expression',
          'presentation',
          'form'
        ]) {
          final v = traits[k];
          if (v is String || v is int) {
            add(
                appearance,
                k == 'heightCm'
                    ? 'Height (cm)'
                    : k[0].toUpperCase() + k.substring(1),
                v.toString());
          }
        }
      }
    }
    final portraitOK = images && observedOK;
    final portrait = portraitOK ? verifiedPortrait(save, fp) : null;
    final art =
        portraitOK && legacy != null && legacy.$4 == fp && portrait == null
            ? legacy.$3
            : null;
    final alert = _str(c['alert']) ??
        (order != null
            ? (due?.contains('reached') == true
                ? 'Deadline reached'
                : order.toLowerCase().contains('return to coruscant')
                    ? 'Recall order active'
                    : 'Order on file')
            : null);
    final relay = _map(c['relay']);
    final legacyChannel = legacy?.$3 == 0 &&
            (_list(_map(r['context_pack'])['choices'])
                    .contains('Contact Veyra') ||
                history.any((e) =>
                    _str(e['event'])?.contains('received refinery report') ==
                    true))
        ? 'Refinery report channel'
        : legacy?.$3 == 1 &&
                history.any((e) =>
                    _str(e['event'])?.contains('acknowledged recall') == true)
            ? 'Recall return channel'
            : null;
    final channel =
        c.containsKey('channel') ? _str(c['channel']) : legacyChannel;
    final blocked = channel == null
        ? 'No known comm channel'
        : identified && statedLimits(r, id).contains('CONTACT')
            ? 'Contact paused'
            : !contactActive(person) ||
                    !_visible(relay) ||
                    relay['available'] == false
                ? 'Channel unavailable'
                : !gear
                    ? 'No communicator in inventory'
                    : !canAct
                        ? 'Resolve the pending scene first'
                        : null;
    positions[id] = cards.length;
    connections.add(_list(c['connections']));
    cards.add({
      if (internal) 'contact_id': id,
      if (channel != null && _visible(relay)) 'channel': channel,
      if (blocked != null) 'blocked': blocked,
      if (_str(c['circle']) != null) 'circle': c['circle'],
      if (c['origin'] == 'network-152') 'expanded': true,
      'name': name,
      'identified': identified,
      'suspected': suspect,
      if (role != null) 'role': role,
      if (identified && age is int && age > 0) 'age': age,
      if (identified && months is int && months >= 0)
        'duration': _duration(months),
      if (species != null) 'species': species,
      if (alert != null) 'alert': alert,
      if (due != null) 'deadline': due,
      if (art != null) 'tile': art,
      if (portraitOK &&
          portrait == null &&
          _networkArt.containsKey(fp) &&
          c['origin'] == 'network-152')
        'tile': _networkArt[fp],
      if (portrait != null) 'png': portrait,
      'scores': scores,
      'appearance': details ? appearance : [],
      'facts': details ? facts : [],
      'leads': details ? leads : [],
      'operations': details ? work : [],
      'history': details ? events.reversed.toList() : [],
    });
  }
  for (var index = 0; index < cards.length; index++) {
    if (details && cards[index]['identified'] == true) {
      final visible = <int>{
        for (final other in connections[index])
          if (positions[other] != null &&
              positions[other] != index &&
              cards[positions[other]!]['identified'] == true)
            positions[other]!
      };
      if (visible.isNotEmpty) cards[index]['connections'] = visible.toList();
    }
  }
  return {
    'contacts': cards,
    'checkpoint': snapshot['sha256'],
    'day': clock['day'],
    'turn': clock['turn'],
    'time': _str(clock['local_time']),
    'charts': layout?['visuals']?['charts'] != false,
    'details': details,
    'portraitSize': layout?['imagery']?['portrait_size'] ?? 'standard'
  };
}

String contactLines(JsonMap book) {
  final cards = book['contacts'] as List;
  if (cards.isEmpty) return 'No known contacts.';
  return [
    for (final c in cards)
      [
        c['name'],
        c['role'],
        c['alert'],
        c['blocked'] ?? c['channel'],
        c['duration'],
        for (final e in (c['scores'] as Map).entries) '${e.key} ${e.value}/100'
      ].whereType<String>().join(' · ')
  ].join('\n');
}
