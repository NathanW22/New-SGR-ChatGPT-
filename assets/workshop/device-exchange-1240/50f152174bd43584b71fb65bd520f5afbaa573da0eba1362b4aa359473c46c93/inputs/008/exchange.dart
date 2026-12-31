// SGR device-exchange-1240 • portable entry to the native transfer contract.
import 'dart:convert';
import 'dart:io';
import '../lib/core/device_exchange.dart';

void main(List<String> args) {
  try {
    final root = Directory(args[1]), file = File(args[2]);
    if (args.first == 'send' && args.length == 3) {
      final bytes = exportDevice(root, installed: true);
      file.createSync(exclusive: true);
      file.writeAsBytesSync(bytes, flush: true);
      stdout.writeln(jsonEncode({'status': 'exported', 'bytes': bytes.length}));
    } else if (args.first == 'compare' && args.length == 4) {
      if (file.lengthSync() > exchangeLimit)
        throw const FormatException('Oversized file.');
      final incoming = unpackDevice(file.readAsBytesSync(), Directory(args[3]));
      final local = DeviceState.read(root, installed: true);
      stdout.writeln(jsonEncode({
        'status': incoming.compare(local),
        'local': local.summary,
        'incoming': incoming.summary
      }));
    } else {
      throw const FormatException('Unknown exchange operation.');
    }
  } catch (_) {
    stderr.writeln(
        'Device exchange failed. Check the file, permissions and any pending edits.');
    exitCode = 2;
  }
}
