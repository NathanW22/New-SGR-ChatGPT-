import 'dart:js_interop';
import 'dart:convert';
import '../../lib/core/front.dart';

@JS()
external void paint(JSString data, JSString state);
@JS()
external JSString loadGame();
@JS()
external void listen(JSFunction f);
@JS()
external void fail(JSString error);
void main() {
  final prior = loadGame().toDart;
  late Front front;
  try {
    front = prior.isEmpty ? Front() : Front.restore(prior);
  } catch (_) {
    fail('Cannot restore this save. Your original is preserved.'.toJS);
    return;
  }
  void draw() {
    final v = front.view();
    paint(
        jsonEncode({
          'title': v.title,
          'subtitle': v.subtitle,
          'sections': [
            for (final (a, b) in v.sections) [a, b]
          ],
          'actions': v.actions,
          'page': front.page,
          'place': front.n
        }).toJS,
        front.save.toJS);
  }

  listen(((JSString cmd) {
    final before = front.save;
    try {
      front.act(cmd.toDart);
      draw();
    } catch (_) {
      front = Front.restore(before);
      fail('Could not complete that action.'.toJS);
    }
  }).toJS);
  draw();
}
