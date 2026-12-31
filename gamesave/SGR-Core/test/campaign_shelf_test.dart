import 'dart:io';
import 'dart:convert';
import 'package:flutter_test/flutter_test.dart';
import 'package:star_gate_runner/core/campaign_folder.dart';
import 'package:star_gate_runner/core/campaign_shelf.dart';

void main() {
  test(
      'Stage data only, offline selection checks projections, layout and stale saves',
      () {
    final temp = Directory.systemTemp.createTempSync('shelf-');
    addTearDown(() => temp.deleteSync(recursive: true));
    final source = Directory('${temp.path}/old'),
        root = temp.createTempSync('library');
    expect(
        Process.runSync('python3', ['tools/demo_campaign.py', source.path])
            .exitCode,
        0);
    final dir = Directory('${root.path}/test');
    final result = Process.runSync('python3', [
      '-c',
      'import sys;sys.path.insert(0,"tools");from campaign_handoff import stage_device,Path; stage_device(Path(sys.argv[1]),Path(sys.argv[2]))',
      source.path,
      dir.path
    ]);
    expect(result.exitCode, 0, reason: result.stderr);
    final save = FolderCampaign(dir);
    final original = save.load();
    final card = scanCampaigns(root.path)['test']!;
    expect(card.open().$1, original);
    expect(save.load(), original);
    final ui = save.file('ui/ui_state.json')..createSync(recursive: true);
    final layout = {
      'schema': 1,
      'layout': {'theme': 'new'}
    };
    ui.writeAsStringSync(
        jsonEncode({...layout, 'sha256': campaignDigest(layout)}));
    expect(card.open, throwsFormatException);
    final fresh = CampaignCard.read(dir);
    final lock = save.file('.campaign-write.lock')..createSync();
    expect(fresh.open, throwsFormatException);
    lock.deleteSync();
    final stage = save.file('pending_save_flush.json')
      ..writeAsStringSync('[1]');
    expect(fresh.open, throwsFormatException);
    stage.writeAsStringSync('[]');
    if (!Platform.isWindows) {
      final link = Link('${dir.path}/linked')..createSync(source.path);
      expect(fresh.open, throwsFormatException);
      link.deleteSync();
    }
    save.file('clock_state.json').writeAsStringSync('{}');
    expect(scanCampaigns(root.path)['test'], isNull);
    expect(fresh.open, throwsFormatException);
    expect(FolderCampaign(source).load(), original);
  });
}
