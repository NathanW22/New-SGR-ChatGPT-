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
// contact-screen-1150@a1be1debd3beaaf7bdf9ec041b19d0b4ed5055b74ff3d8dbbced0d995d3014e1
// Output SHA-256 68d3719ab61b77f04fea4a9e074e2b03a44c5c9650ecdb18a846c2448563a65c
// Tool Dart 3.14.4 and Python 3
// Source status source
// How Export through dart tools/contacts.dart using a verified campaign.
// Use contact-screen-1140@a70f07232e2b6114ec7939cc8e0b18a87f6d71f4d3515af364b6d61396c3414d [layout] Keep the layered dossier and player-visible network.
// Use npc-web-1150@71cd0a660a47e3cfb5357697decef005fdc0133db3af44c98a60f0199037eb54 [mechanics] Use only discovered contacts and visible links.
// Provides [layout] Dossier and relay review.
// See stamp.json for settings, input order and exact source hashes.
