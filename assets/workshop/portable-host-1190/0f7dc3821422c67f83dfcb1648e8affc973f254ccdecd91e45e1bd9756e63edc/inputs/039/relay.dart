import 'dart:convert';
import 'dart:io';
import '../lib/core/campaign_folder.dart';
import '../lib/core/relay.dart';

void main(List<String> args) {
  if ((args.length != 4 && args.length != 5) ||
      args[0] != '--save' ||
      args[2] != '--request' ||
      (args.length == 5 && args.last != '--commit')) {
    throw ArgumentError(
        'dart tools/relay.dart --save gamesave --request relay.json [--commit]');
  }
  final request = jsonDecode(File(args[3]).readAsStringSync()) as JsonMap;
  stdout.writeln(jsonEncode(attemptRelay(
      FolderCampaign(Directory(args[1])), request,
      commit: args.length == 5)));
}
