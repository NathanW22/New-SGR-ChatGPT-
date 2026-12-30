import 'dart:convert';
import 'dart:js_interop';
import '../../lib/core/story_forge.dart';

@JS()
external void bindForge(JSString locks, JSFunction generator);
void main() {
  JSString draft(JSString raw) {
    try {
      return jsonEncode(forge(jsonDecode(raw.toDart))).toJS;
    } catch (e) {
      return jsonEncode({'error': e.toString()}).toJS;
    }
  }

  bindForge(jsonEncode(storyLocks).toJS, draft.toJS);
}
