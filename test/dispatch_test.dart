import 'dart:io';
import 'dart:convert';
import 'package:flutter_test/flutter_test.dart';
import 'package:star_gate_runner/core/front.dart';
import 'package:star_gate_runner/core/civic.dart';
import 'package:star_gate_runner/core/life.dart';
import 'package:star_gate_runner/core/network.dart';
import 'package:star_gate_runner/core/factions.dart';

void main() {
  final source = jsonDecode(File('assets/seed.json').readAsStringSync());
  test('every roster entry has 24 hours, purpose and stable shifts', () {
    for (final row in source['npcs']) {
      final l = Life.fromRow(row);
      expect(l.aspiration, isNotEmpty);
      for (var h = 0; h < 24; h++) {
        expect(l.activity(1, h), isNotEmpty);
        expect(l.brief(100, h), equals(Life.fromRow(row).brief(100, h)));
      }
    }
  });
  test(
      'all planets and hosted settings have trade, politics and unique materials',
      () {
    for (final row in source['locations']) {
      if (row['type'] == 'Planet')
        expect(sites.containsKey(row['location_id']), true);
    }
    expect(civic.keys.toSet(), commerce.keys.toSet());
    expect(sites.keys.toSet(), civic.keys.map(loc).toSet());
    expect(sites.values.map((s) => s.material).toSet().length, sites.length);
    expect(sites.values.map((s) => s.relic).toSet().length, sites.length);
    for (final n in civic.keys) {
      final m = Market(n);
      expect(needed(m), isTrue);
      expect(civic.containsKey(m.supplier), true);
      final f = Front()
        ..act('go:$n')
        ..act('local');
      expect(f.resident.life.onDuty(9), true);
    }
  });
  test(
      '648 local combinations retain enemy families, scale and double night yield',
      () {
    for (final k in sites.keys) {
      for (final rank in ranks) {
        for (final b in [true, false]) {
          for (final h in [8, 21]) {
            final g =
                Gate.generate(42, rank, location: k, bleeding: b, hour: h);
            expect(g.layout.length, inInclusiveRange(4, 6));
            expect(g.layout.last.enemies.single, contains(g.boss));
            for (final room in g.layout) {
              expect(g.site.rooms, contains(room.place));
              expect(g.site.hazards, contains(room.hazard));
              for (final enemy in room.enemies) {
                expect(g.site.foes.contains(enemy.split(' · ').last), true);
              }
            }
            if (h == 21)
              expect(g.xp,
                  2 * Gate.generate(42, rank, location: k, bleeding: b).xp);
          }
        }
      }
    }
  });
  test(
      'special story site, fallen government, paid bleeders and hidden operational orders',
      () {
    expect(factions.length, 24);
    expect(
        factions.keys, containsAll(['MERG', 'EXIL', 'SHBR', 'WAYF', 'SHCO']));
    final g = Gate.generate(12, 'S',
        bleeding: true, hour: 22, day: 100, location: loc(3), black: true);
    expect(bids(g), isEmpty);
    final h = Gate.generate(3, 'A', bleeding: true, day: 95);
    expect(bidFor('RUNR', h), isNull);
    expect(bidFor('RUNR', h, contracted: true), isNotNull);
    expect(bidFor('AEGI', h)!.aim, Aim.anchor);
    expect(bidFor('AEGI', h)!.order, contains('containment'));
    expect(bidFor('AEGI', h)!.order, contains('Bring them in alive'));
    expect(bidFor('SEPA', Gate.generate(4, 'E', day: 100)), isNull);
    expect(bidFor('REPU', Gate.generate(4, 'E', day: 100))!.aim, Aim.seize);
    expect(bidFor('NIGH', Gate.generate(4, 'E', day: 5)), isNull);
  });
  test('recruiting keeps the original life and all its evidence', () {
    final c = Contact.local(loc(2), 'mechanic', 'VAGA', 1);
    c.injuries.add('Old burn');
    c.memory.add('Saved a pilot');
    c.promote('Witness', 4, 10);
    final original = c.sheet;
    c.promote('Recruit', 6, 8);
    expect(identical(c.sheet, original), true);
    expect(c.sheet!['schedule'], hasLength(24));
    expect(c.sheet!['stats'], hasLength(8));
    expect(c.sheet!['injuries'], contains('Old burn'));
  });
  test('rumors take one hop per day and cannot farm standing', () {
    final g = Galaxy();
    g.publish(2, 'Found the stolen shipment', 'Mira', {'HUTT': 1, 'CRIM': -1});
    expect(g.news[7], isEmpty);
    expect(g.rep['CRIM'], null);
    g.nextDay();
    expect(g.news[7]![0]!.path, [2, 7]);
    expect(g.rep['CRIM'], -1);
    expect(g.news[8], isEmpty);
    g.nextDay();
    expect(g.news[8]![0]!.path, [2, 7, 8]);
    expect(g.rep['CRIM'], -1);
    expect(() => g.publish(2, 'No source', '', {}), throwsArgumentError);
    for (int i = 0; i < 30; i++) {
      g.nextDay();
    }
    expect(g.news[7], isEmpty);
    expect(g.history, hasLength(1));
  });
  test('disrupted imports stop the associated report and wages respond', () {
    final g = Galaxy(), normal = Galaxy();
    g.markets[17]!.damage = 8;
    g.publish(17, 'Missing', 'Dockhand', {});
    g.nextDay();
    normal.nextDay();
    expect(g.markets[18]!.imports, 0);
    expect(g.news[18], isEmpty);
    expect(g.markets[17]!.wage, lessThan(normal.markets[17]!.wage));
  });
  test('witness promotion, evidence and recovery occur once', () {
    final f = Front()
      ..act('go:2')
      ..act('local')
      ..act('help')
      ..act('home')
      ..act('rest')
      ..act('ledger')
      ..act('inspect');
    expect(f.resident.sheet, isNotNull);
    expect(f.resident.joined, false);
    final old = f.m.funds, amount = f.m.kickbacks;
    f.act('audit');
    expect(f.m.funds, old + amount);
    expect(() => f.act('audit'), throwsStateError);
  });
  test('suppressed dispatch cannot jump from an isolated port', () {
    final g = Galaxy();
    final p = g.markets[14]!;
    p.corruption = 89;
    p.damage = 8;
    g.publish(14, 'Audit of the accounts', 'Dock clerk', {'REPU': 1});
    g.nextDay();
    expect(g.news[1], isEmpty);
    p.corruption = 0;
    g.nextDay();
    g.nextDay();
    expect(g.news[1]![0]!.channel, 'Dispatch');
  });
  test('courier handoff cannot pay twice, or give old fame to a successor', () {
    final f = Front()..act('go:2');
    f.galaxy.publish(2, 'Evidence', 'Dock worker', {'REPU': 2});
    f.act('news');
    f.act('carry');
    f.act('home');
    f.galaxy.successor();
    f.act('map');
    f.act('go:1');
    f.act('deliver');
    expect(f.credits, 345);
    expect(f.galaxy.rep, isEmpty);
    expect(() => f.act('deliver'), throwsStateError);
  });
  test('narrator nomination never rewrites a contact or requires a second call',
      () {
    final f = Front()
      ..act('go:2')
      ..act('local');
    expect(() => f.act('nominate'), throwsStateError);
    f.act('help');
    f.act('nominate');
    expect(f.resident.joined, false);
    expect(Front.restore(f.save).resident.sheet, equals(f.resident.sheet));
  });
  test('long skips maintain positive stocks and public balances', () {
    final g = Galaxy();
    for (int i = 0; i < 150; i++) {
      g.nextDay();
      for (final m in g.markets.values) {
        expect(
            [m.stock, m.funds, m.supply, m.price, m.wage].every((x) => x >= 0),
            true);
      }
      expect(
          g.markets.values.where((m) => m.imports > 0).length, greaterThan(15));
    }
  });
  test('save mid-gate, resume, settle once and replay identically', () {
    final f = Front()
      ..act('go:2')
      ..act('local')
      ..act('help')
      ..act('recruit')
      ..act('home')
      ..act('study')
      ..act('start')
      ..act('scan')
      ..act('take:0');
    final other = Front.restore(f.save);
    for (final game in [other, f]) {
      while (game.page == 'inside') {
        game.act(game.focus > 0 ? 'counter' : 'push');
      }
      game.act('end:harvest');
      expect(game.items, hasLength(1));
      expect(game.xp, greaterThan(0));
      expect(() => game.act('end:harvest'), throwsStateError);
    }
    expect(other.save, f.save);
    expect(other.view().sections, f.view().sections);
  });
}

bool needed(Market m) => [
      m.city.government,
      m.city.chamber,
      m.city.college,
      m.city.post,
      m.city.market,
      m.goods
    ].every((s) => s.isNotEmpty);
