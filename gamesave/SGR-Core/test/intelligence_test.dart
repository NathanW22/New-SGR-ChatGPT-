import 'package:flutter_test/flutter_test.dart';
import 'package:star_gate_runner/core/scene_brief.dart';

void main() {
  test('Narrator projection separates original evidence from a playback', () {
    final visible = {
      'title': 'Clock drift',
      'location': 'Coronet',
      'stage': 'open',
      'evidence': {
        'recording': {
          'form': 'recording',
          'source': 'relay',
          'reliability': 'unverified',
          'holder': 'Player',
          'claim': 'The bell sounded.'
        }
      },
      'disputes': [
        {
          'issue': 'When?',
          'sources': ['trace', 'recording'],
          'resolved_by': null
        }
      ]
    };
    final text = caseLines({
      'investigations': {
        'm': {
          'public': visible,
          'job': {'finding': 'forgery', 'seed': 'secret'}
        },
        'n': {
          'public': {...visible, 'hidden': true, 'title': 'sealed'}
        }
      }
    }).join(' ');
    expect(text, contains('held by Player'));
    expect(text, contains('Disputed'));
    for (final forbidden in ['original', 'forgery', 'secret', 'sealed']) {
      expect(text, isNot(contains(forbidden)));
    }
    expect(caseLines({}), isEmpty);
  });
}
