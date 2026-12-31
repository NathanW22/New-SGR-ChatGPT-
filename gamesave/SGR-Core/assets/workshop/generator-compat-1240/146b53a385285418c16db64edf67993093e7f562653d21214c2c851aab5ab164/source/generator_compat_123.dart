// SGR 1.23.0 • generator-compat • established 1.22.1 draws.
// Run this file against the pinned baseline first. Never refresh the digest
// to hide a changed draw. A new draw policy requires another version.
import 'dart:io';
import 'dart:convert';
import 'package:crypto/crypto.dart';
import '../lib/core/class_options.dart';
import '../lib/core/gate.dart';
import '../lib/core/gear_tables.dart';

String signature(Object o) =>
    sha256.convert(utf8.encode(jsonEncode(o))).toString();
Future<Map<String, dynamic>> baseline() async {
  await GearTables.load((file) => File(file).readAsString());
  if (!GearTables.loaded) throw StateError('Missing gear');
  final rows = <Map<String, dynamic>>[];
  final people = <String>[], gates = <String>[];
  for (final id in classNames.keys.toList()..sort()) {
    final locks = {'classId': id};
    final allowed = catalog.keys.where((k) => occupations(k, locks).isNotEmpty);
    for (final valid in [true, false]) {
      final faction = valid
          ? allowed.first
          : catalog.keys.firstWhere((k) => !allowed.contains(k));
      final key = 'GC${(rows.length + 1).toString().padLeft(3, '0')}';
      rows.add({
        'id': key,
        'class_id': id,
        'faction': faction,
        'legacy_name': classNames[id],
        'scenario': valid ? 'legacy' : 'conflict',
        'result': valid ? 'match' : 'reject'
      });
      if (valid)
        people.add(signature(NpcCompiler.generate(key,
            location: 'Pier',
            reason: 'Permit review',
            locks: {...locks, 'faction': faction})));
    }
  }
  for (final site in sites.keys) {
    for (final rank in ranks) {
      gates.add(signature(
          Gate.generate(371, rank, day: 3, hour: 17, location: site).toJson()));
    }
  }
  return {
    'schema': 'generator.compat.v1',
    'baseline': '1.22.1',
    'rows': rows,
    'profiles': signature(people),
    'gates': signature(gates),
    'gate_count': gates.length
  };
}

Future<void> main(List<String> args) async {
  final body =
      const JsonEncoder.withIndent('  ').convert(await baseline()) + '\n';
  if (args.length == 1 && args.single == '--verify') {
    if (File('test/fixtures/generator_compat.v1.json').readAsStringSync() !=
        body) throw StateError('Review incompatible generation changes');
  } else {
    stdout.write(body);
  }
}
