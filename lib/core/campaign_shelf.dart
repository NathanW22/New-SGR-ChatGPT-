// SGR native-campaign-1230 • local staged folders, read-only discovery.
import 'dart:convert';
import 'dart:io';
import 'package:path/path.dart' as path;
import 'campaign_folder.dart';

class CampaignCard {
  final Directory folder;
  final String name, when, location, checkpoint;
  final String? layout;
  CampaignCard(this.folder, this.name, this.when, this.location,
      this.checkpoint, this.layout);

  static (JsonMap, JsonMap?) inspect(Directory dir, {bool installed = false}) {
    bool isFolder(Directory d) =>
        FileSystemEntity.typeSync(d.path, followLinks: false) ==
        FileSystemEntityType.directory;
    if (!isFolder(dir.parent) ||
        !isFolder(dir) ||
        dir
            .listSync(recursive: !installed, followLinks: false)
            .any((e) => e is Link)) {
      throw const FormatException('Use a local folder without links.');
    }
    final save = FolderCampaign(dir);
    if (installed &&
        (FileSystemEntity.isLinkSync(save.file('ui/ui_state.json').path) ||
            FileSystemEntity.isLinkSync(save.file('appearance/assets').path))) {
      throw const FormatException('Use local campaign files.');
    }
    if ([if (!installed) 'SGR-Core', '.campaign-write.lock'].any((k) =>
            FileSystemEntity.typeSync(save.file(k).path) !=
            FileSystemEntityType.notFound) ||
        campaignJson(jsonDecode(
                save.file('pending_save_flush.json').readAsStringSync())) !=
            '[]') {
      throw const FormatException('Finish staging the campaign first.');
    }
    final snap = save.load(), ui = save.ui();
    if (ui?['pending'] != null)
      throw const FormatException(
          'Finish pending layout edits before opening.');
    final records = snap['records'] as JsonMap;
    for (final key in [
      ...campaignRecords,
      'appearance',
      'world_sim',
      'social',
      'progression',
      'factions',
      'flight'
    ]) {
      if (records.containsKey(key) &&
          campaignJson(jsonDecode(save.file('$key.json').readAsStringSync())) !=
              campaignJson(records[key])) {
        throw const FormatException(
            'Staged campaign records disagree. Transfer again.');
      }
    }
    return (snap, ui);
  }

  factory CampaignCard.read(Directory dir) {
    final (snap, ui) = inspect(dir);
    final records = snap['records'], clock = records['clock_state'];
    return CampaignCard(
        dir,
        records['character']['name'],
        "Day ${clock['day']} · Turn ${clock['turn']} · ${clock['local_time']}",
        records['context_pack']['loc'],
        snap['sha256'],
        ui?['sha256']);
  }

  (JsonMap, JsonMap?) open() {
    final (snap, ui) = inspect(folder);
    if (snap['sha256'] != checkpoint || ui?['sha256'] != layout) {
      throw const FormatException(
          'Campaign changed. Refresh the campaign list.');
    }
    return (snap, ui);
  }
}

Map<String, CampaignCard?> scanCampaigns(String root) {
  final dir = Directory(root);
  if (FileSystemEntity.typeSync(root, followLinks: false) ==
      FileSystemEntityType.notFound) return {};
  if (FileSystemEntity.typeSync(root, followLinks: false) !=
      FileSystemEntityType.directory) {
    throw const FormatException('Choose a local campaign library.');
  }
  final result = <String, CampaignCard?>{};
  for (final item in dir.listSync(followLinks: false)
    ..sort((a, b) => a.path.compareTo(b.path))) {
    final name = path.basename(item.path);
    if (name.startsWith('.') || item is File) continue;
    try {
      result[name] = item is Directory ? CampaignCard.read(item) : null;
    } on Exception {
      result[name] = null;
    } on TypeError {
      result[name] = null;
    }
  }
  return result;
}
