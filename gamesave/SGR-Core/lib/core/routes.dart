import 'gate.dart' show keyOf;
import 'life.dart';

// Locations at the signal are separate from the lead-in, aftermath and the
// newly authored SGR hours. Never treat "unverified" as a spawn location.
const unknown = 'Unverified whereabouts',
    ship = 'Republic cruiser from Mandalore',
    capital = 'Coruscant';
// Batch 3 pool lift: duties 24 -> 58 of 211 seed NPCs (fixture rows
// appended; existing 24 unchanged, so existing postings do not shift).
const duties = <String, (String, String, String, String)>{
  'JEDI001': (
    'Outer Rim Fronts',
    'Review reconnaissance',
    'Lead the advance',
    'Report to the Council'
  ),
  'JEDI002': (
    capital,
    'Hear Council petitions',
    'Review military intelligence',
    'Investigate emergency powers'
  ),
  'JEDI003': (
    capital,
    'Meditation and teaching',
    'Preside over the Council',
    'Study disturbances in the Force'
  ),
  'JEDI004': (
    'Outer Rim Fronts',
    'Check starfighters',
    'Lead the 501st',
    'Repair equipment'
  ),
  'JEDI005': (
    capital,
    'Work in the lower levels',
    'Help local residents',
    'Follow independent leads'
  ),
  'JEDI006': (
    'Felucia',
    'Walk the perimeter',
    'Coordinate jungle patrols',
    'Plan the extraction of wounded troops'
  ),
  'SEN001': (
    capital,
    'Meet constituents',
    'Debate Senate measures',
    'Meet reformist senators privately'
  ),
  'CLONE001': (
    'Outer Rim Fronts',
    'Inspect the company',
    'Lead field operations',
    'Debrief the officers'
  ),
  'SITH001': (
    capital,
    'Receive intelligence',
    'Preside over war policy',
    'Hold private consultations'
  ),
  'SITH002': (
    'Raxus Prime',
    'Read naval reports',
    'Direct Separatist operations',
    'Review confidential orders'
  ),
  'SITH003': (
    'Mandalore',
    'Check the syndicate network',
    'Consolidate control',
    'Anticipate a rival strike'
  ),
  'MAND007': (
    'Mandalore',
    'Check safe houses',
    'Lead resistance patrols',
    'Negotiate outside assistance'
  ),
  'CRIM011': (
    unknown,
    'Evaluate bounties',
    'Shadow a target',
    'Arrange extraction'
  ),
  'CRIM012': (
    unknown,
    'Inspect the ships',
    'Trade captured cargo',
    'Bargain over shares'
  ),
  'HUTT001': (
    'Tatooine',
    'Review debt rolls',
    'Receive petitioners',
    'Settle smuggling contracts'
  ),
  'HUTT002': (
    unknown,
    'Check family claims',
    'Meet cartel delegates',
    'Review tribute'
  ),
  'HUTT003': (
    unknown,
    'Settle household business',
    'Receive family news',
    'Review family holdings'
  ),
  'HUTT005': (
    unknown,
    'Household routine',
    'Supervised lessons',
    'Family time'
  ),
  'SITH009': (
    unknown,
    'Train alone',
    'Investigate a lead',
    'Avoid hostile attention'
  ),
  'BLAC001': (
    unknown,
    'Read intelligence',
    'Meet intermediaries',
    'Review covert contracts'
  ),
  'BLAC002': (
    unknown,
    'Test equipment',
    'Guard the principal',
    'Review intelligence'
  ),
  'CORP001': (capital, 'Consult aides', 'Debate war measures', 'Meet allies'),
  'MAND001': (
    unknown,
    'Inspect armor',
    'Call a clan meeting',
    'Review the watch'
  ),
  'SITH004': (
    unknown,
    'Read field notes',
    'Study gate healing',
    'Test rival theories'
  ),
  'AEGI001': (
    'Kaelor',
    'Hold the AEGI brief at Kaelor',
    'Review reports and commitments',
    'Report to faction lead'
  ),
  'AEGI002': (
    'Coruscant',
    'Hold the AEGI brief at Coruscant',
    'Review reports and commitments',
    'Report to faction lead'
  ),
  'ARCA006': (
    'Lehon (Rakata Prime)',
    'Hold the ARCA brief at Lehon (Rakata Prime)',
    'Review reports and commitments',
    'Report to faction lead'
  ),
  'ARCA001': (
    'Coruscant',
    'Hold the ARCA brief at Coruscant',
    'Review reports and commitments',
    'Report to faction lead'
  ),
  'CORP002': (
    'Etti IV',
    'Hold the CORP brief at Etti IV',
    'Review reports and commitments',
    'Report to faction lead'
  ),
  'CRIM001': (
    'Nar Shaddaa',
    'Hold the CRIM brief at Nar Shaddaa',
    'Review reports and commitments',
    'Report to faction lead'
  ),
  'CRIM002': (
    'Nar Shaddaa',
    'Hold the CRIM brief at Nar Shaddaa',
    'Review reports and commitments',
    'Report to faction lead'
  ),
  'EXIL001': (
    'Endor',
    'Hold the EXIL brief at Endor',
    'Review reports and commitments',
    'Report to faction lead'
  ),
  'EXIL002': (
    'Jakku',
    'Hold the EXIL brief at Jakku',
    'Review reports and commitments',
    'Report to faction lead'
  ),
  'FORB001': (
    'The Ear’s Temple',
    'Hold the FORB brief at The Ear’s Temple',
    'Review reports and commitments',
    'Report to faction lead'
  ),
  'FORB002': (
    'The Sooted Till',
    'Hold the FORB brief at The Sooted Till',
    'Review reports and commitments',
    'Report to faction lead'
  ),
  'HUNT001': (
    'Jakku',
    'Hold the HUNT brief at Jakku',
    'Review reports and commitments',
    'Report to faction lead'
  ),
  'HUNT002': (
    'Felucia',
    'Hold the HUNT brief at Felucia',
    'Review reports and commitments',
    'Report to faction lead'
  ),
  'MAND002': (
    'Mandalore',
    'Hold the MAND brief at Mandalore',
    'Review reports and commitments',
    'Report to faction lead'
  ),
  'MERG001': (
    'Coruscant',
    'Hold the MERG brief at Coruscant',
    'Review reports and commitments',
    'Report to faction lead'
  ),
  'MERG002': (
    'Naboo',
    'Hold the MERG brief at Naboo',
    'Review reports and commitments',
    'Report to faction lead'
  ),
  'NIGH001': (
    'Dathomir',
    'Hold the NIGH brief at Dathomir',
    'Review reports and commitments',
    'Report to faction lead'
  ),
  'NIGH002': (
    'Nar Shaddaa',
    'Hold the NIGH brief at Nar Shaddaa',
    'Review reports and commitments',
    'Report to faction lead'
  ),
  'NOCT001': (
    'Unknown Regions',
    'Hold the NOCT brief at Unknown Regions',
    'Review reports and commitments',
    'Report to faction lead'
  ),
  'NOCT002': (
    'Unknown Regions',
    'Hold the NOCT brief at Unknown Regions',
    'Review reports and commitments',
    'Report to faction lead'
  ),
  'PREC001': (
    'Lehon (Rakata Prime)',
    'Hold the PREC brief at Lehon (Rakata Prime)',
    'Review reports and commitments',
    'Report to faction lead'
  ),
  'PREC002': (
    'Nar Shaddaa',
    'Hold the PREC brief at Nar Shaddaa',
    'Review reports and commitments',
    'Report to faction lead'
  ),
  'REDR001': (
    'Etti IV',
    'Hold the REDR brief at Etti IV',
    'Review reports and commitments',
    'Report to faction lead'
  ),
  'REDR002': (
    'Coruscant',
    'Hold the REDR brief at Coruscant',
    'Review reports and commitments',
    'Report to faction lead'
  ),
  'RUNR001': (
    'Nar Shaddaa',
    'Hold the RUNR brief at Nar Shaddaa',
    'Review reports and commitments',
    'Report to faction lead'
  ),
  'RUNR002': (
    'Tatooine',
    'Hold the RUNR brief at Tatooine',
    'Review reports and commitments',
    'Report to faction lead'
  ),
  'SHBR001': (
    'Nar Shaddaa',
    'Hold the SHBR brief at Nar Shaddaa',
    'Review reports and commitments',
    'Report to faction lead'
  ),
  'SHBR002': (
    'Coruscant',
    'Hold the SHBR brief at Coruscant',
    'Review reports and commitments',
    'Report to faction lead'
  ),
  'SHCO001': (
    'Dathomir',
    'Hold the SHCO brief at Dathomir',
    'Review reports and commitments',
    'Report to faction lead'
  ),
  'SHCO002': (
    'Nal Hutta',
    'Hold the SHCO brief at Nal Hutta',
    'Review reports and commitments',
    'Report to faction lead'
  ),
  'VAGA001': (
    'Nar Shaddaa',
    'Hold the VAGA brief at Nar Shaddaa',
    'Review reports and commitments',
    'Report to faction lead'
  ),
  'VAGA002': (
    'The Sooted Till',
    'Hold the VAGA brief at The Sooted Till',
    'Review reports and commitments',
    'Report to faction lead'
  ),
  'WAYF001': (
    'Hoth',
    'Hold the WAYF brief at Hoth',
    'Review reports and commitments',
    'Report to faction lead'
  ),
  'WAYF002': (
    'Outer Rim Fronts',
    'Hold the WAYF brief at Outer Rim Fronts',
    'Review reports and commitments',
    'Report to faction lead'
  ),
};
const retired = <String, String>{
  'MAND006': 'Satine died on Mandalore before the siege.',
  'SITH010': 'Savage fell on Mandalore before the siege.',
  'NIGH006': 'Talzin fell on Dathomir before the purge.',
  'HUTT004': 'Ziro died on Teth before the purge.',
};
const baseline = <String, (String, String)>{
  'JEDI001': ('Utapau', 'Under fire from the troopers on the sinkhole wall'),
  'JEDI002': (
    capital,
    'Already lost in the confrontation in the Chancellor’s office'
  ),
  'JEDI003': ('Kashyyyk', 'Sensing the killings at the command post'),
  'JEDI004': (capital, 'Leading the march on the Jedi Temple'),
  'JEDI005': (ship, 'On the bridge as the clones turn'),
  'JEDI006': ('Felucia', 'Leading a patrol when the troopers halt'),
  'SEN001': (
    capital,
    'In the Senate district as the Temple comes under attack'
  ),
  'SITH001': (capital, 'Issuing the command to clone officers'),
  'SITH002': ('Above Coruscant', 'Already dead aboard the Invisible Hand'),
  'SITH003': (ship, 'Held in a Mandalorian prison vault'),
  'CLONE001': (ship, 'Receiving the order on the bridge'),
  'MAND007': ('Mandalore', 'Holding the capital after the siege'),
};

class Posting {
  final String place, task, basis;
  final bool alive;
  const Posting(this.place, this.task, this.basis, {this.alive = true});
  Map<String, Object> get json =>
      {'where': place, 'activity': task, 'basis': basis, 'alive': alive};
}

class Change {
  final int day, hour;
  final String place, reason;
  final bool alive;
  const Change(this.day, this.hour, this.place, this.reason,
      {this.alive = true});
}

class Timeline {
  final forks = <String, List<Change>>{};
  void change(String id, Change c) {
    if (!duties.containsKey(id) ||
        c.reason.trim().isEmpty ||
        c.place.trim().isEmpty ||
        c.day < 1 ||
        c.hour < 0 ||
        c.hour >= 24) throw ArgumentError('Unresolved intervention');
    final before = at(id, c.day, c.hour);
    if (!before.alive) throw StateError('Cannot reassign someone already dead');
    final list = forks.putIfAbsent(id, () => []);
    if (list.isNotEmpty &&
        list.last.day * 24 + list.last.hour >= c.day * 24 + c.hour)
      throw StateError('Conflicting intervention');
    list.add(c);
  }

  Posting at(String id, int day, int hour) {
    if (day < 1 || hour < 0 || hour >= 24) throw ArgumentError('Clock');
    if (retired.containsKey(id))
      return Posting(unknown, retired[id]!, 'Prior loss', alive: false);
    final (base, morning, mid, late) = duties[id]!;
    for (final c in (forks[id] ?? <Change>[]).reversed) {
      if (day * 24 + hour >= c.day * 24 + c.hour)
        return Posting(c.place, c.reason, 'Player divergence', alive: c.alive);
    }
    const transit = 'In transit';
    const fiction = 'SGR interpolation';
    final anchor = baseline[id];
    if (id == 'SITH002' && (day >= 97 || day == 96 && hour >= 16))
      return Posting('Above Coruscant', anchor!.$2, 'Prior loss', alive: false);
    if (id == 'JEDI002' && (day >= 100 || day == 99 && hour >= 23))
      return Posting(capital, anchor!.$2, 'Prior loss', alive: false);
    if (day == 100 && anchor != null) {
      if (id == 'JEDI006' && hour > 0)
        return const Posting(
            'Felucia', 'Fell at the opening of the purge', 'Aftermath',
            alive: false);
      if (hour == 0)
        return Posting(
            anchor.$1,
            anchor.$2,
            id == 'MAND007' || id == 'SEN001'
                ? 'Canon context, inferred detail'
                : 'Canon event');
      if (['JEDI005', 'CLONE001', 'SITH003'].contains(id) && hour < 3)
        return Posting(ship, 'Responding to the crisis aboard ship', fiction);
      if (hour < 3)
        return Posting(anchor.$1, 'Immediate aftermath of the order', fiction);
    }
    if (day >= 100) {
      if (id == 'JEDI006' || id == 'SEN001' && day >= 102)
        return const Posting(
            unknown, 'Recorded loss following the purge', 'Aftermath',
            alive: false);
      if ([
        'JEDI001',
        'JEDI003',
        'JEDI005',
        'SITH003',
        'CLONE001',
        'JEDI004',
        'SEN001'
      ].contains(id))
        return const Posting(unknown,
            'Awaiting confirmed post-purge intelligence', 'Unverified');
    }
    final start = 5 + keyOf(id) % 4;
    final offset = (hour - start) % 24;
    final task = offset < 1
        ? 'Prepare for duty'
        : offset < 5
            ? morning
            : offset < 6
                ? 'Meal and personal correspondence'
                : offset < 11
                    ? mid
                    : offset < 15
                        ? late
                        : offset < 17
                            ? 'Private time'
                            : 'Rest';
    Posting here(String place, [String? work]) =>
        Posting(place, work ?? task, place == unknown ? 'Unverified' : fiction);
    if (day >= 96 && day <= 99) {
      if (['JEDI001', 'JEDI004'].contains(id)) {
        if (day == 96 && hour < 9)
          return here(transit, 'Returning to the capital');
        if (day == 96 && hour < 16)
          return here('Above Coruscant', 'Chancellor rescue operation');
        if (id == 'JEDI001' && day >= 98)
          return day == 98 && hour < 12
              ? here(transit, 'Deploying to Utapau')
              : here('Utapau', 'Pursuing the Separatist command');
        if (id == 'JEDI004' && day == 99 && hour >= 21)
          return here(capital, 'At the Chancellor’s office');
        return here(capital);
      }
      if (id == 'JEDI003' && day >= 98)
        return day == 98 && hour < 10
            ? here(transit, 'Deploying to Kashyyyk')
            : here('Kashyyyk', 'Coordinating the beach defense');
      if (id == 'SITH002' && day == 96)
        return here('Above Coruscant', 'Aboard the Invisible Hand');
      if (id == 'JEDI002' && day == 99 && hour >= 21)
        return here(capital, 'Confronting the Chancellor');
      if (['JEDI005', 'CLONE001', 'SITH003'].contains(id)) {
        if (day == 99 && hour >= 16)
          return here(
              ship,
              id == 'SITH003'
                  ? 'In custody'
                  : 'Escorting a prisoner to Coruscant');
        if (id != 'SITH003' && day == 96 && hour < 9)
          return here(transit, 'Deploying to Mandalore');
        return here('Mandalore',
            id == 'SITH003' && day == 99 ? 'In custody' : 'Siege of Mandalore');
      }
    }
    if (day >= 96 && day <= 99 && id == 'SITH001' && day == 96 && hour < 16)
      return here('Above Coruscant', 'Held aboard the Invisible Hand');
    return here(base);
  }

  Map<String, Object> brief(Map row, int day, int hour) {
    final life = Life.fromRow(row), id = life.id;
    if (!duties.containsKey(id) && !retired.containsKey(id))
      return life.brief(day, hour);
    final p = at(id, day, hour);
    return {...p.json, if (p.alive) 'privateGoal': duties[id]!.$4};
  }
}

const castNames = <String, String>{
  "JEDI001": "Obi-Wan Kenobi",
  "JEDI002": "Mace Windu",
  "JEDI003": "Yoda",
  "JEDI004": "Anakin Skywalker",
  "JEDI005": "Ahsoka Tano",
  "SEN001": "Padmé Amidala",
  "MAND001": "Clan Leader Tor Vizsla",
  "HUTT001": "Jabba Desilijic Tiure",
  "HUTT002": "Gorga Desilijic Aarrpo",
  "HUTT003": "Mama the Hutt",
  "HUTT004": "Ziro Desilijic Tiure",
  "HUTT005": "Rotta the Huttlet",
  "BLAC001": "Prince Xizor",
  "BLAC002": "Guri",
  "CORP001": "Senator Garm Bel Iblis",
  "SITH001": "Darth Sidious (Palpatine)",
  "SITH002": "Darth Tyranus (Count Dooku)",
  "SITH003": "Darth Maul",
  "SITH004": "Darth Tenebrous",
  "SITH009": "Asajj Ventress",
  "SITH010": "Savage Opress",
  "NIGH006": "Mother Talzin",
  "MAND006": "Duchess Satine Kryze",
  "MAND007": "Bo-Katan Kryze",
  "CLONE001": "Captain Rex",
  "AEGI001": "Vex Harlan",
  "AEGI002": "Marcus Finn",
  "ARCA006": "Dr. Sera Veylan",
  "ARCA001": "Soren Vale",
  "CORP002": "Elara Vrenn",
  "CRIM001": "Vex Renn",
  "CRIM002": "Nyra Quill",
  "EXIL001": "Tamsin Ardo",
  "EXIL002": "Jorun Pell",
  "FORB001": "Veyra Kael",
  "FORB002": "Mira Kael",
  "HUNT001": "Garrick Hunt",
  "HUNT002": "Kara Nash",
  "MAND002": "Vera Kryze",
  "MERG001": "Ondine Farr",
  "MERG002": "Brennic Tal",
  "NIGH001": "Talia Kael",
  "NIGH002": "Nyra Solari",
  "NOCT001": "Maren Ilvoss",
  "NOCT002": "Tovin Ashkar",
  "PREC001": "Solen Rell",
  "PREC002": "Lira Host",
  "REDR001": "Hal Ashford",
  "REDR002": "Marcus Wade",
  "RUNR001": "Jax Dorvan",
  "RUNR002": "Sera Dalton",
  "SHBR001": "Corin Vask",
  "SHBR002": "Ilya Sorn",
  "SHCO001": "Kargath Mol",
  "SHCO002": "Serafina Dross",
  "VAGA001": "Ryn Harlan",
  "VAGA002": "Kara “Ghost” Korr",
  "WAYF001": "Hollis Brandt",
  "WAYF002": "Rhea Solace",
  "CRIM011": "Cad Bane",
  "CRIM012": "Hondo Ohnaka",
  "JEDI006": "Aayla Secura"
};
