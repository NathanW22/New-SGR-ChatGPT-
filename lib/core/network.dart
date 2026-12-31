import 'dart:math';
import 'gate.dart';
import 'civic.dart';
import 'life.dart';
import 'factions.dart';

// Imports use the named supplier. Prices and ship departures react to stock.
const commerce = <int, (String, int)>{
  1: ('machine tools', 14),
  2: ('water filters', 1),
  3: ('refined alloy', 16),
  4: ('precision crystals', 1),
  5: ('resins', 10),
  6: ('armor plates', 3),
  7: ('ship parts', 2),
  8: ('medicinal fungi', 7),
  9: ('security fittings', 1),
  10: ('industrial solvents', 7),
  11: ('salt fish', 15),
  12: ('survey ceramics', 3),
  13: ('gravity coils', 29),
  14: ('medical packs', 8),
  15: ('grain', 21),
  16: ('factory actuators', 30),
  17: ('field instruments', 2),
  18: ('coolant', 17),
  19: ('rope fiber', 20),
  20: ('structural timber', 15),
  21: ('optical lenses', 4),
  22: ('reclaimed metal', 2),
  23: ('docking seals', 34),
  24: ('navigation data', 12),
  25: ('salvaged components', 6),
  26: ('inhibitor collars', 9),
  29: ('credit processors', 1),
  30: ('industrial plans', 29),
  31: ('fuel additives', 7),
  34: ('hyperdrive mounts', 3),
};

class Market {
  final int n;
  Market(this.n) {
    final r = Draw('market/$n');
    stock = 22 + r.next(28);
    supply = 7 + r.next(10);
    funds = 300 + r.next(600);
    tax = 6 + r.next(13);
    base = 16 + r.next(28);
    capacity = 6 + r.next(5);
    appoint(1);
  }
  late int stock, supply, funds, tax, base, capacity, corruption;
  int damage = 0, kickbacks = 0, receipts = 0, imports = 0, wage = 0, price = 0;
  bool audited = false;
  late String patron;
  late Contact official;
  String get goods => commerce[n]!.$1;
  int get supplier => commerce[n]!.$2;
  Polity get city => civic[n]!;
  void appoint(int day) {
    final r = Draw('cabinet/$n/$day');
    final friends = city.partners.split(' ');
    patron = day >= 100 ? 'REPU' : friends[r.next(friends.length)];
    corruption = r.next(91);
    official = Contact.local(loc(n), 'trade commissioner', patron, day);
    official.promote('Controls public contracts', day, 8);
    official.sheet!['politicalCorruption'] = corruption;
    official.sheet!['patron'] = patron;
  }

  int quote(int index) =>
      max(3, base * (index + 34 - stock.clamp(0, 60) + damage * 5) ~/ 100);
  void sanction() {
    if (audited || kickbacks == 0) throw StateError('Evidence required');
    funds += kickbacks;
    kickbacks = 0;
    corruption = corruption ~/ 4;
    audited = true;
    official.sheet!['politicalCorruption'] = corruption;
    official.memory.add('Contract audit imposed independent oversight.');
  }
}

class Report {
  final int id, origin, day;
  final String fact, source;
  final Map<String, int> impact;
  Report(this.id, this.origin, this.day, this.fact, this.source, this.impact);
}

class Hearing {
  final Report report;
  final int arrived, strength;
  final List<int> path;
  final String channel;
  Hearing(this.report, this.arrived, this.strength, this.path, this.channel);
  String get text =>
      strength >= 65 ? report.fact : 'Unconfirmed · ${report.fact}';
}

class Galaxy {
  final markets = {for (final n in civic.keys) n: Market(n)};
  final news = {for (final n in civic.keys) n: <int, Hearing>{}};
  final fleet = {for (final k in factions.keys) k: 450};
  final rep = <String, int>{}, attention = <String, int>{};
  final learned = <String>{};
  final history = <Report>[];
  int day = 1, index = 100, wound = 43, life = 1;
  final authors = <int, int>{};
  void successor() {
    life++;
    rep.clear();
    attention.clear();
  }

  Galaxy() {
    for (final m in markets.values) {
      m.price = m.quote(index);
      m.wage = 20 + m.capacity;
    }
  }
  void publish(
      int origin, String fact, String witness, Map<String, int> impact) {
    if (witness.trim().isEmpty || !markets.containsKey(origin))
      throw ArgumentError('No witness or origin');
    final r = Report(
        history.length, origin, day, fact, witness, Map.unmodifiable(impact));
    history.add(r);
    authors[r.id] = life;
    receive(origin, Hearing(r, day, 100, [origin], 'Eyewitness'));
  }

  void receive(int world, Hearing h) {
    final box = news[world]!, prev = box[h.report.id];
    if (prev != null && prev.strength >= h.strength) return;
    box[h.report.id] = h;
    if (h.strength < 60 || authors[h.report.id] != life) return;
    final listeners = {
      ...markets[world]!.city.partners.split(' '),
      ...sites[loc(world)]!.locals
    };
    for (final e in h.report.impact.entries) {
      if (!listeners.contains(e.key) || !learned.add('${h.report.id}/${e.key}'))
        continue;
      rep[e.key] = (rep[e.key] ?? 0) + e.value;
      attention[e.key] = min(4, (attention[e.key] ?? 0) + 1);
    }
  }

  void nextDay() {
    day++;
    final routes = <(int, int, String, int)>[];
    // Freight contracts are resolved before rumors move.
    // Phase one uses yesterday's prices and simultaneous shipment reservations.
    final available = {for (final m in markets.values) m.n: m.stock};
    final delta = <int, int>{};
    for (final m in markets.values) {
      if (day == 100 &&
          (m.city.partners.contains('REPU') ||
              m.city.partners.contains('SEPA'))) {
        m.appoint(day);
        m.audited = false;
        m.kickbacks = 0;
      }
      m.imports = 0;
      m.receipts = 0;
    }
    final order = Draw('freight/$day').order(markets.keys.toList());
    for (final n in order) {
      final m = markets[n]!, s = markets[m.supplier]!;
      final rate = max(1, s.price ~/ 9);
      final qty = <int>[
        max(0, 5 - max(m.damage, s.damage)),
        max(0, available[s.n]! - 6),
        max(0, 18 - m.supply),
        m.funds ~/ rate
      ].reduce(min);
      if (qty <= 0) continue;
      available[s.n] = available[s.n]! - qty;
      m.imports = qty;
      m.supply += qty;
      delta[n] = (delta[n] ?? 0) - qty * rate;
      delta[s.n] = (delta[s.n] ?? 0) + qty * rate;
      routes.add((s.n, n, 'Freighter', 13));
      routes.add((n, s.n, 'Returning pilot', 18));
    }
    for (final m in markets.values) {
      m.funds += delta[m.n] ?? 0;
      final inputs = min(4, m.supply);
      m.supply -= inputs;
      final made = max(
          0,
          m.capacity +
              inputs +
              1 -
              m.damage +
              (available[m.n]! < 16 ? 4 : 0) +
              (available[m.n]! > 45 ? -3 : 0) +
              (m.funds < 100 ? -1 : 0));
      final ready = available[m.n]! + made;
      final sold = min(ready, max(2, 8 - (m.price - m.base) ~/ 6));
      m.stock = min(80, ready - sold);
      m.receipts = sold * m.price * m.tax ~/ 100;
      final skim = m.receipts * m.corruption ~/ 220;
      m.kickbacks += skim;
      m.funds += m.receipts - skim + sold;
      final services = min(m.funds, 6 + index ~/ 14);
      m.funds -= services;
      if (services >= 12 && m.damage > 0) m.damage--;
      m.wage = max(2, made * 2 + services ~/ 2 - m.price ~/ 5);
      final tithe = min(m.funds, m.receipts ~/ 10);
      m.funds -= tithe;
      fleet[m.patron] = min(3000, fleet[m.patron]! + tithe);
      m.official.update(day, 8, loc(m.n));
      for (final ally in m.city.partners.split(' ')) {
        if (ally != m.patron && (day < 100 || !['SEPA', 'JEDI'].contains(ally)))
          fleet[ally] = min(3000, fleet[ally]! + sold);
      }
    }
    index = (100 +
            markets.values
                    .fold<int>(0, (a, m) => a + 32 - m.stock + m.damage * 4) ~/
                markets.length)
        .clamp(65, 180);
    for (final m in markets.values) {
      m.price = m.quote(index);
    }
    // Other channels have their own cadence. Only evidence already present at
    // dawn can travel, so iterating a route list cannot cross a galaxy at once.
    if (day.isEven) {
      for (final m in markets.values) {
        if (m.n != 1 && m.city.partners.contains('REPU') && m.funds > 20) {
          routes.add((m.n, 1, 'Dispatch', 7));
          routes.add((1, m.n, 'Dispatch', 7));
        }
      }
    }
    for (final n in [2, 5, 8, 10, 22, 3]) {
      routes.add((n, 7, 'Dockside broker', 26));
      routes.add((7, n, 'Smuggler', 25));
    }
    if (day % 3 == 0) {
      for (final n in [3, 4, 12, 17, 24]) {
        if (n != 12) {
          routes.add((n, 12, 'Archive packet', 9));
          routes.add((12, n, 'Archive packet', 9));
        }
      }
    }
    final dawn = {for (final e in news.entries) e.key: e.value.values.toList()};
    for (final (from, to, channel, loss) in routes) {
      for (final h in dawn[from]!) {
        if (h.path.contains(to) ||
            day - h.report.day > 10 ||
            h.strength - loss < 25) continue;
        final blocked = markets[from]!.corruption > 60 &&
            channel == 'Dispatch' &&
            h.report.fact.contains('Audit');
        if (blocked) continue;
        receive(
            to,
            Hearing(
                h.report, day, h.strength - loss, [...h.path, to], channel));
      }
    }
    for (final inbox in news.values) {
      inbox.removeWhere((_, h) => day - h.arrived > 14);
    }
  }

  // No campaign characters are teleported in. An independent team may
  // finish a job elsewhere. News leaves that port on subsequent departures.
  void background(int playerWorld) {
    if (day % 2 != 0) return;
    final r = Draw('distant/$day'),
        others = markets.keys.where((n) => n != playerWorld).toList();
    final n = others[r.next(others.length)], m = markets[n]!;
    final g = Gate.generate(day * 197 + n, ranks[r.next(5)],
        day: day, hour: 8, location: loc(n), bleeding: r.next(3) == 0);
    final team = contenders(g).firstOrNull;
    if (team == null) return;
    fleet[team.id] = fleet[team.id]! - cost(g);
    outcome(n, team.aim);
    final name = team.covert ? 'An unidentified crew' : team.name(day);
    final record = switch (team.aim) {
      Aim.anchor => 'An anchor is still drawing power from the grid.',
      Aim.harvest => 'Salvage arrived, but the freight route took damage.',
      Aim.archive => 'Survey notes went to ${m.city.college}.',
      Aim.rescue => 'A missing team came home with fresh supplies.',
      Aim.seize => 'Security took custody of the landing site.',
      Aim.seal => 'The route is clear for relief ships.',
      Aim.rite => 'A ritual left the crossing unsafe.',
      Aim.trace => 'A passenger list disappeared from the gate office.'
    };
    publish(n, '$name cleared a ${g.rank} gate on ${g.site.name}. $record',
        m.city.post, {});
  }

  List<Bid> contenders(Gate g) {
    final m = markets[int.parse(g.location.substring(3))]!;
    final paid = m.funds > 500;
    final list = bids(g, contracted: paid, standing: rep, wound: wound)
        .where((b) => fleet[b.id]! >= cost(g))
        .toList();
    int score(Bid b) =>
        b.score +
        (m.patron == b.id ? m.corruption ~/ 4 : 0) +
        (fleet[b.id]! ~/ 100) +
        (m.stock < 15 && b.aim == Aim.rescue ? 16 : 0);
    list.sort((a, b) => score(b) != score(a)
        ? score(b).compareTo(score(a))
        : a.id.compareTo(b.id));
    return list;
  }

  int cost(Gate g) => 25 + g.tier * 22 + (g.bleeding ? 40 : 0);
  void outcome(int n, Aim aim) {
    final m = markets[n]!;
    wound = (wound + aim.wound).clamp(0, 100);
    m.damage = (m.damage + aim.wound).clamp(0, 9);
    if (aim == Aim.harvest) m.stock += 8;
    if (aim == Aim.rescue) m.supply += 6;
    if (aim == Aim.seize) m.funds += 80;
    if (aim == Aim.archive) m.capacity = min(14, m.capacity + 1);
    m.price = m.quote(index);
  }
}
