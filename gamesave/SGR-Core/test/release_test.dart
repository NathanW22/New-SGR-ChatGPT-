import 'package:flutter_test/flutter_test.dart';
import 'package:star_gate_runner/core/release.dart';

void main() {
  test('update game is a standalone host command', () {
    expect(isGameUpdate('  UPDATE  GAME! '), true);
    expect(isGameUpdate('I ask the mechanic to update game records.'), false);
    expect(isGameUpdate(null), false);
  });
}
