import 'class_options.dart';
import 'dart:math' as math;
import 'gear_tables.dart';
part 'npc_catalog.dart';
part 'class_build.dart';
part 'contact_web.dart';
part 'portrait.dart';
part 'inhabitants.dart';

typedef RecordMap = Map<String, dynamic>;

/// Field-keyed draws used by the expanded NPC compiler. Split multiplication
/// keeps the low 32 bits exact even in browsers using double arithmetic.
class Rolls {
  final int hash;
  Rolls(String seed) : hash = _mix(2166136261, seed);
  static int _mul(int a, int b) =>
      ((a & 65535) * b + (((a >> 16) * b & 65535) << 16)).toUnsigned(32);
  static int _mix(int h, String s) {
    for (final c in s.runes) {
      h = _mul(h ^ (c < 65536 ? c : 0xd800 + ((c - 65536) >> 10)), 16777619);
    }
    return h;
  }

  double rand(String key) {
    var x = _mix(hash, key);
    x = _mul(x ^ (x >>> 16), 0x7feb352d);
    x = _mul(x ^ (x >>> 15), 0x846ca68b);
    return (x ^ (x >>> 16)).toUnsigned(32) / 4294967296;
  }

  int num(String key, int low, int high) =>
      low + (rand(key) * (high - low + 1)).floor();
  T pick<T>(String key, List<T> values) =>
      values[num(key, 0, values.length - 1)];
  String text(String key, String values) => pick(key, values.split('|'));
  List<String> order(String key, String pool, int count) {
    final a = pool.split('|')
      ..sort((a, b) => rand(key + a).compareTo(rand(key + b)));
    return a.take(count).toList();
  }
}

/// For returning NPCs, use SheetRepair.propose in repair.dart. Lock known
/// facts, fill only missing fields, compare against current story evidence,
/// then commit approved additions to the original ID with the scene.
/// Never replace the saved sheet with a freshly generated profile.
class NpcCompiler {
  static const lockNames = {
    'name',
    'sex',
    'species',
    'age',
    'class',
    ...buildKeys,
    'homeland',
    'faction',
    'wing',
    'stage',
    'CRP',
    'knownContacts',
    'exclusive',
    'primary',
    ...portraitKeys,
    'demeanor',
  };
  static RecordMap generate(
    String seed, {
    RecordMap locks = const {},
    required String location,
    required String reason,
    EncounterSpec? encounter,
    String? backstory,
    List<RecordMap> registry = const [],
    List<RecordMap> ties = const [],
  }) {
    if (seed.isEmpty || location.trim().isEmpty || reason.trim().isEmpty)
      throw const FormatException('Missing NPC context');
    final roll = Rolls(seed);
    final text = roll.text, num = roll.num, rand = roll.rand, pick = roll.pick;
    if (encounter != null && !encounter.sentient) {
      if (locks.isNotEmpty)
        throw const FormatException('Incompatible entity locks');
      return encounter.entity(seed, roll, location, reason);
    }
    for (final e in locks.entries) {
      if (!lockNames.contains(e.key) ||
          (['age', 'CRP', 'knownContacts'].contains(e.key)
              ? e.value is! int
              : e.value is! String ||
                  e.value.trim().isEmpty ||
                  e.value.length > 100))
        throw FormatException('Invalid lock: ${e.key}');
    }
    locks = normalizeBuildLocks(locks);
    if ([...portraitKeys, 'demeanor'].any(locks.containsKey)) {
      locks = {...locks, 'sex': locks['sex'] ?? 'Female'};
      if (locks['sex'] != 'Female')
        throw const FormatException(
            'Portrait locks require an adult female profile');
    }
    dynamic get(String k, List a) {
      if (!locks.containsKey(k)) return pick(k, a);
      if (!a.contains(locks[k])) throw FormatException('Incompatible $k lock');
      return locks[k];
    }

    List classes(String k) => occupations(k, locks, gate: encounter != null);
    final eligible = catalog.keys.where((k) {
      final r = catalog[k]!;
      if (classes(k).isEmpty ||
          locks.containsKey('class') && !classes(k).contains(locks['class']))
        return false;
      if (locks.containsKey('wing') &&
          !(r['wings'] as List).contains(locks['wing'])) return false;
      if (locks.containsKey('stage') &&
          (k == 'NONE') != (locks['stage'] == 'Unaffiliated')) return false;
      if (locks.containsKey('CRP') &&
          (locks['CRP'] < r['min'] || locks['CRP'] > r['max'])) return false;
      if (k == 'PREC' && ['age', 'exclusive', 'primary'].any(locks.containsKey))
        return false;
      if (locks.containsKey('sex') &&
          ((k == 'PREC') != (locks['sex'] == 'Not applicable') ||
              k == 'NIGH' && locks['sex'] == 'Male')) return false;
      return !locks.containsKey('species') ||
          ((k == 'PREC') == (locks['species'] == 'Precursor construct') &&
              (k != 'NIGH' || locks['species'] == 'Dathomirian Zabrak'));
    }).toList();
    // A released automatic seed keeps its original pool. A faction lock
    // or an exclusive class / division can address the added branches.
    if (!locks.containsKey('faction') &&
        eligible.any((k) => !expansionFactions.containsKey(k))) {
      eligible.removeWhere(expansionFactions.containsKey);
    }
    if (eligible.isEmpty) throw const FormatException('No compatible faction');
    final String faction = locks.containsKey('faction')
        ? get('faction', eligible)
        : eligible.contains('NONE') && rand('independent') < .65
            ? 'NONE'
            : pick('faction', eligible);
    final r = catalog[faction]!, non = faction == 'PREC';
    final String sex = get(
      'sex',
      non
          ? ['Not applicable']
          : faction == 'NIGH'
              ? ['Female']
              : ['Female', 'Male'],
    );
    final String sp = get(
      'species',
      non
          ? ['Precursor construct']
          : faction == 'NIGH'
              ? ['Dathomirian Zabrak']
              : encounter?.family == 'corrupted Tusken warbands'
                  ? ['Tusken']
                  : species.sublist(0, species.length - 1),
    );
    final String cls = get('class', classes(faction)),
        wing = get('wing', r['wings'] as List),
        stage = faction == 'NONE' ? 'Unaffiliated' : get('stage', stages);
    final novice = stages.take(5).contains(stage),
        former = ['Former member', 'Defector', 'Suspended'].contains(stage);
    final int? age = non ? null : locks['age'] ?? num('age', 21, 76);
    if (age != null && (age < 21 || age > 120))
      throw const FormatException('Adult age must be 21–120');
    final String home = locks['homeland'] ??
        (rand('local') < .65
            ? pick('home', r['homes'] as List<String>)
            : pick('home', planets));
    final String name = locks['name'] ??
        (pick('first', names[non ? 'Neutral' : sex]!) +
            ' ' +
            pick('surname', surnames));
    final force = ['JEDI', 'SITH', 'NIGH'].contains(faction) ||
        cls == 'Independent Force Adept';
    final int crp =
        locks['CRP'] ?? num('crp', r['min'] as int, r['max'] as int);
    final level = num(
      'level',
      1,
      math.min(non ? 40 : age! - 18, novice ? 7 : 40),
    );
    final attributes = {
      for (final k in ['VIT', 'STR', 'AGI', 'SEN', 'FRC', 'STM', 'INT'])
        k: k == 'FRC'
            ? force
                ? num(k, 12, 28)
                : num(k, 0, 5)
            : num(k, 7, 19) +
                (k == 'INT' && RegExp('Engineer|Scholar|Research').hasMatch(cls)
                    ? 4
                    : 0),
      'CRP': crp,
    };
    final traits = roll.order(
      'trait',
      'Playful|Assertive|Affectionate|Strategic|Independent|Mysterious|Adventurous|Sophisticated|Intellectual|Compassionate|Ambitious|Rebellious|Reserved|Disciplined|Charismatic|Competitive|Loyal|Resourceful|Romantic|Perceptive|Patient|Skeptical|Idealistic|Pragmatic|Meticulous|Impulsive|Stoic|Curious|Generous|Guarded|Witty|Diplomatic',
      3,
    );
    final goal = text(
      'goal',
      'Build a business|Master a discipline|Protect family|Discover lost knowledge|Earn recognition|Pay off a debt|Find a missing friend|Secure a home|Explore distant worlds|Mentor a successor|Expose corruption|Retire peacefully',
    );
    final baseAttire = non
        ? 'Construct chassis'
        : faction == 'JEDI' && !former
            ? 'Jedi robes'
            : faction == 'NIGH'
                ? 'Dathomiri robes'
                : text(
                    'attire',
                    'Professional clothing|Travel coat|Formal attire|Work coveralls|Casual clothing|Weatherproof jacket|Utility vest',
                  );
    final portrait = sex == 'Female'
        ? designPortrait(roll, locks, faction, cls, traits, encounter != null,
            former, baseAttire)
        : null;
    final attire = portrait?['presentation'] as String? ?? baseAttire;
    final frame = portrait?['physique'] as String? ?? '';
    final tall = RegExp('Tall|Statuesque|Long').hasMatch(frame);
    final short = RegExp('Petite|Compact|Short').hasMatch(frame);
    final credits = num('credits', 100, 1000 + level * 900);
    final orientation = non
        ? null
        : sex == 'Female'
            ? rand('orientation') < .87
                ? 'Heterosexual'
                : rand('orientation') < .96
                    ? 'Bisexual'
                    : 'Lesbian'
            : rand('orientation') < .99
                ? 'Heterosexual'
                : rand('orientation') < .998
                    ? 'Bisexual'
                    : 'Gay';
    final structure = non ? null : get('exclusive', structures);
    final primary = non ? null : get('primary', prefs);
    final spectrum = non
        ? <Map<String, dynamic>>[]
        : [
            for (final p in prefs)
              <String, dynamic>{
                'name': p,
                'score': p == primary
                    ? num(p, 85, 100)
                    : (math.pow(rand(p), 1.8) * 85).floor(),
              },
          ];
    final order = {for (var i = 0; i < prefs.length; i++) prefs[i]: i};
    spectrum.sort((a, b) {
      final diff = (b['score'] as int) - (a['score'] as int);
      return diff != 0 ? diff : order[a['name']]!.compareTo(order[b['name']]!);
    });
    final dossier = <String, dynamic>{
      'Identity': {
        'name': name,
        'sex': sex,
        'species': sp,
        'age': age,
        'homeland': home,
        'residence': location,
        'languages': 'Galactic Basic; local language pending',
        'citizenship': 'Registry validation pending',
      },
      'Faction': {
        'affiliation': (r['name'] as String),
        'division': wing,
        'stage': stage,
        'loyalty': text(
          'loyalty',
          'Strong|Developing|Questioning|Principled|Conflicted',
        ),
        'mentor': novice ? 'Mentor assignment required' : 'None active',
        'publicAllegiance':
            former ? 'Former affiliation' : (r['name'] as String),
        'secretAllegiance': 'None established',
        'clearance': novice || former ? 'Restricted' : 'Role-dependent',
        'obligation': novice ? 'Complete initiation' : (r['goal'] as String),
      },
      'Progression': {
        'class': cls,
        if (!non) ...classBuild(roll, cls, sex, locks),
        'level': level,
        'paths': r['paths'],
        'subclass': cls + ' specialization',
        'perk': text(
          'perk',
          'Quick Learner|Resilient|Keen Observer|Resourceful|Steady Focus|Adaptable|Precise|Field Veteran',
        ),
        'forceTraining':
            force ? 'Training history required' : 'None established',
        'aptitude': text(
          'apt',
          'Perception|Engineering|Coordination|Social insight|Strategy|Medicine|Navigation|Memory',
        ),
        'mastery': novice
            ? 'Developing'
            : text('mastery', 'Practiced|Advanced|Specialized'),
      },
      if (portrait != null) 'Portrait sources': portrait['sources'],
      'Appearance': non
          ? {'form': 'Precursor construct'}
          : {
              if (portrait != null) ...{
                'demeanor': portrait['demeanor'],
                'expression': portrait['expression']
              },
              'physique': portrait?['physique'] ??
                  text(
                    'build',
                    'Broad muscular|Lean athletic|Tall athletic|Compact muscular|Average build|Heavyset|Wiry|Stocky|Long-limbed',
                  ),
              'heightCm': num(
                'height',
                tall
                    ? 174
                    : sex == 'Female'
                        ? 150
                        : 163,
                short
                    ? 165
                    : sex == 'Female'
                        ? 190
                        : 205,
              ),
              'face': portrait?['face'] ??
                  text(
                    'face',
                    'Angular|Soft-featured|Refined|Rounded|Defined|Heart-shaped|Oval|Square|Prominent cheekbones',
                  ),
              'eyes': text(
                'eyes',
                'Amber|Brown|Green|Blue|Gray|Hazel|Gold|Violet',
              ),
              'hair': [
                'Twi’lek',
                'Togruta',
                'Nautolan',
                'Duros',
                'Rodian',
                'Wookiee',
                'Trandoshan',
                'Gamorrean',
                'Bothan',
                'Mon Calamari',
                'Kel Dor',
                'Ithorian',
                'Sullustan',
                'Kaminoan'
              ].contains(sp)
                  ? 'Species-specific head anatomy'
                  : portrait?['hair'] ??
                      text(
                        'hair',
                        'Dark waves|Auburn curls|Short black hair|Blonde|Copper|Silver|Braided brown|Shaved|Dark straight|Salt and pepper',
                      ),
              'complexion': faction == 'NIGH'
                  ? text(
                      'skin', 'Pearl gray|Cool lavender|Pale ash|Silver gray')
                  : text(
                      'skin',
                      'Fair|Warm|Olive|Deep|Medium|Copper-toned',
                    ),
              'voice': text(
                'voice',
                'Measured and low|Warm and expressive|Clear and precise|Soft and composed|Raspy|Bright|Formal|Melodic',
              ),
              'movement': text(
                'move',
                'Graceful|Purposeful|Relaxed|Disciplined|Restless|Deliberate',
              ),
              'distinguishing': faction == 'NIGH' && !former
                  ? text('sigil',
                      'Charcoal cheek chevrons|Fine black temple arcs|Obsidian brow diamonds|Twin chin lines')
                  : text(
                      'mark',
                      'Freckles|Small scar|Distinctive brows|Calloused hands|Unusual jewelry|No prominent marks',
                    ),
              'presentation': attire,
            },
      'Psychology': {
        'traits': traits,
        'ambition': goal,
        'fear': text(
          'fear',
          'Failure|Loss of independence|Betrayal|Losing loved ones|Public disgrace|Isolation|Financial ruin|Being forgotten',
        ),
        'confidence': text('confidence', 'Low|Moderate|High|Very high'),
        'publicDisposition': text(
          'public',
          'Composed|Warm|Direct|Reserved|Formal|Animated|Skeptical',
        ),
        'privateDisposition': text(
          'private',
          'Affectionate|Reflective|Playful|Intense|Quiet|Candid',
        ),
        'humor': text('humor', 'Dry|Witty|Playful|Subtle|Absurd|Deadpan'),
        'vulnerability': text(
          'vuln',
          'Perfectionism|Overcommitment|Difficulty trusting|Fear of rejection|Impatience|Pride',
        ),
        'firstImpression': sex == 'Male'
            ? 'Honor, discipline and loyalty in platonic male encounters'
            : 'Chemistry, appearance and reputation in compatible romantic encounters',
      },
      'Relationships': non
          ? null
          : {
              'orientation': orientation,
              'attraction': text(
                'attraction',
                'Confidence and competence|Honor and reliability|Intelligence and wit|Physical fitness|Charisma and independence|Kindness|Shared values|Creative talent',
              ),
              'openness': rand('open') < .4
                  ? 'Approachable'
                  : rand('open') < .75
                      ? 'Selective'
                      : rand('open') < .95
                          ? 'Slow-building'
                          : 'Reserved',
              'initiative': text(
                'initiative',
                'Responsive|Confident|Assertive|Spontaneous|Cautious',
              ),
              'affection': text(
                'affection',
                'Physical closeness|Shared experiences|Verbal affection|Thoughtful gestures|Practical support',
              ),
              'exclusivity': structure,
              'commitment': text(
                'commit',
                'Casual|Long-term|Undecided|Marriage-oriented',
              ),
              'sharedInterest': text(
                'shared',
                'Curious|Selective|Interested|Uninterested',
              ),
              'outsideAgreement': structure == 'Strictly monogamous'
                  ? 'Exclusive'
                  : 'Requires mutual agreement',
              'jealousy': text('jealous', 'Minimal|Low|Moderate|High'),
              'attachment': text(
                'attach',
                'Independent|Affectionate|Deeply attached|Guarded',
              ),
              'compersion': text('compersion', 'Low|Moderate|High'),
              'needs': text(
                'needs',
                'Companionship|Affection|Excitement|Independence|Security|Recognition',
              ),
              'currentRelationship': 'Not established',
            },
      'Private preferences': non
          ? null
          : {
              'signatureStyle': text(
                'signature',
                'Queenly|Devoted|Playful|Passionate|Tender|Adventurous|Assertive|Receptive|Reciprocal|Sensual|Adaptable|Romantic|Reserved',
              ),
              'primary': primary,
              'secondary': spectrum[1]['name'],
              'tertiary': spectrum[2]['name'],
              'discretion': text(
                'discretion',
                'Highly private|Discreet|Selectively open',
              ),
              'boundaries': 'Mutual willingness and negotiated limits',
              'history': 'Initial generated profile',
              'spectrum': spectrum,
            },
      'Economy': {
        'occupation': cls,
        'employer':
            faction == 'NONE' || former ? 'Independent' : (r['name'] as String),
        'credits': credits,
        'incomeSource': 'Professional assignments',
        'property': 'Registry validation pending',
        'equipment': 'See Inventory',
        'financialAmbition': goal,
      },
      'Schedule': {
        'rest': '00:00–07:00; 22:00–24:00',
        'preparation': '07:00–09:00',
        'work': '09:00–13:00',
        'meal': '13:00–14:00',
        'assignments': '14:00–18:00',
        'personal': '18:00–22:00',
      },
      'History': {
        'childhood': 'Raised on ' + home,
        'development': 'Pursued ' + cls + ' training',
        'affiliationHistory': former
            ? 'Previously affiliated with ' + (r['name'] as String)
            : faction == 'NONE'
                ? 'Independent career'
                : 'Entered ' + (r['name'] as String) + ' recruitment',
        'location': location,
        'reason': reason,
        'objective': goal,
        'formativeEvent': text(
          'event',
          'Changed mentors|Survived a difficult journey|Completed a major project|Lost a business partner|Moved away from family|Earned a professional qualification',
        ),
        'validation': 'Chronology and world records require validation',
      },
    };
    dossier[ContactWeb.key] =
        ContactWeb.plan(age, seed, locks['knownContacts']);
    final npc = <String, dynamic>{
      'id': seed,
      'seed': seed,
      'name': name,
      'faction': faction,
      'attributes': attributes,
      'dossier': dossier,
    };
    encounter?.modify(npc, roll);
    if (backstory != null)
      dossier[ContactWeb.key] =
          ContactWeb.realize(npc, backstory, registry: registry, ties: ties);
    final items = <RecordMap>[];
    void add(
      String label,
      int qty,
      String origin,
      String storage, [
      String? owner,
    ]) {
      items.add({
        'id': '$seed:item:${items.length}',
        'name': label,
        'qty': qty,
        'origin': origin,
        'storage': storage,
        'owner': owner ?? name,
        'possessor': name,
        'possessorId': seed,
        'condition': num('condition${items.length}', 65, 100),
      });
    }

    void choose(
      String key,
      String pool,
      int count,
      String origin,
      String storage, [
      String? owner,
    ]) {
      for (final label in roll.order(key, pool, count)) {
        add(label, 1, origin, storage, owner);
      }
    }

    if (non) {
      add('Integrated memory core', 1, 'Construct component', 'Equipped');
      add('Signal transceiver', 1, 'Construct component', 'Equipped');
    } else {
      add(attire, 1, 'Personal possession', 'Equipped');
      add('Comlink', 1, 'Personal purchase', 'Carried');
      add('Identification', 1, 'Civil registry', 'Carried');
      choose(
        'personal',
        'Personal journal|Family keepsake|Personal correspondence|Photograph|Music player|Pocket chronometer|Travel blanket|Reading tablet|Pendant|Sketchbook|Local guide|Repair pouch|Spare clothing|Water flask|Travel rations',
        num('personalcount', 2, 5),
        'Personal possession',
        'Carried',
      );
      final issue = faction == 'NONE' || former
              ? 'Professional purchase'
              : novice
                  ? 'Training loan'
                  : 'Professional issue',
          owner = faction == 'NONE' || former ? name : (r['name'] as String);
      final role = RegExp('Engineer|Mechanic|Smith|Armorer|Technician|Artisan')
              .hasMatch(cls)
          ? 'Precision tool kit|Diagnostic scanner|Fusion cutter|Circuit tester|Calibration gauge|Insulated gloves|Spare regulator|Repair manual'
          : RegExp('Merchant|Broker|Executive|Factor|Accountant|Auditor')
                  .hasMatch(cls)
              ? 'Commercial datapad|Trade contracts|Merchandise samples|Credit terminal|Price ledger|Cargo manifest|Customs permits|Inventory scanner'
              : RegExp('Medic|Healer|Physician|Herbalist').hasMatch(cls)
                  ? 'Medical scanner|Medical kit|Medpac|Sterile supplies|Diagnostic tablet|Splint kit|Herbal pouch|Emergency blanket'
                  : RegExp('Pilot|Transport|Captain|Courier').hasMatch(cls)
                      ? 'Navigation datapad|Flight headset|Flight documents|Route charts|Emergency beacon|Flight gloves|Cargo manifest|Repair kit'
                      : RegExp(
                          'Research|Archivist|Scholar|Archaeologist|Relic|Linguist|Conservator',
                        ).hasMatch(cls)
                          ? 'Research scanner|Research notes|Sample container|Translation tablet|Archive access token|Field notebook|Survey probe|Preservation case'
                          : RegExp(
                              'Warrior|Vanguard|Hunter|Sniper|Enforcer|Assassin|Scout|Security|Military|Guardian',
                            ).hasMatch(cls)
                              ? 'Protective vest|Field binoculars|Utility belt|Medpac|Rangefinder|Field pack|Emergency beacon|Protective gloves'
                              : 'Professional datapad|Assignment records|Utility pouch|Reference manual|Portable scanner|Work gloves|Field notebook|Travel case';
      choose('role', role, num('rolecount', 3, 5), issue, 'Carried', owner);
      if (['JEDI', 'SITH'].contains(faction) && !former)
        add(
          novice ? 'Training Lightsaber Hilt' : 'Lightsaber',
          1,
          novice ? 'Mentor loan' : 'Personal construction',
          'Equipped',
          novice ? (r['name'] as String) : name,
        );
      if (faction == 'MAND' && !former)
        add(
          novice
              ? 'Mandalorian Field Plate'
              : 'Mandalorian Chest Plate (Durasteel)',
          1,
          novice ? 'Clan loan' : 'Clan issue',
          'Equipped',
          (r['name'] as String),
        );
      // Preserve personal ritual and field supplies alongside registered faction issue.
      if (faction == 'NIGH' && !former)
        choose(
          'ritual',
          'Ritual components|Ceremonial pendant|Herbal medicine pouch|Ritual journal|Clan token',
          3,
          'Clan supplies',
          'Carried',
          (r['name'] as String),
        );
      if (faction == 'RUNR' && !former)
        choose(
          'gate',
          'Gate mapping device|Emergency beacon|Environmental scanner|Salvage container|Expedition journal',
          3,
          'Guild issue',
          'Carried',
          (r['name'] as String),
        );
      final kit = factionKits[faction];
      if (kit != null && !former)
        choose(
          'factionkit',
          kit.$2,
          3,
          kit.$1,
          'Carried',
          (r['name'] as String),
        );
      if (faction != 'NONE' && !former)
        add(
          'Faction credentials',
          1,
          novice ? 'Temporary authorization' : 'Membership record',
          'Carried',
          (r['name'] as String),
        );
      if (RegExp('Travel|Purchasing|Delivering').hasMatch(reason))
        add('Travel bag', 1, 'Personal purchase', 'Carried');
      if (credits > 4000)
        choose(
          'stored',
          'Spare clothing|Personal archive|Household tools|Emergency supplies|Professional reference library|Spare equipment',
          2,
          'Personal purchase',
          'Stored',
        );
    }
    dossier['Inventory'] = items;
    encounter?.equip(npc, roll);
    return npc;
  }
}
