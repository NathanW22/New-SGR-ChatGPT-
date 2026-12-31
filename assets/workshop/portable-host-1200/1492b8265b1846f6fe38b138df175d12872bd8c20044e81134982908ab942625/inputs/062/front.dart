import 'dart:convert';
import 'dart:math';
import 'gate.dart';
import 'civic.dart';
import 'corellia.dart';
import 'network.dart';
import 'life.dart';
import 'routes.dart';
import 'factions.dart';
export 'gate.dart';

class View {
  final String title, subtitle;
  final List<(String, String)> sections = [];
  final Map<String, String> actions = {};
  View(this.title, this.subtitle);
  void add(String heading, String body) => sections.add((heading, body));
  void action(String command, String text) => actions[command] = text;
}

// A dedicated offline timeline. Versioned command replay avoids serializing
// object pointers and keeps a single source of truth across both clients.
class Front {
  final Galaxy galaxy = Galaxy();
  final timeline = Timeline();

  String selected = 'JEDI001';
  final interventions = <String, String>{
    'JEDI006': 'Lead the Felucia patrol to a remote fungal shelter',
    'JEDI003': 'Move the command post into a hidden canopy refuge',
    'JEDI001': 'Divert the deployment to defend the capital’s evacuation lanes',
    'JEDI002':
        'Bring the evidence to an emergency Senate hearing instead of the arrest',
    'SEN001': 'Arrange evacuation to the Lake Country',
    'JEDI005': 'Reroute the prisoner transport to a Mandalorian safe berth'
  };
  bool canDivert(String id) {
    if (day < 94 || day >= 100 || xp == 0 || timeline.forks.containsKey(id))
      return false;
    if (id == 'JEDI001' && day >= 98 ||
        id == 'JEDI005' && (day != 99 || hour >= 15) ||
        id == 'JEDI002' && day == 99 && hour >= 20) return false;
    return timeline.at(id, day, hour).place == site.name;
  }

  void divert(String id) {
    final cause = interventions[id]!;
    final where = switch (id) {
      'JEDI006' => 'Felucia · fungal shelter',
      'JEDI003' => 'Kashyyyk · hidden canopy',
      'JEDI001' => 'Coruscant · evacuation lanes',
      'JEDI002' => 'Coruscant · Senate hearing',
      'SEN001' => 'Naboo · Lake Country',
      _ => 'Mandalore · protected berth'
    };
    final ids = id == 'JEDI005' ? [id, 'CLONE001', 'SITH003'] : [id];
    for (final key in ids) {
      timeline.change(key, Change(day, hour, 'In transit', cause));
      final arrival = day * 24 + hour + (id == 'SEN001' ? 12 : 1);
      timeline.change(key, Change(arrival ~/ 24, arrival % 24, where, cause));
    }
    note =
        'Route changed for ${ids.map((k) => castNames[k]).join(", ")}. $cause.';
    tick(1);
  }

  final people = <int, Contact>{},
      known = <String>{},
      items = <String>[],
      events = <String>[];
  final records = <int, int>{}, visits = <int, int>{};
  int n = 2,
      hour = 9,
      credits = 300,
      xp = 0,
      health = 100,
      crp = 0,
      room = 0,
      round = 0,
      focus = 3,
      elapsed = 0;
  String page = 'home', note = '', rank = 'E';
  bool bleeding = false, scanned = false, study = false, second = false;
  Hearing? packet;
  int? delivery;
  final delivered = <int>{};
  final recordsOwners = <int, String>{};
  bool get validAudit =>
      recordsOwners[n] == m.official.id && (records[n] ?? 0) > 0;
  bool get eligible =>
      page == 'local' && resident.trust > 0 && resident.sheet == null;
  Map<String, Object> get pitch => {
        'id': resident.id,
        'name': resident.name,
        'work': resident.job,
        'history': resident.memory,
        'site': site.name,
        'issue': m.city.issue,
        'dailyGoal': resident.life.goal(day)
      };
  void elevate() {
    resident.promote('Local source on the supply route', day, hour);
    resident.memory.add('Agreed to track disappearing shipments.');
    note =
        '${resident.name} will keep a record of shipments passing through ${m.city.post}.';
  }

  late Gate gate;
  bool inspecting = false;
  String? bodyLock;
  final salvage = <RecordMap>[];
  Iterable<String> get bodyOptions =>
      site.foes.map((f) => familyBodies[f]!.label).toSet();

  List<Bid> crews = [];
  Bid? sponsor;
  Market get m => galaxy.markets[n]!;
  Site get site => sites[loc(n)]!;
  int get day => galaxy.day;
  Contact get resident => people.putIfAbsent(n, () {
        for (int i = 0;; i++) {
          final c = Contact.local(
              loc(n), m.city.trade, m.city.partners.split(' ').first, i);
          if (c.life.onDuty(9)) return c;
        }
      });
  Iterable<Contact> get friends => people.values.where((c) => c.joined);
  String get time => 'Day $day · ${hour.toString().padLeft(2, '0')}:00';
  String get save => jsonEncode({'version': 1, 'events': events});
  static Front restore(String data) {
    final parsed = jsonDecode(data);
    if (parsed['version'] != 1) throw FormatException('Wrong save version');
    final f = Front();
    for (final action in parsed['events']) {
      f.act(action);
    }
    return f;
  }

  void tick(int hours) {
    hour += hours;
    while (hour >= 24) {
      hour -= 24;
      galaxy.nextDay();
      galaxy.background(n);
      for (final c in people.values) {
        if (c.sheet != null) {
          final local = galaxy.markets[int.parse(c.home.substring(3))]!;
          final income = c.joined ? 0 : local.wage;
          c.sheet!['credits'] =
              max(0, (c.sheet!['credits'] as int) + income - local.price ~/ 4);
        }
      }
    }
  }

  String team(Bid b) =>
      b.covert && !scanned ? 'Unmarked ${b.unit}' : b.name(day);
  void open() {
    round++;
    inspecting = false;
    room = 0;
    elapsed = 0;
    second = false;
    scanned = false;
    sponsor = null;
    focus = 3;
    final seed = keyOf('$n/$day/$round');
    gate = Gate.generate(seed, rank,
        entityType: bodyLock,
        day: day,
        hour: hour,
        location: loc(n),
        bleeding: bleeding,
        black: rank == 'S' &&
            bleeding &&
            ((day == 100 && n == 3 && (hour < 6 || hour >= 18)) ||
                seed % 2000 == 0));
    crews = galaxy.contenders(gate).take(2).toList();
    for (final b in crews) {
      galaxy.fleet[b.id] = galaxy.fleet[b.id]! - galaxy.cost(gate);
      if (!b.covert) known.add(b.id);
    }
    page = 'gate';
  }

  void pass() {
    final winner = crews.firstOrNull;
    final aim = winner?.aim;
    if (aim != null) {
      galaxy.outcome(n, aim);
      note = '${team(winner!)} finished first. ${aim.label}.';
      galaxy.publish(n, note, m.city.post, {});
    } else {
      galaxy.outcome(n, Aim.harvest);
      note = 'The site broke before a team arrived.';
    }
    tick(3);
    page = 'town';
    study = false;
  }

  void fight(String action) {
    final cell = gate.layout[room], boss = room == gate.layout.length - 1;
    final guarded = action == 'counter', use = action == 'relic';
    final tactical = action == 'exploit';
    inspecting = false;
    if (guarded || tactical) focus--;
    if (use) crp += 2;
    final crew = friends.length + (sponsor == null ? 0 : 1);
    final density = gate.tier == 0 ? 0 : crew;
    final risk = 5 +
        gate.tier * 3 +
        (gate.night ? 4 : 0) +
        (gate.bleeding ? 3 : 0) +
        density +
        (boss ? 4 : 0) +
        (second ? 7 : 0);
    final protection = (tactical
            ? 15 - cell.pressure
            : guarded
                ? 10
                : use
                    ? 13
                    : 0) +
        (study ? 3 : 0) +
        min(5, crew) * 2;
    final roll = Draw('${gate.seed}/$room/$second').next(8);
    final loss = max(0, risk + roll - protection);
    health = max(0, health - loss);
    note =
        '${guarded ? cell.hazard.counter : use ? "The relic drinks the impact" : "You force a passage"}. ${cell.hazard.name} costs $loss HP.';
    if (health == 0) {
      note =
          'You fell at ${cell.place}. The crew at ${m.city.post} logged the loss.';
      galaxy.publish(n, note, m.city.post, {});
      galaxy.outcome(n, Aim.harvest);
      for (final c in friends.toList()) {
        c.injuries.add('Injured at ${cell.place}');
        c.joined = false;
      }
      page = 'fallen';
      return;
    }
    if (tactical)
      note =
          'You ${cell.inhabitants.first['dossier']['Encounter']['weakness']}. The formation breaks. You lose $loss HP.';
    cell.resolve(phaseTwo: boss && !second);
    if (boss && !second) {
      second = true;
      return;
    }
    if (boss) {
      page = 'claim';
      return;
    }
    room++;
  }

  void finish(Aim aim) {
    final b = sponsor;
    final paid = b != null && aim == b.aim;
    final amount = paid ? b.pay : 0;
    credits += amount;
    xp += gate.xp;
    final impact = <String, int>{};
    if (b != null) {
      impact[b.id] = paid ? 2 : -2;
      if (paid && ['RUNR', 'ARCA'].contains(b.id))
        impact.addAll({'JEDI': 1, 'REPU': 1});
      if (paid && ['HUNT', 'REDR'].contains(b.id))
        impact.addAll({'SITH': 1, 'NOCT': 1, 'JEDI': -1, 'REPU': -1});
    }
    if (aim == Aim.harvest) {
      items.add(gate.relic);
      impact.addAll({'HUNT': 1, 'HUTT': 1, 'CRIM': 1, 'JEDI': -1, 'RUNR': -1});
    }
    if (aim == Aim.anchor)
      impact.addAll({'AEGI': 1, 'REPU': 1, 'PREC': -1, 'NOCT': -1});
    if (b != null) impact[b.id] = paid ? 2 : -2;
    final witness =
        friends.firstOrNull?.name ?? (crews.isEmpty ? '' : team(crews.first));
    final headline =
        '${site.name} · ${aim.label} at the ${gate.layout.last.place}.';
    if (witness.isNotEmpty) galaxy.publish(n, headline, witness, impact);
    galaxy.outcome(n, aim);
    final cash = gate.yieldCount * m.price;
    credits += cash;
    for (final c in friends) {
      c.memory.add(headline);
      c.trust++;
      c.sheet!['xp'] += gate.xp ~/ 2;
      c.sheet!['credits'] += amount ~/ 4;
    }
    note =
        '$headline +${gate.xp} XP. ${gate.yieldCount} × ${site.material} sold to ${m.city.market} for $cash cr. ${paid ? "Contract paid $amount cr." : b == null ? "Independent clear." : "Sponsor refused payment."} ${aim == Aim.harvest ? "Kept ${gate.relic}." : ""}';
    tick(2);
    study = false;
    page = 'town';
  }

  final portResults = <String, int>{};
  String lead = '';

  void finishLead(int choice) {
    final job = portJobs[lead]!;
    final (_, outcome, faction, pay, hours) = job.$4[choice];
    var message = outcome;
    var earnings = pay;
    if (lead == 'race' && choice == 1 && portResults['tolls'] == 0) {
      message =
          'The unserviced buoy drifts into the shortcut. Bex abandons the lap to tow a rival clear.';
      earnings = 0;
    }
    if (lead == 'lease' &&
        choice == 0 &&
        portResults['tolls'] == 1 &&
        portResults['die'] == 0) {
      message =
          'The union ledger and die trace agree to the second. The chair voids the lease and calls for open bids.';
      earnings += 60;
    }
    portResults[lead] = choice;
    credits += earnings;
    note = '$message +$earnings cr · ${hours}h';
    galaxy.publish(n, message, job.$2, {earnings == 0 ? 'VAGA' : faction: 1});
    tick(hours);
    page = 'town';
  }

  void act(String cmd) {
    if (!(cmd == 'nominate' && eligible) && !view().actions.containsKey(cmd))
      throw StateError('Action unavailable: $cmd');
    events.add(cmd);
    note = '';
    if (cmd == 'coronet') {
      page = 'coronet';
    } else if (cmd.startsWith('lead:')) {
      lead = cmd.substring(5);
      page = 'lead';
    } else if (cmd.startsWith('resolvePort:')) {
      finishLead(int.parse(cmd.split(':').last));
    } else if (cmd.startsWith('cast:')) {
      selected = cmd.substring(5);
      page = 'agenda';
    } else if (cmd.startsWith('divert:')) {
      divert(cmd.substring(7));
    } else if (cmd.startsWith('go:')) {
      if (page != 'home') tick(24);
      n = int.parse(cmd.substring(3));
      bodyLock = null;
      page = 'town';
      study = false;
      visits[n] = (visits[n] ?? 0) + 1;
    } else if (cmd.startsWith('take:')) {
      sponsor = crews[int.parse(cmd.substring(5))];
      page = 'inside';
    } else if (cmd.startsWith('end:')) {
      finish(Aim.values.byName(cmd.substring(4)));
    } else {
      switch (cmd) {
        case 'nominate':
          elevate();
          break;
        case 'carry':
          packet = galaxy.news[n]!.values.lastWhere(
              (h) => h.path.length == 1 && !delivered.contains(h.report.id));
          delivery = m.supplier;
          for (final c in people.values
              .where((c) => c.home == loc(n) && c.sheet != null)) {
            c.memory.add('Certified the archive copy on day $day.');
          }
          note =
              'Signed dispatch packed for ${sites[loc(delivery!)]!.name}. You can take it there by working passage.';
          break;
        case 'deliver':
          final packetHere = packet!;
          galaxy.receive(
              n,
              Hearing(packetHere.report, day, 100, [...packetHere.path, n],
                  'Signed copy'));
          delivered.add(packetHere.report.id);
          packet = null;
          delivery = null;
          credits += 45;
          note = 'The port verified the original record. Courier fee +45 cr.';
          break;
        case 'routes':
          page = 'routes';
          break;
        case 'late':
          tick((94 - day) * 24);
          page = 'town';
          note = 'Day 94. The final deployments are approaching.';
          break;
        case 'signal':
          tick((100 - day) * 24 - hour);
          page = 'routes';
          note = 'Order 66 transmitted. The register records the first hour.';
          break;
        case 'map':
          page = 'map';
          break;
        case 'home':
          page = 'town';
          break;
        case 'news':
          page = 'news';
          break;
        case 'local':
          page = 'local';
          break;
        case 'ledger':
          page = 'ledger';
          break;
        case 'help':
          final c = resident;
          c.memory.add('Day $day · Shared the cost of a missing delivery.');
          c.trust++;
          credits -= 20;
          m.supply += 3;
          tick(1);
          note =
              '“That keeps my shift running. Look at the outgoing manifest.”';
          break;
        case 'recruit':
          resident.promote('Accepted a place on the crew', day, hour);
          resident.joined = true;
          resident.memory.add('Joined at ${m.city.post}.');
          note = '${resident.name} packed the same tools they used on shift.';
          break;
        case 'dismiss':
          resident.joined = false;
          resident.memory.add('Returned to work at home.');
          break;
        case 'inspect':
          tick(1);
          records[n] = m.kickbacks;
          recordsOwners[n] = m.official.id;
          note =
              'The ledger shows ${records[n]} cr missing. The commissioner backs ${factions[m.patron]!.name}.';
          if (resident.trust > 0 && records[n]! > 0) {
            resident.memory.add('Recorded testimony about the diverted funds.');
            resident.promote('Witness in the diversion inquiry', day, hour);
          }
          break;
        case 'audit':
          final cut = m.kickbacks;
          m.sanction();
          note =
              'Audit at ${site.name}. ${m.official.name} returned $cut cr to the public budget.';
          galaxy.publish(n, note, m.city.chamber,
              {m.patron: -1, for (final k in m.city.rivals.split(' ')) k: 1});
          records.remove(n);
          break;
        case 'work':
          credits += m.wage;
          note = 'Shift paid ${m.wage} cr. Local stock rose by two.';
          m.stock += 2;
          tick(6);
          break;
        case 'rest':
          credits -= 15;
          health = 100;
          tick(24 - hour + 9);
          note = 'The morning freight figures are in.';
          break;
        case 'study':
          study = true;
          credits -= 25;
          tick(2);
          note =
              'Field notes give 3 protection against local terrain this expedition.';
          break;
        case 'family':
          final choices = [null, ...bodyOptions];
          bodyLock = choices[(choices.indexOf(bodyLock) + 1) % choices.length];
          break;
        case 'formation':
          inspecting = !inspecting;
          break;
        case 'salvage':
          final item = (gate.guardian['dossier']['Inventory'] as List).last;
          if (item['recoverable'] != true)
            throw StateError('Already recovered');
          item['recoverable'] = false;
          item['possessorId'] = 'runner';
          item['possessor'] = 'Runner';
          item['storage'] = 'Recovered';
          salvage.add(item);
          note = 'Recovered ${item['name']} from ${gate.boss}.';
          break;
        case 'rank':
          rank = ranks[(ranks.indexOf(rank) + 1) % ranks.length];
          break;
        case 'bleed':
          bleeding = !bleeding;
          break;
        case 'wait':
          tick(1);
          break;
        case 'start':
          open();
          break;
        case 'scan':
          scanned = true;
          known.addAll(crews.map((c) => c.id));
          elapsed++;
          tick(1);
          break;
        case 'pass':
          pass();
          break;
        case 'solo':
          page = 'inside';
          break;
        case 'exploit':
        case 'counter':
        case 'push':
        case 'relic':
          fight(cmd);
          break;
        case 'retreat':
          pass();
          break;
        case 'new':
          health = 100;
          crp = 0;
          credits = 300;
          xp = 0;
          items.clear();
          salvage.clear();
          known.clear();
          study = false;
          galaxy.successor();
          records.clear();
          packet = null;
          delivery = null;
          for (final c in people.values) {
            c.trust = 0;
          }
          tick(24);
          page = 'town';
          note = 'A new runner reaches the same outpost.';
          break;
        default:
          throw StateError(cmd);
      }
    }
    for (final c in people.values) {
      c.update(day, hour, loc(n), inside: page == 'inside');
    }
  }

  View view() {
    final v = View(
        page == 'home'
            ? 'Choose a landing'
            : page == 'map'
                ? 'Trade routes'
                : site.name,
        '$time   ·   $credits cr   ·   $health HP   ·   $xp XP   ·   $crp CRP');
    final city = m.city;
    if (note.isNotEmpty) v.add('Field log', note);
    if (page == 'home' || page == 'map') {
      v.add(
          'Gate dispatch',
          page == 'home'
              ? 'Choose a starting port. Work a shift, follow a rumor or take a crew through a gate. This offline timeline starts with a local runner.'
              : 'One day by working passage. Cargo, public accounts and reports move while you travel.');
      if (page == 'map') v.action('home', 'Stay here');
      for (final k in civic.keys)
        if (k != n || page == 'home') v.action('go:$k', sites[loc(k)]!.name);
      return v;
    }
    if (page == 'coronet') {
      v.add('Coronet · shift board',
          'Each job runs once. What you do on one shift can change a later hearing or race.');
      for (final entry in portJobs.entries) {
        if (!portResults.containsKey(entry.key)) {
          v.action('lead:${entry.key}', entry.value.$1);
        } else {
          v.add(entry.value.$1, entry.value.$4[portResults[entry.key]!].$1);
        }
      }
      v.action('home', 'Return to port');
    }
    if (page == 'lead') {
      final job = portJobs[lead]!;
      v.add('${job.$1} · ${job.$2}', job.$3);
      if (lead == 'race' && portResults['tolls'] == 0) {
        v.add('Track warning',
            'The buoy on the inside line missed its service check.');
      }
      if (lead == 'lease') {
        if (portResults['tolls'] == 1)
          v.add('Exhibit A', 'Original union ledger');
        if (portResults['die'] == 0) v.add('Exhibit B', 'Verified die trace');
      }
      for (final (i, option) in job.$4.indexed) {
        v.action('resolvePort:$i', '${option.$1} · ${option.$5}h');
      }
      v.action('coronet', 'Back to the shift board');
    }
    if (page == 'town') {
      if (n == 34) v.action('coronet', 'Coronet · shift board');
      if (packet != null) {
        v.add('Courier job',
            'Deliver the signed record to ${sites[loc(delivery!)]!.name} for 45 cr.');
        if (delivery == n)
          v.action('deliver', 'Hand the record to the outpost');
      }
      v.add(city.chamber, city.issue);
      if (m.damage >= 2)
        v.add(
            'Freight advisory',
            m.damage >= 5
                ? 'Scheduled shipping is suspended. Brokers may still move news.'
                : 'Route damage is slowing deliveries and lifting prices.');
      v.add(city.market,
          '${m.goods} · ${m.price} cr   /   ${m.stock} on hand\nImports from ${sites[loc(m.supplier)]!.name} · ${m.imports} today   /   Wages ${m.wage} cr');
      v.action('start',
          'Approach the $rank gate · ${bleeding ? "bleeding" : "stable"}');
      v.action('local', 'Visit ${city.post}');
      v.action('news', 'Reports & crew · ${galaxy.news[n]!.length}');
      v.action('ledger', 'Government & trade');
      v.action('work', 'Work at ${city.market} · 6h');
      if (!study && credits >= 25)
        v.action('study', 'Study at ${city.college} · 25 cr');
      if (credits >= 15) v.action('rest', 'Rest until tomorrow · 15 cr');
      v.action('map', 'Book passage');
      v.action('routes', 'Timeline lab · spoilers');
      for (final id in interventions.keys)
        if (canDivert(id))
          v.action('divert:$id', 'Intervene · ${interventions[id]}');
      v.action('wait', 'Wait one hour');
      v.action('rank', 'Test rank · $rank ›');
      v.action('family', 'Enemy type · ${bodyLock ?? "Local mix"} ›');
      v.action('bleed', 'Toggle bleed');
    }
    if (page == 'routes') {
      v.add('Timeline lab · behind the scenes',
          'The hourly routines and travel times are SGR estimates. Select a name to inspect today. A recorded diversion takes priority. Test skips advance this save, including trade, rumors and other expeditions.');
      if (day < 94) v.action('late', 'Advance this save to Day 94');
      if (day < 100) v.action('signal', 'Advance to the Order 66 signal');
      v.action('home', 'Return to port');
      for (final e in castNames.entries) v.action('cast:${e.key}', e.value);
    }
    if (page == 'agenda') {
      final p = timeline.at(selected, day, hour);
      v.add(castNames[selected]!, '${p.basis} · ${p.place}\n${p.task}');
      final lines = <String>[];
      Posting? previous;
      for (int i = 0; i < 24; i++) {
        final a = timeline.at(selected, day, i);
        if (previous == null ||
            a.place != previous.place ||
            a.task != previous.task) {
          lines.add(
              '${i.toString().padLeft(2, "0")}:00   ${a.place} · ${a.task}');
        }
        previous = a;
      }
      v.add('Today · until the next listed change', lines.join('\n'));
      if (day >= 100) {
        final signal = timeline.at(selected, 100, 0);
        v.add('Order 66 record',
            '${signal.place} · ${signal.task}\n${signal.basis}');
      }
      v.action('routes', 'All schedules');
      v.action('home', 'Return to port');
    }
    if (page == 'ledger') {
      v.add(city.authority(day),
          'Trade commissioner ${m.official.name} · ${city.chamber}\nPartners · ${city.ties(city.partners, day).join(", ")}\nRivals · ${city.ties(city.rivals, day).join(", ")}');
      v.add('Treasury',
          '${m.funds} cr available · ${m.tax}% tax · ${m.receipts} cr collected today\nGalactic price index ${galaxy.index} · Wound ${galaxy.wound}/100\nRoute damage ${m.damage}/9 · ${m.supply} units of ${galaxy.markets[m.supplier]!.goods} in reserve.');
      if (m.audited) {
        v.add(
            'Oversight', 'An independent auditor now checks public contracts.');
      } else {
        v.action('inspect', 'Compare shipping receipts · 1h');
        if (validAudit) v.action('audit', 'Submit the evidence');
      }
      v.action('home', 'Return to port');
    }
    if (page == 'local') {
      final c = resident;
      v.add(city.post,
          '${c.name} · ${c.job}\n${c.joined ? "Travelling with you" : c.life.activity(day, hour)}\n${c.memory.join("\n")}');
      if (c.joined) {
        v.action('dismiss', 'Release from the crew');
      } else if (c.life.onDuty(hour) || events.lastOrNull == 'help') {
        if (c.trust == 0 && credits >= 20)
          v.action('help', 'Cover a missing delivery · 20 cr');
        if (c.trust > 0) v.action('recruit', 'Invite ${c.name} to join');
      } else {
        v.action('wait', 'Wait one hour');
      }
      if (c.sheet != null) {
        v.add('Recurring contact',
            '${c.sheet!["reason"]} · ${c.life.aspiration}\n${c.life.goal(day)}');
        if (c.joined)
          v.add('Field sheet',
              'Level ${c.sheet!["level"]} · ${c.sheet!["class"]} · ${c.sheet!["perk"]}\n${(c.sheet!["stats"] as Map).entries.map((e) => "${e.key} ${e.value}").join("  ")}\nHP ${c.sheet!["hp"]} · FP ${c.sheet!["fp"]} · Stamina ${c.sheet!["stamina"]}');
      }
      v.action('home', 'Return to port');
    }
    if (page == 'news') {
      if (packet == null &&
          galaxy.news[n]!.values.any(
              (h) => h.path.length == 1 && !delivered.contains(h.report.id))) {
        v.action('carry',
            'Carry a signed report to ${sites[loc(m.supplier)]!.name} · 45 cr');
      }
      v.add(
          'Outpost reports',
          galaxy.news[n]!.isEmpty
              ? 'No reports have reached this post.'
              : galaxy.news[n]!.values
                  .toList()
                  .reversed
                  .map((h) =>
                      'Day ${h.report.day} · ${h.report.source}\n${h.text}\n${h.path.map((i) => sites[loc(i)]!.name).join(" → ")} · ${h.channel} · arrived day ${h.arrived}')
                  .join('\n\n'));
      for (final c in people.values.where((c) => c.sheet != null)) {
        v.add('${c.name} · ${c.joined ? "Crew" : "Contact"}',
            '${c.job} · ${c.sheet!["xp"]} XP · ${c.sheet!["credits"]} cr\n${c.life.aspiration}\n${c.gear.join(", ")}\n${c.injuries.join(", ")}\n${c.memory.join("\n")}');
      }
      for (final k in known)
        v.add(factions[k]!.name,
            'Standing ${galaxy.rep[k] ?? 0} · Attention ${galaxy.attention[k] ?? 0}/4');
      if (salvage.isNotEmpty)
        v.add('Recovered materials',
            salvage.map((i) => '${i['name']} · ${i['grade']}').join('\n'));
      if (items.isNotEmpty) v.add('Relics', items.join('\n'));
      v.action('home', 'Return to port');
    }
    if (page == 'gate') {
      v.add('${gate.rank} · ${site.theme}',
          '${site.air} ${crews.isEmpty ? "Nobody else is visible." : "A ${crews.first.unit} is already moving."}\n${gate.night ? "Night · double yield" : "Daylight"} · ${gate.bleeding ? "Bleeding" : "Stable"}');
      if (gate.reserved) {
        v.add('Restricted site',
            'This breach is reserved for the Day 100 story.');
        v.action('home', 'Leave the cordon');
        return v;
      }
      for (int i = 0; i < crews.length; i++) {
        final b = crews[i];
        v.add(team(b),
            '${b.order}\n${b.pay} cr on delivery${scanned ? "\n${b.wing} · ${b.aim.label}\n${factions[b.id]!.motive}" : ""}');
        v.action('take:$i', 'Accept · ${team(b)}');
      }
      if (!scanned && crews.isNotEmpty)
        v.action('scan', 'Check the equipment and manifests · 1h');
      if (!gate.black || friends.isNotEmpty)
        v.action('solo', 'Enter without a sponsor');
      v.action('pass', 'Stand aside and see who wins');
    }
    if (page == 'inside') {
      final cell = gate.layout[room], boss = room == gate.layout.length - 1;
      v.add('Room ${room + 1} / ${gate.layout.length} · ${cell.place}',
          cell.enemies.join('\n'));
      if (inspecting) {
        for (final npc in cell.inhabitants) {
          final d = npc['dossier'], e = d['Encounter'];
          final gear = (d['Inventory'] as List)
              .where((i) => ['Integrated', 'Equipped'].contains(i['storage']))
              .map((i) => i['name'])
              .join(' · ');
          v.add('${npc['name']} · ${e['role']}',
              '${e['type']} · ${e['signature']}\n${e['tactic']}. Watch for this tell — ${e['tell']}.\nCounter — ${e['weakness']}.${gear.isEmpty ? "" : "\n$gear"}');
        }
        if (focus > 0)
          v.action('exploit',
              'Exploit the formation · ${15 - cell.pressure} protection · 1 focus');
      }
      v.action('formation',
          inspecting ? 'Close field notes' : 'Inspect the enemy formation');
      if (boss)
        v.add(second ? 'The artifact wakes' : 'Guardian',
            '${gate.traits.join(" · ")}\n${gate.abilities.join(" · ")}');
      v.add('Terrain',
          '${cell.hazard.tell}. ${second ? "The room is closing around you." : ""}');
      if (focus > 0)
        v.action('counter', '${cell.hazard.counter} · ${focus} focus left');
      v.action('push', 'Press through and conserve focus');
      if (items.isNotEmpty) v.action('relic', 'Channel ${items.last} · +2 CRP');
      v.action('retreat', 'Withdraw');
    }
    if (page == 'claim') {
      v.add('At the threshold',
          '${gate.relic} rests in the wreckage. ${sponsor == null ? "The choice is yours." : sponsor!.order}');
      if ((gate.guardian['dossier']['Inventory'] as List).last['recoverable'] ==
          true)
        v.action('salvage', 'Recover ${site.material} from the guardian');
      for (final a in {
        Aim.seal,
        Aim.harvest,
        Aim.archive,
        if (sponsor != null) sponsor!.aim
      }) {
        v.action('end:${a.name}', a.label);
      }
    }
    if (page == 'fallen') v.action('new', 'Continue with another test runner');
    return v;
  }
}
