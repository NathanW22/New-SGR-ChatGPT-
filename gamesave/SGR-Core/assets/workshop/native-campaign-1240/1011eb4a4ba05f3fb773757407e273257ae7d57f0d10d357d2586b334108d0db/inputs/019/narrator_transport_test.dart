import 'dart:convert';
import 'dart:io';
import 'package:flutter_test/flutter_test.dart';
import 'package:star_gate_runner/narrator.dart';

void main() {
  test('session probe uses the selected format and cannot follow a redirect',
      () async {
    final server = await HttpServer.bind(InternetAddress.loopbackIPv4, 0);
    addTearDown(() => server.close(force: true));
    final seen = <String>[];
    server.listen((r) async {
      seen.add(r.uri.path);
      final body = jsonDecode(await utf8.decoder.bind(r).join());
      expect(body['model'], 'smoke');
      expect(r.headers.value('authorization'), isNull);
      final messages = body['messages'] as List;
      expect(jsonDecode(messages.last['content']), {'operation': 'test'});
      if (r.uri.path == '/messages') {
        expect(r.headers.value('anthropic-version'), '2023-06-01');
        expect(body['system'], isNotEmpty);
        expect(messages, hasLength(1));
        r.response.write(jsonEncode({
          'content': [
            {'type': 'text', 'text': 'SGR_READY'}
          ]
        }));
      } else if (r.uri.path == '/redirect') {
        r.response.statusCode = 307;
        r.response.headers.set(HttpHeaders.locationHeader, '/leak');
      } else {
        expect(messages.first['role'], 'system');
        expect(messages, hasLength(2));
        r.response.write(jsonEncode({
          'choices': [
            {
              'message': {'content': 'SGR_READY'}
            }
          ]
        }));
      }
      await r.response.close();
    });
    Narrator client(String path) => Narrator(
        endpoint: Uri.http('127.0.0.1:${server.port}', path),
        key: '',
        model: 'smoke',
        provider: path == '/messages' ? 'Anthropic' : 'Custom endpoint');
    await client('/messages').probe();
    await client('/chat/completions').probe();
    await expectLater(client('/redirect').probe(), throwsStateError);
    expect(seen, ['/messages', '/chat/completions', '/redirect']);
  });
}
