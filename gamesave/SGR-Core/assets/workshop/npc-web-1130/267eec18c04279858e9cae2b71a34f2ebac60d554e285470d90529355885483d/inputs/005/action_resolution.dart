import 'character_mechanics.dart';

/// Explicit checks only: prose cannot grant resources or choose a difficulty.
class ActionResolution {
  static const difficulties = {'routine':40,'challenging':75,'extreme':110};
  static Map<String,dynamic> resolve(Map<String,dynamic> profile, String domain, String difficulty) {
    final target = difficulties[difficulty];
    if (target == null) throw ArgumentError('Unknown difficulty');
    final mechanics = Map<String,dynamic>.from(profile['mechanics'] as Map);
    final runtime = Map<String,dynamic>.from((profile['runtime'] as Map?) ?? {});
    final force = (runtime['force'] ?? mechanics['maxForce']) as int;
    final cost = domain == 'force' ? 10 : 0;
    if (force < cost) throw StateError('Insufficient Force reserves');
    final score = CharacterMechanics.score(mechanics, domain);
    final result = <String,dynamic>{'domain':domain,'difficulty':difficulty,'target':target,'score':score,'success':score>=target,'forceCost':cost};
    runtime['force'] = force-cost;
    runtime['lastCheck'] = result;
    runtime['checks'] = ((runtime['checks'] ?? 0) as int)+1;
    return {...profile,'runtime':runtime};
  }
}
