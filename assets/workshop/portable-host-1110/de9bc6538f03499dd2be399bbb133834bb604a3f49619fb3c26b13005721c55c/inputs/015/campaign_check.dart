import 'dart:convert';
import 'dart:io';
import '../lib/core/campaign_folder.dart';
import '../lib/core/campaign_play.dart';

/// Read-only native compatibility probe for an existing folder campaign.
void main(List<String> args) {
  final folder = FolderCampaign(Directory(args.single));
  final current = folder.load();
  final session = {
    'revision': current['revision'],
    'sha256': current['sha256'],
    'scene': savedScene(current),
    'layoutRevision': folder.ui()?['revision']
  };
  stdout.write(jsonEncode(session));
}
