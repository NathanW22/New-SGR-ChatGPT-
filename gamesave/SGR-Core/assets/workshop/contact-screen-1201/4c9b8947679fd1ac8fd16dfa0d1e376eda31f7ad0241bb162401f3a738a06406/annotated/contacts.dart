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
// contact-screen-1201@4c9b8947679fd1ac8fd16dfa0d1e376eda31f7ad0241bb162401f3a738a06406
// Output SHA-256 38ed9b51693bd070fa15f269eb0d1d40508b05ab94f4ff1fcdc7b9fc3a5b2a92
// Tool Dart 3.14.4 and Python 3
// Source status source
// How Export through dart tools/contacts.dart using a verified campaign.
// Use contact-screen-1200@c7bf5cbfeb48608fa053f67b905e724d728d8ae42f3cf886451b03e48f7f196e [layout] Keep the layered dossier and player-visible network.
// Use npc-web-1201@33f6ae1cc14b4ca029a5b4a79c63c9f4bb53511ef6e5ee009a6054267de677a2 [mechanics] Use only discovered contacts and visible links.
// Provides [layout] Dossier and relay review.
// See stamp.json for settings, input order and exact source hashes.
