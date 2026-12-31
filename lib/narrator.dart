import 'dart:convert';
import 'dart:io';

class Narrator {
  final Uri endpoint;
  final String model, key, provider;
  Narrator(
      {required this.endpoint,
      required this.model,
      required this.key,
      required this.provider}) {
    if (!['http', 'https'].contains(endpoint.scheme) ||
        endpoint.host.isEmpty ||
        endpoint.userInfo.isNotEmpty ||
        endpoint.hasQuery ||
        endpoint.hasFragment) throw ArgumentError('Invalid endpoint');
    if (endpoint.scheme != 'https' && key.isNotEmpty)
      throw ArgumentError('Credentials require HTTPS');
    if (endpoint.scheme == 'http' &&
        !['localhost', '127.0.0.1', '::1'].contains(endpoint.host)) {
      throw ArgumentError('Remote endpoints require HTTPS');
    }
    if (model.trim().isEmpty) throw ArgumentError('Model required');
  }
  Future<void> probe() async {
    final reply = await generate(
            'Reply with just SGR_READY.', const {'operation': 'test'})
        .timeout(const Duration(seconds: 25));
    if (reply.trim() != 'SGR_READY')
      throw const FormatException('Unexpected test response');
  }

  Future<String> generate(String system, Map<String, dynamic> context) async {
    final client = HttpClient()
      ..connectionTimeout = const Duration(seconds: 15);
    try {
      final req =
          await client.postUrl(endpoint).timeout(const Duration(seconds: 20));
      req.followRedirects = false;
      req.headers.contentType = ContentType.json;
      final anthropic = provider == 'Anthropic';
      if (key.isNotEmpty)
        req.headers.set(anthropic ? 'x-api-key' : 'Authorization',
            anthropic ? key : 'Bearer $key');
      if (anthropic) req.headers.set('anthropic-version', '2023-06-01');
      final user = jsonEncode(context);
      req.write(jsonEncode(anthropic
          ? {
              'model': model,
              'max_tokens': 3000,
              'system': system,
              'messages': [
                {'role': 'user', 'content': user}
              ]
            }
          : {
              'model': model,
              'messages': [
                {'role': 'system', 'content': system},
                {'role': 'user', 'content': user}
              ]
            }));
      final res = await req.close().timeout(const Duration(seconds: 120));
      if (res.statusCode != 200)
        throw StateError('Provider HTTP ${res.statusCode}');
      final body = await res
          .transform(utf8.decoder)
          .join()
          .timeout(const Duration(seconds: 120));
      final j = jsonDecode(body);
      final text = anthropic
          ? (j['content'] as List)
              .where((x) => x['type'] == 'text')
              .map((x) => x['text'])
              .join('\n')
          : j['choices'][0]['message']['content'];
      if (text is! String || text.trim().isEmpty)
        throw FormatException('Empty narrator response');
      return text;
    } finally {
      client.close(force: true);
    }
  }
}

class Opening {
  final String prose, locationId, objective;
  final List<String> choices;
  // Transport only. toJson intentionally omits private review notes.
  final Object? flags;
  Opening(this.prose, this.locationId, this.objective, this.choices,
      {this.flags});
  factory Opening.parse(String raw, Set<String> locations, {Object? flags}) {
    final j = jsonDecode(raw) as Map<String, dynamic>;
    final p = j['prose'], l = j['locationId'], o = j['objective'];
    final c = (j['choices'] as List).cast<String>();
    if (p is! String ||
        p.trim().isEmpty ||
        l is! String ||
        !locations.contains(l) ||
        o is! String ||
        o.trim().isEmpty ||
        c.length != 6 ||
        c.any((x) => x.trim().isEmpty) ||
        c.map((x) => x.trim().toLowerCase()).toSet().length != 6)
      throw FormatException('Invalid opening');
    return Opening(p, l, o, c, flags: flags);
  }
  Map<String, dynamic> toJson() => {
        'prose': prose,
        'locationId': locationId,
        'objective': objective,
        'choices': choices
      };
}

// The provider can nominate only the conversation's existing local contact.
// Replaying a save consumes the resulting command without another provider call.
Future<bool> nominateContact(
    Narrator narrator, Map<String, Object> contact) async {
  final raw = await narrator.generate(
      'Decide whether this specific worker has a credible recurring role as a source on local trade disruption. Use their history and the district issue. Return a JSON object with id copied exactly and promote set to true or false. Never add names, actions or new history.',
      contact);
  final decision = jsonDecode(raw);
  if (decision is! Map ||
      decision['id'] != contact['id'] ||
      decision['promote'] is! bool)
    throw FormatException('Invalid contact decision');
  return decision['promote'] as bool;
}
