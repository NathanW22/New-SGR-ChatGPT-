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
// contact-screen@8a8be9d1301658c7b3907d013ceb7d924cf19961df2d04a1ddcba3f7737da852
// Output SHA-256 5002ebe2657fbae81c36951f0d36955251ceefc1edd4672733d4c55f676e7fde
// Tool Dart and HTML
// Source status source
// How Use the approved contacts projection. Supply a verified save to tools/contacts.dart. Only include the portrait revisions that match observed appearances.
// Use contact-network@f1a611780e00749d3e48a964249c04916fcda9690824bc6b6aec2d4ace619dfc [identity] Match the generated faces by observed fingerprint.
// Use npc-web@52087d6a94e1664bf02334b35aa16f0c4f77c342a6947b2a9156acca7c6f40c8 [mechanics] Expose only discovered links, never private sheet data.
// Provides [layout] Searchable mobile roster and layered dossier with explicit relay confirmation.
// See stamp.json for settings, input order and exact source hashes.
