import 'package:flutter_test/flutter_test.dart';
import 'package:star_gate_runner/core/character_mechanics.dart';
void main(){
 test('starting scores and recognized perks affect deterministic checks',(){
 final s=CharacterMechanics.compile({'engineering':99,'intelligence':98},['Technological Savant','technological savant','Custom']);
 expect(CharacterMechanics.score(s,'engineering'),108);
 expect(s['maxVitality'],100);
 expect((s['perks'] as List).length,2);
 expect((s['perks'] as List).last['status'],'unmapped');
 expect(s['abilities'],isEmpty);
 });
}
