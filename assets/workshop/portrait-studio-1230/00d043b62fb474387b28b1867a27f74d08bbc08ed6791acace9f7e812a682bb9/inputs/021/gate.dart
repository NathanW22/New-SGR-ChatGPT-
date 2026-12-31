import 'sites.dart';
import 'npc_compiler.dart';
export 'npc_compiler.dart';
export 'sites.dart';

// Small reproducible generator with identical integer math in Dart VM and JS.
int keyOf(String key) =>
    key.codeUnits.fold(17, (int a, int b) => (a * 131 + b) % 2147483647);

class Draw {
  int state;
  Draw(String key) : state = 1 + keyOf(key) % 2147483646;
  int next(int limit) {
    state = state * 48271 % 2147483647;
    return state % limit;
  }

  List<T> order<T>(List<T> src) {
    final copy = [...src];
    for (int i = copy.length - 1; i > 0; i--) {
      final j = next(i + 1);
      final t = copy[j];
      copy[j] = copy[i];
      copy[i] = t;
    }
    return copy;
  }
}

const ranks = ['E', 'D', 'C', 'B', 'A', 'S'];

/// Guardian trait pool; Gate.generate draws three per guardian.
const guardianTraits = [
  'Adaptive predator',
  'Domain sovereign',
  'Perfected instinct',
  'Soulbound guardian',
  'Ancient mastery',
  'Threshold keeper',
  'Wound listener',
  'Patient ambusher',
  'Oath-bound warden',
  'Memory thief',
  'Signal hunter',
  'Territory incarnate',
];

/// Relic form pool; appended to the site relic name at generation.
const relicForms = [
  'focus',
  'bracer',
  'talisman',
  'hilt core',
  'circlet',
  'signet',
  'lattice',
  'mantle clasp',
  'vial',
  'keystone',
];

class Chamber {
  final String place;
  final Hazard hazard;
  final List<String> enemies;
  final bool elite;
  final List<RecordMap> inhabitants;
  Chamber(this.place, this.hazard, this.enemies, this.elite, this.inhabitants);
  int get pressure => inhabitants
      .map((e) => e['dossier']['Encounter']['pressure'] as int)
      .reduce((a, b) => a > b ? a : b);
  void resolve({bool phaseTwo = false}) {
    for (final npc in inhabitants) {
      final state = npc['state'];
      if (state['status'] != 'active')
        throw StateError('Room already resolved');
      if (phaseTwo) {
        if (state['phase'] != 1)
          throw StateError('Second phase already active');
        state['phase'] = 2;
        state['hp'] = state['maxHp'] ~/ 2;
      } else {
        state['status'] = 'defeated';
        state['hp'] = 0;
      }
    }
  }

  RecordMap toJson() => {
        'room': place,
        'hazard': hazard.name,
        'tell': hazard.tell,
        'counter': hazard.counter,
        'elite': elite,
        'bindings': [
          for (final n in inhabitants)
            {
              'id': n['id'],
              'family': n['dossier']['Encounter']['family'],
              'role': n['dossier']['Encounter']['role']
            }
        ],
        'inhabitants': inhabitants,
      };
}

class Gate {
  final int seed, day, hour;
  final String location, rank;
  final bool bleeding, black;
  final List<Chamber> layout;
  final List<String> traits, abilities;
  final String boss, relic, id, classification;
  RecordMap get guardian => layout.last.inhabitants.single;
  Iterable<RecordMap> get inhabitants => layout.expand((r) => r.inhabitants);
  RecordMap toJson() => {
        'schema': 1,
        'id': id,
        'seed': seed,
        'locationId': location,
        'rank': rank,
        'day': day,
        'hour': hour,
        'night': night,
        'bleeding': bleeding,
        'black': black,
        'classification': classification,
        'law': gateLaws[classification],
        'theme': site.theme,
        'air': site.air,
        'factions': site.locals,
        'bossId': guardian['id'],
        'boss': boss,
        'traits': traits,
        'abilities': abilities,
        'xp': xp,
        'yield': yieldCount,
        'material': site.material,
        'relic': relic,
        'reserved': reserved,
        'rooms': layout.map((r) => r.toJson()).toList(),
        'currentRoom': 0,
        'status': 'open',
        if (classification == 'Chronos')
          'clock': {'elapsed': 0, 'limit': layout.length * 2},
        if (classification == 'Nemesis')
          'nemesis': {
            'hunterId': guardian['id'],
            'targetId': null,
            'meetings': 0
          },
        if (classification == 'Nexus')
          'links': [
            for (final r in layout.take(layout.length - 1))
              [r.place, layout.last.place],
          ],
      };

  Gate._(
    this.seed,
    this.rank,
    this.location,
    this.day,
    this.hour,
    this.bleeding,
    this.black,
    this.layout,
    this.traits,
    this.abilities,
    this.boss,
    this.relic,
    this.id,
    this.classification,
  );
  Site get site => sites[location]!;
  int get tier => ranksOfPower.indexOf(rank);
  bool get night => hour < 6 || hour >= 18;
  int get xp =>
      [300, 800, 1600, 3500, 7500, 15000, 30000][tier] *
      (night ? 2 : 1) *
      (bleeding ? 3 : 2) ~/
      2;
  int get yieldCount => (tier + 1) * (night ? 2 : 1);
  bool get reserved =>
      location == loc(3) && night && day == 100 && black && bleeding;
  List<String> get rooms => [
        ...layout.take(layout.length - 1).map((r) => r.place),
        'Boss chamber',
      ];
  factory Gate.generate(
    int seed,
    String rank, {
    String location = 'LOC002',
    int day = 1,
    int hour = 9,
    bool bleeding = false,
    bool black = false,
    String classification = 'Standard',
    String? size,
    String? entityType,
  }) {
    if (!ranksOfPower.contains(rank) ||
        !gateLaws.containsKey(classification) ||
        (size != null && !['Small', 'Medium', 'Large'].contains(size)) ||
        !sites.containsKey(location) ||
        day < 1 ||
        hour < 0 ||
        hour >= 24 ||
        black && rank != 'S') throw ArgumentError('Invalid gate parameters');
    final site = sites[location]!, tier = ranksOfPower.indexOf(rank);
    final key =
        'gate:$location:$seed:$day:$hour:$rank:$bleeding:$black:$classification:${size ?? "auto"}:${entityType ?? "auto"}';
    final id = 'gate:$location:$seed:${keyOf(key)}';
    final eligible = site.foes
        .where(
          (f) => entityType == null || familyBodies[f]!.label == entityType,
        )
        .toList();
    if (eligible.isEmpty)
      throw const FormatException('Entity type conflicts with location');
    final r = Draw('$location/$seed/$day/$hour/$rank/$bleeding/$black');
    final stages = r.order(site.rooms),
        naturalCount = 4 + r.next(3),
        tricks = r.order(site.hazards);
    final count = switch (size) {
      'Small' => 4,
      'Medium' => 5,
      'Large' => 6,
      _ => naturalCount,
    };
    final night = hour < 6 || hour >= 18;
    final rooms = <Chamber>[];
    final boss = '${site.boss} of the ${stages[count - 1]}';
    final pack = r.order(eligible);
    // At higher ranks the guardian comes from the strongest local affinity.
    final preferred = pack
        .where(
          (f) => tier >= 4
              ? [
                  Body.spirit,
                  Body.anomaly,
                  Body.altered,
                  Body.hybrid,
                ].contains(familyBodies[f])
              : tier >= 2
                  ? [
                      Body.machine,
                      Body.fighter,
                      Body.hybrid,
                    ].contains(familyBodies[f])
                  : [Body.fighter, Body.beast].contains(familyBodies[f]),
        )
        .toList();
    final champion = preferred.isEmpty ? pack.last : preferred.last;
    for (int i = 0; i < count; i++) {
      final elite = i == count - 2;
      final jobs = [
        'Anchor',
        'Hunter',
        'Control',
        if (elite) 'Elite',
        for (int j = 0;
            j < tier ~/ 2 + (night ? 1 : 0) + (bleeding ? 1 : 0);
            j++)
          j.isEven ? 'Hunter' : 'Anchor',
      ];
      final last = i == count - 1, hazard = tricks[i % tricks.length];
      final roster = <RecordMap>[], labels = <String>[];
      for (var j = 0; j < (last ? 1 : jobs.length); j++) {
        final role = last ? 'Guardian' : jobs[j];
        final family = last || role == 'Elite'
            ? champion
            : pack[(i + j + tier) % pack.length];
        final spec = EncounterSpec(
          gateId: id,
          rank: rank,
          family: family,
          role: role,
          room: stages[i],
          hazard: hazard.name,
          counter: hazard.counter,
          material: site.material,
          law: classification,
          boss: boss,
          slot: j,
          roomIndex: i,
          night: night,
          bleeding: bleeding,
          black: black,
        );
        roster.add(spec.spawn(site.name));
        labels.add('${last ? boss : role} · $family');
      }
      rooms.add(Chamber(stages[i], hazard, labels, elite, roster));
    }
    final traits = r.order(guardianTraits).take(3).toList();
    final guardian = rooms.last.inhabitants.single['dossier']['Encounter'];
    guardian['traits'] = [...traits, ...guardian['traits']];
    final abilities = List<String>.from(guardian['abilities']);
    final form = relicForms[r.next(relicForms.length)];
    return Gate._(
      seed,
      rank,
      location,
      day,
      hour,
      bleeding,
      black,
      rooms,
      traits,
      abilities,
      boss,
      '${site.relic} · $rank Sith $form',
      id,
      classification,
    );
  }
}
