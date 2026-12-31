import 'dart:math';
export "gate.dart";

class Fighter {
  final String id;
  final int level, hp, agility, senses, mastery;
  final bool saber, alive;
  final Set<String> lostLimbs;
  final Set<String> items;
  Fighter(
      {required this.id,
      this.level = 1,
      this.hp = 100,
      this.agility = 10,
      this.senses = 10,
      this.mastery = 0,
      this.saber = false,
      this.alive = true,
      Set<String> lostLimbs = const {},
      Set<String> items = const {}})
      : lostLimbs = Set.unmodifiable(lostLimbs),
        items = Set.unmodifiable(items);
  Fighter copy(
          {int? hp, bool? alive, Set<String>? lostLimbs, Set<String>? items}) =>
      Fighter(
          id: id,
          level: level,
          hp: hp ?? this.hp,
          agility: agility,
          senses: senses,
          mastery: mastery,
          saber: saber,
          alive: alive ?? this.alive,
          lostLimbs: lostLimbs ?? this.lostLimbs,
          items: items ?? this.items);
}

class Strike {
  final Fighter defender;
  final String outcome;
  final int attackRoll, reactionRoll;
  const Strike(this.defender, this.outcome, this.attackRoll, this.reactionRoll);
}

class Combat {
  static int modifier(int stat) => ((stat - 10) / 2).floor();

  /// One attack and one opposing reaction. No level-based immunity.
  static Strike attack(Fighter a, Fighter d, Random rng,
      {String target = 'torso', bool reaction = true}) {
    if (!a.alive || !d.alive) throw StateError('Combatant deceased');
    if (!['torso', 'left arm', 'right arm', 'left leg', 'right leg']
        .contains(target)) throw ArgumentError('Target');
    if (d.lostLimbs.contains(target)) throw StateError('Target absent');
    final ar = 1 + rng.nextInt(20), dr = reaction ? 1 + rng.nextInt(20) : 0;
    final attack = ar + modifier(a.senses) + a.mastery;
    final defense = 10 +
        (reaction ? dr + modifier(d.agility) + d.mastery : 0) -
        d.lostLimbs.length * 2;
    if (attack < defense) return Strike(d, 'Attack avoided', ar, dr);
    final clean = attack - defense >= 5;
    final damage = a.saber ? (clean ? 80 : 30) : 15;
    final limbs = {...d.lostLimbs};
    if (a.saber && clean && target != 'torso') limbs.add(target);
    final fatal = a.saber && clean && target == 'torso';
    final hp = fatal ? 0 : max(0, d.hp - damage);
    return Strike(
        d.copy(hp: hp, alive: hp > 0, lostLimbs: limbs),
        fatal
            ? 'Fatal blade contact'
            : limbs.length > d.lostLimbs.length
                ? 'Limb lost'
                : 'Hit for $damage',
        ar,
        dr);
  }
}

class LegacyLoot {
  /// Transfer only explicitly recovered items; preserve their identities.
  static (Fighter, Fighter) recover(
      Fighter deceased, Fighter victor, Set<String> recovered) {
    if (deceased.alive ||
        !victor.alive ||
        !deceased.items.containsAll(recovered) ||
        victor.items.intersection(recovered).isNotEmpty)
      throw StateError('Invalid recovery');
    return (
      deceased.copy(items: deceased.items.difference(recovered)),
      victor.copy(items: {...victor.items, ...recovered})
    );
  }
}

class Progression {
  static int nextLevel(int level) {
    if (level < 1) throw ArgumentError('Level');
    return level + 1;
  }

  static List<String> options(int level, Map<String, int> practice) {
    final ranked = practice.entries.toList()
      ..sort((a, b) => b.value.compareTo(a.value));
    return [
      'Attribute development',
      'Cross-discipline training',
      ...ranked
          .where((e) => e.value > 0)
          .take(3)
          .map((e) => '${e.key} mastery'),
      if (level >= 20 && ranked.where((e) => e.value > 0).length >= 2)
        '${ranked[0].key} + ${ranked[1].key} synergy'
    ];
  }
}
