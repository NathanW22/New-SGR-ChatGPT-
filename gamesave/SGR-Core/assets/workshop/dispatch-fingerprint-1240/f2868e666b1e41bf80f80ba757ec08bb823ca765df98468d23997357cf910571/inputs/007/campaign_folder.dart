import 'dart:convert';
import 'dart:io';
import 'social.dart';
import 'narrator_flags.dart' show recordFlags;
import 'progression.dart';
import 'faction_ledger.dart';
import 'flight.dart';
import 'package:crypto/crypto.dart';
import 'package:path/path.dart' as path;

typedef JsonMap = Map<String, dynamic>;
const campaignRecords = [
  'character',
  'inventory',
  'npcs',
  'missions',
  'intelligence',
  'history',
  'clock_state',
  'context_pack',
  'gate_run',
  'save_metadata'
];

void _check(bool valid, String reason) {
  if (!valid) throw FormatException(reason);
}

// The folder protocol uses Python json.dumps(sort_keys=True, ensure_ascii=False,
// indent=2). Unicode keys sort by scalar value rather than UTF-16 code units.
int _compareKeys(String a, String b) {
  final left = a.runes.iterator, right = b.runes.iterator;
  while (left.moveNext()) {
    if (!right.moveNext()) return 1;
    if (left.current != right.current)
      return left.current.compareTo(right.current);
  }
  return right.moveNext() ? -1 : 0;
}

String campaignJson(dynamic value, [String indent = '']) {
  final next = '$indent  ';
  if (value is Map || value is List) {
    final object = value is Map;
    final start = object ? '{' : '[', end = object ? '}' : ']';
    if (value.isEmpty) return '$start$end';
    final lines = <String>[];
    if (object) {
      for (final key in (value.keys.cast<String>().toList()
        ..sort(_compareKeys))) {
        lines.add('$next${jsonEncode(key)}: ${campaignJson(value[key], next)}');
      }
    } else {
      for (final item in value) {
        lines.add('$next${campaignJson(item, next)}');
      }
    }
    return '$start\n${lines.join(",\n")}\n$indent$end';
  }
  if (value is double) {
    _check(value.isFinite, 'Non-finite campaign number');
    if (value.abs() >= 1e16 || value != 0 && value.abs() < 1e-4) {
      final parts = value.toStringAsExponential().split('e');
      final exponent = int.parse(parts.last);
      return '${parts.first}e${exponent < 0 ? "-" : "+"}${exponent.abs().toString().padLeft(2, "0")}';
    }
  }
  return jsonEncode(value);
}

String campaignDigest(dynamic value) =>
    sha256.convert(utf8.encode(campaignJson(value))).toString();

JsonMap _sealed(File f) {
  final raw = jsonDecode(f.readAsStringSync()) as JsonMap;
  final body = {...raw}..remove('sha256');
  _check(raw['schema'] == 1 && raw['sha256'] == campaignDigest(body),
      'Invalid ${path.basename(f.path)} checksum or schema');
  return raw;
}

void validateCampaign(JsonMap data) {
  _check(
      data['revision'] is int &&
          data['revision'] >= 0 &&
          data['actions'] is Map &&
          data['actions'].length == data['revision'],
      'Invalid action ledger');
  final records = data['records'] as JsonMap;
  _check(campaignRecords.every((k) => records[k] is JsonMap),
      'Incomplete campaign');
  final clock = records['clock_state'],
      scene = records['context_pack'],
      pc = records['character'];
  for (final k in ['turn', 'day']) {
    _check(clock[k] is int && clock[k] >= 0, 'Invalid $k');
  }
  for (final k in ['day', 'turn', 'local_time', 'o66']) {
    _check(clock[k] == scene[k], 'Clock disagreement at $k');
  }
  _check(
      pc['id'] is String &&
          pc['id'].isNotEmpty &&
          pc['id'] == scene['character'] &&
          pc['alive'] is bool &&
          scene['loc'] is String &&
          scene['loc'].trim().isNotEmpty,
      'Invalid character or location');
  for (final k in ['vitality', 'force', 'credits']) {
    _check(pc[k] is int && pc[k] >= 0, 'Invalid $k');
    if (k != 'credits')
      _check(
          pc['max_$k'] is int && pc[k] <= pc['max_$k'], '$k exceeds maximum');
  }
  _check(records['history']['events'] is List, 'Missing event history');
  validateFlight(records);
  if (records.containsKey('factions')) {
    validateFactions(records['factions'], pc);
  }
  if (records.containsKey('progression'))
    validateProgression(records['progression'], pc);
  if (records.containsKey('social'))
    validateSocial(records['social'], clock['turn']);
  final gate = records['gate_run'], status = scene['gate'] ?? {};
  _check(gate['active'] == status['active'], 'Inconsistent Gate state');
  if (gate['active'] == true) {
    _check(
        gate['id'] != null &&
            gate['current_room'] >= 1 &&
            gate['current_room'] <= gate['rooms_total'] &&
            ['id', 'current_room', 'rooms_total']
                .every((k) => gate[k] == status[k]),
        'Invalid Gate room');
  }
}

class FolderCampaign {
  final Directory directory;
  FolderCampaign(this.directory);
  File file(String name) => File(path.join(directory.path, name));
  JsonMap load() {
    final obj = _sealed(file('campaign_state.json'));
    validateCampaign(obj);
    return obj;
  }

  JsonMap? ui() {
    final f = file('ui/ui_state.json');
    return f.existsSync() ? _sealed(f) : null;
  }

  void _write(String name, dynamic obj) {
    final target = file(name);
    final temp = directory.createTempSync('.sgr-commit-');
    try {
      final f = File(path.join(temp.path, 'data'));
      f.writeAsStringSync(campaignJson(obj), flush: true);
      f.renameSync(target.path);
    } finally {
      temp.deleteSync(recursive: true);
    }
  }

  /// Only materialize projections in a fresh, isolated exchange directory.
  void projectExchange() {
    final snapshot = load();
    _check(
        !file('pending_save_flush.json').existsSync() &&
            !file('character.json').existsSync(),
        'Stage into an empty campaign folder.');
    _project(snapshot);
  }

  void _project(JsonMap snapshot) {
    final records = snapshot['records'];
    for (final key in [
      ...campaignRecords,
      'appearance',
      'world_sim',
      'social',
      'progression',
      'factions',
      'flight'
    ]) {
      if (records.containsKey(key)) _write('$key.json', records[key]);
    }
    _write('pending_save_flush.json', []);
  }

  /// The native narrative adapter can change only the visible scene, clock
  /// turn and append-only history. Mechanics stay with their owning resolver.
  JsonMap commitScene(
      {required JsonMap expected,
      required String action,
      required String prose,
      required String objective,
      required List<String> choices,
      String? contactId,
      Object? flags,
      RelayOutcome? relay}) {
    _check(
        action.trim().isNotEmpty &&
            prose.trim().isNotEmpty &&
            objective.trim().isNotEmpty,
        'Empty turn');
    _check(
        choices.length == 6 &&
            choices.every((c) => c.trim().isNotEmpty) &&
            choices.map((c) => c.trim().toLowerCase()).toSet().length == 6,
        'Need six different suggestions');
    final lock = file('.campaign-write.lock');
    lock.createSync(exclusive: true);
    try {
      final old = load();
      final pending = file('pending_save_flush.json');
      if (pending.existsSync()) {
        final writes = jsonDecode(pending.readAsStringSync());
        _check(writes is List && writes.isEmpty, 'Unresolved save writes');
      }
      final records = expected['records'] as JsonMap;
      final pc = records['character'];
      final id = 'native-${campaignDigest([expected['sha256'], action])}';
      final clock = {...records['clock_state'] as JsonMap};
      clock['turn']++;
      final context = {
        ...records['context_pack'] as JsonMap,
        'turn': clock['turn'],
        'prose': prose,
        'prose_turn': clock['turn'],
        'objective': objective,
        'choices': choices
      };
      context.remove('scene_cast');
      context.remove('cast_turn');
      context.remove('scene_spoke');
      if (contactId == null) {
        context.remove('action_rules');
        context.remove('action_requirements');
      }
      final history = records['history'] as JsonMap;
      final event = {
        'action_id': id,
        'action': action,
        if (contactId != null) 'contact_id': contactId,
        if (relay != null) 'relay_status': relay.status,
        'event': prose,
        'turn': clock['turn'],
        'day': clock['day'],
        'time': clock['local_time']
      };
      if (relay != null) {
        _check(records['social'] != null && relay.recipient == contactId,
            'Update the linked campaign before attempting a relay.');
      }
      final changes = {
        if (records['social'] != null)
          'social': nativeSocial(records, id, clock['turn'], relay),
        'clock_state': clock,
        'context_pack': context,
        'history': {
          ...history,
          'events': [...history['events'], event]
        }
      };
      final hash = campaignDigest({
        'action_id': id,
        'expected_revision': expected['revision'],
        'records': changes
      });
      if (old['actions'].containsKey(id)) {
        _check(
            old['actions'][id] == hash, 'Retry conflicts with committed turn');
        _project(old);
        return old;
      }
      _check(
          expected['sha256'] == old['sha256'] &&
              campaignDigest(expected) == campaignDigest(old),
          'Campaign changed. Reload the scene.');
      _check(
          pc['alive'] == true &&
              context['pending_action'] == null &&
              records['progression']?['combat'] == null &&
              records['gate_run']['active'] != true,
          'Resolve the existing action or Gate with the campaign host first.');
      _check(
          ui()?['pending'] == null, 'UI edit pending. Apply or cancel first.');
      final next = {
        ...old,
        'revision': old['revision'] + 1,
        'actions': {...old['actions'], id: hash},
        'records': {...records, ...changes}
      }..remove('sha256');
      validateCampaign(next);
      next['sha256'] = campaignDigest(next);
      _write('campaign_previous.json', old);
      _write('campaign_state.json', next);
      final verified = load();
      _check(
          verified['sha256'] == next['sha256'], 'Commit verification failed');
      _project(verified);
      recordFlags(file('narrator_flags.jsonl'), flags,
          turn: clock['turn'],
          day: clock['day'],
          revision: verified['revision']);
      return verified;
    } finally {
      lock.deleteSync();
    }
  }
}
