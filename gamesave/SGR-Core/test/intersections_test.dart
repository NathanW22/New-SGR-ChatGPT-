import 'package:flutter_test/flutter_test.dart';
import 'package:star_gate_runner/intersections.dart';
Presence p(String u,int a,int b,{String loc='cantina',bool consent=true})=>Presence(universeId:u,characterId:'pc',locationId:loc,snapshotId:'historical',arrival:a,departure:b,authorized:consent);
void main(){
 test('historical overlap is independent of current turn',(){expect(p('a',100,120).overlaps(p('b',110,130)),isTrue);});
 test('no overlap at departure boundary',(){expect(p('a',100,120).overlaps(p('b',120,130)),isFalse);});
 test('consent and location required',(){expect(p('a',100,120).overlaps(p('b',110,130,consent:false)),isFalse);expect(p('a',100,120).overlaps(p('b',110,130,loc:'other')),isFalse);});
 test('narrative veto prevents encounter',(){expect(eligibleIntersection(p('a',100,120),p('b',110,130),historyCompatible:true,destinationIdentityAvailable:true,narrativeFit:false),isFalse);});
}
