import 'dart:convert';
import 'dart:io';
import '../lib/core/action_director.dart';

Future<void> main(List<String> args) async {
  final data = jsonDecode(await stdin.transform(utf8.decoder).join());
  stdout.writeln(jsonEncode(actionPlan(data['snapshot'],
      host: args.contains('--host'), writeIn: data['writeIn'])));
}
