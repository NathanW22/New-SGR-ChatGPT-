// Native campaign 1221. Developer-only render of the real linked Play widgets.
// Optional reference viewport is displayed only on this disposable test surface.
// No portrait attachment, narrator call or campaign write.
import 'dart:io';
import 'dart:ui' as ui;
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:star_gate_runner/campaign_deck.dart';
import 'package:star_gate_runner/play.dart';
import 'package:star_gate_runner/narrator.dart';
import 'package:star_gate_runner/store.dart';

class _NoDb implements Store {
  @override
  dynamic noSuchMethod(Invocation invocation) =>
      throw UnsupportedError('No database access');
}

void main() {
  testWidgets('render linked layout examples into a new directory', (t) async {
    final env = Platform.environment;
    final out = Directory(env['SGR_RENDER_DIR']!);
    expect(out.existsSync(), false);
    out.createSync();
    final save = Directory(env['SGR_RENDER_SAVE']!);
    t.view.devicePixelRatio = 1;
    addTearDown(t.view.reset);
    final key = GlobalKey();
    final fonts = env['SGR_RENDER_FONTS']!;
    final art = env['SGR_RENDER_REFERENCE'];
    await t.runAsync(() async {
      for (final family in ['Roboto', 'MaterialIcons']) {
        final loader = FontLoader(family);
        for (final weight in family == 'Roboto'
            ? ['Regular', 'Medium', 'Bold', 'Black']
            : ['Regular']) {
          final file = File(
              '$fonts/$family-$weight.${family == "Roboto" ? "ttf" : "otf"}');
          loader.addFont(
              Future.value(ByteData.sublistView(file.readAsBytesSync())));
        }
        await loader.load();
      }
    });
    for (final (name, w, h) in [
      ('Galaxy-Phone', 412, 915),
      ('Galaxy-Tab', 1280, 800),
      ('Windows-11', 1440, 900)
    ]) {
      t.view.physicalSize = Size(w.toDouble(), h.toDouble());
      final preview = Play(
          store: _NoDb(),
          campaignDirectory: save,
          narrator: Narrator(
              endpoint: Uri.parse('https://example.invalid'),
              provider: 'Preview',
              key: '',
              model: 'unused'));
      final theme = ThemeData.dark(useMaterial3: true).copyWith(
          colorScheme: ColorScheme.fromSeed(
              seedColor: const Color(0xffc9a86a), brightness: Brightness.dark));
      await t.pumpWidget(RepaintBoundary(
          key: key,
          child: MaterialApp(
              debugShowCheckedModeBanner: false, theme: theme, home: preview)));
      await t.pumpAndSettle();
      expect(find.byType(CampaignDeck), findsOneWidget);
      // Show the supplied reference in the same portrait slot for design review.
      // The viewport covers only the portrait in a 1125 x 1378 chat reference.
      final slot = find.byType(AspectRatio).first;
      final bounds = art == null ? Rect.zero : t.getRect(slot);
      if (art != null)
        expect(
            t.widget<CampaignDeck>(find.byType(CampaignDeck)).portrait, isNull);
      final boundary =
          key.currentContext!.findRenderObject()! as RenderRepaintBoundary;
      await t.runAsync(() async {
        final frame = await boundary.toImage(pixelRatio: 2);
        final recorder = ui.PictureRecorder();
        final canvas = Canvas(recorder);
        canvas.drawImage(frame, Offset.zero, Paint());
        if (art != null) {
          final codec =
              await ui.instantiateImageCodec(File(art).readAsBytesSync());
          final reference = (await codec.getNextFrame()).image;
          expect([reference.width, reference.height], [1125, 1378]);
          canvas.scale(2);
          canvas.clipRRect(
              RRect.fromRectAndRadius(bounds, const Radius.circular(16)));
          canvas.drawImageRect(
              reference,
              const Rect.fromLTWH(109, 79, 313, 420),
              bounds,
              Paint()..filterQuality = FilterQuality.high);
          reference.dispose();
          codec.dispose();
        }
        final picture = recorder.endRecording();
        final rendered = await picture.toImage(frame.width, frame.height);
        final bytes = await rendered.toByteData(format: ui.ImageByteFormat.png);
        File('${out.path}/SGR-$name.png')
            .writeAsBytesSync(bytes!.buffer.asUint8List());
        picture.dispose();
        frame.dispose();
        rendered.dispose();
      });
      expect(t.takeException(), isNull);
    }
  });
}

// SGR ASSET SKILL 1
// native-campaign-1221@37518c93051b2d81d596381643a33eb7525e0773a55b8d32db0391fcaab2da2b
// Output SHA-256 18b2c251b0339dad8391b12027ca31abc82f3cbfb7edf97608ed57d1816193c1
// Tool Dart 3.14.4 and Python 3
// Source status source
// How Follow skills/native-campaign.md. Render the linked layout with local private inputs. Keep screenshots, endpoint secrets and saves outside the workshop.
// Use contact-screen-1221@fd941c24bec1fe9c8a3f6926a42ad9ec3b018017258b77f4ca52e54d9a8f9f91 [layout] Use verified observed artwork and public local dossier navigation.
// Provides [layout] Adaptive player card and campaign menus.
// Provides [workflow] Offline review and separate synthetic narrator check.
// See stamp.json for settings, input order and exact source hashes.
