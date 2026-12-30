import 'package:flutter_test/flutter_test.dart';
import 'package:star_gate_runner/core/action_resolution.dart';
import 'package:star_gate_runner/core/character_mechanics.dart';
void main(){
 test('Force check spends reserves without mutating input',(){
 final p={'mechanics':CharacterMechanics.compile({'force sensitivity':100,'force control':95},['Force Prodigy'])};
 final next=ActionResolution.resolve(p,'force','challenging');
 expect(next['runtime']['force'],90);
 expect(next['runtime']['lastCheck']['success'],true);
 expect(p.containsKey('runtime'),false);
 });
 test('failed checks spend reserves and insufficient reserves reject',(){
 final p={'mechanics':CharacterMechanics.compile({'force sensitivity':10},[])};
 final next=ActionResolution.resolve(p,'force','extreme');
 expect(next['runtime']['lastCheck']['success'],false);
 expect(()=>ActionResolution.resolve(next,'force','routine'),throwsStateError);
 });
}
