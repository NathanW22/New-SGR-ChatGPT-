import 'dart:io';
import '../../lib/core/campaign_folder.dart';
import '../../lib/core/campaign_play.dart';

void main(List<String> args) {
  final folder = FolderCampaign(Directory(args.first));
  final original = folder.load();
  final scene = savedScene(original);
  final choices = List<String>.from(scene['choices']);
  for (var i = 0; i < 2; i++) {
    final saved = folder.commitScene(
        expected: original,
        action: choices.first,
        prose: 'A knuckle taps the glass.',
        objective: scene['objective'],
        choices: choices);
    if (saved['revision'] != original['revision'] + 1)
      throw StateError('Duplicate linked decision');
  }
}
