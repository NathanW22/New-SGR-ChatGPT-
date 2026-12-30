/// Read a private JSON work order on stdin. No save writes.
/// Review the resulting sheet and all new biographies before committing.
import 'dart:convert';
import 'dart:io';
import '../lib/core/npc_compiler.dart';

Future<void> main() async {
  try {
    final job =
        jsonDecode(await stdin.transform(utf8.decoder).join()) as RecordMap;
    final n = job['npc'] as RecordMap;
    final d = n['dossier'] as RecordMap;
    final count = job['knownContacts'] as int?;
    final old = d[ContactWeb.key];
    if (old != null && count != null && old['target'] != count)
      throw const FormatException('Keep the recorded contact count.');
    d[ContactWeb.key] ??=
        ContactWeb.plan(d['Identity']['age'], n['seed'] ?? n['id'], count);
    d[ContactWeb.key] = ContactWeb.realize(n, job['backstory'],
        registry: List<RecordMap>.from(job['registry'] ?? []),
        ties: List<RecordMap>.from(job['ties'] ?? []));
    if (d.containsKey('Inventory')) {
      final inventory = d.remove('Inventory');
      d['Inventory'] = inventory;
    }
    stdout.writeln(jsonEncode(n));
  } catch (e) {
    stderr.writeln('Review required — $e');
    exitCode = 2;
  }
}
