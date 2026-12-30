import 'package:flutter_test/flutter_test.dart';
import 'package:star_gate_runner/core/front.dart';
import 'package:star_gate_runner/core/corellia.dart';

void take(Front f, String id, int choice) {
  f
    ..act('coronet')
    ..act('lead:$id')
    ..act('resolvePort:$choice');
}

void main() {
  test('Coronet jobs are local, witnessed once and replayable', () {
    expect(portJobs.length, 6);
    expect(() => (Front()..act('go:2')).act('coronet'), throwsStateError);
    for (final key in portJobs.keys) {
      for (final i in [0, 1]) {
        final f = Front()..act('go:34');
        final initial = f.credits;
        take(f, key, i);
        expect(f.galaxy.history.last.source, portJobs[key]!.$2);
        expect(f.credits, initial + portJobs[key]!.$4[i].$4);
        final restored = Front.restore(f.save);
        expect(restored.view().sections, f.view().sections);
        restored.act('coronet');
        expect(() => restored.act('lead:$key'), throwsStateError);
      }
    }
  });

  test('Unserviced buoy changes the race and two exhibits reopen bidding', () {
    final f = Front()..act('go:34');
    take(f, 'tolls', 0);
    final before = f.credits;
    take(f, 'race', 1);
    expect(f.credits, before);
    expect(f.note, contains('tow a rival'));
    final h = Front()..act('go:34');
    take(h, 'die', 0);
    take(h, 'tolls', 1);
    final replay = Front.restore(h.save);
    take(replay, 'lease', 0);
    expect(replay.note, contains('open bids'));
    expect(replay.note, contains('+85 cr'));
  });
}
