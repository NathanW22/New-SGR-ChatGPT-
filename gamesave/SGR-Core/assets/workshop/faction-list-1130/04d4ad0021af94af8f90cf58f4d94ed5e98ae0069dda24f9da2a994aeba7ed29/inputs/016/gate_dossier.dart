import 'gate.dart';

/// Private reference view over one saved Gate. No rolls or writes.
/// Select one inhabitant by stable ID to inspect its complete record.
RecordMap gateDossier(RecordMap g, {String? subject}) {
  final rooms = g['rooms'] as List;
  final people = <RecordMap>[
    for (final r in rooms) ...List<RecordMap>.from(r['inhabitants'])
  ];
  final boss = people.singleWhere((p) => p['id'] == g['bossId']);
  final n = subject == null
      ? people.first
      : people.singleWhere((p) => p['id'] == subject);
  final d = n['dossier'], e = d['Encounter'], b = boss['dossier'];
  final items = [
    for (final p in people)
      for (final item in p['dossier']['Inventory']) item
  ];
  final families = {
    for (final p in people) p['dossier']['Encounter']['family'] as String
  };
  final unique = people.map((p) => p['id']).toSet().length == people.length;
  final site = sites[g['locationId']]!;
  return {
    'Gate overview': {
      for (final k in [
        'id',
        'locationId',
        'rank',
        'classification',
        'day',
        'hour',
        'status'
      ])
        k: g[k]
    },
    'Origin & history':
        g['reason'] ?? 'Survey logged on day ${g['day']} at ${site.name}.',
    'Entrance & access': {
      'site': site.name,
      'reserved': g['reserved'],
      'black': g['black']
    },
    'Environment': {
      'theme': g['theme'],
      'air': g['air'],
      'night': g['night'],
      'bleeding': g['bleeding']
    },
    'Internal laws': {
      'law': g['law'],
      if (g.containsKey('clock')) 'clock': g['clock'],
      if (g.containsKey('links')) 'links': g['links']
    },
    'Room layout': [
      for (final r in rooms)
        {
          for (final k in ['room', 'hazard', 'tell', 'counter', 'elite'])
            k: r[k]
        }
    ],
    'Inhabitants & ecology': {
      for (final f in families) f: familyBodies[f]!.label
    },
    'Enemy population': [
      for (final p in people)
        {
          'id': p['id'],
          'role': p['dossier']['Encounter']['role'],
          'room': p['dossier']['Encounter']['room'],
          'status': p['state']['status']
        }
    ],
    'Individual enemy': {
      'id': n['id'],
      'identity': d['Identity'],
      'progression': d['Progression'],
      'threatLevel': e['level']
    },
    'Enemy attributes': n['attributes'],
    'Enemy anatomy & condition': {
      'anatomy': e['anatomy'],
      'appearance': d['Appearance'],
      'state': n['state']
    },
    'Enemy abilities': e['abilities'],
    'Enemy traits': e['traits'],
    'Enemy combat behavior': {'tactic': e['tactic'], 'tell': e['tell']},
    'Enemy psychology': d['Psychology'],
    'Enemy awareness & senses': e['sense'],
    'Enemy resistances & weaknesses': {
      'resists': e['resistance'],
      'counter': e['weakness']
    },
    'Enemy social structure': {
      'role': e['role'],
      'command': e['command'],
      'faction': n['faction']
    },
    'Enemy history & evolution': d['History'],
    'Enemy inventory': d['Inventory'],
    'Boss dossier': {
      'id': boss['id'],
      'identity': b['Identity'],
      'state': boss['state'],
      'phaseTwo': b['Encounter']['phaseTwo']
    },
    'Boss attributes': boss['attributes'],
    'Boss abilities': b['Encounter']['abilities'],
    'Boss traits': b['Encounter']['traits'],
    'Boss inventory': b['Inventory'],
    'Encounter synergy': {
      'eliteFamily': b['Encounter']['family'],
      'formation': [
        for (final p in rooms.first['inhabitants'])
          p['dossier']['Encounter']['tactic']
      ]
    },
    'Faction involvement': {
      'localInterests': g['factions'],
      'confirmedParticipants': [
        for (final f in people.map((p) => p['faction']).toSet())
          if (f != 'NONE') f
      ]
    },
    'Resources & economy': {
      'material': g['material'],
      'potentialYield': g['yield']
    },
    'Secrets': {
      'unrevealedAtEntrance': g['relic'],
      'guardianTell': b['Encounter']['tell']
    },
    'Rewards & loot': {'dispatchXP': g['xp'], 'relic': g['relic']},
    'Recoverable materials': [
      for (final i in items)
        if (i['recoverable'] == true)
          {'source': i['possessorId'], 'item': i['id'], 'name': i['name']}
    ],
    'Threat assessment': {
      'pressure': e['pressure'],
      'rank': g['rank'],
      'terrainCounter': e['terrainCounter']
    },
    'Persistence & evolution': {
      'currentRoom': g['currentRoom'],
      'status': g['status'],
      if (g['nemesis'] != null) 'nemesis': g['nemesis']
    },
    'Legacy & consequences': {
      'result': g['lastResult'] ?? 'Unresolved',
      'transferred': [
        for (final i in items)
          if (i['storage'] == 'Recovered') i['id']
      ]
    },
    'Validation': {
      'uniqueInhabitants': unique,
      'uniqueItems': items.map((i) => i['id']).toSet().length == items.length,
      'localFamilies': families.every(site.foes.contains),
      'oneGuardian': people
              .where((p) => p['dossier']['Encounter']['role'] == 'Guardian')
              .length ==
          1
    }
  };
}
