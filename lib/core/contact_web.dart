part of 'npc_compiler.dart';

/// Private host data only. Edges are undirected ID pairs. Only the focal
/// person's frontier is expanded. Never serialize these sheets into player UI.
class ContactWeb {
  // Only independent occupations can carry the automatic NONE lock.
  // A specialist goes through the compiler's existing faction eligibility.
  static RecordMap occupationLocks(String role) => {
    'class': role,
    if ((catalog['NONE']!['classes'] as List).contains(role)) 'faction': 'NONE',
  };

  static const key = 'Known contacts';
  static RecordMap plan(int? age, String seed, [int? count]) {
    if (count != null && (count < 0 || count > 80 || age == null && count != 0))
      throw const FormatException(
          'Known contacts must be 0–80 for a person or 0 for a construct.');
    final n = count ??
        (age == null
            ? 0
            : 8 +
                ((age - 21) * .65).round() +
                Rolls(seed).num('network:size', 0, 4));
    return {
      'target': n,
      'locked': count != null,
      'state': n == 0 ? 'complete' : 'awaiting backstory',
      'links': <String>[]
    };
  }

  // Batch 3 pool lift: circles 4-5 -> 8 classes (fixture rows;
  // origins stay single-string until the game side widens the type).
  static const pools = <String, List<String>>{
    'Freight': [
      'Pilot',
      'Freighter Captain',
      'Dockworker',
      'Courier',
      'Mechanic',
      'Convoy Captain',
      'Transport Specialist',
      'Shipyard Mechanic',
    ],
    'Workshop': [
      'Engineer',
      'Technician',
      'Merchant',
      'Mechanic',
      'Droid Engineer',
      'Smith',
      'Containment Engineer',
      'Architect',
    ],
    'Intelligence': [
      'Investigator',
      'Translator',
      'Courier',
      'Journalist',
      'Intelligence Agent',
      'Broker',
      'Cipher Technician',
      'Security Analyst',
    ],
    'Archives': [
      'Researcher',
      'Teacher',
      'Translator',
      'Journalist',
      'Archivist',
      'Librarian',
      'Archaeologist',
      'Linguist',
    ],
    'Clinic': [
      'Physician',
      'Researcher',
      'Technician',
      'Courier',
      'Medic',
      'Healer',
      'Herbalist',
      'Combat Medic',
    ],
    'Trade': [
      'Merchant',
      'Shopkeeper',
      'Freighter Captain',
      'Investigator',
      'Bonded Merchant',
      'Factor',
      'Accountant',
      'Escrow Broker',
    ],
    'Home': [
      'Teacher',
      'Chef',
      'Artist',
      'Musician',
      'Shopkeeper',
      'Farmer',
      'Accountant',
      'Surveyor',
    ],
  };
  static const motifs = {
    'Freight': 'freight|port|dock|ship|pilot|cargo|courier|transport',
    'Workshop': 'workshop|repair|engineer|mechanic|technician|artisan',
    'Intelligence':
        'undercover|intelligence|informant|agent|spy|broker|surveillance|investigator',
    'Archives': 'archive|temple|jedi|library|scholar|research|teacher',
    'Clinic': 'clinic|medic|hospital|healer|physician',
    'Trade': 'trade|mercantile|merchant|market|bank|shopkeeper'
  };
  static const origins = {
    'Freight': 'Worked the same freight route',
    'Workshop': 'Shared a repair contract',
    'Intelligence': 'Exchanged tips through a mutual source',
    'Archives': 'Used the same research collection',
    'Clinic': 'Coordinated a clinic supply run',
    'Trade': 'Met through a trade counter',
    'Home': 'Knew each other through a local gathering'
  };

  static RecordMap realize(RecordMap root, String story,
      {List<RecordMap> registry = const [], List<RecordMap> ties = const []}) {
    if (story.trim().isEmpty || story.length > 8000)
      throw const FormatException(
          'Provide a backstory of up to 8000 characters.');
    final d = root['dossier'], id = root['id'] as String;
    final seed = root['seed']?.toString() ?? id;
    final plan0 = d[key] as Map;
    if (plan0['backstory'] != null) {
      if (plan0['backstory'] != story || ties.isNotEmpty)
        throw const FormatException(
            'Review the established web before revising it.');
      return RecordMap.from(plan0);
    }
    final basis = '$story ${d['Progression']['class']}';
    final circles = [
      for (final e in motifs.entries)
        if (RegExp(e.value, caseSensitive: false).hasMatch(basis)) e.key,
      'Home'
    ];
    final target = plan0['target'] as int;
    final people = <String, RecordMap>{}, byName = <String, String>{};
    String norm(String v) => v.trim().toLowerCase();
    for (final p in [root, ...registry]) {
      final uid = p['id'] as String;
      if (uid.trim().isEmpty || people.containsKey(uid))
        throw const FormatException('Duplicate or missing contact ID.');
      people[uid] = p;
      final n = p['name'] ?? p['dossier']?['Identity']?['name'];
      if (n is String && n.isNotEmpty) {
        if (byName.containsKey(norm(n)))
          throw const FormatException(
              'Ambiguous names. Resolve IDs before linking.');
        byName[norm(n)] = uid;
      }
    }
    final links = <String>[],
        edges = <RecordMap>[],
        created = <RecordMap>[],
        groups = <String, List<String>>{};
    final used = <String>{};
    void connect(String a, String b, String why) {
      final pair = [a, b]..sort();
      if (a == b || why.trim().isEmpty)
        throw const FormatException('Invalid relationship.');
      if (used.add(pair.toString()))
        edges.add({'a': pair[0], 'b': pair[1], 'basis': why});
    }

    void attach(String uid, String group, String why) {
      if (links.contains(uid) || uid == id)
        throw const FormatException('Duplicate or self contact.');
      links.add(uid);
      connect(id, uid, why);
      (groups[group] ??= []).add(uid);
    }

    final reserved = <RecordMap>[
      for (final uid in plan0['links'])
        if (!ties.any((t) => t['id'] == uid))
          {'id': uid, 'basis': 'Already linked'},
      ...ties
    ];
    for (final e in byName.entries) {
      if (e.value == id ||
          !RegExp('(?:^|[^a-z0-9])' + RegExp.escape(e.key) + r'(?![a-z0-9])')
              .hasMatch(norm(story))) continue;
      if (!reserved.any((t) =>
          t['id'] == e.value || norm(t['locks']?['name'] ?? '') == e.key)) {
        reserved
            .add({'id': e.value, 'basis': 'Named in the supplied backstory'});
      }
    }
    if (reserved.length > target)
      throw const FormatException(
          'Increase the contact count to preserve all established ties.');
    final rng = Rolls(seed);
    for (var i = 0; i < target; i++) {
      final supplied = i < reserved.length;
      final t = supplied ? reserved[i] : <String, dynamic>{};
      final locks = RecordMap.from(t['locks'] ?? {});
      final group = t['circle'] ??
          (supplied
              ? 'Established'
              : circles[(i - reserved.length) ~/ 3 % circles.length]);
      final why =
          t['basis'] ?? origins[group] ?? 'Established in the backstory';
      final prior = t['id'] ??
          (locks['name'] == null ? null : byName[norm(locks['name'])]);
      if (prior != null) {
        final p = people[prior];
        if (p == null)
          throw const FormatException(
              'Unknown contact ID. Supply locks for a new person.');
        final profile = p['dossier'];
        for (final e in locks.entries) {
          final v = p[e.key] ??
              profile?['Identity']?[e.key] ??
              profile?['Progression']?[e.key] ??
              profile?['Faction']?[e.key == 'wing' ? 'division' : e.key] ??
              p['attributes']?[e.key] ??
              profile?['Appearance']?[e.key] ??
              profile?['Portrait sources']?[e.key];
          if (v != e.value)
            throw FormatException('Review existing contact lock ${e.key}.');
        }
        attach(prior, group, why);
        continue;
      }
      final uid = '$id:tie:$i';
      if (people.containsKey(uid))
        throw const FormatException('Existing contact slot. Reuse its ID.');
      if (!supplied) {
        locks.addAll(occupationLocks(rng.pick('job:$i', pools[group]!)));
        if (group == 'Home') locks['homeland'] = d['Identity']['homeland'];
      }
      final place = t['location'] ??
          (group == 'Home'
              ? d['Identity']['homeland']
              : d['Identity']['residence']);
      var person =
          NpcCompiler.generate(uid, locks: locks, location: place, reason: why);
      if (byName.containsKey(norm(person['name']))) {
        if (locks.containsKey('name'))
          throw const FormatException('Use the established ID.');
        for (var k = 1; k <= 500; k++) {
          final sex = person['dossier']['Identity']['sex'];
          final n = rng.pick('first:$i:$k', names[sex] ?? names['Neutral']!) +
              ' ' +
              rng.pick('last:$i:$k', surnames);
          if (!byName.containsKey(norm(n))) {
            locks['name'] = n;
            break;
          }
        }
        if (!locks.containsKey('name'))
          throw const FormatException('Name pool exhausted.');
        person = NpcCompiler.generate(uid,
            locks: locks, location: place, reason: why);
      }
      byName[norm(person['name'])] = uid;
      people[uid] = person;
      created.add(person);
      attach(uid, group, why);
    }
    for (final group in groups.entries) {
      // No unearned assumptions about existing named residents or their identities.
      final ids =
          group.value.where((v) => created.any((p) => p['id'] == v)).toList();
      if (group.key == 'Established') continue;
      for (var j = 1; j < ids.length; j++) {
        connect(ids[j - 1], ids[j],
            origins[group.key] ?? 'Worked together through ${group.key}');
      }
    }
    for (final p in created) {
      final uid = p['id'];
      final own = p['dossier'][key];
      final related = <String>[
        for (final e in edges)
          if (e['a'] == uid || e['b'] == uid) e['a'] == uid ? e['b'] : e['a']
      ];
      if (own['target'] < related.length)
        throw const FormatException('Contact lock excludes established edges.');
      own['links'] = related;
      own['state'] = related.length == own['target'] ? 'complete' : 'frontier';
    }
    return {
      ...plan0,
      'state': 'complete',
      'backstory': story,
      'links': links,
      'edges': edges,
      'people': created
    };
  }
}
