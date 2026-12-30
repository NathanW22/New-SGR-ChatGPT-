import 'package:flutter_test/flutter_test.dart';
import 'package:star_gate_runner/universe.dart';
void main(){
 test('crossing day 100 triggers phase two',(){final u=const Universe().enter('a').advance(105);expect(u.day,106);expect(u.phase,2);});
 test('death preserves world clock and phase',(){final u=const Universe().enter('a').advance(99).die().enter('b');expect(u.day,100);expect(u.phase,2);expect(u.activeCharacter,'b');});
 test('negative time and duplicate active character rejected',(){final u=const Universe().enter('a');expect(()=>u.advance(-1),throwsStateError);expect(()=>u.enter('b'),throwsStateError);});
}
