import 'dart:math';
import 'package:flutter_test/flutter_test.dart';
import 'package:star_gate_runner/core/expedition.dart';
void main(){
 test('gate structure and deterministic identity',(){for(var i=0;i<100;i++){final a=Gate.generate(i,'A');expect(a.rooms.length,inInclusiveRange(4,6));expect(a.rooms.last,'Boss chamber');expect(a.traits.toSet().length,3);expect(a.rooms,Gate.generate(i,'A').rooms);}});
 test('fatal saber contact ignores level and HP',(){final a=Fighter(id:'a',saber:true,senses:100);final b=Fighter(id:'b',level:1000,hp:10000);expect(Combat.attack(a,b,Random(1),reaction:false).defender.alive,false);});
 test('loot identity transferred once',(){final a=Fighter(id:'a',alive:false,items:{'blade'});final b=Fighter(id:'b');final result=LegacyLoot.recover(a,b,{'blade'});expect(result.$1.items,isEmpty);expect(result.$2.items,{'blade'});expect(()=>LegacyLoot.recover(result.$1,result.$2,{'blade'}),throwsStateError);});
 test('progression has no level 20 cap',(){expect(Progression.nextLevel(1000),1001);expect(Progression.options(20,{'Force':5,'Blade':4}),contains('Force + Blade synergy'));});
}
