import '../lib/core/creation_preview.dart';
import '../lib/core/generator_contract.dart';
import '../lib/core/gate_dossier.dart';
import 'dart:convert';
import 'dart:io';
import '../lib/core/gate.dart';
import '../lib/core/gear_tables.dart';
import '../lib/core/generation.dart';

/// Trusted local preview. Reads JSON from stdin and never touches a save.
Future<void> main(List<String> args) async {
  try {
    if (args.contains('--portrait-options')) {
      stdout.writeln(jsonEncode({
        'references': [for (final r in portraitPalette) r.first],
        'slots': portraitKeys,
        'demeanor': moods
      }));
      return;
    }
    if (args.contains('--options')) {
      stdout.writeln(jsonEncode({
        ...options(null),
        'generatorVersion': generatorVersion,
        'labelLocks': labelLocks
      }));
      return;
    }
    final input =
        jsonDecode(await stdin.transform(utf8.decoder).join()) as RecordMap;
    if (args.contains('--creation')) {
      stdout.writeln(jsonEncode(creationPreview(input)));
      return;
    }
    if (input.containsKey('generatorVersion'))
      throw const FormatException('Put generatorVersion inside request.');
    final request = input['request'] as RecordMap;
    final location = request['locationId'] as String;
    final residents = List<RecordMap>.from(input['residents'] ?? []);
    final name = sites[location]?.name ?? input['locationName'];
    if (name is! String || name.trim().isEmpty)
      throw const FormatException(
          'Provide a locationName for a non-Gate location');
    if (request['gateRequest'] != null) {
      await GearTables.load((name) => File.fromUri(
              Uri.base.resolveUri(Platform.script).resolve('../' + name))
          .readAsString());
    }
    final batch = GenerationBatch.compile(request,
        location: location,
        allowPortraitLocks: args.contains('--engine'),
        locationName: name,
        day: input['day'],
        hour: input['hour'],
        turn: input['turn'],
        residents: residents,
        history: List<String>.from(input['committedProse'] ?? []),
        knownNames: [
          for (final n in residents)
            if (n['name'] is String) n['name'],
          ...List<String>.from(input['knownNames'] ?? [])
        ],
        hasGate: input['hasGate'] == true);
    final result = args.contains('--dossier')
        ? gateDossier(batch.gate!, subject: input['subject'])
        : args.contains('--engine')
            ? {
                'private': true,
                if (request.containsKey('generatorVersion'))
                  'generation': {
                    'version': generatorVersion,
                    'drawPolicy': 'legacy-keyed-v1',
                    if (batch.gate != null) 'gearSource': GearTables.revision,
                  },
                'npcs': batch.npcs,
                'gate': batch.gate,
                'proposals': [
                  for (final r in batch.repairs)
                    {'sheet': r.after, 'added': r.added}
                ]
              }
            : batch.publicView;
    stdout.writeln(const JsonEncoder.withIndent('  ').convert(result));
  } catch (e) {
    stderr.writeln('Generation rejected — $e');
    exitCode = 2;
  }
}
