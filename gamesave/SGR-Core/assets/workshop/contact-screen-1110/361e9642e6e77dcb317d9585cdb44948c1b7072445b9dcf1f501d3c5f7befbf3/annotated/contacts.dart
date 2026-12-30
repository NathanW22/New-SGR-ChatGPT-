// SGR contact-screen • one-way export of the same public view as Play.
import 'dart:convert';
import 'dart:io';
import '../lib/core/campaign_folder.dart';
import '../lib/core/contact_book.dart';
import 'package:path/path.dart' as p;

void main(List<String> args) {
  if ((args.length != 2 && args.length != 4) ||
      args.first != '--save' ||
      (args.length == 4 && args[2] != '--html')) {
    stderr.writeln(
        'dart tools/contacts.dart --save gamesave [--html new-file.html]');
    exitCode = 64;
    return;
  }
  final dir = Directory(args[1]), folder = FolderCampaign(dir);
  final book = contactBook(folder.load(),
      save: folder, layout: folder.ui()?['layout'], withArt: args.length == 4);
  if (args.length == 2) {
    stdout.writeln(JsonEncoder.withIndent('  ').convert(book));
    return;
  }
  final output = File(args[3]);
  final parent = output.parent.resolveSymbolicLinksSync();
  final root = dir.resolveSymbolicLinksSync();
  if (p.equals(parent, root) ||
      p.isWithin(root, parent) ||
      !output.path.toLowerCase().endsWith('.html')) {
    throw ArgumentError('Choose a fresh HTML path outside the save.');
  }
  File local(String path) => File.fromUri(Platform.script.resolve(path));
  for (final card in book['contacts']) {
    final tile = card.remove('tile');
    if (tile != null)
      card['png'] =
          base64Encode(local('../assets/contacts/$tile.png').readAsBytesSync());
  }
  final template = local('preview/contacts.html').readAsStringSync();
  final pins = local('preview/contacts-pins.json').readAsStringSync();
  final html = template
      .replaceFirst('/*PINS*/', pins.trim())
      .replaceFirst('/*BOOK*/', jsonEncode(book).replaceAll('<', r'\u003c'));
  output.createSync(exclusive: true);
  output.writeAsStringSync(html, flush: true);
}

// SGR ASSET SKILL 1
// contact-screen-1110@361e9642e6e77dcb317d9585cdb44948c1b7072445b9dcf1f501d3c5f7befbf3
// Output SHA-256 e913945db4b6269e2581193614262b27725f712ae5db2c524dbf8fa50cc745b9
// Tool Dart 3.14.4 and Python 3
// Source status source
// How Export through dart tools/contacts.dart using a verified campaign.
// Use contact-screen-1100@8a1aa1b692d964f550e1dc14574c9c7f971b2c8fb8a0525f39182f291765beb5 [layout] Keep the layered dossier and player-visible network.
// Use npc-web-1110@8a15a82ecfc725524ddca130f09cb1c65e6c8052588e17de6a94b5d349e0fef5 [mechanics] Use only discovered contacts and visible links.
// Provides [layout] Dossier and relay review.
// See stamp.json for settings, input order and exact source hashes.
