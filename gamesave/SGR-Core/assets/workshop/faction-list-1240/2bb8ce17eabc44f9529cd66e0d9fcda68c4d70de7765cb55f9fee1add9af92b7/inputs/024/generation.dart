import 'generator_contract.dart';
import 'gear_tables.dart';
import 'story_focus.dart';
import 'class_options.dart';
import 'dart:convert';
import 'gate.dart';
import 'repair.dart';
import 'sandbox_context.dart';
import 'narrative_context.dart';
import '../narrator.dart';

/// The public view is built by allowlist. Never serialize a dossier to a provider.
RecordMap publicNpc(RecordMap n) {
  final d = n['dossier'] ?? {}, a = d['Appearance'] ?? {}, e = d['Encounter'];
  return {
    'id': n['id'],
    'name': n['name'] ?? d['Identity']?['name'],
    if (e == null) ...{
      'locationId': n['locationId'],
      'species': d['Identity']?['species'],
      'occupation': d['Progression']?['class'],
      'demeanor': d['Psychology']?['publicDisposition'],
      'voice': a['voice'],
      if (a['expression'] != null) 'expression': a['expression'],
      if (a['physique'] != null)
        'visibleTraits': {
          for (final k in [
            'physique',
            'hair',
            'eyes',
            'face',
            'complexion',
            'distinguishing'
          ])
            if (a[k] != null) k: a[k]
        },
      'dress': a['presentation'] ?? a['form'],
      'sceneReason': n['sceneReason']
    } else ...{
      'role': e['role'],
      'family': e['family'],
      'form': e['type'],
      'tell': e['tell'],
      'phase': n['state']['phase'],
      'visibleGear': [
        for (final i in d['Inventory'])
          if (i['storage'] == 'Equipped') i['name']
      ]
    }
  };
}

RecordMap residentView(RecordMap n, String locationName) {
  final view = publicNpc(n);
  try {
    final audit = SheetRepair.propose(n,
        location: n['locationId'],
        locationName: locationName,
        reason: 'Review the standing local record');
    if (audit.added.isNotEmpty) view['needsCompletion'] = true;
  } on FormatException {
    view['reviewRequired'] = true;
  }
  return view;
}

RecordMap publicGate(RecordMap g) {
  final inside = g['status'] == 'inside';
  final room = inside ? g['rooms'][g['currentRoom']] : null;
  return {
    for (final k in [
      'id',
      'locationId',
      'rank',
      'classification',
      'night',
      'bleeding',
      'theme',
      'air',
      'status',
      'lastResult',
      'clock'
    ])
      if (g.containsKey(k)) k: g[k],
    if (inside) ...{
      'room': room['room'],
      'tell': room['tell'],
      'visible': [
        for (final n in room['inhabitants'])
          if (n['state']['status'] == 'active') publicNpc(n)
      ]
    }
  };
}

/// Only fill descriptive gaps. Player-authored history, stats and powers win.
RecordMap completePlayer(RecordMap p, String seed) {
  if (p['age'] is! int ||
      p['age'] < 21 ||
      p['age'] > 120 ||
      p.containsKey('backgroundDetails')) return p;
  final match = catalog.values.any(
      (r) => (r['classes'] as List).contains(p['class']) && r['id'] != 'PREC');
  final archetype =
      classNames.entries.where((e) => e.value == p['class']).firstOrNull?.key;
  final paths = p['paths'];
  String? path(int index) => paths is List && paths.length > index
      ? pathNames.entries.where((e) => e.value == paths[index]).firstOrNull?.key
      : null;
  final n = NpcCompiler.generate('pc:$seed',
      location: 'Pending opening',
      reason: 'Character creation',
      locks: {
        'name': p['name'],
        'age': p['age'],
        if (match) 'class': p['class'],
        if (archetype != null) 'classId': archetype,
        if (path(0) != null) 'pathId': path(0),
        if (path(1) != null && path(1) != path(0)) 'secondaryPathId': path(1)
      });
  final d = n['dossier'];
  return {
    ...p,
    'backgroundDetails': {
      if (archetype != null) 'classId': archetype,
      if (path(0) != null) 'pathId': path(0),
      if (path(1) != null) 'secondaryPathId': path(1),
      if ((p['backstory'] ?? '').toString().trim().isEmpty)
        'formativeEvent': d['History']['formativeEvent'],
      'voice': d['Appearance']['voice'],
      'movement': d['Appearance']['movement'],
      'humor': d['Psychology']['humor']
    }
  };
}

const requestPolicy = '''
You may request engine generation instead of returning a scene on the first call.
Use existing IDs in npcDirectory, localNpcs and localGates first. Do not create replacements for canon characters or any Gate inhabitants.
Before reusing a local NPC, check needsCompletion. If true or a real gap appears, use npcRepairs, never npcRequests for that person. A hidden field in a public view is not evidence of a gap.
Example {"locationId":"LOC005","npcRepairs":[{"id":"copy exact local id","reason":"Restore the witness profile before questioning","facts":{}}]}
The engine locks established fields and rolls only missing values from the original seed. Supply optional facts only for omissions supported by an exact quote in committed prose naming that character. Include that quote as evidence. Never use guesses, rumors or player plans as facts. Review the resulting repairCandidates against the current scene, timeline, personal history, location, relationships, injuries, affiliation, occupation and possessions. In the final scene include approvedRepairs as a list of IDs you verified. Omit conflicted IDs and do not use unapproved additions. Leave reviewRequired records unchanged.
A supplied NPC backstory realizes the private age-scaled Known contacts field. Mention established residents only for actual relationships. Never disclose a contact web to the player without earned evidence.
For a new consequential local, witness or recruit, request a concrete public scene reason and lock only established details.
For a newly encountered breach with no active local Gate, request a Gate. The engine makes its entire population. Never supply a population, rewards, stats, seed, time, player level or guardian.
Return one JSON object with locationId and optional npcRequests (1–4) and/or gateRequest. Example
{"locationId":"LOC005","npcRequests":[{"reason":"Mapping the new breach","locks":{"faction":"RUNR","class":"Gate Engineer"}}],"gateRequest":{"reason":"A breach interrupts the survey","locks":{"rank":"S","size":"Large","entityType":"Force-altered entity"}}}
Use class for the established occupation and classId for a compatible archetype. Use pathId and secondaryPathId for distinct paths. Leave unlocked specialties to the engine. Use only compatible locks from generatorOptions. Omit unspecified locks. No prose in a request. On receiving compiled results write the final six-choice scene. At an open Gate describe only the threshold. Inside a Gate use only the visible room. Treat lastResult as binding. The player uses Gate controls for entry and resolution. Never grant loot or invent injuries, travel or victories. If no generation is needed return the normal scene directly.
''';

RecordMap options(String? location) => {
      'classes': classNames,
      'paths': pathNames,
      'npcLocks': NpcCompiler.lockNames
          .difference({'primary', 'exclusive', ...portraitKeys}).toList(),
      'factions': {for (final e in catalog.entries) e.key: e.value['classes']},
      'stages': stages,
      'species': species,
      'gateLocks': ['rank', 'size', 'classification', 'entityType', 'bleeding'],
      'ranks': ranksOfPower,
      'sizes': ['Small', 'Medium', 'Large'],
      'classifications': gateLaws.keys.toList(),
      'sites': {
        for (final e in sites.entries)
          if (location == null || location == e.key)
            e.key:
                e.value.foes.map((f) => familyBodies[f]!.label).toSet().toList()
      }
    };

class GenerationBatch {
  final List<RecordMap> npcs;
  final RecordMap? gate;
  final List<SheetRepair> repairs;
  const GenerationBatch(
      {this.npcs = const [], this.gate, this.repairs = const []});
  RecordMap get publicView => {
        'newNpcs': npcs.map(publicNpc).toList(),
        if (repairs.isNotEmpty)
          'repairCandidates': [
            for (final r in repairs)
              {
                ...publicNpc(r.after),
                'age': r.after['dossier']['Identity']['age'],
                'homeland': r.after['dossier']['Identity']['homeland'],
                'affiliation': r.after['dossier']['Faction']
                    ['publicAllegiance'],
                'stage': r.after['dossier']['Faction']['stage'],
                'formativeEvent': r.after['dossier']['History']
                    ['formativeEvent']
              }
          ],
        if (gate != null) 'newGate': publicGate(gate!)
      };
  static GenerationBatch compile(RecordMap request,
      {required String location,
      required String locationName,
      required int day,
      required int hour,
      required int turn,
      required Iterable<String> knownNames,
      bool allowPortraitLocks = false,
      required bool hasGate,
      List<RecordMap> residents = const [],
      List<String> history = const []}) {
    checkGeneratorVersion(request);
    final versioned = request.containsKey('generatorVersion');
    if (request['locationId'] != location ||
        request.keys.any((k) => !{
              'locationId',
              'generatorVersion',
              'npcRequests',
              'gateRequest',
              'npcRepairs'
            }.contains(k)))
      throw const FormatException('Invalid generation envelope');
    final list = request['npcRequests'] ?? [];
    final repairRequests = request['npcRepairs'] ?? [];
    if (repairRequests is! List ||
        repairRequests.length > 4 ||
        list is! List ||
        list.length > 4 ||
        list.isEmpty &&
            repairRequests.isEmpty &&
            request['gateRequest'] == null)
      throw const FormatException('Expected 1–4 NPCs or a Gate');
    final repairs = <SheetRepair>[];
    final seen = <String>{};
    for (final row in repairRequests) {
      if (row is! Map ||
          row['id'] is! String ||
          !seen.add(row['id']) ||
          row['reason'] is! String ||
          (row['facts'] ?? {}) is! Map ||
          row.keys
              .any((k) => !['id', 'reason', 'facts', 'evidence'].contains(k)))
        throw const FormatException('Malformed repair');
      final sheet = residents
          .where((n) => n['id'] == row['id'] && n['locationId'] == location)
          .firstOrNull;
      if (sheet == null) throw const FormatException('Unknown local NPC');
      final facts = RecordMap.from(row['facts'] ?? {});
      if (facts.isNotEmpty) {
        final quote = row['evidence'];
        final name = sheet['name'] ?? atPath(sheet, 'dossier.Identity.name');
        if (quote is! String ||
            quote.length > 500 ||
            name is! String ||
            !quote.contains(name) ||
            !history.any((p) => p.contains(quote)) ||
            facts.entries.any((e) =>
                !['species', 'homeland', 'class', 'age', 'stage', 'sex']
                    .contains(e.key) ||
                !quote.contains(e.value.toString())))
          throw const FormatException('Missing committed evidence for repair');
      }
      final proposal = SheetRepair.propose(sheet,
          location: location,
          locationName: locationName,
          reason: row['reason'],
          facts: facts);
      if (proposal.added.isNotEmpty) repairs.add(proposal);
    }
    final names = knownNames.map((n) => n.trim().toLowerCase()).toSet();
    (String, RecordMap) unpack(dynamic row) {
      if (row is! Map ||
          row.keys.any((k) =>
              k != 'reason' &&
              k != 'locks' &&
              !(k == 'backstory' && list.contains(row) && row[k] is String)) ||
          row['reason'] is! String ||
          row['reason'].trim().isEmpty ||
          row['reason'].length > 320 ||
          (row['locks'] ?? {}) is! Map)
        throw const FormatException('Invalid spawn reason or locks');
      return (
        row['reason'].trim() as String,
        RecordMap.from(row['locks'] ?? {})
      );
    }

    final npcs = <RecordMap>[];
    for (var i = 0; i < list.length; i++) {
      final (reason, supplied) = unpack(list[i]);
      final locks = versioned ? resolveLabels(supplied) : supplied;
      if (locks.containsKey('primary') ||
          locks.containsKey('exclusive') ||
          portraitKeys.any(locks.containsKey) && !allowPortraitLocks)
        throw const FormatException('Private lock');
      final id = 'generated:$day:$turn:$location:$i';
      final n = NpcCompiler.generate(id,
          location: locationName,
          reason: reason,
          locks: locks,
          backstory: list[i]['backstory'],
          registry: [...residents, ...npcs]);
      if (!names.add(n['name'].trim().toLowerCase()))
        throw const FormatException('Existing NPC name. Reuse its ID.');
      n.addAll({'locationId': location, 'sceneReason': reason});
      npcs.add(n);
    }
    RecordMap? gate;
    if (request['gateRequest'] != null) {
      if (hasGate || !sites.containsKey(location))
        throw const FormatException('Use an existing Gate or valid Gate site');
      if (versioned && !GearTables.loaded)
        throw const FormatException(
            'Verified Gate equipment tables required for versioned generation.');
      final (reason, l) = unpack(request['gateRequest']);
      if (l.keys.any((k) =>
          !['rank', 'size', 'classification', 'entityType', 'bleeding']
              .contains(k) ||
          (k == 'bleeding' ? l[k] is! bool : l[k] is! String)))
        throw const FormatException('Unsupported Gate lock');
      final seed = keyOf('play/$day/$turn/$location');
      final roll = Rolls('$seed');
      gate = Gate.generate(
              seed, l['rank'] ?? roll.text('rank', 'E|E|E|D|D|C|C|B|A|S'),
              day: day,
              hour: hour,
              location: location,
              size: l['size'],
              entityType: l['entityType'],
              classification: l['classification'] ??
                  roll.pick('law', gateLaws.keys.toList()),
              bleeding: l['bleeding'] ?? (roll.rand('bleed') < .15))
          .toJson();
      gate['reason'] = reason;
    }
    return GenerationBatch(npcs: npcs, gate: gate, repairs: repairs);
  }
}

/// Factions with a flavour card in this scene: seed residents of the
/// location plus the gate site's local factions. Cover and hidden factions
/// are included only as narrator guidance; cards carry their own
/// secrecy taboos and grant no public knowledge.
List<String> _sceneFactions(RecordMap context, String? location) {
  // Roaming actors omit loc_id. They do not establish a scene at an unknown site.
  if (location == null) return const [];
  final ids = <String>[];
  void add(Object? id) {
    if (id is String && !ids.contains(id)) ids.add(id);
  }

  for (final row in context['npcDirectory'] ?? const []) {
    if (row is Map &&
        (row['loc_id'] == location ||
            (context['currentLocation']?['location_id'] == location &&
                row.containsKey('routine')))) add(row['faction_id']);
  }
  final site = sites[location];
  if (site != null) {
    for (final id in site.locals) {
      add(id);
    }
  }
  return ids;
}

/// One optional request round, then a final scene at exactly the same location.
Future<(Opening, GenerationBatch)> generateScene(
    Narrator narrator,
    RecordMap context,
    Map<String, String> locations,
    Iterable<String> knownNames,
    {List<RecordMap> residents = const [],
    SandboxContext? sandbox}) async {
  final previous = context['previousScene'] as RecordMap?;
  final previousLocation = previous?['locationId'] as String?;
  final history = context['committedHistory'] as List? ?? const [];
  final memories = storyMemories(
      context['playerAction'] is String ? context['playerAction'] : '',
      history);
  final first = <String, dynamic>{
    ...context,
    if (memories.isNotEmpty) 'optionalMemories': memories
  };
  if (sandbox != null) {
    first.addAll(sandbox.select(previousLocation, history));
    first['committedHistory'] = lightweightHistory(history);
    if (previous != null &&
        history.isNotEmpty &&
        history.last['scene']?['locationId'] == previousLocation &&
        history.last['scene']?['prose'] == previous['prose']) {
      first.remove('previousScene');
    }
  }
  final factions = _sceneFactions(first, previousLocation);
  final locks = options(previousLocation);
  if (sandbox != null && previousLocation != null) {
    final keep = {...factions, context['profile']?['faction'], 'NONE'};
    (locks['factions'] as Map).removeWhere((k, v) => !keep.contains(k));
  }
  final raw = await narrator.generate(
      storyDirection +
          narrativePolicy +
          narratorCards(locationId: previousLocation, factionIds: factions) +
          requestPolicy +
          (sandbox == null
              ? ''
              : ' Opening tuples are ID, name, public place and faction. Only local residents may enter. mentionedElsewhere is historical context.'),
      {...first, 'generatorOptions': locks});
  final req = jsonDecode(raw);
  if (req is! RecordMap) throw const FormatException('Scene JSON expected');
  final location = req['locationId'];
  if (!locations.containsKey(location) ||
      (sandbox != null &&
          !sandbox.allowed(previousLocation).containsKey(location)))
    throw const FormatException('Unknown location');
  validateSceneContinuity(location, previous);
  var batch = const GenerationBatch();
  var result = raw;
  if (req.containsKey('npcRepairs') ||
      req.containsKey('npcRequests') ||
      req.containsKey('gateRequest')) {
    batch = GenerationBatch.compile(req,
        location: location,
        locationName: locations[location]!,
        day: context['day'],
        hour: context['approximateShiftHour'],
        turn: context['turn'],
        knownNames: knownNames,
        residents: residents,
        history: [
          if (previous != null) previous['prose'] as String,
          for (final h in context['committedHistory'] ?? [])
            if (h['scene']?['prose'] is String) h['scene']['prose'] as String
        ],
        hasGate: (context['localGates'] as List).any(
            (g) => g['locationId'] == location && g['status'] != 'cleared'));
    final local = sandbox?.select(location, history) ?? context;
    final delta = <String, dynamic>{
      for (final key in ['day', 'turn', 'playerAction', 'localGates'])
        if (context.containsKey(key)) key: context[key],
      'locationId': location,
      if (memories.isNotEmpty) 'optionalMemories': memories,
      if (previous != null)
        'previousSceneStub': {
          'locationId': previousLocation,
          'objective': previous['objective'],
          'proseTail': clipScene(previous['prose'] ?? '', 600, tail: true)
        },
      'localFullNpcs': [
        ...local['npcDirectory'] ?? [],
        ...context['localNpcs'] ?? []
      ],
      ...batch.publicView
    };
    result = await narrator.generate(
        '$storyDirection$narrativePolicy${narratorCards(locationId: location as String, factionIds: _sceneFactions(local, location))}\nReturn the final scene at $location using only compiled public records. Compare repairCandidates to the committed story, location, faction, role, injuries and possessions. Include approvedRepairs with only verified IDs. Do not use rejected additions or reveal unobserved history. No further generation. Respect Gate visibility and lastResult. Never reveal unobserved facts.',
        sandbox == null ? {...context, ...batch.publicView} : delta);
    final finalJson = jsonDecode(result);
    if (finalJson is! Map ||
        finalJson.containsKey('npcRequests') ||
        finalJson.containsKey('gateRequest') ||
        finalJson.containsKey('npcRepairs'))
      throw const FormatException('Nested request');
    final approved = finalJson['approvedRepairs'] ?? [];
    if (approved is! List ||
        approved.any((id) => !batch.repairs.any((r) => r.id == id)))
      throw const FormatException('Invalid repair confirmation');
    batch = GenerationBatch(
        npcs: batch.npcs,
        gate: batch.gate,
        repairs: batch.repairs.where((r) => approved.contains(r.id)).toList());
  }
  final response = jsonDecode(result) as RecordMap;
  final flags = response.remove('flags');
  final scene = Opening.parse(jsonEncode(response), {location}, flags: flags);
  return (scene, batch);
}
