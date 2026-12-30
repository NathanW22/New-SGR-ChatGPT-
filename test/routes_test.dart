import 'package:flutter_test/flutter_test.dart';
import 'package:star_gate_runner/core/front.dart';
import 'package:star_gate_runner/core/routes.dart';

void main() {
  test(
      'every cast member has a defined state for every hour and no missing IDs',
      () {
    final t = Timeline();
    expect(castNames.keys.toSet(), {...duties.keys, ...retired.keys});
    for (final id in castNames.keys) {
      for (int day = 1; day <= 101; day++) {
        for (int h = 0; h < 24; h++) {
          final p = t.at(id, day, h);
          if (p.task.isEmpty || p.place.isEmpty) fail('$id $day $h');
        }
      }
    }
  });
  test('broadcast placements, prior losses and no resurrection', () {
    final t = Timeline();
    for (final id in ['JEDI005', 'CLONE001', 'SITH003']) {
      expect(t.at(id, 100, 0).place, ship);
    }
    expect(t.at('JEDI001', 100, 0).place, 'Utapau');
    expect(t.at('JEDI003', 100, 0).place, 'Kashyyyk');
    expect(t.at('JEDI006', 100, 0).place, 'Felucia');
    expect(t.at('JEDI006', 100, 1).alive, false);
    for (final id in ['JEDI002', 'SITH002', ...retired.keys]) {
      expect(t.at(id, 100, 0).alive, false);
    }
    expect(
        () =>
            t.change('JEDI002', const Change(100, 0, 'Elsewhere', 'Too late')),
        throwsStateError);
  });
  test('a verified diversion changes the one ship, never unrelated deployments',
      () {
    final f = Front()..act('go:6');
    f.xp = 100;
    f.tick(98 * 24);
    f.act('divert:JEDI005');
    f.act('routes');
    f.act('signal');
    expect(f.day, 100);
    expect(f.hour, 0);
    for (final id in ['JEDI005', 'CLONE001', 'SITH003']) {
      expect(f.timeline.at(id, 100, 0).place, contains('protected berth'));
    }
    expect(f.timeline.at('JEDI001', 100, 0).place, 'Utapau');
  });
  test('loads a diverted life at the signal without resetting history', () {
    final f = Front()
      ..act('go:8')
      ..act('study')
      ..act('start')
      ..act('take:0');
    while (f.page == 'inside') {
      f.act(f.focus > 0 ? 'counter' : 'push');
    }
    f.act('end:seal');
    f.act('routes');
    f.act('late');
    f.act('divert:JEDI006');
    f.act('routes');
    f.act('signal');
    final restored = Front.restore(f.save);
    expect(restored.timeline.at('JEDI006', 101, 6).alive, true);
    expect(restored.timeline.at('JEDI006', 100, 0).place, contains('shelter'));
    expect(restored.day, 100);
    expect(restored.galaxy.index, f.galaxy.index);
  });
}
