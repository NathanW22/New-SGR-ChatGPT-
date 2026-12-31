import 'dart:io';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:star_gate_runner/campaign_shelf.dart';
import 'package:star_gate_runner/core/device_exchange.dart';
import 'package:star_gate_runner/core/campaign_folder.dart';
import 'package:star_gate_runner/store.dart';

class _NoSandbox implements Store {
  @override
  dynamic noSuchMethod(Invocation invocation) =>
      throw StateError('No database access');
}

void main() {
  testWidgets(
      'A cancelled or revoked picker never installs a save. Review and export preserve the clock.',
      (t) async {
    t.view.devicePixelRatio = 1;
    t.view.physicalSize = const Size(360, 800);
    addTearDown(t.view.reset);
    final base = Directory.systemTemp.createTempSync('picker-');
    addTearDown(() => base.deleteSync(recursive: true));
    final source = Directory('${base.path}/source'),
        root = base.createTempSync('lib-');
    expect(
        Process.runSync('python3', ['tools/demo_campaign.py', source.path])
            .exitCode,
        0);
    final original = FolderCampaign(source).load(),
        bytes = exportDevice(source);
    const channel = MethodChannel('sgr/device_exchange');
    final messenger =
        TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger;
    var mode = 'cancel';
    File? copy;
    messenger.setMockMethodCallHandler(channel, (call) async {
      final file = File(call.arguments as String);
      if (mode == 'cancel') return false;
      if (mode == 'revoked') throw PlatformException(code: 'access');
      if (call.method == 'open') {
        file.writeAsBytesSync(bytes);
      } else {
        copy = file.copySync('${base.path}/return.sgrsave');
      }
      return true;
    });
    addTearDown(() => messenger.setMockMethodCallHandler(channel, null));
    await t.pumpWidget(
        MaterialApp(home: CampaignShelf(store: _NoSandbox(), root: root.path)));
    Future<void> waitFor(bool Function() ready) async {
      for (var i = 0; i < 160 && !ready(); i++) {
        await t.runAsync(
            () => Future<void>.delayed(const Duration(milliseconds: 50)));
        await t.pump(const Duration(milliseconds: 100));
      }
      expect(ready(), isTrue, reason: mode);
      await t.pump(const Duration(milliseconds: 400));
    }

    Future<void> tap(String label) async {
      final item = find.text(label);
      await waitFor(() => item.evaluate().isNotEmpty);
      await t.ensureVisible(item);
      await t.pump(const Duration(milliseconds: 100));
      await t.tap(item);
      await t.pump();
    }

    for (final action in ['cancel', 'revoked']) {
      mode = action;
      await tap('Import campaign');
      await waitFor(
          () => find.byType(LinearProgressIndicator).evaluate().isEmpty);
      expect(root.listSync(), isEmpty);
    }
    mode = 'choose';
    await tap('Import campaign');
    await tap('Cancel');
    await waitFor(
        () => find.byType(LinearProgressIndicator).evaluate().isEmpty);
    expect(root.listSync(), isEmpty);
    await tap('Import campaign');
    await tap('Add campaign');
    await tap('Export copy');
    await waitFor(() =>
        copy != null &&
        find.byType(LinearProgressIndicator).evaluate().isEmpty);
    final check =
        unpackDevice(copy!.readAsBytesSync(), base.createTempSync('verify-'));
    expect(check.snap, original);
    expect(root.listSync(), hasLength(1));
    expect(t.takeException(), isNull);
  });
}
