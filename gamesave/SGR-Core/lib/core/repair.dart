import 'dart:convert';
import 'gate.dart';
import 'generator_contract.dart';

/// Empty lists, zero, false, redacted values and explicit "unknown" are facts.
/// An absent field is distinct from an intentionally blank protected path.
bool blank(dynamic v) => v == null || v is String && v.trim().isEmpty;
dynamic atPath(Map root, String path) {
  dynamic v = root;
  for (final k in path.split('.')) {
    if (v is! Map) return null;
    v = v[k];
  }
  return v;
}

class SheetRepair {
  final RecordMap before, after;
  final List<String> added;
  final String reason;
  String get id => before['id'];
  const SheetRepair._(this.before, this.after, this.added, this.reason);

  static final aliases = {
    for (final key in portraitKeys) key: ['dossier.Portrait sources.$key'],
    'demeanor': ['dossier.Appearance.demeanor'],
    'name': ['name', 'dossier.Identity.name'],
    'species': ['species', 'dossier.Identity.species'],
    'sex': ['sex', 'dossier.Identity.sex'],
    'age': ['age', 'dossier.Identity.age'],
    'homeland': ['homeland', 'dossier.Identity.homeland'],
    'class': ['class', 'dossier.Progression.class'],
    for (final key in buildKeys) key: ['dossier.Progression.$key'],
    'faction': ['faction', 'faction_id'],
    'wing': ['wing', 'dossier.Faction.division'],
    'stage': ['stage', 'dossier.Faction.stage'],
    'knownContacts': ['dossier.Known contacts.target'],
    'CRP': ['attributes.CRP', 'stats.CRP', 'CRP'],
    'primary': ['dossier.Private preferences.primary'],
    'exclusive': ['dossier.Relationships.exclusivity']
  };
  static RecordMap _locks(RecordMap sheet, RecordMap facts) {
    final result = <String, dynamic>{};
    void lock(String k, dynamic v) {
      if (blank(v)) return;
      if (!aliases.containsKey(k) || result.containsKey(k) && result[k] != v)
        throw FormatException('Conflicting established fact — $k');
      result[k] = v;
    }

    for (final e in aliases.entries) {
      for (final path in e.value) {
        lock(e.key, atPath(sheet, path));
      }
    }
    final section = atPath(sheet, 'dossier.Progression');
    if (section is Map) recordedBuild(section).forEach(lock);
    final affiliation = atPath(sheet, 'dossier.Faction.affiliation');
    if (!blank(affiliation)) {
      final code = catalog.keys
          .where((k) => catalog[k]!['name'] == affiliation)
          .firstOrNull;
      if (code == null)
        throw const FormatException(
            'Unknown affiliation. Review before completing.');
      lock('faction', code);
    }
    facts.forEach(lock);
    return result;
  }

  /// A dry run. Only Store.commitScene writes an approved candidate.
  static SheetRepair propose(RecordMap sheet,
      {required String location,
      required String locationName,
      required String reason,
      RecordMap facts = const {}}) {
    final id = sheet['id'];
    if (id is! String ||
        id.isEmpty ||
        sheet['locationId'] != location ||
        sheet['gateId'] != null ||
        sheet['canon'] == true ||
        sheet['alive'] == false ||
        ['dead', 'defeated'].contains(atPath(sheet, 'state.status')) ||
        reason.trim().isEmpty ||
        reason.length > 320)
      throw const FormatException('Not a repairable local NPC');
    final locks = _locks(sheet, facts);
    final savedOccupation = atPath(sheet, 'dossier.Economy.occupation');
    if (!locks.containsKey('class') &&
        !blank(savedOccupation) &&
        catalog.values
            .any((r) => (r['classes'] as List).contains(savedOccupation))) {
      locks['class'] = savedOccupation;
    }
    final knownReason =
        sheet['sceneReason'] ?? atPath(sheet, 'dossier.History.reason');
    final why = blank(knownReason) ? reason : knownReason as String;
    final seed = blank(sheet['seed']) ? id : sheet['seed'] as String;
    final template = NpcCompiler.generate(seed,
        location: locationName, reason: why, locks: locks);
    template.addAll({'id': id, 'sceneReason': why, 'locationId': location});
    final d = template['dossier'];
    final knownAppearance = atPath(sheet, 'dossier.Appearance.presentation');
    if (!blank(knownAppearance) &&
        d['Inventory'].isNotEmpty &&
        d['Inventory'].first['name'] == d['Appearance']['presentation']) {
      d['Inventory'].first['name'] = knownAppearance;
    }
    final currentStatus = atPath(sheet, 'state.status');
    if (['dead', 'defeated', 'retired'].contains(currentStatus) ||
        ['dead', 'defeated'].contains(sheet['status']))
      throw const FormatException('Inactive character');

    // Carry dependent facts forward before completing the rest of the profile.
    final goal = atPath(sheet, 'dossier.Psychology.ambition');
    if (!blank(goal)) {
      d['History']['objective'] = goal;
      d['Economy']['financialAmbition'] = goal;
    }
    if (sheet['stats'] is Map)
      template['attributes'].addAll(Map<String, int>.from(sheet['stats']));
    if (sheet['credits'] != null) d['Economy']['credits'] = sheet['credits'];
    if (sheet['level'] != null) d['Progression']['level'] = sheet['level'];
    if (sheet['inventory'] is List) {
      d['Inventory'] = sheet['inventory'];
    } else if (sheet.containsKey('gear') ||
        sheet.containsKey('lostItems') ||
        sheet.containsKey('inventoryEvents') ||
        sheet.containsKey('spentItems')) {
      // A legacy gear ledger is authoritative. Do not mint replacement kit.
      d['Inventory'] = [];
    } else {
      var i = 0;
      for (final item in d['Inventory']) {
        item['possessorId'] = id;
        item['id'] = '$id:item:${i++}';
        item['confirmed'] = false;
        item['recoverable'] = false;
      }
    }
    final candidate = _fill(sheet, template, reason);
    final out = candidate.after;
    final keys = _locks(out, facts);
    if (keys['faction'] != template['faction'] ||
        out['id'] != id ||
        out['locationId'] != location ||
        atPath(out, 'dossier.Identity.name') != out['name'])
      throw const FormatException('Identity or location changed');
    final paths = atPath(out, 'dossier.Progression.paths');
    if (keys['faction'] == 'JEDI' &&
        paths.toString().toLowerCase().contains('dark side'))
      throw const FormatException('Contradictory Jedi path');
    if (keys['faction'] == 'PREC' &&
        (atPath(out, 'dossier.Relationships') != null ||
            atPath(out, 'dossier.Private preferences') != null))
      throw const FormatException('Construct profile conflict');
    return candidate;
  }

  /// Reconstruct a template for the original slot, never the Gate or roster.
  /// No missing combat state, casualty, missing item list or spent item can
  /// be restored from a spawn template.
  static List<RecordMap> checkRoom(RecordMap g) {
    final changed = <RecordMap>[];
    if (g['status'] == 'cleared') return changed;
    checkGeneratorVersion(g);
    final index = g['currentRoom'] as int;
    final room = g['rooms'][index];
    final slots = room['bindings'] as List,
        residents = room['inhabitants'] as List;
    final proposed = <int, RecordMap>{};
    for (var j = 0; j < residents.length; j++) {
      final current = residents[j] as RecordMap;
      if (atPath(current, 'state.status') != 'active') continue;
      final slot = slots[j];
      final spec = EncounterSpec(
          gateId: g['id'],
          rank: g['rank'],
          family: slot['family'],
          role: slot['role'],
          room: room['room'],
          hazard: room['hazard'],
          counter: room['counter'],
          material: g['material'],
          law: g['classification'],
          boss: g['boss'],
          slot: j,
          roomIndex: index,
          night: g['night'],
          bleeding: g['bleeding'],
          black: g['black']);
      if (slot['id'] != current['id'] ||
          spec.id != current['id'] ||
          !sites[g['locationId']]!.foes.contains(spec.family))
        throw const FormatException('Invalid Gate slot');
      final template = spec.spawn(sites[g['locationId']]!.name)
        ..remove('state');
      template['dossier']['Inventory'] = [];
      if (spec.guardian)
        template['dossier']['Encounter']['traits'] = [
          ...g['traits'],
          ...template['dossier']['Encounter']['traits']
        ];
      for (final key in [
        'gateId',
        'dossier.Encounter.family',
        'dossier.Encounter.role',
        'dossier.Encounter.rank',
        'dossier.Encounter.room',
        'dossier.Encounter.type'
      ]) {
        if (!blank(atPath(current, key)) &&
            atPath(template, key) != atPath(current, key))
          throw FormatException('Gate context conflict — $key');
      }
      final recorded = atPath(current, 'dossier.Progression');
      if (recorded is Map) {
        final original = atPath(template, 'dossier.Progression');
        if (recordedBuild(recorded)
            .entries
            .any((e) => original is! Map || original[e.key] != e.value)) {
          throw const FormatException(
              'Gate build conflicts with original slot. Review before repair.');
        }
      }
      final r =
          _fill(current, template, 'Restore missing original Gate fields');
      if (r.added.isNotEmpty) {
        proposed[j] = r.after;
        changed.add({'id': r.id, 'added': r.added});
      }
    }
    // Publish only after every active binding passes, including the last.
    proposed.forEach((slot, value) => residents[slot] = value);
    return changed;
  }

  static SheetRepair _fill(RecordMap sheet, RecordMap template, String reason) {
    final output = jsonDecode(jsonEncode(sheet)) as RecordMap;
    final protected = Set<String>.from(sheet['protectedPaths'] ?? []);
    final added = <String>[];
    void visit(Map target, Map source, String prefix) {
      for (final key in source.keys) {
        final path = '$prefix$key', v = source[key];
        if (protected.contains(path)) continue;
        if (v is Map) {
          if (blank(target[key])) target[key] = <String, dynamic>{};
          if (target[key] is! Map)
            throw FormatException('Wrong record shape — $path');
          visit(target[key], v, '$path.');
        } else if (!target.containsKey(key) ||
            blank(target[key]) && v != null) {
          target[key] = v;
          added.add(path);
        } else if (v is List && target[key] is! List) {
          throw FormatException('Wrong list shape — $path');
        }
      }
    }

    visit(output, template, '');
    return SheetRepair._(sheet, output, added, reason);
  }
}
