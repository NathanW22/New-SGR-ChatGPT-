part of 'npc_compiler.dart';

/// Explicit bindings prevent a translated display name from changing physiology.
enum Body {
  fighter(
    'Sentient combatant',
    'vital organs',
    'line of sight',
    'suppression',
    'break formation',
    'Field harness',
    'Flanking fire',
    'a weapon rises to the shoulder',
  ),
  beast(
    'Biological creature',
    'sinew and bone',
    'scent',
    'impact',
    'mask your scent',
    'Scent gland',
    'Raking charge',
    'its forelimbs dig in',
  ),
  machine(
    'Mechanical construct',
    'actuators and power bus',
    'thermal scan',
    'toxins',
    'jam the sensor',
    'Servo core',
    'Tracking pulse',
    'an amber lens opens',
  ),
  altered(
    'Force-altered entity',
    'resonant tissue',
    'Force disturbance',
    'fear',
    'break resonance',
    'Resonant filament',
    'Binding wave',
    'dust lifts in a ring',
  ),
  spirit(
    'Spiritual entity',
    'tethered echo',
    'memory',
    'physical restraint',
    'isolate the tether',
    'Memory anchor',
    'Borrowed voice',
    'the same whisper repeats',
  ),
  hybrid(
    'Hybrid entity',
    'grafted shell',
    'vibration',
    'abrasion',
    'separate the graft',
    'Graft lattice',
    'Split reflex',
    'the graft twitches twice',
  ),
  anomaly(
    'Anomalous entity',
    'unstable field',
    'pressure change',
    'projectiles',
    'leave the distortion',
    'Condensed residue',
    'Fold space',
    'straight edges bend',
  );

  final String label, anatomy, sense, resistance, counter, part, power, tell;
  const Body(
    this.label,
    this.anatomy,
    this.sense,
    this.resistance,
    this.counter,
    this.part,
    this.power,
    this.tell,
  );
}

const familyBodies = <String, Body>{
  'urban shadows': Body.spirit,
  'corrupted Senate guards': Body.fighter,
  'droid swarms': Body.machine,
  'undercity predators': Body.beast,
  'corrupted Tusken warbands': Body.fighter,
  'sand-warped scavengers': Body.fighter,
  'dune predators': Body.beast,
  'moisture-farm wraiths': Body.spirit,
  'sarlacc-touched beasts': Body.hybrid,
  'heat-haze stalkers': Body.anomaly,
  'lava golems': Body.altered,
  'ancient Sith spirits': Body.spirit,
  'Precursor fire entities': Body.anomaly,
  'kyber-twisted Jedi': Body.fighter,
  'crystal wraiths': Body.spirit,
  'frozen void beasts': Body.beast,
  'Nightsister spirits': Body.spirit,
  'rancor void-beasts': Body.beast,
  'magick-twisted sentries': Body.altered,
  'beskar-clad death warriors': Body.fighter,
  'ancient Mandalorian ghosts': Body.spirit,
  'criminal void shades': Body.spirit,
  'Hutt-spawned monsters': Body.beast,
  'black-market experiments': Body.hybrid,
  'fungal horrors': Body.hybrid,
  'hallucinogenic spore entities': Body.anomaly,
  'jungle predators': Body.beast,
  'escaped void prisoners': Body.fighter,
  'corrupted Aegis guards': Body.fighter,
  'Hutt-corrupted beasts': Body.altered,
  'slug-like Force anomalies': Body.anomaly,
  'ancient Jedi specters': Body.spirit,
  'sea void creatures': Body.beast,
  'Rakata wraiths': Body.spirit,
  'Infinite Empire remnants': Body.machine,
  'Celestial constructs': Body.machine,
  'gravitational anomalies': Body.anomaly,
  'clone-void hybrids': Body.hybrid,
  'storm-wraith troopers': Body.spirit,
  'Gungan void amphibians': Body.altered,
  'corrupted royal spirits': Body.spirit,
  'Geonosian swarm-voids': Body.hybrid,
  'droid-possessed horrors': Body.hybrid,
  'Massassi temple spirits': Body.spirit,
  'jungle void predators': Body.beast,
  'ice wraiths': Body.spirit,
  'mutated tauntaun beasts': Body.beast,
  'Ewok shadow spirits': Body.spirit,
  'forest void predators': Body.beast,
  'Wookiee rage-voids': Body.altered,
  'tree-spirit horrors': Body.spirit,
  'crystal ghost nobles': Body.spirit,
  'destroyed-world shades': Body.spirit,
  'scavenger void ghouls': Body.altered,
  'wreckage-possessed machines': Body.machine,
  'pure Force anomalies': Body.anomaly,
  'rift-born abominations': Body.hybrid,
  'war-torn void riflemen': Body.fighter,
  'war-torn void scouts': Body.fighter,
};

const ranksOfPower = ['E', 'D', 'C', 'B', 'A', 'S', 'EX'];
const gateLaws = {
  'Standard': 'Guard the approach',
  'Sealed': 'Bind the exit',
  'Chronos': 'Repeat the last pulse',
  'Nexus': 'Relay through linked rooms',
  'Sovereign': 'Obey the guardian’s call',
  'Contested': 'Intercept rival crews',
  'Corrupted': 'Feed on the breach',
  'Legacy': 'Preserve the old oath',
  'Nemesis': 'Track the marked rival',
  'Unclassified': 'Mirror the first intrusion',
  'Verdant': 'Root the intruders in place',
  'Gravitic': 'Bend every fall toward the heart',
  'Veiled': 'Hide the true chamber',
  'Judged': 'Weigh every oath spoken inside',
  'Fractured': 'Split the domain against itself',
  'Pilgrim': 'Demand the long way round',
  'Echoing': 'Answer every strike in kind',
  'Static': 'Hold every signal in place',
};
const tactics = {
  'Anchor': ('VIT', 'Block the safest lane', 'Brace', 'Riot shield'),
  'Hunter': ('AGI', 'Cut off the retreat', 'Pursuit', 'Scout carbine'),
  'Control': (
    'SEN',
    'Drive intruders into the hazard',
    'Displacement',
    'Snare projector',
  ),
  'Elite': ('STR', 'Punish an isolated target', 'Counterstrike', 'Shock pike'),
  'Guardian': (
    'STM',
    'Defend the relic, then seal the exit',
    'Domain surge',
    'Command gauntlet',
  ),
};

class EncounterSpec {
  final String gateId,
      rank,
      family,
      role,
      room,
      hazard,
      counter,
      material,
      law,
      boss;
  final int slot, roomIndex;
  final bool night, bleeding, black;
  const EncounterSpec({
    required this.gateId,
    required this.rank,
    required this.family,
    required this.role,
    required this.room,
    required this.hazard,
    required this.counter,
    required this.material,
    required this.law,
    required this.boss,
    required this.slot,
    required this.roomIndex,
    required this.night,
    required this.bleeding,
    required this.black,
  });
  Body get body => familyBodies[family]!;
  bool get sentient => body == Body.fighter;
  bool get guardian => role == 'Guardian';
  int get tier => ranksOfPower.indexOf(rank);
  String get id => '$gateId:r$roomIndex:s$slot';
  String get reason => '${tactics[role]!.$2} at $room. ${gateLaws[law]}.';

  RecordMap spawn(String location) {
    final (faction, job) = switch (family) {
      'corrupted Senate guards' => ('REPU', 'Military Officer'),
      'kyber-twisted Jedi' => ('JEDI', 'Sentinel'),
      'corrupted Aegis guards' => ('AEGI', 'Containment Specialist'),
      'beskar-clad death warriors' => ('MAND', 'Clan Warrior'),
      'war-torn void riflemen' => ('REDR', 'Security Officer'),
      'war-torn void scouts' => ('HUNT', 'Tracker'),
      'sand-warped scavengers' => ('HUNT', 'Salvager'),
      'corrupted Tusken warbands' => ('NONE', 'Desert Raider'),
      'escaped void prisoners' => ('NONE', 'Fugitive'),
      _ => ('NONE', 'Investigator'),
    };
    return NpcCompiler.generate(
      id,
      location: location,
      reason: reason,
      encounter: this,
      locks: sentient
          ? {
              'faction': faction,
              'class': job,
              'homeland': location,
              if (faction != 'NONE')
                'stage': guardian
                    ? 'Leadership'
                    : tier > 2
                        ? 'Veteran'
                        : 'Full member',
              if (family == 'corrupted Tusken warbands') 'species': 'Tusken',
              if (guardian) 'name': boss,
            }
          : {},
    );
  }

  RecordMap entity(String seed, Rolls roll, String location, String reason) {
    final mark = roll.text('epithet',
        'Ash|Glass|Thorn|Dust|Flint|Ember|Veil|Iron|Frost|Scar|Echo|Hollow');
    final title = roll.text(
        'title',
        switch (body) {
          Body.machine => 'Relay|Sentry|Unit|Sentinel',
          Body.beast => 'Maw|Claw|Fang|Stalker',
          Body.spirit => 'Whisper|Shade|Memory|Choir',
          Body.hybrid => 'Graft|Splice|Husk|Shell',
          Body.altered => 'Warden|Thorn|Binder|Weaver',
          _ => 'Fracture|Loop|Rift|Wake'
        });
    final name = guardian ? boss : '$mark $title · ${slot + 1}';
    final d = <String, dynamic>{
      'Identity': {
        'name': name,
        'species': family,
        'homeland': location,
        'residence': room,
      },
      'Progression': {
        'class': role,
        'paths': [body.label, law],
        'level': 1,
      },
      'Appearance': {
        'form': body.anatomy,
        'distinguishing': roll.text(
          'mark',
          'Pale striations|A spiral brand|A fractured outline|Scorched edges',
        ),
      },
      'Psychology': {
        'instinct': roll.text(
          'drive',
          'Protect the nest|Hold territory|Shadow the strongest|Isolate stragglers',
        ),
        'traits': [
          roll.text('temper', 'Patient|Volatile|Watchful|Relentless'),
          body.sense,
        ],
      },
      'History': {
        'location': location,
        'reason': reason,
        'origin': '$family drawn to $room by $hazard.',
        'boundTo': gateId,
      },
    };
    final npc = <String, dynamic>{
      'id': seed,
      'seed': seed,
      'name': name,
      'faction': 'NONE',
      'dossier': d,
      'attributes': {
        for (final k in ['VIT', 'STR', 'AGI', 'SEN', 'STM', 'INT'])
          k: roll.num(k, 7, 19),
        'FRC': [Body.altered, Body.spirit, Body.anomaly].contains(body)
            ? roll.num('FRC', 12, 28)
            : 0,
        'CRP': 0,
      },
    };
    modify(npc, roll);
    d['Inventory'] = <RecordMap>[];
    equip(npc, roll);
    return npc;
  }

  void modify(RecordMap npc, Rolls roll) {
    final tactic = tactics[role]!, d = npc['dossier'] as RecordMap;
    final base = npc['attributes'] as Map<String, int>;
    final bonus = guardian
        ? 8
        : role == 'Elite'
            ? 4
            : 0;
    final boost = tier * 3 + bonus + (black ? 5 : 0);
    final stats = {...base};
    for (final key in ['STR', 'AGI', 'VIT', 'SEN', 'STM', 'INT']) {
      stats[key] = base[key]! +
          boost +
          (key == tactic.$1 ? 5 : 0) +
          (night && key == 'SEN' ? 4 : 0) +
          (bleeding && key == 'STR' ? 3 : 0);
    }
    if (base['FRC']! >= 12) stats['FRC'] = base['FRC']! + boost;
    final level = 1 + tier * 6 + bonus + roll.num('threat', 0, 3);
    final hp = stats['VIT']! * 2 + level * 10;
    if (!sentient) d['Progression']['level'] = level;
    final powers = [
      body.power,
      tactic.$3,
      if (tier >= 2 || guardian || role == 'Control') hazard,
      if (tier >= 4) gateLaws[law]!,
      if (night) 'Night pursuit',
      if (bleeding) 'Blood price',
      if (black) 'Null horizon',
      if (guardian && !bleeding) 'Resonance drain',
    ];
    npc['attributes'] = stats;
    npc['gateId'] = gateId;
    npc['state'] = {
      'status': 'active',
      'hp': hp,
      'maxHp': hp,
      'phase': 1,
      'injuries': <String>[],
    };
    d['Encounter'] = {
      'family': family,
      'type': body.label,
      'rank': rank,
      'role': role,
      'room': room,
      'roomIndex': roomIndex,
      'level': level,
      'baseAttributes': base,
      'law': law,
      'abilities': powers,
      'signature': '$hazard · ${tactic.$3}',
      'tactic': tactic.$2,
      'tell': switch (role) {
        'Hunter' => 'it moves across your line of retreat',
        'Control' => 'the air shivers near the hazard',
        'Elite' => 'it singles out the last in line',
        'Guardian' => 'the relic pulses twice',
        _ => body.tell
      },
      'anatomy': body.anatomy,
      'sense': body.sense,
      'resistance': body.resistance,
      'weakness': body.counter,
      'terrainCounter': counter,
      'material': material,
      'command': guardian ? 'Leads the domain' : boss,
      'traits': [
        if (night) 'Nocturnal',
        if (bleeding) 'Frenzied',
        if (black) 'Void bound',
        roll.text('trait', 'Cautious|Territorial|Opportunistic|Unyielding'),
      ],
      'pressure': 1 +
          (stats[tactic.$1]! >= 22 ? 1 : 0) +
          (tier >= 4 ? 1 : 0) +
          (black ? 1 : 0),
      if (guardian) 'phaseTwo': '${gateLaws[law]} through $hazard',
    };
  }

  void equip(RecordMap npc, Rolls roll) {
    final items = npc['dossier']['Inventory'] as List;
    for (final i in items) {
      i['recoverable'] = i['storage'] != 'Stored' &&
          i['owner'] == npc['name'] &&
          i['name'] != 'Identification';
    }
    final grade = [
      'Worn',
      'Serviceable',
      'Reinforced',
      'Precision',
      'Masterwork',
      'Ascendant',
      'Singular',
    ][tier];
    void add(String label, String storage, bool recoverable) {
      items.add({
        'id': '$id:item:${items.length}',
        'name': label,
        'qty': 1,
        'condition': roll.num('condition${items.length}', 65, 100),
        'storage': storage,
        'owner': npc['name'],
        'possessor': npc['name'],
        'possessorId': id,
        'grade': grade,
        'origin': '$rank · $room · $family',
        'recoverable': recoverable,
      });
    }

    if (sentient) {
      if (!items.any((i) => i['name'] == 'Lightsaber'))
        add(
            GearTables.drawLoot(rank, role, roll.rand('loot')) ??
                tactics[role]!.$4,
            'Equipped',
            true);
      add('$hazard protection kit', 'Carried', true);
    } else {
      add(
        body.part,
        body == Body.spirit || body == Body.anomaly ? 'Bound' : 'Integrated',
        true,
      );
      if (tier >= 3 || guardian) add('$hazard focus', 'Bound', false);
    }
    if (guardian || role == 'Elite') add(material, 'Embedded', true);
  }
}
