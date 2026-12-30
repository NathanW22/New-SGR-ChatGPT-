import 'dart:convert';
import 'package:flutter_test/flutter_test.dart';
import 'package:star_gate_runner/core/action_director.dart';
import 'package:star_gate_runner/core/campaign_play.dart';

Map<String, dynamic> sample() => {
      'revision': 4,
      'sha256': 'A',
      'records': {
        'character': {'id': 'pc', 'credits': 19, 'alive': true},
        'clock_state': {'day': 2, 'turn': 4, 'local_time': '00:39', 'o66': 1},
        'history': {
          'events': [
            {'action_id': 'host-event-1', 'private': true}
          ]
        },
        'inventory': {
          'items': [
            {'name': 'Tracker', 'quantity': 0},
            'Key'
          ]
        },
        'npcs': {
          'records': [
            {'id': 'a', 'location': 'Dock', 'alive': false},
            {'id': 'b', 'location': 'Hall'}
          ]
        },
        'missions': {
          'records': [
            {'id': 'm1', 'status': 'active', 'meeting': 'Day 2 01:00'},
            {
              'id': 'shadow',
              'status': 'active',
              'private': true,
              'objective': 'classified'
            }
          ]
        },
        'context_pack': {
          'loc': 'Dock',
          'choices': [
            'Wait',
            'Watch',
            'Ask',
            'Inspect',
            'Plant a tracker',
            'Look',
            'Check lock'
          ],
          'action_requirements': {
            'Check lock': ['Key']
          }
        }
      }
    };
void main() {
  test('spare replaces blocked equipment and does not move adjacent buttons',
      () {
    final s = sample(), before = jsonEncode(s);
    final p = actionPlan(s);
    expect(p['choices'],
        ['Wait', 'Watch', 'Ask', 'Inspect', 'Check lock', 'Look']);
    expect(savedScene(s)['choices'], p['choices']);
    expect(actionPlan(s, writeIn: ' PLANT a tracker! ')['writeIn'], isNull);
    expect(actionPlan(s, writeIn: 'Try the other side')['writeIn']['label'],
        'Try the other side');
    expect(jsonEncode(p), isNot(contains('host-event-1')));
    expect(jsonEncode(p), isNot(contains('classified')));
    expect(actionPlan(s, host: true)['hostOnly']['eventIds'],
        contains('host-event-1'));
    expect(jsonEncode(s), before);
  });
  test('stable ties and dated offers outside the first six', () {
    final s = sample(), c = s['records']['context_pack'];
    c['choices'].add('Hurry');
    c['action_rules'] = {
      'Watch': {'expires': 'Day 2 00:50'},
      'Look': {'expires': 'Day 2 00:50'},
      'Hurry': {'mission_id': 'm1', 'minutes': 21},
      'Wait': {'location': 'Elsewhere'},
      'Ask': {'actor_id': 'a'},
      'Inspect': {'actor_id': 'b'},
      'Check lock': {'credits': 20}
    };
    final p = actionPlan(s);
    expect(p['choices'].take(3), ['Hurry', 'Watch', 'Look']);
    expect(p['choices'].toSet().length, 6);
    expect(p, actionPlan(s));
    for (final x in ['Wait', 'Ask', 'Inspect', 'Check lock']) {
      expect(p['choices'], isNot(contains(x)));
    }
    s['records']['clock_state']['local_time'] = '00:51';
    expect(actionPlan(s)['choices'], isNot(contains('Hurry')));
    expect(actionPlan(s)['choices'], isNot(contains('Watch')));
  });
  test('malformed costs, missing berth, closed promise and bad deadlines', () {
    final s = sample();
    s['records']['context_pack']['action_rules'] = {
      'Wait': {'minutes': -1},
      'Ask': {'promise_id': 'gone'},
      'Inspect': {'resolver': 'flight', 'lane': 'standard', 'to': 'Port'},
      'Look': {'expires': 'tomorrow'},
      'Watch': {'private': true},
      'Check lock': {'minutes': 1440}
    };
    expect(actionPlan(s, host: true)['hostOnly']['rejected'], hasLength(7));
    expect(actionPlan(s)['choices'].toSet(), hasLength(6));
  });
  test('interrupts supersede ordinary choices without inventing gear', () {
    final s = sample(), r = s['records'];
    r['gate_run'] = {'active': true};
    expect(actionPlan(s)['mode'], 'gate');
    r['gate_run']['active'] = false;
    r['progression'] = {
      'combat': {'foe': 'unknown'}
    };
    final p = actionPlan(s, writeIn: 'Leave the system');
    expect(p['writeIn']['resolver'], 'review');
    expect(p['choices'].length, 6);
    expect(p['choices'], isNot(contains('Watch')));
    expect(jsonEncode(p), isNot(contains('unknown')));
    r['character']['alive'] = false;
    expect(actionPlan(s)['choices'], isEmpty);
  });
}
