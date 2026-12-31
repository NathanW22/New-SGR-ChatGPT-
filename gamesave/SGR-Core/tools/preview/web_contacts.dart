import 'dart:convert';
import '../../lib/core/class_options.dart';
import '../../lib/core/creation_preview.dart';
import 'dart:js_interop';
import '../../lib/core/npc_compiler.dart';

@JS()
external void connectWeb(JSFunction callback);
void main() {
  JSString resolve(JSString input) {
    try {
      final args = jsonDecode(input.toDart);
      if (args['op'] == 'menu') {
        return jsonEncode({
          'classes': classNames,
          'paths': pathNames,
          'roles': classRoles
        }).toJS;
      }
      if (args['op'] == 'preview')
        return jsonEncode(creationPreview(args['input'])).toJS;
      if (args['op'] == 'locks')
        return jsonEncode(normalizeBuildLocks(args['locks'])).toJS;
      if (args['op'] == 'build') {
        return jsonEncode(classBuild(
                Rolls(args['seed']), args['job'], args['sex'], args['locks']))
            .toJS;
      }
      final n = args['npc'];
      final d = n['dossier'];
      final plan =
          ContactWeb.plan(d['Identity']['age'], n['seed'], args['count']);
      d[ContactWeb.key] = plan;
      if (args['story'] == null) return jsonEncode(plan).toJS;
      return jsonEncode(ContactWeb.realize(n, args['story'],
              ties: List<RecordMap>.from(args['ties'])))
          .toJS;
    } catch (e) {
      return jsonEncode({'error': e.toString()}).toJS;
    }
  }

  connectWeb(resolve.toJS);
}
