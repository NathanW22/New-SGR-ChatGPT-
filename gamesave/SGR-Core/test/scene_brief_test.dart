import 'dart:convert';
import 'package:flutter_test/flutter_test.dart';
import 'package:star_gate_runner/core/scene_brief.dart';

Map snapshot() => {
      'revision': 5,
      'sha256': 'locked',
      'records': {
        'character': {'id': 'pc', 'alive': true},
        'clock_state': {'day': 2, 'turn': 5, 'local_time': '00:39'},
        'context_pack': {
          'loc': 'Platform',
          'choices': ['Deploy a tracking device', 'Call the pilot']
        },
        'missions': {
          'records': [
            {
              'id': 'departure',
              'status': 'active',
              'departure_window_seconds_estimate': 90
            },
            {
              'id': 'meet',
              'location': 'Refinery',
              'status': 'active',
              'meeting': 'Day 2 03:00'
            },
            {
              'id': 'hidden',
              'private': true,
              'status': 'active',
              'location': 'SECRET'
            },
            {'id': 'ended', 'status': 'complete', 'objective': 'DONE'}
          ]
        },
        'social': {
          'promises': {
            'one': {
              'by': 'pc',
              'to': 'masked',
              'terms': 'Return the key',
              'status': 'OPEN',
              'due_turn': 8,
              'due_minute': 2920
            },
            'two': {'by': 'a', 'to': 'b', 'status': 'OPEN', 'terms': 'SECRET'}
          }
        },
        'npcs': {
          'records': [
            {'id': 'masked', 'identity_known': false, 'name': 'SECRET'}
          ]
        },
        'inventory': {
          'items': ['Engineering toolkit']
        },
        'world_sim': {
          'threads': {
            'SECRET': {'status': 'active'}
          }
        },
        'intelligence': {
          'observed': ['Coat'],
          'unresolved': ['Identity'],
          'evidence_custody': 'The courier'
        }
      }
    };

void main() {
  test(
      'Reported windows stay estimates, scheduled meetings have signed offsets',
      () {
    final s = jsonDecode(jsonEncode(snapshot())) as Map;
    final view = decisionBrief(s);
    expect(view['missionNotes'], hasLength(2));
    expect(view['missionNotes'][0]['reportedDepartureEstimateSeconds'], 90);
    expect(view['missionNotes'][1]['minutesUntilMeeting'], 141);
    expect(briefText(view), contains('2h 21m'));
    expect(view['openPromises'].single['minutesUntilDue'], 1);
    final clock = s['records']['clock_state'];
    clock['day'] = 3;
    expect(decisionBrief(s)['missionNotes'][1]['minutesUntilMeeting'], -1299);
    clock['local_time'] = '25:80';
    expect(
        decisionBrief(s)['missionNotes'][1].containsKey('minutesUntilMeeting'),
        false);
  });
  test('Repeated reads preserve the save, unknown identity and thread privacy',
      () {
    final s = jsonDecode(jsonEncode(snapshot())) as Map;
    final before = jsonEncode(s);
    final first = localBrief(s);
    expect(localBrief(s), equals(first));
    expect(first['hostOnly']['activeThreadIds'], ['SECRET']);
    expect(first['player'], decisionBrief(s));
    expect(jsonEncode(first['player']),
        isNot(matches('SECRET|DONE|masked|hidden')));
    expect(jsonEncode(s), before);
  });
  test('Inventory never silently grants a tracker or treats a toolkit as one',
      () {
    final s = jsonDecode(jsonEncode(snapshot())) as Map;
    final items = s['records']['inventory']['items'];
    expect(decisionBrief(s)['gearChecks'].single['inventory'], 'unconfirmed');
    s['records']['inventory']['items'] = <dynamic>[
      ...items,
      {'name': 'Tracker', 'quantity': 0},
      {'name': 'Tracker', 'status': 'lost'}
    ];
    expect(decisionBrief(s)['gearChecks'].single['inventory'], 'unconfirmed');
    s['records']['inventory']['items'].add('Homing beacon');
    expect(decisionBrief(s)['gearChecks'].single['inventory'], 'listed');
    s['records']['context_pack']['action_requirements'] = {
      'Call the pilot': ['Secure communicator']
    };
    expect(decisionBrief(s)['gearChecks'].last['choice'], 2);
    expect(decisionBrief(s)['gearChecks'].last['inventory'], 'unconfirmed');
  });
  test('Interception, active Gate and combat each prevent free scene selection',
      () {
    final s = snapshot(), r = s['records'];
    r['context_pack']['pending_action'] = 'flight-intercept';
    expect(decisionBrief(s)['resolveFirst'], ['flight interception']);
    r['context_pack'].remove('pending_action');
    r['gate_run'] = {'active': true};
    expect(decisionBrief(s)['resolveFirst'], ['active Gate']);
    r.remove('gate_run');
    r['progression'] = {
      'combat': {'opponent': 'SECRET'}
    };
    expect(decisionBrief(s)['resolveFirst'], ['combat']);
  });
}
