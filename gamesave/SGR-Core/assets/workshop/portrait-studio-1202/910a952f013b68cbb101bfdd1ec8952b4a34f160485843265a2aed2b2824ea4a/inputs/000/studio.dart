import 'dart:convert';
import 'dart:js_interop';
import '../../lib/core/npc_compiler.dart';

@JS()
external void connectStudio(JSString options, JSFunction generator);

void main() {
  final settings = {
    'references': [for (final row in portraitPalette) row.first],
    'moods': moods,
    'factions': {
      for (final e in catalog.entries)
        if (e.key != 'PREC')
          e.key: {'name': e.value['name'], 'classes': e.value['classes']}
    },
  };
  JSString make(JSString payload) {
    try {
      final input = jsonDecode(payload.toDart);
      final subject = NpcCompiler.generate(input['seed'],
          location: input['location'],
          reason: input['reason'],
          locks: input['locks']);
      return jsonEncode(subject).toJS;
    } on FormatException catch (e) {
      return jsonEncode({'error': e.message}).toJS;
    }
  }

  connectStudio(jsonEncode(settings).toJS, make.toJS);
}
