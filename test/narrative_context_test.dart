import 'package:flutter_test/flutter_test.dart';
import 'package:star_gate_runner/core/narrative_context.dart';
import 'package:star_gate_runner/narrator.dart';
void main() {
  test('history is chronological and bounded', () {
    final entries = [{'turn':3},{'turn':2},{'turn':1}];
    expect(recentNarrativeHistory(entries,maxEntries:2).map((e)=>e['turn']),[2,3]);
    expect(recentNarrativeHistory(entries,budget:0),isEmpty);
  });
  test('unresolved travel is rejected', () {
    expect(()=>validateSceneContinuity('LOC002',{'locationId':'LOC001'}),throwsFormatException);
    validateSceneContinuity('LOC001',{'locationId':'LOC001'});
    validateSceneContinuity('LOC002',null);
  });
  test('duplicate choices ignoring case and whitespace are rejected', () {
    expect(()=>Opening.parse('{"prose":"Hello","locationId":"LOC001","objective":"Explore","choices":["Talk"," talk ","c","d","e","f"]}',{'LOC001'}),throwsFormatException);
  });
}
