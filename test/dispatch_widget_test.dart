import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';
import 'package:star_gate_runner/dispatch.dart';
import 'package:star_gate_runner/store.dart';
import 'package:star_gate_runner/main.dart' show Sgr;

void main() {
  testWidgets('mobile offline board opens, saves and resumes on SQLite',
      (tester) async {
    expect(const Sgr(), isA<Widget>());
    tester.view.physicalSize = const Size(390, 844);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    sqfliteFfiInit();
    final db = await tester
        .runAsync(() => databaseFactoryFfi.openDatabase(inMemoryDatabasePath));
    final store = Store(db!);
    Future<void> open() async {
      await tester
          .pumpWidget(MaterialApp(home: Dispatch(store: Future.value(store))));
      await tester.runAsync(() async {
        await Future<void>.delayed(const Duration(milliseconds: 180));
      });
      await tester.pumpAndSettle();
    }

    await open();
    await tester.tap(find.text('Tatooine'));
    await tester.runAsync(() async {
      await Future<void>.delayed(const Duration(milliseconds: 180));
    });
    await tester.pumpAndSettle();
    expect(find.textContaining('Approach the E gate'), findsOneWidget);
    await tester.pumpWidget(const SizedBox());
    await open();
    expect(find.textContaining('Approach the E gate'), findsOneWidget);
    await tester.runAsync(db.close);
  });
}
