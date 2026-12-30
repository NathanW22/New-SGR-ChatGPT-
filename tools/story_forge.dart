import '../lib/core/action_director.dart';
import 'dart:convert';
import 'dart:io';
import '../lib/core/story_forge.dart';
import '../lib/core/campaign_folder.dart';
import '../lib/core/social.dart';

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
    if (snap != null && args.contains('--host')) {
      result['private']['actionPlan'] = actionPlan(snap, host: true);
      result['private']['sceneBrief'] = presentedBrief(snap, host: true);
    }
    final actor = args.indexOf('--actor');
    if (actor >= 0) {
      if (snap == null ||
          !args.contains('--host') ||
          actor + 1 >= args.length) {
        throw const FormatException(
            'A private actor brief requires --host --save SAVE --actor ID');
      }
      final who = args[actor + 1];
      result['private']['perspective'] = actorBrief(snap['records'], who);
      result['recipe']['actor'] = who;
      final direction = conversationDirection(snap['records'], who);
      result['private']['contact']['nextMove'] = direction;
      result['private']['motifs'] = snap['records']['social']?['motifs'] ?? [];
      result['private']['contact']['limit'] =
          'Use the selected actor’s perspective. Treat reports as hearsay. Reject any proposed role, motive or line that contradicts the saved sheet.';
    }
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
