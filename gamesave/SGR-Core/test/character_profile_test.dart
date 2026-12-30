import 'package:flutter_test/flutter_test.dart';
import 'package:star_gate_runner/character_profile.dart';
void main() {
  test('numeric intentions normalize names and preserve missing attributes', () {
    expect(CharacterProfile.parseAttributes('Strength: 90/100\nForce sensitivity: 100/100\nCreative engineer'), {'strength':90,'force sensitivity':100});
  });
  test('invalid ranges and duplicate names fail', () {
    expect(()=>CharacterProfile.parseAttributes('Strength: 101/100'), throwsArgumentError);
    expect(()=>CharacterProfile.parseAttributes('Strength: 90/100\nstrength: 80/100'), throwsArgumentError);
  });
  test('multiple perks preserve custom descriptions and original intent', () {
    final p=CharacterProfile(age:29,name:' Rick ',pathOne:'Dark Jedi',pathTwo:'Engineering',characterClass:'Custom',perk:'Duelist\nInventor, specialist\nDuelist',stats:'Strength: 90/100',backstory:'Former apprentice');
    expect(p.toJson()['perks'], ['Duelist','Inventor, specialist']);
    expect(p.toJson()['originStatus'], 'pending');
    expect(p.toJson()['name'], 'Rick');
  });
}
