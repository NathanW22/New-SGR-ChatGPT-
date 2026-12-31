import 'dart:convert';
import 'package:flutter_test/flutter_test.dart';
import 'package:star_gate_runner/core/civic.dart';
import 'package:star_gate_runner/core/front.dart';
import 'package:star_gate_runner/core/story_forge.dart';

void main() {
  test(
      'Every story proposal retains linked clues, missions, dialogue and authority on replay',
      () {
    for (final site in storyLocks['case']!) {
      for (final seed in ['118', 'reopen']) {
        final draft = forge({
          'seed': seed,
          'locks': {'case': site, 'voice': 'wry'}
        });
        final recipe = draft['recipe'];
        final saved = jsonDecode(jsonEncode(recipe['request']));
        expect(forge(saved), equals(draft));
        expect(recipe['source'], contains('lib/core/story_bank.dart'));
        final preview = draft['preview'], hidden = draft['private'];
        final bridge = draft['bridges'];
        final thread = bridge['world_updates']['register'].single;
        expect(thread['id'], draft['id']);
        expect(thread['location'], preview['location']);
        expect(thread['faction'], hidden['pressure']['proposedAuthority']);
        expect(thread['stages'], hidden['pressure']['stages']);
        expect(bridge['npc']['locationName'], thread['location']);
        expect(hidden['contact']['sample'], isNotEmpty);
        expect(hidden['mission']['ask'], preview['objective']);
        expect(hidden['evidence']['lead'], hidden['place']['focus']);
        expect(hidden['evidence']['independentChecks'], isNotEmpty);
        expect(hidden['aftermath']['callback'],
            contains(hidden['evidence']['lead']));
        expect(jsonEncode(preview),
            isNot(contains(hidden['evidence']['hypothesis'])));
        expect(draft['fields']['voice'], 'wry');
      }
    }
  });

  test(
      'Market help confers eligibility, nomination and recruitment are separate decisions',
      () {
    for (final port in civic.keys) {
      final game = Front()
        ..act('go:$port')
        ..act('local');
      final id = game.resident.id;
      final credits = game.credits, supply = game.m.supply;
      expect(game.eligible, isFalse);
      game.act('help');
      expect(game.eligible, isTrue);
      expect(game.credits, credits - 20);
      expect(game.m.supply, supply + 3);
      final copy = Front.restore(game.save);
      expect(copy.resident.id, id);
      expect(copy.resident.sheet, isNull);
      expect(copy.eligible, isTrue);
      expect(copy.m.price, game.m.price);
      expect(copy.resident.memory, game.resident.memory);
      copy.act('nominate');
      expect(copy.eligible, isFalse);
      expect(copy.resident.sheet, isNotNull);
      expect(copy.resident.joined, isFalse);
      expect(() => copy.act('nominate'), throwsStateError);
      final contact = Front.restore(copy.save);
      expect(contact.resident.sheet, copy.resident.sheet);
      // A nomination can coincide with a shift ending. Honor the duty window.
      for (var h = 0;
          h < 24 && !contact.view().actions.containsKey('recruit');
          h++) {
        expect(contact.view().actions, contains('wait'));
        contact.act('wait');
      }
      contact.act('recruit');
      final crew = Front.restore(contact.save);
      expect(crew.resident.joined, isTrue);
      expect(crew.resident.id, id);
      expect(crew.resident.trust, contact.resident.trust);
      expect(crew.resident.sheet, contact.resident.sheet);
      expect(crew.credits, copy.credits);
      expect(game.resident.sheet, isNull);
    }
  });
}
