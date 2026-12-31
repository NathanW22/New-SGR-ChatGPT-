import 'dart:io';

import 'exchange.dart' as exchange;
import 'decision.dart' as decision;

/// Portable command dispatcher. Uses the same entry points as the engine.
import 'brief.dart' as brief;
import 'generate.dart' as generate;
import 'story_forge.dart' as story;
import 'campaign_check.dart' as campaign;
import 'contacts.dart' as contacts;
import 'contact_network.dart' as network;
import 'contact_web.dart' as web;
import 'relay.dart' as relay;
import 'verify_update.dart' as update;

Future<void> main(List<String> args) async {
  final rest = args.skip(1).toList();
  switch (args.isEmpty ? '' : args.first) {
    case 'exchange':
      exchange.main(rest);
    case 'decision':
      await decision.main(rest);
    case 'brief':
      brief.main(rest);
    case 'gear':
      final tool =
          File.fromUri(Platform.script.resolve('gear_browser_export.py'));
      final child = await Process.start(
        'python3',
        ['-B', tool.path, '--preview', ...rest],
        mode: ProcessStartMode.inheritStdio,
      );
      exitCode = await child.exitCode;
    case 'generate':
      await generate.main(rest);
    case 'story_forge':
      await story.main(rest);
    case 'campaign_check':
      campaign.main(rest);
    case 'contacts':
      contacts.main(rest);
    case 'contact_network':
      network.main();
    case 'contact_web':
      await web.main();
    case 'relay':
      relay.main(rest);
    case 'verify_update':
      await update.main();
    default:
      throw ArgumentError('Unknown SGR host command');
  }
}
