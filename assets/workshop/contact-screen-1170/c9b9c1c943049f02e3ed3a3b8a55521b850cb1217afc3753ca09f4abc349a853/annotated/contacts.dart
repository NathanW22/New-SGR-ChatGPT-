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
// contact-screen-1170@c9b9c1c943049f02e3ed3a3b8a55521b850cb1217afc3753ca09f4abc349a853
// Output SHA-256 d102306648180c5910a2a73900c90e6bd25580c5a3937e873cf623938d0cdbcf
// Tool Dart 3.14.4 and Python 3
// Source status source
// How Export through dart tools/contacts.dart using a verified campaign.
// Use contact-screen-1161@ffa2c8151d6726278a27f325cb2ee8c3870f5c7dbe4ff3b700885da4c0cbf908 [layout] Keep the layered dossier and player-visible network.
// Use npc-web-1170@b4ac4ead451df8140422189a4cee96a180222226f5d8d2a2a478da4797805bfa [mechanics] Use only discovered contacts and visible links.
// Provides [layout] Dossier and relay review.
// See stamp.json for settings, input order and exact source hashes.
