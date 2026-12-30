import 'dart:convert';
import 'dart:io';
import '../lib/core/story_forge.dart';
import '../lib/core/campaign_folder.dart';

Future<void> main(List<String> args) async {
  try {
    if (args.contains('--options')) {
      stdout.writeln(jsonEncode(storyLocks));
      return;
    }
    final save = args.indexOf('--save');
    final snap =
        save < 0 ? null : FolderCampaign(Directory(args[save + 1])).load();
    final input = jsonDecode(await stdin.transform(utf8.decoder).join());
    final result = forge(input, snapshot: snap);
    final data = args.contains('--host')
        ? result
        : args.contains('--npc')
            ? result['bridges']['npc']
            : result['preview'];
    stdout.writeln(const JsonEncoder.withIndent('  ').convert(data));
  } catch (e) {
    stderr.writeln('Story draft rejected. $e');
    exitCode = 2;
  }
}
