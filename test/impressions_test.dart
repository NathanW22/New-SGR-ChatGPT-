import 'package:flutter_test/flutter_test.dart';
import 'package:star_gate_runner/core/social.dart';

void main() {
  test('Linked conversations use the resolved stance and hide raw accounts',
      () {
    final r = {
      'character': {'id': 'pc'},
      'social': {
        'actors': {
          'listener': {
            'goal': 'NO_AGENDA',
            'reliability': {},
            'memory': [
              {'code': 'HEARD_ACCOUNT', 'ref': 'receipt'}
            ],
          }
        },
        'events': {
          'origin': {'kind': 'account', 'text': 'private-source'},
          'receipt': {
            'kind': 'receipt',
            'root': 'origin',
            'text': 'private-copy'
          },
        },
        'impressions': {
          'listener': {
            'stance': 'wary',
            'evidence': {
              'deed': 'brutality',
              'basis': 'reported',
              'learned': 2
            },
          }
        },
        'promises': {},
        'reports': {},
      },
    };
    expect(actorBrief(r, 'listener')['memories'], isEmpty);
    expect(conversationDirection(r, 'listener'),
        contains('wary about brutality (reported)'));
    expect(
        conversationDirection(r, 'listener'), isNot(contains('private-copy')));
    expect(socialRows(r, 'listener'), isEmpty);
    expect(actorBrief(r, 'absent').containsKey('impression'), isFalse);
  });
}
