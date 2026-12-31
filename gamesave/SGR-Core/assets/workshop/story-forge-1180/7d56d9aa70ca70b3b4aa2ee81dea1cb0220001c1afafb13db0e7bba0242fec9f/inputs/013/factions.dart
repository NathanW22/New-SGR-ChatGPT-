import 'gate.dart';

enum Aim {
  seal('Seal the breach', -2),
  archive('Copy the inscription and seal', -1),
  rescue('Evacuate the stranded crew', -1),
  seize('Take custody of the site', 0),
  harvest('Strip the vault', 3),
  anchor('Install a permanent anchor', 4),
  trace('Recover the entry records', 1),
  rite('Feed the ritual', 3);

  final String label;
  final int wound;
  const Aim(this.label, this.wound);
}

class Doctrine {
  final String name, motive, order, wing, alternative;
  final Aim usual, other;
  final int profit, prestige;
  const Doctrine(this.name, this.motive, this.profit, this.prestige, this.order,
      this.wing, this.usual, this.alternative, this.other);
}

// The two numeric weights are original tuning, not standings from 03.
const factions = <String, Doctrine>{
  'JEDI': Doctrine(
      'Jedi Order',
      'Protect lives and contain the injury to the Force.',
      0,
      1,
      'Get the wounded out. Leave the relic where it lies.',
      'Retrieval pair',
      Aim.rescue,
      'Reformists',
      Aim.seal),
  'SITH': Doctrine(
      'Sith Collective',
      'Turn the bleed into a weapon or a claim to succession.',
      0,
      3,
      'Recover the source before a rival discovers it.',
      'Hunting pack',
      Aim.harvest,
      'Tenebrous scholars',
      Aim.seal),
  'RUNR': Doctrine(
      'Gate Runners',
      'Keep the routes open. Earn trust through clean clears and shared maps.',
      2,
      3,
      'Close it clean. Bring back a route the next team can use.',
      'Stabilizers',
      Aim.seal,
      'Researchers',
      Aim.archive),
  'HUNT': Doctrine(
      'Gate Hunters',
      'Collect hazard pay and prove the pack can bring out a trophy.',
      4,
      3,
      'Bring us the core. Our buyer pays double for a live one.',
      'Independent pack',
      Aim.harvest,
      'Corporate pack',
      Aim.seize),
  'AEGI': Doctrine(
      'Aegis Accord',
      'Evaluate what the Republic will not touch. Hunt it, hold it, keep it quiet.',
      0,
      0,
      'Take the referral. Establish containment. Bring them in alive. No public credit.',
      'Loyalists',
      Aim.seal,
      'Compromised command',
      Aim.anchor),
  'ARCA': Doctrine(
      'The Arcanum',
      'Preserve the warning and decide who can safely read it.',
      0,
      1,
      'Copy the warning in place. The original stays sealed.',
      'Archivists',
      Aim.archive,
      'Order of the Gate',
      Aim.seal),
  'CRIM': Doctrine(
      'Crimson Syndicate',
      'Move rare artifacts before a rival can set the price.',
      4,
      1,
      'Get the cargo out before customs clocks the shipment.',
      'Artifact division',
      Aim.harvest,
      'Infiltrators',
      Aim.trace),
  'PREC': Doctrine(
      'Precursor Remnant',
      'Preserve the surviving fragments even at the expense of a system.',
      0,
      0,
      'Break the opening sequence. Leave the memory intact.',
      'Wound healers',
      Aim.seal,
      'Guardians',
      Aim.seize),
  'REPU': Doctrine(
      'Galactic Republic',
      'Protect supply lines, control the story and deny the enemy a weapon.',
      1,
      2,
      'Establish a cordon. Account for every piece of equipment.',
      'Military command',
      Aim.seize,
      'Reformists',
      Aim.rescue),
  'SEPA': Doctrine(
      'Separatist Alliance',
      'Prove a Republic weapons program exists or turn it against them.',
      2,
      2,
      'Recover the research before Republic intelligence does.',
      'Research division',
      Aim.archive,
      'Military command',
      Aim.seize),
  'MAND': Doctrine(
      'Mandalorian Clans',
      'Honor an ancestral claim, defend civilians or win a weapon for the clan.',
      2,
      4,
      'Our people were here before the surveyors. Respect their claim.',
      'New Mandalorians',
      Aim.rescue,
      'Death Watch',
      Aim.seize),
  'HUTT': Doctrine(
      'Hutt Cartel',
      'Own the landing rights and collect tribute on every crate.',
      4,
      1,
      'Mark the site for the family. Every shipment pays a cut.',
      'Council factors',
      Aim.seize,
      'Artifact traders',
      Aim.harvest),
  'BLAC': Doctrine(
      'Black Sun',
      'Turn the first clear into prestige and the manifest into leverage.',
      3,
      4,
      'Bring me the names of everyone who crossed.',
      'Information brokers',
      Aim.trace,
      'Front businesses',
      Aim.harvest),
  'CORP': Doctrine(
      'Corporate Sector',
      'License discoveries and sell containment contracts to both sides.',
      4,
      2,
      'Preserve a working sample for the patent office.',
      'Research division',
      Aim.archive,
      'Defense contractors',
      Aim.seize),
  'NIGH': Doctrine(
      'Nightsisters',
      'Guard the clan and test the Wound against Dathomiri prophecy.',
      0,
      1,
      'Find what calls beneath the ground. Let no outsider take it.',
      'Witches',
      Aim.rite,
      'Clan defenders',
      Aim.seal),
  'VAGA': Doctrine(
      'Vagabond Guild',
      'Get paid for the crossing and never strand a guildmate.',
      3,
      2,
      'Our last pilot is still inside. Get them home.',
      'Transporters',
      Aim.rescue,
      'Independent pilots',
      Aim.trace),
  'REDR': Doctrine(
      'Redrock Security Consortium',
      'Earn security fees while command prepares sites for the Anchor Project.',
      3,
      1,
      'Fit the stabilizer. Leave the red seals intact.',
      'Security detail',
      Aim.anchor,
      'Survey team',
      Aim.trace),
  'NOCT': Doctrine(
      'The Hollow Veil',
      'Impose order through a network of controlled wounds.',
      0,
      2,
      'Set the split-circle seal. Keep the aperture under control.',
      'Nocturne operatives',
      Aim.anchor,
      'Cover detail',
      Aim.seize),
  'FORB': Doctrine(
      'Keepers of the Forbidden',
      'Treat the Wound as a sacred doorway while protecting the family.',
      0,
      0,
      'Leave the offering at the threshold. Take no names outside.',
      'Bride cell',
      Aim.rite,
      'House cell',
      Aim.rescue),
  'MERG': Doctrine(
      "Merchants' Guild",
      'Keep the free ports supplied without surrendering their charters.',
      3,
      2,
      'Keep the charter intact. Every crate accounted, every fee receipted.',
      'Free Port Factors',
      Aim.seize,
      'Charter Court',
      Aim.trace),
  'EXIL': Doctrine(
      'The Exiled',
      'Recover the names of the displaced and secure a refuge.',
      1,
      1,
      'Bring our people out first. The names come with them.',
      'Haven Council',
      Aim.rescue,
      'Returners',
      Aim.archive),
  'SHBR': Doctrine(
      'Shadow Brokers',
      'Verify a contested report while keeping its source alive.',
      3,
      2,
      'Confirm it twice. The source walks away unnamed.',
      'Dead Letters',
      Aim.trace,
      'Witness Vault',
      Aim.archive),
  'WAYF': Doctrine(
      "Wayfarers' Exchange",
      'Reopen a lost route and bring its stranded crews home.',
      2,
      2,
      'Open the route. Bring the stranded crews home.',
      'Rescue Flotilla',
      Aim.rescue,
      'Beacon Keepers',
      Aim.trace),
  'SHCO': Doctrine(
      "Maul's Shadow Collective",
      'Keep rival syndicates bound to the same fragile bargain.',
      3,
      3,
      'Collect what is owed. Remind them who holds the bargain.',
      'Tribute Office',
      Aim.seize,
      'Night Convoys',
      Aim.harvest),
};

class Bid {
  final String id, wing, order;
  final Aim aim;
  final int score, pay;
  final bool covert;
  const Bid(this.id, this.wing, this.order, this.aim, this.score, this.pay,
      this.covert);
  String name(int day) =>
      day >= 100 && id == 'REPU' ? 'Imperial security' : factions[id]!.name;
  String get banner => covert ? 'Unmarked detail' : factions[id]!.name;
  String get unit => switch (id) {
        'JEDI' => 'retrieval pair',
        'RUNR' || 'HUNT' => 'fireteam',
        'NIGH' => 'coven cut',
        'REPU' => 'squad',
        'SITH' || 'FORB' => 'ritual cell',
        _ => 'crew'
      };
}

Bid? bidFor(String id, Gate g,
    {bool contracted = false, int standing = 0, int wound = 43}) {
  final f = factions[id]!;
  final local = g.site.locals.contains(id);
  final day = g.day, b = g.bleeding;
  final r = Draw('${g.seed}/$id/${g.location}');
  if (g.reserved ||
      id == 'SEPA' && day >= 100 ||
      id == 'JEDI' && day >= 100 && !local) return null;
  if (id == 'RUNR' && (g.rank == 'S' || b && !contracted)) return null;
  if (id == 'NIGH' && !local && day <= 20) return null;
  if (id == 'FORB' && !b || id == 'NOCT' && !b || id == 'SITH' && !b && !local)
    return null;
  if (b &&
      g.rank == 'S' &&
      !contracted &&
      ['VAGA', 'HUTT', 'CRIM', 'BLAC', 'HUNT', 'CORP'].contains(id))
    return null;
  if (g.black && b && !['SITH', 'PREC', 'NOCT', 'JEDI'].contains(id))
    return null;
  final band = day <= 30
      ? 0
      : day <= 60
          ? 1
          : day <= 85
              ? 2
              : 3;
  final other = switch (id) {
    'AEGI' => day >= 91 || r.next(100) < (day - 1).clamp(0, 90),
    'MAND' => day >= 81 || r.next(2) == 0,
    'REDR' => !b,
    'NIGH' => !b || r.next(3) == 0,
    'JEDI' => b && day < 100,
    'REPU' => day < 100 && r.next(3) == 0,
    'NOCT' => false,
    _ => r.next(4) == 0
  };
  var wing = other ? f.alternative : f.wing, aim = other ? f.other : f.usual;
  var order = f.order;
  if (other && id != 'AEGI')
    order = switch (id) {
      'SITH' => 'Test the rival healing method. Leave no anchor.',
      'MAND' => 'Claim the old weapons before another clan does.',
      'FORB' => 'Bring our people out before the Door claims them.',
      'VAGA' => 'Get the route log to our client.',
      'NIGH' => 'Shut the opening before it reaches our home.',
      'REDR' => 'Map the perimeter and record every arrival.',
      _ => '${aim.label}. Keep the work within the team.'
    };
  if (id == 'REPU' && day >= 100) {
    wing = 'Imperial command';
    aim = Aim.seize;
    order = 'Seize the site and all transmissions. No private salvage.';
  }
  if (id == 'JEDI' && day >= 100) {
    wing = 'Survivors';
    order = 'Bring the survivors out quietly.';
  }
  if (id == 'HUNT' && day >= 71 && b || id == 'CRIM' && day >= 91 && b) {
    wing = 'Redirected shipment';
    aim = Aim.anchor;
    order = 'Install the buyer’s recovery unit before extraction.';
  }
  final danger = g.tier + (b ? 2 : 0) + (g.night ? 1 : 0);
  final prestige = g.tier + (local ? 2 : 0);
  final market = 1 + g.yieldCount ~/ 2 + (b ? 2 : 0);
  final pressure = switch (id) {
    'NIGH' => local ? 35 : band * 3,
    'ARCA' => g.location == loc(3) ? 36 : band * 4,
    'RUNR' => b ? 8 : 21,
    'HUNT' => b ? 13 + band * 3 : 3,
    'JEDI' => day >= 100 ? -16 : (b ? 18 : 0) + (wound > 50 ? 10 : 0),
    'REPU' => day >= 100
        ? 36
        : day >= 61 && wound > 30
            ? 16
            : 0,
    'SITH' || 'NOCT' => b ? 22 + (wound > 70 ? 10 : 0) : 0,
    'PREC' => b ? 24 : 5,
    'AEGI' || 'REDR' => band * 4,
    'MAND' => local ? 27 : 0,
    'FORB' => b ? 20 : 0,
    _ => band * 2
  };
  final score = (local ? 40 : 0) +
      pressure +
      market * f.profit +
      prestige * f.prestige -
      danger * 2 +
      r.next(18) +
      standing.clamp(-8, 8);
  final pay = ['PREC', 'FORB', 'NIGH'].contains(id)
      ? 0
      : (1 + g.tier) * 100 + f.profit * 35 + (b ? 200 : 0);
  final covert =
      ['NOCT', 'FORB', 'SITH', 'ARCA', 'PREC', 'AEGI'].contains(id) ||
          id == 'JEDI' && day >= 100;
  return Bid(id, wing, order, aim, score, pay, covert);
}

List<Bid> bids(Gate g,
    {bool contracted = false,
    Map<String, int> standing = const {},
    int wound = 43}) {
  final result = <Bid>[];
  for (final id in factions.keys) {
    final b = bidFor(id, g,
        contracted: contracted, standing: standing[id] ?? 0, wound: wound);
    if (b != null) result.add(b);
  }
  result.sort((a, b) =>
      b.score != a.score ? b.score.compareTo(a.score) : a.id.compareTo(b.id));
  return result;
}
