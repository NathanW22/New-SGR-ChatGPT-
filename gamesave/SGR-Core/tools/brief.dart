import '../lib/core/action_director.dart';
import 'dart:convert';
import 'dart:io';
import '../lib/core/campaign_folder.dart';
import '../lib/core/scene_brief.dart';

void main(List<String> args) {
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
