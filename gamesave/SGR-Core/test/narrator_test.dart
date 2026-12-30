import 'package:flutter_test/flutter_test.dart';
import 'package:star_gate_runner/narrator.dart';
void main(){test('opening rejects unknown location',(){expect(()=>Opening.parse('{"prose":"Hello","locationId":"bad","objective":"Explore","choices":["a","b","c","d","e","f"]}',{'LOC001'}),throwsFormatException);});test('credentials cannot use plain HTTP',(){expect(()=>Narrator(endpoint:Uri.parse('http://localhost:1234'),model:'m',key:'secret',provider:'OpenAI'),throwsArgumentError);});}
