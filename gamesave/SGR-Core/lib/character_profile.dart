import 'core/character_mechanics.dart';
class CharacterProfile {
  final int age;
  final String name, pathOne, pathTwo, characterClass, perk, stats, backstory;
  CharacterProfile({required this.age, required this.name, required this.pathOne,
    required this.pathTwo, required this.characterClass, required this.perk,
    required this.stats, required this.backstory}) {
    if (age < 0 || [name,pathOne,pathTwo,characterClass,perk,stats].any((s)=>s.trim().isEmpty)) {
      throw ArgumentError('Complete the required character fields');
    }
    parseAttributes(stats);
  }

  /// One perk per line; commas within custom descriptions are preserved.
  List<String> get perks => perk.split('\n').map((s)=>s.trim())
      .where((s)=>s.isNotEmpty).toSet().toList(growable:false);

  /// Recognize explicit numeric intentions without inventing missing values.
  static Map<String,int> parseAttributes(String text) {
    final result = <String,int>{};
    final pattern = RegExp(r'^\s*([^:\n]+):\s*(-?\d+)\s*/\s*100\s*$');
    for (final line in text.split('\n')) {
      final match = pattern.firstMatch(line);
      if (match == null) continue;
      final key = match.group(1)!.trim().toLowerCase();
      final value = int.parse(match.group(2)!);
      if (value < 1 || value > 100) throw ArgumentError('Attribute $key must be 1–100');
      if (result.containsKey(key)) throw ArgumentError('Duplicate attribute: $key');
      result[key] = value;
    }
    return result;
  }

  Map<String,dynamic> toJson()=>{'age':age,'name':name.trim(),'paths':[pathOne.trim(),pathTwo.trim()],
    'class':characterClass.trim(),'perk':perk,'perks':perks,'statIntent':stats,
    'attributeIntent':parseAttributes(stats),'backstory':backstory,
    'mechanics':CharacterMechanics.compile(parseAttributes(stats),perks),'profileSchema':3,'originStatus':'pending','powerStatus':'pending'};
}
