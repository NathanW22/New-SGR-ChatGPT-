import 'dart:io';
import 'dart:convert';
import 'dart:typed_data';
import 'package:flutter_test/flutter_test.dart';
import 'package:star_gate_runner/core/campaign_folder.dart';
import 'package:star_gate_runner/core/device_exchange.dart';

void main() {
  late Directory tmp, save, library;
  late File input;
  Directory stage() => tmp.createTempSync('check');
  void advance(Directory dir, String move) {
    final campaign = FolderCampaign(dir);
    final before = campaign.load();
    final scene = before['records']['context_pack'];
    campaign.commitScene(
        expected: before,
        action: move,
        prose: 'A cable snaps loose.',
        objective: 'Check the brake.',
        choices: List<String>.from(scene['choices']));
  }

  Map review([String? approval]) => reviewTransfer(
      (root: library.path, file: input.path, approval: approval));
  setUp(() {
    tmp = Directory.systemTemp.createTempSync('exchange-');
    addTearDown(() => tmp.deleteSync(recursive: true));
    save = Directory('${tmp.path}/demo');
    library = tmp.createTempSync('device-');
    expect(
        Process.runSync('python3', ['tools/demo_campaign.py', save.path])
            .exitCode,
        0);
    input = File('${tmp.path}/new.sgrsave')
      ..writeAsBytesSync(exportDevice(save));
  });
  test(
      'Both hosts agree on acceptance, duplicates, older saves, forks, partial writes and UI edits',
      () {
    final bytes = input.readAsBytesSync();
    final twin = stage();
    unpackDevice(bytes, twin);
    final prior = DeviceState.read(twin);
    advance(twin, 'Inspect');
    advance(save, 'Brace');
    final later = DeviceState.read(save), diverged = DeviceState.read(twin);
    final frames = decodeFrames(bytes);
    final ui = jsonDecode(utf8.decode(frames['ui/ui_state.json']!)) as Map;
    ui.remove('sha256');
    ui['pending'] = {'base': 0};
    ui['sha256'] = campaignDigest(ui);
    frames['ui/ui_state.json'] =
        Uint8List.fromList(utf8.encode(jsonEncode(ui)));
    final rows = jsonDecode(File('test/fixtures/device_exchange.v1.json')
        .readAsStringSync())['rows'];
    expect(rows, hasLength(12));
    for (final row in rows) {
      final incoming = row['direction'] == 'to_device' ? later : diverged;
      final other = row['direction'] == 'to_device' ? diverged : later;
      String outcome() {
        try {
          return switch (row['scenario']) {
            'fresh' => incoming.compare(prior),
            'repeat' => incoming.compare(incoming),
            'stale' => prior.compare(incoming),
            'diverged' => incoming.compare(other),
            'partial' => unpackDevice(
                    Uint8List.sublistView(bytes, 0, bytes.length - 1), stage())
                .compare(prior),
            'pending_edit' =>
              unpackDevice(encodeFrames(frames), stage()).compare(prior),
            _ => throw StateError('Unknown test')
          };
        } on FormatException {
          return 'reject';
        }
      }

      expect(outcome(), row['result'], reason: row['id']);
    }
  });
  test(
      'phone, tablet and PC keep the origin through multiple turns and rollback by retention',
      () {
    final initial = DeviceState.read(save);
    final before = input.readAsBytesSync();
    var report = review();
    expect(report['status'], 'accept');
    expect(library.listSync(), isEmpty);
    final first = review(report['approval']);
    final phone = Directory('${library.path}/${first['folder']}');
    expect(review()['status'], 'unchanged');
    advance(phone, 'Inspect');
    advance(phone, 'Call');
    final tablet = stage();
    unpackDevice(exportDevice(phone), tablet);
    advance(tablet, 'Wait');
    advance(tablet, 'Check');
    final pc = stage();
    unpackDevice(exportDevice(tablet), pc);
    expect(DeviceState.read(pc).compare(initial), 'accept');
    input.writeAsBytesSync(exportDevice(pc));
    report = review();
    expect(report['status'], 'accept');
    final received = review(report['approval']);
    final dir = Directory('${library.path}/${received['folder']}');
    expect(FolderCampaign(dir).load(), FolderCampaign(pc).load());
    expect(FolderCampaign(dir).ui(), FolderCampaign(save).ui());
    expect(DeviceState.read(phone).revision, 2);
    expect(DeviceState.read(dir).revision, 4);
    expect(library.listSync(), hasLength(2));
    input.writeAsBytesSync(before);
    expect(review()['status'], 'hold');
    expect(DeviceState.read(save).hash, initial.hash);
  });
  test('Approval expires after input or local progress changes', () {
    final old = review();
    advance(save, 'Signal');
    input.writeAsBytesSync(exportDevice(save));
    expect(() => review(old['approval']), throwsFormatException);
    expect(library.listSync(), isEmpty);
    final report = review();
    final local = library.createTempSync('concurrent-');
    unpackDevice(exportDevice(save), local);
    advance(local, 'Search');
    expect(() => review(report['approval']), throwsFormatException);
    expect(library.listSync(), hasLength(1));
  });
  test(
      'Unknown members, bad hashes, invalid ancestry, clock drift and locks are rejected',
      () {
    final bytes = input.readAsBytesSync();
    final frames = decodeFrames(bytes);
    expect(() => encodeFrames({...frames, '../SGR.py': bytes}),
        throwsFormatException);
    expect(() => encodeFrames({...frames, 'SGR-Core/host': bytes}),
        throwsFormatException);
    bytes[25] ^= 1;
    expect(() => decodeFrames(bytes), throwsFormatException);
    frames['exchange_origin.json'] = Uint8List.fromList(utf8.encode('{}'));
    expect(() => unpackDevice(encodeFrames(frames), stage()),
        throwsFormatException);
    final lock = File('${save.path}/.campaign-write.lock')..createSync();
    expect(() => exportDevice(save), throwsFormatException);
    lock.deleteSync();
    File('${save.path}/clock_state.json').writeAsStringSync('{}');
    expect(() => exportDevice(save), throwsFormatException);
  });
}
