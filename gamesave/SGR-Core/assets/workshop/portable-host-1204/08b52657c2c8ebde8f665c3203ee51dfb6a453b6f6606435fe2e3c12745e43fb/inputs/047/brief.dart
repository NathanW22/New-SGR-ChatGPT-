import '../lib/core/spotlight.dart';
import '../lib/core/campaign_play.dart' show savedScene;
import '../lib/core/story_focus.dart';
import '../lib/core/action_director.dart';
import 'dart:convert';
import 'dart:io';
import '../lib/core/campaign_folder.dart';
import '../lib/core/scene_brief.dart';

void main(List<String> args) {
  if (args.length >= 3 && args[1] == '--story' && args[2].trim().isNotEmpty) {
    final snap = FolderCampaign(Directory(args.first)).load();
    final records = snap['records'];
    final scene = savedScene(snap);
    final links = storyMemories(args[2], records['history']['events']);
    stdout.writeln(jsonEncode({
      'checkpoint': snap['sha256'],
      'action': args[2],
      'contacts': spotlight(snap, args[2], scene['prose'],
          arrivals: args.skip(3).toList()),
      'place': scene['locationId'],
      'objective': scene['objective'],
      if (links.isNotEmpty) 'optionalMemories': links,
      'direction': storyDirection.trim(),
    }));
    return;
  }
  if (args.isEmpty ||
      args.length > 2 ||
      (args.length == 2 && !['--host', '--text'].contains(args.last))) {
    throw const FormatException('Usage: brief SAVE [--host or --text]');
  }
  final root = Directory(args.first);
  final snap = FolderCampaign(root).load();
  if (args.contains('--text')) {
    stdout.writeln(briefText(presentedBrief(snap)));
    return;
  }
  stdout.writeln(
      const JsonEncoder.withIndent('  ').convert(args.contains('--host')
          ? presentedBrief(snap, host: true)
          : {
              'checkpoint': snap['sha256'],
              'revision': snap['revision'],
              'player': presentedBrief(snap),
              'text': briefText(presentedBrief(snap))
            }));
}
