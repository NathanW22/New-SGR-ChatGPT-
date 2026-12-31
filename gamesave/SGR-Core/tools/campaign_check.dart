import 'dart:convert';
import 'dart:io';
import '../lib/core/campaign_folder.dart';
import '../lib/core/campaign_play.dart';

/// Read-only native compatibility probe for an existing folder campaign.
void main(List<String> args) {
  final folder = FolderCampaign(Directory(args.first));
  final current = folder.load();
  final ui = folder.ui();
  final session = {
    'revision': current['revision'],
    'sha256': current['sha256'],
    'scene': savedScene(current),
    'layoutRevision': ui?['revision'],
    if (args.length == 2 && args.last == '--views')
      'views': {
        for (final name in ['intel', 'galaxy', 'missions', 'ship', 'history'])
          name: snapshotMenu(current, ui?['layout'], '/$name')
      }
  };
  stdout.write(jsonEncode(session));
}
